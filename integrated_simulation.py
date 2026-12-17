from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

try:
    from simulation.bldc_motor import BLDCMotor
except ImportError:
    from bldc_motor import BLDCMotor


class VirtualTemperatureSensor:
    """Digital twin of a thermal system + virtual NTC/digital temperature sensor.

    Models heat generation, passive ambient convection, active forced-air cooling
    from the BLDC fan speed, 12-bit ADC quantization, Gaussian sensor noise,
    and an exponential moving average (EMA) firmware filter.
    """

    def __init__(
        self,
        initial_temperature: float = 25.0,
        ambient_temperature: float = 25.0,
        passive_cooling_rate: float = 0.02,
        forced_cooling_rate: float = 0.14,
        max_fan_rpm: float = 3600.0,
        noise_std: float = 0.15,
        adc_bits: int = 12,
        ema_alpha: float = 0.35,
        seed: int | None = None,
    ):
        self.temperature = float(initial_temperature)
        self.ambient_temperature = float(ambient_temperature)
        self.passive_cooling_rate = float(passive_cooling_rate)
        self.forced_cooling_rate = float(forced_cooling_rate)
        self.max_fan_rpm = float(max_fan_rpm)
        self.noise_std = float(noise_std)
        self.adc_bits = int(adc_bits)
        self.ema_alpha = float(ema_alpha)
        self._rng = np.random.default_rng(seed)
        self._filtered_temp = float(initial_temperature)

    def _quantize_adc(self, temp_c: float, min_c: float = -10.0, max_c: float = 125.0) -> float:
        """Simulate MCU ADC quantization across the sensor measurement range."""
        levels = (2 ** self.adc_bits) - 1
        clamped = max(min_c, min(max_c, temp_c))
        normalized = (clamped - min_c) / (max_c - min_c)
        adc_code = round(normalized * levels)
        return min_c + (adc_code / levels) * (max_c - min_c)

    def read_temperature(self, filtered: bool = True) -> float:
        """Read sensor value with Gaussian noise, ADC quantization, and optional EMA filter."""
        noise = float(self._rng.normal(0.0, self.noise_std)) if self.noise_std > 0 else 0.0
        raw_sample = self._quantize_adc(self.temperature + noise)
        self._filtered_temp = (
            self.ema_alpha * raw_sample + (1.0 - self.ema_alpha) * self._filtered_temp
        )
        return round(self._filtered_temp if filtered else raw_sample, 2)

    def update_temperature(
        self,
        heat_input: float,
        fan_rpm: float = 0.0,
        dt: float = 0.1,
        filtered: bool = True,
    ) -> float:
        """Update thermal plant physics for step `dt` (seconds) and return sensor reading."""
        fan_ratio = max(0.0, min(1.0, fan_rpm / self.max_fan_rpm))
        effective_cooling = self.passive_cooling_rate + self.forced_cooling_rate * fan_ratio

        heat_lost = effective_cooling * (self.temperature - self.ambient_temperature)
        self.temperature += (heat_input - heat_lost) * dt
        self.temperature = max(self.ambient_temperature - 5.0, self.temperature)

        return self.read_temperature(filtered=filtered)


