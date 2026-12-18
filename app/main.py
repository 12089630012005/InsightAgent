from pathlib import Path
import json,secrets,io,os,re
import pandas as pd
from fastapi import FastAPI,HTTPException,Depends,Request,UploadFile,File,Form
from fastapi.responses import FileResponse,JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from .db import db,init,now,audit,PG,ROOT
from .security import hash_password,verify_password,issue,user,throttle
from .data import sample,ingest,load,owned
from .agents import workflow,metrics
init()
app=FastAPI(title='InsightAgent',version='2.0.0',description='Secure retail analytical workspace with bounded agent workflow')
@app.middleware('http')
async def headers(request,call_next):
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff';response.headers['X-Frame-Options']='DENY';response.headers['Referrer-Policy']='no-referrer'
    if not request.url.path.startswith(('/docs','/redoc','/openapi.json')):
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    if request.url.path.startswith('/api/'):response.headers['Cache-Control']='no-store'
    return response
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254)
    password:str=Field(min_length=10,max_length=128)
class Query(BaseModel):
    dataset_id:str=Field(min_length=32,max_length=32)
    question:str=Field(min_length=3,max_length=1000)
    consent:bool=False
@app.get('/api/health')
def health():return {'status':'ok','database':'PostgreSQL' if PG else 'SQLite','llm_configured':bool(os.getenv('GROQ_API_KEY')),'synthetic_demo':True}
@app.post('/api/auth/register',status_code=201)
def register(body:Credentials,request:Request):
    throttle('register:'+str(request.client.host),5,60); email=body.email.strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise HTTPException(422,'Enter a valid email')
    uid=secrets.token_hex(16)
    with db(owner=uid) as c:
        if c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone():raise HTTPException(409,'Account already exists')
        c.execute('INSERT INTO users VALUES(?,?,?,?)',(uid,email,hash_password(body.password),now()));audit(c,uid,'account.registered')
    return {'token':issue(uid),'email':email}
@app.post('/api/auth/login')
def login(body:Credentials,request:Request):
    throttle('login:'+str(request.client.host),8,60)
    with db() as c:
        r=c.execute('SELECT * FROM users WHERE email=?',(body.email.strip().lower(),)).fetchone()
        if not r or not verify_password(body.password,r['password']):raise HTTPException(401,'Invalid email or password')
        c.set_owner(r['id']);audit(c,r['id'],'account.login'); return {'token':issue(r['id']),'email':r['email']}
@app.get('/api/users/me')
def me(uid=Depends(user)):
    with db() as c:
        r=c.execute('SELECT id,email,created_at FROM users WHERE id=?',(uid,)).fetchone()
        if not r:raise HTTPException(401,'Account no longer exists')
        return dict(r)
@app.get('/api/datasets')
def datasets(uid=Depends(user)):
    with db(owner=uid) as c:
        rows=c.execute('SELECT * FROM datasets WHERE owner=? ORDER BY created_at DESC',(uid,)).fetchall()
        return [dict(r)|{'quality':json.loads(r['quality'])} for r in rows]
@app.post('/api/datasets/demo',status_code=201)
def demo(uid=Depends(user)):
    throttle('demo:'+uid,3,60)
    return {'id':ingest(uid,'Retail demo · 2025–2026','synthetic',sample())}
@app.post('/api/datasets/upload',status_code=201)
async def upload(file:UploadFile=File(...),uid=Depends(user)):
    throttle('upload:'+uid,5,60); data=await file.read(8*1024*1024+1)
    if len(data)>8*1024*1024:raise HTTPException(413,'Maximum upload size is 8 MB')
    name=Path(file.filename or 'dataset.csv').name
    try:
        if name.lower().endswith('.csv'):df=pd.read_csv(io.BytesIO(data),nrows=50001)
        else:raise HTTPException(415,'CSV only; export Excel as CSV')
    except HTTPException:raise
    except Exception:raise HTTPException(422,'Could not read dataset')
    return {'id':ingest(uid,name,'upload',df)}
@app.delete('/api/datasets/{did}')
def delete(did:str,uid=Depends(user)):
    with db(owner=uid) as c:owned(c,uid,did);c.execute('DELETE FROM datasets WHERE id=? AND owner=?',(did,uid));audit(c,uid,'dataset.deleted',did)
    return {'deleted':True}
@app.get('/api/datasets/{did}/preview')
def preview(did:str,uid=Depends(user)):
    df,meta=load(uid,did);return {'columns':list(df.columns),'rows':json.loads(df.head(25).to_json(orient='records')),'quality':json.loads(meta['quality']),'source':meta['source']}
@app.get('/api/dashboard/{did}')
def dashboard(did:str,uid=Depends(user)):
    df,meta=load(uid,did);return {'name':meta['name'],'source':meta['source'],**metrics(df)}
@app.post('/api/agent/query')
def query(body:Query,uid=Depends(user)):
    throttle('analysis:'+uid,20,60)
    with db(owner=uid) as c:owned(c,uid,body.dataset_id)
    result=workflow(uid,body.dataset_id,body.question,body.consent); rid=secrets.token_hex(16);result['id']=rid
    with db(owner=uid) as c:
        c.execute('INSERT INTO runs VALUES(?,?,?,?,?,?)',(rid,uid,body.dataset_id,body.question,json.dumps(result,allow_nan=False),now()));audit(c,uid,'agent.completed',rid)
    return result
@app.get('/api/runs')
def runs(uid=Depends(user)):
    with db(owner=uid) as c:return [dict(r) for r in c.execute('SELECT id,dataset_id,question,created_at FROM runs WHERE owner=? ORDER BY created_at DESC LIMIT 100',(uid,)).fetchall()]
@app.get('/api/runs/{rid}')
def run(rid:str,uid=Depends(user)):
    with db(owner=uid) as c:
        r=c.execute('SELECT result FROM runs WHERE id=? AND owner=?',(rid,uid)).fetchone()
        if not r:raise HTTPException(404,'Report not found')
        return json.loads(r['result'])
@app.get('/api/runs/{rid}/download')
def download(rid:str,uid=Depends(user)):
    r=run(rid,uid); txt='# '+r['title']+'\n\nSource: '+r['source']+'\n\n'+r['summary']+'\n\n## Recommendations\n'+'\n'.join('- '+x for x in r['recommendations'])+'\n\n## Validation\n'+json.dumps(r['validation'],indent=2)+'\n\n## Evidence\n```json\n'+json.dumps({'chart':r['chart'],'table':r['table'],'model':r.get('model')},indent=2)+'\n```\n'
    return Response(txt,media_type='text/markdown',headers={'Content-Disposition':'attachment; filename="insight-report.md"'})
@app.get('/api/audit')
def logs(uid=Depends(user)):
    with db(owner=uid) as c:return [dict(r) for r in c.execute('SELECT action,detail,created_at FROM audit WHERE owner=? ORDER BY created_at DESC LIMIT 100',(uid,)).fetchall()]
@app.delete('/api/users/me')
def delete_account(uid=Depends(user)):
    with db(owner=uid) as c:c.execute('DELETE FROM users WHERE id=?',(uid,))
    return {'deleted':True}
@app.get('/')
def home():
    build=ROOT/'static'/'react'/'index.html'
    return FileResponse(build if build.exists() else ROOT/'static'/'index.html')
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
