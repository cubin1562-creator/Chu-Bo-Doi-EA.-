import os, json, time, math, sqlite3, hmac, threading, secrets, base64
from pathlib import Path
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from markets import CATALOG
import paper, winstats, journals, selector, alerts
from datetime import datetime, timezone, timedelta

ROOT=Path(__file__).resolve().parent
DB=Path(os.getenv('BOT_DB',str(ROOT/('bot_'+os.getenv('DATA_SOURCE','tradingview')+'.sqlite3'))))
TOKEN=os.getenv('TV_WEBHOOK_TOKEN','')
SYMBOL=os.getenv('BOT_SYMBOL','OANDA:XAUUSD')
TF='5'
SOURCE=os.getenv('DATA_SOURCE','tradingview').lower()
feed_status='Đang chờ dữ liệu'
feed_history=[]
feed_ok=False
feed_updated=None
if SOURCE=='twelvedata': SYMBOL='XAU/USD'
BIND=os.getenv('BOT_BIND','127.0.0.1')
ORIGIN=os.getenv('DASHBOARD_ORIGIN','')
STARTED=int(time.time()*1000)
LOCK=threading.Lock()
KEYS=['open','high','low','close','ema20','ema50','atr']
from strategies import METHODS, VERSION, aggregate
HOOK_LOCK=threading.Lock()
def paper_path(): return DB.parent / "paper_v15.sqlite3"

def init(db=None):
    with closing(sqlite3.connect(db or DB)) as c, c:
        c.executescript("""CREATE TABLE IF NOT EXISTS bars (ts INTEGER PRIMARY KEY, payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS scans (ts INTEGER PRIMARY KEY, details TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS minutes (ts INTEGER PRIMARY KEY, payload TEXT NOT NULL);""")
        journals.init(c); alerts.init(c)

def validate(p, now=None, symbol=None):
    if not isinstance(p,dict) or p.get('symbol')!=(symbol or SYMBOL) or str(p.get('tf'))!=TF: raise ValueError('Sai mã giao dịch hoặc khung M5')
    ts=p.get('ts'); now=int(time.time()*1000) if now is None else now
    if type(ts) is not int or ts>now+30000 or ts<now-600000: raise ValueError('Nến quá hạn hoặc thời gian không hợp lệ')
    for k in KEYS:
        v=p.get(k)
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e9: raise ValueError('Dữ liệu lỗi: '+k)
    if not 0<p['low']<=min(p['open'],p['close'])<=max(p['open'],p['close'])<=p['high'] or p['atr']<=0: raise ValueError('OHLC/chỉ báo không hợp lệ')
    result={k:p[k] for k in ['symbol','tf','ts']+KEYS}
    if type(p.get('volume')) in (float,int) and math.isfinite(p['volume']) and p['volume']>0:result['volume']=p['volume']
    return result

def evaluate(p,advanced=None):
    return aggregate(advanced[0] if advanced else {})

def record(p, advanced=None, symbol=None, db=None, trends=None, allow_alert=True):
    p=validate(p,symbol=symbol); ts=p['ts']; signal=evaluate(p,advanced)
    values={k:advanced[1].get(k,'Chưa có dữ liệu') if advanced else 'Chưa đủ lịch sử nến' for k in METHODS}
    zones=advanced[3] if advanced else []
    with LOCK,closing(sqlite3.connect(db or DB)) as c, c:
        last=c.execute('SELECT MAX(ts) FROM bars').fetchone()[0]
        if last is not None and ts<=last: return {'status':'ignored_duplicate_or_old'}
        gap=last is not None and ts-last>300000
        plan=None; side=signal['side']
        why='Chưa đủ 2 phương pháp cùng hướng hoặc còn tín hiệu trái chiều.'
        if gap: why='Gián đoạn dữ liệu: không phát tín hiệu ở nến đầu sau khoảng trống.'
        elif side!='WAIT':
            d=max(1.5*p['atr'],0.5) if p['symbol'] in ('XAU/USD','OANDA:XAUUSD') else 1.5*p['atr']; entry=p['close']; sign=1 if side=='BUY' else -1
            sl=entry-sign*d; tp=entry+sign*2*d; tp1=entry+sign*d; tp3=entry+sign*3*d
            if min(sl,tp,tp1,tp3)>0:
                plan={'side':side,'ts':ts,'entry':entry,'sl':sl,'tp':tp,'tp1':tp1,'tp2':tp,'tp3':tp3,'risk_distance':d,'atr':p['atr']}
                why=f"{side}: {max(signal['buy'],signal['sell'])}/{signal['total']} phương pháp khả dụng cùng hướng; không có phiếu trái chiều. Mức giá tham chiếu, không đặt lệnh."
        method_results=journals.record(c,p,signal['votes'],values,trends or {},gap)
        consensus_plan=plan
        history=c.execute('SELECT b.payload,s.details FROM bars b JOIN scans s ON b.ts=s.ts WHERE b.ts<? ORDER BY b.ts DESC LIMIT 5000',(ts,)).fetchall()[::-1]
        stats=selector.historical(history,p['symbol'])
        previous=c.execute('SELECT MAX(ts) FROM ea_alerts').fetchone()[0]
        decision=selector.choose(signal,stats,plan,gap,previous is not None and ts-previous<selector.ALERT_COOLDOWN_MS)
        if not allow_alert and decision['status']=='ALERT':
            decision.update(status='WAIT',reason='Đã có nến M1 mới hơn; chờ bộ lọc M1.')
        plan=dict(plan,symbol=p['symbol']) if decision['status']=='ALERT' else None
        why=decision['reason']
        if plan: alerts.enqueue(c,plan,decision)
        details={'selection':decision,'consensus_plan':consensus_plan,'method_results':method_results,'version':VERSION,'signal':signal,'values':values,'why':why,'gap':gap,'zones':zones,'plan':plan,'ts':ts}
        c.execute('INSERT INTO bars VALUES (?,?)',(ts,json.dumps(p)))
        c.execute('INSERT INTO scans VALUES (?,?)',(ts,json.dumps(details,ensure_ascii=False)))
        return {'status':'signal' if plan else 'watch',**details}

