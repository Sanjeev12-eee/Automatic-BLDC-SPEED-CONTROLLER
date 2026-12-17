/*
 * Hardware Reference Firmware: Temperature-Controlled BLDC Cooling Fan
 * Target MCU: ESP32 / Arduino (12-bit ADC + 25 kHz PWM ESC Drive)
 *
 * Mirrors the exact control law verified in the Python Digital Twin:
 *   - Temperature INCREASES -> PWM Duty & Fan RPM INCREASE
 *   - Temperature DECREASES -> PWM Duty & Fan RPM REDUCE
 *   - T >= T_CRITICAL       -> 100% MAX COOLING override + alarm LED
 */

#include <Arduino.h>
#include <math.h>

constexpr int PIN_NTC_ADC   = 34;   // 12-bit ADC input (0..4095)
constexpr int PIN_ESC_PWM   = 25;   // PWM signal to BLDC ESC / MOSFET driver
constexpr int PIN_ALARM_LED = 2;    // Over-temperature indicator LED

constexpr int PWM_CHANNEL   = 0;
constexpr int PWM_FREQ_HZ   = 25000; // 25 kHz standard fan PWM
constexpr int PWM_RES_BITS  = 8;     // 0..255 duty steps

// Control thresholds matching simulation/temperature_controller.py
constexpr float T_MIN_C       = 30.0f;
constexpr float T_MAX_C       = 75.0f;
constexpr float T_CRITICAL_C  = 80.0f;
constexpr float MIN_PWM_PCT   = 15.0f;
constexpr float MAX_PWM_PCT   = 100.0f;
constexpr float EMA_ALPHA     = 0.35f;

float filteredTempC = 25.0f;

float readFilteredTemperatureC() {
    int adcRaw = analogRead(PIN_NTC_ADC);
    // Simplified Steinhart-Hart / Beta NTC conversion (10k NTC, B=3950, 10k divider)
    float ratio = (4095.0f / max(1, adcRaw)) - 1.0f;
    float rNtc = 10000.0f * ratio;
    float tempK = 1.0f / ((1.0f / 298.15f) + (1.0f / 3950.0f) * logf(rNtc / 10000.0f));
    float tempC = tempK - 273.15f;

    filteredTempC = EMA_ALPHA * tempC + (1.0f - EMA_ALPHA) * filteredTempC;
    return filteredTempC;
}

float computeFanPwmPercent(float tempC) {
    if (tempC >= T_CRITICAL_C || tempC >= T_MAX_C) {
        return MAX_PWM_PCT;
    }
    if (tempC <= T_MIN_C) {
        return MIN_PWM_PCT;
    }
    float ratio = (tempC - T_MIN_C) / (T_MAX_C - T_MIN_C);
    return MIN_PWM_PCT + ratio * (MAX_PWM_PCT - MIN_PWM_PCT);
}

void setup() {
    Serial.begin(115200);
    pinMode(PIN_ALARM_LED, OUTPUT);
    ledcSetup(PWM_CHANNEL, PWM_FREQ_HZ, PWM_RES_BITS);
    ledcAttachPin(PIN_ESC_PWM, PWM_CHANNEL);
}

void loop() {
    float tempC = readFilteredTemperatureC();
    float pwmPct = computeFanPwmPercent(tempC);
    int dutyCounts = static_cast<int>((pwmPct / 100.0f) * 255.0f);

    ledcWrite(PWM_CHANNEL, dutyCounts);
    digitalWrite(PIN_ALARM_LED, tempC >= T_CRITICAL_C ? HIGH : LOW);

    Serial.printf("Temp: %.2f C | Fan PWM: %.1f%% | Alarm: %s\n",
                  tempC, pwmPct, tempC >= T_CRITICAL_C ? "MAX_COOLING" : "OK");
    delay(100);
}
