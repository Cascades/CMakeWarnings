# Configures and builds tests/gcc_clang_project with GCC or Clang and checks the compiler
# output, then builds a second project that declares versions newer than the compiler and
# relies on UNIFORM_WARNINGS_CHECK_FLAGS to drop the flags it does not know.
#
#   cmake -DCC=gcc-14 -DCXX=g++-14 -DWORK_DIR=<scratch dir> -P tests/run_gcc_clang_test.cmake
#
# Needs Ninja, and CMake 3.19 or newer to run (it reads compile_commands.json).
cmake_minimum_required(VERSION 3.19)
foreach(var CC CXX WORK_DIR)
  if(NOT ${var})
    message(FATAL_ERROR "pass -D${var}=...")
  endif()
endforeach()
list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_LIST_DIR}/../cmake")
include(UniformWarnings)
set(ENV{LC_ALL} C)  # plain quotes in diagnostics

execute_process(COMMAND ${CC} --version OUTPUT_VARIABLE banner ERROR_QUIET)
if(banner MATCHES "clang version ([0-9]+\\.[0-9]+(\\.[0-9]+)?)")
  set(family CLANG)
  set(version "${CMAKE_MATCH_1}")
else()
  set(family GCC)
  execute_process(COMMAND ${CC} -dumpfullversion OUTPUT_VARIABLE version
                  OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
endif()
message("Testing ${family} ${version} (${CC}, ${CXX})")
get_filename_component(tag "${CC}" NAME)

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

# Configures a project; the output, with whitespace collapsed (CMake wraps warnings), goes
# to <out_text>.
function(configure src bin out_rc out_text)
  file(REMOVE_RECURSE "${bin}")
  execute_process(COMMAND "${CMAKE_COMMAND}" -S "${src}" -B "${bin}" -G Ninja
                          "-DCMAKE_C_COMPILER=${CC}" "-DCMAKE_CXX_COMPILER=${CXX}"
                          -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
                  RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
  string(REGEX REPLACE "[ \t\r\n]+" " " text "${out}${err}")
  set(${out_rc} ${rc} PARENT_SCOPE)
  set(${out_text} "${text}" PARENT_SCOPE)
  if(NOT rc EQUAL 0)
    message("${out}${err}")
  endif()
endfunction()

function(build_in dir target out_rc out_text)
  execute_process(COMMAND "${CMAKE_COMMAND}" --build "${dir}" --target ${target}
                  RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
  set(${out_rc} ${rc} PARENT_SCOPE)
  set(${out_text} "${out}${err}" PARENT_SCOPE)
endfunction()

# The compile command for the source file whose path ends in <name>.
function(command_for bin name out)
  file(READ "${bin}/compile_commands.json" json)
  string(JSON count LENGTH "${json}")
  math(EXPR last "${count} - 1")
  set(found "")
  foreach(i RANGE ${last})
    string(JSON file GET "${json}" ${i} file)
    string(LENGTH "${name}" n)
    string(LENGTH "${file}" fn)
    math(EXPR at "${fn} - ${n}")
    if(at GREATER_EQUAL 0)
      string(SUBSTRING "${file}" ${at} -1 tail)
      if(tail STREQUAL name)
        string(JSON found GET "${json}" ${i} command)
        break()
      endif()
    endif()
  endforeach()
  set(${out} "${found}" PARENT_SCOPE)
endfunction()

# Match diagnostics by their wording: Ninja's progress lines name the source files
# (shadow_kinds.cpp), so a bare word such as "shadow" is not enough.
# Diagnostics about the options themselves rather than the code.
set(bad_option "unrecognized command-line option|unknown warning option|is valid for [^ ]+ but not for|ignored without|no option -W")
set(local_shadow "shadows a (previous )?local|shadows a local")
set(global_shadow "shadows a global|shadows a variable in the global namespace")

# ---------------------------------------------------------------- main project
set(src "${CMAKE_CURRENT_LIST_DIR}/gcc_clang_project")
set(bin "${WORK_DIR}/${tag}_build")
configure("${src}" "${bin}" rc config)
if(NOT rc EQUAL 0)
  message(FATAL_ERROR "configure failed")
endif()
check("configure: no version declared, so the compiler's own is used"
      config MATCHES "no ${family} version declared. using the CXX compiler's version, ${version}")

build_in("${bin}" enabled rc text)
check("enabled: builds" rc EQUAL 0)
check("enabled: SHADOW_LOCAL reported" text MATCHES "${local_shadow}")
check("enabled: UNUSED_PARAMETER reported" text MATCHES "unused parameter")
check("enabled: no option complaints (C-only flags kept from C++)" NOT text MATCHES "${bad_option}")

build_in("${bin}" disabled rc text)
check("disabled: builds" rc EQUAL 0)
check("disabled: shadowing and unused parameter switched off again"
      NOT text MATCHES "${local_shadow}|${global_shadow}|unused parameter")

build_in("${bin}" as_error rc text)
check("as_error: build fails" NOT rc EQUAL 0)
check("as_error: shadowing reported as an error" text MATCHES "error: declaration (of 'y' )?shadows")
check("as_error: no option complaints" NOT text MATCHES "${bad_option}")

build_in("${bin}" c_target rc text)
check("c_target: builds" rc EQUAL 0)
check("c_target: STRICT_PROTOTYPES reported" text MATCHES "-Wstrict-prototypes")
check("c_target: no option complaints (C++-only flags kept from C)" NOT text MATCHES "${bad_option}")

build_in("${bin}" via_options rc text)
check("via_options: uniform_warnings_options() output works" text MATCHES "${local_shadow}")

build_in("${bin}" frame rc text)
check("frame: builds" rc EQUAL 0)
check("frame: FRAME_LARGER_THAN=64 reported" text MATCHES "warning: [^\n]*(frame size|stack frame)")

build_in("${bin}" frame_error rc text)
check("frame_error: build fails" NOT rc EQUAL 0)
check("frame_error: frame size reported as an error" text MATCHES "error: [^\n]*(frame size|stack frame)")
check("frame_error: no option complaints" NOT text MATCHES "${bad_option}")

build_in("${bin}" format rc text)
check("format: builds" rc EQUAL 0)
check("format: FORMAT_SECURITY reported with -Wformat off beforehand" text MATCHES "-Wformat-security")
check("format: no option complaints" NOT text MATCHES "${bad_option}")

build_in("${bin}" format_disabled rc text)
check("format_disabled: builds" rc EQUAL 0)
check("format_disabled: FORMAT_SECURITY switched off again" NOT text MATCHES "-Wformat-security")

build_in("${bin}" global_not_local rc global_text)
build_in("${bin}" local_not_global rc local_text)
if(family STREQUAL "GCC")
  check("configure: warns that -Wshadow overrides disabling SHADOW_LOCAL"
        config MATCHES "GCC '-Wshadow' [(]enabled for SHADOW_GLOBAL[)] still reports what '-Wshadow=local' covers")
  check("global_not_local: global shadowing reported" global_text MATCHES "${global_shadow}")
  check("global_not_local: local shadowing still reported, as warned" global_text MATCHES "${local_shadow}")
  check("local_not_global: local shadowing reported" local_text MATCHES "${local_shadow}")
  check("local_not_global: global shadowing switched off" NOT local_text MATCHES "${global_shadow}")
else()
  check("configure: warns that -Wshadow is shared and the disable wins"
        config MATCHES "CLANG '-Wshadow' is enabled for SHADOW_GLOBAL and disabled for SHADOW_LOCAL")
  check("global_not_local: the disable wins" NOT global_text MATCHES "${local_shadow}|${global_shadow}")
  check("local_not_global: the disable wins" NOT local_text MATCHES "${local_shadow}|${global_shadow}")
endif()

build_in("${bin}" old_declared rc text)
check("old_declared: builds" rc EQUAL 0)
command_for("${bin}" "old_declared/old.cpp" old_command)
command_for("${bin}" "gcc_clang_project/warnings.cpp" top_command)
if(family STREQUAL "GCC")
  check("old_declared: GCC 6 has no -Wshadow=local" NOT old_command MATCHES "-Wshadow")
  check("old_declared: GCC 6 has -Wreorder" old_command MATCHES "-Wreorder")
  check("top level: not affected by the subdirectory" top_command MATCHES "-Wshadow=local")
else()
  check("old_declared: Clang 9 has -Wshadow" old_command MATCHES "-Wshadow")
  check("old_declared: Clang 9 has no -Wreorder-ctor" NOT old_command MATCHES "-Wreorder")
  check("top level: not affected by the subdirectory" top_command MATCHES "-Wshadow")
endif()
file(READ "${bin}/compile_commands.json" commands)
check("compile_commands.json has no MSVC options" NOT commands MATCHES "/w[1de][0-9]")

# ---------------------------------------------------------------- newer versions declared
# Every ID whose flags at LATEST include some this compiler's version does not have.
uniform_warnings_list(all_ids)
set(newer_ids "")
set(newer_flags "")
foreach(id IN LISTS all_ids)
  get_property(takes_value GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE)
  set(request "${id}")
  if(takes_value)
    set(request "${id}=64")
  endif()
  uniform_warnings_flags(now COMPILER ${family} VERSION ${version} LANGUAGE CXX ENABLE ${request})
  uniform_warnings_flags(latest COMPILER ${family} VERSION LATEST LANGUAGE CXX ENABLE ${request})
  foreach(flag IN LISTS latest)
    if(NOT flag IN_LIST now)
      list(APPEND newer_ids "${request}")
      list(APPEND newer_flags "${flag}")
    endif()
  endforeach()
endforeach()
list(REMOVE_DUPLICATES newer_ids)
list(LENGTH newer_flags newer_count)
message("${newer_count} flags are registered for ${family} versions after ${version}")

set(src2 "${WORK_DIR}/${tag}_newer_project")
set(bin2 "${WORK_DIR}/${tag}_newer_build")
file(REMOVE_RECURSE "${src2}")
file(MAKE_DIRECTORY "${src2}")
file(WRITE "${src2}/newer.cpp" "int newer_cpp() { return 0; }\n")
file(WRITE "${src2}/newer.c" "int newer_c(void) { return 0; }\n")
file(TO_CMAKE_PATH "${CMAKE_CURRENT_LIST_DIR}/../cmake" module_dir)
string(REPLACE ";" " " newer_list "${newer_ids}")
file(WRITE "${src2}/CMakeLists.txt" "cmake_minimum_required(VERSION 3.15)
project(uw_newer_test C CXX)
list(APPEND CMAKE_MODULE_PATH \"${module_dir}\")
include(UniformWarnings)
set(UNIFORM_WARNINGS_CHECK_FLAGS ON)
uniform_warnings_set_compilers(GCC LATEST CLANG LATEST)
add_library(newer OBJECT newer.cpp newer.c)
target_uniform_warnings(newer ENABLE SHADOW_LOCAL ${newer_list})
")
configure("${src2}" "${bin2}" rc config)
check("newer: configures" rc EQUAL 0)
check("newer: warns that the declared version is newer than the compiler, with the advice"
      config MATCHES "${family} [0-9]+ is declared, but the CXX compiler is [A-Za-z]+ ${version}[.] .* set UNIFORM_WARNINGS_CHECK_FLAGS=ON")
build_in("${bin2}" newer rc text)
check("newer: builds" rc EQUAL 0)
check("newer: no option complaints (unknown flags dropped)" NOT text MATCHES "${bad_option}")
command_for("${bin2}" "newer.cpp" newer_command)
check("newer: flags the compiler has are kept" newer_command MATCHES "-Wshadow")
set(dropped 0)
foreach(flag IN LISTS newer_flags)
  string(FIND "${newer_command}" " ${flag}" at)
  if(at EQUAL -1)
    math(EXPR dropped "${dropped} + 1")
  endif()
endforeach()
message("     ${dropped} of the ${newer_count} newer flags were dropped by UNIFORM_WARNINGS_CHECK_FLAGS")
check("newer: newer flags dropped" newer_count EQUAL 0 OR dropped GREATER 0)

if(failures GREATER 0)
  message(FATAL_ERROR "${failures} ${family} checks failed")
endif()
message("All ${family} ${version} checks passed")
