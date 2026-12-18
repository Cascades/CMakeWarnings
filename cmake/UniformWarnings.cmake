#[=======================================================================[.rst:
UniformWarnings
---------------

Turn compiler warnings on or off by name, the same way on GCC, Clang and MSVC.
Every warning of the three compilers has an ID, of one of two kinds:

* a *concept*, matched across the compilers, such as ``SHADOW_LOCAL`` or
  ``SIGN_COMPARE``;
* a *compiler warning*: each other warning, named after its flag
  (``-Wuseless-cast`` is ``USELESS_CAST``; a GCC and a Clang flag of the same
  name share the ID) or its MSVC number (``C4061``).

The registry (``UniformWarningsRegistry.cmake``) records, for each ID and
compiler, which flags or warning numbers implement it and from which compiler
version.  An ID does nothing on a compiler that lacks the warning, so any ID
can be used in a build for any compiler.

The concepts, with the flags behind each, are in the "Warning IDs" tables of
``README.md`` and in ``cross_compiler_warning_map.csv``; every ID is in
``docs/warning-ids.md`` and ``warning_ids.csv``.

Usage
^^^^^

.. code-block:: cmake

  list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_LIST_DIR}/path/to/cmake")
  include(UniformWarnings)

  # Once, near the top: the compiler versions whose warning sets you want.
  uniform_warnings_set_compilers(GCC 13 CLANG 17 MSVC 19.40)

  target_uniform_warnings(mylib PRIVATE
    ENABLE   SHADOW_LOCAL SHADOW_PARAMETER SIGN_COMPARE IMPLICIT_FALLTHROUGH
    DISABLE  UNUSED_PARAMETER
    AS_ERROR MISSING_RETURN FORMAT_TYPE_MISMATCH)

Commands
^^^^^^^^

``uniform_warnings_set_compilers([GCC <ver>] [CLANG <ver>] [MSVC <ver>])``
  Declares the compiler versions to target, like a policy version: a warning
  is used for a compiler only if it was registered at or below the declared
  version, so upgrading a compiler does not change the warning set.  ``<ver>``
  may be ``LATEST`` (the versions surveyed for the registry).  MSVC versions
  are compiler versions such as ``19.40``; the ``_MSC_VER`` form ``1940`` also
  works.  The versions are stored in the variables
  ``UNIFORM_WARNINGS_<GCC|CLANG|MSVC>_VERSION`` of the calling directory (and
  so apply to its subdirectories); they may also be set directly or on the
  command line.  A compiler that is not declared uses the version of the
  compiler actually in use, when it is that compiler.  If a declared version
  is newer than the compiler in use, a warning is printed, because the
  compiler may reject flags it does not know.

``target_uniform_warnings(<target> [PUBLIC|PRIVATE|INTERFACE] [ENABLE <id>...] [DISABLE <id>...] [AS_ERROR <id>...])``
  Adds the options to ``<target>`` with ``target_compile_options``.  The scope
  defaults to ``PRIVATE`` (``INTERFACE`` for interface libraries).
  ``ENABLE`` turns warnings on, ``DISABLE`` turns them off, and ``AS_ERROR``
  turns them on as errors.  An ID that takes a value is written ``ID=value``,
  e.g. ``FRAME_LARGER_THAN=4096``.  Some IDs need a value; others take one
  optionally (``FORMAT`` gives ``-Wformat``, ``FORMAT=2`` gives ``-Wformat=2``).

``uniform_warnings_options(<out-var> [ENABLE ...] [DISABLE ...] [AS_ERROR ...])``
  Stores the same options, as generator expressions, in ``<out-var>``; for
  ``add_compile_options`` or any other command that takes compile options.

``uniform_warnings_flags(<out-var> COMPILER <GCC|CLANG|MSVC> [VERSION <ver>] [LANGUAGE <C|CXX>] [ENABLE ...] [DISABLE ...] [AS_ERROR ...])``
  Stores the plain flags for one compiler, without generator expressions.
  ``VERSION`` defaults to the declared or detected version, else ``LATEST``.

``uniform_warnings_list(<out-var> [CONCEPTS] [CATEGORY <text>] [AVAILABLE_ON <compiler>...])``
  Stores the IDs, concepts first.  ``CONCEPTS`` keeps only concepts (IDs you
  define count as concepts); ``CATEGORY`` keeps those whose category contains
  ``<text>`` (case-insensitive); ``AVAILABLE_ON`` keeps those available, at
  the declared versions, on every listed compiler.

``uniform_warnings_describe(<id>...)``
  Prints what each ID maps to on each compiler.

