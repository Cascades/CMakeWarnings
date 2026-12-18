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
# 166 concepts, 1143 GCC/Clang flags and 963 MSVC warnings (README.md quotes these numbers).
expect_equal("registry has 2272 IDs" "${id_count}" 2272)
set(unique_ids ${ids})
list(REMOVE_DUPLICATES unique_ids)
list(LENGTH unique_ids unique_count)
expect_equal("registry IDs are unique" "${unique_count}" "${id_count}")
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

# Optional values: the bare flag, or the flag with the value.
expect_flags(gcc_optional_bare    "-Wformat"   COMPILER GCC VERSION 13 ENABLE FORMAT)
expect_flags(gcc_optional_value   "-Wformat=2" COMPILER GCC VERSION 13 ENABLE FORMAT=2)
expect_flags(gcc_optional_error   "-Wformat=2;-Werror=format" COMPILER GCC VERSION 13 AS_ERROR FORMAT=2)
expect_flags(gcc_optional_disable "-Wno-format" COMPILER GCC VERSION 13 DISABLE FORMAT)
expect_flags(clang_optional_value "-Wformat=2;-Werror=format" COMPILER CLANG VERSION 17 AS_ERROR FORMAT=2)
expect_flags(gcc_concept_level    "-Wimplicit-fallthrough=3" COMPILER GCC VERSION 13 ENABLE IMPLICIT_FALLTHROUGH=3)
expect_flags(msvc_value_ignored   "/w15262"    COMPILER MSVC VERSION 19.40 ENABLE IMPLICIT_FALLTHROUGH=3)
# A value form newer than its flag: -Warray-bounds=n is documented from GCC 5.
expect_flags(gcc_value_too_old    "-Warray-bounds"   COMPILER GCC VERSION 4.9 ENABLE ARRAY_BOUNDS=2)
expect_flags(gcc_value_new_enough "-Warray-bounds=2" COMPILER GCC VERSION 5 ENABLE ARRAY_BOUNDS=2)
expect_flags(gcc_value_bare       "-Warray-bounds"   COMPILER GCC VERSION 13 ENABLE ARRAY_BOUNDS)
# A prerequisite comes first, so that it cannot reset a level another ID sets.
expect_flags(gcc_prerequisite_first "-Wformat;-Wformat=2;-Wformat-security"
             COMPILER GCC VERSION 13 ENABLE FORMAT=2 FORMAT_SECURITY)
# Required values, for flags that have no bare form.
expect_flags(gcc_required_value   "-Wlarger-than=1000" COMPILER GCC VERSION 13 ENABLE LARGER_THAN=1000)
expect_flags(gcc_required_disable "-Wno-larger-than"   COMPILER GCC VERSION 13 DISABLE LARGER_THAN)
expect_warning(describe_value "GCC 13: -Wformat\\[=<value>\\]"
  "uniform_warnings_set_compilers(GCC 13)\nuniform_warnings_describe(FORMAT)")
expect_warning(describe_value_later "GCC 4.9: -Warray-bounds \\[not yet: -Warray-bounds\\[=<value>\\] from 5\\]"
  "uniform_warnings_set_compilers(GCC 4.9)\nuniform_warnings_describe(ARRAY_BOUNDS)")

