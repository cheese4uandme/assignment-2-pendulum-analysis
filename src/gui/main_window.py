import multiprocessing as mp
import queue

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QGridLayout, QLabel, QMainWindow, QWidget

from gui.pendulum_view import PendulumWidget
from processor import DataProcessor, Mode
from sensor_worker import SensorWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pendulum Dashboard")

        self.pendulum = PendulumWidget()

        self.angle_plot = pg.PlotWidget(title="Angle (deg) vs. time (s)")
        self.curve = self.angle_plot.plot()

        self.histogram_plot = pg.PlotWidget(title="Histogram of angles (deg)")
        self.bars = pg.BarGraphItem(x=[0], height=[0], width=1)
        self.histogram_plot.addItem(self.bars)

        self.stats_label = QLabel("Waiting for data...")

        layout = QGridLayout()
        layout.addWidget(self.pendulum, 0, 0)
        layout.addWidget(self.angle_plot, 0, 1)
        layout.addWidget(self.stats_label, 1, 0)
        layout.addWidget(self.histogram_plot, 1, 1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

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
        if stats is None:
            return

        self.pendulum.set_angle(stats["current"])
        self.curve.setData(list(self.processor.times), list(self.processor.angles))

        counts, edges = np.histogram(list(self.processor.angles), bins=30)
        self.bars.setOpts(x=(edges[:-1] + edges[1:]) / 2, height=counts,
                          width=edges[1] - edges[0])

        self.stats_label.setText(
            f"Current: {stats['current']:.1f}°\n"
            f"Max: {stats['max']:.1f}°\n"
            f"Min: {stats['min']:.1f}°\n"
            f"RMS: {stats['rms']:.1f}°"
        )

    def closeEvent(self, event):
        self.worker.stop_event.set()
        self.worker.join(timeout=1)
        if self.worker.is_alive():
            self.worker.terminate()
        event.accept()