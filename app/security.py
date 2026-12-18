import hashlib,hmac,os,secrets,time,threading
import jwt
from fastapi import HTTPException,Request
from .db import DATA, db

def get_secret():
    key=os.environ.get('JWT_SECRET')
    if key:
        if len(key)<32: raise RuntimeError('JWT_SECRET must have at least 32 characters')
        return key
    if os.getenv('INSIGHT_MANAGED_SCHEMA')=='1':raise RuntimeError('Managed deployments require JWT_SECRET')
    path=DATA/'jwt.key'
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f: f.write(secrets.token_hex(32))
    except FileExistsError: pass
    return path.read_text().strip()
SECRET=get_secret()
def hash_password(password):
    salt=secrets.token_hex(16); digest=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(); return salt+':'+digest

def verify_password(password,stored):
    salt,digest=stored.split(':',1)
    return hmac.compare_digest(hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(),digest)

def issue(uid): return jwt.encode({'sub':uid,'iat':int(time.time()),'exp':int(time.time())+3600,'iss':'insightagent','aud':'insightagent-api'},SECRET,algorithm='HS256')
def user(request:Request):
    auth=request.headers.get('Authorization','')
    try:
        if not auth.startswith('Bearer '): raise ValueError()
        uid=jwt.decode(auth[7:],SECRET,algorithms=['HS256'],audience='insightagent-api',issuer='insightagent',options={'require':['sub','exp','iat']})['sub']
        with db() as c:
            if not c.execute('SELECT id FROM users WHERE id=?',(uid,)).fetchone(): raise ValueError()
        return uid
    except (ValueError,jwt.PyJWTError): raise HTTPException(401,'Please sign in again')

_lock=threading.Lock(); _limits={}
def throttle(key,limit=20,window=60):
    now=time.monotonic()
    with _lock:
        if len(_limits)>10000:
            for k in list(_limits):
                if not _limits[k] or _limits[k][-1]<now-window: _limits.pop(k,None)
        if len(_limits)>10000 and key not in _limits: raise HTTPException(429,'Rate limit exceeded')
        hits=[x for x in _limits.get(key,[]) if x>now-window]
        if len(hits)>=limit: raise HTTPException(429,'Too many requests; try again shortly')
        _limits[key]=hits+[now]
