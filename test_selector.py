import unittest,sqlite3,os,time,tempfile
from pathlib import Path
from unittest.mock import patch
import selector,alerts,bot
from strategies import METHODS,aggregate
from test_bot import sample,votes

def rows(n=13*53):
 return [(dict(ts=i*300000,close=100,high=102,low=99.9,atr=1,symbol='EUR/USD'),{'signal':{'votes':{METHODS[j]:1 for j in (0,1,2)}}}) for i in range(n)]
class SelectorTests(unittest.TestCase):
 def test_history(self):
  s=selector.historical(rows(),'EUR/USD');self.assertTrue(s[(METHODS[0],1)]['qualified']);self.assertNotIn((METHODS[0],-1),s);self.assertFalse(selector.historical(rows(20),'EUR/USD')[(METHODS[0],1)]['qualified']);self.assertFalse(selector.historical(rows(),'XAU/USD'))
 def test_gate(self):
  s=selector.historical(rows(),'EUR/USD');v=aggregate({METHODS[j]:1 for j in (0,1,2)});p={'side':'BUY'}
  self.assertEqual(selector.choose(v,s,p)['status'],'ALERT');self.assertEqual(selector.choose(v,{},p)['status'],'WAIT');self.assertEqual(selector.choose(v,s,p,gap=True)['status'],'WAIT');self.assertEqual(selector.choose(v,s,p,cooldown=True)['status'],'WAIT');self.assertEqual(selector.choose(v,s,None)['status'],'WAIT')
 def test_same_agent_not_enough(self):
  v=aggregate({METHODS[j]:1 for j in (0,6,2)});a=dict(n=50,rate=80,lower95=65,qualified=True);self.assertEqual(selector.choose(v,{(METHODS[j],1):a for j in (0,6)},{'side':'BUY'})['status'],'WAIT')
 def test_integration(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'x.db';bot.init(db);t=int(time.time()*1000)-1000
   with patch('bot.selector.historical',return_value={(METHODS[j],1):dict(n=60,rate=80,lower95=70,qualified=True) for j in (0,1,2)}):
    r=bot.record(sample(t),votes(),db=db);self.assertEqual(r['selection']['status'],'ALERT');self.assertIsNotNone(r['plan']);self.assertEqual(len(bot.state(db)['ea_alerts']),1);self.assertEqual(bot.record(sample(t),votes(),db=db)['status'],'ignored_duplicate_or_old')
 def test_no_data_no_plan(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'x.db';bot.init(db);r=bot.record(sample(int(time.time()*1000)-1000),votes(),db=db);self.assertIsNone(r['plan']);self.assertIsNotNone(r['consensus_plan'])
 def test_delivery(self):
  with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'123:abc','TELEGRAM_CHAT_ID':'123'}):
   db=Path(d)/'x.db';c=sqlite3.connect(db);alerts.init(c);alerts.enqueue(c,{'ts':1000},{}) ;c.commit();c.close()
   with patch('alerts.send') as send:alerts.deliver(db,now=2000);alerts.deliver(db,now=2000);self.assertEqual(send.call_count,1)
   c=sqlite3.connect(db);self.assertEqual(alerts.history(c)[0]['delivery'],'sent');c.close()
