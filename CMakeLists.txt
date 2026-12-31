cmake_minimum_required(VERSION 3.20)

project(
    PySysLinkBaseBundle
    VERSION 0.4.1
)

include(ExternalProject)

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

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

# The staging directory goes in CMAKE_PREFIX_PATH so that the components are built against the ones of this bundle, and
# not against the ones that may already be installed in the system.
set(COMMON_CMAKE_ARGS
    -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}
    -DCMAKE_INSTALL_PREFIX=${BUNDLE_INSTALL_PREFIX}
    -DCMAKE_PREFIX_PATH=${BUNDLE_INSTALL_PREFIX}
)

# The plugins take this option from the package of PySysLinkBase
option(PYSYSLINK_LOGGING "Include the log messages. Without them, spdlog and fmt are not needed" ON)

# The tests of the components, and the ones in the tests folder, that need all of them. Run them with ctest.
option(BUNDLE_TESTS "Build the tests" OFF)
if(BUNDLE_TESTS)
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    list(APPEND COMMON_CMAKE_ARGS -DPython3_EXECUTABLE=${Python3_EXECUTABLE})
endif()

# ------------------------------------------------------------
# Components
# ------------------------------------------------------------

set(BUNDLE_COMPONENTS "")

# The ones without automatic tests
set(COMPONENTS_WITHOUT_TESTS BlockTypeSupportsBasicCommunication)

# add_component(<name of the submodule> [<components that it needs>...])
function(add_component NAME)
    set(COMPONENT_TESTS ${BUNDLE_TESTS})
    if(NAME IN_LIST COMPONENTS_WITHOUT_TESTS)
        set(COMPONENT_TESTS OFF)
    endif()
    set(COMPONENT_ARGS "")
    if(NAME STREQUAL "PySysLinkBase")
        set(COMPONENT_ARGS -DPYSYSLINK_LOGGING=${PYSYSLINK_LOGGING} -DPYSYSLINK_RELEASE_VERSION=${PROJECT_VERSION})
    endif()
    # CMAKE_PREFIX_PATH does not change the packages that a previous build has already found in other place
    foreach(DEPENDENCY ${ARGN})
        string(REGEX REPLACE "^(BlockTypeSupports.*)$" "\\1Support" PACKAGE ${DEPENDENCY})
        list(APPEND COMPONENT_ARGS -D${PACKAGE}_DIR=${BUNDLE_INSTALL_PREFIX}/lib/cmake/${PACKAGE})
    endforeach()
    ExternalProject_Add(
        ${NAME}
        SOURCE_DIR ${CMAKE_CURRENT_SOURCE_DIR}/submodules/${NAME}
        DEPENDS ${ARGN}
        CMAKE_ARGS ${COMMON_CMAKE_ARGS} -DBUILD_TESTING=${COMPONENT_TESTS} ${COMPONENT_ARGS}
        # Look for changes in the sources each time that the bundle is built
        BUILD_ALWAYS ON
        # With Ninja, build one component at a time. Each one already uses all the cores.
        USES_TERMINAL_BUILD ON
    )
    set(BUNDLE_COMPONENTS ${BUNDLE_COMPONENTS} ${NAME} PARENT_SCOPE)
endfunction()

add_component(PySysLinkBase)
add_component(BlockTypeSupportsBasicCpp PySysLinkBase)
add_component(BlockTypeSupportsBasicPython PySysLinkBase)
add_component(BlockTypeSupportsBasicCommunication PySysLinkBase)
add_component(BlockTypeSupportsFMU PySysLinkBase)
add_component(BlockTypeSupportsGHDL PySysLinkBase)
add_component(BlockTypeSupportsNgspice PySysLinkBase)
add_component(BlockTypeSupportsSharedLibrary PySysLinkBase)
add_component(BlockLibrariesBasicBlocksBasicCpp PySysLinkBase BlockTypeSupportsBasicCpp)

# ------------------------------------------------------------
# Aggregate target
# ------------------------------------------------------------

add_custom_target(
    PySysLinkBaseBundle_All
    ALL
    DEPENDS ${BUNDLE_COMPONENTS}
)

# ------------------------------------------------------------
# Tests
# ------------------------------------------------------------

if(BUNDLE_TESTS)
    enable_testing()
    add_subdirectory(tests)
endif()

# ------------------------------------------------------------
# Install staged files
# ------------------------------------------------------------

foreach(STAGED_DIRECTORY bin include lib)
    install(
        DIRECTORY ${BUNDLE_INSTALL_PREFIX}/${STAGED_DIRECTORY}/
        DESTINATION ${STAGED_DIRECTORY}
        USE_SOURCE_PERMISSIONS
        PATTERN "__pycache__" EXCLUDE
    )
endforeach()

