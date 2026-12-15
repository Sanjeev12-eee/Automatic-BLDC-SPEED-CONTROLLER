# System Architecture – Automatic Temperature-Based BLDC Motor Speed Controller

## 1. Introduction
This document describes the architecture of the Automatic Temperature-Based BLDC Motor Speed Controller. The project aims to develop an automated cooling system that adjusts a 24V Brushless DC (BLDC) fan according to surrounding temperature. An ESP32 microcontroller acts as the main control unit.

## 2. System Overview
The system includes a temperature sensor, ESP32, compatible BLDC motor driver, 24V BLDC fan, RPM sensor, OLED display, and suitable power supplies. These components measure temperature, control fan speed, monitor rotational speed, and display operating information.

## 3. Working Principle
The temperature sensor measures surrounding air temperature and sends readings to the ESP32. The ESP32 processes the readings and uses a predefined control algorithm to calculate the target motor speed. It sends a compatible speed command to the BLDC driver, which controls the fan.

An RPM sensor measures actual fan speed and sends feedback to the ESP32. The controller compares measured RPM with target RPM and can adjust its command when necessary. The OLED displays surrounding temperature, target RPM, and actual RPM. This process repeats while the system operates.

## 4. System Architecture Sections
The architecture has four main sections:

- **Input Section:** The temperature sensor measures surrounding temperature.
- **Processing Section:** The ESP32 processes readings and calculates target RPM.
- **Output Section:** The BLDC driver controls the fan according to the ESP32 command.
- **Monitoring Section:** The RPM sensor measures actual speed, while the OLED displays system information.

## 5. Safety and Reliability
The prototype will use a compatible motor driver and properly rated low-voltage power supplies. The design will include operating limits and a safe response to invalid sensor readings or detected faults. Rotating parts must be guarded, and hardware assembly should be supervised.

## 6. Future Improvements
Possible improvements include Wi-Fi remote monitoring, temperature and RPM data logging, a graphical dashboard, fault alerts, and improved closed-loop speed control.

## 7. Project Status
The project is currently in the planning and architecture stage. Component selection, circuit design, firmware development, simulation, and prototype testing will be completed in later phases.
