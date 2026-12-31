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
    def __init__(self, port=None):
        super().__init__()
        self.setWindowTitle("Pendulum Dashboard")

        self.pendulum = PendulumWidget()

        self.angle_plot = pg.PlotWidget(title="Angle (deg) vs. time (s)")
        self.curve = self.angle_plot.plot()

        self.histogram_plot = pg.PlotWidget(title="Histogram of angles (deg)")
        self.bars = pg.BarGraphItem(x=[0], height=[0], width=1)
        self.histogram_plot.addItem(self.bars)

        self.stats_label = QLabel("Waiting for data...")
        self.message_label = QLabel("")

        buttons = QHBoxLayout()
        self.cal_button = self.make_button(buttons, "Start Calibration", self.start_calibration)
        self.zero_button = self.make_button(buttons, "Set Zero Offset", self.set_zero)
        self.save_button = self.make_button(buttons, "Save Calibration", self.save_calibration)
        self.stop_cal_button = self.make_button(buttons, "Stop Calibration", self.stop_calibration)
        self.start_button = self.make_button(buttons, "Start Measuring", self.start_measuring)
        self.stop_button = self.make_button(buttons, "Stop Measuring", self.stop_measuring)
        self.log_button = self.make_button(buttons, "Start Logging", self.start_logging)
        self.stop_log_button = self.make_button(buttons, "Stop Logging", self.stop_logging)

        layout = QGridLayout()
        layout.addLayout(buttons, 0, 0, 1, 2)
        layout.addWidget(self.message_label, 1, 0, 1, 2)
        layout.addWidget(self.pendulum, 2, 0)
        layout.addWidget(self.angle_plot, 2, 1)
        layout.addWidget(self.stats_label, 3, 0)
        layout.addWidget(self.histogram_plot, 3, 1)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.processor = DataProcessor()
        self.logger = DataLogger()
        self.update_buttons()

        self.data_queue = mp.Queue()
        self.worker = SensorWorker(self.data_queue, port)
        self.worker.start()

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(30)

    def make_button(self, row, text, action):
        button = QPushButton(text)
        button.clicked.connect(action)
        row.addWidget(button)
        return button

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

    def start_calibration(self):
        self.processor.calibration_samples.clear()
        self.processor.state.start(Mode.CALIBRATING)
        self.worker.rest_event.set()
        self.message_label.setText("Keep the pendulum still for 2 seconds.")
        self.update_buttons()

    def set_zero(self):
        if self.processor.set_zero():
            self.message_label.setText(f"Zero offset: {self.processor.zero_offset:.1f}")
        else:
            self.message_label.setText("Not enough data yet, wait a moment.")

    def save_calibration(self):
        self.processor.save_calibration()
        self.message_label.setText("Calibration saved.")

    def stop_calibration(self):
        self.processor.state.stop()
        self.worker.rest_event.clear()
        self.update_buttons()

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
        mode = self.processor.state.mode
        idle = mode == Mode.IDLE
        calibrating = mode == Mode.CALIBRATING
        measuring = mode == Mode.MEASURING
        logging = self.logger.file is not None

        self.cal_button.setEnabled(idle)
        self.zero_button.setEnabled(calibrating)
        self.save_button.setEnabled(calibrating)
        self.stop_cal_button.setEnabled(calibrating)
        self.start_button.setEnabled(idle)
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