"""Run against a disposable migrated PostgreSQL DB; never production."""
import os,secrets,psycopg
from fastapi.testclient import TestClient
from app.main import app
from app.db import db,PG
assert PG and os.environ.get('INSIGHT_MANAGED_SCHEMA')=='1'
c=TestClient(app)
def auth():
 email=secrets.token_hex(8)+'@example.com'
 r=c.post('/api/auth/register',json={'email':email,'password':'long-test-password-123'});assert r.status_code==201,r.text
 return email,{'Authorization':'Bearer '+r.json()['token']}
email,a=auth();_,b=auth()
uid=c.get('/api/users/me',headers=a).json()['id'];other=c.get('/api/users/me',headers=b).json()['id']
r=c.post('/api/datasets/demo',headers=a);assert r.status_code==201,r.text
did=r.json()['id'];r=c.post('/api/agent/query',headers=a,json={'dataset_id':did,'question':'Top 5 categories by revenue'});assert r.status_code==200,r.text
assert c.get('/api/dashboard/'+did,headers=b).status_code==404
with db(owner=other,readonly=True) as d: assert d.execute('SELECT COUNT(*) AS n FROM sales').fetchone()['n']==0
with db(owner=uid,readonly=True) as d: assert d.execute('SELECT COUNT(*) AS n FROM sales').fetchone()['n']>0
with psycopg.connect(os.environ['ANALYTICS_DATABASE_URL']) as d:
 try:d.execute('DELETE FROM sales');raise AssertionError('Reader could write')
 except psycopg.errors.InsufficientPrivilege:pass
r=c.post('/api/auth/login',json={'email':email,'password':'long-test-password-123'});assert r.status_code==200,r.text
assert c.delete('/api/users/me',headers=a).status_code==200
assert c.delete('/api/users/me',headers=b).status_code==200
print('PostgreSQL RLS, migration, reader role, login, query and account deletion passed.')
