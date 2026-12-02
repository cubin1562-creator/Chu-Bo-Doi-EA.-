"""Independent hypothetical strategy journals."""
import json
from strategies import METHODS
TF=('M5','M1/M5/M15','M1/M5','M5','M5','M5','M5')
def init(c):
    c.execute('CREATE TABLE IF NOT EXISTS method_trades (symbol TEXT, method TEXT, ts INTEGER, payload TEXT NOT NULL, PRIMARY KEY(symbol,method,ts))')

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
    symbol=p["symbol"]; methods=[]
    for i in range(len(METHODS)):
        k=METHODS[i];v=votes.get(k);row=c.execute('SELECT ts,payload FROM method_trades WHERE symbol=? AND method=? ORDER BY ts DESC LIMIT 1',(symbol,k)).fetchone();tr=json.loads(row[1]) if row else None
        was_open=bool(tr and tr['status']=='OPEN')
        if was_open:
            advance(tr,p);c.execute('UPDATE method_trades SET payload=? WHERE symbol=? AND method=? AND ts=?',(json.dumps(tr),symbol,k,row[0]))
        # At most one active setup per method; no same-candle reopen after exit.
        if not was_open and not gap and v in (-1,1):
            new=plan(p,v)
            if new:
                tr=dict(new,method=k);c.execute('INSERT INTO method_trades VALUES (?,?,?,?)',(symbol,k,p['ts'],json.dumps(tr,ensure_ascii=False)))
        methods.append(dict(method=k,tf=TF[i],vote=v,trend=trends.get(k,'N/A'),indicator=values.get(k,'N/A'),trade=tr))
    return methods

def history(c,symbol):
    return [json.loads(r[0]) for r in c.execute('SELECT payload FROM method_trades WHERE symbol=? ORDER BY ts DESC,method LIMIT 100',(symbol,))]
