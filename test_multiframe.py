import unittest
from unittest.mock import patch
from test_feed import bars
import strategies as s,feed,selector
class MultiFrameTests(unittest.TestCase):
 def test_all_four_frames(self):
  t=1800000000000;m1=bars(60000,t,3000);m=s.resample(m1,300000,60000);p,_=feed.make_payload(m,'XAU/USD')
  with patch('strategies.scan_frame',wraps=s.scan_frame) as scan:
   v,d,_,_=s.expanded(m,p,m1,asof=t)
   self.assertEqual([c.args[1] for c in scan.call_args_list],[60000,300000,900000,1800000]);self.assertTrue(all(len(c.args[0])>=60 for c in scan.call_args_list));self.assertTrue(all(all(f+':' in x for f in s.FRAMES) for x in d.values()))
 def test_one_frame_one_method(self):
  t=1800000000000;m1=bars(60000,t,3000);m=s.resample(m1,300000,60000);p,_=feed.make_payload(m,'XAU/USD')
  def fake(b,step):
   return ({k:1 if step==1800000 and k==s.METHODS[0] else 0 for k in s.METHODS},{k:'test' for k in s.METHODS},20,[])
  with patch('strategies.scan_frame',side_effect=fake):
   v,*_=s.expanded(m,p,m1,asof=t);sig=s.aggregate(v);self.assertEqual(sig['side'],'BUY');self.assertEqual(sig['buy'],1);self.assertEqual(selector.choose(sig,{},dict(side='BUY'))['status'],'ALERT')
 def test_no_duplicate_votes(self):
  t=1800000000000;m1=bars(60000,t,3000);m=s.resample(m1,300000,60000);p,_=feed.make_payload(m,'XAU/USD')
  def fake(b,step):return ({k:1 if k==s.METHODS[0] else 0 for k in s.METHODS},{k:'' for k in s.METHODS},20,[])
  with patch('strategies.scan_frame',side_effect=fake):self.assertEqual(s.aggregate(s.expanded(m,p,m1)[0])['buy'],1)
 def test_m30_no_partial(self):
  t=1800000000000;m=bars(300000,t+300000,361);r=s.resample(m,1800000,300000);self.assertEqual(r[-1]['ts'],t)