def record_minute(p,m1,advanced,db,gap=False,now=None):
    """Separate M1-confirmed alert, never add partial M5 bars to the historical ledger."""
    from strategies import contiguous
    now=int(time.time()*1000) if now is None else now
    b=m1[-1]; t=b['ts']; signal=aggregate(advanced[0]); side=signal['side']; plan=None
    fresh=0<=now-t<=120000 and 0<t-p['ts']<300000 and contiguous(m1,60000,2)
    confirm=(side=='BUY' and b['close']>b['open']) or (side=='SELL' and b['close']<b['open'])
    if fresh and confirm and not gap:
        d=max(1.5*p['atr'],.5) if p['symbol'] in ('XAU/USD','OANDA:XAUUSD') else 1.5*p['atr']
        entry=b['close']; sign=1 if side=='BUY' else -1
        if min(entry-sign*d,entry+sign*3*d)>0 and d>0:
            plan=dict(symbol=p['symbol'],side=side,ts=t,entry=entry,sl=entry-sign*d,tp1=entry+sign*d,tp2=entry+sign*2*d,tp=entry+sign*2*d,tp3=entry+sign*3*d,risk_distance=d,atr=p['atr'],basis='M1_CONFIRM_M5_CONTEXT')
    with LOCK,closing(sqlite3.connect(db)) as c,c:
        previous=c.execute('SELECT MAX(ts) FROM ea_alerts').fetchone()[0]
        history=c.execute('SELECT b.payload,s.details FROM bars b JOIN scans s ON b.ts=s.ts ORDER BY b.ts DESC LIMIT 5000').fetchall()[::-1]
        stats=selector.historical(history,p['symbol'])
        decision=selector.choose(signal,stats,plan,gap,previous is not None and t-previous<selector.ALERT_COOLDOWN_MS)
        if not fresh:decision.update(status='WAIT',reason='Nến M1 thiếu hoặc quá hạn.')
        elif not confirm:decision.update(status='WAIT',reason='Chờ nến M1 xác nhận hướng của ít nhất 2/7 phương pháp.')
        plan=plan if decision['status']=='ALERT' else None
        if plan:alerts.enqueue(c,plan,decision)
    return dict(ts=t,bar_ts=p['ts'],version=VERSION,signal=signal,values=advanced[1],zones=advanced[3],selection=decision,why=decision['reason'],plan=plan,gap=gap)

