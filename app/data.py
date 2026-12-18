import json, secrets, io
import pandas as pd
import numpy as np
from .db import db, now, audit
from fastapi import HTTPException
COLS=['sale_date','category','region','customer_id','quantity','revenue']
def sample():
    rng=np.random.default_rng(42); rows=[]
    for d in pd.date_range('2025-01-01','2026-11-30'):
        for cat,price in [('Electronics',3600),('Clothing',950),('Home goods',1800),('Grocery',450)]:
            for _ in range(int(rng.integers(2,6))):
                q=int(rng.integers(1,5)); factor=.73 if d.month==11 and d.year==2026 and cat=='Electronics' else 1
                rows.append([d.strftime('%Y-%m-%d'),cat,rng.choice(['West','South','North','East']),f'C{rng.integers(1,241):03}',q,round(q*price*rng.uniform(.8,1.2)*factor,2)])
    return pd.DataFrame(rows,columns=COLS)
def clean(df):
    df=df.copy(); df.columns=[str(x).strip().lower() for x in df.columns]
    if len(df.columns)!=len(set(df.columns)) or not set(COLS).issubset(df.columns): raise HTTPException(422,'Required unique columns: '+', '.join(COLS))
    if len(df)>50000: raise HTTPException(413,'Maximum 50,000 rows')
    df=df[COLS].copy(); original=len(df); missing=int(df.isna().sum().sum()); duplicates=int(df.duplicated().sum()); df=df.drop_duplicates()
    dates=pd.to_datetime(df.sale_date,errors='coerce',utc=True); df['sale_date']=dates.dt.strftime('%Y-%m-%d')
    for c in ('category','region','customer_id'):
        df[c]=df[c].astype('string').str.strip(); df.loc[df[c].str.len().fillna(0).eq(0)|df[c].str.len().fillna(0).gt(100),c]=pd.NA
    for c in ('quantity','revenue'): df[c]=pd.to_numeric(df[c],errors='coerce')
    df=df.dropna(); df=df[np.isfinite(df.quantity)&np.isfinite(df.revenue)&(df.quantity>=0)&(df.quantity<=1000000)&(df.quantity%1==0)&(df.revenue>=0)&(df.revenue<=1e12)]
    df['quantity']=df.quantity.astype(int); df['revenue']=df.revenue.astype(float)
    if df.empty: raise HTTPException(422,'No valid rows remain after validation')
    return df,{'original_rows':original,'valid_rows':len(df),'missing_cells':missing,'duplicate_rows':duplicates,'excluded_rows':original-len(df),'policy':'Exact duplicates removed; rows with invalid/missing required fields excluded; input file is not overwritten.'}
def ingest(owner,name,source,df):
    df,quality=clean(df); did=secrets.token_hex(16)
    with db(owner=owner) as c:
        c.execute('INSERT INTO datasets VALUES(?,?,?,?,?,?)',(did,owner,name[:100],source,json.dumps(quality),now()))
        c.many('INSERT INTO sales VALUES(?,?,?,?,?,?,?,?)',[(secrets.token_hex(16),did,*row) for row in df.itertuples(index=False,name=None)])
        audit(c,owner,'dataset.created',did)
    return did

def owned(c,owner,did):
    r=c.execute('SELECT * FROM datasets WHERE id=? AND owner=?',(did,owner)).fetchone()
    if not r: raise HTTPException(404,'Dataset not found')
    return dict(r)

def load(owner,did):
    with db(owner=owner,readonly=True) as c:
        meta=owned(c,owner,did); rows=c.execute('SELECT sale_date,category,region,customer_id,quantity,revenue FROM sales WHERE dataset_id=?',(did,)).fetchall()
    return pd.DataFrame([dict(r) for r in rows],columns=COLS),meta
