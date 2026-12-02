"""Three closed-candle research strategies, not predictive AI."""
from feed import ema,wilder
METHODS=('SMC + ICT','Price Action','MACD + EMA')
VERSION='14.0'
def sign(x): return (x>0)-(x<0)
def contiguous(m,step,n):
    return len(m)>=n and all(y['ts']-x['ts']==step for x,y in zip(m[-n:],m[-n+1:]))
def combine(*votes):
    if any(v is None for v in votes): return None
    return votes[0] if all(v==votes[0] for v in votes) else 0

def resample(m,step=900000,base=300000):
    groups={}
    for b in m: groups.setdefault(((b['ts']-1)//step+1)*step,[]).append(b)
    out=[]
    for end,bs in sorted(groups.items()):
        if [x['ts'] for x in bs]!=list(range(end-step+base,end+1,base)):continue
        b=dict(ts=end,open=bs[0]['open'],high=max(x['high'] for x in bs),low=min(x['low'] for x in bs),close=bs[-1]['close'])
        if all(x.get('volume',0)>0 for x in bs):b['volume']=sum(x['volume'] for x in bs)
        out.append(b)
    return out

def tr_dm(m):
    tr=[];plus=[];minus=[]
    for a,b in zip(m,m[1:]):
        tr.append(max(b['high']-b['low'],abs(b['high']-a['close']),abs(b['low']-a['close'])))
        u=b['high']-a['high'];d=a['low']-b['low'];plus.append(u if u>max(d,0) else 0);minus.append(d if d>max(u,0) else 0)
    return tr,plus,minus

def structure(m):
    # Confirmed pivots: two candles either side, no future bars.
    hs=[];ls=[]
    for i in range(max(2,len(m)-60),len(m)-2):
        b=m[i];ns=m[i-2:i]+m[i+1:i+3]
        if all(b['high']>x['high'] for x in ns):hs.append(b['high'])
        if all(b['low']<x['low'] for x in ns):ls.append(b['low'])
    if min(len(hs),len(ls))<2:return 0
    return 1 if hs[-1]>hs[-2] and ls[-1]>ls[-2] else -1 if hs[-1]<hs[-2] and ls[-1]<ls[-2] else 0

def smc_setup(m):
    # Sweep then close back inside, followed by displacement/BOS and three-bar FVG.
    # Heuristic OHLC interpretation, not verified institutional order flow.
    prior=m[-27:-7];lo=min(x['low'] for x in prior);hi=max(x['high'] for x in prior);b=m[-1];a=m[-2];x=m[-3];atr=wilder(tr_dm(m)[0],14)
    sweeps=m[-7:-2];up=any(z['low']<lo and z['close']>lo for z in sweeps);dn=any(z['high']>hi and z['close']<hi for z in sweeps)
    if up and a['close']>a['open'] and a['close']-a['open']>=.6*atr and b['low']>x['high'] and b['close']>max(z['high'] for z in m[-7:-2]):return 1,(x['high'],b['low'])
    if dn and a['close']<a['open'] and a['open']-a['close']>=.6*atr and b['high']<x['low'] and b['close']<min(z['low'] for z in m[-7:-2]):return -1,(b['high'],x['low'])
    return 0,None

def expanded(m,p,m1=None):
    v={k:None for k in METHODS};d={k:'Thiếu nến liên tục' for k in METHODS};zones=[]
    def add(i,x,detail):v[METHODS[i]]=x;d[METHODS[i]]=detail
    def zone(label,lo,hi,side):zones.append(dict(label=label,low=lo,high=hi,side=side))
    if not contiguous(m,300000,60):return v,d,None,zones
    t=m[-1]['ts'];m1=[x for x in (m1 or []) if x['ts']<=t];m15=resample(m);m15=[x for x in m15 if x['ts']<=t]
    m1ok=bool(m1 and m1[-1]['ts']==t and contiguous(m1,60000,30));m15ok=bool(m15 and t-m15[-1]['ts']<900000 and contiguous(m15,900000,30))
    c=[x['close'] for x in m];b=m[-1];a=m[-2];price=c[-1];e20=ema(c,20)[-1];e50=ema(c,50)[-1];atr=p['atr'];trend=sign(e20-e50)
    s5,z=smc_setup(m);s1=structure(m1) if m1ok else None;s15=structure(m15) if m15ok else None
    add(0,combine(s1,s5,s15),f'M1 cấu trúc {s1} · M5 sweep/BOS/FVG {s5} · M15 cấu trúc {s15} · OHLC ước tính')
    if z:zone('FVG M5',*z,s5)
    low=min(x['low'] for x in m[-21:-1]);high=max(x['high'] for x in m[-21:-1]);rng=b['high']-b['low'];lower=min(price,b['open'])-b['low'];upper=b['high']-max(price,b['open'])
    bull=price>b['open'] and a['close']<a['open'] and b['open']<=a['close'] and price>=a['open'];bear=price<b['open'] and a['close']>a['open'] and b['open']>=a['close'] and price<=a['open']
    pinup=rng>0 and lower>=.6*rng and price>=b['low']+.7*rng;pindn=rng>0 and upper>=.6*rng and price<=b['high']-.7*rng
    pa=1 if (bull or pinup) and b['low']<=low+.5*atr else -1 if (bear or pindn) and b['high']>=high-.5*atr else 0
    add(1,pa,'M5 · Engulfing / Pin bar tại hỗ trợ hoặc kháng cự 20 nến');zone('Hỗ trợ',low,low,1);zone('Kháng cự',high,high,-1)
    macd=[a-b for a,b in zip(ema(c,12),ema(c,26))]; ms=ema(macd,9); hist=macd[-1]-ms[-1]
    mv=1 if e20>e50 and price>e20 and hist>0 and macd[-1]>0 else -1 if e20<e50 and price<e20 and hist<0 and macd[-1]<0 else 0
    add(2,mv,f'M5 · MACD12/26/9 {macd[-1]:.6g} / Signal {ms[-1]:.6g} / Hist {hist:.6g} · EMA20 {e20:.6g} / EMA50 {e50:.6g}')
    return v,d,None,zones

def aggregate(v):
    # Each strategy counts once, even with several timeframes.
    clean={k:v.get(k) for k in METHODS};buy=sum(x==1 for x in clean.values());sell=sum(x==-1 for x in clean.values());total=sum(x is not None for x in clean.values())
    side='BUY' if buy>=2 and sell==0 else 'SELL' if sell>=2 and buy==0 else 'WAIT'
    return dict(votes=clean,buy=buy,sell=sell,total=total,side=side)
