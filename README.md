# program description
This program is made to build a Python dashboard which can read pendulum angle data, it should run without issue and visualise the results. The data should be read from an ESP32 at 100Hz over serial.

# Installation
use this in the project folder to install the requirements.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

# usage
Start the program with the command "python src/main.py"

work order:
- Calibration: hold the pendulum still and set the zero offset.
- Measure: watch the pendulum, plots and statistics.
- Log: save the measurement to a file.

# structure of the code

sensor and sensor processing
- `src/main.py`:               Starts the application
- `src/sensor_worker.py`:      Reads and checks sensor data in a separate process 
- `src/processor.py`:          Manages modes, calibration and statistics 
- `src/logger.py`:             Saves data to file

visualisation and plotting 
- `src/gui/main_window.py`:    Buttons and plots 
- `src/gui/pendulum_view.py`:  Draws the pendulum 

order of data flow: ESP32 or simulated data -> sensor worker -> queue -> data processor -> GUI and logger

# plan to make code
- Set up the project: folders, virtual environment, libraries, README and GitHub.
- Parser and fake ESP32: checksum, build, read and simulate messages. 
- SensorWorker: run the data reading in its own process and send values through a queue. 
- PendulumState / DataProcessor: handle the modes, convert values to angles and calculate statistics.
- DataLogger: save the measurements to a file.
- PendulumWidget: draw the moving pendulum.
- MainWindow and main.py: build the window with plots and buttons.
- Calibration: set and save the zero point, and lock buttons per mode.
- Test with a real ESP32: once you have one.
- Finish and submit: complete the README and zip the project.