# System Architecture & Hardware-to-Software Digital Twin Mapping

## 1. Design Goal
Build a **temperature-controlled BLDC cooling fan speed controller** completely in software as a zero-hardware-cost digital twin:
- **Temperature Increases** -> PWM duty cycle increases -> BLDC fan spins faster -> stronger forced-air cooling.
- **Temperature Decreases** -> PWM duty cycle reduces -> BLDC fan slows down -> lower power draw and lower acoustic noise.
- **Critical Thermal Threshold (`>= 80 °C`)** -> `100% MAX COOLING` override latches until temperature cools safely below hysteresis (`78.5 °C`).

---

## 2. Physical Hardware vs. Software Modules

| Hardware Subsystem | Software Implementation | Modeled Equations / Logic |
|---|---|---|
| **NTC Thermistor + 12-bit MCU ADC** | `VirtualTemperatureSensor` in `simulation/integrated_simulation.py` | 12-bit ADC quantization, Gaussian sensor noise ($\sigma = 0.15\text{ °C}$), EMA digital filter ($\alpha = 0.35$) |
| **Thermal Enclosure / Heat Load** | `VirtualTemperatureSensor.update_temperature()` | $\frac{dT}{dt} = Q_{\text{in}} - \left(k_{\text{passive}} + k_{\text{forced}} \frac{\text{RPM}}{\text{RPM}_{\max}}\right)(T - T_{\text{amb}})$ |
| **MCU Control Firmware (ESP32 / STM32)** | `TemperatureController` in `simulation/integrated_simulation.py` | Adaptive PWM curve (`15%–100%` across `30–75 °C` with hysteresis) & Closed-Loop PID with anti-windup |
| **ESC + 24V BLDC Cooling Fan** | `BLDCMotor` in `simulation/bldc_motor.py` | $V_{\text{eff}} = \frac{D}{100} V_{\text{bus}}$, $E_b = K_e \omega$, $I = \frac{V_{\text{eff}} - E_b}{R}$, $T_e = K_t I$, fan drag $T_{\text{aero}} = k \omega^2$ |
| **Hardware Deployment Firmware** | `documentation/bldc_fan_controller.ino` | 25 kHz LEDC PWM + Steinhart-Hart NTC sensing for future ESP32 hardware build |
