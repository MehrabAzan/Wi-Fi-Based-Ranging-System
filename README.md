# Pi-Ranging: Pi server + Mac collector

This is a separate, dependency-free Python 3.9+ project. It does not edit first-boot provisioning, hotspot profiles, boot files, or existing services. No Pi or Mac has been changed remotely. Keep your current Pi-Ranging hotspot at 10.42.0.1.

## 1. Transfer the folder from your Mac to the Pi

Open the repository folder in Mac Terminal and connect the Mac to **Pi-Ranging**. Replace YOUR_PI_USER with your existing Pi login:

```sh
ssh YOUR_PI_USER@10.42.0.1 'mkdir -p ~/pi-ranging-demo'
scp Server.py Ranging.py radar.html YOUR_PI_USER@10.42.0.1:~/pi-ranging-demo/
ssh YOUR_PI_USER@10.42.0.1
```

These commands copy three files to `~/pi-ranging-demo`. If that directory already contains files you want to keep, use a new directory name throughout. The Mac and phone can stay on **Pi-Ranging** even if the network reports no internet. Avoid automatic switching to another Wi-Fi network.

## 2. Start the Pi server (inside SSH)

```sh
cd ~/pi-ranging-demo
python3 --version
ip -4 addr show wlan0
python3 Server.py
```

The address check should show 10.42.0.1. The server binds only that address, port 8000. If it reports `Cannot assign requested address`, check the existing hotspot; do not recreate it or rerun provisioning. If the port is occupied, choose `python3 Server.py --port 8001` and change the collector/browser URLs too.

Leave this terminal running. To detach without adding a boot service, stop with Ctrl+C, then:

```sh
nohup python3 -u Server.py >ranging.log 2>&1 </dev/null &
echo $! > ranging.pid
```

To stop later, check `ps -p "$(cat ranging.pid)" -o command=` and then run `kill "$(cat ranging.pid)"` only if it is this server. This optional launch does not survive a reboot. Start manually after reboot. It adds no service to the provisioning project.

## 3. Start the Mac collector (a separate Mac Terminal, outside SSH)

From the repository folder on the Mac:

```sh
python3 --version
sudo -v
sudo /usr/bin/wdutil info
python3 MacCollector.py
```

Confirm the Mac is connected to Pi-Ranging in the Wi-Fi menu. If Python 3.9+ is missing, install it before joining the hotspot if the hotspot has no internet. Run only wdutil with sudo; the collector itself runs as your user. It refreshes the cached sudo credential without prompting. If credentials expire, stop with Ctrl+C, run `sudo -v`, and restart. No sudoers changes are needed.

A successful line looks like `-48.0 dBm sent`. The collector samples about once per second, posts only the newest valid sample, and never queues failed transmissions. Command/HTTP timeouts may make the interval longer. Stop with Ctrl+C.

SSID verification is best effort: a visible wrong SSID is rejected, but macOS may hide it. Manually confirm Pi-Ranging when SSID is redacted. RSSI must itself be numeric; redacted/missing/ambiguous RSSI is skipped. If your wdutil format differs, save an anonymized excerpt of just the RSSI line before adapting the parser.

## 4. Open the smartphone display

Join Pi-Ranging and explicitly open **http://10.42.0.1:8000/** in the phone browser. This is HTTP, not HTTPS. Keep the Mac collector running. The phone is a display; it does not measure its own distance.

- LIVE: a valid sample arrived within 8 seconds.
- STALE: no valid sample for more than 8 seconds; distance and marker disappear.
- WAITING: no valid sample since server startup.
- SERVER UNREACHABLE: browser cannot reach the Pi; marker disappears immediately after the request times out.

## Calibration and behavior

Your calibration pairs are (1 m, -41.5 dBm), (2 m, -41.4 dBm), (3 m, -48.1 dBm), (5 m, -48.2 dBm).

Least squares fits RSSI = A - 10*n*log10(distance_m), with A = -40.663545 dBm and n = 1.120140. The inverse is distance_m = 10**((A-RSSI)/(10*n)). All four points are used; A is fitted rather than fixed to the 1 m reading. Edit POINTS in Ranging.py and restart the server to recalibrate.

The Pi uses a rolling median of the last 5 accepted readings. After a stale gap, the window resets. Both endpoints reject zero, positive values, booleans, strings, NaN, infinity, and values outside the chosen -100 to -10 dBm operating range. Rejected readings do not refresh the last-valid timestamp. This range is a filtering policy, not a universal Wi-Fi limit.

The fitted distance is not clamped. Estimates outside 1–5 m are flagged as extrapolation. Only the radar marker is capped at its 5 m outer ring. Bearing is fixed at 45 degrees clockwise from the screen top and is always labeled illustrative. One RSSI link cannot determine direction or a 2D location.

The near-identical 1/2 m and 3/5 m readings limit accuracy. Treat this as a proximity demonstration, not reliable meter-level tracking. Recalibrate with 30–60 samples per distance, same orientation/band and clear line of sight. Validate at held-out distances before claiming accuracy. A median reduces flicker but cannot remove environmental bias or cached wdutil readings.

## Practical checks and troubleshooting

On the Mac:

```sh
curl http://10.42.0.1:8000/api/state
```

Stop the collector: after 8 seconds the browser should show STALE and hide the dot. Restart it: LIVE returns. Invalid readings are skipped and eventually cause stale status rather than a fictitious distance.

If the phone cannot open the page, first try it on the Mac. Confirm all devices are on Pi-Ranging and the server is still running. Check any existing Pi firewall allows TCP 8000 from the hotspot subnet and that hotspot client isolation is disabled if it prevents access. Do not reset networking or disable the whole firewall. Cellular data/VPN/proxy routing can interfere; explicitly keep the phone connected to the no-internet hotspot.

This local demo has no authentication/TLS; any client on the hotspot can submit readings. Use a trusted password-protected hotspot and do not expose/forward this port to the internet. Python's basic HTTP server is intended here for the local demonstration, not public deployment.

## Local verification

```sh
python3 -m unittest -v TestRanging.py
```

Tests cover parsing/filtering, calibration, stale transitions, stale-window reset, and real local HTTP requests. Hardware-specific wdutil output and phone/Pi networking must still be checked on your devices.

Sources: https://docs.python.org/3/library/http.server.html and https://www.raspberrypi.com/documentation/computers/configuration.html . For the exact wdutil options on your installed macOS, use `man wdutil`.
