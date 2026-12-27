import os
import shutil
from pathlib import Path

import pytest

from simulation import BLOCK_TYPE_SUPPORTS, PREFIX, SIMULATOR, copy_model


def pytest_configure():
    if not os.path.exists(SIMULATOR):
        pytest.exit(f"The simulator is not installed in {PREFIX}. Set PYSYSLINK_PREFIX to test another installation", 1)


@pytest.fixture
def low_level_model(tmp_path):
    """Function that copies a low level model to a temporary folder"""
    return lambda name: copy_model("low_level", name, tmp_path)


@pytest.fixture
def high_level_model(tmp_path):
    """Function that copies a high level model to a temporary folder"""
    return lambda name: copy_model("high_level", name, tmp_path)


@pytest.fixture
def requires():
    """Function that skips the test if a block type support or a program is not installed"""
    def check(*block_type_supports, programs=()):
        for name in block_type_supports:
            if not any(BLOCK_TYPE_SUPPORTS.glob(f"{name}_support_*")):
                pytest.skip(f"{name}_support is not installed in {PREFIX}")
        for program in programs:
            if shutil.which(program) is None:
                pytest.skip(f"{program} is not installed")
    return check


@pytest.fixture
def reference_fmu(requires):
    """Function that returns the path of one of the Reference FMUs, that the tests of BlockTypeSupportsFMU build"""
    def find(version, name):
        requires("basic_fmu")
        directory = os.environ.get("REFERENCE_FMUS_DIR")
        if not directory:
            pytest.skip("The Reference FMUs are needed, in the folder REFERENCE_FMUS_DIR")
        path = Path(directory, version, "fmus", f"{name}.fmu")
        assert path.exists(), f"{path} does not exist"
        return path
    return find
