"""Seven closed-candle research strategies. None = unavailable, 0 = WAIT."""
import statistics as st
from feed import ema,wilder

METHODS=('EMA Trend Pullback','SMC + ICT M1, M5, M15','VWAP Scalping M1, M5','Bollinger Bands + RSI','Breakout + Retest','Price Action','Supertrend + ADX')
VERSION='15.5'
FRAMES=('M1','M5','M15','M30')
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

def rsi(c,n=14):
    dif=[b-a for a,b in zip(c,c[1:])];g=wilder([max(0,x) for x in dif],n);l=wilder([max(0,-x) for x in dif],n)
    return 100-100/(1+g/l) if l else 100 if g else 50

def tr_dm(m):
    tr=[];plus=[];minus=[]
    for a,b in zip(m,m[1:]):
        tr.append(max(b['high']-b['low'],abs(b['high']-a['close']),abs(b['low']-a['close'])))
        u=b['high']-a['high'];d=a['low']-b['low'];plus.append(u if u>max(d,0) else 0);minus.append(d if d>max(u,0) else 0)
    return tr,plus,minus

def smooth(xs,n):
    y=sum(xs[:n])/n;out=[y]
    for x in xs[n:]:y=(y*(n-1)+x)/n;out.append(y)
    return out

def adx_dmi(m,n=14):
    tr,p,q=tr_dm(m);a=smooth(tr,n);u=smooth(p,n);d=smooth(q,n)
    up=[100*x/t if t else 0 for x,t in zip(u,a)];dn=[100*x/t if t else 0 for x,t in zip(d,a)]
    dx=[100*abs(x-y)/(x+y) if x+y else 0 for x,y in zip(up,dn)]
    return wilder(dx,n),up[-1],dn[-1]

def supertrend(m,n=10,mult=3):
    tr=[];upper=lower=atr=None;direction=1
    for i,b in enumerate(m):
        prev=m[i-1]['close'] if i else b['open'];r=max(b['high']-b['low'],abs(b['high']-prev),abs(b['low']-prev));tr.append(r)
        if i<n-1:continue
        atr=sum(tr)/n if atr is None else (atr*(n-1)+r)/n
        mid=(b['high']+b['low'])/2;u=mid+mult*atr;l=mid-mult*atr
        if upper is not None:
            u=u if u<upper or prev>upper else upper;l=l if l>lower or prev<lower else lower
            if direction==1 and b['close']<l:direction=-1
            elif direction==-1 and b['close']>u:direction=1
        upper,lower=u,l
    return direction,lower if direction==1 else upper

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

def vwap_setup(m,step):
    if not m:return None,None
    b=m[-1];day=(b['ts']-1)//86400000*86400000;bs=[x for x in m if day<x['ts']<=b['ts']]
    if len(bs)<2 or bs[0]['ts']!=day+step or not contiguous(bs,step,len(bs)) or not all(x.get('volume',0)>0 for x in bs):return None,None
    num=sum((x['high']+x['low']+x['close'])/3*x['volume'] for x in bs);den=sum(x['volume'] for x in bs);vw=num/den
    a=bs[-2];prev=(num-(b['high']+b['low']+b['close'])/3*b['volume'])/(den-b['volume'])
    v=1 if a['close']>=prev and b['low']<=vw<b['close'] and b['close']>b['open'] else -1 if a['close']<=prev and b['high']>=vw>b['close'] and b['close']<b['open'] else 0
    return v,vw

