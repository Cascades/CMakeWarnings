# Checks every registered GCC or Clang flag against a real compiler.
#
#   cmake -DCC=gcc-14 -DCXX=g++-14 -DWORK_DIR=<scratch dir> -P tests/check_flags_accepted.cmake
#
# Each ID is enabled, disabled and made an error on its own, for C and for C++, with the
# flags this module emits for the compiler's own version.  The probe source holds an
# #error, so GCC also reports unknown -Wno- options (it stays quiet about them when a
# compilation has no other diagnostics).  Any diagnostic other than that #error is a
# problem: an unknown option, a flag for the wrong language, or a flag that does nothing
# on its own.
#
# Also reported, for information only: flags registered for later versions that this
# compiler already accepts (the registered version is conservative), and flags held
# back from one language that the compiler would accept there.
cmake_minimum_required(VERSION 3.15)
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
if(NOT version MATCHES "^[0-9]+(\\.[0-9]+)*$")
  message(FATAL_ERROR "could not find the version of ${CC}")
endif()
message("Checking ${family} ${version} (${CC}, ${CXX})")

# Some distributions (Ubuntu among them) build GCC with -Wformat on by default, which
# hides that GCC's -Wformat-* sub-options do nothing without it.  Start every probe from
# upstream GCC's default instead.
set(base_flags "")
if(family STREQUAL "GCC")
  set(base_flags -Wno-format)
endif()

file(MAKE_DIRECTORY "${WORK_DIR}")
# The typedef keeps the file from being an empty translation unit (-Wempty-translation-unit).
# The indented # keeps -Wtraditional quiet ("suggest hiding #error from traditional C").
file(WRITE "${WORK_DIR}/probe.c" "typedef int uw_probe_type;\n #error uw-probe-marker\n")
file(WRITE "${WORK_DIR}/probe.cpp" "typedef int uw_probe_type;\n #error uw-probe-marker\n")
set(compiler_C "${CC}")
set(compiler_CXX "${CXX}")
set(source_C "${WORK_DIR}/probe.c")
set(source_CXX "${WORK_DIR}/probe.cpp")

# Compiles the probe with the given flags; returns the unexpected diagnostics, one per line.
# The variable probe_options can add options (an ID's companion option, see below).
function(probe lang out)
  execute_process(COMMAND ${compiler_${lang}} -fsyntax-only ${base_flags} ${probe_options} ${ARGN} "${source_${lang}}"
                  OUTPUT_VARIABLE o ERROR_VARIABLE e)
  string(REGEX REPLACE "[][;]" "_" text "${o}${e}")
  string(REPLACE "\n" ";" lines "${text}")
  set(issues "")
  foreach(line IN LISTS lines)
    if(line MATCHES "(warning|error|note): " AND NOT line MATCHES "uw-probe-marker")
      string(APPEND issues "      ${line}\n")
    endif()
  endforeach()
  set(${out} "${issues}" PARENT_SCOPE)
endfunction()

# The detector must notice unknown options in all three forms.
foreach(lang C CXX)
  foreach(bogus -Wuw-bogus-flag -Wno-uw-bogus-flag -Werror=uw-bogus-flag)
    probe(${lang} issues ${bogus})
    if(issues STREQUAL "")
      message(FATAL_ERROR "self-check: ${lang} compiler did not report ${bogus}")
    endif()
  endforeach()
  probe(${lang} issues)
  if(NOT issues STREQUAL "")
    message(FATAL_ERROR "self-check: unexpected diagnostics with no flags:\n${issues}")
  endif()
endforeach()

