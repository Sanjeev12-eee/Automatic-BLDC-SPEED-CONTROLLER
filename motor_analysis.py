from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from simulation.bldc_motor import BLDCMotor
    from simulation.integrated_simulation import (
        TemperatureController,
        run_closed_loop_simulation,
    )
except ImportError:
    from bldc_motor import BLDCMotor
    from integrated_simulation import TemperatureController, run_closed_loop_simulation


def generate_analysis_plots(graphs_dir: Path | None = None) -> list[Path]:
    """Generate publication-ready plots into results/graphs/ for GitHub README and LinkedIn."""
    out_dir = graphs_dir or (Path(__file__).resolve().parent.parent / "results" / "graphs")
    out_dir.mkdir(parents=True, exist_ok=True)
    generated_files: list[Path] = []

    plt.rcParams.update(
        {
            "figure.facecolor": "#0f172a",
            "axes.facecolor": "#1e293b",
            "axes.edgecolor": "#475569",
            "axes.labelcolor": "#e2e8f0",
            "text.color": "#f8fafc",
            "xtick.color": "#cbd5e1",
            "ytick.color": "#cbd5e1",
            "grid.color": "#334155",
            "grid.alpha": 0.6,
            "font.size": 10,
        }
    )

    # 1. Closed-loop Thermal Response vs Fan-Off Baseline
    df_curve = run_closed_loop_simulation(duration_s=90.0, dt=0.1, mode="curve", seed=42)
    df_pid = run_closed_loop_simulation(duration_s=90.0, dt=0.1, mode="pid", seed=42)
    df_nofan = run_closed_loop_simulation(duration_s=90.0, dt=0.1, fan_enabled=False, seed=42)

    fig, axes = plt.subplots(3, 1, figsize=(11, 10), sharex=True)

    axes[0].plot(df_nofan["time_s"], df_nofan["measured_temp_c"], "--", color="#f87171", linewidth=1.8, label="No Fan (Passive Only)")
    axes[0].plot(df_curve["time_s"], df_curve["measured_temp_c"], color="#38bdf8", linewidth=2.2, label="Adaptive Curve Control")
    axes[0].plot(df_pid["time_s"], df_pid["measured_temp_c"], color="#34d399", linewidth=2.0, label="Closed-Loop PID (Target 45°C)")
    axes[0].axhline(80.0, color="#ef4444", linestyle=":", linewidth=1.3, label="Critical Threshold (80°C)")
    axes[0].set_ylabel("Temperature (°C)")
    axes[0].set_title("Closed-Loop BLDC Cooling Fan Digital Twin: Thermal & Speed Response", fontweight="bold", pad=10)
    axes[0].grid(True)
    axes[0].legend(loc="upper left", facecolor="#0f172a", edgecolor="#475569")

    axes[1].plot(df_curve["time_s"], df_curve["actual_rpm"], color="#38bdf8", linewidth=2.2, label="Fan Speed - Curve (RPM)")
    axes[1].plot(df_pid["time_s"], df_pid["actual_rpm"], color="#34d399", linewidth=2.0, label="Fan Speed - PID (RPM)")
    axes[1].set_ylabel("Fan Speed (RPM)")
    axes[1].grid(True)
    axes[1].legend(loc="upper left", facecolor="#0f172a", edgecolor="#475569")

    axes[2].plot(df_curve["time_s"], df_curve["pwm_duty_pct"], color="#fbbf24", linewidth=2.0, label="PWM Duty Cycle - Curve (%)")
    axes[2].plot(df_pid["time_s"], df_pid["pwm_duty_pct"], color="#a78bfa", linewidth=1.8, label="PWM Duty Cycle - PID (%)")
    axes[2].set_ylabel("PWM Duty (%)")
    axes[2].set_xlabel("Simulation Time (seconds)")
    axes[2].set_ylim(-5, 108)
    axes[2].grid(True)
    axes[2].legend(loc="upper left", facecolor="#0f172a", edgecolor="#475569")

    fig.tight_layout()
    closed_loop_path = out_dir / "closed_loop_thermal_response.png"
    fig.savefig(closed_loop_path, dpi=180)
    plt.close(fig)
    generated_files.append(closed_loop_path)

    # 2. BLDC Motor Step Response at Multiple PWM Levels (25%, 50%, 75%, 100%)
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    pwm_levels = [25, 50, 75, 100]
    colors = ["#94a3b8", "#38bdf8", "#fbbf24", "#34d399"]

    for pwm, color in zip(pwm_levels, colors):
        motor = BLDCMotor()
        motor.set_pwm(pwm)
        times, speeds, currents, powers, air_cfm = [], [], [], [], []
        for step in range(250):
            res = motor.calculate_motor(dt=0.01)
            times.append(step * 0.01)
            speeds.append(res["speed"])
            currents.append(res["current"])
            powers.append(res["power_w"])
            air_cfm.append(res["airflow_cfm"])

        label = f"{pwm}% PWM ({pwm * 0.24:.1f}V)"
        axes[0, 0].plot(times, speeds, color=color, linewidth=2.0, label=label)
        axes[0, 1].plot(times, currents, color=color, linewidth=2.0, label=label)
        axes[1, 0].plot(times, powers, color=color, linewidth=2.0, label=label)
        axes[1, 1].plot(times, air_cfm, color=color, linewidth=2.0, label=label)

    axes[0, 0].set_title("Rotor Speed vs Time")
    axes[0, 0].set_ylabel("Speed (RPM)")
    axes[0, 1].set_title("Armature Current vs Time")
    axes[0, 1].set_ylabel("Current (A)")
    axes[1, 0].set_title("Electrical Power vs Time")
    axes[1, 0].set_ylabel("Power (W)")
    axes[1, 0].set_xlabel("Time (s)")
    axes[1, 1].set_title("Estimated Airflow vs Time")
    axes[1, 1].set_ylabel("Airflow (CFM)")
    axes[1, 1].set_xlabel("Time (s)")

    for ax in axes.flat:
        ax.grid(True)
        ax.legend(loc="best", fontsize=8, facecolor="#0f172a", edgecolor="#475569")

    fig.suptitle("BLDC Cooling Fan Electromechanical Step Response (24V Digital Twin)", fontweight="bold", y=0.98)
    fig.tight_layout()
    motor_step_path = out_dir / "bldc_motor_step_response.png"
    fig.savefig(motor_step_path, dpi=180)
    plt.close(fig)
    generated_files.append(motor_step_path)

    # 3. Temperature vs Fan Speed & PWM Curve
    temps = list(range(20, 91, 1))
    ctrl = TemperatureController(mode="curve")
    curve_outputs = [ctrl.calculate_speed(t) for t in temps]
    pwms = [out["pwm_duty"] for out in curve_outputs]
    rpms = [out["speed_command"] for out in curve_outputs]

    fig, ax1 = plt.subplots(figsize=(9.5, 5))
    l1 = ax1.plot(temps, pwms, color="#fbbf24", linewidth=2.5, label="PWM Duty Cycle (%)")
    ax1.set_xlabel("Measured Temperature (°C)")
    ax1.set_ylabel("PWM Duty Cycle (%)", color="#fbbf24")
    ax1.set_ylim(0, 108)
    ax1.axvline(30.0, color="#94a3b8", linestyle=":", linewidth=1.2)
    ax1.axvline(75.0, color="#ef4444", linestyle=":", linewidth=1.2)
    ax1.grid(True)

    ax2 = ax1.twinx()
    l2 = ax2.plot(temps, rpms, color="#38bdf8", linewidth=2.2, linestyle="--", label="Target Fan Speed (RPM)")
    ax2.set_ylabel("Target Fan Speed (RPM)", color="#38bdf8")
    ax2.set_ylim(0, 3500)

    lines = l1 + l2
    labels = [line.get_label() for line in lines]
    ax1.legend(lines, labels, loc="upper left", facecolor="#0f172a", edgecolor="#475569")

    plt.title("Temperature-to-Speed Fan Control Characteristic", fontweight="bold", pad=10)
    fig.tight_layout()
    curve_path = out_dir / "temperature_fan_curve.png"
    fig.savefig(curve_path, dpi=180)
    plt.close(fig)
    generated_files.append(curve_path)

    return generated_files


if __name__ == "__main__":
    print("Starting BLDC cooling fan analysis...")
    paths = generate_analysis_plots()
    for p in paths:
        print(f"Generated: {p}")
    print("Motor & thermal analysis completed!")
