"""Bounded analytical agent graph. An LLM can select a validated plan, never execute code or SQL."""
import os,json,re,time
from typing import TypedDict,Any
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.metrics import mean_absolute_error,mean_squared_error
from .db import db
from .data import load,owned
from fastapi import HTTPException
INTENTS={'comparison','trend','category','region','forecast','segment','anomaly','summary','structured'}

def local_plan(q):
    s=q.lower()
    if re.search(r'\b(delete|drop|truncate|update|insert|alter|password|secret)\b',s): raise HTTPException(422,'Only read-only business analysis is supported.')
    if any(x in s for x in ['profit','margin','churn','inventory','stockout','supplier','return rate']): raise HTTPException(422,'This dataset does not provide the required business fields. Supported metrics: revenue, quantity, transactions and customers.')
    if any(x in s for x in ['forecast','predict next','future sales']): return 'forecast'
    if any(x in s for x in ['segment','cluster','rfm']): return 'segment'
    if any(x in s for x in ['anomal','unusual','outlier']): return 'anomaly'
    if re.search(r'\b(top|bottom|average|quantity|units|transactions|orders|distinct|lowest|highest)\b',s) or re.search(r'20\d\d-\d\d-\d\d',s) or ('region' in s and 'categor' in s): return 'structured'
    if any(x in s for x in ['decline','decrease','compare','growth','last month','versus']): return 'comparison'
    if any(x in s for x in ['region','geograph']): return 'region'
    if any(x in s for x in ['categor','product']): return 'category'
    if any(x in s for x in ['trend','monthly','month']): return 'trend'
    if any(x in s for x in ['revenue','sales','summary','overview','kpi']): return 'summary'
    raise HTTPException(422,'Unsupported question. Try revenue, category, region, month comparison, forecast, segments or anomalies.')

def plan(q,consent):
    # Local gate blocks destructive requests independent of provider.
    try: fallback=local_plan(q)
    except HTTPException:
        raise
    if fallback=='structured':return fallback,'typed query router'
    key=os.getenv('GROQ_API_KEY')
    if not key or not consent: return fallback,'local structured router'
    try:
        import httpx
        r=httpx.post('https://api.groq.com/openai/v1/chat/completions',headers={'Authorization':'Bearer '+key},json={'model':os.getenv('GROQ_MODEL','llama-3.3-70b-versatile'),'temperature':0,'messages':[{'role':'system','content':'Classify the question into exactly one intent: '+', '.join(sorted(INTENTS))+'. Return JSON with key intent. No SQL or code.'},{'role':'user','content':q}], 'response_format':{'type':'json_object'}},timeout=12); r.raise_for_status()
        value=json.loads(r.json()['choices'][0]['message']['content'])['intent']
        if value in INTENTS:return value,'Groq intent classifier'
    except Exception: pass
    return fallback,'local router (provider unavailable or invalid)'

def finite(v):return np.isfinite(v)
def records(df):return json.loads(df.to_json(orient='records',date_format='iso'))
def metrics(df):
    months=df.groupby(df.sale_date.str[:7]).revenue.sum().sort_index(); total=float(df.revenue.sum()); latest=float(months.iloc[-1]); previous=float(months.iloc[-2]) if len(months)>1 else None
    return {'revenue':round(total,2),'transactions':len(df),'customers':int(df.customer_id.nunique()),'units':int(df.quantity.sum()),'latest_month':months.index[-1],'latest_revenue':round(latest,2),'growth':round((latest-previous)/previous*100,2) if previous else None,'monthly':[{'label':k,'value':round(float(v),2)} for k,v in months.items()],'categories':records(df.groupby('category',as_index=False).revenue.sum().sort_values('revenue',ascending=False))}

