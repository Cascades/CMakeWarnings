# Builds small targets with MSVC to check that UniformWarnings really switches warnings
# on, off and to errors.  Driven by tests/run_msvc_test.cmake.
cmake_minimum_required(VERSION 3.15)
project(uniform_warnings_msvc_test C CXX)

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_LIST_DIR}/../../cmake")
include(UniformWarnings)

uniform_warnings_set_compilers(GCC 13 CLANG 17 MSVC 19.40)

# cl defaults to /W1, where C4456 (level 4) and C4100 (level 4) are not shown.
add_library(enabled OBJECT warnings.cpp)
target_uniform_warnings(enabled ENABLE SHADOW_LOCAL UNUSED_PARAMETER)

# /W4 shows both; DISABLE must hide them again.
add_library(disabled OBJECT warnings.cpp)
target_compile_options(disabled PRIVATE /W4)
target_uniform_warnings(disabled DISABLE SHADOW_LOCAL UNUSED_PARAMETER)

add_library(as_error OBJECT warnings.cpp)
target_uniform_warnings(as_error AS_ERROR SHADOW_LOCAL)

# C target: C4255 is off by default; the C++-only and GCC-only flags must not reach cl.
add_library(c_target OBJECT prototypes.c)
target_uniform_warnings(c_target ENABLE STRICT_PROTOTYPES MEMBER_INIT_ORDER SHADOW_LOCAL)

# Same options through add_compile_options-style use.
uniform_warnings_options(dir_options ENABLE SHADOW_LOCAL)
add_library(via_options OBJECT warnings.cpp)
target_compile_options(via_options PRIVATE ${dir_options})

uniform_warnings_describe(SHADOW_LOCAL FRAME_LARGER_THAN)
