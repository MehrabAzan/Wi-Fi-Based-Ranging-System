import argparse
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import statistics
import threading
import time
from Ranging import A, N, distance, valid_rssi

class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.samples = deque(maxlen=5)
        self.last = None
        self.raw = None

    def accept(self, value):
        if not valid_rssi(value):
            raise ValueError('RSSI must be a finite number between -100 and -10')
        with self.lock:
            now = time.monotonic()
            if self.last is None or now-self.last > 8:
                self.samples.clear()
            self.samples.append(value)
            self.raw, self.last = value, now

    def snapshot(self):
        with self.lock:
            age = None if self.last is None else time.monotonic()-self.last
            status = 'waiting' if age is None else ('stale' if age > 8 else 'live')
            rssi = statistics.median(self.samples) if self.samples else None
            d = distance(rssi) if rssi is not None else None
            return dict(status=status, age_s=age, raw_rssi=self.raw, median_rssi=rssi,
                        distance_m=d if status == 'live' else None,
                        outside_calibration=d is not None and not 1 <= d <= 5,
                        bearing_deg=45, bearing_measured=False, A=A, n=N)

state = State()
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, code, data, kind='application/json'):
        body = json.dumps(data, allow_nan=False).encode() if kind == 'application/json' else data
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/api/state':
            self.reply(200, rangingState.snapshot())
        elif self.path == '/':
            self.reply(200, Path(__file__).with_name('radar.html').read_bytes(), 'text/html; charset=utf-8')
        else:
            self.reply(404, {'error':'Not found'})

    def do_POST(self):
        if self.path != '/api/rssi':
            return self.reply(404, {'error':'Not found'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 1024:
                raise ValueError('Body must be 1-1024 bytes')
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError('Expected JSON object')
            rangingState.accept(payload.get('rssi'))
        except (ValueError, TypeError, TimeoutError) as exc:
            return self.reply(400, {'error': str(exc)})
        self.reply(200, {'ok':True})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='10.42.0.1')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    print(f'Calibration A={A:.4f} dBm, n={N:.4f}; http://{args.host}:{args.port}', flush=True)
    ThreadingHTTPServer((args.host,args.port), Handler).serve_forever()