# PySysLinkBaseBundle
Installation utility for PySysLinkBase

## Log messages

`-DPYSYSLINK_LOGGING=OFF` builds the engine and all the plugins without log messages, and without spdlog nor fmt. The options
to choose the messages to show are in the README of PySysLinkBase.

## Tests

With the option `BUNDLE_TESTS`, the bundle also builds the tests of all the components:

```sh
cmake -S . -B build_tests -DBUNDLE_TESTS=ON -DPython3_EXECUTABLE=/path/to/venv/bin/python
cmake --build build_tests
ctest --test-dir build_tests --output-on-failure
```

The Python environment needs `pytest`, `scipy`, `fmpy` and `pysyslink_toolkit`. The tests that need something that is not
installed are not built, or they are skipped. Nothing is installed in the system.

### Reference models

The folder `tests` has complete models that are simulated with the installed simulator. Their results are compared with
an analytical solution, or with an independent one calculated in Python:

- `low_level`: models in the YAML format of the simulator.
- `high_level`: `.pslk` models, that are compiled and simulated with the command line of the toolkit. They can be opened with
  the editor.

Most of them are also simulated with their blocks and links in other orders, that must not change the results.

They can test any installation, by default the one in `/usr/local`:

```sh
PYSYSLINK_PREFIX=/usr/local REFERENCE_FMUS_DIR=/path/to/reference_fmus python -m pytest tests
```

`REFERENCE_FMUS_DIR` is only needed for the models with FMUs. It is the folder `tests/reference_fmus` of the build of
BlockTypeSupportsFMU with its tests.

To add a model, create a folder with its files, and a function in `test_low_level.py` or `test_high_level.py` that calculates
the expected results. `/usr/local` in the options of the models is replaced with the tested installation.