def record_webhook(raw):
    """New TradingView protocol: one closed M5 candle and its actual M1 intrabars."""
    import feed
    from strategies import expanded
    if not isinstance(raw,dict) or raw.get('version')!='11.0' or raw.get('symbol')!=SYMBOL or raw.get('tf')!='5':raise ValueError('Cần webhook Pine V11, đúng mã và M5')
    now=int(time.time()*1000)
    def candle(x,step):
        if not isinstance(x,dict):raise ValueError('Nến không hợp lệ')
        t=x.get('ts'); keys=['open','high','low','close']
        if type(t) is not int or t%step or t>now or any(type(x.get(k)) not in (int,float) or not math.isfinite(x[k]) or abs(x[k])>1e9 for k in keys):raise ValueError('Nến không hợp lệ')
        if not 0<x['low']<=min(x['open'],x['close'])<=max(x['open'],x['close'])<=x['high']:raise ValueError('OHLC không hợp lệ')
        b={k:x[k] for k in ['ts']+keys};v=x.get('volume')
        if type(v) in (float,int) and math.isfinite(v) and v>0:b['volume']=v
        return b
    b=candle(raw.get('bar'),300000);t=b['ts'];mins=raw.get('m1',[])
    if now-t>600000 or not isinstance(mins,list) or len(mins)>5:raise ValueError('Nến quá hạn hoặc M1 không hợp lệ')
    mins=[candle(x,60000) for x in mins]
    if any(not t-300000<x['ts']<=t for x in mins) or len({x['ts'] for x in mins})!=len(mins):raise ValueError('M1 ngoài cửa sổ M5 hoặc trùng')
    with HOOK_LOCK:
        with LOCK,closing(sqlite3.connect(DB)) as c,c:
            last=c.execute('SELECT MAX(ts) FROM bars').fetchone()[0]
            if last is not None and t<=last:return {'status':'ignored_duplicate_or_old'}
            m=[json.loads(r[0]) for r in c.execute('SELECT payload FROM bars ORDER BY ts DESC LIMIT 299')][::-1]+[b]
            c.executemany('INSERT OR REPLACE INTO minutes VALUES (?,?)',[(x['ts'],json.dumps(x)) for x in mins]);c.execute('DELETE FROM minutes WHERE ts<?',(t-2*86400000,))
            m1=[json.loads(r[0]) for r in c.execute('SELECT payload FROM minutes WHERE ts<=? ORDER BY ts DESC LIMIT 1500',(t,))][::-1]
        p,_=feed.make_payload(m,SYMBOL);out=record(p,expanded(m,p,m1),trends={})
        if out['status']!='ignored_duplicate_or_old':paper.process(paper_path(),p,out)
        feed.publish_input(SYMBOL,m,p,m1)
        return out

