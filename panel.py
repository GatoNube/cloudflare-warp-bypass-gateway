#!/usr/bin/env python3
"""Cloudflare WARP 旁路由控制面板（仅限内网，无鉴权）。

配置优先级：环境变量 > 配置文件 > 下面的示例默认值。
安装脚本通常会把自动探测到的网卡、网段等写进配置文件，
所以一般不需要直接改本文件。修改配置后请重启面板服务。
"""

import ipaddress
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CONFIG_FILE = os.environ.get(
    "BYPASS_GATEWAY_CONFIG",
    "/etc/cloudflare-warp-bypass-gateway/config.env",
)

# 示例默认值。192.168.1.0/24、192.168.1.1、192.168.1.2 只是文档示例，
# 请以安装脚本探测结果或你自己的 config.env 为准。
DEFAULTS = {
    "LAN_IF": "eth0",
    "LAN_CIDR": "192.168.1.0/24",
    "ROUTER_IP": "192.168.1.1",
    "GATEWAY_IP": "192.168.1.2",
    "WARP_IF": "CloudflareWARP",
    "PANEL_HOST": "0.0.0.0",
    "PANEL_PORT": "8080",
    "NFT_TABLE": "bypassnat",
}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key in cfg:
                    cfg[key] = value
    except FileNotFoundError:
        pass
    for key in cfg:
        if os.environ.get(key):
            cfg[key] = os.environ[key]
    return cfg


CFG = load_config()
LAN_IF = CFG["LAN_IF"]
LAN_CIDR = CFG["LAN_CIDR"]
ROUTER_IP = CFG["ROUTER_IP"]
GATEWAY_IP = CFG["GATEWAY_IP"]
WARP_IF = CFG["WARP_IF"]
PANEL_HOST = CFG["PANEL_HOST"]
PANEL_PORT = int(CFG["PANEL_PORT"])
NFT_TABLE = CFG["NFT_TABLE"]


def run(*args, timeout=20):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return (result.stdout + result.stderr).strip()
    except Exception as exc:  # 面板状态接口不应因单个命令失败而退出
        return str(exc)


def ensure_gateway():
    """保持 IPv4 转发常开，并重建隧道、直连两条 NAT 规则。

    隧道连接时，转发流量从 WARP 接口出去，命中第一条 masquerade；
    隧道断开后，默认路由回到主路由器，转发流量从局域网网卡出去，
    命中第二条 masquerade，因此客户端不需要改网关也能继续上网。
    """
    with open("/proc/sys/net/ipv4/ip_forward", "w", encoding="ascii") as f:
        f.write("1")

    # 同一网卡收发转发流量时，关闭 ICMP Redirect，避免客户端被
    # 内核提示改走其他下一跳而造成行为不一致。
    for path in (
        "/proc/sys/net/ipv4/conf/all/send_redirects",
        f"/proc/sys/net/ipv4/conf/{LAN_IF}/send_redirects",
    ):
        try:
            with open(path, "w", encoding="ascii") as f:
                f.write("0")
        except OSError:
            pass

    subprocess.run(
        ["nft", "delete", "table", "ip", NFT_TABLE],
        capture_output=True,
    )
    subprocess.run(["nft", "add", "table", "ip", NFT_TABLE], check=True)
    subprocess.run(
        [
            "nft",
            f"add chain ip {NFT_TABLE} postrouting "
            "{ type nat hook postrouting priority srcnat; policy accept; }",
        ],
        check=True,
    )
    subprocess.run(
        [
            "nft", "add", "rule", "ip", NFT_TABLE, "postrouting",
            "oifname", WARP_IF, "masquerade",
        ],
        check=True,
    )
    subprocess.run(
        [
            "nft", "add", "rule", "ip", NFT_TABLE, "postrouting",
            "oifname", LAN_IF,
            "ip", "saddr", LAN_CIDR,
            "ip", "daddr", "!=", LAN_CIDR,
            "masquerade",
        ],
        check=True,
    )


def status():
    warp_status = run("warp-cli", "--accept-tos", "status", timeout=10)
    try:
        forwarding = open(
            "/proc/sys/net/ipv4/ip_forward", encoding="ascii"
        ).read().strip() == "1"
    except OSError:
        forwarding = False
    nat = subprocess.run(
        ["nft", "list", "table", "ip", NFT_TABLE],
        capture_output=True,
    ).returncode == 0

    temp = ""
    try:
        raw = open("/sys/class/thermal/thermal_zone0/temp", encoding="ascii").read()
        temp = str(round(int(raw) / 1000)) + "°C"
    except (OSError, ValueError):
        pass

    return {
        "connected": "Connected" in warp_status,
        "healthy": "healthy" in warp_status,
        "gateway": forwarding and nat,
        "raw": warp_status,
        "uptime": run("uptime", "-p"),
        "temp": temp,
    }


HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cloudflare WARP 旁路由</title>
<style>
body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:24px}
main{max-width:520px;margin:auto}h1{font-size:28px}
.card{background:#1d1d1f;border:1px solid #333;border-radius:18px;padding:20px;margin:14px 0}
.row{display:flex;justify-content:space-between;align-items:center;gap:16px}
.dot{width:14px;height:14px;border-radius:50%;background:#777;display:inline-block}
.on{background:#30d158}
button{border:0;border-radius:12px;padding:12px 18px;font-size:16px;background:#0a84ff;color:white}
button.off{background:#48484a}.muted{color:#aaa;font-size:14px;white-space:pre-wrap}
.big{width:100%;padding:16px;font-size:18px}
</style>
</head>
<body><main>
<h1>Cloudflare WARP 旁路由</h1>
<div class="card"><div class="row">
  <div><span id="d1" class="dot"></span> Cloudflare 隧道
  <div id="s1" class="muted">检查中…</div></div>
  <button id="b1">开关</button>
</div></div>
<div class="card"><div class="row">
  <div><span id="d2" class="dot"></span> 旁路由转发
  <div class="muted">常开。关隧道会自动直连主路由器，不应断网</div></div>
  <button id="b2">修复</button>
</div></div>
<button class="big" id="all">一键全开</button>
<p id="info" class="muted"></p><p id="trace" class="muted"></p>
<div class="card"><b>全家断网时先这样救</b><p class="muted">1. 先看这页：一键全开，等隧道 healthy。
2. 面板也打不开：把电脑或手机网关手动改成 __ROUTER_IP__，DNS 也填 __ROUTER_IP__，就能绕过旁路由。
3. 再把主路由器 DHCP 网关切回 __ROUTER_IP__，设备重新连接 Wi-Fi 或网线。</p></div>
</main>
<script>
let st={};
async function load(){
  st=await (await fetch('/api/status')).json();
  d1.className='dot '+(st.connected?'on':'');
  d2.className='dot '+(st.gateway?'on':'');
  s1.textContent=st.connected?(st.healthy?'已连接 · healthy':'已连接'):'未连接 · 直连主路由器';
  b1.textContent=st.connected?'关隧道直连':'开隧道';
  b2.textContent='修复转发';
  b1.className=st.connected?'off':'';
  info.textContent=[st.uptime,st.temp].filter(Boolean).join(' · ');
}
async function act(a){
  info.textContent='执行中…';
  await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action:a})});
  setTimeout(load,1500);
}
b1.onclick=()=>act(st.connected?'disconnect':'connect');
b2.onclick=()=>act('gateway_on');
all.onclick=()=>act('all_on');
load(); setInterval(load,5000);
fetch('/api/trace').then(r=>r.text()).then(t=>trace.textContent=t);
</script></body></html>
""".replace("__ROUTER_IP__", ROUTER_IP)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self):
        # 这只是基础的私网来源检查，不是鉴权。切勿把面板端口转发到公网。
        try:
            address = ipaddress.ip_address(self.client_address[0])
            return address.is_private or address.is_loopback
        except ValueError:
            return False

    def send_body(self, body, content_type="text/html; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path == "/api/status":
            self.send_body(
                json.dumps(status(), ensure_ascii=False),
                "application/json",
            )
        elif self.path == "/api/trace":
            trace = run(
                "curl", "-4", "-s", "--max-time", "8",
                "https://www.cloudflare.com/cdn-cgi/trace",
            )
            lines = [
                line for line in trace.splitlines()
                if line.split("=")[0] in ("ip", "colo", "loc", "warp", "gateway")
            ]
            self.send_body("\n".join(lines), "text/plain; charset=utf-8")
        else:
            self.send_body(HTML)

    def do_POST(self):
        if not self.allowed() or self.path != "/api/action":
            return self.send_error(403)
        length = int(self.headers.get("Content-Length", 0))
        action = json.loads(self.rfile.read(length) or b"{}").get("action")
        try:
            if action == "connect":
                ensure_gateway()
                run("warp-cli", "--accept-tos", "connect", timeout=30)
            elif action == "disconnect":
                # 先确保直连 NAT 存在，再断隧道，缩短切换窗口。
                ensure_gateway()
                run("warp-cli", "--accept-tos", "disconnect", timeout=30)
            elif action in ("gateway_on", "gateway_off"):
                # 为避免全家断网，本项目故意不提供真正关闭转发的按钮；
                # 旧动作名也只会修复并保持转发。
                ensure_gateway()
            elif action == "all_on":
                run("warp-cli", "--accept-tos", "connect", timeout=30)
                ensure_gateway()
            else:
                raise ValueError("unknown action")
            self.send_body('{"ok":true}', "application/json")
        except Exception as exc:
            self.send_body(
                json.dumps({"ok": False, "error": str(exc)}),
                "application/json",
            )


if __name__ == "__main__":
    ThreadingHTTPServer((PANEL_HOST, PANEL_PORT), Handler).serve_forever()