# One ID per warning: named after the flag (shared by GCC and Clang) or the MSVC number.
expect_flags(flag_id_gcc_only     "-Wuseless-cast" COMPILER GCC VERSION 13 LANGUAGE CXX ENABLE USELESS_CAST)
expect_flags(flag_id_gcc_c_later  ""               COMPILER GCC VERSION 13 LANGUAGE C ENABLE USELESS_CAST)
expect_flags(flag_id_gcc_c_14     "-Wuseless-cast" COMPILER GCC VERSION 14 LANGUAGE C ENABLE USELESS_CAST)
expect_flags(flag_id_not_clang    ""               COMPILER CLANG VERSION 17 ENABLE USELESS_CAST)
expect_flags(flag_id_not_msvc     ""               COMPILER MSVC VERSION 19.40 ENABLE USELESS_CAST)
expect_flags(flag_id_clang_only   "-Wcomma"        COMPILER CLANG VERSION 17 ENABLE COMMA)
expect_flags(flag_id_shared_gcc   "-Wc++20-compat" COMPILER GCC VERSION 13 LANGUAGE CXX ENABLE CXX20_COMPAT)
expect_flags(flag_id_shared_clang "-Wno-c++20-compat" COMPILER CLANG VERSION 17 DISABLE CXX20_COMPAT)
expect_flags(flag_id_hash         "-W#warnings;-Werror=#warnings" COMPILER CLANG VERSION 17 AS_ERROR HASH_WARNINGS)
expect_flags(flag_id_renamed      "-Wignored-attributes" COMPILER GCC VERSION 13 ENABLE GCC_IGNORED_ATTRIBUTES)
expect_flags(flag_id_concept_name "-Wattributes"   COMPILER GCC VERSION 13 ENABLE IGNORED_ATTRIBUTES)
expect_flags(msvc_id              "/w14061;/we4061" COMPILER MSVC VERSION 19.40 AS_ERROR C4061)
expect_flags(msvc_id_elsewhere    ""               COMPILER GCC VERSION 13 ENABLE C4061)
expect_flags(msvc_id_too_old      ""               COMPILER MSVC VERSION 19.20 ENABLE C5255)
# Fixes from compiling every flag with GCC 13 and 14 (tests/check_flags_accepted.cmake).
expect_flags(flag_id_cxx_only     ""               COMPILER GCC VERSION 14 LANGUAGE C ENABLE CAST_USER_DEFINED)
expect_flags(flag_id_renamed_error "-Wc11-c2x-compat;-Werror=c11-c2x-compat"
             COMPILER GCC VERSION 13 LANGUAGE C AS_ERROR C11_C2X_COMPAT)
expect_flags(flag_id_renamed_error_14 "-Wc11-c2x-compat;-Werror=c11-c23-compat"
             COMPILER GCC VERSION 14 LANGUAGE C AS_ERROR C11_C2X_COMPAT)
expect_flags(flag_id_level_error  "-Waligned-new=all;-Werror=aligned-new=all"
             COMPILER GCC VERSION 13 LANGUAGE CXX AS_ERROR ALIGNED_NEW=all)
expect_flags(flag_id_misprint     "-Wno-packed-bitfield-compat" COMPILER GCC VERSION 13 DISABLE PACKED_BITFIELD_COMPAT)
expect_flags(flag_id_tested_since "-Wpsabi"        COMPILER GCC VERSION 13 ENABLE PSABI)
expect_failure(flag_id_skipped    "unknown warning ID 'PEDANTIC_MS_FORMAT'"
  "uniform_warnings_flags(f COMPILER GCC VERSION 13 ENABLE PEDANTIC_MS_FORMAT)")
expect_failure(flag_id_needs_value "ABI needs a value"
  "uniform_warnings_flags(f COMPILER GCC VERSION 13 ENABLE ABI)")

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
list(SUBLIST shadow_ids 0 5 shadow_concepts)  # concepts come first
expect_equal(list_category "${shadow_concepts}"
             "SHADOW_LOCAL;SHADOW_PARAMETER;SHADOW_MEMBER;SHADOW_GLOBAL;OVERLOADED_VIRTUAL")
expect_contains(list_category_flag "${shadow_ids}" SHADOW_FIELD)
expect_contains(list_category_msvc "${shadow_ids}" C4457)
uniform_warnings_list(shadow_concepts_only CONCEPTS CATEGORY shadow)
expect_equal(list_concepts "${shadow_concepts_only}"
             "SHADOW_LOCAL;SHADOW_PARAMETER;SHADOW_MEMBER;SHADOW_GLOBAL;OVERLOADED_VIRTUAL")
