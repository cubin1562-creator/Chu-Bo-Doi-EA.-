"""Conservative EA signal gate. Historical TP1 hit rate, not a forecast."""
import json, math
from strategies import METHODS
from winstats import outcome, HORIZON
MIN_N=50
MIN_RATE=65
ALERT_COOLDOWN_MS=5*60*1000

def historical(rows, symbol):
    pairs=[(json.loads(b) if isinstance(b,str) else b,json.loads(s) if isinstance(s,str) else s) for b,s in rows]
    pairs=[(b,s) for b,s in pairs if b.get('symbol')==symbol]
    bars=[b for b,s in pairs]; stats={}; next_i={}
    # Only fully elapsed windows: no right-censoring bias from early winners.
    for i,(b,s) in enumerate(pairs):
        if i+HORIZON>=len(bars) or s.get('gap'): continue
        risk=1.5*b['atr']; risk=max(risk,.5) if symbol in ('XAU/USD','OANDA:XAUUSD') else risk
        if not math.isfinite(risk) or risk<=0: continue
        for method,d in s.get('signal',{}).get('votes',{}).items():
            if method not in METHODS or d not in (-1,1):continue
            k=(method,d)
            if i<next_i.get(k,0):continue
            next_i[k]=i+HORIZON+1
            result=outcome(bars,i,d,risk)
            a=stats.setdefault(k,dict(win=0,loss=0,timeout=0,excluded=0))
            if result in a:a[result]+=1
    for a in stats.values():
        n=a['win']+a['loss']+a['timeout']; p=a['win']/n if n else 0; z=1.96
        lower=(p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n) if n else 0
        a.update(n=n,rate=round(100*p,1) if n else None,lower95=round(100*max(0,lower),1) if n else None,qualified=n>=MIN_N and p*100>=MIN_RATE and lower>.5)
    return stats

def choose(signal, stats, plan, gap=False, cooldown=False):
    # Consensus is the entry gate; historical statistics are informational only.
    ranked=[]
    for m,d in signal['votes'].items():
        if d not in (-1,1) or m not in METHODS:continue
        a=stats.get((m,d),{})
        ranked.append(dict(method=m,side='BUY' if d==1 else 'SELL',n=a.get('n',0),rate=a.get('rate'),lower95=a.get('lower95'),qualified=a.get('qualified',False)))
    ranked.sort(key=lambda x:(x['qualified'],x['lower95'] if x['lower95'] is not None else -1,x['n']),reverse=True)
    agreed=[x for x in ranked if plan and x['side']==plan['side']]
    conflict=bool(plan and any(x['side']!=plan['side'] for x in ranked))
    reason='Đồng thuận ít nhất 2/7 phương pháp; tỷ lệ lịch sử chỉ tham khảo.'
    if gap:reason='Dữ liệu gián đoạn.'
    elif not plan or len(agreed)<2 or conflict:reason='Chưa đủ 2 phương pháp cùng hướng hoặc có xung đột.'
    elif cooldown:reason='Đã báo lệnh trong 5 phút gần nhất; tránh lặp.'
    ok=bool(plan and not gap and len(agreed)>=2 and not conflict and not cooldown)
    return dict(status='ALERT' if ok else 'WAIT',reason=reason,ranked=ranked,agreed_methods=[x['method'] for x in agreed],qualified_methods=[x['method'] for x in agreed if x['qualified']],best=next((x for x in agreed if x['n']>=MIN_N and x['rate'] is not None),None),min_n=MIN_N,min_rate=MIN_RATE,basis='TP1 trước SL trong 12 nến M5; cùng mã và hướng; trước phí; chỉ tham khảo, không phải điều kiện phát lệnh.')
