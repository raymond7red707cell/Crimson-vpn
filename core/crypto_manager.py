import shutil
import subprocess
from pathlib import Path
from dataclasses import dataclass


@dataclass
class ServerNode:
    id: str
    name: str
    country: str
    city: str
    endpoint: str
    public_key: str
    internal_ip: str
    ping_ms: int = 24
    load_pct: int = 18
    dns_standard: str = "1.1.1.1, 9.9.9.9"
    dns_adblock: str = "10.66.66.1"


class CryptoManager:
    def __init__(self, config_dir: Path):
        self.config_dir = config_dir
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.key_file = self.config_dir / "client_identity.key"

    def get_or_create_keypair(self) -> tuple[str, str]:
        """Loads persistent client Curve25519 keys or generates new ones."""
        if self.key_file.exists():
            lines = self.key_file.read_text(encoding="utf-8").strip().splitlines()
            if len(lines) == 2:
                return lines[0].strip(), lines[1].strip()

        priv = subprocess.check_output(
            ["wg", "genkey"],
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ).strip()
        pub = subprocess.check_output(
            ["wg", "pubkey"],
            input=priv,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ).strip()
        self.key_file.write_text(f"{priv}\n{pub}\n", encoding="utf-8")
        return priv, pub

    def rotate_keys(self) -> tuple[str, str]:
        """Forces generation of fresh Curve25519 identity keys."""
        if self.key_file.exists():
            self.key_file.unlink()
        return self.get_or_create_keypair()

    def import_external_conf(self, source_file: Path, tunnel_name: str = "CrimsonVPN") -> Path:
        """Copies an existing WireGuard .conf into CrimsonVPN's managed vault."""
        dest = self.config_dir / f"{tunnel_name}.conf"
        shutil.copy2(source_file, dest)
        return dest

    def build_tunnel_config(
        self,
        tunnel_name: str,
        node: ServerNode,
        private_key: str,
        adblock_enabled: bool = True,
        ipv6_block: bool = True,
        split_tunnel_lan: bool = True,
        multihop_node: ServerNode | None = None,
        mtu: int = 1420,
        keepalive: int = 25,
    ) -> Path:
        """Generates a hardened single-hop or multi-hop WireGuard .conf file."""
        dns_server = node.dns_adblock if adblock_enabled else node.dns_standard

        if split_tunnel_lan:
            allowed_v4 = (
                "0.0.0.0/1, 128.0.0.0/2, 192.0.0.0/9, 192.128.0.0/11, "
                "192.160.0.0/13, 192.169.0.0/16, 192.170.0.0/15, "
                "192.172.0.0/14, 192.176.0.0/12, 192.192.0.0/10, "
                "193.0.0.0/8, 194.0.0.0/7, 196.0.0.0/6, 200.0.0.0/5, "
                "208.0.0.0/4, 224.0.0.0/3"
            )
        else:
            allowed_v4 = "0.0.0.0/0"

        allowed_ips = f"{allowed_v4}, ::/0" if ipv6_block else allowed_v4

        # If Multi-Hop is active, lower MTU slightly for nested encapsulation overhead
        effective_mtu = min(mtu, 1360) if multihop_node else mtu
        entry_node = multihop_node if multihop_node else node

        config_text = f"""[Interface]
PrivateKey = {private_key}
Address = {entry_node.internal_ip}
DNS = {dns_server}
MTU = {effective_mtu}

[Peer]
PublicKey = {entry_node.public_key}
Endpoint = {entry_node.endpoint}
AllowedIPs = {allowed_ips}
PersistentKeepalive = {keepalive}
"""
        conf_path = self.config_dir / f"{tunnel_name}.conf"
        conf_path.write_text(config_text, encoding="utf-8")
        return conf_path