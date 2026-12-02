import unittest,tempfile,time
from pathlib import Path
import bot
from strategies import METHODS

def sample(ts):return dict(symbol=bot.SYMBOL,tf='5',ts=ts,open=3583.8,high=3584.3,low=3583.5,close=3584,ema20=3580,ema50=3575,atr=2)
def votes(side=1):return ({k:side if i<3 else 0 for i,k in enumerate(METHODS)},{k:'test' for k in METHODS},25,[])
class Tests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.old=bot.DB;bot.DB=Path(self.tmp.name)/'test.db';bot.init();self.ts=int(time.time()*1000)-1000
 def tearDown(self):bot.DB=self.old;self.tmp.cleanup()
 def test_buy(self):
  r=bot.record(sample(self.ts),votes());p=r['consensus_plan'];self.assertEqual((p['side'],p['sl'],p['tp1'],p['tp2'],p['tp3']),('BUY',3581,3587,3590,3593));self.assertEqual(len(r['signal']['votes']),7)
 def test_sell(self):
  p=bot.record(sample(self.ts),votes(-1))['consensus_plan'];self.assertEqual((p['side'],p['sl'],p['tp1'],p['tp2'],p['tp3']),('SELL',3587,3581,3578,3575))
 def test_wait_no_data(self):self.assertIsNone(bot.record(sample(self.ts))['plan'])
 def test_conflict(self):
  v=votes();v[0][METHODS[-1]]=-1;self.assertIsNone(bot.record(sample(self.ts),v)['plan'])
 def test_duplicate(self):
  p=sample(self.ts);bot.record(p);self.assertEqual(bot.record(p)['status'],'ignored_duplicate_or_old')
 def test_gap(self):
  bot.record(sample(self.ts-500000));self.assertIsNone(bot.record(sample(self.ts),votes())['plan'])
 def test_invalid(self):
  p=sample(self.ts);p['atr']=float('nan');self.assertRaises(ValueError,bot.record,p)
 def test_webhook(self):
  t=self.ts//300000*300000;b={k:v for k,v in sample(t).items() if k in ['ts','open','high','low','close']};raw=dict(version='11.0',symbol=bot.SYMBOL,tf='5',bar=b,m1=[])
  self.assertEqual(bot.record_webhook(raw)['status'],'watch');self.assertEqual(bot.record_webhook(raw)['status'],'ignored_duplicate_or_old');self.assertRaises(ValueError,bot.record_webhook,dict(raw,version='10.0'))