def forecast(df):
    daily=df.assign(day=pd.to_datetime(df.sale_date)).groupby('day').revenue.sum().asfreq('D',fill_value=0)
    if len(daily)<42: raise HTTPException(422,'Forecast requires at least 42 calendar days of history')
    def feat(days):
        return np.column_stack([np.arange(len(days)),np.sin(days.dayofweek*2*np.pi/7),np.cos(days.dayofweek*2*np.pi/7)])
    x=feat(daily.index); y=daily.values; cut=int(len(y)*.8); m=Ridge(alpha=1).fit(x[:cut],y[:cut]); pred=np.maximum(0,m.predict(x[cut:])); baseline=np.repeat(y[:cut].mean(),len(y)-cut)
    model=Ridge(alpha=1).fit(x,y); future=pd.date_range(daily.index[-1]+pd.Timedelta(days=1),periods=30); future_x=feat(daily.index.append(future))[-30:]; future_y=np.maximum(0,model.predict(future_x))
    return {'model':'Ridge regression, linear time trend + weekly cyclic features','mae':round(float(mean_absolute_error(y[cut:],pred)),2),'rmse':round(float(np.sqrt(mean_squared_error(y[cut:],pred))),2),'baseline_mae':round(float(mean_absolute_error(y[cut:],baseline)),2),'test_days':len(y)-cut,'forecast_total':round(float(future_y.sum()),2),'series':[{'label':d.strftime('%Y-%m-%d'),'value':round(float(v),2)} for d,v in zip(future,future_y)],'note':'Missing calendar days treated as zero sales; no promotional or stock covariates. Forecast is not a guarantee.'}

def segments(df):
    d=df.assign(day=pd.to_datetime(df.sale_date)); end=d.day.max()+pd.Timedelta(days=1); r=d.groupby('customer_id').agg(last=('day','max'),frequency=('revenue','size'),monetary=('revenue','sum')); r['recency']=(end-r['last']).dt.days
    if len(r)<6:raise HTTPException(422,'At least six customers required')
    x=StandardScaler().fit_transform(r[['recency','frequency','monetary']]); r['cluster']=KMeans(n_clusters=3,random_state=42,n_init=10).fit_predict(x)
    out=r.groupby('cluster').agg(customers=('frequency','size'),recency=('recency','mean'),frequency=('frequency','mean'),monetary=('monetary','mean')).round(2).reset_index()
    return {'model':'K-Means with standardized RFM features','clusters':records(out),'note':'Frequency counts transaction rows; clusters are descriptive, not churn predictions.'}

def anomalies(df):
    d=df.copy(); d=d.groupby('sale_date',as_index=False).revenue.sum()
    if len(d)<20:raise HTTPException(422,'At least 20 distinct dates required')
    d['flag']=IsolationForest(contamination=.05,random_state=42).fit_predict(d[['revenue']]); return {'model':'Isolation Forest on daily revenue','rows':records(d[d.flag==-1].sort_values('revenue')),'note':'Unusual values are investigation candidates, not proof of fraud.'}

class State(TypedDict,total=False):
    query_plan:dict; query_rows:list; owner:str; dataset_id:str; question:str; consent:bool; intent:str; mode:str; df:Any; metadata:dict; result:dict; trace:list; sql:str

def mark(s,name,detail):return [*s.get('trace',[]),{'agent':name,'detail':detail}]
def supervisor(s):
    i,m=plan(s['question'],s['consent']); return {'intent':i,'mode':m,'trace':mark(s,'Supervisor Agent',f'Routed to {i} using {m}')}
def sql_agent(s):
    # Only this reviewed fixed query may run. The dataset ownership check precedes it.
    df,metadata=load(s['owner'],s['dataset_id']); sql='SELECT sale_date, category, region, customer_id, quantity, revenue FROM sales WHERE dataset_id = :authorized_dataset_id'
    out={'df':df,'metadata':metadata,'sql':sql,'trace':mark(s,'SQL Agent',f'Retrieved {len(df):,} authorized rows via a parameterized read query')}
    if s['intent']=='structured':
        from .queryplan import get_plan,execute
        p,mode=get_plan(s['question'],s['consent']); sql,rows=execute(s['owner'],s['dataset_id'],p)
        out.update(sql=sql,query_plan=p.model_dump(mode='json'),query_rows=rows,mode=mode,trace=mark(s,'SQL Agent',f'Executed validated aggregate query; {len(rows)} result rows'))
    return out
