"""Offline tests. Execute inside the pinned KAG server with Python 3."""
import asyncio
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
try:
    from kag.solver.pipeline import graph_planner as g
except ImportError:
    import graph_planner as g
from kag.interface import RetrieverOutput


def node(n, name, ns="Example", label="Asset"):
    return (str(n), name, ns + "." + label)


def group(ns, project):
    store = dict(uri='bolt://example', database=ns.lower(), user='u', password='p')
    return NS(name='test',kag_project_config=NS(project_id=project,namespace=ns),
              kag_config=NS(all_config={'graph_store':store}))


class Check(unittest.TestCase):
    def test_request_model(self):
        from kag.solver.executor.retriever.kag_model_hybrid_executor import (
            KAGModelHybridRetrievalExecutor as Child, KAGHybridRetrievalExecutor as Parent)
        model, custom = object(), object()
        with patch.object(Parent, "__init__", return_value=None) as init:
            Child([], None, None, model)
            self.assertIs(init.call_args.kwargs["context_select_llm"], model)
            Child([], None, None, model, context_select_llm=custom)
            self.assertIs(init.call_args.kwargs["context_select_llm"], custom)

    def test_core_entities(self):
        from kag.builder.component.extractor.knowledge_unit_extractor import normalize_core_entities as norm
        self.assertEqual(norm("A,B"), "A,B")
        self.assertEqual(norm(["A", {"name": " B "}, {}, None]), "A,B")
        self.assertEqual(norm(None), "")

    def test_plan_validation(self):
        self.assertEqual(g.parse_plan('text {"paths":[0,0,1,-1,99,true]}',2),[0,1])
        for case in ['bad','{"paths":[null,"0"]}','{"paths":[]}',None]:
            self.assertEqual(g.parse_plan(case,1),[])
        self.assertEqual(g.parse_plan('<think>{"paths":[0]}</think>{"paths":[1]}',2),[1])
        self.assertEqual(g.logical_node('无实体',[]).operator,'Retriever')

    def test_alternate_client(self):
        self.assertEqual(g.select_paths(lambda prompt:'{"paths":[0]}','x',
            [((node(1,'head'),'feeds',node(2,'tail')),)]),[0])

    def test_boundaries(self):
        with patch.dict(g.os.environ, {'KAG_GRAPH_MAX_HOPS':'999'}):
            self.assertEqual(g.limit('KAG_GRAPH_MAX_HOPS',4,1,8),8)
        with patch.dict(g.os.environ, {'KAG_GRAPH_MAX_HOPS':'invalid'}):
            self.assertEqual(g.limit('KAG_GRAPH_MAX_HOPS',4,1,8),4)
        self.assertFalse(g.supported({'database':'missing'}))

    def test_typed_reverse_traversal(self):
        nodes = [node(i,'item'+str(i),label='Type'+str(i)) for i in range(5)]
        def fetch(ids):
            for i in ids:
                for j in (i-1,i+1):
                    if j in range(5):
                        yield i,j,'links',[nodes[min(i,j)],nodes[max(i,j)]]
        for depth in [1,2,3,4,6]:
            paths=g.traverse('item4 links',[4],fetch,depth)
            self.assertEqual(max(map(len,paths)),min(depth,4))
            self.assertEqual(g.relation(paths[0][0]).from_type,'Example.Type3')
            self.assertEqual(g.logical_node('item4',paths[0]).operator,'Retriever')

    def test_isolation_and_recovery(self):
        observed=[]
        class Executor:
            retrievers=[group('North',7),group('South',9)]
            async def ainvoke(self,q,task,ctx,**kw):
                self_ns = self.retrievers[0].kag_project_config.namespace
                assert len(self.retrievers)==1 and task.arguments['logic_form_node'].operator=='Retriever'
                observed.append(self_ns)
                task.update_result(RetrieverOutput())
        async def generate(q,ctx,**kw):
            return [t.result.summary for t in ctx.gen_task()]
        pipe=NS(planner=NS(llm=None),empty_plan_fallback=NS(executors=[Executor()],generator=NS(ainvoke=generate)))
        def paths(store,ns,question):
            assert store['database']==ns.lower()
            return [((node(1,'Beacon',ns),'in',node(2,ns,ns)),)]
        with patch.object(g,"open_plan",return_value=[]),patch.object(g,'candidates',side_effect=paths),patch.object(g,'select_paths',return_value=[]):
            answers=asyncio.run(g.run(pipe,'Beacon in which zone?'))
        self.assertEqual(observed,['North','South'])
        # Without a native hit, even a valid plan must never be labeled verified.
        self.assertEqual(len(answers),2)
        self.assertFalse(any(answers))

    def test_no_native_evidence_no_hit(self):
        from kag.solver.pipeline import native_hops as h
        a,b,c = [node(i,'unit'+str(i)) for i in range(3)]
        path=((a,'near',b),(b,'next',c))
        for layer,func in [('SPG','exact'),('FR','free')]:
            adapter=h.HopTemplate(None,[path],'unit0',g.logical_node,layer)
            with patch.object(h,func,return_value=(None,'miss')) as lookup:
                result=adapter.invoke('unit0',[g.logical_node('unit0',path)])
            self.assertEqual(result.get_all_spo(),[])
            self.assertEqual(lookup.call_count,1)

    def test_direction_and_shared_prefix(self):
        from kag.solver.pipeline import native_hops as h
        a,b,c = [node(i,'unit'+str(i)) for i in range(3)]
        path=((b,'near',a),(b,'next',c))
        self.assertEqual([rev for _,rev,_ in h.steps(path,'unit0')],[True,False])
        out=[g.relation(e) for e in path]
        adapter=h.HopTemplate(None,[path,path],'unit0',g.logical_node,'SPG')
        with patch.object(h,'exact',side_effect=[(r,'schema') for r in out]) as fn:
            graph=adapter.invoke('unit0',[g.logical_node('unit0',path)])
        self.assertEqual({r.type for r in graph.get_all_spo()},{"near","next"})
        self.assertEqual(len(graph.get_all_entity()),3)
        self.assertEqual(fn.call_count,2)
        self.assertFalse(h.matches(out[0],(a,'near',b)))
        self.assertFalse(h.matches(out[0],(b,'near',node(0,'unit0',ns='Other'))))

    def test_registered_and_unregistered(self):
        from kag.solver.pipeline import native_hops as h
        from unittest.mock import Mock
        a,b=node(1,'One'),node(2,'Two')
        edge=(a,'uses',b)
        sel=Mock()
        sel.graph_api.schema.spo_en={'Asset_uses_Asset'}
        r=g.relation(edge)
        sel.match_spo.return_value=[r]
        self.assertEqual(h.exact(sel,None,a,False,edge),(r,'schema'))
        sel.recall_one_graph.assert_not_called()
        sel.match_spo.side_effect=[[],[r]]
        self.assertEqual(h.exact(sel,None,a,False,edge),(r,'expand'))
        sel.graph_api.schema.spo_en=set()
        sel.match_spo.side_effect=None
        self.assertEqual(h.exact(sel,None,b,True,edge),(r,'expand'))
        self.assertEqual(sel.recall_one_graph.call_args.args[2],['o.id in $anchor'])
        self.assertEqual(sel.recall_one_graph.call_args.kwargs['anchor'],'["2"]')

    def test_neighbor_only_on_verified_triple(self):
        from kag.solver.pipeline import native_hops as h
        from unittest.mock import Mock
        a,b=node(1,'One'),node(2,'Two')
        edge=(a,'uses',b)
        sel=Mock()
        r=g.relation(edge)
        sel.match_spo.return_value=[]
        sel.recall_graph_data_from_knowledge_base.return_value=[NS(in_relations={'uses':[r]})]
        self.assertEqual(h.free(sel,None,b,True,edge),(r,'neighbor'))
        self.assertEqual(h.free(sel,None,b,True,(a,'owns',b)),(None,'miss'))

    def test_merger_preserves_sources(self):
        from kag.solver.pipeline import native_hops as h
        from kag.interface import KgGraph
        a,b=node(1,'One'),node(2,'Two')
        src=[g.relation((a,'uses',b)),g.relation((a,'uses',b)),g.relation((b,'uses',a))]
        graph=KgGraph()
        graph.edge_map['p']=src
        base=NS(invoke=lambda *a: NS(graphs=[graph]))
        out=h.UniqueMerger(base).invoke(None,[])
        self.assertEqual(len(out.graphs[0].get_all_spo()),2)
        self.assertEqual(len(src),3)

    def test_avoid_unsupported_detour(self):
        a,b,c,d,e=[node(i,n) for i,n in enumerate(['North','Lake','Hill','River','South'])]
        direct=((a,'routes',b),(b,'uses',c))
        detour=(direct[0],(b,'via',d),(d,'uses',e))
        self.assertEqual(g.shortest_supported('North routes uses',detour,[direct,detour]),direct)
        self.assertEqual(g.shortest_supported('North routes via River uses',detour,[direct,detour]),detour)
        other=(direct[0],(b,'uses',e))
        self.assertEqual(g.shortest_supported('North routes uses',detour,[direct,other]),detour)

    def test_alias_id_and_width(self):
        from kag.solver.pipeline.retrieval_perf import build_table,lookup
        data=build_table([('x','T90','"Sierra"'),('y','P“Delta”','"P“Delta”"'),('z','alt','"Sierra dock"')])
        self.assertEqual(lookup(data,'sierra dock',2),['z','x'])
        self.assertEqual(lookup(data,'delta',1),['y'])
        self.assertEqual(lookup(data,'t90',4),['x'])
        self.assertEqual(lookup(data,'no hit',1),[])

    def test_vector_request_isolation(self):
        from kag.solver.pipeline.retrieval_perf import Vectors
        from concurrent.futures import ThreadPoolExecutor
        calls=[]
        def embed(self,text):
            calls.append(text)
            return [0.5]
        cls=type('OpenAIVectorizeModel',(),{'vectorize':embed,'client':NS(base_url='local',api_key=None),'model':'test'})
        v=Vectors()
        source=NS(vectorize_model=cls())
        a,b=v.attach(source),v.attach(source)
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda x:x.vectorize_model.vectorize('echo'),[a,b]))
        self.assertEqual(calls,['echo'])
        self.assertIsNot(results[0],results[1])
        self.assertEqual(v.saved,1)
        Vectors().attach(source).vectorize_model.vectorize('echo')
        self.assertEqual(calls,['echo','echo'])

    def test_prefer_actual_neighbor(self):
        from kag.solver.pipeline import native_hops as h
        from unittest.mock import Mock
        a,b=node(1,'One'),node(2,'Two')
        edge=(a,'owns',b)
        selector=Mock()
        match=g.relation(edge)
        selector.recall_graph_data_from_knowledge_base.return_value=[NS(out_relations={'owns':[match]})]
        self.assertEqual(h.free(selector,None,a,False,edge),(match,'neighbor'))
        selector.match_spo.assert_not_called()
        selector.recall_graph_data_from_knowledge_base.return_value=[]
        selector.match_spo.return_value=[]
        self.assertEqual(h.free(selector,None,a,False,edge),(None,'miss'))
        selector.match_spo.assert_called_once()

    def test_qwen_request_copy(self):
        import ollama
        from kag.solver.pipeline.retrieval_perf import quick_model
        client=ollama.Client(host='http://localhost')
        try:
            base=NS(llm_client=NS(client=client,model='qwen3.5:test'))
            with patch.object(client,'_request',return_value={}) as call:
                clone=quick_model(base,'llm_client','ANSWER')
                clone.llm_client.client.chat(model='qwen3.5:test',messages=[dict(role='user',content='hello')])
                self.assertFalse(call.call_args.kwargs['json']['think'])
                self.assertIsNot(clone.llm_client.client,client)
                self.assertIs(base.llm_client.client,client)
        finally:
            client._client.close()
    def test_real_sdk_vectorizer(self):
        from kag.solver.pipeline.retrieval_perf import Vectors
        from kag.common.vectorize_model.openai_model import OpenAIVectorizeModel
        v=OpenAIVectorizeModel(base_url='http://localhost:11434/v1',model='test-vector',api_key='local-test')
        cache=Vectors()
        with patch.object(v,'vectorize',return_value=[0.5]) as fn:
            first=cache.attach(NS(vectorize_model=v))
            second=cache.attach(NS(vectorize_model=v))
            self.assertEqual(first.vectorize_model.vectorize('word'),[0.5])
            self.assertEqual(second.vectorize_model.vectorize('word'),[0.5])
            fn.assert_called_once()

