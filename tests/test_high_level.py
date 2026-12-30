"""
Reference models written with the editor format, that are compiled and simulated with the command line of the toolkit.

The results have the name of each scope, with the suffix _1, _2... for its inputs after the first one.
"""
import json
import math
import re
import shutil

import numpy as np
import pytest
from scipy.linalg import solve_continuous_are

import reference
from simulation import Results, run_toolkit, simulate_high_level

# The order of the blocks and links of the files must not change the results
ORDERS = (None, 1, 2)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_dc_motor(high_level_model, shuffle):
    """A PID controller with saturation, nested subsystems and an initialization script"""
    results = simulate_high_level(high_level_model("dc_motor"), shuffle)
    Kp, Ki, Kd, N = 0.8, 2.5, 0.02, 50

    def control(t, current, speed, integral, filtered):
        setpoint = 50 if t >= 0.5 else 0
        voltage = Kp * (setpoint - speed) + integral + Kd * N * (-speed - filtered)
        return setpoint, voltage, min(max(voltage, -12), 12)

    def motor(t, state):
        current, speed, integral, filtered = state
        setpoint, voltage, limited_voltage = control(t, *state)
        load = 0.3 if t >= 4 else 0
        return [(limited_voltage - current - 0.1 * speed) / 0.05, (0.1 * current - load - 0.02 * speed) / 0.01,
                Ki * (setpoint - speed) + (limited_voltage - voltage) / Kp, N * (-speed - filtered)]

    speed, current, voltage = results["speed_scope_1"], results["electrical_scope_1"], results["electrical_scope"]
    expected, _ = reference.solve(motor, np.zeros(4), speed.times, breaks=[0.5, 4])
    np.testing.assert_allclose(speed.values, expected[:, 1], atol=2e-4)
    np.testing.assert_allclose(current.values, expected[:, 0], atol=2e-4)
    assert voltage.values.max() == 12  # The limits are used
    expected_voltage = [control(t, *state)[2] for t, state in zip(voltage.times, expected)]
    away_from_steps = np.all([np.abs(voltage.times - step) > 2e-6 for step in (0.5, 4)], axis=0)
    np.testing.assert_allclose(voltage.values[away_from_steps], np.array(expected_voltage)[away_from_steps], atol=5e-4)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_signal_filter(high_level_model, shuffle):
    """Signal generators that are sampled, and discrete blocks"""
    results = simulate_high_level(high_level_model("signal_filter"), shuffle)
    times = 0.05 * np.arange(201)
    inputs = np.sin(2 * np.pi * times) + np.where((0.3 * times + 0.4 / (2 * np.pi)) % 1 < 0.3, 0.5, -0.5)

    k = math.tan(math.pi * 2 * 0.05)
    a0 = 1 + math.sqrt(2) * k + k**2
    b0, b1, b2, a1, a2 = k**2 / a0, 2 * k**2 / a0, k**2 / a0, 2 * (k**2 - 1) / a0, (1 - math.sqrt(2) * k + k**2) / a0
    u, y = np.concatenate([[0, 0], inputs]), np.zeros(203)
    for i in range(2, 203):
        y[i] = b0 * u[i] + b1 * u[i - 1] + b2 * u[i - 2] - a1 * y[i - 1] - a2 * y[i - 2]
    filtered = y[2:]
    is_positive = filtered >= 0
    edges = is_positive & ~np.concatenate([[False], is_positive[:-1]])

    np.testing.assert_allclose(results["filter_scope"].times, times, atol=1e-9)
    np.testing.assert_allclose(results["filter_scope"].values, inputs, atol=1e-9)
    np.testing.assert_allclose(results["filter_scope_1"].values, filtered, atol=1e-9)
    np.testing.assert_allclose(results["filter_scope_2"].values, 0.1 * np.round(filtered / 0.1), atol=1e-9)
    np.testing.assert_allclose(results["integral_scope"].values, 0.05 * (np.cumsum(filtered) - filtered / 2), atol=1e-9)
    np.testing.assert_allclose(results["counter_scope"].values, np.concatenate([[0], np.cumsum(edges)[:-1]]), atol=1e-9)
    assert edges.sum() > 5


