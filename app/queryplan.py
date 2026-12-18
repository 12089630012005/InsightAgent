"""Typed, bounded analytics DSL. The LLM never supplies SQL."""
from typing import Literal
from datetime import date
import os, re, json
from pydantic import BaseModel, Field, ConfigDict, model_validator
from fastapi import HTTPException
from .db import db
from .data import owned
Metric=Literal['revenue','quantity','transactions','customers','average_revenue']
Dimension=Literal['category','region','month','day']
class QueryPlan(BaseModel):
    model_config=ConfigDict(extra='forbid')
    metric: Metric='revenue'
    dimensions: list[Dimension]=Field(default_factory=list,max_length=2)
    start: date|None=None
    end: date|None=None
    category: str|None=Field(default=None,max_length=100)
    region: str|None=Field(default=None,max_length=100)
    direction: Literal['asc','desc']='desc'
    limit: int=Field(default=20,ge=1,le=100)
    @model_validator(mode='after')
    def valid(self):
        if len(set(self.dimensions))!=len(self.dimensions):raise ValueError('Duplicate dimensions')
        if self.start and self.end and self.start>self.end:raise ValueError('Invalid date interval')
        return self

METRICS={'revenue':'SUM(revenue)','quantity':'SUM(quantity)','transactions':'COUNT(*)','customers':'COUNT(DISTINCT customer_id)','average_revenue':'AVG(revenue)'}
DIMENSIONS={'category':'category','region':'region','month':'substr(sale_date,1,7)','day':'sale_date'}
def compile_query(plan:QueryPlan,owner,did):
    dims=plan.dimensions
    expr=[DIMENSIONS[d]+' AS '+d for d in dims]
    sql='SELECT '+', '.join(expr+[METRICS[plan.metric]+' AS value'])+' FROM sales WHERE dataset_id=? AND EXISTS (SELECT 1 FROM datasets WHERE id=sales.dataset_id AND owner=?)'
    args=[did,owner]
    for key,col,op in [('start','sale_date','>='),('end','sale_date','<='),('category','category','='),('region','region','=')]:
        v=getattr(plan,key)
        if v is not None:sql+=' AND '+col+op+'?';args.append(str(v))
    if dims:sql+=' GROUP BY '+', '.join(DIMENSIONS[d] for d in dims)
    sql+=' ORDER BY value '+plan.direction.upper()
    if dims:sql+=', '+', '.join(dims)
    sql+=' LIMIT ?';args.append(plan.limit)
    return sql,args

def local_query(q):
    s=q.lower()
    if re.search(r'\b(profit|margin|churn|inventory|stockout|supplier|password|secret|drop|delete|truncate|alter|insert|update)\b',s):raise HTTPException(422,'Unsupported metric or operation.')
    metric='average_revenue' if 'average' in s else 'customers' if 'customer' in s else 'transactions' if 'transaction' in s or 'orders' in s else 'quantity' if 'quantity' in s or 'units' in s else 'revenue'
    dims=[]
    for d,words in [('category',('category','categories','product')),('region',('region','geography')),('month',('month','monthly')),('day',('daily','day'))]:
        if any(re.search(r'\b'+w+r'\b',s) for w in words):dims.append(d)
    if len(dims)>2:raise HTTPException(422,'Choose at most two grouping dimensions.')
    n=re.search(r'\b(?:top|bottom)\s+(\d+)\b',s)
    dates=re.findall(r'\b20\d\d-\d\d-\d\d\b',s)
    reg=re.search(r'\b(?:in|for)\s+(north|south|east|west)\b',s)
    cat=re.search(r'\b(?:in|for)\s+(electronics|clothing|home goods|grocery)\b',s)
    try:return QueryPlan(metric=metric,dimensions=dims,start=dates[0] if dates else None,end=dates[1] if len(dates)>1 else dates[0] if dates else None,region=reg[1].title() if reg else None,category=cat[1].capitalize() if cat else None,direction='asc' if 'bottom' in s or 'lowest' in s else 'desc',limit=int(n[1]) if n else 20)
    except ValueError as e:raise HTTPException(422,'Invalid dates or result limit') from e

def get_plan(q,consent):
    fallback=local_query(q)
    if not consent or not os.getenv('GROQ_API_KEY'):return fallback,'local query planner'
    try:
        import httpx
        r=httpx.post('https://api.groq.com/openai/v1/chat/completions',headers={'Authorization':'Bearer '+os.environ['GROQ_API_KEY']},json={'model':os.getenv('GROQ_MODEL','llama-3.3-70b-versatile'),'temperature':0,'response_format':{'type':'json_object'},'messages':[{'role':'system','content':'Convert a retail analytics question into a JSON object matching this schema. Only the question and schema are supplied. Never output SQL. '+json.dumps(QueryPlan.model_json_schema())},{'role':'user','content':q}]},timeout=12)
        r.raise_for_status()
        return QueryPlan.model_validate_json(r.json()['choices'][0]['message']['content']),'Groq typed planner'
    except Exception:return fallback,'local query planner (provider unavailable or invalid)'
def execute(owner,did,plan):
    sql,args=compile_query(plan,owner,did)
    with db(owner=owner,readonly=True) as c:
        owned(c,owner,did)
        rows=[dict(r) for r in c.execute(sql,args).fetchall()]
    for r in rows:
        r['value']=round(float(r['value']),2) if r['value'] is not None else None
    return sql,rows

def verify_rows(df,plan,rows):
    """Independently recompute selected groups and enforce sort/limit."""
    d=df.copy()
    if plan.start:d=d[d.sale_date>=str(plan.start)]
    if plan.end:d=d[d.sale_date<=str(plan.end)]
    for col in ['region','category']:
        if getattr(plan,col):d=d[d[col]==getattr(plan,col)]
    d['month']=d.sale_date.str[:7]; d['day']=d.sale_date
    def measure(x):
        if plan.metric=='revenue':return x.revenue.sum() if len(x) else None
        if plan.metric=='quantity':return x.quantity.sum() if len(x) else None
        if plan.metric=='customers':return x.customer_id.nunique()
        if plan.metric=='transactions':return len(x)
        return x.revenue.mean() if len(x) else None
    if plan.dimensions:
        expected=[]
        for key,group in d.groupby(plan.dimensions,sort=True):
            ks=key if isinstance(key,tuple) else (key,)
            expected.append(dict(zip(plan.dimensions,ks))|{'value':measure(group)})
        expected.sort(key=lambda r:((-1 if plan.direction=='desc' else 1)*float(r['value']),*[r[x] for x in plan.dimensions]))
        expected=expected[:plan.limit]
    else:expected=[{'value':measure(d)}]
    if len(rows)!=len(expected):return False
    for actual,want in zip(rows,expected):
        if any(actual.get(x)!=want[x] for x in plan.dimensions):return False
        a,b=actual['value'],want['value']
        if a is None or b is None:
            if a is not None or b is not None:return False
        elif abs(a-float(b))>.011:return False
    return True