``uniform_warnings_define(<id> [CATEGORY <text>] [QUALITY <text>] [DESCRIPTION <text>])`` and
``uniform_warnings_register(<id> <GCC|CLANG|MSVC> <since-version> [LANG <C|CXX>] <flag-or-code>... [OFF <flag>...] [ERROR <flag>...] [REQUIRES <flag>...])``
  Add your own concepts, or extra mappings for existing ones.  For GCC and
  Clang, give the flags that enable the warning (``-Wfoo``); the disable form
  ``-Wno-foo`` and the error form ``-Werror=foo`` are derived, unless ``OFF``
  lists the disable forms or ``ERROR`` the error forms (one per flag).  A flag
  may contain ``{VALUE}``, which is filled from ``ID=value``; such a flag needs
  ``OFF``.  A flag written ``-Wfoo[={VALUE}]`` takes an optional value: ``ID``
  gives ``-Wfoo`` and ``ID=2`` gives ``-Wfoo=2``.  ``LANG``
  limits the flags to C or C++ (GCC rejects some flags in the other
  language).  ``REQUIRES`` lists flags without which the others do nothing
  (GCC ignores ``-Wformat-security`` unless ``-Wformat`` is on); they are
  added before the others when the ID is enabled or made an error, and left
  alone when it is disabled.  For MSVC, give warning numbers (``4456`` or
  ``C4456``).

Variables
^^^^^^^^^

``UNIFORM_WARNINGS_CHECK_FLAGS``
  If true, every GCC or Clang flag for the compiler in use is first tested
  with ``check_c_compiler_flag``/``check_cxx_compiler_flag``, and unsupported
  flags are dropped.  Off by default because each test is a compile (the
  results are cached).

How options are emitted
^^^^^^^^^^^^^^^^^^^^^^^

* GCC (``GNU``) and Clang (``Clang``, ``AppleClang``, including clang-cl):
  ``-Wfoo``, ``-Wno-foo``, and ``-Wfoo -Werror=foo`` for ``AS_ERROR``.  A few
  GCC flags bring a prerequisite when enabled: ``FORMAT_SECURITY`` gives
  ``-Wformat -Wformat-security``.
* MSVC: ``/w1NNNN`` (the warning is shown from ``/W1`` up), ``/wdNNNN``, and
  ``/w1NNNN /weNNNN`` for ``AS_ERROR``.
* Each option is wrapped in ``$<COMPILE_LANG_AND_ID:...>`` so that it only
  reaches the compiler and language it belongs to (C and C++ only).
* Enables come before disables.  When an enabled ID and a disabled ID share a
  flag on some compiler (e.g. Clang's ``-Wshadow`` covers all the ``SHADOW_*``
  IDs), the disable wins and an author warning names the clash.  An author
  warning also names an enabled flag that is a broader form of a disabled one:
  while GCC's ``-Wshadow`` is on, it reports local shadowing itself, so
  disabling ``SHADOW_LOCAL`` (``-Wno-shadow=local``) has no effect.
* Options are added after flags such as ``-Wall`` or ``/W4`` set elsewhere
  only if those come earlier on the command line (``CMAKE_<LANG>_FLAGS`` and
  ``add_compile_options`` do); GCC and Clang let the last option win.

Requires CMake 3.15.
#]=======================================================================]

include_guard(GLOBAL)

if(CMAKE_VERSION VERSION_LESS 3.15)
  message(FATAL_ERROR "UniformWarnings needs CMake 3.15 or newer (it uses $<COMPILE_LANG_AND_ID>).")
endif()

# Functions keep the policy settings in effect where they are defined, so the
# module behaves the same whatever cmake_minimum_required() the includer uses.
cmake_policy(PUSH)
cmake_policy(VERSION 3.15)

include(CheckCCompilerFlag)
include(CheckCXXCompilerFlag)

# ---------------------------------------------------------------------------- helpers

# Both take a message split over several arguments.  They join ARGV<n> rather than ARGN,
# which would lose any ';' inside the arguments.
function(_uw_fail)
  set(msg "")
  math(EXPR last "${ARGC} - 1")
  foreach(i RANGE 0 ${last})
    string(APPEND msg "${ARGV${i}}")
  endforeach()
  message(FATAL_ERROR "UniformWarnings: ${msg}")
endfunction()

function(_uw_once key mode)
  get_property(done GLOBAL PROPERTY _UW_ONCE_${key})
  if(NOT done)
    set_property(GLOBAL PROPERTY _UW_ONCE_${key} TRUE)
    set(text "")
    math(EXPR last "${ARGC} - 1")
    foreach(i RANGE 2 ${last})
      string(APPEND text "${ARGV${i}}")
    endforeach()
    message(${mode} "UniformWarnings: ${text}")
  endif()
endfunction()

function(_uw_check_family family)
  if(NOT family MATCHES "^(GCC|CLANG|MSVC)$")
    _uw_fail("unknown compiler '${family}'; use GCC, CLANG or MSVC.")
  endif()
endfunction()

