# Unit tests for UniformWarnings that need no compiler.
#
#   cmake -P tests/test_resolution.cmake            (run from any scratch directory)
#
# Failure cases run in child "cmake -P" processes, written to the current directory.

cmake_minimum_required(VERSION 3.15)
set(MODULE_DIR "${CMAKE_CURRENT_LIST_DIR}/../cmake")
list(APPEND CMAKE_MODULE_PATH "${MODULE_DIR}")
include(UniformWarnings)

set_property(GLOBAL PROPERTY TEST_FAILURES 0)
set_property(GLOBAL PROPERTY TEST_COUNT 0)

function(_count failed)
  get_property(n GLOBAL PROPERTY TEST_COUNT)
  math(EXPR n "${n} + 1")
  set_property(GLOBAL PROPERTY TEST_COUNT ${n})
  if(failed)
    get_property(f GLOBAL PROPERTY TEST_FAILURES)
    math(EXPR f "${f} + 1")
    set_property(GLOBAL PROPERTY TEST_FAILURES ${f})
  endif()
endfunction()

function(expect_equal name actual expected)
  if("${actual}" STREQUAL "${expected}")
    _count(FALSE)
  else()
    _count(TRUE)
    message("FAIL ${name}\n  expected: ${expected}\n  actual:   ${actual}")
  endif()
endfunction()

# expect_flags(<name> "<expected;list>" <uniform_warnings_flags arguments>...)
function(expect_flags name expected)
  uniform_warnings_flags(got ${ARGN})
  expect_equal("${name}" "${got}" "${expected}")
endfunction()

function(expect_contains name list item)
  if("${item}" IN_LIST list)
    _count(FALSE)
  else()
    _count(TRUE)
    message("FAIL ${name}\n  missing: ${item}\n  in:      ${list}")
  endif()
endfunction()

