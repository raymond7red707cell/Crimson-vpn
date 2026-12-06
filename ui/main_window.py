from collections import deque
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from PySide6.QtGui import QPainter, QPen, QColor, QLinearGradient, QPainterPath
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QComboBox, QCheckBox, QTextEdit,
    QGridLayout, QTabWidget, QSpinBox, QFileDialog, QApplication
)
from core.crypto_manager import ServerNode
from core.tunnel_engine import TunnelEngine
from ui.theme import CRIMSON_QSS


def format_bytes(num: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.1f} {unit}" if unit != "B" else f"{num} B"
        num /= 1024
    return f"{num:.2f} TB"


class ThroughputGraph(QWidget):
    """Dual Crimson (#FF1E38) & Reddish-Orange (#FF5500) Rx/Tx throughput graph."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(95)
        self.rx_history = deque([0.0] * 50, maxlen=50)
        self.tx_history = deque([0.0] * 50, maxlen=50)

    def push_sample(self, rx_kbps: float, tx_kbps: float):
        self.rx_history.append(rx_kbps)
        self.tx_history.append(tx_kbps)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        grid_pen = QPen(QColor("#261116"), 1)
        painter.setPen(grid_pen)
        for y_step in (0.25, 0.5, 0.75):
            painter.drawLine(0, int(h * y_step), w, int(h * y_step))

        peak = max(max(self.rx_history), max(self.tx_history), 10.0)

        def draw_series(data, stroke_hex, fill_alpha):
            path = QPainterPath()
            step_x = w / max(len(data) - 1, 1)
            for idx, val in enumerate(data):
                x = idx * step_x
                y = h - (val / peak) * (h - 14) - 6
                if idx == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)

            pen = QPen(QColor(stroke_hex), 2.3)
            painter.setPen(pen)
            painter.drawPath(path)

            fill_path = QPainterPath(path)
            fill_path.lineTo(w, h)
            fill_path.lineTo(0, h)
            fill_path.closeSubpath()

            grad = QLinearGradient(0, 0, 0, h)
            c1 = QColor(stroke_hex)
            c1.setAlpha(fill_alpha)
            c2 = QColor(stroke_hex)
            c2.setAlpha(0)
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            painter.fillPath(fill_path, grad)

        # Uplink in Reddish-Orange, Downlink in Neon Crimson
        draw_series(self.tx_history, "#FF5E14", 45)
        draw_series(self.rx_history, "#FF1E38", 90)


class SecurityAuditWorker(QThread):
    result_ready = Signal(dict)

    def run(self):
        report = TunnelEngine.run_full_security_audit()
        self.result_ready.emit(report)


class CrimsonMainWindow(QMainWindow):
    def __init__(self, app_dir: Path):
        super().__init__()
        self.engine = TunnelEngine(app_dir)
        self.is_connected = False
        self.session_seconds = 0

        self.nodes = [
            ServerNode(
                id="sg-01",
                name="Singapore • Ember Edge 01",
                country="Singapore",
                city="Singapore",
                endpoint="203.0.113.10:51820",
                public_key="REPLACE_WITH_YOUR_SERVER_PUBLIC_KEY_1=",
                internal_ip="10.66.66.2/32",
                ping_ms=28,
                load_pct=16,
            ),
            ServerNode(
                id="de-01",
                name="Frankfurt • Crimson Fortress 02",
                country="Germany",
                city="Frankfurt",
                endpoint="203.0.113.20:51820",
                public_key="REPLACE_WITH_YOUR_SERVER_PUBLIC_KEY_2=",
                internal_ip="10.66.66.3/32",
                ping_ms=42,
                load_pct=22,
            ),
            ServerNode(
                id="us-01",
                name="New York • Solar Flare 03",
                country="United States",
                city="New York",
                endpoint="203.0.113.30:51820",
                public_key="REPLACE_WITH_YOUR_SERVER_PUBLIC_KEY_3=",
                internal_ip="10.66.66.4/32",
                ping_ms=64,
                load_pct=19,
            ),
            ServerNode(
                id="jp-01",
                name="Tokyo • Scarlet Reactor 04",
                country="Japan",
                city="Tokyo",
                endpoint="203.0.113.40:51820",
                public_key="REPLACE_WITH_YOUR_SERVER_PUBLIC_KEY_4=",
                internal_ip="10.66.66.5/32",
                ping_ms=35,
                load_pct=14,
            ),
        ]

        self.setWindowTitle("CRIMSON VPN // Zero-Trust Shield — Built by Red")
        self.resize(1020, 710)
        self.setStyleSheet(CRIMSON_QSS)
        self._build_ui()

        self.telemetry_timer = QTimer(self)
        self.telemetry_timer.timeout.connect(self._refresh_telemetry)
        self.telemetry_timer.start(1000)

        self._load_or_init_pubkey_display()
        self._run_security_audit()

    def _build_ui(self):
        root = QWidget(objectName="RootWindow")
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Header Bar with Glowing Red Signature
        header = QFrame(objectName="HeaderBar")
        header.setFixedHeight(68)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(24, 0, 24, 0)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        lbl_title = QLabel("CRIMSON VPN // SENTINEL EDITION", objectName="BrandTitle")
        lbl_sub = QLabel("CHACHA20-POLY1305 • KERNEL WINTUN • MULTI-HOP & ZERO-LEAK ENGINE", objectName="BrandSubtitle")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)

        self.lbl_signature = QLabel("⚡ BUILT BY Red")
        self.lbl_signature.setObjectName("SignatureBadge")

        self.lbl_status_pill = QLabel("● UNPROTECTED • STANDBY")
        self.lbl_status_pill.setStyleSheet(
            "background-color: #290C12; color: #FF5526; border: 1px solid #FF3B1F; "
            "border-radius: 12px; padding: 6px 14px; font-weight: 800; font-size: 11px;"
        )

        h_layout.addLayout(title_box)
        h_layout.addStretch()
        h_layout.addWidget(self.lbl_signature)
        h_layout.addSpacing(12)
        h_layout.addWidget(self.lbl_status_pill)
        main_layout.addWidget(header)

        # Body Grid
        body = QWidget()
        grid = QGridLayout(body)
        grid.setContentsMargins(20, 18, 20, 14)
        grid.setSpacing(16)

        # LEFT COLUMN: Power Core + Tabbed Controls
        left_card = QFrame(objectName="PanelCard")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(18, 18, 18, 18)
        left_layout.setSpacing(14)

        top_core_row = QHBoxLayout()
        top_core_row.addWidget(QLabel("QUANTUM TUNNEL CORE", objectName="SectionHeader"))
        top_core_row.addStretch()
        self.lbl_timer = QLabel("00:00:00")
        self.lbl_timer.setStyleSheet("color: #FF6B2B; font-family: Consolas; font-weight: 800; font-size: 12px;")
        top_core_row.addWidget(self.lbl_timer)
        left_layout.addLayout(top_core_row)

        power_row = QHBoxLayout()
        self.btn_power = QPushButton("ENGAGE\nSHIELD", objectName="PowerCoreOff")
        self.btn_power.setFixedSize(150, 150)
        self.btn_power.setCursor(Qt.PointingHandCursor)
        self.btn_power.clicked.connect(self._toggle_connection)
        power_row.addStretch()
        power_row.addWidget(self.btn_power)
        power_row.addStretch()
        left_layout.addLayout(power_row)

        left_layout.addWidget(QLabel("EXIT GATEWAY NODE", objectName="SectionHeader"))
        self.combo_nodes = QComboBox()
        for node in self.nodes:
            self.combo_nodes.addItem(f"{node.name}  [{node.load_pct}% Load]")
        left_layout.addWidget(self.combo_nodes)

        # Feature Tabs
        tabs = QTabWidget()

        # Tab 1: Defense Matrix
        tab_defense = QWidget()
        def_layout = QVBoxLayout(tab_defense)
        def_layout.setContentsMargins(12, 12, 12, 12)
        def_layout.setSpacing(10)

        self.chk_killswitch = QCheckBox("System Firewall Kill Switch (Block Non-VPN Leaks)")
        self.chk_killswitch.setChecked(True)
        self.chk_adblock = QCheckBox("DNS Ad, Tracker & Malware Sinkhole")
        self.chk_adblock.setChecked(True)
        self.chk_ipv6 = QCheckBox("IPv6 Leak Null-Route Guard (::/0 Capture)")
        self.chk_ipv6.setChecked(True)
        self.chk_split_lan = QCheckBox("Split Tunneling (Bypass Local LAN Devices)")
        self.chk_split_lan.setChecked(True)

        def_layout.addWidget(self.chk_killswitch)
        def_layout.addWidget(self.chk_adblock)
        def_layout.addWidget(self.chk_ipv6)
        def_layout.addWidget(self.chk_split_lan)
        def_layout.addStretch()
        tabs.addTab(tab_defense, "DEFENSE MATRIX")

        # Tab 2: Multi-Hop & Tuning
        tab_routing = QWidget()
        route_layout = QVBoxLayout(tab_routing)
        route_layout.setContentsMargins(12, 12, 12, 12)
        route_layout.setSpacing(10)

        self.chk_multihop = QCheckBox("Enable Double-VPN Multi-Hop Chain")
        self.chk_multihop.setChecked(False)
        route_layout.addWidget(self.chk_multihop)

        route_layout.addWidget(QLabel("ENTRY HOP SERVER:", objectName="SectionHeader"))
        self.combo_entry_hop = QComboBox()
        for node in self.nodes:
            self.combo_entry_hop.addItem(f"Entry -> {node.city}, {node.country}")
        self.combo_entry_hop.setCurrentIndex(1)
        route_layout.addWidget(self.combo_entry_hop)

        tune_row = QHBoxLayout()
        tune_row.addWidget(QLabel("MTU:"))
        self.spin_mtu = QSpinBox()
        self.spin_mtu.setRange(1280, 1500)
        self.spin_mtu.setValue(1420)
        tune_row.addWidget(self.spin_mtu)

        tune_row.addWidget(QLabel("Keepalive (s):"))
        self.spin_keepalive = QSpinBox()
        self.spin_keepalive.setRange(10, 120)
        self.spin_keepalive.setValue(25)
        tune_row.addWidget(self.spin_keepalive)
        route_layout.addLayout(tune_row)
        route_layout.addStretch()
        tabs.addTab(tab_routing, "MULTI-HOP & MTU")

        # Tab 3: Crypto Keys & Custom Profile
        tab_crypto = QWidget()
        cryp_layout = QVBoxLayout(tab_crypto)
        cryp_layout.setContentsMargins(12, 12, 12, 12)
        cryp_layout.setSpacing(10)

        cryp_layout.addWidget(QLabel("CLIENT CURVE25519 PUBLIC KEY:", objectName="SectionHeader"))
        self.lbl_pubkey = QLabel("Click Rotate Keys to generate...")
        self.lbl_pubkey.setWordWrap(True)
        self.lbl_pubkey.setStyleSheet(
            "background-color: #09070C; color: #FF7A45; border: 1px solid #4A191E; "
            "border-radius: 6px; padding: 6px; font-family: Consolas; font-size: 10px;"
        )
        cryp_layout.addWidget(self.lbl_pubkey)

        key_btns = QHBoxLayout()
        self.btn_copy_key = QPushButton("Copy Public Key", objectName="ActionBtn")
        self.btn_copy_key.clicked.connect(self._copy_public_key)
        self.btn_rotate = QPushButton("Rotate Keys", objectName="ActionBtn")
        self.btn_rotate.clicked.connect(self._rotate_keys)
        key_btns.addWidget(self.btn_copy_key)
        key_btns.addWidget(self.btn_rotate)
        cryp_layout.addLayout(key_btns)

        self.btn_import_conf = QPushButton("Import & Activate Custom .conf File", objectName="HotBtn")
        self.btn_import_conf.clicked.connect(self._import_custom_conf)
        cryp_layout.addWidget(self.btn_import_conf)
        cryp_layout.addStretch()
        tabs.addTab(tab_crypto, "CRYPTO & CONFIGS")

        left_layout.addWidget(tabs)

        # RIGHT COLUMN: Telemetry KPIs, Dual Graph & Security Audit Console
        right_col = QVBoxLayout()
        right_col.setSpacing(14)

        kpi_card = QFrame(objectName="AccentCard")
        kpi_grid = QGridLayout(kpi_card)
        kpi_grid.setContentsMargins(18, 14, 18, 14)
        kpi_grid.setVerticalSpacing(6)

        self.lbl_ip_val = QLabel("Scanning...", objectName="MetricValue")
        self.lbl_ip_sub = QLabel("Masked Public IP & ASN", objectName="MetricSub")

        self.lbl_ping_val = QLabel("-- ms", objectName="MetricOrange")
        self.lbl_ping_sub = QLabel("Encrypted Tunnel Latency", objectName="MetricSub")

        self.lbl_rx_val = QLabel("0.0 KB/s", objectName="MetricValue")
        self.lbl_rx_sub = QLabel("Downlink (Rx) • Session: 0 B", objectName="MetricSub")

        self.lbl_tx_val = QLabel("0.0 KB/s", objectName="MetricOrange")
        self.lbl_tx_sub = QLabel("Uplink (Tx) • Session: 0 B", objectName="MetricSub")

        self.lbl_hs_val = QLabel("Standby", objectName="MetricValue")
        self.lbl_hs_sub = QLabel("Curve25519 Handshake", objectName="MetricSub")

        self.lbl_dns_val = QLabel("Checking...", objectName="MetricOrange")
        self.lbl_dns_sub = QLabel("DNS & IPv6 Leak Status", objectName="MetricSub")

        kpi_grid.addWidget(QLabel("MASKED EXIT IDENTITY", objectName="SectionHeader"), 0, 0)
        kpi_grid.addWidget(QLabel("GATEWAY LATENCY", objectName="SectionHeader"), 0, 1)
        kpi_grid.addWidget(self.lbl_ip_val, 1, 0)
        kpi_grid.addWidget(self.lbl_ping_val, 1, 1)
        kpi_grid.addWidget(self.lbl_ip_sub, 2, 0)
        kpi_grid.addWidget(self.lbl_ping_sub, 2, 1)

        kpi_grid.addWidget(QLabel("DOWNLINK VELOCITY", objectName="SectionHeader"), 3, 0)
        kpi_grid.addWidget(QLabel("UPLINK VELOCITY", objectName="SectionHeader"), 3, 1)
        kpi_grid.addWidget(self.lbl_rx_val, 4, 0)
        kpi_grid.addWidget(self.lbl_tx_val, 4, 1)
        kpi_grid.addWidget(self.lbl_rx_sub, 5, 0)
        kpi_grid.addWidget(self.lbl_tx_sub, 5, 1)

        kpi_grid.addWidget(QLabel("HANDSHAKE HEARTBEAT", objectName="SectionHeader"), 6, 0)
        kpi_grid.addWidget(QLabel("LEAK PROTECTION AUDIT", objectName="SectionHeader"), 6, 1)
        kpi_grid.addWidget(self.lbl_hs_val, 7, 0)
        kpi_grid.addWidget(self.lbl_dns_val, 7, 1)
        kpi_grid.addWidget(self.lbl_hs_sub, 8, 0)
        kpi_grid.addWidget(self.lbl_dns_sub, 8, 1)

        right_col.addWidget(kpi_card)

        # Graph Card
        graph_card = QFrame(objectName="PanelCard")
        graph_layout = QVBoxLayout(graph_card)
        graph_layout.setContentsMargins(18, 12, 18, 12)
        g_hdr = QHBoxLayout()
        g_hdr.addWidget(QLabel("LIVE TELEMETRY SPECTRUM", objectName="SectionHeader"))
        g_hdr.addStretch()
        g_hdr.addWidget(QLabel("■ RX CRIMSON   ■ TX EMBER-ORANGE", styleSheet="color:#FF6B2B; font-size:10px; font-weight:800;"))
        graph_layout.addLayout(g_hdr)
        self.graph = ThroughputGraph()
        graph_layout.addWidget(self.graph)
        right_col.addWidget(graph_card)

        # Audit Log Console
        log_card = QFrame(objectName="PanelCard")
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(18, 12, 18, 12)
        log_hdr = QHBoxLayout()
        log_hdr.addWidget(QLabel("SECURITY & FIREWALL AUDIT CONSOLE", objectName="SectionHeader"))
        log_hdr.addStretch()
        self.btn_audit = QPushButton("Run Deep Leak Audit", objectName="HotBtn")
        self.btn_audit.clicked.connect(self._run_security_audit)
        log_hdr.addWidget(self.btn_audit)
        log_layout.addLayout(log_hdr)

        self.console = QTextEdit(objectName="AuditConsole")
        self.console.setReadOnly(True)
        log_layout.addWidget(self.console)
        right_col.addWidget(log_card)

        grid.addWidget(left_card, 0, 0, 1, 5)
        grid.addLayout(right_col, 0, 5, 1, 7)
        main_layout.addWidget(body)

        # Bottom Signature Footer
        footer = QFrame()
        footer.setFixedHeight(32)
        footer.setStyleSheet("background-color: #0D0910; border-top: 1px solid #38141C;")
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(24, 0, 24, 0)
        f_layout.addWidget(QLabel("PROTOCOL: WIREGUARD KERNEL WINTUN • CIPHER: CHACHA20-POLY1305", styleSheet="color:#9CA3AF; font-size:10px; font-weight:700;"))
        f_layout.addStretch()
        lbl_footer_sig = QLabel("BUILT BY <span style='color:#FF1E38; font-size:13px;'>R</span><span style='color:#FF5500;'>ed</span>")
        lbl_footer_sig.setStyleSheet("color: #FF3B1F; font-family: 'Orbitron', 'Consolas', sans-serif; font-size: 11px; font-weight: 900; letter-spacing: 2px;")
        f_layout.addWidget(lbl_footer_sig)
        main_layout.addWidget(footer)

        self._log("CrimsonVPN Sentinel Control Plane online.")
        if not self.engine.is_wireguard_installed():
            self._log("[WARNING] WireGuard tools not detected in PATH. Install WireGuard to engage kernel tunnels.")

    def _log(self, msg: str):
        self.console.append(
            f"<span style='color:#FF1E38; font-weight:bold;'>[CRIMSON]</span> "
            f"<span style='color:#FF7A45;'>»</span> {msg}"
        )

    def _load_or_init_pubkey_display(self):
        if self.engine.is_wireguard_installed():
            try:
                _, pub = self.engine.crypto.get_or_create_keypair()
                self.lbl_pubkey.setText(pub)
            except Exception as exc:
                self.lbl_pubkey.setText(f"Key init error: {exc}")

    def _copy_public_key(self):
        QApplication.clipboard().setText(self.lbl_pubkey.text())
        self._log("Client Curve25519 Public Key copied to clipboard.")

    def _rotate_keys(self):
        if not self.engine.is_wireguard_installed():
            self._log("[ERROR] Cannot rotate keys: wg.exe not found.")
            return
        _, pub = self.engine.crypto.rotate_keys()
        self.lbl_pubkey.setText(pub)
        self._log(f"Rotated Curve25519 identity. Register new Public Key on VPS: <span style='color:#FF7A45;'>{pub}</span>")

    def _import_custom_conf(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select WireGuard Configuration (.conf)", "", "WireGuard Config (*.conf)"
        )
        if not file_path:
            return
        ok, msg = self.engine.connect_custom_conf(Path(file_path), killswitch=self.chk_killswitch.isChecked())
        self._log(msg)
        if ok:
            self._set_connected_visuals(True)
            QTimer.singleShot(1500, self._run_security_audit)

    def _set_connected_visuals(self, active: bool):
        self.is_connected = active
        if active:
            self.session_seconds = 0
            self.btn_power.setObjectName("PowerCoreOn")
            self.btn_power.setText("SHIELD\nARMORED")
            self.btn_power.setStyle(self.btn_power.style())
            self.lbl_status_pill.setText("● ARMORED • CHACHA20 + KILL SWITCH")
            self.lbl_status_pill.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #D9162D, stop:1 #E64A0E); "
                "color: #FFFFFF; border: 1px solid #FF884D; "
                "border-radius: 12px; padding: 6px 14px; font-weight: 900; font-size: 11px;"
            )
        else:
            self.btn_power.setObjectName("PowerCoreOff")
            self.btn_power.setText("ENGAGE\nSHIELD")
            self.btn_power.setStyle(self.btn_power.style())
            self.lbl_status_pill.setText("● UNPROTECTED • STANDBY")
            self.lbl_status_pill.setStyleSheet(
                "background-color: #290C12; color: #FF5526; border: 1px solid #FF3B1F; "
                "border-radius: 12px; padding: 6px 14px; font-weight: 800; font-size: 11px;"
            )
            self.lbl_timer.setText("00:00:00")

    def _toggle_connection(self):
        if not self.is_connected:
            exit_node = self.nodes[self.combo_nodes.currentIndex()]
            entry_node = self.nodes[self.combo_entry_hop.currentIndex()] if self.chk_multihop.isChecked() else None

            if entry_node and entry_node.id == exit_node.id:
                self._log("[NOTICE] Entry and Exit nodes are identical; using single-hop direct route.")
                entry_node = None

            self._log(f"Negotiating Curve25519 handshake with {exit_node.name}...")
            ok, msg = self.engine.connect(
                node=exit_node,
                killswitch=self.chk_killswitch.isChecked(),
                adblock=self.chk_adblock.isChecked(),
                split_lan=self.chk_split_lan.isChecked(),
                ipv6_block=self.chk_ipv6.isChecked(),
                multihop_node=entry_node,
                mtu=self.spin_mtu.value(),
                keepalive=self.spin_keepalive.value(),
            )
            self._log(msg)
            if ok:
                self._set_connected_visuals(True)
                QTimer.singleShot(1800, self._run_security_audit)
        else:
            _, msg = self.engine.disconnect(keep_killswitch=False)
            self._log(msg)
            self._set_connected_visuals(False)
            QTimer.singleShot(1200, self._run_security_audit)

    def _run_security_audit(self):
        self.lbl_ip_val.setText("Auditing...")
        self.lbl_dns_val.setText("Probing...")
        self.audit_worker = SecurityAuditWorker()
        self.audit_worker.result_ready.connect(self._on_audit_done)
        self.audit_worker.start()

    def _on_audit_done(self, report: dict):
        ip = report.get("ip", "Unknown")
        city = report.get("city", "")
        country = report.get("country", "")
        org = report.get("org", "")
        dns_status = report.get("dns_status", "Verified")

        self.lbl_ip_val.setText(ip)
        self.lbl_ip_sub.setText(f"{city}, {country} • {org[:28]}")
        self.lbl_dns_val.setText(dns_status)
        self._log(f"Deep Leak Audit -> IP: <span style='color:#FF6B2B;'>{ip}</span> ({city}, {country}) | {dns_status}")

    def _refresh_telemetry(self):
        stats = self.engine.poll_telemetry()
        self.lbl_rx_val.setText(f"{stats.rx_kbps:.1f} KB/s")
        self.lbl_tx_val.setText(f"{stats.tx_kbps:.1f} KB/s")
        self.lbl_rx_sub.setText(f"Downlink (Rx) • Total: {format_bytes(stats.rx_bytes)}")
        self.lbl_tx_sub.setText(f"Uplink (Tx) • Total: {format_bytes(stats.tx_bytes)}")
        self.lbl_hs_val.setText(stats.handshake_age)
        self.lbl_ping_val.setText(f"{stats.latency_ms} ms" if stats.latency_ms >= 0 else "Timeout")
        self.graph.push_sample(stats.rx_kbps, stats.tx_kbps)

        if self.is_connected:
            self.session_seconds += 1
            hrs, rem = divmod(self.session_seconds, 3600)
            mins, secs = divmod(rem, 60)
            self.lbl_timer.setText(f"{hrs:02d}:{mins:02d}:{secs:02d}")
            import subprocess
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QTextEdit, QLabel


class CrimsonToolkitWindow(QDialog):
    """Extra bottom-appended diagnostics & panic-lock drawer for CrimsonVPN."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("CRIMSON VPN // Emergency Lockdown & Diagnostics — Built by Red")
        self.resize(680, 420)
        self.setStyleSheet("""
            QDialog {
                background-color: #09070C;
                color: #F8FAFC;
                border: 2px solid #FF3B1F;
            }
            QLabel#ToolTitle {
                color: #FF2A3C;
                font-size: 15px;
                font-weight: 900;
                letter-spacing: 1.5px;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #D9162D, stop:1 #FF5500);
                color: #FFFFFF;
                border: 1px solid #FF884D;
                border-radius: 7px;
                padding: 8px 12px;
                font-size: 11px;
                font-weight: 800;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF2942, stop:1 #FF7722);
            }
            QTextEdit {
                background-color: #060508;
                color: #FF7A45;
                border: 1px solid #4A191E;
                border-radius: 8px;
                font-family: "Consolas", "Cascadia Code", monospace;
                font-size: 11px;
                padding: 8px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        top_bar = QHBoxLayout()
        lbl = QLabel("CRIMSON EMERGENCY & DIAGNOSTIC TOOLKIT")
        lbl.setObjectName("ToolTitle")
        sig = QLabel("BUILT BY Red")
        sig.setStyleSheet("color: #FF5500; font-weight: 900; letter-spacing: 1.5px;")
        top_bar.addWidget(lbl)
        top_bar.addStretch()
        top_bar.addWidget(sig)
        layout.addLayout(top_bar)

        btn_row = QHBoxLayout()
        btn_dump = QPushButton("Inspect wg show dump")