class NativeLookupTests(unittest.TestCase):
    def test_terms(self):
        from kag.solver.pipeline import native_lookup as n
        self.assertTrue({'a-19','A-19','中转站'}.issubset(n.terms('查询A-19在哪个中转站？')))
        self.assertIsNone(n.terms('x'*129))
        self.assertIn('a'*64,n.terms('查询'+'a'*64))

    def test_query_escaping(self):
        from kag.solver.pipeline import native_lookup as n
        self.assertNotIn('*',n.lucene('aaa OR *:* +field:x'))
        self.assertIn('"站点"',n.lucene('那个站点的名称'))
        self.assertEqual(n.active(None,['Space.Bad`Label']),[])

    def test_project_boundary(self):
        from kag.solver.pipeline import native_lookup as n
        with self.assertRaises(ValueError):
            n.locate(None,{},'A',['B.Asset'],'word',8,'',None)

    def test_missing_index_fallback(self):
        from kag.solver.pipeline import native_lookup as n
        with patch.object(n,'active',return_value=['Z.Record']),patch.object(n,'catalog',return_value=({},None)):
            self.assertEqual(n.locate(None,{},'Z',['Z.Record'],'word',8,'',lambda *args:['legacy']),['legacy'])

    def test_query_construction(self):
        from kag.solver.pipeline import native_lookup as n
        l='Z.Record'
        r={'state':'ONLINE','name':'ft'}
        with patch.object(n,'active',return_value=[l]),patch.object(n,'catalog',return_value=({(l,'id'):r,(l,'name'):r},r)):
            stmt,params=n.prepare(None,[l],'A123',8,g.SEEDS)
            self.assertNotIn('A123',stmt)
            self.assertIn('A123',params['ids'])
            self.assertIn('"A123"',params['names'])
            self.assertEqual(stmt.count('USING RANGE INDEX'),2)
            self.assertIn('db.index.fulltext.queryNodes',stmt)