# CMake compiler IDs for a family, comma separated as $<COMPILE_LANG_AND_ID> wants them.
function(_uw_compiler_ids family out)
  if(family STREQUAL "GCC")
    set(${out} "GNU" PARENT_SCOPE)
  elseif(family STREQUAL "CLANG")
    set(${out} "Clang,AppleClang" PARENT_SCOPE)
  else()
    set(${out} "MSVC" PARENT_SCOPE)
  endif()
endfunction()

function(_uw_family_of_id compiler_id out)
  set(family "")
  if(compiler_id STREQUAL "GNU")
    set(family GCC)
  elseif(compiler_id STREQUAL "Clang" OR compiler_id STREQUAL "AppleClang")
    set(family CLANG)
  elseif(compiler_id STREQUAL "MSVC")
    set(family MSVC)
  endif()
  set(${out} "${family}" PARENT_SCOPE)
endfunction()

function(_uw_normalize_version family version out)
  if(version STREQUAL "LATEST")
    get_property(version GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_${family})
  elseif(family STREQUAL "MSVC" AND version MATCHES "^([0-9][0-9])([0-9][0-9])$")
    set(version "${CMAKE_MATCH_1}.${CMAKE_MATCH_2}")  # _MSC_VER form, e.g. 1940 -> 19.40
  endif()
  if(NOT version MATCHES "^[0-9]+(\\.[0-9]+)*$")
    _uw_fail("'${version}' is not a valid ${family} version (expected e.g. 13, 17.0.1, 19.40 or LATEST).")
  endif()
  set(${out} "${version}" PARENT_SCOPE)
endfunction()

# Warn once if the compiler in use is older than the declared version.
function(_uw_check_against_detected family declared)
  foreach(lang C CXX)
    set(id "${CMAKE_${lang}_COMPILER_ID}")
    set(actual "${CMAKE_${lang}_COMPILER_VERSION}")
    _uw_family_of_id("${id}" active)
    # AppleClang numbers its releases differently from LLVM, so it is not compared.
    if(active STREQUAL family AND NOT id STREQUAL "AppleClang" AND NOT actual STREQUAL ""
       AND actual VERSION_LESS declared)
      _uw_once(older_${family}_${lang} WARNING
        "${family} ${declared} is declared, but the ${lang} compiler is ${id} ${actual}. "
        "Flags it does not know may be rejected; declare ${actual} instead, or set "
        "UNIFORM_WARNINGS_CHECK_FLAGS=ON to drop unsupported flags.")
    endif()
  endforeach()
endfunction()

# The version to use for a family: declared, else that of the compiler in use, else "".
function(_uw_family_version family out)
  set(version "${UNIFORM_WARNINGS_${family}_VERSION}")
  if(NOT version STREQUAL "")
    _uw_normalize_version(${family} "${version}" version)
    _uw_check_against_detected(${family} "${version}")
  else()
    foreach(lang CXX C)
      _uw_family_of_id("${CMAKE_${lang}_COMPILER_ID}" active)
      if(active STREQUAL family AND NOT "${CMAKE_${lang}_COMPILER_VERSION}" STREQUAL "")
        set(version "${CMAKE_${lang}_COMPILER_VERSION}")
        _uw_once(detected_${family} STATUS
          "no ${family} version declared; using the ${lang} compiler's version, ${version}.")
        break()
      endif()
    endforeach()
  endif()
  set(${out} "${version}" PARENT_SCOPE)
endfunction()

# An ID is defined when its DESCRIPTION is set (to empty, if none was given).
function(_uw_require_id id)
  get_property(defined GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_DESCRIPTION SET)
  if(NOT defined)
    get_property(ids GLOBAL PROPERTY UNIFORM_WARNINGS_IDS)
    string(REGEX MATCH "^[A-Z0-9]+" stem "${id}")
    set(similar "")
    if(stem)
      foreach(known IN LISTS ids)
        if(known MATCHES "(^|_)${stem}(_|$)")
          list(APPEND similar "${known}")
        endif()
      endforeach()
    endif()
    set(hint "")
    if(similar)
      string(REPLACE ";" ", " similar "${similar}")
      set(hint " Similar IDs: ${similar}.")
    endif()
    _uw_fail("unknown warning ID '${id}'.${hint} "
             "See docs/warning-ids.md or uniform_warnings_list().")
  endif()
endfunction()

# Splits "ID" or "ID=value" and checks both parts.
function(_uw_parse_request request mode out_id out_value)
  if(NOT request MATCHES "^([A-Za-z0-9_]+)(=(.*))?$")
    _uw_fail("'${request}' is not a warning ID (expected ID or ID=value).")
  endif()
  set(value "${CMAKE_MATCH_3}")
  string(TOUPPER "${CMAKE_MATCH_1}" id)
  _uw_require_id(${id})
  get_property(takes_value GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE)
  if(NOT value STREQUAL "")
    if(NOT takes_value)
      _uw_fail("${id} does not take a value ('${request}').")
    endif()
    if(NOT value MATCHES "^[A-Za-z0-9_.+-]+$")
      _uw_fail("invalid value in '${request}'.")
    endif()
  elseif(takes_value STREQUAL "REQUIRED" AND NOT mode STREQUAL "DISABLE")
    _uw_fail("${id} needs a value, e.g. ${id}=4096.")
  endif()
  set(${out_id} "${id}" PARENT_SCOPE)
  set(${out_value} "${value}" PARENT_SCOPE)