# All the packages need the texts of the licenses of the libraries that are linked statically
install(
    FILES LICENSE THIRD_PARTY_NOTICES.md submodules/PySysLinkBase/PLUGIN_EXCEPTION.md
    DESTINATION share/doc/PySysLinkBaseBundle
)
install(
    FILES submodules/BlockLibrariesBasicBlocksBasicCpp/LICENSE
    DESTINATION share/doc/PySysLinkBaseBundle
    RENAME LICENSE-BlockLibrariesBasicBlocksBasicCpp
)

# The CMake files of the components have the path of the staging directory. Make them relative to their own location
# (<prefix>/lib/cmake/<component>), so that plugins can be built against the installed bundle.
install(CODE "set(BUNDLE_STAGING_PREFIX \"${BUNDLE_INSTALL_PREFIX}\")")
install(CODE [[
    file(GLOB COMPONENT_CMAKE_FILES
        "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/PySysLinkBase/*.cmake"
        "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/BlockTypeSupports*/*.cmake"
        "$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/lib/cmake/BlockLibraries*/*.cmake"
    )
    foreach(COMPONENT_CMAKE_FILE IN LISTS COMPONENT_CMAKE_FILES)
        file(READ "${COMPONENT_CMAKE_FILE}" CONTENT)
        string(REPLACE "${BUNDLE_STAGING_PREFIX}" "\${CMAKE_CURRENT_LIST_DIR}/../../.." NEW_CONTENT "${CONTENT}")
        if(NOT NEW_CONTENT STREQUAL CONTENT)
            file(WRITE "${COMPONENT_CMAKE_FILE}" "${NEW_CONTENT}")
        endif()
    endforeach()
]])

# ------------------------------------------------------------
# CPack
# ------------------------------------------------------------

set(CPACK_PACKAGE_NAME "PySysLinkBaseBundle")
set(CPACK_PACKAGE_VENDOR "PySysLink")
set(CPACK_PACKAGE_CONTACT "pellousabiaga@gmail.com")

set(CPACK_PACKAGE_DESCRIPTION_SUMMARY
    "PySysLink complete runtime bundle")

set(CPACK_RESOURCE_FILE_LICENSE "${CMAKE_CURRENT_SOURCE_DIR}/LICENSE")

set(CPACK_PACKAGE_VERSION
    ${PROJECT_VERSION})

set(CPACK_PACKAGE_FILE_NAME
    "${CPACK_PACKAGE_NAME}-${PROJECT_VERSION}-${CMAKE_SYSTEM_NAME}-${CMAKE_SYSTEM_PROCESSOR}")

# CPACK_PACKAGING_INSTALL_PREFIX is not set: by default it is /usr for the DEB and the RPM, and the root of the package for
# the TGZ.

set(CPACK_GENERATOR "DEB;RPM;TGZ")

# ------------------------------------------------------------
# Debian
# ------------------------------------------------------------

set(CPACK_DEBIAN_PACKAGE_MAINTAINER "Pello Usabiaga")

# Only actual runtime dependencies.
# Python is currently the only non-system dependency left.
# set(CPACK_DEBIAN_PACKAGE_DEPENDS "libpython3.14")

find_program(DPKG_CMD dpkg)

if(DPKG_CMD)
    execute_process(
        COMMAND ${DPKG_CMD} --print-architecture
        OUTPUT_VARIABLE CPACK_DEBIAN_PACKAGE_ARCHITECTURE
        OUTPUT_STRIP_TRAILING_WHITESPACE
    )
endif()

if(CMAKE_SYSTEM_PROCESSOR MATCHES "x86_64|amd64")
    set(CPACK_DEBIAN_PACKAGE_ARCHITECTURE "amd64")
elseif(CMAKE_SYSTEM_PROCESSOR MATCHES "aarch64|arm64")
    set(CPACK_DEBIAN_PACKAGE_ARCHITECTURE "arm64")
else()
    message(FATAL_ERROR
        "Unsupported architecture: ${CMAKE_SYSTEM_PROCESSOR}"
    )
endif()

# ------------------------------------------------------------
# RPM
# ------------------------------------------------------------

# The basic blocks are Apache-2.0, and the rest of PySysLink GPL-3.0-only. The other ones are of the libraries of
# THIRD_PARTY_NOTICES.md
set(CPACK_RPM_PACKAGE_LICENSE
    "GPL-3.0-only AND Apache-2.0 AND MPL-2.0 AND BSD-3-Clause AND BSD-2-Clause AND MIT AND BSL-1.0 AND Zlib AND GPL-3.0-or-later WITH GCC-exception-3.1")
set(CPACK_RPM_PACKAGE_RELEASE 1)

# The VPI bridge is loaded by GHDL, which already has this library. Without this, the package could not be installed
# without GHDL.
set(CPACK_RPM_SPEC_MORE_DEFINE "%global __requires_exclude ^libghdlvpi\\\\.so.*$")


include(CPack)