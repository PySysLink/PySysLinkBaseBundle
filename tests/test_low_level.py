"""Reference models written in the low level YAML format, that the simulator runs directly."""
import math
import re
import shutil
import subprocess

import numpy as np
import pytest

import reference
from simulation import ENVIRONMENT, HAS_LOGGING, MODELS, edit_yaml, run_simulator, simulate_low_level

# The order of the blocks and links of the files must not change the results
ORDERS = (None, 1, 2)
SOLVERS = {
    "dopri5": {"ControlledSolver[string]": "runge_kutta_dopri5"},
    "cash_karp54": {"ControlledSolver[string]": "runge_kutta_cash_karp54"},
    "fehlberg78": {"ControlledSolver[string]": "runge_kutta_fehlberg78"},
    "rosenbrock4": {"ControlledSolver[string]": "rosenbrock4_controller"},
}


def step_response(times):
    """Position and velocity of the mass-spring-damper system"""
    t = np.maximum(times - 1.0, 0)
    decay, frequency = 0.2, math.sqrt(25 - 0.2**2)
    position = 0.2 * (1 - np.exp(-decay * t) * (np.cos(frequency * t) + decay / frequency * np.sin(frequency * t)))
    velocity = 0.2 * np.exp(-decay * t) * 25 / frequency * np.sin(frequency * t)
    return position, velocity


@pytest.mark.parametrize("shuffle", ORDERS)
@pytest.mark.parametrize("solver", SOLVERS)
def test_mass_spring_damper(low_level_model, solver, shuffle):
    results = simulate_low_level(low_level_model("mass_spring_damper"), shuffle, SOLVERS[solver])
    position, velocity = results["position_display"], results["velocity_display"]
    expected_position, expected_velocity = step_response(position.times)
    np.testing.assert_allclose(position.values, expected_position, atol=2e-6)
    np.testing.assert_allclose(velocity.values, expected_velocity, atol=1e-5)
    assert position.times[0] == 0 and position.times[-1] == 6
    # The solver has to stop at the step, and it is not inside of any of its steps
    np.testing.assert_allclose(results["force_display"].jump_times(), [1.0], atol=2e-6)


@pytest.mark.parametrize("solver, tolerance", [("EulerForward", 2e-3), ("EulerBackward", 2e-3)])
def test_mass_spring_damper_with_fixed_step(low_level_model, solver, tolerance):
    """The error of the first order solvers is proportional to the step"""
    errors = []
    for step in (2e-4, 1e-4):
        results = simulate_low_level(low_level_model("mass_spring_damper"), solver={
            "Type[string]": solver, "FirstTimeStep[double]": step, "Tolerance[double]": 1e-10})
        position = results["position_display"]
        errors.append(np.abs(position.values - step_response(position.times)[0]).max())
    assert errors[0] < tolerance
    assert errors[0] / errors[1] == pytest.approx(2, rel=0.1)


