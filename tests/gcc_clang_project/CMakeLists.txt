# Builds small targets with GCC or Clang to check that UniformWarnings really switches
# warnings on, off and to errors.  Driven by tests/run_gcc_clang_test.cmake.
cmake_minimum_required(VERSION 3.15)
project(uniform_warnings_gcc_clang_test C CXX)

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_LIST_DIR}/../../cmake")
include(UniformWarnings)

# No versions are declared here, so the compiler in use supplies its own.

# Neither warning is on by default.  STRICT_PROTOTYPES and RETURN_MISMATCH are C-only on
# GCC, so they must not reach the C++ compiler.
add_library(enabled OBJECT warnings.cpp)
target_uniform_warnings(enabled ENABLE SHADOW_LOCAL UNUSED_PARAMETER STRICT_PROTOTYPES RETURN_MISMATCH)

# Switched on beforehand; DISABLE must switch them off again.
add_library(disabled OBJECT warnings.cpp)
target_compile_options(disabled PRIVATE -Wall -Wextra
  $<$<CXX_COMPILER_ID:GNU>:-Wshadow=local> $<$<NOT:$<CXX_COMPILER_ID:GNU>>:-Wshadow>)
target_uniform_warnings(disabled DISABLE SHADOW_LOCAL UNUSED_PARAMETER)

add_library(as_error OBJECT warnings.cpp)
target_uniform_warnings(as_error AS_ERROR SHADOW_LOCAL)

# C target: the C++-only flags must not reach the C compiler.
add_library(c_target OBJECT prototypes.c)
target_uniform_warnings(c_target ENABLE STRICT_PROTOTYPES MEMBER_INIT_ORDER SHADOW_LOCAL)

uniform_warnings_options(dir_options ENABLE SHADOW_LOCAL)
add_library(via_options OBJECT warnings.cpp)
target_compile_options(via_options PRIVATE ${dir_options})

# A value: -Wframe-larger-than=64, and as an error (GCC: -Werror=frame-larger-than=64).
add_library(frame OBJECT frame.c)
target_uniform_warnings(frame ENABLE FRAME_LARGER_THAN=64)
add_library(frame_error OBJECT frame.c)
target_uniform_warnings(frame_error AS_ERROR FRAME_LARGER_THAN=64)

# A prerequisite: GCC ignores -Wformat-security without -Wformat.  -Wno-format first stands
# in for upstream GCC's default (Ubuntu builds GCC with -Wformat on).
add_library(format OBJECT format.c)
target_compile_options(format PRIVATE -Wno-format)
target_uniform_warnings(format ENABLE FORMAT_SECURITY)
add_library(format_disabled OBJECT format.c)
target_compile_options(format_disabled PRIVATE -Wformat -Wformat-security)
target_uniform_warnings(format_disabled DISABLE FORMAT_SECURITY)

# Overlapping shadow flags.  GCC: -Wshadow (SHADOW_GLOBAL) still reports local shadowing,
# so disabling SHADOW_LOCAL has no effect (configure warns); the reverse works.  Clang has
# one -Wshadow for both, so the disable wins either way (configure warns).
add_library(global_not_local OBJECT shadow_kinds.cpp)
target_uniform_warnings(global_not_local ENABLE SHADOW_GLOBAL DISABLE SHADOW_LOCAL)
add_library(local_not_global OBJECT shadow_kinds.cpp)
target_uniform_warnings(local_not_global ENABLE SHADOW_LOCAL DISABLE SHADOW_GLOBAL)

# Declared versions are directory-scoped: older ones there drop newer mappings.
add_subdirectory(old_declared)
