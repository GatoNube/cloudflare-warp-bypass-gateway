#!/bin/sh
# 一键安装 Cloudflare WARP 旁路由面板、转发/NAT 与开机自启。
# 可重复执行（幂等）。不会安装或注册 Cloudflare 客户端，也不会修改主路由器。
set -eu

APP=cloudflare-warp-bypass-gateway
INSTALL_DIR="/opt/$APP"
CONFIG_DIR="/etc/$APP"
CONFIG_FILE="$CONFIG_DIR/config.env"
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if [ "$(id -u)" -ne 0 ]; then
    echo "错误：请用 sudo 执行，例如：sudo sh ./install.sh" >&2
    exit 1
fi

for cmd in python3 nft ip curl warp-cli systemctl; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "错误：缺少命令 $cmd，请先按 README 安装依赖和 Cloudflare 客户端。" >&2
        exit 1
    fi
done

if [ ! -f "$SCRIPT_DIR/panel.py" ]; then
    echo "错误：脚本同目录下找不到 panel.py。" >&2
    exit 1
fi

# 配置来源：环境变量 > 仓库目录 config.env > 已安装配置 > 自动探测。
# config.env 已被 .gitignore 忽略，适合放你自己的局域网参数。
SOURCE_CONFIG=""
if [ -f "$SCRIPT_DIR/config.env" ]; then
    SOURCE_CONFIG="$SCRIPT_DIR/config.env"
elif [ -f "$CONFIG_FILE" ]; then
    SOURCE_CONFIG="$CONFIG_FILE"
fi

config_value() {
    key=$1
    [ -n "$SOURCE_CONFIG" ] || return 0
    sed -n "s/^[[:space:]]*$key[[:space:]]*=[[:space:]]*//p" "$SOURCE_CONFIG" \
        | tail -n 1 | tr -d '"'
}

LAN_IF=${LAN_IF:-$(config_value LAN_IF)}
LAN_CIDR=${LAN_CIDR:-$(config_value LAN_CIDR)}
ROUTER_IP=${ROUTER_IP:-$(config_value ROUTER_IP)}
GATEWAY_IP=${GATEWAY_IP:-$(config_value GATEWAY_IP)}
WARP_IF=${WARP_IF:-$(config_value WARP_IF)}
PANEL_HOST=${PANEL_HOST:-$(config_value PANEL_HOST)}
PANEL_PORT=${PANEL_PORT:-$(config_value PANEL_PORT)}
NFT_TABLE=${NFT_TABLE:-$(config_value NFT_TABLE)}

# 从主路由表默认路由探测局域网网卡和主路由器。WARP 通常使用策略路由，
# 主表默认路由仍应指向主路由器；如果你的系统不同，请用 config.env 明确指定。
DEFAULT_ROUTE=$(ip -4 route show default | head -n 1)
if [ -z "$LAN_IF" ]; then
    LAN_IF=$(printf '%s\n' "$DEFAULT_ROUTE" | awk '{for(i=1;i<=NF;i++) if($i=="dev") {print $(i+1); exit}}')
fi
if [ -z "$ROUTER_IP" ]; then
    ROUTER_IP=$(printf '%s\n' "$DEFAULT_ROUTE" | awk '{for(i=1;i<=NF;i++) if($i=="via") {print $(i+1); exit}}')
fi

if [ -z "$LAN_IF" ] || [ -z "$ROUTER_IP" ]; then
    echo "错误：无法自动探测 LAN_IF 或 ROUTER_IP，请复制 config.example.env 为 config.env 后填写。" >&2
    exit 1
fi

