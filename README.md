# PySysLinkBaseBundle

Simulation engine of [PySysLink](https://github.com/PySysLink), an open source framework for the simulation of dynamic systems with block diagrams. This repository builds the packages that install the engine with all its plugins and its library of basic blocks.

**[Documentation](https://pysyslink.readthedocs.io/en/latest/)** · [Installation](https://pysyslink.readthedocs.io/en/latest/installation.html) · [Releases](https://github.com/PySysLink/PySysLinkBaseBundle/releases)

## Installation

Download the package for your distribution from the [releases](https://github.com/PySysLink/PySysLinkBaseBundle/releases), and install it:

```sh
sudo apt install ./PySysLinkBaseBundle-*.deb   # Debian, Ubuntu...
sudo dnf install ./PySysLinkBaseBundle-*.rpm   # Fedora, RHEL...
```

To draw the models and simulate them, the Python package `pysyslink-toolkit` and the extension of VS Code are also needed. They are described in the [installation](https://pysyslink.readthedocs.io/en/latest/installation.html) page.

## Components

Each one is a submodule with its own repository:

| Component | Content |
|---|---|
| [PySysLinkBase](https://github.com/PySysLink/PySysLinkBase) | The engine |
| [BlockLibrariesBasicBlocksBasicCpp](https://github.com/PySysLink/BlockLibrariesBasicBlocksBasicCpp) | The basic blocks |
| [BlockTypeSupportsBasicCpp](https://github.com/PySysLink/BlockTypeSupportsBasicCpp) | Libraries of C++ blocks |
| [BlockTypeSupportsBasicPython](https://github.com/PySysLink/BlockTypeSupportsBasicPython) | Blocks with Python code |
| [BlockTypeSupportsSharedLibrary](https://github.com/PySysLink/BlockTypeSupportsSharedLibrary) | Blocks with C++ code, and shared libraries |
| [BlockTypeSupportsFMU](https://github.com/PySysLink/BlockTypeSupportsFMU) | FMU files |
| [BlockTypeSupportsNgspice](https://github.com/PySysLink/BlockTypeSupportsNgspice) | SPICE circuits |
| [BlockTypeSupportsGHDL](https://github.com/PySysLink/BlockTypeSupportsGHDL) | VHDL designs |
| [BlockTypeSupportsBasicCommunication](https://github.com/PySysLink/BlockTypeSupportsBasicCommunication) | Communication with other programs, with OPC UA |

## Building from the Sources

The packages of the releases are enough to use PySysLink. This section is for the developers, and for the systems where they do not work.

### 1. Get the sources

Each component is a submodule:

```sh
git clone --recurse-submodules git@github.com:PySysLink/PySysLinkBaseBundle.git
cd PySysLinkBaseBundle
```

The submodules have SSH addresses. Without an SSH key in GitHub, use HTTPS for all of them:

```sh
git -c url."https://github.com/".insteadOf="git@github.com:" clone --recurse-submodules https://github.com/PySysLink/PySysLinkBaseBundle.git
```

To update them later: `git pull --recurse-submodules && git submodule update --init --recursive`.

### 2. Install the dependencies

In Fedora:

```sh
sudo dnf install gcc-c++ cmake ninja-build git pkgconf-pkg-config boost-devel eigen3-devel yaml-cpp-devel yaml-cpp-static \
    hdf5-devel hdf5-static highfive-devel libaec-static zlib-ng-compat-devel zlib-ng-compat-static libstdc++-static \
    spdlog-devel fmt-devel open62541-devel ghdl python3-devel
```

Python has to be 3.11 or newer. The Ngspice blocks also need the package `libngspice`, only to simulate them. CMake downloads
some other libraries when the bundle is built, so it needs an internet connection.

The static libraries are searched in `/usr/lib64`, so the bundle can not be built directly in distributions that have them in
other folder, like Debian and Ubuntu. Use [Docker](#create-the-packages) there.

### 3. Build and install

```sh
cmake -S . -B build -G Ninja
cmake --build build
sudo cmake --install build
```

It is installed in `/usr/local`. To install it only for your user, without `sudo`, replace the last command with
`cmake --install build --prefix ~/.local`. `PySysLinkBase` has to be in the `PATH`, so `~/.local/bin` too. Do not install it in both
places: the first one of the `PATH` is used.

The build uses all the cores. If there is not enough memory, limit the simultaneous compilations with
`CMAKE_BUILD_PARALLEL_LEVEL=4 cmake --build build`.

After changing the sources, repeat the last two commands: only what has changed is compiled again.

To check the installation:

```sh
PySysLinkBase --help
```

To remove it, delete the files of the list that the installation writes. Install it again before, as `cpack` changes that list:

```sh
sudo cmake --install build
sudo xargs -d '\n' rm < build/install_manifest.txt
```

### Create the packages

After the build, `cpack` creates the `.rpm`, `.deb` and `.tar.gz` packages in the folder `build`. It needs `rpm-build`:

```sh
sudo rm -f build/install_manifest.txt   # After installing with sudo, cpack can not replace it
cd build && cpack
```

These packages only work in distributions as new as the one where they are built, and with the same libraries. The ones of the
releases are built with the [Dockerfile](Dockerfile), in Rocky Linux 8, so that they work in most of the distributions. It has
all the dependencies, and it is also the way to build the bundle in any other distribution:

```sh
docker build -t pysyslink-build .
docker create --name pysyslink-build pysyslink-build
docker cp pysyslink-build:/opt/pysyslink/artifacts .
docker rm pysyslink-build
```

The packages are in the folder `artifacts`. Add `--build-arg CMAKE_BUILD_PARALLEL_LEVEL=4` to the first command to limit the
simultaneous compilations.

### Without log messages

`-DPYSYSLINK_LOGGING=OFF` builds the engine and all the plugins without log messages, and without spdlog nor fmt.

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

## License

PySysLinkBaseBundle and its components have the [GNU General Public License, version 3](LICENSE), except
BlockLibrariesBasicBlocksBasicCpp, that has the Apache License 2.0. PySysLinkBase and the block type supports also have the
[PySysLink Plugin Exception](https://github.com/PySysLink/PySysLinkBase/blob/main/PLUGIN_EXCEPTION.md): the plugins that add
blocks to PySysLink can have any license, also a proprietary one.

The packages also include other libraries. Their licenses are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md): update it
when a dependency is added, or when its version changes in the [Dockerfile](Dockerfile).