class A3Tests(unittest.TestCase):
    def test_identity(self):
        from kag.solver.pipeline.self_cognition_pipeline import identity_only
        for q in ['你是谁？','请介绍一下你自己','你的官网是什么？','What can you do?','你能做什么？']:
            self.assertTrue(identity_only(q),q)
        for q in ['你是谁？同时请查某个项目','介绍','你能做什么决策？','不是','who are you helping?','介绍一下蓝色设备','你能帮我查下政策吗？']:
            self.assertFalse(identity_only(q),q)

    def test_metadata(self):
        from kag.solver.pipeline import native_lookup as nl
        from unittest.mock import Mock
        tx=Mock()
        tx.run.return_value.value.return_value=['Z.Node']
        store=dict(uri='bolt://test',database='one',user='u')
        def query(s):
            return nl.metadata(tx,s,'Z','SHOW',[])
        nl.invalidate(store,'Z')
        with patch.object(nl,'descriptor',return_value=(('Z.Node',),'ft')),patch.dict(g.os.environ,{'KAG_METADATA_TTL':'30'}):
            self.assertFalse(query(store)[1])
            self.assertTrue(query(store)[1])
            for field in ['uri','database','user']:
                other={**store,field:'other'}
                nl.invalidate(other,'Z')
                self.assertFalse(query(other)[1])
            nl.invalidate(store,'Z')
            self.assertFalse(query(store)[1])
            with patch.object(nl,'monotonic',return_value=10**12):
                self.assertFalse(query(store)[1])
            with patch.dict(g.os.environ,{'KAG_METADATA_TTL':'0'}):
                self.assertFalse(query(store)[1])
                self.assertFalse(query(store)[1])

    def test_metadata_incomplete(self):
        from kag.solver.pipeline import native_lookup as nl
        from unittest.mock import Mock
        tx=Mock()
        tx.run.return_value.value.return_value=['Z.Node']
        with patch.object(nl,'descriptor',return_value=None):
            for _ in range(2):
                self.assertFalse(nl.metadata(tx,{},'Z','SHOW',[])[1])
        tx.run.return_value.value.return_value=['K.Node']
        with self.assertRaises(ValueError):
            nl.metadata(tx,{},'Z','SHOW',[])