def scan_frame(m,step):
    v={k:None for k in METHODS};d={k:'Thiếu nến liên tục' for k in METHODS};zones=[]
    def add(i,x,detail):v[METHODS[i]]=x;d[METHODS[i]]=detail
    def zone(label,lo,hi,side):zones.append(dict(label=label,low=lo,high=hi,side=side))
    # Require enough history for EMA50 and a continuous recent indicator window.
    if len(m)<60 or not contiguous(m,step,30):return v,d,None,zones
    c=[x['close'] for x in m];b=m[-1];a=m[-2];price=c[-1];e20=ema(c,20)[-1];e50=ema(c,50)[-1];atr=max(wilder(tr_dm(m)[0],14),1e-12);trend=sign(e20-e50)
    pull=1 if trend==1 and a['close']>e50 and b['low']<=e20<price and price>b['open'] else -1 if trend==-1 and a['close']<e50 and b['high']>=e20>price and price<b['open'] else 0
    add(0,pull,f'EMA20 {e20:.6g} / EMA50 {e50:.6g} · hồi và đóng theo xu hướng');zone('EMA20',e20,e20,trend)
    sv,z=smc_setup(m)
    add(1,sv,f'Sweep/BOS/FVG {sv} · cấu trúc {structure(m)} · OHLC ước tính')
    if z:zone('FVG',*z,sv)
    w,l=vwap_setup(m,step)
    add(2,w,'VWAP phiên UTC: thiếu volume hoặc nến' if l is None else f'VWAP {l:.6g} · retest')
    if l is not None:zone('VWAP',l,l,w)
    def bands(xs):
        mid=st.mean(xs[-20:]);sd=st.pstdev(xs[-20:]);return mid-2*sd,mid+2*sd
    lo,hi=bands(c);plo,phi=bands(c[:-1]);r=rsi(c);pr=rsi(c[:-1]);adx,up,dn=adx_dmi(m)
    bb=1 if a['close']<plo and lo<price<hi and pr<=30 and r>pr and adx<25 else -1 if a['close']>phi and lo<price<hi and pr>=70 and r<pr and adx<25 else 0
    add(3,bb,f'BB20/2 · RSI14 {r:.1f} · ADX {adx:.1f} · hồi vào dải');zone('BB dưới',lo,lo,1);zone('BB trên',hi,hi,-1)
    # Look for breakout in previous 1–3 bars, then a first valid retest now.
    br=0;level=None
    for j in range(len(m)-2,len(m)-5,-1):
        h=max(x['high'] for x in m[j-20:j]);l=min(x['low'] for x in m[j-20:j]);x=m[j];mid=m[j+1:-1]
        if x['close']>h and m[j-1]['close']<=h and all(y['low']>h+.15*atr for y in mid) and h-.3*atr<=b['low']<=h+.15*atr and price>h and price>b['open']:br,level=1,h;break
        if x['close']<l and m[j-1]['close']>=l and all(y['high']<l-.15*atr for y in mid) and l-.15*atr<=b['high']<=l+.3*atr and price<l and price<b['open']:br,level=-1,l;break
    add(4,br,'phá vùng 20 nến, retest trong 1–3 nến'+(f' · mốc {level:.6g}' if level else ''))
    if level:zone('Breakout Retest',level,level,br)
    low=min(x['low'] for x in m[-21:-1]);high=max(x['high'] for x in m[-21:-1]);rng=b['high']-b['low'];lower=min(price,b['open'])-b['low'];upper=b['high']-max(price,b['open'])
    bull=price>b['open'] and a['close']<a['open'] and b['open']<=a['close'] and price>=a['open'];bear=price<b['open'] and a['close']>a['open'] and b['open']>=a['close'] and price<=a['open']
    pinup=rng>0 and lower>=.6*rng and price>=b['low']+.7*rng;pindn=rng>0 and upper>=.6*rng and price<=b['high']-.7*rng
    pa=1 if (bull or pinup) and b['low']<=low+.5*atr else -1 if (bear or pindn) and b['high']>=high-.5*atr else 0
    add(5,pa,'Engulfing / Pin bar tại hỗ trợ hoặc kháng cự 20 nến');zone('Hỗ trợ',low,low,1);zone('Kháng cự',high,high,-1)
    s,lv=supertrend(m);vote=s if adx>=18 and sign(up-dn)==s else 0
    add(6,vote,f'Supertrend 10/3 {lv:.6g} · ADX14 {adx:.1f} · +DI {up:.1f} / -DI {dn:.1f}');zone('Supertrend',lv,lv,s)
    return v,d,adx,zones

def expanded(m,p,m1=None,asof=None):
    t=p['ts']; mt=t if asof is None else asof
    m=[x for x in m if x['ts']<=t]
    m1=[x for x in (m1 or []) if x['ts']<=mt]
    series=[m1,m,resample(m,900000,300000),resample(m,1800000,300000)]
    results=[]; zones=[]
    for name,step,bars in zip(FRAMES,(60000,300000,900000,1800000),series):
        if not bars or not 0<=mt-bars[-1]['ts']<step:bars=[]
        v,d,adx,z=scan_frame(bars,step)
        results.append((name,v,d,adx))
        if name=='M5':zones=z
    v={};d={}
    for k in METHODS:
        votes=[r[1][k] for r in results];buy=votes.count(1);sell=votes.count(-1)
        v[k]=None if all(x is None for x in votes) else sign(buy-sell)
        labels={1:'BUY',-1:'SELL',0:'WAIT',None:'N/A'}
        d[k]=' | '.join(f'{name}: {labels[vs[k]]} ({ds[k]})' for name,vs,ds,_ in results)
    return v,d,results[1][3],zones

def aggregate(v):
    # Each strategy counts once, even with several timeframes.
    clean={k:v.get(k) for k in METHODS};buy=sum(x==1 for x in clean.values());sell=sum(x==-1 for x in clean.values());total=sum(x is not None for x in clean.values())
    side='BUY' if buy>sell else 'SELL' if sell>buy else 'WAIT'
    return dict(votes=clean,buy=buy,sell=sell,total=total,side=side)
