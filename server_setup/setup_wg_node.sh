#!/usr/bin/env bash
set -euo pipefail

apt-get update && apt-get install -y wireguard iptables dnsmasq curl

# Enable IPv4 packet forwarding
sysctl -w net.ipv4.ip_forward=1
echo "net.ipv4.ip_forward=1" > /etc/sysctl.d/99-crimsonvpn.conf

# Generate server keys
umask 077
wg genkey | tee /etc/wireguard/server_private.key | wg pubkey > /etc/wireguard/server_public.key
SERVER_PRIV=$(cat /etc/wireguard/server_private.key)
SERVER_PUB=$(cat /etc/wireguard/server_public.key)
WAN_IF=$(ip route show default | awk '/default/ {print $5; exit}')

# Configure WireGuard interface (UDP 51820)
cat > /etc/wireguard/wg0.conf <<EOF
[Interface]
Address = 10.66.66.1/24
ListenPort = 51820
PrivateKey = ${SERVER_PRIV}
PostUp = iptables -A FORWARD -i wg0 -j ACCEPT; iptables -t nat -A POSTROUTING -o ${WAN_IF} -j MASQUERADE
PostDown = iptables -D FORWARD -i wg0 -j ACCEPT; iptables -t nat -D POSTROUTING -o ${WAN_IF} -j MASQUERADE
EOF

# Configure local DNS ad/malware blocker listening on tunnel IP 10.66.66.1
curl -sSL https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts -o /etc/dnsmasq.blocklist
cat > /etc/dnsmasq.d/crimsonvpn.conf <<EOF
interface=wg0
bind-interfaces
server=1.1.1.1
server=9.9.9.9
addn-hosts=/etc/dnsmasq.blocklist
EOF

systemctl enable --now wg-quick@wg0
systemctl restart dnsmasq

echo "=========================================="
echo "CrimsonVPN Exit Node Ready!"
echo "Server Public Key: ${SERVER_PUB}"
echo "Add your client key with:"
echo "  wg set wg0 peer <CLIENT_PUBLIC_KEY> allowed-ips 10.66.66.2/32"
echo "=========================================="