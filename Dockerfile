FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt update && apt install -y \
    build-essential \
    cmake \
    ninja-build \
    git \
    pkg-config \
    libboost-all-dev \
    libeigen3-dev \
    libyaml-cpp-dev \
    libhdf5-dev \
    libspdlog-dev \
    python3 \
    python3-dev \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 --branch v2.10.0 \
    https://github.com/BlueBrain/HighFive.git /tmp/HighFive \
    && cmake -S /tmp/HighFive \
             -B /tmp/HighFive/build \
             -DHIGHFIVE_USE_BOOST=OFF \
             -DHIGHFIVE_USE_EIGEN=ON \
             -DCMAKE_INSTALL_PREFIX=/usr/local \
    && cmake --build /tmp/HighFive/build \
    && cmake --install /tmp/HighFive/build

RUN git clone https://github.com/open62541/open62541.git /tmp/open62541 && \
    cd /tmp/open62541 && \
    git submodule update --init --recursive && \
    cmake -S . \
          -B build \
          -DCMAKE_BUILD_TYPE=Release \
          -DCMAKE_INSTALL_PREFIX=/usr/local && \
    cmake --build build -j"$(nproc)" && \
    cmake --install build && \
    rm -rf /tmp/open62541

WORKDIR /opt/pysyslink

COPY . .

RUN cmake -B build \
    -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/opt/pysyslink/install

RUN cmake --build build

RUN cmake --install build