uniform_warnings_list(all_concepts CONCEPTS)
list(LENGTH all_concepts concept_count)
expect_equal(list_concepts_count "${concept_count}" 166)
uniform_warnings_list(shadow_everywhere CATEGORY shadow AVAILABLE_ON GCC CLANG MSVC)
expect_equal(list_category_everywhere "${shadow_everywhere}"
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
uniform_warnings_define(MY_LEVELS CATEGORY "Project")
uniform_warnings_list(concepts_with_mine CONCEPTS)
expect_contains(list_concepts_user "${concepts_with_mine}" MY_LEVELS)
uniform_warnings_register(MY_LEVELS GCC 9 "-Wlevels[={VALUE}]")
expect_flags(custom_optional_bare    "-Wlevels"   COMPILER GCC VERSION 13 ENABLE MY_LEVELS)
expect_flags(custom_optional_value   "-Wlevels=3" COMPILER GCC VERSION 13 ENABLE MY_LEVELS=3)
expect_flags(custom_optional_error   "-Wlevels=3;-Werror=levels" COMPILER GCC VERSION 13 AS_ERROR MY_LEVELS=3)
expect_flags(custom_optional_disable "-Wno-levels" COMPILER GCC VERSION 13 DISABLE MY_LEVELS)
uniform_warnings_define(MY_RENAMED)
uniform_warnings_register(MY_RENAMED GCC 9 -Wold-name ERROR -Werror=new-name)
expect_flags(custom_error_form "-Wold-name;-Werror=new-name" COMPILER GCC VERSION 13 AS_ERROR MY_RENAMED)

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

# ---------------------------------------------------------------- registry entries
# The registry is generated with its entries written out (calling the functions for every ID
# made including the module slow).  Each entry must be what uniform_warnings_register()
# stores for the same mapping, and TAKES_VALUE must agree with the entries.
uniform_warnings_define(UW_ENTRY_CHECK)
set(bad_entries "")
set(entry_count 0)
foreach(id IN LISTS ids)
  set(expected_takes "")
  foreach(family GCC CLANG MSVC)
    get_property(entries GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_${family})
    foreach(entry IN LISTS entries)
      string(REPLACE "|" ";" parts "${entry}")
      list(GET parts 0 since)
      list(GET parts 1 lang)
      list(GET parts 2 on)
      list(GET parts 3 off)
      list(GET parts 4 err)
      list(GET parts 5 valued)
      set(args ${family} ${since})
      if(NOT lang STREQUAL "ALL")
        list(APPEND args LANG ${lang})
      endif()
      if(family STREQUAL "MSVC")
        string(SUBSTRING "${on}" 3 -1 code)  # /w1NNNN
        list(APPEND args ${code})
      elseif(off STREQUAL "")
        list(APPEND args "-Wuw-entry-check" REQUIRES "${on}")  # a prerequisite comes first
      else()
        if(valued STREQUAL "")
          list(APPEND args "${on}")
        else()
          list(APPEND args "${on}[={VALUE}]")
        endif()
        string(REGEX REPLACE "^-W" "-Wno-" derived_off "${on}")
        if(NOT off STREQUAL derived_off)
          list(APPEND args OFF "${off}")
        endif()
        string(REGEX REPLACE "^-W" "" name "${on}")
        if(family STREQUAL "CLANG")
          string(REGEX REPLACE "=.*$" "" name "${name}")
        endif()
        if(NOT err STREQUAL "-Werror=${name}")
          list(APPEND args ERROR "${err}")
        endif()
      endif()
      set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_UW_ENTRY_CHECK_${family} "")
      uniform_warnings_register(UW_ENTRY_CHECK ${args})
      get_property(made GLOBAL PROPERTY UNIFORM_WARNINGS_UW_ENTRY_CHECK_${family})
      list(GET made 0 made)
      if(NOT made STREQUAL entry)
        list(APPEND bad_entries "${id} ${family}: stored '${entry}', registering gives '${made}'")
      endif()
      math(EXPR entry_count "${entry_count} + 1")
      if(on MATCHES "{VALUE}")
        set(expected_takes REQUIRED)
      elseif(NOT valued STREQUAL "" AND expected_takes STREQUAL "")
        set(expected_takes OPTIONAL)
      endif()
    endforeach()
  endforeach()
  get_property(takes GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE)
  if(NOT "${takes}" STREQUAL "${expected_takes}")
    list(APPEND bad_entries "${id}: TAKES_VALUE is '${takes}', its entries say '${expected_takes}'")
  endif()
endforeach()
string(REPLACE ";" "\n  " bad_shown "${bad_entries}")
expect_equal("registry entries match uniform_warnings_register (${entry_count} checked)" "${bad_shown}" "")

# ---------------------------------------------------------------- summary
get_property(n GLOBAL PROPERTY TEST_COUNT)
get_property(f GLOBAL PROPERTY TEST_FAILURES)
if(f GREATER 0)
  message(FATAL_ERROR "${f} of ${n} checks failed")
endif()
message("All ${n} checks passed")
