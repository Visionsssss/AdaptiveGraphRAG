"""Bounded per-project entity lookup and request-local inference optimizations."""
from collections import OrderedDict, defaultdict
from concurrent.futures import Future
from copy import copy
from hashlib import sha256
import logging
import os
import re
from threading import Lock
from time import monotonic

import ollama

log = logging.getLogger(__name__)
_catalogs = OrderedDict()
_lock = Lock()


def setting(key, default, maximum):
    try:
        return max(0,min(maximum,int(os.getenv(key,str(default)))))
    except ValueError:
        return default


def names(raw):
    for value in raw:
        if value is None:
            continue
        value = str(value).strip().lower()
        if not 2 <= len(value) <= 100:
            continue
        yield value,len(value)
        if '“' in value and '”' in value:
            alias = value.split('“')[1].split('”')[0]
            if len(alias)>=2:
                yield alias,len(value)


def lookup(table, question, count):
    """Probe only substrings starting with an indexed bigram."""
    found = {}
    for i in range(len(question)-1):
        prefix = question[i:i+2]
        for size in table[0].get(prefix,()):
            if i+size>len(question):
                continue
            for seed,width in table[1].get(question[i:i+size],()):
                found[seed] = max(found.get(seed,0),width)
    return sorted(found,key=lambda s:(-found[s],s))[:count]


def build_table(rows):
    lengths, entries = defaultdict(set),defaultdict(list)
    for seed,key,name in rows:
        for text,width in names((key,str(name).replace('"','') if name is not None else None)):
            lengths[text[:2]].add(len(text))
            entries[text].append((seed,width))
    return dict(lengths),dict(entries)


def indexed_seeds(tx, store, namespace, allowed, question, count, fallback):
    # Only use identifiers discovered from db.labels(). No writes to the graph.
    ttl = setting('KAG_ENTITY_INDEX_TTL',60,3600)
    cap = setting('KAG_ENTITY_INDEX_LIMIT',100000,500000)
    def scan():
        return tx.run(fallback,allowed=allowed,question=question.lower(),seeds=count).value()
    if not ttl or not cap or len(allowed)>32 or any(not re.fullmatch(r'[\w.-]+',l) for l in allowed):
        return scan()
    allowed = sorted(allowed)
    stats = ' UNION ALL '.join('MATCH (n:`'+l+'`) RETURN count(n) AS total' for l in allowed)
    counts = tuple(tx.run(stats).value())
    if sum(counts)>cap:
        return scan()
    key = (store['uri'],store['database'],store['user'],namespace,tuple(allowed),
           sha256(str(store.get('password','')).encode()).digest())
    now = monotonic()
    with _lock:
        old = _catalogs.get(key)
    if old and old[0]>now and old[1]==counts:
        table = old[2]
    else:
        query = ' UNION ALL '.join('MATCH (n:`'+l+'`) RETURN elementId(n) AS eid,n.id AS id,n.name AS name' for l in allowed)
        table = build_table(tx.run(query))
        with _lock:
            _catalogs[key] = (now+ttl,counts,table)
            _catalogs.move_to_end(key)
            while len(_catalogs)>4:
                _catalogs.popitem(last=False)
    hits = lookup(table,question.lower(),count)
    if hits:
        # Recheck cached node identity and the matched name in this transaction.
        check = fallback.replace('MATCH (n) WHERE ', 'MATCH (n) WHERE elementId(n) IN $ids AND ')
        confirmed = tx.run(check,allowed=allowed,question=question.lower(),seeds=count,ids=hits).value()
        if set(confirmed)!=set(hits):
            with _lock:
                _catalogs.pop(key,None)
            return scan()
        return confirmed
    return []


class _VectorView:
    # KAG vectorizers may implement a singleton __new__ requiring credentials.
    def __init__(self,base,vectorize):
        self._base = base
        self.vectorize = vectorize

    def __getattr__(self,name):
        return getattr(self._base,name)


class Vectors:
    """Single flight, scoped to a single KB in a single question."""
    def __init__(self):
        self.lock = Lock()
        self.pending = {}
        self.saved = 0

    def attach(self,obj):
        vector = getattr(obj,'vectorize_model',None)
        if vector is None:
            return obj
        client = getattr(vector,'client',None)
        # Don't combine providers with unknown options or different credentials.
        if type(vector).__name__!='OpenAIVectorizeModel' or not hasattr(client,'base_url'):
            return obj
        ident = (type(vector),str(client.base_url),vector.model,getattr(client,'api_key',None))
        owner = copy(obj)
        def vectorize(texts):
            if not isinstance(texts,str) or not texts.strip():
                return vector.vectorize(texts)
            key = ident,texts
            with self.lock:
                future = self.pending.get(key)
                first = future is None
                if first:
                    future = self.pending[key] = Future()
                else:
                    self.saved += 1
            if first:
                try:
                    value = vector.vectorize(texts)
                    future.set_result(value)
                    if value is None:
                        with self.lock:
                            self.pending.pop(key,None)
                except BaseException as exc:
                    future.set_exception(exc)
                    with self.lock:
                        self.pending.pop(key,None)
                    raise
            return copy(future.result())
        owner.vectorize_model = _VectorView(vector,vectorize)
        return owner

    def bind(self,r):
        clone = self.attach(r)
        for key in ('vector_chunk_retriever','ppr_chunk_retriever_tool'):
            sub = getattr(clone,key,None)
            if sub is not None:
                if clone is r:
                    clone = copy(r)
                setattr(clone,key,self.attach(sub))
        return clone


def quick_model(owner, attr, purpose):
    """Per-call client copy. Keep prompts, transport, credentials and streaming unchanged."""
    llm = getattr(owner,attr,None)
    client = getattr(llm,'client',None)
    if not isinstance(client,ollama.Client) or 'qwen3' not in str(getattr(llm,'model','')).lower():
        return owner
    if os.getenv('KAG_FAST_'+purpose,'1')!='1':
        return owner
    clone,model,local = copy(owner),copy(llm),copy(client)
    def request(cls,*args,**kwargs):
        body = kwargs.get('json')
        if isinstance(body,dict) and 'messages' in body:
            kwargs['json'] = dict(body,think=False)
        return client._request(cls,*args,**kwargs)
    local._request = request
    model.client = local
    setattr(clone,attr,model)
    return clone
