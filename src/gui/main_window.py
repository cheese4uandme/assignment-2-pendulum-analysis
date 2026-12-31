import multiprocessing as mp
import queue

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMainWindow

from gui.pendulum_view import PendulumWidget
from processor import DataProcessor, Mode
from sensor_worker import SensorWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pendulum Dashboard")

        self.pendulum = PendulumWidget()
        self.setCentralWidget(self.pendulum)

        self.processor = DataProcessor()
        self.processor.state.start(Mode.MEASURING)  # until we have buttons

        self.data_queue = mp.Queue()
        self.worker = SensorWorker(self.data_queue)
        self.worker.start()

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(30)

    def refresh(self):
        while True:
            try:
                timestamp, raw, status = self.data_queue.get_nowait()
            except queue.Empty:
                break
            self.processor.add_sample(timestamp, raw)

        stats = self.processor.statistics()
        if stats is not None:
            self.pendulum.set_angle(stats["current"])

    def closeEvent(self, event):
        self.worker.stop_event.set()
        self.worker.join(timeout=1)
        if self.worker.is_alive():
            self.worker.terminate()
        event.accept()