# UniformWarnings

Turn compiler warnings on and off **by name** from CMake, the same way on GCC, Clang and
MSVC.

```cmake
target_uniform_warnings(mylib
  ENABLE   SHADOW_LOCAL SIGN_COMPARE
  DISABLE  UNUSED_PARAMETER
  AS_ERROR MISSING_RETURN)
```

Each compiler gets its own spelling:

| You write | GCC | Clang | MSVC |
|---|---|---|---|
| `ENABLE SHADOW_LOCAL` | `-Wshadow=local` | `-Wshadow` | `/w14456` |
| `ENABLE SIGN_COMPARE` | `-Wsign-compare` | `-Wsign-compare` | `/w14018 /w14389 /w14388` |
| `DISABLE UNUSED_PARAMETER` | `-Wno-unused-parameter` | `-Wno-unused-parameter` | `/wd4100` |
| `AS_ERROR MISSING_RETURN` | `-Wreturn-type -Werror=return-type` | `-Wreturn-type -Werror=return-type` | `/w14715 /we4715 /w14716 /we4716` |

- **Every warning has an ID**, 2,272 in all. 166 are *concepts* matched across the three
  compilers from their documentation, like the four above. Every other GCC, Clang and
  MSVC warning has an ID of its own, named after its flag or number: `USELESS_CAST` is
  GCC's `-Wuseless-cast`, `C4061` is MSVC's C4061. See [Warning IDs](#warning-ids) and the
  [table of every ID](docs/warning-ids.md).
- **Gaps are skipped:** an ID does nothing on a compiler that lacks the warning, so one
  list of IDs works for every compiler. `C4061` is simply ignored by GCC.
- **Version-aware:** you declare your compiler versions once, like a CMake policy
  version. Upgrading a compiler doesn't change your warnings until you raise the version.
- **Tested on real compilers:** every concept was compiled on GCC 13.3 and 14.2, Clang
  18.1 and 20.1, and MSVC 19.52. Each was checked to warn when enabled, stop when
  disabled, and fail the build as an error. Every GCC and Clang flag behind the other IDs
  was checked to be accepted by those compilers.
- **Plain CMake:** two files, CMake 3.15 or newer, nothing else.

## Contents

1. [Getting started](#getting-started)
2. [Examples](#examples)
3. [Command reference](#command-reference)
4. [Warning IDs](#warning-ids)
5. [How versions work](#how-versions-work)
6. [What gets emitted](#what-gets-emitted)
7. [Limitations](#limitations)
8. [Testing](#testing)
9. [Repository layout](#repository-layout)
10. [Regenerating the data](#regenerating-the-data)

## Getting started

### 1. Add the module

Copy the `cmake/` folder into your project. It holds `UniformWarnings.cmake` and
`UniformWarningsRegistry.cmake`, and both are needed. Then, in your `CMakeLists.txt`:

```cmake
list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
include(UniformWarnings)
```

Or let CMake fetch it:

```cmake
include(FetchContent)
FetchContent_Declare(UniformWarnings
  GIT_REPOSITORY https://github.com/Cascades/CMakeWarnings.git
  GIT_TAG        main)  # or a tag or commit, to pin a version
FetchContent_MakeAvailable(UniformWarnings)
list(APPEND CMAKE_MODULE_PATH "${uniformwarnings_SOURCE_DIR}/cmake")
include(UniformWarnings)
```

### 2. Declare your compilers

```cmake
uniform_warnings_set_compilers(GCC 13 CLANG 17 MSVC 19.40)
```

Call this once, near the top of your project. A warning is used on a compiler only if
that compiler had it at the version you declare. Declare the oldest version of each
compiler you build with: every flag registered at or below it is understood by that
version and by newer ones. MSVC versions are compiler versions (`19.40` is Visual
Studio 2022 17.10); the `_MSC_VER` form `1940` also works. A compiler you leave out uses
the version of the compiler doing the build. See [How versions work](#how-versions-work).

### 3. Turn warnings on

```cmake
add_library(mylib src/mylib.cpp)
target_uniform_warnings(mylib
  ENABLE   SHADOW_LOCAL SIGN_COMPARE IMPLICIT_FALLTHROUGH
  DISABLE  UNUSED_PARAMETER
  AS_ERROR MISSING_RETURN RETURN_LOCAL_ADDRESS)
```

- `ENABLE` turns warnings on.
- `DISABLE` turns them off, for example ones that `-Wextra` or `/W4` turned on.
- `AS_ERROR` turns them on as errors.

The options are added to the target as `PRIVATE` compile options; give `PUBLIC` or
`INTERFACE` after the target name to change that. With GCC 13, `mylib` is compiled with:

```
-Wshadow=local -Wsign-compare -Wimplicit-fallthrough -Wreturn-type -Werror=return-type
-Wreturn-local-addr -Werror=return-local-addr -Wno-unused-parameter
```

and with MSVC:

```
/w14456 /w14018 /w14389 /w14388 /w15262 /w14715 /we4715 /w14716 /we4716 /w14172 /we4172 /wd4100
```

To choose IDs, browse the [Warning IDs](#warning-ids) tables of concepts below, or the
[table of every ID](docs/warning-ids.md).

## Examples

### Every target in a directory

```cmake
uniform_warnings_options(warning_options
  ENABLE   SHADOW_LOCAL SIGN_COMPARE
  AS_ERROR MISSING_RETURN)
add_compile_options(${warning_options})
```

`add_compile_options` applies to the targets created after it, in this directory and
below.

### One set shared by several targets

```cmake
add_library(project_warnings INTERFACE)
target_uniform_warnings(project_warnings
  ENABLE   SHADOW_LOCAL SIGN_COMPARE IMPLICIT_FALLTHROUGH
  AS_ERROR MISSING_RETURN)

target_link_libraries(mylib PRIVATE project_warnings)
target_link_libraries(myapp PRIVATE project_warnings)
```

On an interface library the options are `INTERFACE`, so they reach every target that
links it. Link it `PRIVATE` so they don't spread to your users.

### A warning only one compiler has

```cmake
target_uniform_warnings(mylib ENABLE USELESS_CAST COMMA C4061)
```

GCC gets `-Wuseless-cast`, Clang gets `-Wcomma`, and MSVC gets `/w14061`. Each compiler
ignores the IDs it has no warning for, so the same line works in every build, on Linux
or Windows.

### Warnings as errors only when asked

```cmake
option(MYPROJECT_WARNINGS_AS_ERRORS "Treat warnings as errors" OFF)
set(project_checks SHADOW_LOCAL SIGN_COMPARE IMPLICIT_FALLTHROUGH MISSING_RETURN)
if(MYPROJECT_WARNINGS_AS_ERRORS)
  target_uniform_warnings(mylib AS_ERROR ${project_checks})
else()
  target_uniform_warnings(mylib ENABLE ${project_checks})
endif()
```

A CI build then configures with `-DMYPROJECT_WARNINGS_AS_ERRORS=ON`.

### A whole category

```cmake
uniform_warnings_list(conversion_ids CONCEPTS CATEGORY conversion)
target_uniform_warnings(mylib ENABLE ${conversion_ids})
```

`CATEGORY` matches part of a category name, ignoring case. `CONCEPTS` keeps the 13
conversion concepts; without it you get all 117 conversion IDs, every compiler's own
conversion warnings included. The categories are the headings of the
[table of every ID](docs/warning-ids.md).

### Only what every compiler supports

```cmake
uniform_warnings_list(conversion_ids CATEGORY conversion AVAILABLE_ON GCC CLANG MSVC)
```

At GCC 13, Clang 17 and MSVC 19.40 this keeps 11 of the 13 conversion concepts. Over all
categories, 96 IDs are available on all three at those versions, and 103 at the newest
versions surveyed. All of them are concepts.

### Warnings that take a value

```cmake
target_uniform_warnings(mylib ENABLE FRAME_LARGER_THAN=8192 FORMAT=2 IMPLICIT_FALLTHROUGH=3)
```

Some IDs need a value: GCC and Clang get `-Wframe-larger-than=8192`, and MSVC, which has
no equivalent, gets nothing. Others take a value optionally: `FORMAT` gives `-Wformat`,
`FORMAT=2` gives `-Wformat=2`. A compiler whose flag takes no value gets the plain flag:
`IMPLICIT_FALLTHROUGH=3` gives GCC `-Wimplicit-fallthrough=3`, Clang
`-Wimplicit-fallthrough` and MSVC `/w15262`. The tables mark these IDs "value" or
"optional value".

### See what an ID maps to

```cmake
uniform_warnings_describe(SHADOW_LOCAL)
```

prints, for the versions declared above:

```
-- SHADOW_LOCAL: Local declaration hides another local
  category: Shadowing & Name Hiding; match between compilers: Close
  GCC 13: -Wshadow=local
  CLANG 17: -Wshadow
  MSVC 19.40: /w14456
```

### Flags for one compiler

```cmake
uniform_warnings_flags(gcc_flags COMPILER GCC VERSION 13 LANGUAGE CXX
  ENABLE SHADOW_LOCAL SIGN_COMPARE AS_ERROR MISSING_RETURN)
# gcc_flags is -Wshadow=local;-Wsign-compare;-Wreturn-type;-Werror=return-type
```

These are plain flags, without generator expressions, for custom commands or anything
else that isn't a CMake target.

### Your own warnings

```cmake
uniform_warnings_define(DUPLICATED_CONDITION
  CATEGORY "Project"
  DESCRIPTION "The same condition appears twice in an if-else-if chain")
uniform_warnings_register(DUPLICATED_CONDITION GCC 6 "-Wduplicated-cond")

target_uniform_warnings(mylib ENABLE DUPLICATED_CONDITION)
```

Every warning the compilers document already has an ID, so define your own for a group
your project names, or for a warning newer than the registry. `uniform_warnings_register`
can also add mappings to existing IDs. For GCC and Clang, give the flag that enables the
warning; the `-Wno-` and `-Werror=` forms are derived. Write `-Wfoo[={VALUE}]` for a flag
that takes an optional value. For MSVC, give warning numbers.

## Command reference

| Command | Purpose |
|---|---|
| `uniform_warnings_set_compilers([GCC v] [CLANG v] [MSVC v])` | Declare the compiler versions once. Each can be a version, `LATEST` (the newest surveyed), or for MSVC the `_MSC_VER` form (`1940`). |
| `target_uniform_warnings(tgt [PUBLIC\|PRIVATE\|INTERFACE] [ENABLE id..] [DISABLE id..] [AS_ERROR id..])` | Add the options to a target. The scope defaults to `PRIVATE`, or `INTERFACE` for interface libraries. An ID that takes a value is written `ID=value`. |
| `uniform_warnings_options(var [ENABLE ..] [DISABLE ..] [AS_ERROR ..])` | Put the options, as generator expressions, in `var`, for `add_compile_options(${var})` and similar. |
| `uniform_warnings_flags(var COMPILER GCC\|CLANG\|MSVC [VERSION v] [LANGUAGE C\|CXX] ...)` | Put one compiler's plain flags in `var`, with no generator expressions. |
| `uniform_warnings_list(var [CONCEPTS] [CATEGORY text] [AVAILABLE_ON compilers..])` | Put the matching IDs in `var`, concepts first. `CONCEPTS` keeps only concepts (and IDs you define). |
| `uniform_warnings_describe(id..)` | Print each ID's mapping for every compiler. |
| `uniform_warnings_define(id [CATEGORY text] [QUALITY text] [DESCRIPTION text])` | Define a new ID. |
| `uniform_warnings_register(id GCC\|CLANG\|MSVC since [LANG C\|CXX] flags.. [OFF flags..] [ERROR flags..] [REQUIRES flags..])` | Map an ID to flags or warning numbers from a compiler version on. A flag may hold `{VALUE}` (a value is needed) or end in `[={VALUE}]` (a value is optional). `LANG` limits the flags to one language. `OFF` and `ERROR` give the disable and error forms when `-Wno-...` or `-Werror=...` is wrong. `REQUIRES` names flags without which the others do nothing; they are added when enabling, not when disabling. |

| Variable | Purpose |
|---|---|
| `UNIFORM_WARNINGS_GCC_VERSION`, `..._CLANG_VERSION`, `..._MSVC_VERSION` | The declared versions. `uniform_warnings_set_compilers()` sets them; you can also set them yourself or on the command line. |
| `UNIFORM_WARNINGS_CHECK_FLAGS` | If true, each GCC or Clang flag is first tested against the compiler in use, and flags it rejects are dropped. Each test is a compile; the results are cached. |

## Warning IDs

There are two kinds of ID:

- **Concepts** (166): one kind of problem, matched across the compilers. A concept maps
  each compiler to the flags or warning numbers that catch that problem, which may have
  different names; `SHADOW_LOCAL` is GCC's `-Wshadow=local`, Clang's `-Wshadow` and MSVC's
  C4456. They are listed in the tables below.
- **Compiler warnings** (2,106): every other warning, one ID each, named after it:
  - **GCC and Clang flags:** the flag without `-W`, in capitals, with `++` written `XX`,
    `#` written `HASH_` and other punctuation `_`. `-Wuseless-cast` is `USELESS_CAST`,
    `-Wc++20-compat` is `CXX20_COMPAT`, `-W#warnings` is `HASH_WARNINGS`. A GCC flag and a
    Clang flag of the same name share one ID (106 do).
  - **MSVC warnings:** the number, such as `C4061`.
  - **Flags named like a concept** are part of that concept, except two that mean something
    else on their compiler. Those IDs start with the compiler's name:
    `GCC_IGNORED_ATTRIBUTES` (`-Wignored-attributes`) and `CLANG_DYNAMIC_EXCEPTION_SPEC`
    (`-Wdynamic-exception-spec`).

**[docs/warning-ids.md](docs/warning-ids.md) has the tables of every ID**, by category,
with what each compiler gets for it. `warning_ids.csv` has the same as a spreadsheet, and
`uniform_warnings_describe(ID)` prints it for one ID.

The concepts by category, with what each compiler gets for them. How to read the tables:

- **`-Wshadow=local` 7+:** used from GCC 7 on (or that Clang or MSVC version, in those
  columns). No version means every version surveyed: back to GCC 4.8, Clang 4 and
  Visual Studio 2002.
- **C, C++:** GCC accepts the flag in that language only, so it is only passed there.
- **adds `-Wformat`:** a flag the others need. It is added when the ID is enabled.
- **`-Warray-bounds[=N]` 5+:** the flag takes a value from that version: `ARRAY_BOUNDS=2`
  gives `-Warray-bounds=2`. "(optional value)" after the description means the ID can be
  used with or without one; "(value)" means it needs one.
- **C4456:** an MSVC warning number. The module passes `/w14456` to enable it,
  `/wd4456` to disable it, and `/we4456` to make it an error.
- **—:** no equivalent, so the ID does nothing on that compiler.
- **‡:** testing found a limitation on this compiler. See [Limitations](#limitations).

Mappings at or below GCC 14, Clang 20 and MSVC 19.52 were tested; later ones come from
the documentation only. How closely the compilers match, and notes on the differences,
are in `cross_compiler_warning_map.csv`.

<!-- BEGIN warning table (generated by tools/generate_docs.py) -->

| Category | IDs |
|---|---|
| [Conversions & Type Compatibility](#conversions--type-compatibility) | 13 |
| [Comparisons & Tautologies](#comparisons--tautologies) | 5 |
| [Unused & Unreachable Code](#unused--unreachable-code) | 12 |
| [Initialization & Uninitialized Use](#initialization--uninitialized-use) | 7 |
| [Shadowing & Name Hiding](#shadowing--name-hiding) | 5 |
| [Control Flow & Switch](#control-flow--switch) | 12 |
| [Suspicious Expressions & Precedence](#suspicious-expressions--precedence) | 8 |
| [Format Strings](#format-strings) | 8 |
| [Memory, Pointers & Bounds](#memory-pointers--bounds) | 15 |
| [Lifetime & Dangling](#lifetime--dangling) | 2 |
| [Classes, Inheritance & Special Members](#classes-inheritance--special-members) | 10 |
| [Platform, ABI & Layout](#platform-abi--layout) | 1 |
| [Casts](#casts) | 6 |
| [Arithmetic, Shifts & Overflow](#arithmetic-shifts--overflow) | 7 |
| [Preprocessor, Macros & Source Encoding](#preprocessor-macros--source-encoding) | 18 |
| [Declarations, Prototypes & Linkage](#declarations-prototypes--linkage) | 11 |
| [Attributes](#attributes) | 2 |
| [Deprecated Features](#deprecated-features) | 10 |
| [Exceptions](#exceptions) | 2 |
| [Move Semantics & Performance](#move-semantics--performance) | 4 |
| [Optimization & Code Generation](#optimization--code-generation) | 1 |
| [Templates & Concepts](#templates--concepts) | 2 |
| [Standards Conformance & Extensions](#standards-conformance--extensions) | 5 |

### Conversions & Type Compatibility

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `INT_NARROWING` | Implicit integer conversion to a narrower type may lose data | `-Wconversion` | `-Wshorten-64-to-32`<br>`-Wimplicit-int-conversion` 8+ | `C4242`, `C4244`, `C4254` ‡ |
| `SHORTEN_64_TO_32` | Conversion from size_t / 64-bit integer to a 32-bit type | `-Wconversion` | `-Wshorten-64-to-32` | `C4267` ‡ |
| `FLOAT_CONVERSION` | Floating-point to integer, or double to float, conversion | `-Wfloat-conversion` 4.9+ | `-Wfloat-conversion`<br>`-Wimplicit-float-conversion` 8+ | `C4244`, `C4305` ‡ |
| `INT_TO_FLOAT_CONVERSION` | Integer to floating-point conversion that may lose precision | `-Wconversion` | `-Wimplicit-int-float-conversion` 10+ | `C5219` 19.27+ |
| `SIGN_CONVERSION` | Implicit signed/unsigned conversion | `-Wsign-conversion` | `-Wsign-conversion` | `C4245`<br>`C4365` 14.00+ |
| `BRACE_INIT_NARROWING` | Narrowing conversion in brace (list) initialization | `-Wnarrowing` C++ | `-Wc++11-narrowing` | `C4838` 19.00+<br>`C5284` 19.44+ |
| `ENUM_CONVERSION` | Implicit conversion between different enumeration types | `-Wenum-conversion` C 10+, C++ 11+ | `-Wenum-conversion` | `C5286` 19.44+ |
| `CONSTANT_CONVERSION` | Constant changes value when it is converted (constant truncation) | `-Woverflow` | `-Wconstant-conversion` | `C4305`, `C4309` ‡ |
| `INCOMPATIBLE_POINTER_TYPES` | Assignment between incompatible pointer types (C) | `-Wincompatible-pointer-types` C 5+ | `-Wincompatible-pointer-types` | `C4133` |
| `INT_POINTER_CONVERSION` | Integer/pointer conversion without a cast (C) | `-Wint-conversion` C 5+ | `-Wint-conversion` | `C4047` |
| `POINTER_SIGN` | Pointer targets differ in signedness (C) | `-Wpointer-sign` C | `-Wpointer-sign` | `C4057` |
| `DISCARDED_QUALIFIERS` | Pointer conversion discards const/volatile qualifiers (C) | `-Wdiscarded-qualifiers` C 5+ | `-Wincompatible-pointer-types-discards-qualifiers` | `C4090` |
| `BITFIELD_ENUM_CONVERSION` | Bit-field too narrow to hold all enumerator values | — | `-Wbitfield-enum-conversion` 5+ | `C5249` 19.30+ |

### Comparisons & Tautologies

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `SIGN_COMPARE` | Comparison between signed and unsigned integers | `-Wsign-compare` | `-Wsign-compare` | `C4018`, `C4389`<br>`C4388` 18.00+ |
| `TYPE_LIMITS` | Comparison always true/false because of the type's range (e.g. unsigned >= 0) | `-Wtype-limits` | `-Wtautological-constant-out-of-range-compare`<br>`-Wtype-limits` 9+ | `C4296` |
| `BOOL_COMPARE` | Boolean compared with an integer constant other than 0/1 | `-Wbool-compare` 5+ | `-Wtautological-constant-out-of-range-compare` | `C4806` |
| `ENUM_COMPARE` | Operands of different enumeration types in a comparison or arithmetic | `-Wenum-compare` | `-Wenum-compare`<br>`-Wenum-enum-conversion` 10+ | `C5054` 19.22+<br>`C5287` 19.44+ |
| `STRING_LITERAL_COMPARE` | Comparison with a string literal (compares addresses) | `-Waddress` | `-Wstring-compare` | `C4130` |

### Unused & Unreachable Code

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `UNUSED_VARIABLE` | Unused local variable | `-Wunused-variable` | `-Wunused-variable` | `C4101`, `C4189` |
| `UNUSED_BUT_SET_VARIABLE` | Variable assigned but never read (optional value: `UNUSED_BUT_SET_VARIABLE=N`) | `-Wunused-but-set-variable`<br>`-Wunused-but-set-variable[=N]` 16+ | `-Wunused-but-set-variable` 13+ | — |
| `UNUSED_PARAMETER` | Unused function parameter | `-Wunused-parameter` | `-Wunused-parameter` | `C4100` |
| `UNUSED_FUNCTION` | Unused function with internal linkage | `-Wunused-function` | `-Wunused-function` | `C4505`<br>`C5245` 19.30+ |
| `UNUSED_LABEL` | Unused label | `-Wunused-label` | `-Wunused-label` | `C4102` |
| `UNUSED_CONST_VARIABLE` | Unused const variable (optional value: `UNUSED_CONST_VARIABLE=N`) | `-Wunused-const-variable[=N]` 6+ | `-Wunused-const-variable` | `C5264` 19.34+ |
| `UNUSED_VALUE` | Expression result unused / statement has no effect | `-Wunused-value` | `-Wunused-value` | `C4552`, `C4553`, `C4555` |
| `UNUSED_RESULT` | Return value of a [[nodiscard]] / warn_unused_result function discarded | `-Wunused-result` | `-Wunused-result` | `C4858`<br>`C4834` 19.11+ |
| `UNREACHABLE_CODE` | Unreachable code | — | `-Wunreachable-code` | `C4702` |
| `UNUSED_LAMBDA_CAPTURE` | Unused lambda capture | — | `-Wunused-lambda-capture` 5+ | `C5233` 19.29+<br>`C5258` 19.32+ |
| `UNUSED_LOCAL_TYPEDEF` | Unused local typedef | `-Wunused-local-typedefs` | `-Wunused-local-typedef` | — |
| `UNUSED_MACROS` | Unused macro | `-Wunused-macros` 7+ | `-Wunused-macros` | — |

### Initialization & Uninitialized Use

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `UNINITIALIZED` | Variable used before it is initialized | `-Wuninitialized` | `-Wuninitialized` | `C4700` |
| `MAYBE_UNINITIALIZED` | Variable may be uninitialized on some paths | `-Wmaybe-uninitialized` | `-Wsometimes-uninitialized`, `-Wconditional-uninitialized` | `C4701`<br>`C4703` 17.00+ |
| `INIT_SELF` | Variable initialized with itself (int i = i) | `-Winit-self`<br>adds `-Wuninitialized` ‡ | `-Wuninitialized` | — |
| `MEMBER_INIT_ORDER` | Members initialized in a different order from their declaration | `-Wreorder` C++ | `-Wreorder-ctor` 10+ | `C5038` 19.11+ |
| `MISSING_BRACES` | Missing braces around a sub-object initializer | `-Wmissing-braces` | `-Wmissing-braces` | `C5246` 19.30+ |
| `MISSING_FIELD_INITIALIZERS` | Missing field initializers in aggregate initialization | `-Wmissing-field-initializers` | `-Wmissing-field-initializers` | — |
| `DEFAULT_CONST_INIT` | const object left uninitialized (C) | — | `-Wdefault-const-init` 21+ | `C4132` |

### Shadowing & Name Hiding

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `SHADOW_LOCAL` | Local declaration hides another local | `-Wshadow=local` 7+ | `-Wshadow` | `C4456` 19.00+ |
| `SHADOW_PARAMETER` | Local declaration hides a function parameter | `-Wshadow=local` 7+ | `-Wshadow` | `C4457` 19.00+ |
| `SHADOW_MEMBER` | Local variable or parameter hides a class member | `-Wshadow` | `-Wshadow`, `-Wshadow-field-in-constructor` | `C4458` 19.00+ |
| `SHADOW_GLOBAL` | Declaration hides a global | `-Wshadow` | `-Wshadow` | `C4459` 19.00+ |
| `OVERLOADED_VIRTUAL` | Derived-class function hides a base virtual function (overloaded virtual) (optional value: `OVERLOADED_VIRTUAL=N`) | `-Woverloaded-virtual` C++<br>`-Woverloaded-virtual[=N]` C++ 13+ | `-Woverloaded-virtual` | `C4263`, `C4264`, `C4266` |

### Control Flow & Switch

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `SWITCH_ENUM_UNHANDLED` | Enumerator not handled in a switch with no default label | `-Wswitch` | `-Wswitch` | `C4062` |
| `SWITCH_ENUM_EXHAUSTIVE` | Enumerator not handled explicitly in a switch, even with a default label | `-Wswitch-enum` | `-Wswitch-enum` | `C4061` |
| `SWITCH_CASE_NOT_IN_ENUM` | Case value not in the enumeration | `-Wswitch` | `-Wswitch` | `C4063` |
| `SWITCH_NO_DEFAULT` | switch statement has no default label | `-Wswitch-default` | `-Wswitch-default` 18+ | — |
| `IMPLICIT_FALLTHROUGH` | Implicit fall-through between switch cases (optional value: `IMPLICIT_FALLTHROUGH=N`) | `-Wimplicit-fallthrough[=N]` 7+ | `-Wimplicit-fallthrough` | `C5262` 19.34+ |
| `MISSING_RETURN` | Not all control paths return a value | `-Wreturn-type` | `-Wreturn-type` | `C4715`, `C4716` |
| `RETURN_MISMATCH` | void function returns a value, or non-void return has no value (C) | `-Wreturn-mismatch` C 14+ | `-Wreturn-mismatch` 19+ | `C4098` |
| `EMPTY_BODY` | Empty body in if/else/loop (stray semicolon) | `-Wempty-body` | `-Wempty-body` | `C4390` ‡ |
| `INFINITE_RECURSION` | Function recurses infinitely | `-Winfinite-recursion` 12+ | `-Winfinite-recursion` | `C4717` |
| `INVALID_NORETURN` | noreturn function returns, or has a return statement | — | `-Winvalid-noreturn` | `C4645`, `C4646` |
| `MISLEADING_INDENTATION` | Misleading indentation | `-Wmisleading-indentation` 6+ | `-Wmisleading-indentation` 10+ | — |
| `DANGLING_ELSE` | Ambiguous (dangling) else | `-Wdangling-else` 7+ | `-Wdangling-else` | — |

### Suspicious Expressions & Precedence

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `ASSIGNMENT_IN_CONDITION` | Assignment used as a condition | `-Wparentheses` | `-Wparentheses` | `C4706` |
| `OPERATOR_PRECEDENCE` | Operator precedence may be confusing (e.g. a << b + c, or && mixed with logical-or) | `-Wparentheses` | `-Wshift-op-parentheses`, `-Wbitwise-op-parentheses`, `-Wlogical-op-parentheses` | `C4554` |
| `LOGICAL_NOT_PARENTHESES` | Logical not applied to the left side of a comparison | `-Wlogical-not-parentheses` 5+ | `-Wlogical-not-parentheses` | — |
| `POINTER_BOOL_CONVERSION` | Function or array address used as a boolean (always true) | `-Waddress` | `-Wpointer-bool-conversion` | `C4550`, `C4551` ‡ |
| `COMMA_MISUSE` | Left operand of the comma operator has no effect / comma misused | `-Wunused-value` | `-Wcomma`, `-Wunused-value` | `C4545`, `C4546`, `C4547`, `C4548`, `C4549` 13.10+ |
| `UNSEQUENCED` | Unsequenced modification (sequence-point violation) | `-Wsequence-point` | `-Wunsequenced` | — |
| `VARARGS` | Misuse of va_start / variadic argument macros (e.g. second argument is not the last named parameter) | `-Wvarargs` | `-Wvarargs` | `C5082` 19.35+ |
| `XOR_USED_AS_POW` | XOR used where exponentiation was probably meant (2^8) | `-Wxor-used-as-pow` 13+ | `-Wxor-used-as-pow` 10+ | — |

### Format Strings

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `FORMAT_TYPE_MISMATCH` | printf/scanf argument type does not match the format specifier | `-Wformat` | `-Wformat` | `C4313`<br>`C4477`, `C4777` 19.00+ |
| `FORMAT_TOO_FEW_ARGS` | Too few arguments for the format string | `-Wformat` | `-Wformat-insufficient-args` 12+ | `C4473` 19.00+ |
| `FORMAT_TOO_MANY_ARGS` | Too many arguments for the format string | `-Wformat-extra-args`<br>adds `-Wformat` | `-Wformat-extra-args` | `C4474` 19.00+ |
| `FORMAT_INVALID_SPECIFIER` | Invalid conversion specifier or length modifier | `-Wformat` | `-Wformat-invalid-specifier` | `C4475`, `C4476` 19.00+ |
| `FORMAT_NONLITERAL` | Format string is not a string literal | `-Wformat-nonliteral`<br>adds `-Wformat` | `-Wformat-nonliteral` | `C4774` 19.00+ |
| `FORMAT_SECURITY` | Non-literal format string with no arguments (format security) | `-Wformat-security`<br>adds `-Wformat` | `-Wformat-security` | `C4774` 19.00+ |
| `FORMAT_OVERFLOW` | sprintf/snprintf output may overflow or be truncated (optional value: `FORMAT_OVERFLOW=N`) | `-Wformat-overflow[=N]`, `-Wformat-truncation` 7+ | `-Wformat-overflow`, `-Wformat-truncation` 18+ | — |
| `FORMAT_SIGNEDNESS` | Signedness mismatch between format and argument | `-Wformat-signedness` 5+<br>adds `-Wformat` ‡ | `-Wformat-signedness` 19+ ‡ | — |

### Memory, Pointers & Bounds

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `STRINGOP_OVERFLOW` | Buffer overrun found at compile time in memory/string functions (optional value: `STRINGOP_OVERFLOW=N`) | `-Wstringop-overflow[=N]` 7+ | `-Wfortify-source` 9+ | `C4789` 14.00+ |
| `ARRAY_BOUNDS` | Array subscript out of bounds (optional value: `ARRAY_BOUNDS=N`) | `-Warray-bounds`<br>`-Warray-bounds[=N]` 5+ | `-Warray-bounds` | — |
| `ADDRESS_OF_PACKED_MEMBER` | Address of a packed member may be unaligned | `-Waddress-of-packed-member` 9+ | `-Waddress-of-packed-member` | `C4366` 14.00+ |
| `DELETE_INCOMPLETE` | delete of a pointer to an incomplete type | `-Wdelete-incomplete` C++ 4.9+ | `-Wdelete-incomplete` | `C4150` |
| `SIZEOF_POINTER_MEMACCESS` | sizeof(pointer) used as the size in memcpy/memset | `-Wsizeof-pointer-memaccess` | `-Wsizeof-pointer-memaccess` | — |
| `CLASS_MEMACCESS` | memset/memcpy on a non-trivially copyable class object | `-Wclass-memaccess` C++ 8+ | `-Wdynamic-class-memaccess`<br>`-Wnontrivial-memcall` 20+ | — |
| `MISMATCHED_NEW_DELETE` | Mismatched new/delete forms | `-Wmismatched-new-delete` C++ 11+ | `-Wmismatched-new-delete` | — |
| `FREE_NONHEAP_OBJECT` | Freeing an object not allocated on the heap | `-Wfree-nonheap-object` | `-Wfree-nonheap-object` 12+ | — |
| `NULL_DEREFERENCE` | Null pointer dereference | `-Wnull-dereference` 6+ | `-Wnull-dereference` | — |
| `NONNULL` | Null passed to a nonnull parameter | `-Wnonnull` | `-Wnonnull` | — |
| `POINTER_ARITH` | Arithmetic on void* or function pointers | `-Wpointer-arith` | `-Wpointer-arith` | — |
| `UNTERMINATED_STRING_INIT` | char array too small for the terminating null of its string initializer | `-Wunterminated-string-initialization` C 15+ | `-Wunterminated-string-initialization` 21+ | `C4295` |
| `SIZEOF_ARRAY_ARGUMENT` | sizeof applied to an array function parameter | `-Wsizeof-array-argument` 5+ | `-Wsizeof-array-argument` | — |
| `VLA` | Variable-length array used | `-Wvla` | `-Wvla` | — |
| `FRAME_LARGER_THAN` | Stack frame larger than a limit (value: `FRAME_LARGER_THAN=N`) | `-Wframe-larger-than=N` | `-Wframe-larger-than=N` 13+ | — |

### Lifetime & Dangling

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `RETURN_LOCAL_ADDRESS` | Returning the address of a local variable or temporary | `-Wreturn-local-addr` | `-Wreturn-stack-address` | `C4172` |
| `DANGLING` | Pointer or reference left dangling after the object's lifetime ends | `-Wdangling-pointer` 12+<br>`-Wdangling-reference` C++ 13+ | `-Wdangling` 7+ | — |

### Classes, Inheritance & Special Members

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `NON_VIRTUAL_DTOR` | Polymorphic class has a non-virtual destructor | `-Wnon-virtual-dtor` C++ | `-Wnon-virtual-dtor` | `C4265`<br>`C5204` 19.25+ |
| `DELETE_NON_VIRTUAL_DTOR` | delete through a base pointer whose destructor is non-virtual | `-Wdelete-non-virtual-dtor` C++ | `-Wdelete-non-abstract-non-virtual-dtor`, `-Wdelete-abstract-non-virtual-dtor` 8+ | `C5205` 19.25+ |
| `DEPRECATED_COPY` | Implicit copy operations deprecated by a user-declared copy operation or destructor (rule of three) | `-Wdeprecated-copy` C++ 9+<br>`-Wdeprecated-copy-dtor` C++ 13+ | `-Wdeprecated-copy` 10+<br>`-Wdeprecated-copy-with-dtor` 13+ | `C5267` 19.37+ |
| `DEFAULTED_FUNCTION_DELETED` | Special member function deleted implicitly | `-Wdefaulted-function-deleted` C++ 15+ | `-Wdefaulted-function-deleted` 8+ | `C4623`, `C4625`, `C4626`<br>`C5024`, `C5025`, `C5026`, `C5027` 19.00+ |
| `MISSING_OVERRIDE` | Missing 'override' on an overriding function | `-Wsuggest-override` C++ 5+ | `-Winconsistent-missing-override`<br>`-Wsuggest-override` 11+ | — |
| `INACCESSIBLE_BASE` | Base class inaccessible because of ambiguity | `-Winaccessible-base` C++ 10+ | `-Winaccessible-base` | `C4584` |
| `MISMATCHED_TAGS` | class/struct keyword differs between declarations | `-Wmismatched-tags` C++ 10+ | `-Wmismatched-tags` | `C4099` |
| `NON_POD_VARARGS` | Non-trivial object passed to a variadic function | `-Wconditionally-supported` C++ 4.9+ | `-Wnon-pod-varargs` | `C4840` 19.10+ |
| `REINTERPRET_BASE_CLASS` | reinterpret_cast between related classes | — | `-Wreinterpret-base-class` | `C4946` |
| `RETURN_TYPE_C_LINKAGE` | extern "C" function returns a type incompatible with C | — | `-Wreturn-type-c-linkage` | `C4190` |

### Platform, ABI & Layout

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `PADDED` | Padding added to a struct or class | `-Wpadded` | `-Wpadded` | `C4820` |

### Casts

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `CAST_FUNCTION_TYPE` | Cast between incompatible function types | `-Wcast-function-type` 8+ | `-Wcast-function-type` 13+<br>`-Wcast-function-type-mismatch` 19+ | `C4191` |
| `POINTER_TO_INT_CAST` | Pointer cast to a smaller integer type | `-Wpointer-to-int-cast` C | `-Wpointer-to-int-cast`, `-Wvoid-pointer-to-int-cast` 11+ | `C4311`, `C4302` |
| `INT_TO_POINTER_CAST` | Integer cast to a pointer of a different size | `-Wint-to-pointer-cast` | `-Wint-to-pointer-cast` | `C4312`, `C4306` |
| `OLD_STYLE_CAST` | C-style cast used in C++ | `-Wold-style-cast` C++ | `-Wold-style-cast` | — |
| `CAST_QUAL` | Cast removes const/volatile qualifiers | `-Wcast-qual` | `-Wcast-qual` | — |
| `CAST_ALIGN` | Cast increases the required alignment | `-Wcast-align`<br>`-Wcast-align=strict` 8+ | `-Wcast-align` | — |

### Arithmetic, Shifts & Overflow

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `INTEGER_OVERFLOW` | Signed integer overflow in a constant expression | `-Woverflow` | `-Winteger-overflow` | `C4307` |
| `SHIFT_COUNT_OVERFLOW` | Shift count negative, or not less than the type width | `-Wshift-count-overflow`, `-Wshift-count-negative` 5+ | `-Wshift-count-overflow`, `-Wshift-count-negative` | `C4293`<br>`C4333` 14.00+ |
| `SHIFT_NEGATIVE_VALUE` | Left shift of a negative value | `-Wshift-negative-value` 6+ | `-Wshift-negative-value` | — |
| `SHIFT_OVERFLOW` | Left shift overflows (optional value: `SHIFT_OVERFLOW=N`) | `-Wshift-overflow[=N]` 6+ | `-Wshift-overflow` | — |
| `DIVISION_BY_ZERO` | Integer division or modulo by zero | `-Wdiv-by-zero` | `-Wdivision-by-zero` | `C4723`, `C4724` |
| `FLOAT_EQUAL` | Floating-point equality comparison | `-Wfloat-equal` | `-Wfloat-equal` | — |
| `DOUBLE_PROMOTION` | float implicitly promoted to double | `-Wdouble-promotion` | `-Wdouble-promotion` | — |

### Preprocessor, Macros & Source Encoding

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `UNDEFINED_MACRO_IN_IF` | Undefined identifier evaluated in #if | `-Wundef` | `-Wundef` | `C4668` |
| `MACRO_REDEFINED` | Macro redefined | — | `-Wmacro-redefined` | `C4005`<br>`C5106` 19.15+ |
| `BUILTIN_MACRO_REDEFINED` | Built-in or reserved macro redefined | `-Wbuiltin-macro-redefined` | `-Wbuiltin-macro-redefined`<br>`-Wreserved-macro-identifier` 13+ | `C4117`<br>`C5308` 19.43+ |
| `EXTRA_TOKENS` | Extra tokens after a preprocessor directive | `-Wendif-labels` | `-Wextra-tokens` | `C4067` ‡ |
| `UNKNOWN_PRAGMAS` | Unknown #pragma | `-Wunknown-pragmas` | `-Wunknown-pragmas` | `C4068` |
| `UNKNOWN_WARNING_OPTION` | Unknown warning option in a diagnostic pragma | `-Wpragmas` | `-Wunknown-warning-option` | `C4619` |
| `PRAGMA_PACK` | #pragma pack state changed by an included header | — | `-Wpragma-pack` 6+ | `C4103`<br>`C5251` 19.31+ |
| `NESTED_COMMENT` | Nested /* or line continuation inside a comment | `-Wcomment` | `-Wcomment` | `C4010` |
| `EXPANSION_TO_DEFINED` | Macro expansion produces 'defined' in #if | `-Wexpansion-to-defined` 7+ | `-Wexpansion-to-defined` | `C5105` 19.15+ |
| `WARNING_DIRECTIVE` | #warning directive | `-Wcpp` | `-Wcpp` 6+ | `C5295` 19.45+ |
| `TRIGRAPHS` | Trigraph found | `-Wtrigraphs` | `-Wtrigraphs` | `C4837` 16.00+ |
| `INVALID_TOKEN_PASTE` | Token pasting does not form a valid token | — | `-Winvalid-token-paste` | `C5103` 19.15+ |
| `EMBEDDED_DIRECTIVE` | Preprocessor directive inside macro arguments | — | `-Wembedded-directive` | `C5101` 19.15+ |
| `INVALID_PP_TOKEN` | Missing terminating quote character | — | `-Winvalid-pp-token` | `C5107` 19.15+ ‡ |
| `UNKNOWN_ESCAPE_SEQUENCE` | Unknown character escape sequence | — | `-Wunknown-escape-sequence` | `C4129` |
| `INVALID_SOURCE_ENCODING` | Invalid UTF-8, or source characters that cannot be represented | `-Winvalid-utf8` 13+ | `-Winvalid-source-encoding`<br>`-Winvalid-utf8` 15+ | `C4828` 19.00+<br>`C5297` 19.46+ |
| `BIDI_CHARS` | Misleading or unterminated Unicode bidirectional control characters | `-Wbidi-chars=unpaired` 12+ | — | `C5255` 19.32+ |
| `DATE_TIME` | Use of __DATE__ / __TIME__ (non-reproducible builds) | `-Wdate-time` 4.9+ | `-Wdate-time` | — |

### Declarations, Prototypes & Linkage

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `IMPLICIT_FUNCTION_DECLARATION` | Implicit function declaration (C) | `-Wimplicit-function-declaration` C | `-Wimplicit-function-declaration` | `C4013` |
| `IMPLICIT_INT` | Implicit int (missing type specifier) | `-Wimplicit-int` C | `-Wimplicit-int` | `C4218`<br>`C4431` 14.00+ |
| `STRICT_PROTOTYPES` | Function declared without a prototype, as '()' (C) | `-Wstrict-prototypes` C | `-Wstrict-prototypes` 5+ | `C4255` |
| `OLD_STYLE_DEFINITION` | Old-style (K&R) function definition (C) | `-Wold-style-definition` C | `-Wdeprecated-non-prototype` 15+ | `C4131` |
| `VEXING_PARSE` | Most vexing parse | `-Wvexing-parse` C++ 11+ | `-Wvexing-parse` | `C4930` |
| `IGNORED_QUALIFIERS` | Qualifier on a return type or function type has no effect | `-Wignored-qualifiers` | `-Wignored-qualifiers` | `C4180`<br>`C5266` 19.36+ |
| `DUPLICATE_DECL_SPECIFIER` | Duplicate declaration specifier (e.g. const const) | `-Wduplicate-decl-specifier` C 7+ | `-Wduplicate-decl-specifier` | `C4114` |
| `EMPTY_DECLARATION` | Declaration does not declare anything (e.g. typedef without a name) | — | `-Wmissing-declarations` | `C4091` |
| `UNDEFINED_INLINE` | Inline function used but never defined | — | `-Wundefined-inline` | `C4506` ‡ |
| `MISSING_PROTOTYPES` | Global function defined without a previous prototype or declaration | `-Wmissing-prototypes` C<br>`-Wmissing-declarations` | `-Wmissing-prototypes` | — |
| `MISSING_VARIABLE_DECLARATIONS` | Global variable defined without a previous extern declaration | `-Wmissing-variable-declarations` C 14+ | `-Wmissing-variable-declarations` | — |

### Attributes

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `UNKNOWN_ATTRIBUTES` | Unknown attribute | `-Wattributes` | `-Wunknown-attributes` | `C5030` 19.00+ |
| `IGNORED_ATTRIBUTES` | Attribute ignored, or not allowed in this position | `-Wattributes` | `-Wignored-attributes` | `C4869` 19.11+<br>`C5240` 19.29+ |

### Deprecated Features

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `DEPRECATED_DECLARATIONS` | Use of a declaration marked deprecated | `-Wdeprecated-declarations` | `-Wdeprecated-declarations` | `C4996`, `C4995` |
| `DEPRECATED_REGISTER` | 'register' storage class (removed in C++17) | `-Wregister` C++ 7+ | `-Wdeprecated-register`, `-Wregister` | `C5033` 19.11+ |
| `DEPRECATED_VOLATILE` | Deprecated uses of volatile (C++20) | `-Wvolatile` C++ 10+ | `-Wdeprecated-volatile` 10+ | `C5214`, `C5215`, `C5216`, `C5217` 19.27+ |
| `DEPRECATED_COMMA_SUBSCRIPT` | Comma operator in a subscript expression | `-Wcomma-subscript` C++ 10+ | `-Wdeprecated-comma-subscript` 10+ | `C4709`<br>`C5061` 19.25+ |
| `DEPRECATED_ENUM_ENUM_CONVERSION` | Arithmetic or comparison between different enumeration types (C++20) | `-Wdeprecated-enum-enum-conversion` C++ 11+ | `-Wdeprecated-enum-enum-conversion` 10+ | `C5054` 19.22+ |
| `DEPRECATED_ENUM_FLOAT_CONVERSION` | Arithmetic between an enumeration and a floating-point type (C++20) | `-Wdeprecated-enum-float-conversion` C++ 11+ | `-Wdeprecated-enum-float-conversion` 10+ | `C5055` 19.22+ |
| `ARRAY_COMPARE` | Comparison between two arrays (C++20) | `-Warray-compare` 12+ | `-Wdeprecated-array-compare` 10+<br>`-Warray-compare` 20+ | `C5056` 19.22+ |
| `DEPRECATED_LITERAL_OPERATOR` | Literal operator declared with a space (operator "" _x) | `-Wdeprecated-literal-operator` C++ 15+ | `-Wdeprecated-literal-operator` 17+ | `C5311` 19.45+ |
| `DEPRECATED_CONSTEXPR_STATIC_DEF` | Redundant out-of-line definition of a constexpr static data member (C++17) | — | `-Wdeprecated-redundant-constexpr-static-def` 17+ | `C5041` 19.12+ |
| `DYNAMIC_EXCEPTION_SPEC` | Dynamic exception specification (throw(...)) | `-Wdeprecated` | `-Wdeprecated-dynamic-exception-spec` 5+ | `C5040` 19.12+ |

### Exceptions

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `THROW_IN_NOEXCEPT` | throw inside a noexcept function will always call std::terminate | `-Wterminate` C++ 6+ | `-Wexceptions` | `C4297` |
| `UNREACHABLE_CATCH` | Exception handler can never be reached (an earlier base-class handler catches it) | `-Wexceptions` C++ 11+ | `-Wexceptions` | `C4286` |

### Move Semantics & Performance

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `PESSIMIZING_MOVE` | std::move on a temporary or local object prevents copy elision | `-Wpessimizing-move` C++ 9+ | `-Wpessimizing-move` | `C5263` 19.34+ |
| `REDUNDANT_MOVE` | Redundant std::move in a return statement | `-Wredundant-move` C++ 9+ | `-Wredundant-move` | — |
| `RANGE_LOOP_COPY` | Range-based for loop copies each element | `-Wrange-loop-construct` C++ 11+ | `-Wrange-loop-construct` 10+ | — |
| `SELF_MOVE` | Object moved to itself | `-Wself-move` C++ 13+ | `-Wself-move` | — |

### Optimization & Code Generation

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `INLINE_FAILED` | inline / __forceinline function not inlined | `-Winline` | — | `C4714`, `C4710` |

### Templates & Concepts

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `INVALID_SPECIALIZATION` | Specialization of a template that must not be specialized | `-Winvalid-specialization` C++ 17+ | `-Winvalid-specialization` 20+ | `C5278`, `C5285` 19.44+ |
| `CTAD_MAYBE_UNSUPPORTED` | Class template argument deduction on a type with no deduction guides | `-Wctad-maybe-unsupported` C++ 11+ | `-Wctad-maybe-unsupported` 9+ | — |

### Standards Conformance & Extensions

| ID | Warns about | GCC | Clang | MSVC |
|---|---|---|---|---|
| `ZERO_LENGTH_ARRAY` | Zero-sized or flexible array member (extension) | — *(only under `-Wpedantic`)* | `-Wzero-length-array` | `C4200` ‡ |
| `ANONYMOUS_STRUCT` | Anonymous (nameless) struct or union (extension) | — *(only under `-Wpedantic`)* | `-Wgnu-anonymous-struct`, `-Wnested-anon-types` | `C4201` |
| `EMPTY_TRANSLATION_UNIT` | Empty translation unit | — *(only under `-Wpedantic`)* | `-Wempty-translation-unit` | `C4206` |
| `EXTRA_SEMI` | Extra semicolon | `-Wextra-semi` C++ 8+ | `-Wextra-semi` | — |
| `ZERO_AS_NULL_POINTER_CONSTANT` | 0 or NULL used as a null pointer constant | `-Wzero-as-null-pointer-constant` C++, C 15+ | `-Wzero-as-null-pointer-constant` 6+ | — |

<!-- END warning table -->

## How versions work

Each mapping is registered from the first compiler version that supports it. For
example, GCC's `-Wshadow=local` is registered from GCC 7, and Clang's `-Wswitch-default`
from Clang 18. A mapping is used only if its version is at or below the version you
declared. Upgrading a compiler therefore doesn't change your warning set until you raise
the declared version. That matters when you build with warnings as errors.

- **Undeclared compiler:** a compiler you don't declare uses the version of the compiler
  actually in use. CMake prints a status message when that happens.
- **Declared version newer than the real compiler:** you get a CMake warning, because
  the compiler may reject flags it doesn't know.
- **GCC versions** are major numbers (`7` means the GCC 7.1 release), except 4.8 and 4.9.
  **Clang versions** are major numbers. **MSVC versions** are compiler versions such as
  `19.40` (Visual Studio 2022 17.10).
- **GCC and Clang start versions** are the first release whose manual documents the flag.
  This covers GCC 4.8 to 16.1 and trunk, and Clang 4 to 23.1 and trunk; the data is in
  `flag_history.csv`. Manuals can lag behind the compiler, so these versions err late.
  A flag already in the oldest manual surveyed is registered at that release.
- **Checked against real compilers:** GCC 13.3 and 14.2 and Clang 18.1 and 20.1 accept
  every flag registered at or below their version, for every ID. Seven flags they
  accepted before the first manual documenting them are registered from the oldest
  version tested instead: `-Wdeprecated-copy-dtor`, for example, is first documented in
  GCC 16 but accepted by GCC 13, so it is registered from 13. Every other flag registered
  for a later version is rejected by them.
- **MSVC start versions** come from Microsoft's "warnings by compiler version" page.
  Codes that page doesn't list are older and registered at 13.00. cl.exe silently
  accepts warning numbers it doesn't know.
- **Language restrictions:** GCC rejects some flags in the other language, for example
  `-Wstrict-prototypes` and `-Wreturn-mismatch` in C++. Those flags are limited to C or
  C++, per release: `-Wenum-conversion` applies to C from GCC 10 and to C++ from GCC 11.
  The restrictions come from the manuals, plus four C++ flags whose manual entry doesn't
  say so (`-Wcast-user-defined`, for one), found by the check above.

## What gets emitted

- **GCC (`GNU`) and Clang (`Clang`, `AppleClang`, clang-cl):** `-Wfoo` to enable,
  `-Wno-foo` to disable, and `-Wfoo -Werror=foo` for `AS_ERROR`.
- **MSVC:** `/w1NNNN` to enable (the warning shows from `/W1` up, with exceptions in C:
  see [Limitations](#limitations)), `/wdNNNN` to disable, and `/w1NNNN /weNNNN` for
  `AS_ERROR`.
- **Values:** `ID=value` fills the value in: `-Wframe-larger-than=8192`, `-Wformat=2`, and
  for `AS_ERROR FORMAT=2`, `-Wformat=2 -Werror=format`.
- **Prerequisites:** GCC ignores some format sub-options unless `-Wformat` is on, so
  enabling `FORMAT_SECURITY`, `FORMAT_NONLITERAL`, `FORMAT_TOO_MANY_ARGS` or
  `FORMAT_SIGNEDNESS` on GCC also emits `-Wformat` (`-Wformat -Wformat-security`).
  Likewise `-Winit-self` needs `-Wuninitialized`, so `INIT_SELF` emits both on GCC.
  Prerequisites come first, so they cannot undo a level another ID sets:
  `ENABLE FORMAT=2 FORMAT_SECURITY` gives `-Wformat -Wformat=2 -Wformat-security`.
  Disabling them leaves the prerequisite alone.
- **Scoping:** each option is wrapped in `$<COMPILE_LANG_AND_ID:...>`, so it only
  reaches its own compiler and language. Only C and C++ are handled.
- **Order:** disables come after enables. If an enabled ID and a disabled ID share a flag
  on some compiler, the disable wins and CMake prints an author warning. For example,
  Clang's `-Wshadow` covers all the `SHADOW_*` IDs.
- **Broader flags:** CMake also prints an author warning when an enabled flag is a
  broader form of a disabled one. While GCC's `-Wshadow` is on (`SHADOW_MEMBER`,
  `SHADOW_GLOBAL`), GCC reports local shadowing under `-Wshadow`, so disabling
  `SHADOW_LOCAL` or `SHADOW_PARAMETER` has no effect on GCC. The reverse works: enabling
  `SHADOW_LOCAL` and disabling `SHADOW_GLOBAL` gives local shadowing only.
- **Interaction with other flags:** options added this way come after
  `CMAKE_<LANG>_FLAGS` and `add_compile_options()` on the command line, so they override
  broad switches such as `-Wall` or `/W4` that are set there.

## Limitations

- **Errors that stay warnings:** GCC reports `INIT_SELF` under `-Wuninitialized`, and
  GCC and Clang (19 and later) report `FORMAT_SIGNEDNESS` under `-Wformat`. So
  `-Werror=init-self` and `-Werror=format-signedness` have no effect, and `AS_ERROR`
  leaves these warnings.
- **MSVC's C compiler** behaves differently from its C++ compiler:
  - `INT_NARROWING`, `FLOAT_CONVERSION`, `SHORTEN_64_TO_32` and `CONSTANT_CONVERSION`
    (C4242, C4244, C4267, C4305) only appear in C when `/W` is at least the warning's own
    level: `/W4`, or `/W2` for C4267 and C4305. `/w1NNNN` doesn't raise them there.
    Disabling works at any level.
  - `EMPTY_BODY` (C4390), `ZERO_LENGTH_ARRAY` (C4200) and `POINTER_BOOL_CONVERSION`
    (C4551) are only reported in C++.
  - `ENUM_COMPARE` is C5287 in C, but in C++ MSVC only warns from C++20 (C5054).
  - In testing, MSVC 19.52 never reported `UNDEFINED_INLINE` (C4506) or
    `INVALID_PP_TOKEN` (C5107). An unterminated quote is error C2001 instead.
- **Other compiler options:** the module only adds warning options, and some warnings
  need more:
  - **Optimisation:** GCC's `MAYBE_UNINITIALIZED`, `ARRAY_BOUNDS` and
    `NULL_DEREFERENCE` need `-O2`. MSVC's C4789 (`STRINGOP_OVERFLOW`) needs `/O2`.
    C4723 (`DIVISION_BY_ZERO` through a variable) and C4710 (`INLINE_FAILED`) need `/O1`
    or `/O2`.
  - **Language standard:** MSVC needs `/std:c++17` for `PESSIMIZING_MOVE`,
    `/std:c++20` for `UNUSED_LAMBDA_CAPTURE`, `/std:c++latest` for
    `DEPRECATED_LITERAL_OPERATOR` and `/std:clatest` for `#warning`.
  - **Errors by default:** some diagnostics are errors by default. Examples are GCC 14's
    implicit declarations and `int` conversions, Clang's narrowing in braces, and Clang
    20's `-Winvalid-specialization`. `DISABLE` turns them off, but `ENABLE` doesn't make
    them warnings; add `-Wno-error=...` for that.
  - Each case in `tests/cases` lists the options it needed (`uw-options`).
- **Compiler quirks found by the tests:**
  - GCC always warns when `__LINE__` is redefined: `-Wbuiltin-macro-redefined` covers
    only `__DATE__`, `__TIME__`, `__TIMESTAMP__`, `__FILE__` and `__BASE_FILE__`.
  - Clang only checks `INVALID_SPECIALIZATION` for templates marked
    `[[clang::no_specializations]]`. libc++ marks its type traits, libstdc++ does not.
  - Clang's `-Winvalid-token-paste` only applies in Microsoft mode (`-fms-extensions`,
    clang-cl). Elsewhere an invalid paste is always an error.
- **`-Wformat` side effect:** because of the prerequisite above, enabling one of those
  format IDs on GCC also turns on `-Wformat`'s own checks. It also resets a `-Wformat=2`
  set earlier on the command line, outside this module, to level 1 (checked with GCC 13
  and 14). Use `FORMAT=2` instead, or add `-Wformat=2` after `target_uniform_warnings()`.
- **`-Wshadow` from elsewhere:** the broader-flag warning only sees flags from this
  module. If `-Wshadow` comes from your own flags, disabling `SHADOW_LOCAL` silently has
  no effect on GCC.
- **Compiler-warning IDs are checked less than concepts:** their GCC and Clang flags were
  compiled on the tested compilers (enabled, disabled and as an error, in C and C++), but
  only concepts have test cases showing that they catch what they describe. cl.exe accepts
  any warning number, so the MSVC IDs rest on Microsoft's documentation alone. Value forms
  newer than the tested compilers, such as GCC 16's `-Wunused-but-set-variable=n`, come
  from the manuals.
- **Warnings left out:** Objective-C warnings; Clang's `-Weverything`, which has no
  `-Werror=` form, and the flags Clang accepts but ignores for GCC compatibility; and GCC's
  `-Wpedantic-ms-format`, which only GCC for MinGW targets accepts.
- **Options the module doesn't add:** a few flags do nothing without another option, and
  their descriptions say so. GCC's `STRICT_FLEX_ARRAYS` needs `-fstrict-flex-arrays`;
  without it GCC prints a warning about the flag itself.
- **Match quality:** many matches are close rather than exact. The map's
  `match_quality` and `notes` columns explain the differences. One GCC flag can cover
  several concepts; `-Wconversion` backs three IDs. Concepts that GCC reports only under
  `-Wpedantic` are not registered for GCC.
- **Untested compilers:** other GCC and Clang versions rely on the documentation
  survey. clang-cl and AppleClang were not tested.
- **AppleClang:** uses the `CLANG` declared version even though Apple numbers its
  releases differently. The check that the real compiler is not older than declared
  skips AppleClang.
- **Other compilers:** Intel, NVCC and other compilers are not handled.
- **Visual Studio generators:** these cannot give C and C++ different options within one
  target, so a mixed target gets the C++ set. This is harmless with MSVC and clang-cl,
  because their options don't depend on the language.

## Testing

Every concept has a small test case in `tests/cases`, with the line that should warn
marked.
Each case was compiled on each compiler with the flags the module emits for it, and had
to warn when its ID was enabled, stop when it was disabled, and fail the build when it
was made an error:

| Compiler | Pass | Known limitation (‡) | No mapping |
|---|---|---|---|
| GCC 13.3 | 139 | 2 | 25 |
| GCC 14.2 | 141 | 2 | 23 |
| Clang 18.1 | 159 | 0 | 7 |
| Clang 20.1 | 161 | 1 | 4 |
| MSVC 19.52 | 114 | 10 (8 of them pass in C++) | 42 |

GCC and Clang ran on Ubuntu 24.04, MSVC with Visual Studio 2026.
`warning_test_results.csv` has the result for every ID, with the reason for each known
limitation. On GCC and Clang, every flag registered for any ID, concept or not, was also
compiled on its own, in C and C++.

To run the tests:

```sh
# No compiler needed; run from any scratch directory.
cmake -P tests/test_resolution.cmake

# Real MSVC build, from a Visual Studio developer prompt with Ninja on PATH.
cmake -DWORK_DIR=<empty scratch dir> -P tests/run_msvc_test.cmake

# Every registered flag against a real GCC or Clang (enable, disable, error; C and C++).
cmake -DCC=gcc-14 -DCXX=g++-14 -DWORK_DIR=<scratch dir> -P tests/check_flags_accepted.cmake

# Real GCC or Clang build, with Ninja on PATH (CMake 3.19 or newer to run).
cmake -DCC=clang-20 -DCXX=clang++-20 -DWORK_DIR=<scratch dir> -P tests/run_gcc_clang_test.cmake

# Every case on one compiler (MSVC: -DCC=cl -DCXX=cl, from a developer prompt).
cmake -DCC=gcc-14 -DCXX=g++-14 -DWORK_DIR=<results dir> -P tests/run_warning_cases.cmake
# After running it with each compiler: the table in warning_test_results.csv.
cmake -DRESULTS_DIR=<results dir> -P tests/merge_warning_results.cmake
# Check that run_warning_cases.cmake catches mistakes.
cmake -DCC=gcc-14 -DCXX=g++-14 -DWORK_DIR=<scratch dir> -P tests/check_case_driver.cmake
```

`run_warning_cases.cmake` compiles each case in `tests/cases` three times with the
flags the module emits for that compiler and version. Every concept needs a case; other
IDs may have one.

- with the ID enabled, a warning must appear on a line marked `uw-warn`;
- with it then disabled, that warning must be gone;
- with the ID as an error, the build must fail on that warning.

Any complaint about the options fails the case. A case file can add options
(`uw-options GCC: -O2`), skip a compiler that cannot be tested with it (`uw-skip`), or
record a known failure and its reason (`uw-xfail`). It fails if a known failure passes.
It also reports an ID whose flags apply only to the other language when no case is
written in that language. `check_case_driver.cmake` runs it on
`tests/case_driver_selftest`, cases that are wrong on purpose: a warning on the wrong
line, a bad option, a disable that cannot work, and a known failure that passes.

`check_flags_accepted.cmake` fails on any diagnostic about the options themselves: an
unknown flag, a flag for the wrong language, or one GCC ignores ("ignored without
-Wformat"). It turns `-Wformat` off first, because Ubuntu builds GCC with it on, which
hides that last case. An ID with an optional value is checked with and without one. It
also lists, for information, flags the compiler accepts earlier than registered.

## Repository layout

| Path | Contents |
|---|---|
| `cmake/UniformWarnings.cmake` | The module |
| `cmake/UniformWarningsRegistry.cmake` | Generated: every ID and its per-compiler, per-version mappings |
| `docs/warning-ids.md` | Generated: the tables of every ID, by category |
| `warning_ids.csv` | Generated: every ID, with its kind, category, description and what each compiler gets |
| `cross_compiler_warning_map.csv` | The 166 concepts and their flags, with match quality and notes |
| `gcc_warnings.csv`, `clang_warnings.csv`, `msvc_warnings.csv` | Every warning of each compiler, categorised; the source of the compiler-warning IDs |
| `gcc_clang_same_name_flags.csv`, `warning_control_options.csv` | Flags with the same name in GCC and Clang; the general warning switches of each compiler |
| `flag_history.csv` | The first GCC or Clang release documenting each flag, plus GCC language notes by release |
| `warning_test_results.csv` | Each ID's test result on each compiler tested, with the reasons for known failures |
| `tests/` | Script tests, the per-ID cases (`tests/cases`), a flag check, and MSVC and GCC/Clang build tests |
| `tools/` | The scripts that download the docs and rebuild everything above |

## Regenerating the data

The scripts in `tools/` rebuild everything from the compilers' online documentation.
Run Python with `-I`, and keep downloaded files in their own folder.

```sh
python -I tools/download.py <dl_dir> @tools/trunk_docs.txt           # current GCC, Clang and MSVC docs
python -I tools/parse.py <dl_dir> <work>/parsed.json
python -I tools/fetch_msvc_pages.py <work>/parsed.json <dl_dir>/msvc_pages <work>/msvc_page_levels.json
python -I tools/build_csvs.py <work>/parsed.json tools/mapping.txt <out_dir>   # then copy the CSVs here
python -I tools/survey_history.py download <history_dir>                      # GCC and Clang release docs
python -I tools/survey_history.py parse <history_dir> gcc_warnings.csv clang_warnings.csv flag_history.csv
python -I tools/generate_registry.py .
python -I tools/generate_docs.py .     # the Warning IDs tables above, docs/warning-ids.md and warning_ids.csv
```

`fetch_msvc_pages.py` fetches the individual pages of MSVC warnings whose level the
overview tables give differently. `build_csvs.py` reads its output from next to
`parsed.json`.

`tools/mapping.txt` is the hand-curated list of concepts. Edit it to add or change a
concept, then rerun `build_csvs.py`, `generate_registry.py` and `generate_docs.py`. The
corrections that testing found in the manuals (flags accepted earlier than documented,
missing language notes, misprints) are tables at the top of `generate_registry.py`.