class IndependentTests(unittest.TestCase):
    def test_typed_paths(self):
        a,b,c = [node(i,'record'+str(i)) for i in range(3)]
        p=((a,'near',b),(b,'inside',c))
        plans={'SPG':[p],'FR':[p]}
        first=NS(layer='SPG',hits={p[0]:1})
        second=NS(layer='FR',hits={p[1]:1})
        self.assertEqual(g.verified(plans,[first,second]),{})
        second.hits[p[0]]=1
        self.assertEqual(g.verified(plans,[first,second]),{p:{'FR'}})
        first.hits[p[1]]=1
        self.assertEqual(g.verified(plans,[first,second]),{p:{'FR','SPG'}})
        other=((node(0,'record0','Other'),'near',b),)
        self.assertFalse(g.verified({'SPG':[other]},[first]))

    def test_incomplete_native_walk(self):
        from kag.solver.pipeline import native_hops as h
        a,b,c = [node(i,'record'+str(i)) for i in range(3)]
        p=((a,'near',b),(b,'inside',c))
        adapter=h.HopTemplate(None,[p],'record0',g.logical_node,'FR')
        with patch.object(h,'free',side_effect=[(g.relation(p[0]),'neighbor'),(None,'miss')]):
            self.assertFalse(adapter.invoke('record0',[g.logical_node('record0',p)]).get_all_spo())
        self.assertFalse(adapter.hits)

    def test_different_verified_paths(self):
        a,b,c = [node(i,'record'+str(i)) for i in range(3)]
        p,q=((a,'near',b),),((a,'near',c),)
        plans={'SPG':[p],'FR':[q]}
        self.assertEqual(g.verified(plans,[NS(layer=k,hits={v[0][0]:1}) for k,v in plans.items()]),
                         {p:{'SPG'},q:{'FR'}})

    def test_dense_and_offline(self):
        a,b,c = [node(i,'record'+str(i)) for i in range(3)]
        p,q=((a,'near',b),),((a,'near',c),)
        model=NS(vectorize=lambda texts:[[1.,0.],[0.,1.],[1.,0.]])
        group=[NS(vectorize_model=model)]
        with patch.object(g,'_candidates',return_value=[p,q]):
            self.assertEqual(g.open_plan({},'Example','record0 near',group),[q])
            model.vectorize=lambda texts:None
            self.assertEqual(g.open_plan({},'Example','record0 near',group),[p])
            self.assertEqual(g.open_plan({},'Example','record0',group),[])

    def test_role_collision(self):
        a,b,c,d = [node(i,n) for i,n in enumerate(['Aa','Bb','Cc','near'])]
        p,q=((c,'uses',d),),((a,'near',b),)
        self.assertEqual(g.resolve_roles('Aa near',[p],[q]),[])
        self.assertEqual(g.resolve_roles('Aa near Cc',[p],[q]),[p])


