# Automatic BLDC Speed Controller

## Project Overview

The Automatic Temperature-Based BLDC Motor Speed Controller is an engineering project designed to automatically regulate the speed of a 24V Brushless DC (BLDC) motor according to surrounding temperature.

An ESP32 microcontroller acts as the main control unit. The system uses temperature-based control logic to adjust motor speed and provide automated cooling.

## Project Documentation

The following documents describe the planning and design of this project:

1. [Project Overview](documentation/01_Project_Overview.md)
2. [System Requirements](documentation/02_system_requirements.md)
3. [System Architecture](system_architecture.md)

## Key Features

- Automatic temperature-based motor speed control.
- BLDC motor mathematical simulation.
- Motor speed, current, torque and back-EMF analysis.
- Closed-loop thermal response analysis.
- Simulation telemetry data collection.
- ESP32 firmware source code.

## Software Technologies

- Python
- NumPy
- Matplotlib
- ESP32 / Arduino IDE
- C++

## Simulation Results

The software simulation generates the following outputs:

- BLDC motor step response.
- Closed-loop thermal response.
- Temperature versus fan speed curve.
- Motor simulation telemetry in CSV format.

## Project Structure

```text
Automatic-BLDC-SPEED-CONTROLLER/
│
├── documentation/
├── results/
├── simulation/
├── firmware/
│   └── bldc_fan_controller.ino
│
├── README.md
├── requirements.txt
├── LICENSE
└── .gitignore
```

*Note: The folder structure above represents the intended organization.*

## Project Status

**Current Status: Software Simulation Completed**

Completed:
- Project planning and system architecture.
- BLDC motor software simulation.
- Temperature-based speed control simulation.
- Performance analysis and graph generation.
- ESP32 firmware source code development.
- GitHub source code and documentation upload.

Pending:
- Physical component procurement.
- Hardware circuit assembly.
- ESP32 and motor integration.
- Hardware testing and validation.
- Prototype development.

## Future Improvements

- Hardware implementation using ESP32.
- Real-time temperature monitoring.
- Physical BLDC motor speed control.
- Hardware performance testing.

## License

This project is licensed under the MIT License.

