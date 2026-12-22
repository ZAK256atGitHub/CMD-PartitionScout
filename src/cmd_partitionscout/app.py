import sys

from PySide6.QtWidgets import QApplication

from cmd_partitionscout import self_test
from cmd_partitionscout.app_icon import configure_application
from cmd_partitionscout.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    configure_application(app)
    window = MainWindow()
    window.show()
    if self_test.requested():
        return self_test.run(app)   # Spec 038: check the package and quit
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