@pytest.mark.parametrize("shuffle", ORDERS)
@pytest.mark.parametrize("solver", SOLVERS)
def test_van_der_pol(low_level_model, solver, shuffle):
    results = simulate_low_level(low_level_model("van_der_pol"), shuffle, SOLVERS[solver])
    x, v = results["x_display"], results["v_display"]
    expected, _ = reference.solve(lambda t, y: [y[1], 5 * (1 - y[0]**2) * y[1] - y[0]], [2, 0], x.times)
    np.testing.assert_allclose(x.values, expected[:, 0], atol=1e-5)
    np.testing.assert_allclose(v.values, expected[:, 1], atol=5e-5)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_relay_thermostat(low_level_model, shuffle):
    # With the default tolerance of the events, 1e-6, the error of each one of the 26 switches moves the next ones
    results = simulate_low_level(low_level_model("relay_thermostat"), shuffle, {"EventTolerance[double]": 1e-9})
    # The temperature goes to 30 with the heater on, and to 10 with it off
    switches = [100 + 5 * math.log((30 - 10) / (30 - 21))]
    while switches[-1] < 130:
        is_on = len(switches) % 2 == 1  # until the last of the switches
        switches.append(switches[-1] + 5 * math.log((21 - 10) / (19 - 10) if is_on else (30 - 19) / (30 - 21)))
    switches = [time for time in switches if time < 130]
    np.testing.assert_allclose(results["heater_display"].jump_times(), switches, atol=1e-6)

    def expected_temperature(time):
        previous = [s for s in switches if s <= time]
        if not previous:
            return 30 - 20 * math.exp(-(time - 100) / 5)
        elapsed = time - previous[-1]
        return 10 + 11 * math.exp(-elapsed / 5) if len(previous) % 2 == 1 else 30 - 11 * math.exp(-elapsed / 5)

    temperature = results["temperature_display"]
    assert temperature.times[0] == 100 and temperature.times[-1] == 130
    np.testing.assert_allclose(temperature.values, [expected_temperature(t) for t in temperature.times], atol=1e-6)
    limits = [100, *switches, 130]
    time_on = sum(end - start for start, end in zip(limits[::2], limits[1::2]))
    assert results["heating_time_display"].values[-1] == pytest.approx(time_on, abs=1e-6)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_sampled_control(low_level_model, shuffle):
    results = simulate_low_level(low_level_model("sampled_control"), shuffle)
    a, b = reference.discretize([[0, 1], [0, -1]], [[0], [1]], 0.1)
    state, total, samples, controls = np.zeros(2), 0.0, [], []
    for _ in range(101):
        error = 1 - state[0]
        samples.append(state[0])
        controls.append(1.5 * error + 0.05 * total)
        total += error
        state = a @ state + b[:, 0] * controls[-1]
    np.testing.assert_allclose(results["samples_display"].times, 0.1 * np.arange(101), atol=1e-9)
    np.testing.assert_allclose(results["samples_display"].values, samples, atol=1e-6)
    np.testing.assert_allclose(results["control_display"].values, controls, atol=1e-6)
    output = results["output_display"]
    np.testing.assert_allclose([output.at(0.1 * k) for k in range(101)], samples, atol=1e-6)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_multirate_filter(low_level_model, shuffle):
    results = simulate_low_level(low_level_model("multirate_filter"), shuffle)
    noise = results["noise_display"].values
    assert len(noise) == 101 and len(set(noise)) == 101
    padded = np.concatenate([np.zeros(3), noise])
    average = np.array([padded[k:k + 4].mean() for k in range(101)])
    np.testing.assert_allclose(results["average_display"].values, average, atol=1e-12)
    slow_total = np.concatenate([[0], np.cumsum(average[::4])[:-1]])
    np.testing.assert_allclose(results["slow_total_display"].times, 0.4 * np.arange(26), atol=1e-9)
    np.testing.assert_allclose(results["slow_total_display"].values, slow_total, atol=1e-12)
    np.testing.assert_allclose(results["mix_display"].values, average + 0.5 * np.repeat(slow_total, 4)[:101], atol=1e-12)


@pytest.fixture(scope="module")
def pendulum_library(tmp_path_factory):
    """The shared library of mixed_languages, built with the installed CMake packages"""
    build = tmp_path_factory.mktemp("pendulum")
    for command in (["cmake", "-S", str(MODELS / "low_level" / "mixed_languages"), "-B", str(build)], ["cmake", "--build", str(build)]):
        run = subprocess.run(command, env=ENVIRONMENT, capture_output=True, text=True)
        assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-3000:]
    return build / "libpendulum.so"


@pytest.mark.parametrize("shuffle", ORDERS)
def test_mixed_languages(low_level_model, requires, pendulum_library, shuffle):
    requires("basic_python", "shared_library")
    model = low_level_model("mixed_languages")
    (model / "build").mkdir()
    shutil.copy(pendulum_library, model / "build")
    results = simulate_low_level(model, shuffle)

    motor = [8.0]

    def pendulum(t, state):
        angle, speed = state
        return [speed, -9.81 * math.sin(angle) + motor[0] - 0.1 * speed - 0.05 * speed * abs(speed)]

    def limit(t, state):
        return state[0] - 1
    limit.direction = 1

    def switch(event_number):
        motor[0] = 8.0 - motor[0]
        limit.direction = -limit.direction

    angle = results["angle_display"]
    expected, switches = reference.solve(pendulum, [0, 0], angle.times, events=[limit], change=switch)
    assert len(switches) > 3
    np.testing.assert_allclose(results["motor_display"].jump_times(), switches, atol=2e-5)
    np.testing.assert_allclose(angle.values, expected[:, 0], atol=5e-5)
    np.testing.assert_allclose(results["speed_display"].values, expected[:, 1], atol=1e-4)


def set_groups(system, **groups):
    for block in system["Blocks"]:
        if block["Id[string]"] in groups:
            block["ContinuousSampleTimeGroup[int]"] = groups[block["Id[string]"]]