endfunction()

# Fails if an ID is requested in more than one of ENABLE / DISABLE / AS_ERROR.
function(_uw_check_requests)
  cmake_parse_arguments(PARSE_ARGV 0 arg "" "" "ENABLE;DISABLE;AS_ERROR")
  if(arg_UNPARSED_ARGUMENTS)
    _uw_fail("unexpected arguments '${arg_UNPARSED_ARGUMENTS}' (IDs go after ENABLE, DISABLE or AS_ERROR).")
  endif()
  set(seen "")
  foreach(mode ENABLE DISABLE AS_ERROR)
    foreach(request IN LISTS arg_${mode})
      string(REGEX REPLACE "=.*$" "" id "${request}")
      string(TOUPPER "${id}" id)
      if(id IN_LIST seen)
        _uw_fail("${id} is listed more than once across ENABLE, DISABLE and AS_ERROR.")
      endif()
      list(APPEND seen "${id}")
    endforeach()
  endforeach()
endfunction()

# The entries of one ID and family that apply at a version.  Where several entries
# have the same flag and language, the newest wins: a flag can gain a value form
# (-Warray-bounds=n, GCC 5) later than the flag itself (-Warray-bounds).
function(_uw_applicable_entries out id family version)
  get_property(entries GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_${family})
  set(chosen "")
  set(keys "")
  foreach(entry IN LISTS entries)
    string(REPLACE "|" ";" parts "${entry}")
    list(GET parts 0 since)
    if(since VERSION_GREATER version)
      continue()
    endif()
    list(GET parts 1 lang)
    list(GET parts 2 on)
    string(REPLACE "={VALUE}" "" base "${on}")
    list(FIND keys "${lang}|${base}" at)
    if(at EQUAL -1)
      list(APPEND keys "${lang}|${base}")
      list(APPEND chosen "${entry}")
    else()
      list(GET chosen ${at} previous)
      string(REGEX REPLACE "\\|.*$" "" previous_since "${previous}")
      if(NOT since VERSION_LESS previous_since)
        list(REMOVE_AT chosen ${at})
        list(INSERT chosen ${at} "${entry}")
      endif()
    endif()
  endforeach()
  set(${out} "${chosen}" PARENT_SCOPE)
endfunction()

# Resolves requests for one family and version into items "<lang>|<flag>|<probe>":
# prerequisites first, then enables and errors, then disables.  <lang> is ALL, C or CXX;
# <probe> is the enable form, used when testing whether the compiler supports the flag.
#
# An entry is "<since>|<lang>|<on>|<off>|<err>|<valued>".  <on> may hold {VALUE} (the ID
# needs a value); <valued> is the form used instead of <on> when the request gives a
# value and the value is optional (-Wformat={VALUE} beside -Wformat).  A prerequisite
# has no <off>.
function(_uw_resolve out family version)
  cmake_parse_arguments(PARSE_ARGV 3 arg "" "" "ENABLE;DISABLE;AS_ERROR")
  set(pre_items "")
  set(on_items "")
  set(off_items "")
  set(on_keys "")
  set(off_keys "")
  foreach(mode ENABLE AS_ERROR DISABLE)
    foreach(request IN LISTS arg_${mode})
      _uw_parse_request("${request}" ${mode} id value)
      if(value STREQUAL "")
        set(probe_value 1)
      else()
        set(probe_value "${value}")
      endif()
      _uw_applicable_entries(entries ${id} ${family} "${version}")
      foreach(entry IN LISTS entries)
        string(REPLACE "|" ";" parts "${entry}")
        list(GET parts 1 lang)
        list(GET parts 2 on)
        list(GET parts 3 off)
        list(GET parts 4 err)
        list(GET parts 5 valued)
        string(REPLACE "={VALUE}" "" key "${on}")
        if(NOT value STREQUAL "" AND NOT valued STREQUAL "")
          set(on "${valued}")
        endif()
        string(REPLACE "{VALUE}" "${probe_value}" probe "${on}")
        if(mode STREQUAL "DISABLE")
          if(off STREQUAL "")
            continue()  # a prerequisite (REQUIRES): left alone when disabling
          endif()
          list(APPEND off_items "${lang}|${off}|${probe}")
          list(APPEND off_keys "${key}|${id}")
        else()
          string(REPLACE "{VALUE}" "${value}" on_value "${on}")
          string(REPLACE "{VALUE}" "${value}" err_value "${err}")
          if(off STREQUAL "")
            # Before the flags that need it, so that it cannot undo a level set by
            # another ID (-Wformat after -Wformat=2 would reset the level to 1).
            list(APPEND pre_items "${lang}|${on_value}|${probe}")
          else()
            list(APPEND on_items "${lang}|${on_value}|${probe}")
          endif()
          if(mode STREQUAL "AS_ERROR" AND NOT err STREQUAL "")
            list(APPEND on_items "${lang}|${err_value}|${probe}")
          endif()
          list(APPEND on_keys "${key}|${id}")
        endif()
      endforeach()
    endforeach()
  endforeach()

  set(clashes "")
  set(covered "")
  foreach(off_key IN LISTS off_keys)
    string(REPLACE "|" ";" off_parts "${off_key}")
    list(GET off_parts 0 flag)
    list(GET off_parts 1 off_id)
    foreach(on_key IN LISTS on_keys)
      string(REPLACE "|" ";" on_parts "${on_key}")
      list(GET on_parts 0 on_flag)
      list(GET on_parts 1 on_id)
      if(on_flag STREQUAL flag)
        list(APPEND clashes "${family} '${flag}' is enabled for ${on_id} and disabled for ${off_id}")
        continue()
      endif()
      # A broader form of the disabled flag (-Wshadow against -Wshadow=local): GCC reports
      # local shadowing under -Wshadow while that is on, so -Wno-shadow=local cannot hide it.
      string(LENGTH "${on_flag}=" prefix_length)
      string(SUBSTRING "${flag}" 0 ${prefix_length} prefix)
      if(prefix STREQUAL "${on_flag}=")
        list(APPEND covered "${family} '${on_flag}' (enabled for ${on_id}) still reports what '${flag}' covers, so disabling ${off_id} has no effect there")
      endif()
    endforeach()
  endforeach()
  if(clashes)
    list(REMOVE_DUPLICATES clashes)
    string(REPLACE ";" "\n  " clashes "${clashes}")
    message(AUTHOR_WARNING "UniformWarnings: some requested IDs share a flag; the disable wins:\n  ${clashes}")
  endif()
  if(covered)
    list(REMOVE_DUPLICATES covered)
    string(REPLACE ";" "\n  " covered "${covered}")
    message(AUTHOR_WARNING "UniformWarnings: a broader enabled flag overrides a disable:\n  ${covered}")
  endif()

  set(items ${pre_items} ${on_items} ${off_items})
  if(items)
    list(REMOVE_DUPLICATES items)
  endif()
  set(${out} "${items}" PARENT_SCOPE)
endfunction()

# Splits an item from _uw_resolve.
macro(_uw_split_item item lang_var flag_var probe_var)
  string(REPLACE "|" ";" _uw_parts "${item}")
  list(GET _uw_parts 0 ${lang_var})
  list(GET _uw_parts 1 ${flag_var})
  list(GET _uw_parts 2 ${probe_var})
endmacro()

# Drops languages whose compiler (of this family, in use) rejects the flag.
function(_uw_filter_supported family probe langs_var)
  get_property(enabled GLOBAL PROPERTY ENABLED_LANGUAGES)
  set(kept "")
  foreach(lang IN LISTS ${langs_var})
    _uw_family_of_id("${CMAKE_${lang}_COMPILER_ID}" active)
    if(family STREQUAL "MSVC" OR NOT active STREQUAL family OR NOT lang IN_LIST enabled)
      list(APPEND kept ${lang})  # only the compiler in use can be tested
      continue()
    endif()
    string(MAKE_C_IDENTIFIER "${probe}" ident)
    string(MD5 hash "${probe}")
    string(SUBSTRING "${hash}" 0 6 hash)
    set(var "UNIFORM_WARNINGS_HAVE_${lang}${ident}_${hash}")
    if(lang STREQUAL "C")
      check_c_compiler_flag("${probe}" ${var})
    else()
      check_cxx_compiler_flag("${probe}" ${var})
    endif()
    if(${var})
      list(APPEND kept ${lang})
    endif()
  endforeach()
  set(${langs_var} "${kept}" PARENT_SCOPE)
endfunction()

# ---------------------------------------------------------------------------- registry API

function(uniform_warnings_define id)
  cmake_parse_arguments(PARSE_ARGV 1 arg "" "CATEGORY;QUALITY;DESCRIPTION" "")
  if(arg_UNPARSED_ARGUMENTS)
    _uw_fail("uniform_warnings_define(${id}): unexpected arguments '${arg_UNPARSED_ARGUMENTS}'.")
  endif()
  if(NOT id MATCHES "^[A-Z][A-Z0-9_]*$")
    _uw_fail("'${id}' is not a valid ID (use upper case letters, digits and underscores).")
  endif()
  get_property(defined GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_DESCRIPTION SET)
  if(defined)
    _uw_fail("${id} is already defined.")
  endif()
  set_property(GLOBAL APPEND PROPERTY UNIFORM_WARNINGS_IDS "${id}")
  foreach(field CATEGORY QUALITY DESCRIPTION)
    set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_${field} "${arg_${field}}")
  endforeach()
endfunction()

function(uniform_warnings_register id family since)
  cmake_parse_arguments(PARSE_ARGV 3 arg "" "LANG" "OFF;ERROR;REQUIRES")
  _uw_require_id(${id})
  _uw_check_family(${family})
  _uw_normalize_version(${family} "${since}" since)
  set(flags ${arg_UNPARSED_ARGUMENTS})
  if(NOT flags)
    _uw_fail("uniform_warnings_register(${id} ${family}): no flags or warning numbers given.")
  endif()
  foreach(keyword REQUIRES OFF ERROR)
    if(DEFINED arg_${keyword} AND family STREQUAL "MSVC")
      _uw_fail("uniform_warnings_register(${id} MSVC): ${keyword} is for GCC and Clang flags.")
    endif()
  endforeach()
  set(lang ALL)
  if(DEFINED arg_LANG)
    if(NOT arg_LANG MATCHES "^(C|CXX)$")
      _uw_fail("uniform_warnings_register(${id}): LANG must be C or CXX.")
    endif()
    set(lang "${arg_LANG}")
  endif()
  list(LENGTH flags count)
  foreach(keyword OFF ERROR)
    if(DEFINED arg_${keyword})
      list(LENGTH arg_${keyword} given)
      if(NOT given EQUAL count)
        string(TOLOWER "${keyword}" what)
        string(REPLACE "off" "disable" what "${what}")
        _uw_fail("uniform_warnings_register(${id}): ${keyword} needs one ${what} form per flag.")
      endif()
    endif()
  endforeach()

  # A prerequisite is an entry with no disable or error form.
  foreach(required IN LISTS arg_REQUIRES)
    if(NOT required MATCHES "^-W[A-Za-z0-9#+=,._-]+$")
      _uw_fail("uniform_warnings_register(${id} ${family}): REQUIRES '${required}' is not a -W flag.")
    endif()
    set_property(GLOBAL APPEND PROPERTY UNIFORM_WARNINGS_${id}_${family} "${since}|${lang}|${required}|||")
  endforeach()

  set(index 0)
  foreach(flag IN LISTS flags)
    if(family STREQUAL "MSVC")
      string(REGEX REPLACE "^[Cc]" "" code "${flag}")
      if(NOT code MATCHES "^[0-9]+$")
        _uw_fail("uniform_warnings_register(${id} MSVC): '${flag}' is not a warning number.")
      endif()
      set(entry "${since}|ALL|/w1${code}|/wd${code}|/we${code}|")
    else()
      # -Wfoo[={VALUE}]: the value is optional (-Wformat, or -Wformat=2 from FORMAT=2).
      set(valued "")
      if(flag MATCHES "^(-W[A-Za-z0-9#+=,._-]+)\\[={VALUE}\\]$")
        set(flag "${CMAKE_MATCH_1}")
        set(valued "${flag}={VALUE}")
      endif()
      if(NOT flag MATCHES "^-W[A-Za-z0-9#+=,._{}-]+$")
        _uw_fail("uniform_warnings_register(${id} ${family}): '${flag}' is not a -W flag.")
      endif()
      if(DEFINED arg_OFF)
        list(GET arg_OFF ${index} off)
        if(NOT off MATCHES "^-W[A-Za-z0-9#+=,._-]+$")
          _uw_fail("uniform_warnings_register(${id} ${family}): '${off}' is not a -W flag.")
        endif()
      elseif(flag MATCHES "{VALUE}")
        _uw_fail("uniform_warnings_register(${id} ${family}): '${flag}' takes a value, so give its disable form with OFF.")
      else()
        string(REGEX REPLACE "^-W" "-Wno-" off "${flag}")
      endif()
      if(DEFINED arg_ERROR)
        list(GET arg_ERROR ${index} err)
        if(NOT err MATCHES "^-Werror=[A-Za-z0-9#+=,._{}-]+$")
          _uw_fail("uniform_warnings_register(${id} ${family}): '${err}' is not a -Werror= flag.")
        endif()
      else()
        string(REGEX REPLACE "^-W" "" name "${flag}")
        if(family STREQUAL "CLANG")
          string(REGEX REPLACE "=.*$" "" name "${name}")  # Clang's -Werror= takes a group name only
        endif()
        set(err "-Werror=${name}")
      endif()
      set(entry "${since}|${lang}|${flag}|${off}|${err}|${valued}")
      get_property(takes_value GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE)
      if(flag MATCHES "{VALUE}")
        set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE REQUIRED)
      elseif(valued AND NOT takes_value STREQUAL "REQUIRED")
        set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_TAKES_VALUE OPTIONAL)
      endif()
    endif()
    set_property(GLOBAL APPEND PROPERTY UNIFORM_WARNINGS_${id}_${family} "${entry}")
    math(EXPR index "${index} + 1")
  endforeach()