def state(db=None):
    with LOCK,closing(sqlite3.connect(db or DB)) as c, c:
        bars=[json.loads(r[0]) for r in c.execute('SELECT payload FROM bars ORDER BY ts DESC LIMIT 100')][::-1]
        scans=[json.loads(r[0]) for r in c.execute('SELECT details FROM scans ORDER BY ts DESC LIMIT 100')]
        vn=timezone(timedelta(hours=7)); today=datetime.now(vn); midnight=today.replace(hour=0,minute=0,second=0,microsecond=0)
        start=int(midnight.timestamp()*1000); end=start+86400000
        rows=c.execute('SELECT details FROM scans WHERE ts>=? AND ts<?',(start,end)).fetchall()
        history=c.execute('SELECT b.payload,s.details FROM bars b JOIN scans s ON b.ts=s.ts ORDER BY b.ts DESC LIMIT 5000').fetchall()[::-1]
        method_history=journals.history(c,bars[-1]['symbol'] if bars else SYMBOL)
        ea_alerts=alerts.history(c)
        daily={'date':today.date().isoformat(),'signals':c.execute('SELECT COUNT(*) FROM ea_alerts WHERE ts>=? AND ts<?',(start,end)).fetchone()[0],'scans':len(rows)}
    if SOURCE=='twelvedata' and feed_history: bars=feed_history
    return {'ea_alerts':ea_alerts,'telegram_enabled':alerts.enabled(),'method_history':method_history,'source':SOURCE,'feed_status':feed_status,'feed_ok':feed_ok if SOURCE=='twelvedata' else None,'feed_updated':feed_updated,'symbol':SYMBOL,'bars':bars,'scans':scans,'today':daily,'win_stats':winstats.summarize(history),'server_time':int(time.time()*1000),'mode':'SIGNALS_ONLY'}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass # avoid logging webhook token
    def reply(self,code,obj,typ='application/json; charset=utf-8'):
        data=(json.dumps(obj,ensure_ascii=False) if not isinstance(obj,bytes) else obj)
        if isinstance(data,str): data=data.encode()
        self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        path=urlsplit(self.path).path
        if self.server.server_port!=int(os.getenv('PORT','8000')): return self.reply(404,{'error':'not found'})
        if os.getenv('SINGLE_PORT')=='1' and path!='/health':
            expected='Basic '+base64.b64encode((os.getenv('DASHBOARD_USER','aurum')+':'+os.getenv('DASHBOARD_PASSWORD','')).encode()).decode()
            if not hmac.compare_digest(self.headers.get('Authorization',''),expected):
                self.send_response(401); self.send_header('WWW-Authenticate','Basic realm="Chu Bo Doi EA"'); self.end_headers(); return
        if path=='/': return self.reply(200,(ROOT/'dashboard.html').read_bytes(),'text/html; charset=utf-8')
        assets={'/manifest.webmanifest':'application/manifest+json','/icon-192.png':'image/png','/icon-512.png':'image/png','/sw.js':'application/javascript','/offline.html':'text/html; charset=utf-8'}
        if path in assets: return self.reply(200,(ROOT/path[1:]).read_bytes(),assets[path])
        if path=='/health':
            import feed
            return self.reply(200,{'status':'ok','mode':'PAPER_ONLY','version':VERSION,'analysis_interval_seconds':feed.ANALYSIS_INTERVAL,'alert_cooldown_seconds':selector.ALERT_COOLDOWN_MS//1000,'source_candle_interval_seconds':feed.DATA_INTERVAL if SOURCE=='twelvedata' else 300})
        if path=='/api/state':
            if SOURCE=='twelvedata':
                import feed
                symbol=parse_qs(urlsplit(self.path).query).get('symbol',[feed.active_symbol])[0]
                if symbol not in CATALOG: return self.reply(400,{'error':'Mã không hỗ trợ'})
                result=feed.market_state(symbol)
                result['paper']=paper.snapshot(paper_path()); result['mode']='PAPER_ONLY'
                return self.reply(200,result)
            result=state()
            import feed
            result.update(analysis=feed.analysis_state(SYMBOL),analysis_interval_seconds=feed.ANALYSIS_INTERVAL)
            result['paper']=paper.snapshot(paper_path()); result['mode']='PAPER_ONLY'
            return self.reply(200,result)
        return self.reply(404,{'error':'not found'})
    def do_POST(self):
        path=urlsplit(self.path).path
        if SOURCE!='tradingview': return self.reply(405,{'error':'webhook disabled in Twelve Data mode'})
        if self.server.server_port==int(os.getenv('PORT','8000')) and os.getenv('SINGLE_PORT')!='1': return self.reply(405,{'error':'read only'})
        if len(TOKEN)<32 or not hmac.compare_digest(path.encode(),('/webhook/'+TOKEN).encode()): return self.reply(404,{'error':'not found'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=12000: raise ValueError('Kích thước yêu cầu không hợp lệ')
            p=json.loads(self.rfile.read(n)); out=record_webhook(p)
            self.reply(200,out)
        except (ValueError,TypeError,OverflowError) as e: self.reply(400,{'error':str(e)})
        except sqlite3.Error: self.reply(503,{'error':'database unavailable'})

if __name__=='__main__':
    print('BOOT V15.4: Python started; checking configuration',flush=True)
    if SOURCE not in ('tradingview','twelvedata'): raise SystemExit('DATA_SOURCE không hợp lệ')
    if SOURCE=='tradingview' and len(TOKEN)<32: raise SystemExit('Đặt TV_WEBHOOK_TOKEN ít nhất 32 ký tự ngẫu nhiên.')
    if SOURCE=='twelvedata' and not os.getenv('TWELVEDATA_API_KEY'): raise SystemExit('Thiếu TWELVEDATA_API_KEY')
    if os.getenv('SINGLE_PORT')=='1' and len(os.getenv('DASHBOARD_PASSWORD',''))<16: raise SystemExit('DASHBOARD_PASSWORD phải ít nhất 16 ký tự')
    if SOURCE=='tradingview': DB=DB.with_name('v15_'+DB.name)
    print('BOOT V15.4: configuration OK; initializing database',flush=True)
    init()
    print('BOOT V15.4: database ready',flush=True)
    port=int(os.getenv('PORT','8000'))
    server=ThreadingHTTPServer((BIND,port),Handler)
    print(f'BOOT V15.4: HTTP listening on {BIND}:{port}; health=/health',flush=True)
    if alerts.enabled():
        import sys
        threading.Thread(target=alerts.run,args=(sys.modules[__name__],),daemon=True).start()
    import feed, sys
    threading.Thread(target=feed.run_analysis,args=(sys.modules[__name__],),daemon=True).start()
    print('BOOT V15.4: cached analysis worker, 5 seconds',flush=True)
    if SOURCE=='twelvedata':
        threading.Thread(target=feed.run,args=(sys.modules[__name__],),daemon=True).start()
        print('BOOT V15.4: market data worker started',flush=True)
    elif os.getenv('SINGLE_PORT')!='1':
        hook=ThreadingHTTPServer((BIND,8001),Handler)
        threading.Thread(target=hook.serve_forever,daemon=True).start()
    server.serve_forever()