class TemperatureController:
    """Firmware-equivalent BLDC cooling fan controller.

    Control principle (direct thermal-to-speed mapping):
    - Temperature INCREASES -> PWM duty cycle & fan speed INCREASE for stronger cooling.
    - Temperature DECREASES -> PWM duty cycle & fan speed REDUCE to save power & noise.
    - Critical over-temperature -> 100% MAX COOLING override + thermal alarm flag.
    """

    def __init__(
        self,
        mode: str = "curve",
        t_min: float = 30.0,
        t_max: float = 75.0,
        critical_temp: float = 80.0,
        min_pwm: float = 15.0,
        max_pwm: float = 100.0,
        max_rpm: float = 3200.0,
        hysteresis: float = 1.5,
        target_temp: float = 45.0,
        kp: float = 4.5,
        ki: float = 0.6,
        kd: float = 1.2,
    ):
        if mode not in ("curve", "pid"):
            raise ValueError("mode must be 'curve' or 'pid'")

        self.mode = mode
        self.t_min = float(t_min)
        self.t_max = float(t_max)
        self.critical_temp = float(critical_temp)
        self.min_pwm = float(min_pwm)
        self.max_pwm = float(max_pwm)
        self.max_rpm = float(max_rpm)
        self.hysteresis = float(hysteresis)

        self.target_temp = float(target_temp)
        self.kp = float(kp)
        self.ki = float(ki)
        self.kd = float(kd)
        self._integral = 0.0
        self._prev_error = 0.0
        self._last_pwm = self.min_pwm
        self._critical_latched = False

    def reset(self) -> None:
        """Reset PID integrator and controller state."""
        self._integral = 0.0
        self._prev_error = 0.0
        self._last_pwm = self.min_pwm
        self._critical_latched = False

    def _compute_curve_pwm(self, temperature: float) -> float:
        if temperature <= self.t_min:
            if self._last_pwm > self.min_pwm and temperature > (self.t_min - self.hysteresis):
                ratio = max(0.0, (temperature - (self.t_min - self.hysteresis)) / (self.t_max - self.t_min))
                return self.min_pwm + ratio * (self.max_pwm - self.min_pwm)
            return self.min_pwm

        if temperature >= self.t_max:
            return self.max_pwm

        ratio = (temperature - self.t_min) / (self.t_max - self.t_min)
        return self.min_pwm + ratio * (self.max_pwm - self.min_pwm)

    def _compute_pid_pwm(self, temperature: float, dt: float) -> float:
        error = temperature - self.target_temp
        derivative = (error - self._prev_error) / dt if dt > 0 else 0.0

        candidate_integral = self._integral + error * dt
        raw_output = (
            self.min_pwm
            + self.kp * error
            + self.ki * candidate_integral
            + self.kd * derivative
        )

        if self.min_pwm <= raw_output <= self.max_pwm:
            self._integral = candidate_integral
        elif raw_output > self.max_pwm and error < 0:
            self._integral = candidate_integral
        elif raw_output < self.min_pwm and error > 0:
            self._integral = candidate_integral

        pwm = self.min_pwm + self.kp * error + self.ki * self._integral + self.kd * derivative
        self._prev_error = error
        return max(self.min_pwm, min(self.max_pwm, pwm))

    def _classify_status(self, pwm_duty: float) -> tuple[str, bool]:
        if self._critical_latched:
            return "CRITICAL - MAX COOLING (100% PWM)", True
        if pwm_duty >= 75.0:
            return "HIGH COOLING", False
        if pwm_duty > self.min_pwm + 5.0:
            return "ACTIVE COOLING", False
        return "IDLE - LOW SPEED", False

    def calculate_speed(self, temperature: float, dt: float = 0.1) -> dict:
        """Compute PWM duty cycle (%), target RPM, and cooling status for a temperature."""
        if temperature >= self.critical_temp:
            self._critical_latched = True
        elif self._critical_latched and temperature <= (self.critical_temp - self.hysteresis):
            self._critical_latched = False

        if self._critical_latched:
            pwm_duty = self.max_pwm
        elif self.mode == "pid":
            pwm_duty = self._compute_pid_pwm(temperature, dt)
        else:
            pwm_duty = self._compute_curve_pwm(temperature)

        pwm_duty = max(0.0, min(100.0, pwm_duty))
        self._last_pwm = pwm_duty

        status, thermal_alarm = self._classify_status(pwm_duty)
        target_rpm = (pwm_duty / 100.0) * self.max_rpm

        return {
            "pwm_duty": round(pwm_duty, 1),
            "speed_command": round(target_rpm, 1),
            "status": status,
            "thermal_alarm": thermal_alarm,
        }


def default_heat_profile(time_s: float) -> float:
    """Realistic thermal duty cycle: warm-up -> heavy load -> thermal spike -> cool-down."""
    if time_s < 15.0:
        return 0.6
    if time_s < 40.0:
        return 4.8
    if time_s < 55.0:
        return 7.5
    return 0.5


