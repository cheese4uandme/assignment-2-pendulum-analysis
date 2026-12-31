from enum import Enum
import math
from collections import deque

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
    def __init__(self):
        self.state = PendulumState()
        self.zero_offset = 2048
        self.times = deque(maxlen=1000)
        self.angles = deque(maxlen=1000)

    def to_angle(self, raw):
        return (raw - self.zero_offset) / COUNTS_PER_DEGREE

    def add_sample(self, timestamp_ms, raw):
        if self.state.mode == Mode.MEASURING:
            self.times.append(timestamp_ms / 1000)
            self.angles.append(self.to_angle(raw))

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
    processor = DataProcessor()
    processor.state.start(Mode.MEASURING)
    processor.add_sample(0, 2048)
    processor.add_sample(10, 2560)
    processor.add_sample(20, 1536)
    print(processor.statistics())