uniform_warnings_list(all_ids)
set(problems "")
set(problem_count 0)
set(checked 0)
set(id_count 0)
set(early "")
set(cross_lang "")
# The value used for IDs that take one: a size for the size limits, else a level, except
# for the flags whose values are words or versions.
set(sample_ABI 11)
set(sample_ALIGNED_NEW all)
set(sample_NORMALIZED nfc)
set(sample_LEADING_WHITESPACE spaces)
set(sample_TRAILING_WHITESPACE any)
# Flags that do nothing, and say so, without another option (their descriptions say "needs").
set(companion_STRICT_FLEX_ARRAYS -fstrict-flex-arrays)
foreach(id IN LISTS all_ids)
  get_property(takes_value GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE)
  set(sample 2)
  if(takes_value STREQUAL "REQUIRED")
    set(sample 64)
  endif()
  if(DEFINED sample_${id})
    set(sample "${sample_${id}}")
  endif()
  if(takes_value STREQUAL "REQUIRED")
    set(on_requests "${id}=${sample}")
  elseif(takes_value STREQUAL "OPTIONAL")
    set(on_requests "${id}" "${id}=${sample}")  # both the bare flag and the value form
  else()
    set(on_requests "${id}")
  endif()
  list(GET on_requests -1 on_request)
  set(runs "")
  foreach(request IN LISTS on_requests)
    list(APPEND runs "ENABLE|${request}" "AS_ERROR|${request}")
  endforeach()
  list(APPEND runs "DISABLE|${id}")
  set(id_used FALSE)
  set(probe_options ${companion_${id}})
  foreach(lang C CXX)
    foreach(run IN LISTS runs)
      string(REPLACE "|" ";" run "${run}")
      list(GET run 0 mode)
      list(GET run 1 request)
      uniform_warnings_flags(flags COMPILER ${family} VERSION ${version} LANGUAGE ${lang} ${mode} ${request})
      if(NOT flags)
        continue()
      endif()
      set(id_used TRUE)
      math(EXPR checked "${checked} + 1")
      probe(${lang} issues ${flags})
      if(NOT issues STREQUAL "")
        string(REPLACE ";" " " shown "${flags}")
        string(APPEND problems "  ${id} ${lang} ${mode}: ${shown}\n${issues}")
        math(EXPR problem_count "${problem_count} + 1")
      endif()
    endforeach()

    # Informational: flags registered for a later version, or held back from this language.
    uniform_warnings_flags(now COMPILER ${family} VERSION ${version} LANGUAGE ${lang} ENABLE ${on_request})
    uniform_warnings_flags(latest COMPILER ${family} VERSION LATEST LANGUAGE ${lang} ENABLE ${on_request})
    if(lang STREQUAL "C")
      set(other CXX)
    else()
      set(other C)
    endif()
    uniform_warnings_flags(other_now COMPILER ${family} VERSION ${version} LANGUAGE ${other} ENABLE ${on_request})
    foreach(flag IN LISTS latest)
      if(NOT flag IN_LIST now)
        probe(${lang} issues ${flag})
        if(issues STREQUAL "")
          list(APPEND early "${id} ${lang} ${flag}")
        endif()
      endif()
    endforeach()
    foreach(flag IN LISTS other_now)
      if(NOT flag IN_LIST now AND NOT flag IN_LIST latest)
        probe(${lang} issues ${flag})
        if(issues STREQUAL "")
          list(APPEND cross_lang "${id} ${lang} ${flag}")
        endif()
      endif()
    endforeach()
  endforeach()
  if(id_used)
    math(EXPR id_count "${id_count} + 1")
  endif()
endforeach()

if(early)
  list(REMOVE_DUPLICATES early)
  string(REPLACE ";" "\n  " shown "${early}")
  message("Info: accepted by ${family} ${version} although registered for a later version:\n  ${shown}")
endif()
if(cross_lang)
  string(REPLACE ";" "\n  " shown "${cross_lang}")
  message("Info: accepted by ${family} ${version} in a language they are not registered for:\n  ${shown}")
endif()
message("${family} ${version}: ${id_count} IDs, ${checked} flag sets compiled, ${problem_count} with problems")
if(problem_count GREATER 0)
  message(FATAL_ERROR "Problems:\n${problems}")
endif()
message("All flags accepted")