# expect_failure(<name> <regex> <cmake code>): the code must stop with a matching error.
function(expect_failure name regex code)
  set(script "${CMAKE_CURRENT_BINARY_DIR}/uw_fail_${name}.cmake")
  file(WRITE "${script}" "list(APPEND CMAKE_MODULE_PATH \"${MODULE_DIR}\")\ninclude(UniformWarnings)\n${code}\n")
  execute_process(COMMAND "${CMAKE_COMMAND}" -P "${script}"
                  RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
  file(REMOVE "${script}")
  if(rc EQUAL 0)
    _count(TRUE)
    message("FAIL ${name}: expected an error, the script succeeded")
  elseif(NOT "${err}" MATCHES "${regex}")
    _count(TRUE)
    message("FAIL ${name}: error did not match '${regex}':\n${err}")
  else()
    _count(FALSE)
  endif()
endfunction()

# expect_warning(<name> <regex> <cmake code>): the code must succeed and print a matching
# message.  Whitespace in the output is collapsed, since CMake wraps warnings.
function(expect_warning name regex code)
  set(script "${CMAKE_CURRENT_BINARY_DIR}/uw_warn_${name}.cmake")
  file(WRITE "${script}" "list(APPEND CMAKE_MODULE_PATH \"${MODULE_DIR}\")\ninclude(UniformWarnings)\n${code}\n")
  execute_process(COMMAND "${CMAKE_COMMAND}" -P "${script}"
                  RESULT_VARIABLE rc OUTPUT_VARIABLE out ERROR_VARIABLE err)
  file(REMOVE "${script}")
  string(REGEX REPLACE "[ \t\r\n]+" " " text "${out}${err}")
  if(NOT rc EQUAL 0)
    _count(TRUE)
    message("FAIL ${name}: the script failed:\n${err}")
  elseif(NOT "${text}" MATCHES "${regex}")
    _count(TRUE)
    message("FAIL ${name}: output did not match '${regex}':\n${out}${err}")
  else()
    _count(FALSE)
  endif()
endfunction()

# ---------------------------------------------------------------- registry contents
get_property(ids GLOBAL PROPERTY UNIFORM_WARNINGS_IDS)
list(LENGTH ids id_count)
expect_equal("registry has 166 IDs" "${id_count}" 166)
set(empty "")
foreach(id IN LISTS ids)
  get_property(g GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_GCC)
  get_property(c GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_CLANG)
  get_property(m GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_MSVC)
  if(NOT g AND NOT c AND NOT m)
    list(APPEND empty ${id})
  endif()
endforeach()
expect_equal("every ID has a registration" "${empty}" "")

# ---------------------------------------------------------------- per-compiler flags
expect_flags(gcc_shadow_local    "-Wshadow=local" COMPILER GCC VERSION 13 ENABLE SHADOW_LOCAL)
expect_flags(gcc_7_boundary      "-Wshadow=local" COMPILER GCC VERSION 7 ENABLE SHADOW_LOCAL)
expect_flags(gcc_7_5             "-Wshadow=local" COMPILER GCC VERSION 7.5.0 ENABLE SHADOW_LOCAL)
expect_flags(gcc_too_old         ""               COMPILER GCC VERSION 6 ENABLE SHADOW_LOCAL)
expect_flags(gcc_disable         "-Wno-shadow=local" COMPILER GCC VERSION 13 DISABLE SHADOW_LOCAL)
expect_flags(clang_shadow_local  "-Wshadow"       COMPILER CLANG VERSION 17 ENABLE SHADOW_LOCAL)
expect_flags(msvc_enable         "/w14456"        COMPILER MSVC VERSION 19.40 ENABLE SHADOW_LOCAL)
expect_flags(msvc_msc_ver_form   "/wd4456"        COMPILER MSVC VERSION 1940 DISABLE SHADOW_LOCAL)
expect_flags(msvc_as_error       "/w14456;/we4456" COMPILER MSVC VERSION 19.40 AS_ERROR SHADOW_LOCAL)
expect_flags(msvc_too_old        ""               COMPILER MSVC VERSION 19.20 ENABLE BIDI_CHARS)
expect_flags(msvc_new_enough     "/w15255"        COMPILER MSVC VERSION 19.32 ENABLE BIDI_CHARS)
expect_flags(lowercase_id        "-Wshadow=local" COMPILER GCC VERSION 13 ENABLE shadow_local)
expect_flags(gcc_as_error        "-Wsign-compare;-Werror=sign-compare" COMPILER GCC VERSION 13 AS_ERROR SIGN_COMPARE)
expect_flags(no_equivalent       ""               COMPILER MSVC VERSION 19.40 ENABLE MISLEADING_INDENTATION)
expect_flags(latest_version      "-Wxor-used-as-pow" COMPILER GCC VERSION LATEST ENABLE XOR_USED_AS_POW)

# GCC rejects some flags in the other language, so they are limited to it.
expect_flags(gcc_c_only_in_c     "-Wstrict-prototypes" COMPILER GCC VERSION 13 LANGUAGE C ENABLE STRICT_PROTOTYPES)
expect_flags(gcc_c_only_in_cxx   ""               COMPILER GCC VERSION 13 LANGUAGE CXX ENABLE STRICT_PROTOTYPES)
expect_flags(gcc_cxx_only_in_cxx "-Wreorder"      COMPILER GCC VERSION 13 LANGUAGE CXX ENABLE MEMBER_INIT_ORDER)
expect_flags(gcc_cxx_only_in_c   ""               COMPILER GCC VERSION 13 LANGUAGE C ENABLE MEMBER_INIT_ORDER)
# Flags GCC opened up to another language in a later release.
expect_flags(gcc_enum_conv_10_cxx ""                  COMPILER GCC VERSION 10 LANGUAGE CXX ENABLE ENUM_CONVERSION)
expect_flags(gcc_enum_conv_10_c   "-Wenum-conversion" COMPILER GCC VERSION 10 LANGUAGE C ENABLE ENUM_CONVERSION)
expect_flags(gcc_enum_conv_11_cxx "-Wenum-conversion" COMPILER GCC VERSION 11 LANGUAGE CXX ENABLE ENUM_CONVERSION)
expect_flags(gcc_enum_conv_once   "-Wenum-conversion" COMPILER GCC VERSION 13 ENABLE ENUM_CONVERSION)
expect_flags(gcc_null_14_c        ""                  COMPILER GCC VERSION 14 LANGUAGE C ENABLE ZERO_AS_NULL_POINTER_CONSTANT)
expect_flags(gcc_null_15_c "-Wzero-as-null-pointer-constant" COMPILER GCC VERSION 15 LANGUAGE C ENABLE ZERO_AS_NULL_POINTER_CONSTANT)
# The manual says "specific to C" in the text, not the title; GCC 14 rejects it for C++.
expect_flags(gcc_return_mismatch_cxx ""                  COMPILER GCC VERSION 14 LANGUAGE CXX ENABLE RETURN_MISMATCH)
expect_flags(gcc_return_mismatch_c   "-Wreturn-mismatch" COMPILER GCC VERSION 14 LANGUAGE C ENABLE RETURN_MISMATCH)

# Prerequisites (REQUIRES): GCC ignores -Wformat-security without -Wformat.  The prerequisite
# comes with an enable or error, but a disable must not switch all format checks off.
expect_flags(gcc_requires_enable  "-Wformat;-Wformat-security" COMPILER GCC VERSION 13 ENABLE FORMAT_SECURITY)
expect_flags(gcc_requires_error   "-Wformat;-Wformat-security;-Werror=format-security"
             COMPILER GCC VERSION 13 AS_ERROR FORMAT_SECURITY)
expect_flags(gcc_requires_disable "-Wno-format-security" COMPILER GCC VERSION 13 DISABLE FORMAT_SECURITY)
expect_flags(gcc_requires_once    "-Wformat;-Wformat-security;-Wformat-nonliteral"
             COMPILER GCC VERSION 13 ENABLE FORMAT_SECURITY FORMAT_NONLITERAL)
expect_flags(clang_no_requires    "-Wformat-security" COMPILER CLANG VERSION 17 ENABLE FORMAT_SECURITY)

# Flags with values and special spellings.
expect_flags(gcc_value_enable    "-Wframe-larger-than=4096" COMPILER GCC VERSION 13 ENABLE FRAME_LARGER_THAN=4096)
expect_flags(gcc_value_error     "-Wframe-larger-than=4096;-Werror=frame-larger-than=4096"
             COMPILER GCC VERSION 13 AS_ERROR FRAME_LARGER_THAN=4096)
expect_flags(gcc_value_disable   "-Wno-frame-larger-than" COMPILER GCC VERSION 13 DISABLE FRAME_LARGER_THAN)
expect_flags(clang_value_error   "-Wframe-larger-than=100;-Werror=frame-larger-than"
             COMPILER CLANG VERSION 17 AS_ERROR FRAME_LARGER_THAN=100)
expect_flags(gcc_bidi_enable     "-Wbidi-chars=unpaired" COMPILER GCC VERSION 13 ENABLE BIDI_CHARS)
expect_flags(gcc_bidi_disable    "-Wbidi-chars=none" COMPILER GCC VERSION 13 DISABLE BIDI_CHARS)
expect_flags(gcc_bidi_too_old    ""               COMPILER GCC VERSION 11 ENABLE BIDI_CHARS)
expect_flags(clang_cpp_alias     "-Wcpp"          COMPILER CLANG VERSION 17 ENABLE WARNING_DIRECTIVE)

# Shared flags: duplicates collapse, and a disable comes after (and so beats) an enable.
expect_flags(msvc_dedupe         "/w14242;/w14244;/w14254;/w14305"
             COMPILER MSVC VERSION 19.40 ENABLE INT_NARROWING FLOAT_CONVERSION)
expect_flags(gcc_clash           "-Wshadow;-Wno-shadow"
             COMPILER GCC VERSION 13 ENABLE SHADOW_MEMBER DISABLE SHADOW_GLOBAL)
expect_flags(gcc_requires_clash  "-Wformat;-Wformat-security;-Wno-format"
             COMPILER GCC VERSION 13 ENABLE FORMAT_SECURITY DISABLE FORMAT_TYPE_MISMATCH)
expect_warning(clash_warned "share a flag; the disable wins: GCC '-Wshadow' is enabled for SHADOW_MEMBER and disabled for SHADOW_GLOBAL"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE SHADOW_MEMBER DISABLE SHADOW_GLOBAL)")
# GCC reports local shadowing under -Wshadow while that is on, so -Wno-shadow=local cannot
# hide it (checked with GCC 13 and 14); the flags are emitted, with a warning.
expect_flags(gcc_covered         "-Wshadow;-Wno-shadow=local"
             COMPILER GCC VERSION 13 ENABLE SHADOW_GLOBAL DISABLE SHADOW_LOCAL)
expect_warning(covered_warned "GCC '-Wshadow' .enabled for SHADOW_GLOBAL. still reports what '-Wshadow=local' covers, so disabling SHADOW_LOCAL has no effect"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE SHADOW_GLOBAL DISABLE SHADOW_LOCAL)")
expect_warning(detected_version "no GCC version declared; using the CXX compiler's version, 13.2.0[.]"
  "set(CMAKE_CXX_COMPILER_ID GNU)\nset(CMAKE_CXX_COMPILER_VERSION 13.2.0)
uniform_warnings_flags(x COMPILER GCC ENABLE SHADOW_LOCAL)")
expect_warning(older_compiler "GCC 14 is declared, but the CXX compiler is GNU 13.2.0[.] Flags it does not know may be rejected; declare 13.2.0 instead, or set UNIFORM_WARNINGS_CHECK_FLAGS=ON to drop unsupported flags[.]"
  "set(CMAKE_CXX_COMPILER_ID GNU)\nset(CMAKE_CXX_COMPILER_VERSION 13.2.0)
uniform_warnings_set_compilers(GCC 14)\nuniform_warnings_flags(x COMPILER GCC ENABLE SHADOW_LOCAL)")
expect_warning(covered_not_reverse "^$"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE SHADOW_LOCAL DISABLE SHADOW_GLOBAL)")

# ---------------------------------------------------------------- declarations and options
uniform_warnings_set_compilers(GCC 13 CLANG LATEST MSVC 1940)
expect_equal(declared_gcc   "${UNIFORM_WARNINGS_GCC_VERSION}" 13)
expect_equal(declared_clang "${UNIFORM_WARNINGS_CLANG_VERSION}" 24)
expect_equal(declared_msvc  "${UNIFORM_WARNINGS_MSVC_VERSION}" 19.40)

expect_flags(declared_version_used "" COMPILER GCC ENABLE INVALID_SPECIALIZATION)  # GCC 17 only

uniform_warnings_options(opts ENABLE MEMBER_INIT_ORDER STRICT_PROTOTYPES SHADOW_LOCAL)
expect_contains(genex_cxx_only "${opts}" "$<$<COMPILE_LANG_AND_ID:CXX,GNU>:-Wreorder>")
expect_contains(genex_c_only   "${opts}" "$<$<COMPILE_LANG_AND_ID:C,GNU>:-Wstrict-prototypes>")
expect_contains(genex_both     "${opts}"
  "$<$<OR:$<COMPILE_LANG_AND_ID:C,GNU>,$<COMPILE_LANG_AND_ID:CXX,GNU>>:-Wshadow=local>")
expect_contains(genex_clang    "${opts}"
  "$<$<OR:$<COMPILE_LANG_AND_ID:C,Clang,AppleClang>,$<COMPILE_LANG_AND_ID:CXX,Clang,AppleClang>>:-Wreorder-ctor>")
expect_contains(genex_msvc     "${opts}"
  "$<$<OR:$<COMPILE_LANG_AND_ID:C,MSVC>,$<COMPILE_LANG_AND_ID:CXX,MSVC>>:/w14456>")
list(LENGTH opts opt_count)
expect_equal(option_count "${opt_count}" 9)  # 3 each: GCC, Clang (-Wreorder-ctor ...), MSVC (5038 4255 4456)

uniform_warnings_list(shadow_ids CATEGORY shadow)
expect_equal(list_category "${shadow_ids}"
             "SHADOW_LOCAL;SHADOW_PARAMETER;SHADOW_MEMBER;SHADOW_GLOBAL;OVERLOADED_VIRTUAL")
uniform_warnings_list(everywhere AVAILABLE_ON GCC CLANG MSVC)
list(LENGTH everywhere everywhere_count)
uniform_warnings_list(gcc_only_old AVAILABLE_ON GCC)
expect_contains(list_available "${everywhere}" SIGN_COMPARE)
if(everywhere_count LESS 80 OR everywhere_count GREATER 110)
  _count(TRUE)
  message("FAIL list_available_count: ${everywhere_count} IDs available on all three")
else()
  _count(FALSE)
endif()

# ---------------------------------------------------------------- user-defined concepts
uniform_warnings_define(MY_WARNING CATEGORY "Project" DESCRIPTION "Example")
uniform_warnings_register(MY_WARNING GCC 9 "-Wfoo")
uniform_warnings_register(MY_WARNING MSVC 19.20 C4999)
expect_flags(custom_enable  "-Wfoo"    COMPILER GCC VERSION 13 ENABLE MY_WARNING)
expect_flags(custom_disable "-Wno-foo" COMPILER GCC VERSION 13 DISABLE MY_WARNING)
expect_flags(custom_msvc    "/w14999"  COMPILER MSVC VERSION 19.40 ENABLE MY_WARNING)
expect_flags(custom_old     ""         COMPILER GCC VERSION 8 ENABLE MY_WARNING)
uniform_warnings_define(MY_NEEDY CATEGORY "Project")
uniform_warnings_register(MY_NEEDY CLANG 10 "-Wneedy" "-Wneedy-more" REQUIRES "-Wbase")
expect_flags(custom_requires_error   "-Wbase;-Wneedy;-Werror=needy;-Wneedy-more;-Werror=needy-more"
             COMPILER CLANG VERSION 17 AS_ERROR MY_NEEDY)
expect_flags(custom_requires_disable "-Wno-needy;-Wno-needy-more" COMPILER CLANG VERSION 17 DISABLE MY_NEEDY)

# ---------------------------------------------------------------- errors
expect_failure(unknown_id      "unknown warning ID 'SHADOW_LOKAL'.*SHADOW_LOCAL"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE SHADOW_LOKAL)")
expect_failure(missing_value   "FRAME_LARGER_THAN needs a value"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE FRAME_LARGER_THAN)")
expect_failure(unwanted_value  "SHADOW_LOCAL does not take a value"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE SHADOW_LOCAL=3)")
expect_failure(listed_twice    "SHADOW_LOCAL is listed more than once"
  "uniform_warnings_flags(x COMPILER GCC VERSION 13 ENABLE SHADOW_LOCAL DISABLE SHADOW_LOCAL)")
expect_failure(bad_version     "'thirteen' is not a valid GCC version"
  "uniform_warnings_set_compilers(GCC thirteen)")
expect_failure(bad_compiler    "unknown compiler 'ICC'"
  "uniform_warnings_flags(x COMPILER ICC ENABLE SHADOW_LOCAL)")
expect_failure(value_needs_off "'-Wbar=.VALUE.' takes a"
  "uniform_warnings_define(X)\nuniform_warnings_register(X GCC 9 \"-Wbar={VALUE}\")")
expect_failure(duplicate_define "SHADOW_LOCAL is already defined"
  "uniform_warnings_define(SHADOW_LOCAL)")
expect_failure(stray_argument  "unexpected arguments 'SHADOW_LOCAL'"
  "uniform_warnings_options(x SHADOW_LOCAL)")
expect_failure(stray_arguments "unexpected arguments 'SHADOW_LOCAL;SIGN_COMPARE'"
  "uniform_warnings_options(x SHADOW_LOCAL SIGN_COMPARE)")
expect_failure(msvc_requires   "MSVC.: REQUIRES is for GCC"
  "uniform_warnings_define(X)\nuniform_warnings_register(X MSVC 19.20 4999 REQUIRES 4998)")

# ---------------------------------------------------------------- summary
get_property(n GLOBAL PROPERTY TEST_COUNT)
get_property(f GLOBAL PROPERTY TEST_FAILURES)
if(f GREATER 0)
  message(FATAL_ERROR "${f} of ${n} checks failed")
endif()
message("All ${n} checks passed")
