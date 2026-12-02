"""Optional Telegram delivery, server-side only. One attempt per queued alert."""
import os, time, json, sqlite3, re
from contextlib import closing
from urllib.request import Request,urlopen
from datetime import datetime,timezone,timedelta

def enabled():return bool(re.fullmatch(r'\d+:[A-Za-z0-9_-]+',os.getenv('TELEGRAM_BOT_TOKEN','')) and re.fullmatch(r'-?\d+',os.getenv('TELEGRAM_CHAT_ID','')))
def init(c):c.execute('CREATE TABLE IF NOT EXISTS ea_alerts (ts INTEGER PRIMARY KEY,payload TEXT NOT NULL,delivery TEXT NOT NULL)')
def enqueue(c,p,selection):
    item=dict(p,selection=selection);c.execute('INSERT OR IGNORE INTO ea_alerts VALUES (?,?,?)',(p['ts'],json.dumps(item,ensure_ascii=False),'pending' if enabled() else 'in_app'))
def history(c):return [dict(json.loads(p),delivery=d) for p,d in c.execute('SELECT payload,delivery FROM ea_alerts ORDER BY ts DESC LIMIT 30')]
def message(p):
    selection=p['selection']; best=selection.get('best'); t=datetime.fromtimestamp(p['ts']/1000,timezone(timedelta(hours=7))).strftime('%d/%m %H:%M')
    lines=[f'CHÚ BỘ ĐỘI EA V15.4 · {p["side"]} {p["symbol"]} · {t} ICT',*(f'{k.upper()}: {p[k]:.8g}' for k in ('entry','sl','tp1','tp2','tp3')),f'Phương pháp đồng thuận: {", ".join(selection.get("agreed_methods",[]))}']
    lines.append(f'{best["method"]}: TP1 lịch sử {best["rate"]}% / {best["n"]} mẫu (tham khảo).' if best else 'Chưa đủ mẫu thống kê lịch sử.')
    if p.get('basis')=='M1_CONFIRM_M5_CONTEXT':lines.append('M1 xác nhận trên bối cảnh M5 đã đóng; không nằm trong thống kê giao dịch M5.')
    lines.append('Tín hiệu tham chiếu/demo; không phải xác suất thắng lệnh mới; chưa gồm phí.')
    return '\n'.join(lines)
def send(p):
    token=os.environ['TELEGRAM_BOT_TOKEN']; chat=os.environ['TELEGRAM_CHAT_ID']
    req=Request('https://api.telegram.org/bot'+token+'/sendMessage',data=json.dumps({'chat_id':chat,'text':message(p)}).encode(),headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=10) as r:
        if not json.load(r).get('ok'):raise ValueError('Telegram rejected')
def deliver(db,now=None):
    if not enabled():return
    now=int(time.time()*1000) if now is None else now
    with closing(sqlite3.connect(db,timeout=5)) as c,c:
        init(c);c.execute("UPDATE ea_alerts SET delivery='expired' WHERE delivery='pending' AND ts<?",(now-600000,))
        row=c.execute("SELECT ts,payload FROM ea_alerts WHERE delivery='pending' ORDER BY ts LIMIT 1").fetchone()
        if not row:return
        if not c.execute("UPDATE ea_alerts SET delivery='attempting' WHERE ts=? AND delivery='pending'",(row[0],)).rowcount:return
    try:send(json.loads(row[1])); status='sent'
    except Exception:status='failed' # no duplicate retries after ambiguous transport failure; no credentials logged
    with closing(sqlite3.connect(db,timeout=5)) as c,c:c.execute('UPDATE ea_alerts SET delivery=? WHERE ts=?',(status,row[0]))
def run(bot):
    while True:
        try:
            paths=[bot.DB] if bot.SOURCE=='tradingview' else list(bot.DB.parent.glob('v15_*.sqlite3'))
            for db in paths:
                if db.exists():deliver(db)
        except Exception:print('EA alert delivery: database error',flush=True)
        time.sleep(2)
