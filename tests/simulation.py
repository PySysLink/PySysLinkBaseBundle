"""Helpers to run the reference models with the installation in PYSYSLINK_PREFIX (by default, /usr/local)."""
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

PREFIX = os.environ.get("PYSYSLINK_PREFIX", "/usr/local")
SIMULATOR = os.path.join(PREFIX, "bin", "PySysLinkBase")
BLOCK_TYPE_SUPPORTS = Path(PREFIX, "lib", "pysyslink_plugins", "block_type_supports")
MODELS = Path(__file__).parent
HAS_LOGGING = os.environ.get("PYSYSLINK_LOGGING", "1") != "0"  # If the simulator was built with log messages
ENVIRONMENT = {
    **os.environ,
    "PATH": os.path.join(PREFIX, "bin") + os.pathsep + os.environ["PATH"],
    "LD_LIBRARY_PATH": os.pathsep.join(filter(None, [os.path.join(PREFIX, "lib"), os.environ.get("LD_LIBRARY_PATH")])),
    "CMAKE_PREFIX_PATH": PREFIX,
    "PYTHONDONTWRITEBYTECODE": "1",
}


class Signal:
    """The times and values of a signal. The values of the matrices have more dimensions."""

    def __init__(self, data):
        self.times = np.array(data["times"], dtype=float)
        self.values = np.array(data["values"])

    def at(self, time):
        """The last value at a time that has to be a time hit"""
        index = np.searchsorted(self.times, time + 2e-6, side="right") - 1
        assert index >= 0 and abs(self.times[index] - time) < 4e-6, f"There is no time hit at {time}"
        return self.values[index]

    def jump_times(self):
        """The instants when a signal that is constant by parts changes"""
        return self.times[1:][np.diff(self.values.astype(float)) != 0]


class Results(dict):
    """The signals of the displays, by the name of the display. The ones logged by the engine are in logged."""

    def __init__(self, path):
        output = json.loads(Path(path).read_text())
        super().__init__({name.split("/", 1)[1]: Signal(data) for name, data in (output.get("Displays") or {}).items()})
        self.logged = {name: Signal(data) for name, data in (output.get("LoggedSignals") or {}).items()}


def copy_model(kind, name, directory):
    """A copy of the folder of the model that uses the tested installation"""
    model = Path(directory) / name
    shutil.copytree(MODELS / kind / name, model, dirs_exist_ok=True, ignore=shutil.ignore_patterns("build", "__pycache__", "simulation_output.json"))
    for file in ("options.yaml", "simulation_options.yaml", "toolkit_config.yaml"):
        path = model / file
        if path.exists():
            path.write_text(path.read_text().replace("/usr/local", PREFIX))
    return model


def edit_yaml(path, edit):
    content = yaml.safe_load(path.read_text())
    edit(content)
    path.write_text(yaml.safe_dump(content, sort_keys=False))


def run_simulator(model, *arguments, timeout=60):
    """Runs a low level model, whose files are system.yaml and options.yaml"""
    return subprocess.run(
        [SIMULATOR, *arguments, "system.yaml", "options.yaml"], cwd=model, env=ENVIRONMENT, capture_output=True, text=True, timeout=timeout)


def simulate_low_level(model, shuffle=None, solver=None, **options):
    """
    The results of a low level model. With shuffle, the blocks and links are in a random order, that must not change the
    results. The solver and the options replace the ones of the model.
    """
    def edit_system(system):
        for key, items in system.items():
            system[key] = random.Random(shuffle).sample(items, len(items))

    def edit_options(content):
        content.update(options)
        content["SolversConfiguration"]["default"].update(solver or {})

    if shuffle is not None:
        edit_yaml(model / "system.yaml", edit_system)
    edit_yaml(model / "options.yaml", edit_options)
    run = run_simulator(model)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-3000:]
    return Results(model / "simulation_output.json")


def run_toolkit(command, pslk_path, timeout=180):
    """Runs the command line of the toolkit, "pysyslink compile" or "pysyslink run" """
    return subprocess.run(
        [sys.executable, "-m", "pysyslink_toolkit.cli", command, str(pslk_path)], env=ENVIRONMENT, capture_output=True, text=True, timeout=timeout)


def shuffle_system(system, generator):
    """Changes the order of the blocks and links of a .pslk, also inside of the subsystems"""
    for key in ("blocks", "links", "subsystems"):
        generator.shuffle(system[key])
    for subsystem in system["subsystems"]:
        shuffle_system(subsystem["jsonData"], generator)


def simulate_high_level(model, shuffle=None):
    """The results of the model.pslk of a folder. The shuffle is like the one of simulate_low_level."""
    if shuffle is not None:
        system = json.loads((model / "model.pslk").read_text())
        shuffle_system(system, random.Random(shuffle))
        (model / "model.pslk").write_text(json.dumps(system))
    run = run_toolkit("run", model / "model.pslk")
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-6000:]
    return Results(model / "simulation_output.json")
