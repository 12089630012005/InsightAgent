import os,tempfile,unittest,secrets
temp=tempfile.TemporaryDirectory()
os.environ['INSIGHT_DATA_DIR']=temp.name
os.environ.pop('DATABASE_URL',None)
os.environ.pop('GROQ_API_KEY',None)
from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def account():
    r=client.post('/api/auth/register',json={'email':secrets.token_hex(6)+'@test.local','password':'secure-password-123'})
    assert r.status_code==201,r.text
    return {'Authorization':'Bearer '+r.json()['token']}
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=account();cls.b=account();cls.did=client.post('/api/datasets/demo',headers=cls.a).json()['id']
    def test_unauthenticated(self):
        self.assertEqual(client.get('/api/datasets').status_code,401)
    def test_dashboard_and_isolation(self):
        r=client.get('/api/dashboard/'+self.did,headers=self.a)
        self.assertEqual(r.status_code,200);self.assertGreater(r.json()['revenue'],0)
        self.assertEqual(client.get('/api/dashboard/'+self.did,headers=self.b).status_code,404)
        self.assertEqual(client.delete('/api/datasets/'+self.did,headers=self.b).status_code,404)
    def test_agent_security_and_report(self):
        body={'dataset_id':self.did,'question':'Compare revenue between 2026-10 and 2026-11'}
        r=client.post('/api/agent/query',json=body,headers=self.a)
        self.assertEqual(r.status_code,200,r.text);result=r.json()
        self.assertEqual(result['validation']['status'],'passed')
        self.assertIn('2026-10',result['title'])
        self.assertEqual(client.get('/api/runs/'+result['id'],headers=self.b).status_code,404)
        self.assertEqual(client.get('/api/runs/'+result['id']+'/download',headers=self.a).status_code,200)
        self.assertEqual(client.post('/api/agent/query',headers=self.a,json=body|{'question':'DROP table sales'}).status_code,422)
        self.assertEqual(client.post('/api/agent/query',headers=self.b,json=body).status_code,404)
    def test_models(self):
        for question in ['Forecast next 30 days','Segment customers','Identify unusual sales days']:
            r=client.post('/api/agent/query',headers=self.a,json={'dataset_id':self.did,'question':question});self.assertEqual(r.status_code,200,r.text);self.assertIn('model',r.json())
    def test_csv(self):
        bad=client.post('/api/datasets/upload',headers=self.a,files={'file':('bad.csv',b'a,b\n1,2','text/csv')})
        self.assertEqual(bad.status_code,422)
        raw=b'sale_date,category,region,customer_id,quantity,revenue\n2026-10-01,Books,West,C1,2,100\n2026-10-01,Books,West,C1,2,100\ninvalid,Books,West,C2,2,100'
        r=client.post('/api/datasets/upload',headers=self.a,files={'file':('test.csv',raw,'text/csv')});self.assertEqual(r.status_code,201,r.text)
        p=client.get('/api/datasets/'+r.json()['id']+'/preview',headers=self.a).json()
        self.assertEqual(p['quality']['valid_rows'],1);self.assertEqual(p['quality']['excluded_rows'],2)
    def test_delete_account_revokes_token(self):
        h=account();self.assertEqual(client.delete('/api/users/me',headers=h).status_code,200);self.assertEqual(client.get('/api/datasets',headers=h).status_code,401)
    def test_headers(self):
        r=client.get('/');self.assertEqual(r.status_code,200);self.assertIn("frame-ancestors 'none'",r.headers['content-security-policy'])
if __name__=='__main__':unittest.main()