class AdaptiveTests(unittest.TestCase):
    def test_terminal_cue(self):
        a,b,c = [node(i,n) for i,n in enumerate(['Alpha','Beta','Gamma'])]
        p=((a,'near',b),(c,'supports',b))
        self.assertTrue(g.strong_plan('Who supports Alpha?', [p],True))
        self.assertFalse(g.strong_plan('Who supports Alpha?', [p],False))
        self.assertFalse(g.strong_plan('Who supports Alpha and Beta?', [p],True))
        self.assertFalse(g.strong_plan('Alpha?', [p],True))
        self.assertFalse(g.strong_plan('Who supports Alpha?', [p,p],True))

    def test_isolated_layers(self):
        group=[NS(name=k,ppr_chunk_retriever_tool=object()) for k in g.LAYERS]
        for layers in ['S','F','D','SF','SD','FD','SFD']:
            result=list(g.route_group(group,layers,{},False))
            self.assertEqual(set(layers),{g.LAYERS[r.name] for r in result})
            for r in result:
                if g.LAYERS[r.name]=='F':
                    self.assertFalse(r.ppr_chunk_retriever_tool.invoke().chunks)
                    self.assertIsNot(r,group[1])
        self.assertNotIsInstance(group[1].ppr_chunk_retriever_tool,g.GraphOnly)
        self.assertEqual(list(g.route_group(group,'SFD',{'SPG':[],'FR':[]},True)),[group[2]])

    def test_rollback(self):
        with patch.dict(g.os.environ,{'KAG_ADAPTIVE_RETRIEVAL':'0'}):
            self.assertEqual(g.policy(),'legacy')

    def test_failed_selector(self):
        a,b=node(1,'Delta'),node(2,'Kappa')
        with patch.object(g,'select_paths',side_effect=TimeoutError):
            result,confident=g.select_spg(None,'Delta near', [((a,'near',b),)])
        self.assertFalse(confident)
        self.assertTrue(result)


class DocumentTests(unittest.TestCase):
    def test_prompt_is_request_scoped(self):
        prompt=type('ReferGeneratorPrompt',(),{})()
        prompt.template='original'
        prompt.language='zh'
        caller=NS(with_ref_prompt=prompt,enable_ref=True)
        clone=g.grounded_documents(caller)
        self.assertEqual(caller.with_ref_prompt.template,'original')
        self.assertIn('$ref',clone.with_ref_prompt.template)
        self.assertIn('$query',clone.with_ref_prompt.template)
        self.assertIsNot(clone.with_ref_prompt,prompt)
        custom=NS(with_ref_prompt=NS(),enable_ref=True)
        self.assertIs(g.grounded_documents(custom),custom)

unittest.main()
