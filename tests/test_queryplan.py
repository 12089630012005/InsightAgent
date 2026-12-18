import unittest,os
from unittest.mock import patch,Mock
from pydantic import ValidationError
from test_app import client,account
from app.queryplan import QueryPlan,compile_query,get_plan
class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=account();cls.b=account()
        csv=b'sale_date,category,region,customer_id,quantity,revenue\n2026-10-01,Books,West,C1,2,100\n2026-10-02,Books,West,C2,3,150\n2026-10-03,Books,East,C1,4,300\n2026-11-01,Music,West,C3,5,700'
        cls.did=client.post('/api/datasets/upload',headers=cls.a,files={'file':('fixture.csv',csv)}).json()['id']
    def ask(self,q,**kw):
        return client.post('/api/agent/query',headers=self.a,json={'dataset_id':self.did,'question':q,**kw})
    def test_graph_and_aggregate(self):
        r=self.ask('Top 5 categories by revenue in West')
        self.assertEqual(r.status_code,200,r.text);d=r.json()
        self.assertEqual(d['engine'],'LangGraph')
        self.assertEqual(d['table'],[{'category':'Music','value':700.0},{'category':'Books','value':250.0}])
        self.assertIn('SQL groups checked against independent Pandas aggregation',d['validation']['checks'])
        self.assertEqual(d['trace'][0]['agent'],'Supervisor Agent')
    def test_date_and_quantity(self):
        r=self.ask('Total units by region from 2026-10-01 to 2026-10-31')
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['table'],[{'region':'West','value':5.0},{'region':'East','value':4.0}])
    def test_provider_mock_end_to_end(self):
        response=Mock();response.json.return_value={'choices':[{'message':{'content':'{"metric":"transactions","dimensions":["region"],"limit":5}'}}]}
        with patch.dict(os.environ,{'GROQ_API_KEY':'mock-not-real'}),patch('httpx.post',return_value=response) as call:
            r=self.ask('Top 5 regions by transactions',consent=True)
            self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()['routing'],'Groq typed planner')
            self.assertEqual(r.json()['table'],[{'region':'West','value':3.0},{'region':'East','value':1.0}])
            self.assertNotIn('C1',str(call.call_args.kwargs['json']))
    def test_invalid_provider_fallback(self):
        response=Mock();response.json.return_value={'choices':[{'message':{'content':'{"metric":"DROP TABLE sales"}'}}]}
        with patch.dict(os.environ,{'GROQ_API_KEY':'mock'}),patch('httpx.post',return_value=response):
            p,mode=get_plan('Top 5 categories by revenue',True);self.assertEqual(p.metric,'revenue');self.assertIn('invalid',mode)
    def test_no_consent(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':'mock'}),patch('httpx.post') as call:
            self.ask('Top 5 categories by revenue',consent=False);call.assert_not_called()
    def test_injection_bound(self):
        bad="West' OR 1=1 --"
        sql,params=compile_query(QueryPlan(region=bad,dimensions=['category']),'owner','dataset')
        self.assertNotIn(bad,sql);self.assertIn(bad,params)
        for plan in [{'metric':'revenue; DROP TABLE sales'},{'limit':101},{'dimensions':['password']},{'sql':'SELECT * FROM users'}]:
            with self.assertRaises(ValidationError):QueryPlan.model_validate(plan)
    def test_tenant(self):
        r=client.post('/api/agent/query',headers=self.b,json={'dataset_id':self.did,'question':'Top 5 categories by revenue'})
        self.assertEqual(r.status_code,404)
