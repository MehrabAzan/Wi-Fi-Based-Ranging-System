import math
import re

POINTS = [(1, -41.5), (2, -41.4), (3, -48.1), (5, -48.2)]
xs = [math.log10(d) for d, _ in POINTS]
ys = [r for _, r in POINTS]
xbar, ybar = sum(xs)/len(xs), sum(ys)/len(ys)
SLOPE = sum((x-xbar)*(y-ybar) for x,y in zip(xs,ys))/sum((x-xbar)**2 for x in xs)
A = ybar - SLOPE*xbar
N = -SLOPE/10

def valid_rssi(value):
    return type(value) in (int, float) and math.isfinite(value) and -100 <= value <= -10

def distance(rssi):
    return 10 ** ((A-rssi)/(10*N))

def parse_rssi(output):
    # Exact label excludes noise, per-chain values, and similarly named fields.
    hits = re.findall(r'^\s*RSSI\s*:\s*(-?\d+(?:\.\d+)?)\s*(?:dBm)?\s*$', output, re.M | re.I)
    if len(hits) != 1:
        raise ValueError('Expected exactly one unredacted RSSI field')
    value = float(hits[0])
    if not valid_rssi(value):
        raise ValueError('Invalid RSSI (allowed -100 to -10 dBm)')
    return value