def run_closed_loop_simulation(
    duration_s: float = 90.0,
    dt: float = 0.1,
    mode: str = "curve",
    heat_profile: Callable[[float], float] | None = None,
    ambient_temp: float = 25.0,
    t_min: float = 30.0,
    t_max: float = 75.0,
    critical_temp: float = 80.0,
    min_pwm: float = 15.0,
    target_temp: float = 45.0,
    kp: float = 4.5,
    ki: float = 0.6,
    kd: float = 1.2,
    fan_enabled: bool = True,
    seed: int | None = 42,
) -> pd.DataFrame:
    """Run a closed-loop thermal + BLDC fan digital twin simulation."""
    motor = BLDCMotor()
    controller = TemperatureController(
        mode=mode,
        t_min=t_min,
        t_max=t_max,
        critical_temp=critical_temp,
        min_pwm=min_pwm,
        target_temp=target_temp,
        kp=kp,
        ki=ki,
        kd=kd,
    )
    sensor = VirtualTemperatureSensor(
        initial_temperature=ambient_temp,
        ambient_temperature=ambient_temp,
        seed=seed,
    )

    profile_fn = heat_profile or default_heat_profile
    steps = int(round(duration_s / dt))
    records: list[dict] = []

    for step in range(steps):
        time_s = round(step * dt, 3)
        heat_in = float(profile_fn(time_s))

        measured_temp = sensor.update_temperature(
            heat_input=heat_in,
            fan_rpm=motor.speed if fan_enabled else 0.0,
            dt=dt,
        )

        if fan_enabled:
            control = controller.calculate_speed(measured_temp, dt=dt)
            pwm_duty = control["pwm_duty"]
            target_rpm = control["speed_command"]
            status = control["status"]
            thermal_alarm = control["thermal_alarm"]
        else:
            pwm_duty = 0.0
            target_rpm = 0.0
            status = "FAN DISABLED (BASELINE)"
            thermal_alarm = measured_temp >= critical_temp

        motor.set_pwm(pwm_duty)
        substeps = max(1, int(round(dt / 0.01)))
        sub_dt = dt / substeps
        motor_state = {}
        for _ in range(substeps):
            motor_state = motor.calculate_motor(dt=sub_dt)

        records.append(
            {
                "time_s": time_s,
                "heat_input": round(heat_in, 2),
                "true_temp_c": round(sensor.temperature, 2),
                "measured_temp_c": measured_temp,
                "pwm_duty_pct": pwm_duty,
                "target_rpm": target_rpm,
                "actual_rpm": motor_state["speed"],
                "voltage_v": motor_state["voltage"],
                "current_a": motor_state["current"],
                "torque_nm": motor_state["torque"],
                "back_emf_v": motor_state["back_emf"],
                "power_w": motor_state["power_w"],
                "airflow_cfm": motor_state["airflow_cfm"],
                "noise_dba": motor_state["noise_dba"],
                "status": status,
                "thermal_alarm": thermal_alarm,
            }
        )

    return pd.DataFrame(records)


def verify_control_behavior() -> None:
    """Self-verification checks for temperature-to-speed cooling fan behavior."""
    ctrl = TemperatureController(mode="curve", t_min=30.0, t_max=75.0, critical_temp=80.0, min_pwm=15.0)
    low = ctrl.calculate_speed(25.0)
    mid = ctrl.calculate_speed(50.0)
    high = ctrl.calculate_speed(70.0)
    crit = ctrl.calculate_speed(85.0)
    cooled = ctrl.calculate_speed(40.0)

    assert low["pwm_duty"] < mid["pwm_duty"] < high["pwm_duty"] <= crit["pwm_duty"]
    assert low["speed_command"] < mid["speed_command"] < high["speed_command"] <= crit["speed_command"]
    assert crit["pwm_duty"] == 100.0 and crit["thermal_alarm"] is True
    assert cooled["thermal_alarm"] is False and cooled["pwm_duty"] < high["pwm_duty"]

    df_fan = run_closed_loop_simulation(duration_s=90.0, dt=0.1, mode="curve", seed=42)
    df_nofan = run_closed_loop_simulation(duration_s=90.0, dt=0.1, fan_enabled=False, seed=42)
    assert df_fan["measured_temp_c"].max() < df_nofan["measured_temp_c"].max()

    early_rpm = df_fan.loc[df_fan["time_s"] <= 10.0, "actual_rpm"].mean()
    peak_rpm = df_fan.loc[(df_fan["time_s"] >= 40.0) & (df_fan["time_s"] <= 55.0), "actual_rpm"].mean()
    end_rpm = df_fan.loc[df_fan["time_s"] >= 80.0, "actual_rpm"].mean()
    assert peak_rpm > early_rpm and end_rpm < peak_rpm
    print("Self-verification checks PASSED (curve ramp, critical hysteresis, closed-loop cooling).")


def main() -> None:
    verify_control_behavior()
    df = run_closed_loop_simulation(duration_s=90.0, dt=0.1, mode="curve")

    print("\nINTEGRATED BLDC COOLING FAN DIGITAL TWIN")
    print("-" * 92)
    sample = df.iloc[::25]
    for _, row in sample.iterrows():
        print(
            f"t={row['time_s']:5.1f}s | "
            f"Heat={row['heat_input']:4.1f} | "
            f"Temp={row['measured_temp_c']:5.2f}°C | "
            f"PWM={row['pwm_duty_pct']:5.1f}% | "
            f"RPM={row['actual_rpm']:7.1f} | "
            f"Current={row['current_a']:4.2f}A | "
            f"{row['status']}"
        )

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "simulation_telemetry.csv"
    df.to_csv(csv_path, index=False)
    print(f"\nSaved telemetry CSV to: {csv_path}")


if __name__ == "__main__":
    main()
