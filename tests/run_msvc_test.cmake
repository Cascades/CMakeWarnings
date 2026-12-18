# Configures and builds tests/msvc_project with MSVC and checks the compiler output.
#
#   cmake -DWORK_DIR=<empty scratch dir> -P tests/run_msvc_test.cmake
#
# Run from a Visual Studio developer prompt (cl.exe on PATH); needs Ninja.
cmake_minimum_required(VERSION 3.15)
if(NOT WORK_DIR)
  message(FATAL_ERROR "pass -DWORK_DIR=<scratch directory>")
endif()
set(src "${CMAKE_CURRENT_LIST_DIR}/msvc_project")
set(bin "${WORK_DIR}/msvc_build")
file(REMOVE_RECURSE "${bin}")

execute_process(COMMAND "${CMAKE_COMMAND}" -S "${src}" -B "${bin}" -G Ninja
                        -DCMAKE_C_COMPILER=cl -DCMAKE_CXX_COMPILER=cl -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
                RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
message("${out}${err}")
if(NOT rc EQUAL 0)
  message(FATAL_ERROR "configure failed")
endif()

set(failures 0)
# check(<text> <if() condition...>).  A macro reads its arguments twice, so a regex given
# here must use [(] or [.] rather than a backslash escape, and must not contain ';'.
macro(check text)
  if(${ARGN})
    message("ok   ${text}")
  else()
    message("FAIL ${text}")
    math(EXPR failures "${failures} + 1")
  endif()
endmacro()

function(build_in dir target out_rc out_text)
  execute_process(COMMAND "${CMAKE_COMMAND}" --build "${dir}" --target ${target}
                  RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
  set(${out_rc} ${rc} PARENT_SCOPE)
  set(${out_text} "${out}${err}" PARENT_SCOPE)
endfunction()

macro(build target out_rc out_text)
  build_in("${bin}" ${target} ${out_rc} ${out_text})
endmacro()

build(enabled rc text)
check("enabled: builds" rc EQUAL 0)
check("enabled: C4456 (SHADOW_LOCAL) reported at default /W1" text MATCHES "warning C4456")
check("enabled: C4100 (UNUSED_PARAMETER) reported at default /W1" text MATCHES "warning C4100")

build(disabled rc text)
check("disabled: builds" rc EQUAL 0)
check("disabled: /W4 warnings C4456 and C4100 suppressed" NOT text MATCHES "C4456|C4100")

build(as_error rc text)
check("as_error: build fails" NOT rc EQUAL 0)
check("as_error: C4456 reported as an error" text MATCHES "error C4456")

build(c_target rc text)
check("c_target: builds" rc EQUAL 0)
check("c_target: C4255 (STRICT_PROTOTYPES) reported" text MATCHES "warning C4255")
check("c_target: no GCC/Clang flags or unknown-option warnings" NOT text MATCHES "D9002|D9014|-W")

build(via_options rc text)
check("via_options: uniform_warnings_options() output works" text MATCHES "warning C4456")

file(READ "${bin}/compile_commands.json" commands)
check("compile_commands.json contains /w14456" commands MATCHES "/w14456")
check("compile_commands.json has no GCC/Clang flags" NOT commands MATCHES "-Wshadow|-Wstrict-prototypes|-Wreorder")

# A second project: a declared version newer than the compiler in use must warn, and
# UNIFORM_WARNINGS_CHECK_FLAGS must not disturb MSVC (it only tests GCC/Clang flags).
set(src2 "${WORK_DIR}/msvc_project2")
set(bin2 "${WORK_DIR}/msvc_build2")
file(REMOVE_RECURSE "${src2}" "${bin2}")
file(MAKE_DIRECTORY "${src2}")
file(COPY "${src}/warnings.cpp" DESTINATION "${src2}")
file(TO_CMAKE_PATH "${CMAKE_CURRENT_LIST_DIR}/../cmake" module_dir)
file(WRITE "${src2}/CMakeLists.txt" "cmake_minimum_required(VERSION 3.15)
project(uw_msvc_test2 CXX)
list(APPEND CMAKE_MODULE_PATH \"${module_dir}\")
include(UniformWarnings)
set(UNIFORM_WARNINGS_CHECK_FLAGS ON)
uniform_warnings_set_compilers(MSVC 99.0)
add_library(newer OBJECT warnings.cpp)
target_uniform_warnings(newer ENABLE SHADOW_LOCAL)
")
execute_process(COMMAND "${CMAKE_COMMAND}" -S "${src2}" -B "${bin2}" -G Ninja -DCMAKE_CXX_COMPILER=cl
                RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
string(REGEX REPLACE "[ \t\r\n]+" " " text "${out}${err}")  # CMake wraps warnings
check("newer: configures" rc EQUAL 0)
check("newer: warns that MSVC 99.0 is newer than the compiler, with the advice"
      text MATCHES "MSVC 99.0 is declared, but the CXX compiler is MSVC [0-9.]+[.] .* set UNIFORM_WARNINGS_CHECK_FLAGS=ON to drop unsupported flags")
build_in("${bin2}" newer rc text)
check("newer: C4456 still reported with UNIFORM_WARNINGS_CHECK_FLAGS=ON" text MATCHES "warning C4456")

if(failures GREATER 0)
  message(FATAL_ERROR "${failures} MSVC checks failed")
endif()
message("All MSVC checks passed")
