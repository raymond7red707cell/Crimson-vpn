CRIMSON_QSS = """
QMainWindow, QWidget#RootWindow {
    background-color: #08070B;
    color: #F8FAFC;
    font-family: "Segoe UI", "Inter", sans-serif;
}

QFrame#HeaderBar {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #14080D, stop:0.5 #1C0B10, stop:1 #160A08);
    border-bottom: 2px solid qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FF1E38, stop:0.5 #FF4D1A, stop:1 #FF7A00);
}

QLabel#BrandTitle {
    color: #FF2A3C;
    font-size: 22px;
    font-weight: 900;
    letter-spacing: 2.5px;
}

QLabel#BrandSubtitle {
    color: #FF7A45;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.4px;
}

QLabel#SignatureBadge {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #2B0912, stop:0.5 #38110A, stop:1 #2B0912);
    color: #FF3B1F;
    border: 1px solid #FF4D1A;
    border-radius: 10px;
    padding: 5px 14px;
    font-family: "Orbitron", "Cascadia Code", "Consolas", sans-serif;
    font-size: 13px;
    font-weight: 900;
    letter-spacing: 2px;
}

QFrame#PanelCard {
    background-color: #100D14;
    border: 1px solid #38141C;
    border-radius: 14px;
}

QFrame#PanelCard:hover {
    border: 1px solid #FF4518;
}

QFrame#AccentCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #170B12, stop:1 #1A0E0B);
    border: 1px solid #5E1B18;
    border-radius: 14px;
}

QLabel#SectionHeader {
    color: #FF551A;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.6px;
}

QLabel#MetricValue {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 800;
    font-family: "Consolas", "Cascadia Code", monospace;
}

QLabel#MetricOrange {
    color: #FF6B2B;
    font-size: 20px;
    font-weight: 800;
    font-family: "Consolas", "Cascadia Code", monospace;
}

QLabel#MetricSub {
    color: #A1A1AA;
    font-size: 11px;
}

QPushButton#PowerCoreOff {
    background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
        stop:0 #2E0D14, stop:0.75 #1D090E, stop:1 #12070A);
    color: #FF4D29;
    border: 3px solid #FF3B1F;
    border-radius: 75px;
    font-size: 15px;
    font-weight: 900;
    letter-spacing: 1.8px;
}

QPushButton#PowerCoreOff:hover {
    background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
        stop:0 #4A111B, stop:0.8 #290B10, stop:1 #16080B);
    border: 3px solid #FF6A1A;
    color: #FFFFFF;
}

QPushButton#PowerCoreOn {
    background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
        stop:0 #FF5500, stop:0.55 #FF1E38, stop:0.9 #9E001C, stop:1 #52000E);
    color: #FFFFFF;
    border: 3px solid #FF884D;
    border-radius: 75px;
    font-size: 15px;
    font-weight: 900;
    letter-spacing: 1.8px;
}

QComboBox, QSpinBox {
    background-color: #17121C;
    color: #F9FAFB;
    border: 1px solid #4D191E;
    border-radius: 8px;
    padding: 7px 12px;
    font-size: 12px;
    font-weight: 600;
}

QComboBox:hover, QSpinBox:hover {
    border: 1px solid #FF551A;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #15101A;
    color: #F3F4F6;
    selection-background-color: #D9261C;
    border: 1px solid #FF551A;
}

QCheckBox {
    spacing: 10px;
    color: #F3F4F6;
    font-size: 12px;
    font-weight: 600;
}

QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid #6E211C;
    background-color: #17121C;
}

QCheckBox::indicator:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FF1E38, stop:1 #FF5E14);
    border: 1px solid #FF884D;
}

QPushButton#ActionBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #240D14, stop:1 #29120C);
    color: #FF6238;
    border: 1px solid #63201B;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 11px;
    font-weight: 800;
}

QPushButton#ActionBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FF1E38, stop:1 #FF5500);
    color: #FFFFFF;
    border: 1px solid #FF884D;
}

QPushButton#HotBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #D9162D, stop:1 #E64A0E);
    color: #FFFFFF;
    border: 1px solid #FF7B47;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 11px;
    font-weight: 800;
}

QPushButton#HotBtn:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FF2942, stop:1 #FF661A);
}

QTabWidget::pane {
    border: 1px solid #38141C;
    border-radius: 10px;
    background-color: #0D0A11;
}

QTabBar::tab {
    background-color: #16111B;
    color: #9CA3AF;
    border: 1px solid #38141C;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 7px 14px;
    margin-right: 4px;
    font-size: 11px;
    font-weight: 800;
}

QTabBar::tab:selected {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #380D17, stop:1 #3D170C);
    color: #FF6238;
    border-color: #FF4D1A;
}

QTextEdit#AuditConsole {
    background-color: #070609;
    color: #F3F4F6;
    border: 1px solid #38141C;
    border-radius: 8px;
    font-family: "Consolas", "Cascadia Code", monospace;
    font-size: 11px;
    padding: 8px;
}
"""