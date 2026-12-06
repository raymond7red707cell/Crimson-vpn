import subprocess


class FirewallGuard:
    RULE_PREFIX = "CrimsonVPN_KillSwitch"

    @classmethod
    def _run_netsh(cls, args: list[str]) -> bool:
        result = subprocess.run(
            ["netsh", "advfirewall", "firewall"] + args,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return result.returncode == 0

    @classmethod
    def enable_kill_switch(cls, server_ip: str, server_port: str, allow_lan: bool = True) -> bool:
        """Locks down outbound traffic to ONLY the VPN server endpoint and tunnel interface."""
        cls.disable_kill_switch()

        rules = [
            # 1. Allow encrypted UDP handshake/packets to VPN gateway
            [
                "add", "rule", f"name={cls.RULE_PREFIX}_AllowEndpoint",
                "dir=out", "action=allow", "protocol=UDP",
                f"remoteip={server_ip}", f"remoteport={server_port}",
            ],
            # 2. Allow all traffic inside the virtual tunnel adapter
            [
                "add", "rule", f"name={cls.RULE_PREFIX}_AllowTunnel",
                "dir=out", "action=allow", "interface=CrimsonVPN",
            ],
            # 3. Allow loopback
            [
                "add", "rule", f"name={cls.RULE_PREFIX}_AllowLoopback",
                "dir=out", "action=allow", "remoteip=127.0.0.0/8",
            ],
        ]

        if allow_lan:
            rules.append([
                "add", "rule", f"name={cls.RULE_PREFIX}_AllowLAN",
                "dir=out", "action=allow",
                "remoteip=192.168.0.0/16,10.0.0.0/8,172.16.0.0/12",
            ])

        # 4. Block all other outbound traffic on physical adapters (Wi-Fi / Ethernet)
        rules.append([
            "add", "rule", f"name={cls.RULE_PREFIX}_BlockLeaks",
            "dir=out", "action=block", "interfacetype=wireless,lan",
        ])

        return all(cls._run_netsh(r) for r in rules)

    @classmethod
    def disable_kill_switch(cls) -> None:
        """Removes all CrimsonVPN firewall lockdown rules."""
        suffixes = ["AllowEndpoint", "AllowTunnel", "AllowLoopback", "AllowLAN", "BlockLeaks"]
        for s in suffixes:
            cls._run_netsh(["delete", "rule", f"name={cls.RULE_PREFIX}_{s}"])

    @staticmethod
    def flush_dns() -> None:
        """Flushes Windows DNS resolver cache to prevent stale ISP DNS entries."""
        subprocess.run(
            ["ipconfig", "/flushdns"],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )