cmake_minimum_required(VERSION 3.20)

project(PySysLinkBaseBundle
    VERSION 0.1.0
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


message(STATUS 
    "PySysLink bundle install prefix: ${CMAKE_INSTALL_PREFIX}"
)



# ------------------------------------------------------------
# Build PySysLinkBase
# ------------------------------------------------------------

ExternalProject_Add(
    PySysLinkBase

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/PySysLinkBase

    CMAKE_ARGS
        -DCMAKE_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
        -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}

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
        -DCMAKE_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
        -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}

)



ExternalProject_Add(
    BlockTypeSupportsBasicPython

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/BlockTypeSupportsBasicPython

    DEPENDS
        PySysLinkBase

    CMAKE_ARGS
        -DCMAKE_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
        -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}

)



ExternalProject_Add(
    BlockTypeSupportsBasicCommunication

    SOURCE_DIR
        ${CMAKE_CURRENT_SOURCE_DIR}/submodules/BlockTypeSupportsBasicCommunication

    DEPENDS
        PySysLinkBase

    CMAKE_ARGS
        -DCMAKE_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
        -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}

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
        -DCMAKE_INSTALL_PREFIX=${CMAKE_INSTALL_PREFIX}
        -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE}

)