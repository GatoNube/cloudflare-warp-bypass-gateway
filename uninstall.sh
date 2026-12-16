#!/bin/sh
# 卸载本项目的面板、开机自启和 NAT。不会卸载 Cloudflare 客户端，
# 不会删除 Cloudflare 注册，也不会修改主路由器。
set -eu

APP=cloudflare-warp-bypass-gateway
CONFIG_FILE="/etc/$APP/config.env"
NFT_TABLE=bypassnat

if [ "$(id -u)" -ne 0 ]; then
    echo "错误：请用 sudo 执行，例如：sudo sh ./uninstall.sh" >&2
    exit 1
fi

if [ -f "$CONFIG_FILE" ]; then
    value=$(sed -n 's/^[[:space:]]*NFT_TABLE[[:space:]]*=[[:space:]]*//p' "$CONFIG_FILE" | tail -n 1 | tr -d '"')
    [ -n "$value" ] && NFT_TABLE=$value
fi

echo "重要：卸载前，请先把主路由器 DHCP 网关改回主路由器，并让设备重新获取地址。"
systemctl disable --now "$APP-panel.service" 2>/dev/null || true
systemctl disable "$APP.service" 2>/dev/null || true
rm -f "/etc/systemd/system/$APP.service" "/etc/systemd/system/$APP-panel.service"
systemctl daemon-reload

nft delete table ip "$NFT_TABLE" 2>/dev/null || true
rm -f /etc/sysctl.d/99-cloudflare-warp-bypass-gateway.conf
# 如果这台机器还承担其他路由任务，请在卸载后按需要重新开启 IPv4 转发。
echo 0 > /proc/sys/net/ipv4/ip_forward
rm -rf "/opt/$APP" "/etc/$APP"

echo "UNINSTALL_OK"
echo "Cloudflare 客户端和注册信息未删除；如需删除，请按 README 的卸载章节操作。"
