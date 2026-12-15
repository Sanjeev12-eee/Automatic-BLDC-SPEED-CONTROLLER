# Project Overview – Automatic Temperature-Based BLDC Motor Speed Controller

## 1. Introduction

The Automatic Temperature-Based BLDC Motor Speed Controller is an embedded systems project designed to automatically regulate the speed of a 24V Brushless DC (BLDC) cooling fan according to surrounding temperature. The project uses an ESP32 microcontroller to process temperature readings and control the motor through a compatible BLDC driver.

The system also incorporates RPM feedback and an OLED display to monitor its operation.

## 2. Problem Statement

Conventional cooling fans often require users to adjust their speed manually or operate at a fixed speed. This can result in unnecessary energy consumption and limited temperature-based control.

This project aims to develop an automatic solution that adjusts fan speed according to surrounding temperature, reducing the need for manual intervention.

## 3. Project Objectives

- Develop an automatic temperature-based fan speed controller.
- Use an ESP32 microcontroller for processing and control.
- Monitor surrounding temperature continuously.
- Control a 24V BLDC fan using a compatible motor driver.
- Measure actual motor RPM using a feedback sensor.
- Display temperature and motor speed on an OLED screen.
- Implement reliable and safe operating conditions.

## 4. Proposed System

The proposed system consists of a temperature sensor, ESP32, BLDC motor driver, 24V BLDC fan, RPM sensor and OLED display.

The temperature sensor measures surrounding temperature and sends readings to the ESP32. Based on the measured temperature, the controller calculates the required target RPM and sends a compatible speed command to the motor driver.

The RPM sensor measures actual motor speed and provides feedback to the controller. The OLED display presents temperature, target RPM and actual RPM.

## 5. Technologies Used

- **Microcontroller:** ESP32
- **Programming Language:** Embedded C/C++
- **Motor Technology:** Brushless DC Motor
- **Temperature Monitoring:** Temperature Sensor
- **Speed Monitoring:** RPM Sensor
- **Display Technology:** OLED
- **Motor Control:** Compatible BLDC Driver

## 6. Expected Outcomes

The expected outcome is a working prototype capable of automatically adjusting BLDC fan speed according to surrounding temperature. It will also provide real-time temperature and RPM information through an OLED display.

## 7. Future Scope

- Wi-Fi-based remote monitoring.
- Real-time temperature and RPM data logging.
- Web-based monitoring dashboard.
- Improved closed-loop motor speed control.
- Additional fault detection and alerts.

## 8. Project Development Status

**Current Phase:** Planning and System Architecture.

The project will progress through component selection, circuit design, algorithm development, firmware programming, simulation and prototype testing.

---

**Project Name:** Automatic Temperature-Based BLDC Motor Speed Controller  
**Controller:** ESP32  
**Motor:** 24V BLDC  
**Monitoring:** Temperature and RPM  
**Display:** OLED