@pytest.mark.parametrize("shuffle", ORDERS)
def test_water_tanks(high_level_model, shuffle):
    """Nonlinear blocks with zero crossings"""
    results = simulate_high_level(high_level_model("water_tanks"), shuffle)
    pump = [1.5]

    def outflow(level):
        return math.sqrt(level) * np.interp(level, [0, 0.5, 1], [0.2, 0.5, 0.8])

    def tanks(t, state):
        inflow, level_1, level_2 = state
        flow_1 = 0.6 * math.sqrt(level_1)
        leak = 0.2 if t >= 10 else 0
        return [min(max((pump[0] - inflow) / 0.05, -4), 2), inflow - flow_1 - leak, (flow_1 - outflow(level_2)) / 0.5]

    def limit(t, state):
        return state[1] - (1.2 if pump[0] else 0.8)
    limit.direction = 1

    def switch(event_number):
        pump[0] = 1.5 - pump[0]
        limit.direction = -limit.direction

    level_1 = results["levels_scope"]
    expected, switches = reference.solve(tanks, [0, 0.9, 0.2], level_1.times, breaks=[10], events=[limit], change=switch)
    assert len(switches) > 5
    np.testing.assert_allclose(level_1.values, expected[:, 1], atol=1e-4)
    np.testing.assert_allclose(results["levels_scope_1"].values, expected[:, 2], atol=1e-4)
    np.testing.assert_allclose(results["flows_scope"].values, expected[:, 0], atol=2e-4)
    np.testing.assert_allclose(results["flows_scope_1"].values, [outflow(level) for level in expected[:, 2]], atol=1e-4)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_riccati_equation(high_level_model, shuffle):
    """Signals and states that are matrices"""
    results = simulate_high_level(high_level_model("riccati_equation"), shuffle)
    A, B, Q, R = np.array([[0, 1], [2, -0.5]]), np.array([[0], [1]]), np.diag([2, 1]), np.array([[0.5]])
    S = B @ B.T / 0.5

    def riccati(t, state):
        P = state.reshape(2, 2)
        return (A.T @ P + P @ A - P @ S @ P + Q).ravel()

    P = results["P_scope"]
    expected = reference.solve(riccati, np.eye(2).ravel(), P.times)[0].reshape(-1, 2, 2)
    assert P.values.shape == expected.shape
    np.testing.assert_allclose(P.values, expected, atol=1e-6)
    np.testing.assert_allclose(P.values[-1], solve_continuous_are(A, B, Q, R), atol=1e-5)
    np.testing.assert_allclose(results["trace_scope"].values, np.trace(expected, axis1=1, axis2=2), atol=1e-6)
    np.testing.assert_allclose(results["inverse_determinant_scope"].values, 1 / np.linalg.det(expected), atol=1e-6)
    np.testing.assert_allclose(results["lqr_gain_scope"].values, B.T @ expected / 0.5, atol=1e-6)
    np.testing.assert_allclose(results["P_00_scope"].values.ravel(), expected[:, 0, 0], atol=1e-6)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_embedded_code(high_level_model, requires, shuffle):
    """A discrete controller in Python for a continuous system with C++ code"""
    requires("basic_python", "shared_library", programs=["cmake"])
    results = simulate_high_level(high_level_model("embedded_code"), shuffle)
    speed, integral, speeds, controls = 0.0, 0.0, [], []
    for k in range(51):
        error = (2 if k >= 5 else 0) - speed
        integral += 0.2 * error
        speeds.append(speed)
        controls.append(1.5 * error + integral)
        speed = reference.solve(lambda t, y: controls[-1] - 0.8 * y * abs(y), [speed], [0, 0.2])[0][-1, 0]
    np.testing.assert_allclose(results["control_scope"].times, 0.2 * np.arange(51), atol=1e-9)
    np.testing.assert_allclose(results["control_scope"].values, controls, atol=1e-6)
    np.testing.assert_allclose([results["speed_scope"].at(0.2 * k) for k in range(51)], speeds, atol=1e-6)


@pytest.mark.parametrize("version", ["fmi1_me", "fmi2", "fmi3"])
def test_bouncing_ball(high_level_model, requires, reference_fmu, version):
    """An FMU with events, whose parameters are variables of the initialization script"""
    requires("basic_python")
    model = high_level_model("bouncing_ball")
    shutil.copy(reference_fmu(version, "BouncingBall"), model)
    results = simulate_high_level(model)
    # The first bounce, and the time and the speed after each one of them
    bounces = [(math.sqrt(2 / 1.62), math.sqrt(2 * 1.62) * math.sqrt(0.5))]
    while bounces[-1][0] < 4:
        time, speed = bounces[-1]
        bounces.append((time + 2 * speed / 1.62, speed * math.sqrt(0.5)))

    def expected(time):
        previous = [bounce for bounce in bounces if bounce[0] <= time]
        if not previous:
            return 1 - 1.62 * time**2 / 2, -1.62 * time
        elapsed, speed = time - previous[-1][0], previous[-1][1]
        return speed * elapsed - 1.62 * elapsed**2 / 2, speed - 1.62 * elapsed

    height, speed, energy = results["ball_scope"], results["ball_scope_1"], results["energy_scope"]
    away_from_bounces = np.all([np.abs(height.times - time) > 1e-5 for time, _ in bounces], axis=0)
    np.testing.assert_allclose(height.values, [expected(t)[0] for t in height.times], atol=2e-5)
    np.testing.assert_allclose(speed.values[away_from_bounces], [expected(t)[1] for t in height.times[away_from_bounces]], atol=2e-5)
    number_of_bounces = np.array([sum(time < t for time, _ in bounces) for t in energy.times])
    np.testing.assert_allclose(energy.values[away_from_bounces], (1.62 * 0.5**number_of_bounces)[away_from_bounces], atol=5e-5)
    assert number_of_bounces[-1] == 3


