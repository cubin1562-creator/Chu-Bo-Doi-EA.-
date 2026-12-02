import unittest,tempfile,time,sqlite3
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import bot,feed,strategies as s,alerts
from test_feed import bars
class MinuteTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'test.db';bot.init(self.db)
  self.t=int(time.time()*1000)//300000*300000
  self.p=dict(symbol='XAU/USD',tf='5',ts=self.t,open=100,high=102,low=99,close=101,ema20=100,ema50=99,atr=1)
  self.a=(dict(zip(s.METHODS,[1,1,0,0,0,0,0])),{},None,[])
 def tearDown(self):self.tmp.cleanup()
 def test_minute_new_alerts_no_duplicate_no_m5_pollution(self):
  bot.record(self.p,self.a,symbol='XAU/USD',db=self.db)
  for offset in (60000,120000):
   m1=bars(60000,self.t+offset,30);m1[-1].update(open=100,close=101+offset/60000,high=105)
   a=bot.record_minute(self.p,m1,self.a,self.db,now=self.t+offset+1000)
   self.assertEqual(a['selection']['status'],'ALERT');self.assertEqual(a['plan']['entry'],m1[-1]['close']);self.assertEqual(a['plan']['tp3'],m1[-1]['close']+4.5)
   self.assertEqual(bot.record_minute(self.p,m1,self.a,self.db,now=self.t+offset+2000)['selection']['status'],'WAIT')
  with closing(sqlite3.connect(self.db)) as c:
   self.assertEqual(c.execute('select count(*) from bars').fetchone()[0],1);self.assertEqual(c.execute('select count(*) from ea_alerts').fetchone()[0],3)
 def test_minute_stale_conflict_gap(self):
  m=bars(60000,self.t+60000,30);m[-1].update(open=100,close=101)
  for a,gap,now in [(self.a,True,self.t+61000),(self.a,False,self.t+181000),((dict(zip(s.METHODS,[1,0,-1])),{},None,[]),False,self.t+61000)]:
   self.assertIsNone(bot.record_minute(self.p,m,a,self.db,gap=gap,now=now)['plan'])
  m[-1]['close']=99;self.assertIsNotNone(bot.record_minute(self.p,m,(dict(zip(s.METHODS,[1])),{},None,[]),self.db,now=self.t+61000)['plan'])
 def test_resample_m1_to_m5_no_partial(self):
  m=bars(60000,self.t+120000,1502);r=s.resample(m,300000,60000);self.assertEqual(r[-1]['ts'],self.t);self.assertEqual(len(r),300)
 def test_m1_context_uses_latest_closed_minute(self):
  m=bars(300000,self.t,300);m1=bars(60000,self.t+60000,1501);p,_=feed.make_payload(m,'XAU/USD')
  with patch('strategies.structure',wraps=s.structure) as f:
   s.expanded(m,p,m1,asof=self.t+60000);self.assertEqual(f.call_args_list[0].args[0][-1]['ts'],self.t+60000)
 def test_m5_alert_can_be_suppressed_when_newer_m1(self):
  a=bot.record(self.p,self.a,symbol='XAU/USD',db=self.db,allow_alert=False);self.assertIsNone(a['plan']);self.assertEqual(a['selection']['status'],'WAIT')
 def test_minute_feed_cache_expires(self):
  m=bars(300000,self.t,300);p,_=feed.make_payload(m,'XAU/USD');m1=bars(60000,self.t+60000,1501)
  feed.publish_input('XAU/USD',m,p,m1,asof=self.t+60000)
  try:
   self.assertIsNotNone(feed.analysis_tick('XAU/USD',self.t+61000));self.assertIsNone(feed.analysis_tick('XAU/USD',self.t+180001))
  finally:feed.invalidate_input('XAU/USD')
