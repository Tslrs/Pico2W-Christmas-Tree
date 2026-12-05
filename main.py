# ======================================================================
# ChristmasTree - Pico 2 W Smart Lights (Ultra-Light UI + Captive Portal)
# ======================================================================

import json
import os
import time
import network
import socket
import select
import machine
from machine import Pin, PWM

CONFIG_FILE = "wifi_config.json"

led = Pin("LED", Pin.OUT)
led.value(1)

lights = PWM(Pin(15))
lights.freq(1000)

mode = "on"
brightness = 100

def apply_brightness(pct):
    pct = max(0, min(100, int(pct)))
    lights.duty_u16(int(pct * 65535 // 100))

# Turn lights ON immediately at boot
apply_brightness(100)

def unquote(s):
    s = s.replace("+", " ")
    out = ""
    i = 0
    while i < len(s):
        if s[i] == "%" and i + 2 < len(s):
            try:
                out += chr(int(s[i+1:i+3], 16))
                i += 3
                continue
            except Exception:
                pass
        out += s[i]
        i += 1
    return out

def load_config():
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return None

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f)

def delete_config():
    try:
        os.remove(CONFIG_FILE)
    except Exception:
        pass

def make_dns_response(query_data, ip_bytes):
    if len(query_data) < 12:
        return None
    pkt = bytearray()
    pkt += query_data[:2]
    pkt += b"\x81\x80"
    pkt += query_data[4:6]
    pkt += query_data[4:6]
    pkt += b"\x00\x00\x00\x00"
    pkt += query_data[12:]
    pkt += b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04"
    pkt += ip_bytes
    return bytes(pkt)

def start_captive_portal():
    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    ssids = []
    try:
        for net in sta.scan():
            name = net[0].decode("utf-8", "ignore")
            if name and name not in ssids:
                ssids.append(name)
    except Exception:
        pass
    sta.active(False)

    ap = network.WLAN(network.AP_IF)
    try:
        ap.config(essid="ChristmasTree-Setup", security=0)
    except Exception:
        ap.config(essid="ChristmasTree-Setup")
    ap.active(True)
    while not ap.active():
        time.sleep(0.1)

    ap_ip = ap.ifconfig()[0]
    ip_bytes = bytes(int(x) for x in ap_ip.split("."))
    print("[AP] ChristmasTree-Setup at", ap_ip)

    opts = "".join('<option value="{}">'.format(s) for s in ssids)

    portal_html = (
        "<!DOCTYPE html><html><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        "<title>Wi-Fi Setup</title>"
        "<style>"
        "body{background:#111;color:#fff;font-family:-apple-system,sans-serif;margin:0;padding:24px}"
        ".c{max-width:340px;margin:20px auto;background:#1c1c1e;padding:22px;border-radius:16px}"
        "h2{margin:0 0 16px;text-align:center}"
        "label{display:block;font-size:12px;color:#aaa;margin-top:12px}"
        "input{width:100%;box-sizing:border-box;padding:12px;margin-top:4px;border-radius:10px;border:1px solid #333;background:#000;color:#fff;font-size:15px}"
        "button{width:100%;margin-top:18px;padding:13px;border:0;border-radius:10px;background:#0a84ff;color:#fff;font-size:16px;font-weight:600}"
        "</style></head><body><div class=c><h2>Wi-Fi Setup</h2>"
        "<form action=/save method=GET>"
        "<label>Wi-Fi Network</label>"
        "<input name=ssid list=dl placeholder='Select or type Wi-Fi' required>"
        "<datalist id=dl>" + opts + "</datalist>"
        "<label>Password</label>"
        "<input name=pass type=password placeholder='Password'>"
        "<label>Name (.local)</label>"
        "<input name=host value=tree>"
        "<button type=submit>Connect</button>"
        "</form></div></body></html>"
    )

    dns_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    dns_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    dns_sock.bind(("0.0.0.0", 53))

    http_sock = socket.socket()
    http_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    http_sock.bind(("0.0.0.0", 80))
    http_sock.listen(2)

    poll = select.poll()
    poll.register(dns_sock, select.POLLIN)
    poll.register(http_sock, select.POLLIN)

    while True:
        for s_obj, ev in poll.poll(100):
            if s_obj == dns_sock:
                try:
                    data, addr = dns_sock.recvfrom(128)
                    resp = make_dns_response(data, ip_bytes)
                    if resp:
                        dns_sock.sendto(resp, addr)
                except Exception:
                    pass
            elif s_obj == http_sock:
                try:
                    cl, addr = http_sock.accept()
                    cl.settimeout(2.0)
                    req = cl.recv(1024).decode("utf-8", "ignore")

                    if "GET /save?" in req:
                        query = req.split("GET /save?")[1].split(" ")[0]
                        params = {}
                        for item in query.split("&"):
                            if "=" in item:
                                k, v = item.split("=", 1)
                                params[k] = unquote(v)

                        ssid = params.get("ssid", "").strip()
                        pw = params.get("pass", "").strip()
                        host = params.get("host", "tree").strip().lower().replace(".local", "") or "tree"

                        if ssid:
                            save_config({"ssid": ssid, "pass": pw, "host": host})
                            ok = (
                                "<html><body style='background:#111;color:#fff;font-family:sans-serif;text-align:center;padding:50px'>"
                                "<h2>Saved!</h2><p>Connecting to <b>" + ssid + "</b>...</p>"
                                "<p>Open: <b style='color:#0a84ff'>http://" + host + ".local</b></p></body></html>"
                            )
                            cl.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n" + ok)
                            cl.close()
                            time.sleep(1.5)
                            dns_sock.close()
                            http_sock.close()
                            ap.active(False)
                            machine.reset()

                    cl.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n" + portal_html)
                    cl.close()
                except Exception:
                    pass

def connect_wifi(cfg):
    host = cfg.get("host", "tree") or "tree"
    try:
        network.hostname(host)
    except Exception:
        pass

    sta = network.WLAN(network.STA_IF)
    sta.active(True)
    sta.connect(cfg["ssid"], cfg.get("pass", ""))

    for _ in range(30):
        if sta.isconnected():
            return sta, host
        led.toggle()
        time.sleep(0.5)

    sta.active(False)
    return None, host

def run_control_server(sta, host):
    global mode, brightness
    led.value(1)
    ip = sta.ifconfig()[0]
    print("[WIFI] Connected! http://" + host + ".local (" + ip + ")")

    # Ultra-lightweight UI (< 1.2 KB), zero page refresh, throttled slider
    HTML = (
        "<!DOCTYPE html><html><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        "<title>Tree</title>"
        "<style>"
        "body{background:#111;color:#fff;font-family:-apple-system,sans-serif;margin:0;padding:24px;text-align:center}"
        ".c{max-width:320px;margin:16px auto;background:#1c1c1e;padding:20px;border-radius:16px}"
        "h2{margin:0 0 4px}.s{color:#888;font-size:12px;margin-bottom:16px}"
        ".g{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:16px}"
        "button{padding:14px;font-size:16px;font-weight:600;border:0;border-radius:12px;color:#fff;cursor:pointer}"
        ".on{background:#30d158}.off{background:#ff453a}.fx{background:#0a84ff}"
        ".rst{background:#333;color:#aaa;font-size:13px;padding:10px;width:100%;margin-top:12px}"
        "input{width:100%;height:28px;accent-color:#0a84ff}"
        "</style></head><body><div class=c>"
        "<h2>Christmas Tree</h2>"
        "<div class=s>http://" + host + ".local (" + ip + ")</div>"
        "<div class=g>"
        "<button class=on onclick=go('/on')>ON</button>"
        "<button class=off onclick=go('/off')>OFF</button>"
        "<button class=fx onclick=go('/breathe')>Breathe</button>"
        "<button class=fx onclick=go('/blink')>Blink</button>"
        "</div>"
        "<div style='font-size:13px;color:#ccc;margin-bottom:6px'>Brightness: <b id=v>100</b>%</div>"
        "<input type=range min=0 max=100 value=100 oninput=dim(this.value) onchange=go('/dim?v='+this.value)>"
        "<button class=rst onclick=\"if(confirm('Reset Wi-Fi?'))go('/reset-wifi')\">Change Wi-Fi</button>"
        "</div><script>"
        "let t=0;function go(u){fetch(u).catch(()=>{})}"
        "function dim(v){document.getElementById('v').textContent=v;let n=Date.now();if(n-t>120){t=n;go('/dim?v='+v)}}"
        "</script></body></html>"
    )

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("", 80))
    s.listen(2)
    s.setblocking(False)

    step = 0
    direction = 2
    last_tick = time.ticks_ms()

    while True:
        try:
            conn, addr = s.accept()
            conn.settimeout(1.0)
            req = conn.recv(512).decode("utf-8", "ignore")
            first_line = req.split("\r\n")[0] if req else ""

            if "GET /on" in first_line:
                mode = "on"
                apply_brightness(brightness)
                conn.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nOK")
            elif "GET /off" in first_line:
                mode = "off"
                apply_brightness(0)
                conn.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nOK")
            elif "GET /breathe" in first_line:
                mode = "breathe"
                conn.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nOK")
            elif "GET /blink" in first_line:
                mode = "blink"
                conn.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nOK")
            elif "GET /dim?v=" in first_line:
                try:
                    val = int(first_line.split("v=")[1].split(" ")[0])
                    brightness = max(0, min(100, val))
                    mode = "on"
                    apply_brightness(brightness)
                except Exception:
                    pass
                conn.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nOK")
            elif "GET /reset-wifi" in first_line:
                conn.send("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nOK")
                conn.close()
                delete_config()
                time.sleep(0.5)
                machine.reset()
            else:
                conn.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n" + HTML)
            conn.close()
        except OSError:
            pass

        now = time.ticks_ms()
        if mode == "breathe" and time.ticks_diff(now, last_tick) >= 20:
            last_tick = now
            step += direction
            if step >= 100:
                step = 100
                direction = -2
            elif step <= 5:
                step = 5
                direction = 2
            apply_brightness(step)
        elif mode == "blink" and time.ticks_diff(now, last_tick) >= 500:
            last_tick = now
            step = 0 if step > 0 else brightness
            apply_brightness(step)

        time.sleep_ms(10)

cfg = load_config()
if cfg and cfg.get("ssid"):
    sta, host = connect_wifi(cfg)
    if sta:
        run_control_server(sta, host)
    else:
        start_captive_portal()
else:
    start_captive_portal()
