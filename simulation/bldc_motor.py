import math


class BLDCMotor:
    """Software digital twin of a 24V BLDC cooling fan motor with ESC PWM input.

    Models electromechanical back-EMF, armature current, electromagnetic torque,
    viscous friction, and quadratic aerodynamic fan load torque (fan affinity laws).
    """

    def __init__(
        self,
        supply_voltage: float = 24.0,
        resistance: float = 2.0,
        ke: float = 0.05,
        kt: float = 0.05,
        inertia: float = 0.0005,
        friction: float = 0.0001,
        aero_load_coeff: float = 1.5e-6,
        max_rpm: float = 3600.0,
    ):
        # Electrical & mechanical parameters (24V BLDC cooling fan)
        self.supply_voltage = supply_voltage
        self.voltage = 0.0  # Applied effective voltage (PWM duty * supply_voltage)
        self.pwm_duty = 0.0  # Duty cycle in range [0.0, 100.0] (%)
        self.resistance = resistance
        self.Ke = ke
        self.Kt = kt
        self.inertia = inertia
        self.friction = friction
        self.aero_load_coeff = aero_load_coeff
        self.max_rpm = max_rpm

        # Dynamic state
        self.speed = 0.0  # RPM
        self.current = 0.0  # A
        self.torque = 0.0  # Nm
        self.back_emf = 0.0  # V

    def set_pwm(self, duty_percent: float) -> float:
        """Set ESC PWM duty cycle (0-100%) and update effective motor bus voltage."""
        self.pwm_duty = max(0.0, min(100.0, float(duty_percent)))
        self.voltage = self.supply_voltage * (self.pwm_duty / 100.0)
        return self.voltage

    def calculate_motor(self, load_torque: float = 0.0, dt: float = 0.01) -> dict:
        """Advance BLDC fan physics by one time step `dt` (seconds)."""
        omega = self.speed * (2.0 * math.pi / 60.0)
        self.back_emf = self.Ke * omega

        # Effective drive current (ESC unidirectional PWM supply model)
        raw_current = (self.voltage - self.back_emf) / self.resistance
        self.current = max(0.0, raw_current)

        # Electromagnetic torque
        self.torque = self.Kt * self.current

        # Fan aerodynamic drag follows quadratic affinity law: T_aero = k * omega^2
        aero_torque = self.aero_load_coeff * (omega ** 2)
        total_drag = self.friction * omega + aero_torque + load_torque

        net_torque = self.torque - total_drag
        acceleration = net_torque / self.inertia

        omega = max(0.0, omega + acceleration * dt)
        self.speed = min(self.max_rpm, omega * 60.0 / (2.0 * math.pi))

        # Derived telemetry useful for hardware benchmarking
        electrical_power = self.voltage * self.current
        mechanical_power = self.torque * omega
        # Approximate airflow (CFM) proportional to RPM (Affinity Law 1: Q ~ N)
        airflow_cfm = (self.speed / self.max_rpm) * 65.0
        # Approximate acoustic noise in dBA (quiet ~18 dBA idle up to ~45 dBA max)
        noise_dba = 18.0 + 27.0 * ((self.speed / self.max_rpm) ** 1.4) if self.speed > 10.0 else 0.0

        return {
            "speed": round(self.speed, 2),
            "pwm_duty": round(self.pwm_duty, 1),
            "voltage": round(self.voltage, 2),
            "current": round(self.current, 2),
            "torque": round(self.torque, 4),
            "back_emf": round(self.back_emf, 2),
            "power_w": round(electrical_power, 2),
            "mech_power_w": round(mechanical_power, 2),
            "airflow_cfm": round(airflow_cfm, 2),
            "noise_dba": round(noise_dba, 1),
        }


if __name__ == "__main__":
    motor = BLDCMotor()
    motor.set_pwm(75.0)

    print("BLDC COOLING FAN MOTOR SIMULATION (75% PWM)")
    print("-" * 68)
    for step in range(1, 21):
        result = motor.calculate_motor(dt=0.05)
        print(
            f"Step {step:02d} | "
            f"Speed: {result['speed']:7.2f} RPM | "
            f"Current: {result['current']:5.2f} A | "
            f"Power: {result['power_w']:5.2f} W | "
            f"Airflow: {result['airflow_cfm']:5.2f} CFM"
        )
