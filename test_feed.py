import unittest,math
from datetime import datetime,timezone
import feed,bot,strategies as s

def bars(step,t,n,volume=True):
 return [dict(ts=t-(n-1-i)*step,open=100+i*.01,high=101+i*.01,low=99+i*.01,close=100.3+i*.01+math.sin(i)*.2,**({'volume':10+i%5} if volume else {})) for i in range(n)]
class FeedTests(unittest.TestCase):
 def test_closed_only(self):
  now=int(datetime(2026,1,1,0,5,tzinfo=timezone.utc).timestamp());row={'open':'10','high':'12','low':'9','close':'11'};raw={'values':[dict(row,datetime='2026-01-01 00:05:00'),dict(row,datetime='2026-01-01 00:00:00')]};self.assertEqual(len(feed.parse(raw,'5min',now)),1);self.assertEqual(len(feed.parse(raw,'1min',now)),1)
 def test_api_error(self):
  with self.assertRaises(ValueError):feed.parse({'status':'error'},'5min',0)
 def test_all_methods(self):
  t=int(datetime(2026,1,1,12,tzinfo=timezone.utc).timestamp()*1000);m=bars(300000,t,300);m1=bars(60000,t,1500);p,h=feed.make_payload(m,bot.SYMBOL);bot.validate(p,now=t);v,d,a,z=s.expanded(m,p,m1);self.assertEqual(tuple(v),s.METHODS);self.assertEqual(len(h),100);self.assertTrue(all(x in (-1,0,1) for x in v.values()));self.assertTrue(all(x['low']<=x['high'] for x in z))
 def test_missing_volume(self):
  t=1800000000000;m=bars(300000,t,300,False);p,_=feed.make_payload(m,bot.SYMBOL);v,*_=s.expanded(m,p);self.assertIsNone(v[s.METHODS[1]]);self.assertIsNone(v[s.METHODS[2]])
 def test_resample_no_partial(self):
  m=bars(300000,1200000,4);a=s.resample(m);self.assertEqual([b['ts'] for b in a],[900000]);self.assertEqual(a[0]['volume'],sum(x['volume'] for x in m[:3]))
 def test_gap_no_signals(self):
  m=bars(300000,1800000000000,300);del m[-5];p,_=feed.make_payload(m,bot.SYMBOL);v,*_=s.expanded(m,p);self.assertTrue(all(x is None for x in v.values()))
 def test_future_m1_ignored(self):
  t=int(datetime(2026,1,1,12,tzinfo=timezone.utc).timestamp()*1000);m=bars(300000,t,300);m1=bars(60000,t,1500);p,_=feed.make_payload(m,bot.SYMBOL);self.assertEqual(s.expanded(m,p,m1),s.expanded(m,p,m1+[dict(m1[-1],ts=t+60000,close=999)]))
 def test_supertrend_adx(self):
  m=bars(300000,1800000000000,300);self.assertIn(s.supertrend(m)[0],(-1,1));self.assertTrue(0<=s.adx_dmi(m)[0]<=100)
 def test_vwap_gap(self):
  t=int(datetime(2026,1,1,0,5,tzinfo=timezone.utc).timestamp()*1000);m=bars(60000,t,5);self.assertIsNotNone(s.vwap_setup(m,60000)[1]);self.assertIsNone(s.vwap_setup(m[1:],60000)[1])
