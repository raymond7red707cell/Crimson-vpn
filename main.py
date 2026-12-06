import ctypes
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from ui.main_window import CrimsonMainWindow


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def main():
    # Elevate via UAC on Windows so Wintun & Firewall Kill Switch have full privileges
    if sys.platform == "win32" and not is_admin():
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
        sys.exit(0)

    app = QApplication(sys.argv)
    base_dir = Path(__file__).resolve().parent
    window = CrimsonMainWindow(base_dir)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()