@pytest.mark.parametrize("shuffle", ORDERS)
def test_rlc_circuit(high_level_model, requires, shuffle):
    requires("ngspice")
    results = simulate_high_level(high_level_model("rlc_circuit"), shuffle)
    # The states are the current and the voltage of the capacitor. The source starts from 0, but it is only for an instant
    a, b = reference.discretize([[-5 / 0.01, -1 / 0.01], [1 / 1e-4, 0]], [[1 / 0.01], [0]], 1e-4)
    state, states = np.zeros(2), []
    for k in range(301):
        states.append(state)
        state = a @ state + b[:, 0] * (1 + 5 * math.sin(2 * math.pi * 100 * k * 1e-4))
    states = np.array(states)
    np.testing.assert_allclose(results["circuit_scope"].times, 1e-4 * np.arange(301), atol=1e-9)
    np.testing.assert_allclose(results["circuit_scope"].values, states[:, 1], atol=0.02)
    np.testing.assert_allclose(results["circuit_scope_1"].values, states[:, 0], atol=0.002)
    np.testing.assert_allclose(results["power_scope"].values, 5 * states[:, 0]**2, atol=0.01)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_vhdl_filter(high_level_model, requires, shuffle):
    requires("ghdl", programs=["ghdl"])
    results = simulate_high_level(high_level_model("vhdl_filter"), shuffle)
    samples, averages = [0] * 8, []
    for k in range(201):
        averages.append(sum(samples) >> 3)
        if (0.01 * k + 0.02 / (2 * math.pi)) % 1 < 0.755:
            samples = [round(1000 * math.sin(2 * math.pi * 1.3 * 0.01 * k)), *samples[:-1]]
    np.testing.assert_array_equal(results["filter_scope"].values, averages)


def test_default_configuration(high_level_model):
    """The files of the toolkit configuration and the simulation options are optional"""
    model = high_level_model("signal_filter")
    expected = simulate_high_level(model)
    for file in ("simulation_options.yaml", "toolkit_config.yaml", "simulation_output.json"):
        (model / file).unlink()
    path = edit_model(model, lambda blocks, system: system.update(simulation_configuration="", toolkit_configuration_path=""))
    run = run_toolkit("run", path)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-3000:]
    results = Results(model / "model_simulation_output.json")
    assert set(results) == set(expected)
    for name, signal in expected.items():
        np.testing.assert_allclose(results[name].times, signal.times)
        np.testing.assert_allclose(results[name].values, signal.values)


def edit_model(model, edit):
    path = model / "model.pslk"
    system = json.loads(path.read_text())
    edit({block["id"]: block for block in system["blocks"]}, system)
    path.write_text(json.dumps(system))
    return path


@pytest.mark.parametrize("command", ["compile", "run"])
@pytest.mark.parametrize("edit, message", [
    (lambda blocks, system: blocks["reference"]["properties"]["FinalValue"].update(value="unknown_variable"), r"(?s)'reference' \(Step, id reference\).*FinalValue.*unknown_variable"),
    (lambda blocks, system: blocks["controller"].update(blockType="Unknown"), "Unknown"),
    (lambda blocks, system: blocks["controller"]["properties"]["FilterCoefficient"].update(value=0), "(?s)controller.*FilterCoefficient"),
])
def test_wrong_model(high_level_model, command, edit, message):
    """The toolkit has to fail, with a message that says where is the problem"""
    model = high_level_model("dc_motor")
    run = run_toolkit(command, edit_model(model, edit))
    assert run.returncode > 0
    assert re.search(message, run.stdout + run.stderr), run.stdout[-3000:] + run.stderr[-3000:]
    assert not (model / "simulation_output.json").exists()