endfunction()

# ---------------------------------------------------------------------------- user API

function(uniform_warnings_set_compilers)
  cmake_parse_arguments(PARSE_ARGV 0 arg "" "GCC;CLANG;MSVC" "")
  if(arg_UNPARSED_ARGUMENTS)
    _uw_fail("uniform_warnings_set_compilers: unexpected arguments '${arg_UNPARSED_ARGUMENTS}'.")
  endif()
  if(arg_KEYWORDS_MISSING_VALUES)
    _uw_fail("uniform_warnings_set_compilers: no version given for ${arg_KEYWORDS_MISSING_VALUES}.")
  endif()
  foreach(family GCC CLANG MSVC)
    if(DEFINED arg_${family})
      _uw_normalize_version(${family} "${arg_${family}}" version)
      set(UNIFORM_WARNINGS_${family}_VERSION "${version}" PARENT_SCOPE)
    endif()
  endforeach()
endfunction()

function(uniform_warnings_options out)
  _uw_check_requests(${ARGN})
  set(result "")
  foreach(family GCC CLANG MSVC)
    _uw_family_version(${family} version)
    if(version STREQUAL "")
      continue()  # not declared and not in use: nothing to emit
    endif()
    _uw_resolve(items ${family} "${version}" ${ARGN})
    _uw_compiler_ids(${family} ids)
    foreach(item IN LISTS items)
      _uw_split_item("${item}" lang flag probe)
      if(lang STREQUAL "ALL")
        set(langs C CXX)
      else()
        set(langs ${lang})
      endif()
      if(UNIFORM_WARNINGS_CHECK_FLAGS)
        _uw_filter_supported(${family} "${probe}" langs)
      endif()
      list(LENGTH langs n)
      if(n EQUAL 2)
        list(APPEND result "$<$<OR:$<COMPILE_LANG_AND_ID:C,${ids}>,$<COMPILE_LANG_AND_ID:CXX,${ids}>>:${flag}>")
      elseif(n EQUAL 1)
        list(APPEND result "$<$<COMPILE_LANG_AND_ID:${langs},${ids}>:${flag}>")
      endif()
    endforeach()
  endforeach()
  set(${out} "${result}" PARENT_SCOPE)
endfunction()

function(target_uniform_warnings target)
  if(NOT TARGET ${target})
    _uw_fail("target_uniform_warnings: '${target}' is not a target.")
  endif()
  set(args ${ARGN})
  get_target_property(type ${target} TYPE)
  if(type STREQUAL "INTERFACE_LIBRARY")
    set(scope INTERFACE)
  else()
    set(scope PRIVATE)
  endif()
  if(args)
    list(GET args 0 first)
    if(first MATCHES "^(PUBLIC|PRIVATE|INTERFACE)$")
      set(scope ${first})
      list(REMOVE_AT args 0)
    endif()
  endif()
  uniform_warnings_options(options ${args})
  if(options)
    target_compile_options(${target} ${scope} ${options})
  endif()
endfunction()

function(uniform_warnings_flags out)
  cmake_parse_arguments(PARSE_ARGV 1 arg "" "COMPILER;VERSION;LANGUAGE" "ENABLE;DISABLE;AS_ERROR")
  _uw_check_family("${arg_COMPILER}")
  if(arg_UNPARSED_ARGUMENTS)
    _uw_fail("uniform_warnings_flags: unexpected arguments '${arg_UNPARSED_ARGUMENTS}'.")
  endif()
  if(DEFINED arg_LANGUAGE AND NOT arg_LANGUAGE MATCHES "^(C|CXX)$")
    _uw_fail("uniform_warnings_flags: LANGUAGE must be C or CXX.")
  endif()
  if(DEFINED arg_VERSION)
    _uw_normalize_version(${arg_COMPILER} "${arg_VERSION}" version)
  else()
    _uw_family_version(${arg_COMPILER} version)
    if(version STREQUAL "")
      _uw_normalize_version(${arg_COMPILER} LATEST version)
    endif()
  endif()
  set(requests ENABLE ${arg_ENABLE} DISABLE ${arg_DISABLE} AS_ERROR ${arg_AS_ERROR})
  _uw_check_requests(${requests})
  _uw_resolve(items ${arg_COMPILER} "${version}" ${requests})
  set(result "")
  foreach(item IN LISTS items)
    _uw_split_item("${item}" lang flag probe)
    if(NOT DEFINED arg_LANGUAGE OR lang STREQUAL "ALL" OR lang STREQUAL arg_LANGUAGE)
      list(APPEND result "${flag}")
    endif()
  endforeach()
  if(result)
    list(REMOVE_DUPLICATES result)
  endif()
  set(${out} "${result}" PARENT_SCOPE)
