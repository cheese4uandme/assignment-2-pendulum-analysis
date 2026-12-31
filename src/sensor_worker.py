## this part simulates an ESP32 and checks the incoming data

import math
import random
import time
import multiprocessing as mp

## changes text into a number
def checksum(body):
    value = 0
    for char in body:
        value = value ^ ord(char)
    return value

## data sender: takes time, sensor value and stauts in one line and attches the checksum
def build_packet(timestamp_ms, raw_adc, status):
    body = f"PEND,{timestamp_ms},{raw_adc},{status}"
    return f"${body}*{checksum(body):02X}"

## data reciever: checks recieved data with checksum and handles error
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

## simulates the pendulum using mathmatics
def simulate_packets():
    start = time.time()
    while True:
        t = time.time() - start
        swing = t % 40
        angle = 45 * math.exp(-swing / 20) * math.cos(2 * math.pi * 0.8 * swing)
        raw = round(2048 + angle * 4096 / 360 + random.gauss(0, 2))
        yield build_packet(int(t * 1000), raw, 1)
        time.sleep(0.01)

##
def serial_lines(port, baudrate=115200):
    import serial
    with serial.Serial(port, baudrate, timeout=1) as link:
        while True:
            yield link.readline().decode("ascii", errors="ignore")
##
class SensorWorker(mp.Process):
    def __init__(self, data_queue, port=None):
        super().__init__()
        self.data_queue = data_queue
        self.port = port
        self.stop_event = mp.Event()

    def run(self):
        if self.port is None:
            lines = simulate_packets()
        else:
            lines = serial_lines(self.port)

        for line in lines:
            if self.stop_event.is_set():
                break
            packet = parse_packet(line)
            if packet is not None:
                self.data_queue.put(packet)


if __name__ == "__main__":
    data_queue = mp.Queue()
    worker = SensorWorker(data_queue)
    worker.start()
    for i in range(5):
        print(data_queue.get(timeout=5))
    worker.stop_event.set()
    worker.join()

