cmake_minimum_required(VERSION 3.20)

project(
    PySysLinkBaseBundle
    VERSION 0.1.0
)

include(ExternalProject)
include(InstallRequiredSystemLibraries)

# ------------------------------------------------------------
# Installation prefix
# ------------------------------------------------------------

if(CMAKE_INSTALL_PREFIX_INITIALIZED_TO_DEFAULT)

    set(
        CMAKE_INSTALL_PREFIX
        "/usr/local"
        CACHE PATH
        "Install path"
        FORCE
    )

endif()

message(STATUS "PySysLink bundle install prefix: ${CMAKE_INSTALL_PREFIX}")

# ------------------------------------------------------------
# Internal staging directory
# ------------------------------------------------------------

set(
    BUNDLE_INSTALL_PREFIX
    "${CMAKE_BINARY_DIR}/bundle_install${CMAKE_INSTALL_PREFIX}"
)

message(STATUS "Bundle staging directory: ${BUNDLE_INSTALL_PREFIX}")

# ------------------------------------------------------------
# Common CMake arguments
# ------------------------------------------------------------

set(COMMON_CMAKE_ARGS
    -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}
    -DCMAKE_INSTALL_PREFIX=${BUNDLE_INSTALL_PREFIX}
)

# ------------------------------------------------------------
# Build PySysLinkBase
# ------------------------------------------------------------

ExternalProject_Add(
    PySysLinkBase

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/PySysLinkBase

    CMAKE_ARGS
        ${COMMON_CMAKE_ARGS}

    BUILD_ALWAYS OFF
)

# ------------------------------------------------------------
# Build BlockTypeSupports
# ------------------------------------------------------------

ExternalProject_Add(
    BlockTypeSupportsBasicCpp

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/BlockTypeSupportsBasicCpp

    DEPENDS
        PySysLinkBase

    CMAKE_ARGS
        ${COMMON_CMAKE_ARGS}
)

ExternalProject_Add(
    BlockTypeSupportsBasicPython

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/BlockTypeSupportsBasicPython

    DEPENDS
        PySysLinkBase

    CMAKE_ARGS
        ${COMMON_CMAKE_ARGS}
)

ExternalProject_Add(
    BlockTypeSupportsBasicCommunication

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/BlockTypeSupportsBasicCommunication

    DEPENDS
        PySysLinkBase

    CMAKE_ARGS
        ${COMMON_CMAKE_ARGS}
)

# ------------------------------------------------------------
# Build block libraries
# ------------------------------------------------------------

ExternalProject_Add(
    BlockLibrariesBasicBlocksBasicCpp

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/BlockLibrariesBasicBlocksBasicCpp

    DEPENDS
        PySysLinkBase
        BlockTypeSupportsBasicCpp

    CMAKE_ARGS
        ${COMMON_CMAKE_ARGS}
)

# ------------------------------------------------------------
# Aggregate target
# ------------------------------------------------------------

add_custom_target(
    PySysLinkBaseBundle_All
    DEPENDS
        PySysLinkBase
        BlockTypeSupportsBasicCpp
        BlockTypeSupportsBasicPython
        BlockTypeSupportsBasicCommunication
        BlockLibrariesBasicBlocksBasicCpp
)

# ------------------------------------------------------------
# Install staged files
# ------------------------------------------------------------

install(
    DIRECTORY
        ${BUNDLE_INSTALL_PREFIX}/
    DESTINATION .
    USE_SOURCE_PERMISSIONS
)

# ------------------------------------------------------------
# CPack
# ------------------------------------------------------------

set(CPACK_PACKAGE_NAME "PySysLinkBaseBundle")
set(CPACK_PACKAGE_VENDOR "PySysLink")
set(CPACK_PACKAGE_CONTACT "pellousabiaga@gmail.com")

set(CPACK_PACKAGE_DESCRIPTION_SUMMARY
    "PySysLink complete runtime bundle")

set(CPACK_PACKAGE_VERSION
    ${PROJECT_VERSION})

set(CPACK_PACKAGE_FILE_NAME
    "${CPACK_PACKAGE_NAME}-${PROJECT_VERSION}-${CMAKE_SYSTEM_NAME}-${CMAKE_SYSTEM_PROCESSOR}")

set(CPACK_PACKAGING_INSTALL_PREFIX "/")

set(CPACK_GENERATOR "DEB;RPM;TGZ")

# ------------------------------------------------------------
# Debian
# ------------------------------------------------------------

set(CPACK_DEBIAN_PACKAGE_MAINTAINER "Pello Usabiaga")

set(CPACK_DEBIAN_PACKAGE_DEPENDS
    "libboost-all-dev,
     libyaml-cpp-dev,
     libspdlog-dev,
     libfmt-dev,
     libhdf5-dev,
     python3"
)

find_program(DPKG_CMD dpkg)

if(DPKG_CMD)
    execute_process(
        COMMAND ${DPKG_CMD} --print-architecture
        OUTPUT_VARIABLE CPACK_DEBIAN_PACKAGE_ARCHITECTURE
        OUTPUT_STRIP_TRAILING_WHITESPACE
    )
endif()

# ------------------------------------------------------------
# RPM
# ------------------------------------------------------------

set(CPACK_RPM_PACKAGE_LICENSE "Apache-2.0")
set(CPACK_RPM_PACKAGE_RELEASE 1)


include(CPack)