def dq(s):
    q=json.loads(s['metadata']['quality']); return {'trace':mark(s,'Data Quality Agent',f"{q['valid_rows']} valid rows; {q['excluded_rows']} excluded on ingestion")}
def analytics(s):
    df=s['df']; i=s['intent']; m=metrics(df); result={'kind':i,'metrics':m,'title':'Business summary','summary':'','chart':[],'table':[],'recommendations':[]}
    if i=='comparison':
        months=sorted(df.sale_date.str[:7].unique());
        if len(months)<2: raise HTTPException(422,'Two months of data are required')
        # Comparison uses explicit ISO months when user specifies two, otherwise latest two.
        explicit=re.findall(r'20\d\d-(?:0[1-9]|1[0-2])',s['question']); a,b=explicit[:2] if len(explicit)>=2 else months[-2:]
        if a not in months or b not in months or a==b:raise HTTPException(422,'Choose two different months present in the data')
        piv=df.assign(month=df.sale_date.str[:7]).pivot_table(index='category',columns='month',values='revenue',aggfunc='sum',fill_value=0); p=piv[[a,b]].copy(); p['change']=p[b]-p[a]; p=p.sort_values('change'); old=float(p[a].sum()); new=float(p[b].sum()); delta=new-old; top=p.index[0]; topdelta=float(p.iloc[0]['change']); result.update(title=f'Revenue comparison: {a} vs {b}',summary=f'Revenue moved from ₹{old:,.2f} to ₹{new:,.2f}, a change of ₹{delta:,.2f}. Biggest negative contributor (if negative): {top} (₹{topdelta:,.2f}).',table=records(p.reset_index()),chart=[{'label':x,'value':round(float(y),2)} for x,y in p['change'].items()],recommendations=['Investigate the largest negative contributors; revenue data alone cannot establish cause.','Check inventory, pricing, promotions and customer demand before changing strategy.'])
    elif i=='structured':
        p=s['query_plan']; rows=s['query_rows']; chart=[{'label':' / '.join(str(x[d]) for d in p['dimensions']) or p['metric'],'value':x['value']} for x in rows if x['value'] is not None]; result.update(title=p['metric'].replace('_',' ').title()+' analysis',summary=f"Returned {len(rows)} aggregate rows for {p['metric']}. Results respect the selected filters and limit.",query_plan=p,table=rows,chart=chart,recommendations=['Review filters and time coverage before interpreting these results.'])
    elif i in ('category','region'):
        agg=df.groupby(i,as_index=False).revenue.sum().sort_values('revenue',ascending=False); top=agg.iloc[0]; result.update(title=f'Revenue by {i}',summary=f"{top[i]} leads revenue at ₹{top.revenue:,.2f}.",table=records(agg),chart=[{'label':str(r[i]),'value':float(r.revenue)} for _,r in agg.iterrows()],recommendations=['Compare performance with margin, volume and business targets before allocating resources.'])
    else: result.update(title='Monthly revenue trend' if i=='trend' else 'Business summary',summary=f"Dataset revenue is ₹{m['revenue']:,.2f} across {m['transactions']:,} transaction rows and {m['customers']:,} customers.",chart=m['monthly'],recommendations=['Review monthly trends and category contributions to identify opportunities for further analysis.'])
    return {'result':result,'trace':mark(s,'Analytics Agent','Computed aggregates using Pandas; no LLM arithmetic')}
