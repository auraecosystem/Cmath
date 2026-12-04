cmake_minimum_required(VERSION 3.20)
project(CMath VERSION 0.1.0 LANGUAGES CXX)

option(CMATH_BUILD_TESTS "Build CMath tests" ON)

add_library(cmath_binary64
    src/complex.cpp
)
add_library(CMath::binary64 ALIAS cmath_binary64)
target_compile_features(cmath_binary64 PUBLIC cxx_std_20)
target_include_directories(cmath_binary64
    PUBLIC
        $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
        $<INSTALL_INTERFACE:include>
)
set_target_properties(cmath_binary64 PROPERTIES
    CXX_EXTENSIONS OFF
    POSITION_INDEPENDENT_CODE ON
)

if(MSVC)
    target_compile_options(cmath_binary64 PRIVATE /W4 /permissive-)
else()
    target_compile_options(cmath_binary64 PRIVATE -Wall -Wextra -Wpedantic)
endif()

if(CMATH_BUILD_TESTS)
    enable_testing()

    add_executable(cmath_binary64_tests tests/test_binary64.cpp)
    target_link_libraries(cmath_binary64_tests PRIVATE CMath::binary64)
    target_compile_features(cmath_binary64_tests PRIVATE cxx_std_20)
    add_test(NAME cmath_binary64_tests COMMAND cmath_binary64_tests)

    add_executable(cmath_conformance_runner tests/conformance_runner.cpp)
    target_link_libraries(cmath_conformance_runner PRIVATE CMath::binary64)
    target_compile_features(cmath_conformance_runner PRIVATE cxx_std_20)
    add_test(
        NAME cmath_reference_conformance
        COMMAND cmath_conformance_runner
                ${CMAKE_CURRENT_SOURCE_DIR}/cmath/tests/conformance/cmath_reference.math
    )

    add_test(
        NAME cmath_parser_numeric_tokens
        COMMAND ${CMAKE_COMMAND}
                -DRUNNER=$<TARGET_FILE:cmath_conformance_runner>
                -DWORK_DIR=${CMAKE_CURRENT_BINARY_DIR}
                -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_parser_numeric_tokens.cmake
    )
endif()
