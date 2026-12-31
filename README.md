# Program description
A Python dashboard that shows the angle of a pendulum in real time. It is meant
to read data from an ESP32 at 100 Hz over serial. It currently uses a built-in
simulator; the serial connection has not been tested.

# Installation
Run these commands in the project folder (Windows):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

# Usage
Start the program with `python src/main.py`.

Calibration:
1. Click **Start Calibration** and keep the pendulum still for 2 seconds.
2. Click **Set Zero Offset**, then **Save Calibration**.
3. Click **Stop Calibration**.

Measuring and logging:
1. Click **Start Measuring** to see the pendulum, plots and statistics.
2. Click **Start Logging** to save the data to a CSV file.
3. Click **Stop Logging** and **Stop Measuring** when you are done.

The plots and statistics cover the last 1000 samples (about 10 seconds).

# Structure of the code
- `src/main.py`: starts the application
- `src/sensor_worker.py`: reads and checks sensor data in a separate process
- `src/processor.py`: manages modes, calibration and statistics
- `src/logger.py`: saves data to a CSV file
- `src/gui/main_window.py`: buttons, plots and screen updates
- `src/gui/pendulum_view.py`: draws the pendulum

Data flow: ESP32 or simulator -> SensorWorker -> queue -> MainWindow ->
DataProcessor and DataLogger -> screen and file

# Assumptions
- Message format: `$PEND,<timestamp_ms>,<raw_adc>,<status>*<checksum>`
- Checksum: XOR of all characters between `$` and `*`
- Angle conversion: 4096 ADC counts = 360 degrees
- Baud rate: 115200