import json
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import Ranging as ranging
import Server as server

class Tests(unittest.TestCase):
    def test_filter_and_parser(self):
        for v in [0, 1, -101, -9, True, None, 'NaN', float('nan'), float('inf')]:
            self.assertFalse(ranging.valid_rssi(v))
        self.assertEqual(ranging.parse_rssi(' Noise : -90 dBm\n RSSI : -48 dBm\n'), -48)
        for output in ['RSSI : 0', 'RSSI : <redacted>', 'RSSI : -40\nRSSI : -50', 'Chain RSSI : -40']:
            with self.assertRaises(ValueError): ranging.parse_rssi(output)
    def test_fit(self):
        self.assertAlmostEqual(ranging.A, -40.663545, places=5)
        self.assertAlmostEqual(ranging.N, 1.120139576)
        self.assertAlmostEqual(ranging.distance(ranging.A), 1)
        self.assertGreater(ranging.distance(-50), ranging.distance(-40))
    def test_stale(self):
        s=server.State()
        self.assertEqual(s.snapshot()['status'], 'waiting')
        with patch('Server.time.monotonic', return_value=100): s.accept(-40)
        with patch('Server.time.monotonic', return_value=109):
            self.assertEqual(s.snapshot()['status'], 'stale')
            self.assertIsNone(s.snapshot()['distance_m'])
            with self.assertRaises(ValueError): s.accept(0)
            self.assertEqual(s.last, 100)
            s.accept(-60)
            self.assertEqual(s.snapshot()['median_rssi'], -60)
    def test_http(self):
        server.state=server.State()
        http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{http.server_port}'
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            for value, code in [(-48,200),(0,400),(True,400),('bad',400)]:
                req=urllib.request.Request(url+'/api/rssi',data=json.dumps({'rssi':value}).encode())
                try:
                    with opener.open(req) as r: self.assertEqual(r.status,code)
                except urllib.error.HTTPError as e: self.assertEqual(e.code,code)
            with opener.open(url+'/api/state') as r:
                state=json.load(r);self.assertEqual(state['status'],'live');self.assertFalse(state['bearing_measured'])
            with opener.open(url+'/') as r: self.assertIn(b'illustrative',r.read())
        finally:
            http.shutdown();http.server_close();thread.join()

if __name__=='__main__': unittest.main()