import unittest,time
from unittest.mock import patch
import feed,strategies
from test_feed import bars
class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.t=int(time.time()*1000)//300000*300000
        self.symbol='XAU/USD'
        m=bars(300000,self.t,300);p,_=feed.make_payload(m,self.symbol)
        feed.publish_input(self.symbol,m,p,bars(60000,self.t,1500))
    def tearDown(self):feed.invalidate_input(self.symbol)
    def test_actual_recalculation_without_api(self):
        with patch('strategies.expanded',wraps=strategies.expanded) as f,patch('feed.fetch',side_effect=AssertionError('No API on scan')):
            a=feed.analysis_tick(self.symbol,self.t+1000);b=feed.analysis_tick(self.symbol,self.t+6000)
            self.assertEqual(f.call_count,2);self.assertEqual(b['ts']-a['ts'],5000);self.assertEqual(a['signal'],b['signal']);self.assertEqual(a['bar_ts'],b['bar_ts']);self.assertEqual(feed.ANALYSIS_INTERVAL,5)
    def test_expired_input(self):
        self.assertIsNotNone(feed.analysis_tick(self.symbol,self.t+1));self.assertIsNone(feed.analysis_tick(self.symbol,self.t+600001));self.assertIsNone(feed.analysis_state(self.symbol))
    def test_invalidated_input(self):
        feed.analysis_tick(self.symbol,self.t+1);feed.invalidate_input(self.symbol);self.assertIsNone(feed.analysis_tick(self.symbol,self.t+3000));self.assertIsNone(feed.analysis_state(self.symbol))
    def test_scanner_freshness_window(self):
        result=feed.analysis_tick(self.symbol,self.t+1000)
        with patch('feed.time.time',return_value=(result['ts']+14999)/1000):
            self.assertIsNotNone(feed.analysis_state(self.symbol))
        with patch('feed.time.time',return_value=(result['ts']+15001)/1000):
            self.assertIsNone(feed.analysis_state(self.symbol))
