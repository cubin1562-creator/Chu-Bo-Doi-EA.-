"""Independent strategy signal journals. Hypothetical levels, not broker orders."""
import json
from strategies import METHODS, sign, structure, resample, contiguous, vwap_setup, supertrend

AGENTS=(('Tèo',(0,6)),('Bin',(1,4)),('Bo',(3,5)),('Thắng',(2,)))
OWNER={METHODS[i]:name for name,indices in AGENTS for i in indices}
TF=('M5','M1/M5/M15','M1/M5','M5','M5','M5','M5')

def context(m,p,m1):
    if not contiguous(m,300000,60):return {}
    t=m[-1]['ts']; minute=[x for x in (m1 or []) if x['ts']<=t]; quarter=resample(m)
    a=structure(minute) if minute and minute[-1]['ts']==t and contiguous(minute,60000,30) else None
    b=structure(m); c=structure(quarter) if quarter and 0<=t-quarter[-1]['ts']<900000 and contiguous(quarter,900000,30) else None
    _,v1=vwap_setup(minute,60000) if a is not None else (None,None); _,v5=vwap_setup(m,300000)
    st,_=supertrend(m); e=sign(p['ema20']-p['ema50']); label=lambda x: {1:'TĂNG',-1:'GIẢM',0:'TRUNG TÍNH',None:'N/A'}[x]
    rng=m[-21:-1]; mid=(min(x['low'] for x in rng)+max(x['high'] for x in rng))/2
    import statistics
    bbmid=statistics.mean(x['close'] for x in m[-20:]);price=p['close']
    return dict(zip(METHODS,[f'M5 EMA: {label(e)}',f'M1 {label(a)} · M5 {label(b)} · M15 {label(c)}',f'M1 {label(sign(minute[-1]["close"]-v1) if v1 is not None else None)} · M5 {label(sign(price-v5) if v5 is not None else None)}',f'Giá so với BB mid: {label(sign(price-bbmid))}',f'Giá so với giữa vùng 20 nến: {label(sign(price-mid))}',f'Cấu trúc M5: {label(b)}',f'Supertrend M5: {label(st)}']))

def init(c):
    c.execute('CREATE TABLE IF NOT EXISTS spider_trades (symbol TEXT, method TEXT, ts INTEGER, payload TEXT NOT NULL, PRIMARY KEY(symbol,method,ts))')

def plan(p,side):
    d=max(1.5*p['atr'],.5) if p['symbol'] in ('XAU/USD','OANDA:XAUUSD') else 1.5*p['atr']; entry=p['close']; sg=1 if side==1 else -1
    levels=dict(entry=entry,sl=entry-sg*d,tp1=entry+sg*d,tp2=entry+sg*2*d,tp3=entry+sg*3*d)
    if min(levels.values())<=0:return None
    return dict(**levels,side='BUY' if sg==1 else 'SELL',status='OPEN',hit=0,last_ts=p['ts'],ts=p['ts'],symbol=p['symbol'])

def advance(tr,p):
    if p['ts']<=tr['last_ts']:return
    gap=p['ts']-tr['last_ts']!=300000;tr['last_ts']=p['ts']
    if gap:tr['status']='GAP';return
    buy=tr['side']=='BUY'; stop=p['low']<=tr['sl'] if buy else p['high']>=tr['sl']
    if stop:tr['status']='SL';return
    for i in range(tr['hit']+1,4):
        if (p['high']>=tr['tp'+str(i)] if buy else p['low']<=tr['tp'+str(i)]):tr['hit']=i
        else:break
    if tr['hit']==3:tr['status']='TP3'

def record(c,p,votes,values,trends,gap):
    symbol=p['symbol']; groups=[]
    for name,indices in AGENTS:
        methods=[]
        for i in indices:
            k=METHODS[i];v=votes.get(k);row=c.execute('SELECT ts,payload FROM spider_trades WHERE symbol=? AND method=? ORDER BY ts DESC LIMIT 1',(symbol,k)).fetchone();tr=json.loads(row[1]) if row else None
            was_open=bool(tr and tr['status']=='OPEN')
            if was_open:
                advance(tr,p);c.execute('UPDATE spider_trades SET payload=? WHERE symbol=? AND method=? AND ts=?',(json.dumps(tr),symbol,k,row[0]))
            # At most one active setup per method; no same-candle reopen after exit.
            if not was_open and not gap and v in (-1,1):
                new=plan(p,v)
                if new:
                    tr=dict(new,method=k,agent=name);c.execute('INSERT INTO spider_trades VALUES (?,?,?,?)',(symbol,k,p['ts'],json.dumps(tr,ensure_ascii=False)))
            methods.append(dict(method=k,tf=TF[i],vote=v,trend=trends.get(k,'N/A'),indicator=values.get(k,'N/A'),trade=tr))
        vs=[x['vote'] for x in methods]; active=[x for x in vs if x is not None]
        direction='N/A' if not active else 'MIXED' if 1 in active and -1 in active else 'BUY' if 1 in active else 'SELL' if -1 in active else 'WAIT'
        groups.append(dict(name=name,side=direction,ts=p['ts'],methods=methods))
    return groups

def history(c,symbol):
    return [json.loads(r[0]) for r in c.execute('SELECT payload FROM spider_trades WHERE symbol=? ORDER BY ts DESC,method LIMIT 100',(symbol,))]
