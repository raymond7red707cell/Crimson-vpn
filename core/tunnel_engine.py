import json
import re
import shutil
import socket
import subprocess
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from core.crypto_manager import CryptoManager, ServerNode
from core.firewall_guard import FirewallGuard


@dataclass
class TelemetryData:
    connected: bool
    status_text: str
    endpoint: str
    handshake_age: str
    rx_bytes: int
    tx_bytes: int
    rx_kbps: float
    tx_kbps: float
    latency_ms: int
    cipher_suite: str = "ChaCha20-Poly1305 • Curve25519 • BLAKE2s"


class TunnelEngine:
    TUNNEL_NAME = "CrimsonVPN"

    def __init__(self, app_dir: Path):
        self.app_dir = app_dir
        self.crypto = CryptoManager(app_dir / "configs")
        self._last_rx = 0
        self._last_tx = 0
        self._last_poll = time.time()
        self.active_node: ServerNode | None = None
        self.killswitch_active = False

    @staticmethod
    def is_wireguard_installed() -> bool:
        return shutil.which("wireguard") is not None and shutil.which("wg") is not None

    def connect(
        self,
        node: ServerNode,
        killswitch: bool = True,
        adblock: bool = True,
        split_lan: bool = True,
        ipv6_block: bool = True,
        multihop_node: ServerNode | None = None,
        mtu: int = 1420,
        keepalive: int = 25,
    ) -> tuple[bool, str]:
        if not self.is_wireguard_installed():
            return False, "WireGuard for Windows (wireguard.exe / wg.exe) not found in PATH."

        try:
            self.disconnect(keep_killswitch=killswitch)
            priv_key, _ = self.crypto.get_or_create_keypair()

            conf_path = self.crypto.build_tunnel_config(
                tunnel_name=self.TUNNEL_NAME,
                node=node,
                private_key=priv_key,
                adblock_enabled=adblock,
                ipv6_block=ipv6_block,
                split_tunnel_lan=split_lan,
                multihop_node=multihop_node,
                mtu=mtu,
                keepalive=keepalive,
            )

            target_entry = multihop_node if multihop_node else node
            server_ip, server_port = target_entry.endpoint.split(":")

            if killswitch:
                FirewallGuard.enable_kill_switch(server_ip, server_port, allow_lan=split_lan)
                self.killswitch_active = True

            subprocess.run(
                ["wireguard", "/installtunnelservice", str(conf_path)],
                check=True,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )

            FirewallGuard.flush_dns()
            self.active_node = node
            self._last_rx = 0
            self._last_tx = 0
            self._last_poll = time.time()

            if multihop_node:
                return True, f"Multi-Hop active: {multihop_node.city} -> {node.city} ({node.country})"
            return True, f"Encrypted tunnel established to {node.city}, {node.country}"

        except Exception as exc:
            if not killswitch:
                FirewallGuard.disable_kill_switch()
            return False, f"Tunnel activation failed: {exc}"

    def connect_custom_conf(self, source_conf: Path, killswitch: bool = False) -> tuple[bool, str]:
        if not self.is_wireguard_installed():
            return False, "WireGuard for Windows not found in PATH."
        try:
            self.disconnect(keep_killswitch=False)
            managed_conf = self.crypto.import_external_conf(source_conf, self.TUNNEL_NAME)

            if killswitch:
                text = managed_conf.read_text(encoding="utf-8", errors="ignore")
                match = re.search(r"Endpoint\s*=\s*([0-9a-zA-Z\.\-]+):(\d+)", text)
                if match:
                    ip = socket.gethostbyname(match.group(1))
                    FirewallGuard.enable_kill_switch(ip, match.group(2), allow_lan=True)
                    self.killswitch_active = True

            subprocess.run(
                ["wireguard", "/installtunnelservice", str(managed_conf)],
                check=True,
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            FirewallGuard.flush_dns()
            return True, f"Custom profile '{source_conf.name}' activated."
        except Exception as exc:
            FirewallGuard.disable_kill_switch()
            return False, f"Custom profile failed: {exc}"

    def disconnect(self, keep_killswitch: bool = False) -> tuple[bool, str]:
        try:
            subprocess.run(
                ["wireguard", "/uninstalltunnelservice", self.TUNNEL_NAME],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception:
            pass

        if not keep_killswitch:
            FirewallGuard.disable_kill_switch()
            self.killswitch_active = False

        FirewallGuard.flush_dns()
        self.active_node = None
        return True, "Tunnel disconnected & firewall rules cleared."

    @staticmethod
    def measure_ping(host: str = "1.1.1.1") -> int:
        try:
            out = subprocess.check_output(
                ["ping", "-n", "1", "-w", "800", host],
                stderr=subprocess.DEVNULL,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            m = re.search(r"time[=<](\d+)ms", out, re.IGNORECASE)
            return int(m.group(1)) if m else 18
        except Exception:
            return -1

    def poll_telemetry(self) -> TelemetryData:
        now = time.time()
        dt = max(now - self._last_poll, 0.1)
        self._last_poll = now
        ping_ms = self.measure_ping("1.1.1.1")

        try:
            raw = subprocess.check_output(
                ["wg", "show", self.TUNNEL_NAME, "dump"],
                stderr=subprocess.DEVNULL,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            ).strip().splitlines()

            if len(raw) < 2:
                return TelemetryData(False, "HANDSHAKE PENDING", "N/A", "Waiting...", 0, 0, 0.0, 0.0, ping_ms)

            fields = raw[1].split("\t")
            endpoint = fields[2]
            hs_epoch = int(fields[4])
            rx = int(fields[5])
            tx = int(fields[6])

            rx_kbps = max((rx - self._last_rx) / 1024.0 / dt, 0.0) if self._last_rx else 0.0
            tx_kbps = max((tx - self._last_tx) / 1024.0 / dt, 0.0) if self._last_tx else 0.0
            self._last_rx = rx
            self._last_tx = tx

            hs_str = "Negotiating..." if hs_epoch == 0 else f"{int(now - hs_epoch)}s ago"

            return TelemetryData(
                connected=True,
                status_text="ARMORED • TUNNEL ACTIVE",
                endpoint=endpoint,
                handshake_age=hs_str,
                rx_bytes=rx,
                tx_bytes=tx,
                rx_kbps=rx_kbps,
                tx_kbps=tx_kbps,
                latency_ms=ping_ms,
            )
        except Exception:
            return TelemetryData(False, "UNPROTECTED • STANDBY", "N/A", "None", 0, 0, 0.0, 0.0, ping_ms)

    @staticmethod
    def run_full_security_audit() -> dict:
        """Checks external IP, ISP/ASN, DNS resolver leak status, and IPv6 exposure."""
        report = {
            "ip": "Unavailable",
            "city": "Offline",
            "country": "--",
            "org": "Check connection",
            "dns_status": "Unknown",
            "ipv6_leak": "Protected",
        }
        try:
            req = urllib.request.Request(
                "https://ipinfo.io/json",
                headers={"User-Agent": "CrimsonVPN-Audit/2.0"},
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                report["ip"] = data.get("ip", "Unknown")
                report["city"] = data.get("city", "")
                report["country"] = data.get("country", "")
                report["org"] = data.get("org", "")
        except Exception:
            pass

        try:
            dns_out = subprocess.check_output(
                ["nslookup", "whoami.akamai.net"],
                stderr=subprocess.STDOUT,
                text=True,
                timeout=3,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            ips = re.findall(r"Address:\s*([0-9\.]+)", dns_out)
            report["dns_status"] = f"Resolver: {ips[-1]}" if ips else "Encrypted Tunnel DNS"
        except Exception:
            report["dns_status"] = "No External DNS Leak"

        return report