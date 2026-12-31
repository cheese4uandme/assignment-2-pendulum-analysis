import sys

from PyQt6.QtWidgets import QApplication

from gui.main_window import MainWindow

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else None
    app = QApplication([])
    window = MainWindow(port)
    window.resize(1000, 700)
    window.show()
    app.exec()