import unittest, tempfile, time, sqlite3
from pathlib import Path
import strategies as s, selector, bot, feed, alerts, journals
class V14(unittest.TestCase):
 def test_catalog(self): self.assertEqual(s.METHODS,('SMC + ICT','Price Action','MACD + EMA'))
 def test_buy(self): self.assertEqual(s.aggregate(dict(zip(s.METHODS,[1,1,0])))['side'],'BUY')
 def test_sell(self): self.assertEqual(s.aggregate(dict(zip(s.METHODS,[-1,-1,None])))['side'],'SELL')
 def test_conflict(self): self.assertEqual(s.aggregate(dict(zip(s.METHODS,[1,1,-1])))['side'],'WAIT')
 def test_single(self): self.assertEqual(s.aggregate({s.METHODS[2]:1})['side'],'WAIT')
 def test_macd_trend(self):
  m=[dict(ts=(i+1)*300000,open=100+i*.03,high=101+i*.03,low=99+i*.03,close=100.2+i*.03+i*i*.0002) for i in range(300)]
  # maintain OHLC bounds as trend accelerates
  for b in m: b['high']=max(b['high'],b['close']+.01)
  p,_=feed.make_payload(m,'XAU/USD');v,d,*_=s.expanded(m,p);self.assertEqual(v['MACD + EMA'],1);self.assertIn('Hist',d['MACD + EMA'])
 def test_selector(self):
  sig=s.aggregate(dict(zip(s.METHODS,[1,1,0])));stats={(k,1):dict(n=100,rate=75,lower95=65,qualified=True) for k in s.METHODS[:2]};p={'side':'BUY'}
  d=selector.choose(sig,stats,p);self.assertEqual(d['status'],'ALERT');self.assertEqual(len(d['qualified_methods']),2);self.assertEqual(selector.choose(sig,stats,p,cooldown=True)['status'],'WAIT');self.assertEqual(selector.choose(sig,{},p)['status'],'WAIT')
 def test_journal_and_record(self):
  with tempfile.TemporaryDirectory() as t:
   db=Path(t)/'test.db';bot.init(db);ts=int(time.time()*1000)//300000*300000;p=dict(symbol='XAU/USD',tf='5',ts=ts,open=100,high=102,low=99,close=101,ema20=100,ema50=99,atr=1)
   out=bot.record(p,(dict(zip(s.METHODS,[1,1,0])),{},None,[]),symbol='XAU/USD',db=db);self.assertIsNone(out['plan']);self.assertEqual(len(out['method_results']),3);self.assertEqual(len(bot.state(db)['method_history']),2);self.assertEqual(bot.record(p,symbol='XAU/USD',db=db)['status'],'ignored_duplicate_or_old')
 def test_telegram_message(self):
  p=dict(side='BUY',symbol='XAU/USD',ts=0,entry=100,sl=99,tp1=101,tp2=102,tp3=103,selection=dict(qualified_methods=['SMC + ICT','MACD + EMA'],best=dict(method='MACD + EMA',rate=70,n=100,lower95=60)));self.assertIn('MACD + EMA',alerts.message(p));self.assertNotIn('Nhện',alerts.message(p))
if __name__=='__main__':unittest.main()