def test_connected_solvers(low_level_model):
    """Two solvers can not be connected directly, only through the blocks that sample the signal"""
    model = low_level_model("mass_spring_damper")
    edit_yaml(model / "system.yaml", lambda system: set_groups(system, force=1, position=1, velocity=2))
    run = run_simulator(model)
    assert run.returncode == 1
    # The adder inherits its sample time, and it is connected to both
    for text in ("id total_force", "id velocity", "ContinuousSampleTimeGroup", "ContinuousToDiscrete", "DiscreteToContinuous"):
        assert text in run.stderr


@pytest.mark.parametrize("version", ["fmi1_me", "fmi2", "fmi3"])
@pytest.mark.parametrize("group", [None, 1])
def test_fmu_model_exchange(low_level_model, reference_fmu, version, group):
    model = low_level_model("fmu_oscillator")
    shutil.copy(reference_fmu(version, "VanDerPol"), model)
    if group is not None:
        edit_yaml(model / "system.yaml", lambda system: set_groups(system, oscillator=group, integral=group))
    results = simulate_low_level(model)
    x0 = results["x0_display"]
    # The third state is the integral
    expected, _ = reference.solve(lambda t, y: [y[1], 2 * (1 - y[0]**2) * y[1] - y[0], y[0]], [2, 0, 0], x0.times)
    np.testing.assert_allclose(x0.values, expected[:, 0], atol=1e-6)
    np.testing.assert_allclose(results["x1_display"].values, expected[:, 1], atol=1e-6)
    np.testing.assert_allclose(results["integral_display"].values, expected[:, 2], atol=1e-6)


@pytest.mark.parametrize("version", ["fmi1_cs", "fmi2", "fmi3"])
def test_fmu_co_simulation(low_level_model, reference_fmu, version):
    """The solver of this FMU is the forward Euler method, with a step of 0.01"""
    model = low_level_model("fmu_oscillator")
    shutil.copy(reference_fmu(version, "VanDerPol"), model)

    def edit(system):
        block = next(b for b in system["Blocks"] if b["Id[string]"] == "oscillator")
        block.update({"InterfaceType[string]": "CoSimulation", "SampleTime[double]": 0.1})
        # The integral is continuous
        integral = next(b for b in system["Blocks"] if b["Id[string]"] == "integral")
        integral["BlockClass[string]"] = "BasicBlocks/Accumulator"
    edit_yaml(model / "system.yaml", edit)
    results = simulate_low_level(model)

    state, samples = np.array([2.0, 0.0]), []
    for step in range(1001):
        if step % 10 == 0:
            samples.append(state)
        state = state + 0.01 * np.array([state[1], 2 * (1 - state[0]**2) * state[1] - state[0]])
    samples = np.array(samples)
    np.testing.assert_allclose(results["x0_display"].times, 0.1 * np.arange(101), atol=1e-9)
    np.testing.assert_allclose(results["x0_display"].values, samples[:, 0], atol=1e-9)
    np.testing.assert_allclose(results["x1_display"].values, samples[:, 1], atol=1e-9)
    np.testing.assert_allclose(results["integral_display"].values, np.concatenate([[0], np.cumsum(samples[:-1, 0])]), atol=1e-7)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_ngspice_voltage_control(low_level_model, requires, shuffle):
    requires("ngspice")
    model = low_level_model("ngspice_voltage_control")
    results = simulate_low_level(model, shuffle)
    decay = math.exp(-0.1)
    voltage, control, voltages, controls = 0.0, 0.0, [], []
    for _ in range(201):
        voltages.append(voltage)
        controls.append(control)
        voltage, control = decay * voltage + (1 - decay) * control, control + 0.05 * (2 - voltage)
    np.testing.assert_allclose(results["voltage_display"].times, 1e-4 * np.arange(201), atol=1e-9)
    np.testing.assert_allclose(results["voltage_display"].values, voltages, atol=2e-3)
    np.testing.assert_allclose(results["control_display"].values, controls, atol=2e-3)


@pytest.mark.parametrize("shuffle", ORDERS)
def test_ghdl_digital_control(low_level_model, requires, shuffle):
    requires("ghdl", programs=["ghdl"])
    model = low_level_model("ghdl_digital_control")
    build = model / "build"
    build.mkdir()
    for arguments in (["-a", "--std=08", "../integral_controller.vhd"], ["-e", "--std=08", "-o", "integral_controller", "integral_controller"]):
        subprocess.run(["ghdl", *arguments], cwd=build, check=True)
    if not (build / "integral_controller").exists():
        pytest.skip("This backend of GHDL does not create executables")
    results = simulate_low_level(model, shuffle)

    output, total, outputs, errors, controls = 0.0, 0, [], [], []
    for k in range(301):
        control = total >> 3
        error = (1000 if k < 100 else -500) - output
        outputs.append(output)
        errors.append(error)
        controls.append(control)
        total += round(error)
        output = 0.9 * output + 0.1 * control
    np.testing.assert_allclose(results["output_display"].values, outputs, atol=1e-9)
    np.testing.assert_allclose(results["error_display"].values, errors, atol=1e-9)
    np.testing.assert_array_equal(results["control_display"].values, controls)


