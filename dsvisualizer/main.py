"""Application entry point."""

import sys

from PyQt6.QtWidgets import QApplication

from dsvisualizer.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DataSet Visualizer")
    app.setOrganizationName("dsvisualizer")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())