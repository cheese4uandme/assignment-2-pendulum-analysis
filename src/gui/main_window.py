import multiprocessing as mp
import queue
from datetime import datetime

import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QMainWindow,
                             QPushButton, QWidget)

from gui.pendulum_view import PendulumWidget
from logger import DataLogger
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

        self.start_button = QPushButton("Start Measuring")
        self.stop_button = QPushButton("Stop Measuring")
        self.log_button = QPushButton("Start Logging")
        self.stop_log_button = QPushButton("Stop Logging")
        self.start_button.clicked.connect(self.start_measuring)
        self.stop_button.clicked.connect(self.stop_measuring)
        self.log_button.clicked.connect(self.start_logging)
        self.stop_log_button.clicked.connect(self.stop_logging)

        buttons = QHBoxLayout()
        for button in [self.start_button, self.stop_button,
                       self.log_button, self.stop_log_button]:
            buttons.addWidget(button)

        layout = QGridLayout()
        layout.addLayout(buttons, 0, 0, 1, 2)
        layout.addWidget(self.pendulum, 1, 0)
        layout.addWidget(self.angle_plot, 1, 1)
        layout.addWidget(self.stats_label, 2, 0)
        layout.addWidget(self.histogram_plot, 2, 1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.processor = DataProcessor()
        self.logger = DataLogger()
        self.update_buttons()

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
            if self.processor.state.mode == Mode.MEASURING:
                angle = self.processor.to_angle(raw)
                self.logger.log(timestamp, raw, angle, status)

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

    def start_measuring(self):
        self.processor.times.clear()
        self.processor.angles.clear()
        self.processor.state.start(Mode.MEASURING)
        self.update_buttons()

    def stop_measuring(self):
        self.stop_logging()
        self.processor.state.stop()
        self.update_buttons()

    def start_logging(self):
        self.logger.start(f"measurement_{datetime.now():%Y%m%d_%H%M%S}.csv")
        self.update_buttons()

    def stop_logging(self):
        self.logger.stop()
        self.update_buttons()

    def update_buttons(self):
        measuring = self.processor.state.mode == Mode.MEASURING
        logging = self.logger.file is not None
        self.start_button.setEnabled(not measuring)
        self.stop_button.setEnabled(measuring)
        self.log_button.setEnabled(measuring and not logging)
        self.stop_log_button.setEnabled(logging)

    def closeEvent(self, event):
        self.logger.stop()
        self.worker.stop_event.set()
        self.worker.join(timeout=1)
        if self.worker.is_alive():
            self.worker.terminate()
        event.accept()