def test_logged_signals(low_level_model):
    """The signals logged by the engine are the same as the ones of the displays"""
    results = simulate_low_level(low_level_model("mass_spring_damper"), BlockIdsInputOrOutputAndIndexesToLog=[
        ["position", "output", 0], ["position", "input", 0], ["total_force", "input", 2]])
    for name, display in (("position/output/0", "position"), ("position/input/0", "velocity"), ("total_force/input/2", "position")):
        logged = results.logged[name]
        shown = results[f"{display}_display"]
        np.testing.assert_allclose(logged.values, step_response(logged.times)[0 if display == "position" else 1], atol=1e-5)
        assert set(shown.times) <= set(logged.times)


def test_disconnected_input(low_level_model):
    model = low_level_model("mass_spring_damper")

    def disconnect(system):
        system["Links"] = [link for link in system["Links"] if link["DestinationBlockId[string]"] != "position"]
    edit_yaml(model / "system.yaml", disconnect)
    run = run_simulator(model)
    assert run.returncode == 0, run.stdout + run.stderr
    if HAS_LOGGING:
        assert "WARN  [engine/parsing] Block 'position' (BasicBlocks/Integrator, id position) has nothing connected to the input port 0" in run.stderr


def test_log_levels(low_level_model):
    model = low_level_model("mass_spring_damper")

    def get_topics(*arguments):
        run = run_simulator(model, *arguments)
        assert run.returncode == 0, run.stderr
        assert run.stdout.count("\n") == (0 if "silent" in arguments else 1), "The messages must not be in the standard output"
        return {line.split("[")[1].split("]")[0] for line in run.stderr.splitlines() if " DEBUG " in line}

    assert get_topics() == get_topics("--log-level", "silent") == set()
    if HAS_LOGGING:
        assert get_topics("--verbose", "solver,engine/loop,plugin/cpp") == {"engine/solver", "engine/loop", "plugin/cpp"}
        assert get_topics("--extra-verbose") > get_topics("--verbose", "engine") > {"engine/parsing", "engine/plugins", "engine/signals"}
        assert 'There is no log topic "solvers"' in run_simulator(model, "--verbose", "solvers").stderr


def test_silent_error(low_level_model):
    model = low_level_model("mass_spring_damper")
    edit_yaml(model / "system.yaml", set_unknown_block)
    run = run_simulator(model, "--log-level", "silent")
    assert (run.returncode, run.stdout, run.stderr) == (1, "", "")


def link_twice(system):
    system["Links"].append({**system["Links"][0], "SourceBlockId[string]": "velocity"})


def close_algebraic_loop(system):
    gain = next(block for block in system["Blocks"] if block["Id[string]"] == "velocity")
    gain.update({"BlockClass[string]": "BasicBlocks/Gain", "Gain[double]": 1.0})


def set_unknown_block(system):
    system["Blocks"][0]["BlockClass[string]"] = "BasicBlocks/Unknown"


def set_unknown_type(system):
    system["Blocks"][0]["BlockType[string]"] = "UnknownSupport"


def set_unknown_destination(system):
    system["Links"][0]["DestinationBlockId[string]"] = "unknown"


def change_port_type(system):
    system["Blocks"][0]["OutputPortTypes[vector<string>]"] = ["FullySupportedSignalValue.int"]


@pytest.mark.parametrize("edit, message", [
    (link_twice, r"Block 'total_force' \(BasicBlocks/Adder, id total_force\) has more than one link"),
    (close_algebraic_loop, r"(?i)algebraic.*'velocity' \(BasicBlocks/Gain, id velocity\)"),
    (set_unknown_block, r"Error creating block '.*' \(BasicBlocks/Unknown, id .*\): "),
    (set_unknown_type, "UnknownSupport"), (set_unknown_destination, "unknown"), (change_port_type, "force")])
def test_wrong_system(low_level_model, edit, message):
    """The simulation has to fail, with a message that says where is the problem"""
    model = low_level_model("mass_spring_damper")
    edit_yaml(model / "system.yaml", edit)
    run = run_simulator(model)
    assert run.returncode > 0, run.returncode  # It is negative after a crash
    assert re.search(message, run.stdout + run.stderr), run.stdout + run.stderr
    assert not (model / "simulation_output.json").exists()