def ml(s):
    i=s['intent']; r=dict(s['result']); df=s['df']
    if i=='forecast':
        f=forecast(df);r.update(title='30-day revenue forecast',summary=f"Estimated next 30 days: ₹{f['forecast_total']:,.2f}; holdout MAE ₹{f['mae']:,.2f} vs baseline ₹{f['baseline_mae']:,.2f}.",chart=f['series'],model=f,recommendations=[f['note'],'Compare model error with baseline before using forecasts operationally.'])
    elif i=='segment':
        f=segments(df);r.update(title='Customer segmentation',summary=f"Grouped {df.customer_id.nunique()} customers into {len(f['clusters'])} descriptive clusters.",chart=[{'label':f"Cluster {x['cluster']}",'value':x['customers']} for x in f['clusters']],table=f['clusters'],model=f,recommendations=[f['note'],'Use cluster profiles to design and test targeted campaigns.'])
    elif i=='anomaly':
        f=anomalies(df);r.update(title='Unusual daily revenue',summary=f"Detected {len(f['rows'])} candidate unusual days.",chart=[{'label':x['sale_date'],'value':x['revenue']} for x in f['rows']],table=f['rows'],model=f,recommendations=[f['note']])
    return {'result':r,'trace':mark(s,'ML Agent',r.get('model',{}).get('model','Not required'))}
def viz(s):return {'trace':mark(s,'Visualization Agent','Prepared labels and numeric series for interactive chart')}
def evaluate(s):
    r=s['result']; df=s['df']; ok=all(finite(float(x['value'])) for x in r['chart']) and abs(r['metrics']['revenue']-float(df.revenue.sum()))<=.011
    if not ok: raise HTTPException(422,'Analysis validation failed; no report generated')
    checks=['Finite chart values','Aggregate matches source data']
    if s['intent']=='structured':
        from .queryplan import verify_rows,QueryPlan
        if not verify_rows(df,QueryPlan.model_validate(s['query_plan']),s['query_rows']):raise HTTPException(422,'SQL evidence did not match independent aggregation')
        checks.append('SQL groups checked against independent Pandas aggregation')
    r=dict(r,validation={'status':'passed','checks':checks,'scope':'Deterministic checks only; not a comprehensive factual audit.'}); return {'result':r,'trace':mark(s,'Evaluation Agent','Verified finite chart values and source revenue total')}
def report(s):return {'trace':mark(s,'Business Insight Agent','Prepared evidence-based summary and investigation recommendations')}
NODES=[('supervisor',supervisor),('sql',sql_agent),('quality',dq),('analytics',analytics),('ml',ml),('visualization',viz),('evaluation',evaluate),('report',report)]
def workflow(owner,did,question,consent=False):
    start=time.perf_counter(); state={'owner':owner,'dataset_id':did,'question':question,'consent':consent,'trace':[]}
    try:
        from langgraph.graph import StateGraph,START,END
    except ImportError:
        for name,fn in NODES:
            if name=='ml' and state.get('intent') not in ('forecast','segment','anomaly'):continue
            state.update(fn(state))
        engine='Python bounded graph fallback'
    else:
        g=StateGraph(State)
        for name,fn in NODES:g.add_node(name,fn)
        g.add_edge(START,'supervisor');g.add_edge('supervisor','sql');g.add_edge('sql','quality');g.add_edge('quality','analytics');g.add_conditional_edges('analytics',lambda x:'ml' if x['intent'] in ('forecast','segment','anomaly') else 'visualization',{'ml':'ml','visualization':'visualization'});g.add_edge('ml','visualization');g.add_edge('visualization','evaluation');g.add_edge('evaluation','report');g.add_edge('report',END);state=g.compile().invoke(state);engine='LangGraph'
    return dict(state['result'],trace=state['trace'],sql=state['sql'],routing=state['mode'],engine=engine,elapsed_ms=round((time.perf_counter()-start)*1000),source=state['metadata']['name'])
