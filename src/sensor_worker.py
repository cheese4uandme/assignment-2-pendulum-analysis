## this part simulates an ESP32 and checks the incoming data

import math
import random
import time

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
        angle = 45 * math.exp(-t / 20) * math.cos(2 * math.pi * 0.8 * t)
        raw = round(2048 + angle * 4096 / 360 + random.gauss(0, 2))
        yield build_packet(int(t * 1000), raw, 1)
        time.sleep(0.01)


if __name__ == "__main__":
    packets = simulate_packets()
    for i in range(5):
        line = next(packets)
        print(line, parse_packet(line))


