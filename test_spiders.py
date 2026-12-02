import unittest,sqlite3
import spiders
from strategies import METHODS
class SpiderTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');spiders.init(self.c);self.p=dict(symbol='XAU/USD',ts=300000,close=100,atr=2,low=99,high=101)
 def tearDown(self):self.c.close()
 def runscan(self,v,gap=False):return spiders.record(self.c,self.p,v,{}, {},gap)
 def test_independent_opposing_signals(self):
  a=self.runscan({METHODS[0]:1,METHODS[6]:-1});self.assertEqual(a[0]['side'],'MIXED');self.assertEqual(len(spiders.history(self.c,'XAU/USD')),2);self.assertEqual(a[0]['methods'][0]['trade']['tp3'],109)
 def test_no_duplicate_open(self):
  self.runscan({METHODS[0]:1});self.p.update(ts=600000,high=102);self.runscan({METHODS[0]:1});self.assertEqual(len(spiders.history(self.c,'XAU/USD')),1)
 def test_tp_progress(self):
  self.runscan({METHODS[0]:1});self.p.update(ts=600000,high=106,low=99);a=self.runscan({});self.assertEqual(a[0]['methods'][0]['trade']['hit'],2);self.p.update(ts=900000,high=110);self.assertEqual(self.runscan({})[0]['methods'][0]['trade']['status'],'TP3')
 def test_stop_first(self):
  self.runscan({METHODS[0]:1});self.p.update(ts=600000,high=110,low=96);t=self.runscan({METHODS[0]:1})[0]['methods'][0]['trade'];self.assertEqual((t['status'],t['hit']),('SL',0));self.assertEqual(len(spiders.history(self.c,'XAU/USD')),1)
 def test_gap(self):
  self.runscan({METHODS[0]:1});self.p.update(ts=900000);a=self.runscan({METHODS[1]:1},True);self.assertEqual(a[0]['methods'][0]['trade']['status'],'GAP');self.assertIsNone(a[1]['methods'][0]['trade'])
 def test_na(self):self.assertEqual(self.runscan({})[0]['side'],'N/A')
 def test_symbol_isolation(self):
  self.runscan({METHODS[0]:1});self.p.update(symbol='EUR/USD');self.assertIsNone(self.runscan({})[0]['methods'][0]['trade'])
