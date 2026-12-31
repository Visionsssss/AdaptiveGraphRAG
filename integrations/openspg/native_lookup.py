"""Neo4j 5 entity lookup. Schema maintenance is explicit, never run by a reader."""
import hashlib
from collections import OrderedDict
from threading import Lock
import logging
import os
import re
from time import monotonic

log = logging.getLogger(__name__)
SHOW = """SHOW INDEXES YIELD name, type, state, labelsOrTypes, properties, options, entityType
WHERE entityType='NODE' AND type IN ['RANGE','FULLTEXT']
RETURN name,type,state,labelsOrTypes,properties,options"""
VALID = re.compile(r'[\w.-]+')
FIELDS = ('id','name')


def active(conn, labels):
    if not labels or any(not VALID.fullmatch(x) for x in labels):
        return []
    labels = sorted(set(labels))
    result = []
    for i in range(0,len(labels),32):
        group = labels[i:i+32]
        q = ' UNION ALL '.join(f"MATCH (n:`{l}`) RETURN '{l}' AS label, count(n) AS total" for l in group)
        result.extend(r['label'] for r in conn.run(q) if r['total'])
    return result


def catalog(conn, labels):
    ranges, full = {}, None
    for r in conn.run(SHOW):
        labs, props = r['labelsOrTypes'], r['properties']
        if r['type']=='RANGE' and len(labs)==len(props)==1 and labs[0] in labels:
            ranges[labs[0],props[0]] = r
        elif (r['type']=='FULLTEXT' and set(labs)==set(labels) and set(props)==set(FIELDS)
              and r['options']['indexConfig'].get('fulltext.analyzer')=='cjk'):
            full = r
    return ranges,full


def install(session, allowed):
    labels = active(session,allowed)
    if not labels:
        return []
    ranges, full = catalog(session,labels)
    created = []
    def create(kind, spec, body):
        name = 'kag_a2_'+kind.lower()+'_'+hashlib.sha256(spec.encode()).hexdigest()[:18]
        info = session.run(f'CREATE {kind} INDEX `{name}` IF NOT EXISTS '+body).consume()
        if info.counters.indexes_added:
            created.append(name)
    for l in labels:
        for p in FIELDS:
            if (l,p) not in ranges:
                create('RANGE',l+':'+p,f'FOR (n:`{l}`) ON (n.{p})')
    if not full:
        group = '|'.join(f'`{l}`' for l in labels)
        create('FULLTEXT',group, 'FOR (n:'+group+') ON EACH [n.id,n.name] '
               "OPTIONS {indexConfig: {`fulltext.analyzer`: 'cjk'}}")
    ranges,full = catalog(session,labels)
    for r in [ranges[l,p] for l in labels for p in FIELDS]+[full]:
        if not r:
            raise RuntimeError('Missing index after schema maintenance')
        if r['state']!='ONLINE':
            session.run('CALL db.awaitIndex($name, 600)',name=r['name']).consume()
    return created


def terms(question):
    # Preserve punctuation, whitespace and IDs. KAG often JSON-quotes the name.
    variants = set()
    if len(question)>128:
        return None
    for i in range(len(question)-1):
        for j in range(i+2,min(len(question),i+100)+1):
            word = question[i:j]
            if word==word.strip():
                variants.update((word,word.lower(),word.upper(),word.title()))
                if len(variants)>8192:
                    return None
    return sorted(variants)


def lucene(question):
    # No Lucene operators from the caller. Include Chinese bigrams for embedded aliases.
    atoms = re.findall(r'[^\W_]+',question)
    pairs = re.findall(r'(?=([\u3400-\u9fff]{2}))',question)
    return ' OR '.join('"'+v+'"' for v in dict.fromkeys(atoms+pairs) if len(v)>=2)


# Cache only immutable index descriptors. No entity IDs, documents, or queries.
_cache = OrderedDict()
_guard = Lock()
_stripes = [Lock() for _ in range(16)]


def cache_key(store, namespace):
    return (store.get('uri'),store.get('database'),store.get('user'),namespace)


def invalidate(store, namespace):
    key = cache_key(store,namespace)
    with _stripes[hash(key)%len(_stripes)], _guard:
        _cache.pop(key,None)


def metadata(tx, store, namespace, label_query, meta):
    key = cache_key(store,namespace)
    try:
        ttl = max(0,min(300,int(os.getenv('KAG_METADATA_TTL','30'))))
    except ValueError:
        ttl = 30
    with _stripes[hash(key)%len(_stripes)]:
        with _guard:
            hit = _cache.get(key)
            if ttl and hit and monotonic()-hit[0] < ttl:
                _cache.move_to_end(key)
                return hit[1], True
            _cache.pop(key,None)
        allowed = tuple(tx.run(label_query,prefix=namespace+'.',meta=meta).value())
        if any(not x.startswith(namespace+'.') for x in allowed):
            raise ValueError('Cross-project metadata')
        ready = descriptor(tx,allowed) if allowed else None
        result = (allowed,ready)
        if ttl and ready:
            with _guard:
                _cache[key] = monotonic(),result
                while len(_cache)>128:
                    _cache.popitem(last=False)
        return result,False


def descriptor(tx, allowed):
    labels = active(tx,allowed)
    if not labels:
        return None
    ranges,full = catalog(tx,labels)
    if any((l,p) not in ranges or ranges[l,p]['state']!='ONLINE'
           for l in labels for p in FIELDS) or not full or full['state']!='ONLINE':
        return None
    return tuple(labels),full['name']


_UNSET = object()


def prepare(tx, allowed, question, count, fallback, schema=_UNSET):
    words = terms(question)
    if words is None:
        return None
    if schema is _UNSET:
        schema = descriptor(tx,allowed)
    if not schema:
        return None
    labels,full_name = schema
    params = dict(question=question.lower(),seeds=count,ids=words,
                  names=words+['"'+w+'"' for w in words])
    parts = []
    for l in labels:
        for p in FIELDS:
            parts.append(f'MATCH (n:`{l}`) USING RANGE INDEX n:`{l}`({p}) '
                         f'WHERE n.{p} IN ${p}s RETURN n')
    query = lucene(question)
    if query:
        params.update(ft=full_name,text=query)
        parts.append('CALL db.index.fulltext.queryNodes($ft,$text,{limit:64}) YIELD node RETURN node AS n')
    # Reapply the original case, quoted-alias, length, ranking and deduplication rules.
    verify = fallback[fallback.index('WITH n,'):]
    return 'CALL () { '+' UNION ALL '.join(parts)+' } WITH DISTINCT n '+verify,params


def locate(tx,store,namespace,allowed,question,count,fallback,legacy,schema=_UNSET):
    if not all(l.startswith(namespace+'.') for l in allowed):
        raise ValueError('Cross-project labels')
    start = monotonic()
    plan = prepare(tx,allowed,question,count,fallback,schema)
    ready = monotonic()
    if plan:
        result = tx.run(plan[0],**plan[1]).value()
    else:
        result = legacy(tx,store,namespace,allowed,question,count,fallback)
    log.info('P0A2 native=%s prepare_ms=%.2f lookup_ms=%.2f seeds=%d',
             bool(plan),(ready-start)*1000,(monotonic()-ready)*1000,len(result))
    return result
