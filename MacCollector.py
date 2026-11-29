import argparse
import json
import re
import subprocess
import time
import urllib.request
from Ranging import parse_rssi

def measure():
    result = subprocess.run(['sudo','-n','/usr/bin/wdutil','info'], capture_output=True, text=True, timeout=6)
    if result.returncode:
        raise ValueError('wdutil failed; run sudo -v in this Mac terminal again')
    # When macOS exposes SSID, reject a known wrong network. Redacted SSID cannot be verified.
    ssids = re.findall(r'^\s*SSID\s*:\s*(.*?)\s*$', result.stdout, re.M)
    if len(ssids) == 1 and ssids[0] not in ('Pi-Ranging', '<redacted>'):
        raise ValueError('Mac is not connected to Pi-Ranging')
    return parse_rssi(result.stdout)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--server', default='http://10.42.0.1:8000')
    args = parser.parse_args()
    print('Join Pi-Ranging first. Confirm SSID manually if macOS redacts it. Ctrl+C stops.')
    try:
        while True:
            start = time.monotonic()
            try:
                # Refresh cached privilege without prompting; never run this whole script as root.
                subprocess.run(['sudo','-n','-v'], capture_output=True, timeout=3)
                rssi = measure()
                body = json.dumps({'rssi': rssi}).encode()
                request = urllib.request.Request(args.server.rstrip('/')+'/api/rssi', data=body,
                    headers={'Content-Type':'application/json'}, method='POST')
                # The Pi is local; bypass configured HTTP proxies.
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3) as response:
                    response.read()
                print(f'{rssi:.1f} dBm sent', flush=True)
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                print(f'Skipped: {exc}', flush=True)
            time.sleep(max(0, 1-(time.monotonic()-start)))
    except KeyboardInterrupt:
        print('\nCollector stopped')
