import math
import multiprocessing as mp
import random
import time


def checksum(body):
    value = 0
    for char in body:
        value = value ^ ord(char)
    return value


def build_packet(timestamp_ms, raw_adc, status):
    body = f"PEND,{timestamp_ms},{raw_adc},{status}"
    return f"${body}*{checksum(body):02X}"


def parse_packet(line):
    try:
        body, received = line.strip()[1:].split("*")
        header, timestamp, raw, status = body.split(",")
        if not line.startswith("$") or header != "PEND":
            return None
        if int(received, 16) != checksum(body):
            return None
        return int(timestamp), int(raw), int(status)
    except ValueError:
        return None


def simulate_packets(rest_event):
    start = time.time()
    swing_start = start
    while True:
        now = time.time()
        if rest_event.is_set() or now - swing_start > 40:
            swing_start = now
        swing = now - swing_start
        if rest_event.is_set():
            angle = 0
        else:
            angle = 45 * math.exp(-swing / 20) * math.cos(2 * math.pi * 0.8 * swing)
        raw = round(2100 + angle * 4096 / 360 + random.gauss(0, 2))
        yield build_packet(int((now - start) * 1000), raw, 1)
        time.sleep(0.01)


def serial_lines(port, baudrate=115200):
    import serial
    with serial.Serial(port, baudrate, timeout=1) as link:
        while True:
            yield link.readline().decode("ascii", errors="ignore")


class SensorWorker(mp.Process):
    def __init__(self, data_queue, port=None):
        super().__init__()
        self.data_queue = data_queue
        self.port = port
        self.stop_event = mp.Event()
        self.rest_event = mp.Event()  # simulator only: hold the pendulum still

    def run(self):
        if self.port is None:
            lines = simulate_packets(self.rest_event)
        else:
            lines = serial_lines(self.port)

        for line in lines:
            if self.stop_event.is_set():
                break
            packet = parse_packet(line)
            if packet is not None:
                self.data_queue.put(packet)