endfunction()

function(uniform_warnings_list out)
  cmake_parse_arguments(PARSE_ARGV 1 arg "CONCEPTS" "CATEGORY" "AVAILABLE_ON")
  if(arg_UNPARSED_ARGUMENTS)
    _uw_fail("uniform_warnings_list: unexpected arguments '${arg_UNPARSED_ARGUMENTS}'.")
  endif()
  if(arg_CONCEPTS)
    # Everything but the registry's single compiler warnings: IDs you define are concepts.
    get_property(singles GLOBAL PROPERTY UNIFORM_WARNINGS_COMPILER_WARNING_IDS)
    foreach(id IN LISTS singles)
      set(_uw_single_${id} TRUE)
    endforeach()
  endif()
  foreach(family IN LISTS arg_AVAILABLE_ON)
    _uw_check_family(${family})
    _uw_family_version(${family} version_${family})
    if(version_${family} STREQUAL "")
      _uw_normalize_version(${family} LATEST version_${family})
    endif()
  endforeach()
  string(TOLOWER "${arg_CATEGORY}" wanted)
  get_property(ids GLOBAL PROPERTY UNIFORM_WARNINGS_IDS)
  set(result "")
  foreach(id IN LISTS ids)
    if(_uw_single_${id})
      continue()
    endif()
    if(NOT wanted STREQUAL "")
      get_property(category GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_CATEGORY)
      string(TOLOWER "${category}" category)
      string(FIND "${category}" "${wanted}" at)
      if(at EQUAL -1)
        continue()
      endif()
    endif()
    set(keep TRUE)
    foreach(family IN LISTS arg_AVAILABLE_ON)
      set(found FALSE)
      get_property(entries GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_${family})
      foreach(entry IN LISTS entries)
        string(REGEX REPLACE "\\|.*$" "" since "${entry}")
        if(since VERSION_LESS_EQUAL version_${family})
          set(found TRUE)
          break()
        endif()
      endforeach()
      if(NOT found)
        set(keep FALSE)
        break()
      endif()
    endforeach()
    if(keep)
      list(APPEND result "${id}")
    endif()
  endforeach()
  set(${out} "${result}" PARENT_SCOPE)
endfunction()

function(uniform_warnings_describe)
  foreach(request IN LISTS ARGN)
    string(TOUPPER "${request}" id)
    _uw_require_id(${id})
    get_property(description GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_DESCRIPTION)
    get_property(category GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_CATEGORY)
    get_property(quality GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_QUALITY)
    set(text "${id}: ${description}\n  category: ${category}; match between compilers: ${quality}")
    foreach(family GCC CLANG MSVC)
      _uw_family_version(${family} version)
      set(where "${family} ${version}")
      if(version STREQUAL "")
        _uw_normalize_version(${family} LATEST version)
        set(where "${family} ${version} (LATEST, as no version is declared)")
      endif()
      get_property(entries GLOBAL PROPERTY UNIFORM_WARNINGS_${id}_${family})
      if(NOT entries)
        string(APPEND text "\n  ${family}: no equivalent")
        continue()
      endif()
      _uw_applicable_entries(applicable ${id} ${family} "${version}")
      set(used "")
      set(later "")
      foreach(entry IN LISTS entries)
        string(REPLACE "|" ";" parts "${entry}")
        list(GET parts 0 since)
        list(GET parts 1 lang)
        list(GET parts 2 on)
        list(GET parts 3 off)
        list(GET parts 5 valued)
        set(shown "${on}")
        if(NOT valued STREQUAL "")
          string(APPEND shown "[={VALUE}]")
        endif()
        string(REPLACE "{VALUE}" "<value>" shown "${shown}")
        if(NOT lang STREQUAL "ALL")
          string(APPEND shown " (${lang} only)")
        endif()
        if(off STREQUAL "")
          string(APPEND shown " (added when enabling)")
        endif()
        if(since VERSION_GREATER version)
          list(APPEND later "${shown} from ${since}")
        elseif(entry IN_LIST applicable)
          list(APPEND used "${shown}")
        endif()
      endforeach()
      string(REPLACE ";" ", " used "${used}")
      string(REPLACE ";" ", " later "${later}")
      if(used STREQUAL "")
        set(used "nothing")
      endif()
      string(APPEND text "\n  ${where}: ${used}")
      if(NOT later STREQUAL "")
        string(APPEND text "  [not yet: ${later}]")
      endif()
    endforeach()
    message(STATUS "${text}")
  endforeach()
endfunction()

cmake_policy(POP)

include("${CMAKE_CURRENT_LIST_DIR}/UniformWarningsRegistry.cmake")
