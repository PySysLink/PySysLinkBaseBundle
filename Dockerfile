# GHDL is needed to build BlockTypeSupportsGHDL, and there is no package for Rocky Linux 8. It is built in its own stage
# because the GNAT package (from EPEL) needs an older gcc than the last one of the distribution, hence the --nobest.
FROM rockylinux:8 AS ghdl-builder

RUN dnf -y install epel-release dnf-plugins-core && \
    dnf config-manager --set-enabled powertools && \
    dnf -y --nobest install \
        gcc-gnat-8.5.0-27.el8 \
        libgnat-static-8.5.0-27.el8 \
        gcc-c++ \
        make \
        git \
        diffutils \
        zlib-devel

RUN git clone --depth 1 --branch v5.1.1 \
        https://github.com/ghdl/ghdl.git /tmp/ghdl && \
    cd /tmp/ghdl && \
    ./configure --prefix=/opt/ghdl && \
    make GNATMAKE="gnatmake -j0" && \
    make install


FROM rockylinux:8


ENV DEBIAN_FRONTEND=noninteractive

ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

# Enable additional repositories
RUN dnf -y update && \
    dnf -y install epel-release dnf-plugins-core && \
    dnf config-manager --set-enabled powertools && \
    dnf clean all && \
    rm -rf /var/cache/dnf

RUN dnf -y update && \
    dnf -y install \
        gcc \
        gcc-c++ \
        make \
        cmake \
        ninja-build \
        git \
        pkg-config \
        boost-devel \
        eigen3-devel \
        yaml-cpp-devel \
        hdf5-devel \
        hdf5-static \
        python3.11 \
        python3.11-devel \
        python3.11-pip \
        rpm-build \
        zlib-static \
        libstdc++-static \
        yaml-cpp-static \
        && \
    dnf clean all && \
    rm -rf /var/cache/dnf

# HighFive
RUN git clone --depth 1 --branch v2.10.0 \
        https://github.com/BlueBrain/HighFive.git /tmp/HighFive && \
    cmake -S /tmp/HighFive \
        -B /tmp/HighFive/build \
        -G Ninja \
        -DHIGHFIVE_USE_BOOST=OFF \
        -DHIGHFIVE_USE_EIGEN=ON \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr/local && \
    cmake --build /tmp/HighFive/build && \
    cmake --install /tmp/HighFive/build && \
    rm -rf /tmp/HighFive

# open62541
RUN git clone --depth 1 \
        https://github.com/open62541/open62541.git /tmp/open62541 && \
    cd /tmp/open62541 && \
    git submodule update --init --recursive && \
    cmake -S . \
        -B build \
        -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
        -DCMAKE_INSTALL_PREFIX=/usr/local && \
    cmake --build build && \
    cmake --install build && \
    rm -rf /tmp/open62541

ENV PKG_CONFIG_PATH=/usr/local/lib/pkgconfig:/usr/local/lib64/pkgconfig:/usr/lib64/pkgconfig:/usr/share/pkgconfig


# libaec, the free implementation of SZIP that HDF5 uses. The original one can not be used: its license only allows to
# compress for non-commercial use, and that is not compatible with the GPL. The package of the distribution does not have
# the static library.
RUN git clone --depth 1 --branch v1.1.8 \
        https://github.com/Deutsches-Klimarechenzentrum/libaec.git /tmp/libaec && \
    cmake -S /tmp/libaec \
        -B /tmp/libaec/build \
        -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_SHARED_LIBS=OFF \
        -DBUILD_TESTING=OFF && \
    cmake --build /tmp/libaec/build && \
    cp /tmp/libaec/build/src/libsz.a /usr/lib64/libsz.a && \
    rm -rf /tmp/libaec


RUN git clone --depth 1 --branch 9.1.0 \
        https://github.com/fmtlib/fmt.git /tmp/fmt && \
    cmake -S /tmp/fmt \
        -B /tmp/fmt/build \
        -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_SHARED_LIBS=OFF \
        -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
        -DFMT_TEST=OFF \
        -DFMT_DOC=OFF \
        -DFMT_INSTALL=ON \
        -DCMAKE_INSTALL_PREFIX=/usr/local && \
    cmake --build /tmp/fmt/build && \
    cmake --install /tmp/fmt/build && \
    rm -rf /tmp/fmt

# spdlog
RUN git clone --depth 1 --branch v1.14.1 \
        https://github.com/gabime/spdlog.git /tmp/spdlog && \
    cmake -S /tmp/spdlog \
        -B /tmp/spdlog/build \
        -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DSPDLOG_BUILD_SHARED=OFF \
        -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
        -DSPDLOG_FMT_EXTERNAL=OFF \
        -DSPDLOG_BUILD_EXAMPLE=OFF \
        -DSPDLOG_BUILD_TESTS=OFF \
        -DSPDLOG_BUILD_BENCH=OFF \
        -DCMAKE_INSTALL_PREFIX=/usr/local && \
    cmake --build /tmp/spdlog/build && \
    cmake --install /tmp/spdlog/build && \
    rm -rf /tmp/spdlog

    
# GHDL
COPY --from=ghdl-builder /opt/ghdl /opt/ghdl
ENV PATH="/opt/ghdl/bin:${PATH}"

WORKDIR /opt/pysyslink

# Optional limit of simultaneous compilations, for computers with little memory:
#   docker build --build-arg CMAKE_BUILD_PARALLEL_LEVEL=8 .
ARG CMAKE_BUILD_PARALLEL_LEVEL

COPY . .

RUN rm -rf build

RUN cmake -S . \
    -B build \
    -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/opt/pysyslink/install 

RUN cmake --build build

RUN cmake --install build

RUN cd build && cpack

RUN mkdir -p /opt/pysyslink/artifacts && \
    cp build/*.deb build/*.rpm build/*.tar.gz /opt/pysyslink/artifacts/
