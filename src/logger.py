import csv


class DataLogger:
    def __init__(self):
        self.file = None

    def start(self, filename):
        self.file = open(filename, "w", newline="")
        self.writer = csv.writer(self.file)
        self.writer.writerow(["timestamp_ms", "raw_adc", "angle_deg", "status"])

    def log(self, timestamp_ms, raw, angle, status):
        if self.file is not None:
            self.writer.writerow([timestamp_ms, raw, round(angle, 3), status])

    def stop(self):
        if self.file is not None:
            self.file.close()
            self.file = None


if __name__ == "__main__":
    logger = DataLogger()
    logger.start("test.csv")
    logger.log(0, 2048, 0.0, 1)
    logger.log(10, 2560, 45.0, 1)
    logger.stop()
    logger.log(20, 1536, -45.0, 1)
    print("Done")