IF_CIDR=$(ip -4 -o addr show dev "$LAN_IF" scope global | awk 'NR==1 {print $4}')
if [ -z "$GATEWAY_IP" ] && [ -n "$IF_CIDR" ]; then
    GATEWAY_IP=${IF_CIDR%/*}
fi
if [ -z "$LAN_CIDR" ] && [ -n "$IF_CIDR" ]; then
    LAN_CIDR=$(python3 -c 'import ipaddress,sys; print(ipaddress.ip_interface(sys.argv[1]).network)' "$IF_CIDR")
fi

if [ -z "$LAN_CIDR" ] || [ -z "$GATEWAY_IP" ]; then
    echo "错误：无法自动探测 LAN_CIDR 或 GATEWAY_IP，请在 config.env 中填写。" >&2
    exit 1
fi

WARP_IF=${WARP_IF:-CloudflareWARP}
PANEL_HOST=${PANEL_HOST:-0.0.0.0}
PANEL_PORT=${PANEL_PORT:-8080}
NFT_TABLE=${NFT_TABLE:-bypassnat}

mkdir -p "$INSTALL_DIR" "$CONFIG_DIR"
cp "$SCRIPT_DIR/panel.py" "$INSTALL_DIR/panel.py"
chmod 755 "$INSTALL_DIR/panel.py"

cat > "$CONFIG_FILE" <<EOF
# Cloudflare WARP 旁路由配置。改完后重启面板，并点一次“修复转发”。
LAN_IF=$LAN_IF
LAN_CIDR=$LAN_CIDR
ROUTER_IP=$ROUTER_IP
GATEWAY_IP=$GATEWAY_IP
WARP_IF=$WARP_IF
PANEL_HOST=$PANEL_HOST
PANEL_PORT=$PANEL_PORT
NFT_TABLE=$NFT_TABLE
EOF
chmod 644 "$CONFIG_FILE"

cat > "$INSTALL_DIR/gateway-boot.sh" <<'EOS'
#!/bin/sh
set -eu
. /etc/cloudflare-warp-bypass-gateway/config.env

echo 1 > /proc/sys/net/ipv4/ip_forward
echo 0 > /proc/sys/net/ipv4/conf/all/send_redirects 2>/dev/null || true
echo 0 > "/proc/sys/net/ipv4/conf/$LAN_IF/send_redirects" 2>/dev/null || true

nft delete table ip "$NFT_TABLE" 2>/dev/null || true
nft add table ip "$NFT_TABLE"
nft "add chain ip $NFT_TABLE postrouting { type nat hook postrouting priority srcnat; policy accept; }"
nft add rule ip "$NFT_TABLE" postrouting oifname "$WARP_IF" masquerade
nft add rule ip "$NFT_TABLE" postrouting oifname "$LAN_IF" \
    ip saddr "$LAN_CIDR" ip daddr '!=' "$LAN_CIDR" masquerade

# install.sh 只应用转发/NAT，不擅自改变当前隧道开关状态。
if [ "${1:-}" = "natonly" ]; then
    exit 0
fi

# 开机时重试连接。注意：如果你关隧道后重启旁路由，默认会重新连接隧道。
i=0
while [ "$i" -lt 30 ]; do
    warp-cli --accept-tos connect >/dev/null 2>&1 || true
    if warp-cli --accept-tos status 2>/dev/null | grep -q Connected; then
        exit 0
    fi
    i=$((i + 1))
    sleep 3
done
exit 0
EOS
chmod 755 "$INSTALL_DIR/gateway-boot.sh"

printf '%s\n' 'net.ipv4.ip_forward=1' > /etc/sysctl.d/99-cloudflare-warp-bypass-gateway.conf

cat > "/etc/systemd/system/$APP.service" <<EOF
[Unit]
Description=Cloudflare WARP bypass gateway forwarding and tunnel
After=network-online.target warp-svc.service
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
TimeoutStartSec=180
ExecStart=$INSTALL_DIR/gateway-boot.sh

[Install]
WantedBy=multi-user.target
EOF

cat > "/etc/systemd/system/$APP-panel.service" <<EOF
[Unit]
Description=Cloudflare WARP bypass gateway panel
After=network-online.target warp-svc.service
Wants=network-online.target

[Service]
ExecStart=/usr/bin/python3 $INSTALL_DIR/panel.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

"$INSTALL_DIR/gateway-boot.sh" natonly
systemctl daemon-reload
systemctl enable "$APP.service"
systemctl enable "$APP-panel.service"
systemctl restart "$APP-panel.service"
sleep 1
systemctl is-active "$APP-panel.service"

echo "INSTALL_OK"
echo "局域网网卡: $LAN_IF"
echo "局域网网段: $LAN_CIDR"
echo "主路由器:   $ROUTER_IP"
echo "旁路由:     $GATEWAY_IP"
echo "面板地址:   http://$GATEWAY_IP:$PANEL_PORT"
echo "下一步：先只拿一台测试设备把网关改成旁路由，验证成功后再改 DHCP。"
