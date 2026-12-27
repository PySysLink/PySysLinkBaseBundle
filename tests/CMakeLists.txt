# The tests of each component, with their own ctest
foreach(COMPONENT ${BUNDLE_COMPONENTS})
    if(NOT COMPONENT IN_LIST COMPONENTS_WITHOUT_TESTS)
        ExternalProject_Get_Property(${COMPONENT} BINARY_DIR)
        add_test(NAME ${COMPONENT} COMMAND ${CMAKE_CTEST_COMMAND} --test-dir ${BINARY_DIR} --output-on-failure)
    endif()
endforeach()

# The reference models, with the staged installation
execute_process(COMMAND ${Python3_EXECUTABLE} -c "import pytest, scipy, pysyslink_toolkit" RESULT_VARIABLE PYTHON_TESTS_ERROR ERROR_QUIET)
if(PYTHON_TESTS_ERROR EQUAL 0)
    ExternalProject_Get_Property(BlockTypeSupportsFMU BINARY_DIR)
    foreach(LEVEL low_level high_level)
        add_test(NAME ${LEVEL}_models COMMAND ${Python3_EXECUTABLE} -m pytest -q -p no:cacheprovider ${CMAKE_CURRENT_SOURCE_DIR}/test_${LEVEL}.py)
        set_tests_properties(${LEVEL}_models PROPERTIES ENVIRONMENT
            "PYTHONDONTWRITEBYTECODE=1;PYSYSLINK_PREFIX=${BUNDLE_INSTALL_PREFIX};PYSYSLINK_LOGGING=$<BOOL:${PYSYSLINK_LOGGING}>;REFERENCE_FMUS_DIR=${BINARY_DIR}/tests/reference_fmus")
    endforeach()
else()
    message(STATUS "The reference models will not be tested, they need the Python packages pytest, scipy and pysyslink_toolkit")
endif()
