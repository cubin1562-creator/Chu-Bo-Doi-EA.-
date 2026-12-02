import unittest,tempfile,time,itertools
from pathlib import Path
import strategies as s,selector,bot,alerts
class V15(unittest.TestCase):
 def test_catalog(self):self.assertEqual(s.METHODS,('EMA Trend Pullback','SMC + ICT M1, M5, M15','VWAP Scalping M1, M5','Bollinger Bands + RSI','Breakout + Retest','Price Action','Supertrend + ADX'))
 def test_all_vote_combinations(self):
  for v in itertools.product((None,0,1,-1),repeat=7):
   sig=s.aggregate(dict(zip(s.METHODS,v)));want='BUY' if v.count(1)>=2 and -1 not in v else 'SELL' if v.count(-1)>=2 and 1 not in v else 'WAIT';self.assertEqual(sig['side'],want)
   p={'side':want} if want!='WAIT' else None
   self.assertEqual(selector.choose(sig,{},p)['status'],'ALERT' if p else 'WAIT')
 def test_guard(self):
  sig=s.aggregate(dict(zip(s.METHODS,[1,1,0])));p={'side':'BUY'}
  for kw in ('gap','cooldown'):self.assertEqual(selector.choose(sig,{},p,**{kw:True})['status'],'WAIT')
  self.assertEqual(selector.choose(sig,{},p)['agreed_methods'],list(s.METHODS[:2]));self.assertIsNone(selector.choose(sig,{},p)['best'])
 def test_stats_optional(self):
  sig=s.aggregate(dict(zip(s.METHODS,[1,1])));stats={(s.METHODS[0],1):dict(n=100,rate=40,lower95=31,qualified=False)};d=selector.choose(sig,stats,{'side':'BUY'});self.assertEqual(d['status'],'ALERT');self.assertEqual(d['best']['rate'],40)
 def test_record(self):
  with tempfile.TemporaryDirectory() as t:
   db=Path(t)/'test.db';bot.init(db);ts=int(time.time()*1000)//300000*300000-300000;p=dict(symbol='XAU/USD',tf='5',ts=ts,open=100,high=102,low=99,close=101,ema20=100,ema50=99,atr=1)
   out=bot.record(p,(dict(zip(s.METHODS,[1,1,0])),{},None,[]),symbol='XAU/USD',db=db);self.assertEqual(out['status'],'signal');self.assertEqual(out['plan']['tp3'],105.5);self.assertEqual(len(out['method_results']),7);self.assertEqual(len(bot.state(db)['method_history']),2);self.assertEqual(bot.record(p,symbol='XAU/USD',db=db)['status'],'ignored_duplicate_or_old');p['ts']+=300000;self.assertEqual(bot.record(p,(dict(zip(s.METHODS,[1,1])),{},None,[]),symbol='XAU/USD',db=db)['selection']['status'],'ALERT');self.assertEqual(len(bot.state(db)['ea_alerts']),2);self.assertEqual(bot.record(p,symbol='XAU/USD',db=db)['status'],'ignored_duplicate_or_old');self.assertEqual(len(bot.state(db)['ea_alerts']),2)
 def test_cooldown_boundary(self):
  self.assertEqual(selector.ALERT_COOLDOWN_MS,300000)
  sig=s.aggregate(dict(zip(s.METHODS,[1,1])));p={'side':'BUY'}
  for elapsed,expected in [(299999,'WAIT'),(300000,'ALERT'),(300001,'ALERT')]:
   self.assertEqual(selector.choose(sig,{},p,cooldown=elapsed<selector.ALERT_COOLDOWN_MS)['status'],expected)
 def test_telegram_no_stats(self):
  p=dict(side='BUY',symbol='XAU/USD',ts=0,entry=100,sl=99,tp1=101,tp2=102,tp3=103,selection=dict(agreed_methods=list(s.METHODS[:2]),best=None));self.assertIn('Chưa đủ mẫu',alerts.message(p));self.assertIn('EMA Trend Pullback',alerts.message(p))
if __name__=='__main__':unittest.main()
