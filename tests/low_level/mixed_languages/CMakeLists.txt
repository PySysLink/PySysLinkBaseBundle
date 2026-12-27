cmake_minimum_required(VERSION 3.20)
project(Pendulum LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(PySysLinkBase REQUIRED)
find_package(BlockTypeSupportsSharedLibrarySupport REQUIRED)

add_library(pendulum SHARED pendulum.cpp)
target_include_directories(pendulum PRIVATE ${PySysLinkBase_INCLUDE_DIRS} ${BLOCK_TYPE_SUPPORTS_SHARED_LIBRARY_SUPPORT_INCLUDE_DIRS})
target_link_libraries(pendulum PRIVATE PySysLinkBase::PySysLinkBase)
