import sys

from PySide6.QtWidgets import QApplication

from cmd_partitionscout.app_icon import configure_application
from cmd_partitionscout.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    configure_application(app)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
