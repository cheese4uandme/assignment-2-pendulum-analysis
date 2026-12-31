import json
import math
from collections import deque
from enum import Enum
from pathlib import Path


class Mode(Enum):
    IDLE = 1
    CALIBRATING = 2
    MEASURING = 3


class PendulumState:
    def __init__(self):
        self.mode = Mode.IDLE

    def start(self, new_mode):
        if self.mode != Mode.IDLE:
            return False
        self.mode = new_mode
        return True

    def stop(self):
        self.mode = Mode.IDLE


COUNTS_PER_DEGREE = 4096 / 360


class DataProcessor:
    def __init__(self, calibration_file="calibration.json"):
        self.state = PendulumState()
        self.zero_offset = 2048
        self.times = deque(maxlen=1000)
        self.angles = deque(maxlen=1000)
        self.calibration_samples = deque(maxlen=200)
        self.calibration_file = Path(calibration_file)
        self.load_calibration()

    def to_angle(self, raw):
        return (raw - self.zero_offset) / COUNTS_PER_DEGREE

    def add_sample(self, timestamp_ms, raw):
        if self.state.mode == Mode.CALIBRATING:
            self.calibration_samples.append(raw)
        elif self.state.mode == Mode.MEASURING:
            self.times.append(timestamp_ms / 1000)
            self.angles.append(self.to_angle(raw))

    def set_zero(self):
        if len(self.calibration_samples) < 50:
            return False
        self.zero_offset = sum(self.calibration_samples) / len(self.calibration_samples)
        return True

    def save_calibration(self):
        data = {"zero_offset": self.zero_offset}
        self.calibration_file.write_text(json.dumps(data))

    def load_calibration(self):
        if self.calibration_file.exists():
            data = json.loads(self.calibration_file.read_text())
            self.zero_offset = data["zero_offset"]

    def statistics(self):
        if len(self.angles) == 0:
            return None
        squares = sum(angle ** 2 for angle in self.angles)
        return {
            "current": self.angles[-1],
            "max": max(self.angles),
            "min": min(self.angles),
            "rms": math.sqrt(squares / len(self.angles)),
        }


if __name__ == "__main__":
    processor = DataProcessor("test_calibration.json")
    processor.state.start(Mode.CALIBRATING)
    for i in range(100):
        processor.add_sample(i * 10, 2100)
    print(processor.set_zero())
    processor.save_calibration()
    print(DataProcessor("test_calibration.json").zero_offset)
    processor.calibration_file.unlink()