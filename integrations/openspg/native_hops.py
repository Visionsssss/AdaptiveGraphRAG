"""Request-local multi-hop adapter for KAG's OpenSPG graph templates."""
from copy import copy
import logging
import re

from kag.interface import KgGraph, EntityData
from kag.common.tools.graph_api.graph_api_abc import generate_gql_id_params
from kag.common.tools.algorithm_tool.graph_retriever.path_select.exact_one_hop_select import ExactOneHopSelect
from kag.common.tools.algorithm_tool.graph_retriever.path_select.fuzzy_one_hop_select import FuzzyOneHopSelect

log = logging.getLogger(__name__)


def matches(rel, edge):
    a, pred, b = edge
    return (rel.from_entity.type, str(rel.from_id), rel.type, rel.end_entity.type, str(rel.end_id)) == (
        a[2], a[0], pred, b[2], b[0])


def steps(path, question):
    """Walk a simple path from the mentioned end. Preserve stored direction."""
    a, _, b = path[0]
    if len(path) > 1:
        start = b if a in (path[1][0], path[1][2]) else a
    else:
        start = max((a,b),key=lambda x:max((len(s) for s in x[:2] if s and s.lower() in question.lower()),default=0))
    for a, p, b in path:
        if start not in (a,b):
            break
        reverse = start == b
        yield start, reverse, (a,p,b)
        start = a if reverse else b


def identifier(label):
    if not re.fullmatch(r'[\w.\-]+',label):
        raise ValueError('Unsafe schema identifier')
    return '`'+label+'`'


def exact(selector, node, start, reverse, edge):
    # Only bind the known endpoint. Never ask the store for a pre-filled answer.
    a,p,b = edge
    api = selector.graph_api
    key = '_'.join([a[2].split('.',1)[-1],p,b[2].split('.',1)[-1]])
    registered = key in getattr(api.schema,'spo_en',set())
    side = 'o' if reverse else 's'
    where = [side+'.id in $anchor']
    params = {'anchor':generate_gql_id_params([start[0]])}
    args = (identifier(a[2]),identifier(b[2]))
    if registered and re.fullmatch(r'[\w.\-]+',p):
        try:
            graphs = selector.recall_by_spg_gql(*args,[identifier(p)],where,**params)
            found = [r for r in selector.match_spo(node,graphs) if matches(r,edge)]
            if found:
                return found[0], 'schema'
        except Exception as exc:
            log.warning('Schema lookup failed: %s',type(exc).__name__)
    graphs = selector.recall_one_graph(*args,where,**params)
    for r in selector.match_spo(node,graphs):
        if matches(r,edge):
            return r,'expand'
    # Native parser can strip punctuation or translate a registered predicate.
    for g in graphs:
        for rs in g.out_relations.values():
            for r in rs:
                if matches(r,edge):
                    return r,'expand-id'
    return None,'miss'


def free(selector, node, start, reverse, edge):
    entity = EntityData(start[0],start[1],start[2],start[2])
    graphs = selector.recall_graph_data_from_knowledge_base(
        node, [] if reverse else [entity], [entity] if reverse else [])
    # Only accept a relation returned by this retriever's own one-hop API.
    for g in graphs:
        for rs in (g.in_relations if reverse else g.out_relations).values():
            for r in rs:
                if matches(r,edge):
                    return r,'neighbor'
    try:
        for r in selector.match_spo(node,graphs):
            if matches(r,edge):
                return r,'fuzzy'
    except Exception as exc:
        log.warning('Fuzzy selection failed: %s',type(exc).__name__)
    return None,'miss'


class HopTemplate:
    def __init__(self, selector, paths, question, build_node, layer):
        self.selector, self.paths, self.question = selector, paths, question
        self.build_node, self.layer = build_node, layer
        self.audit = []
        self.hits = {}

    def invoke(self, query, logic_nodes, **kwargs):
        graph = KgGraph()
        outer = logic_nodes[0]
        run = exact if self.layer == 'SPG' else free
        for path in self.paths:
            for start,reverse,edge in steps(path,self.question):
                if edge in self.hits:
                    continue
                local = ('? '+edge[1]+' '+start[1]) if reverse else (start[1]+' '+edge[1]+' ?')
                try:
                    node = self.build_node(local,[edge],reverse=reverse)
                    rel,method = run(self.selector,node,start,reverse,edge)
                except Exception as exc:
                    rel,method = None,'error'
                    log.warning('Native hop %s failed: %s',self.layer,type(exc).__name__,exc_info=True)
                self.audit.append(method)
                if rel is None:
                    break
                self.hits[edge] = rel
        # A failed suffix must not turn a partial walk into a complete answer.
        complete = {e for p in self.paths if all(x in self.hits for x in p) for e in p}
        self.hits = {e:r for e,r in self.hits.items() if e in complete}
        if self.hits:
            s,p,o = outer.s.alias_name,outer.p.alias_name,outer.o.alias_name
            graph.nodes_alias.extend([s,o])
            graph.edge_alias.append(p)
            graph.query_graph[p] = dict(s=s,p=p,o=o)
            graph.edge_map[p] = list(canonical(self.hits.values()))
        return graph


def adapt(retriever, paths, question, build_node, audits):
    selector = getattr(retriever,'path_select',None)
    if isinstance(selector,ExactOneHopSelect):
        layer = 'SPG'
    elif isinstance(selector,FuzzyOneHopSelect):
        layer = 'FR'
    else:
        return retriever
    if isinstance(paths,dict):
        paths = paths.get(layer,[])
    clone = copy(retriever)
    selector = copy(selector)
    project = clone.kag_project_config
    if str(selector.graph_api.project_id) != str(project.project_id):
        from kag.common.tools.graph_api.impl.openspg_graph_api import OpenSPGGraphApi
        selector.graph_api = OpenSPGGraphApi(project_id=project.project_id,host_addr=project.host_addr)
    clone.template = HopTemplate(selector, paths, question, build_node, layer)
    audits.append(clone.template)
    return clone


def canonical(relations):
    """Use one entity object per typed ID without changing cached SDK objects."""
    nodes, seen = {}, set()
    for rel in relations:
        left = rel.from_entity.type,rel.from_id
        right = rel.end_entity.type,rel.end_id
        key = left,rel.type,right
        if key in seen:
            continue
        seen.add(key)
        item = copy(rel)
        item.from_entity = nodes.setdefault(left,rel.from_entity)
        item.end_entity = nodes.setdefault(right,rel.end_entity)
        yield item


class UniqueMerger:
    def __init__(self, merger):
        self.base = merger

    def invoke(self, task, outputs, **kwargs):
        result = self.base.invoke(task,outputs,**kwargs)
        for graph in result.graphs:
            for alias, items in graph.edge_map.items():
                graph.edge_map[alias] = list(canonical(items))
        return result
