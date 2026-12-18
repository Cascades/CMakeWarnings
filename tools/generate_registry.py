"""Generate cmake/UniformWarningsRegistry.cmake from the warning CSVs.

usage: python -I generate_registry.py <project_dir>

Reads, from <project_dir>:
  cross_compiler_warning_map.csv  - the concepts matched across compilers (cmake_id) and their
                                    flags/codes
  gcc_warnings.csv                - every GCC warning flag, its language (trunk manual) and
                                    description
  clang_warnings.csv              - every Clang warning group
  msvc_warnings.csv               - every MSVC warning and the compiler version that introduced it
  flag_history.csv                - the first GCC/Clang release documenting each flag, and the
                                    language each GCC release allows it in
and writes <project_dir>/cmake/UniformWarningsRegistry.cmake.

The registry has two kinds of ID:
  * the concepts of cross_compiler_warning_map.csv, which group equivalent warnings of GCC,
    Clang and MSVC under one name (SHADOW_LOCAL = -Wshadow=local / -Wshadow / C4456);
  * one ID for every other warning, named after it: -Wuseless-cast is USELESS_CAST,
    -Wc++20-compat is CXX20_COMPAT, MSVC's C4061 is C4061.  A GCC and a Clang flag with the
    same name share one ID.  A flag whose name is already a concept is part of that concept.

The registry holds the properties that uniform_warnings_define() and uniform_warnings_register()
would set, written out directly: calling those functions for 2000+ IDs made including the
module take a second.  tests/test_resolution.cmake checks every entry against
uniform_warnings_register().
"""
import csv
import os
import re
import sys

GCC_SURVEYED = "17"     # GCC trunk manual (17.0.0) used for gcc_warnings.csv
CLANG_SURVEYED = "24"   # Clang trunk reference (24.0.0git) used for clang_warnings.csv
MSVC_UNKNOWN_SINCE = "13.00"  # codes absent from Microsoft's by-version page predate it (VS 2002)
FAMILY_NAME = {"GCC": "GCC", "CLANG": "Clang", "MSVC": "MSVC"}

# Flags that turn on a large, mixed set of warnings.  A concept that only maps to one of these
# is left unregistered for that compiler rather than switching the whole group on or off.
UMBRELLA = {"-Wpedantic", "-Wall", "-Wextra"}

# Flags whose enable/disable spellings cannot be derived as -Wfoo / -Wno-foo.
#   flag -> (enable form, disable form)          {VALUE} is filled from ID=value by the caller.
SPECIAL = {
    ("GCC", "-Wbidi-chars"): ("-Wbidi-chars=unpaired", "-Wbidi-chars=none"),
    ("GCC", "-Wframe-larger-than"): ("-Wframe-larger-than={VALUE}", "-Wno-frame-larger-than"),
    ("CLANG", "-Wframe-larger-than"): ("-Wframe-larger-than={VALUE}", "-Wno-frame-larger-than"),
}

# Flags that do nothing unless another flag is on: flag -> prerequisite, added when enabling.
# GCC says "'-Wformat-security' ignored without '-Wformat'" (-Wformat-signedness is ignored
# silently); checked with GCC 13 and 14 on Ubuntu, which turns -Wformat on by default, by
# switching it off first.  Clang's format sub-groups work on their own.
REQUIRES = {
    ("GCC", flag): "-Wformat"
    for flag in ("-Wformat-contains-nul", "-Wformat-extra-args", "-Wformat-nonliteral",
                 "-Wformat-security", "-Wformat-signedness", "-Wformat-y2k", "-Wformat-zero-length")
}
# GCC's manual: "this option can only be used with the -Wuninitialized option"; GCC 13 and 14
# report nothing for int i = i; without it (tests/cases/INIT_SELF.c).
REQUIRES[("GCC", "-Winit-self")] = "-Wuninitialized"

# Flags that a real compiler accepted before the first manual documenting them:
# flag -> the oldest version tested (tests/check_flags_accepted.cmake).  Only ever lowers
# the documented version.
TESTED_SINCE = {
    ("GCC", "-Wdeprecated-copy-dtor"): "13",            # first documented in GCC 16.1
    ("GCC", "-Wcannot-profile"): "13",                  # 16.1
    ("GCC", "-Wformat-diag"): "13",                     # 16.1
    ("GCC", "-Wpsabi"): "13",                           # 15.1
    ("CLANG", "-Wmissing-format-attribute"): "18",      # 22.1
    ("CLANG", "-Wmissing-include-dirs"): "18",          # 19.1
    ("CLANG", "-Wunsafe-buffer-usage-in-container"): "18",  # 19.1
}

# ---------------------------------------------------------------------------- per-warning IDs

# Rows of gcc_warnings.csv that are not warnings but control all of them.
NOT_WARNINGS = {"-Werror", "-Werror=", "-Wfatal-errors", "-Wsystem-headers"}
# Rows that are not a warning of their own, or that the module cannot pass to every compiler.
SKIPPED_FLAGS = {
    # The heading of -Wsuggest-attribute=pure, =const and the rest, which have their own IDs.
    ("GCC", "-Wsuggest-attribute=attribute-name"),
    # MinGW targets only: GCC for other targets rejects it ("unrecognized command-line option").
    ("GCC", "-Wpedantic-ms-format"),
}
# Misprints in a manual: documented spelling -> the flag the compiler accepts.  GCC's manual
# lists -Wnopacked-bitfield-compat (from GCC 10) for -Wno-packed-bitfield-compat.
MISPRINTS = {("GCC", "-Wnopacked-bitfield-compat"): "-Wpacked-bitfield-compat"}
DOCUMENTED_AS = {(family, real): doc for (family, doc), real in MISPRINTS.items()}
# C++ flags whose manual entry lacks the "(C++ and Objective-C++ only)" note: GCC 13 and 14 say
# "valid for C++/ObjC++ but not for C".
GCC_LANG = {flag: "CXX" for flag in ("-Wcast-user-defined", "-Winterference-size",
                                      "-Wmissing-requires", "-Wmissing-template-keyword")}
# Error forms other than -Werror=<flag>: flag -> [(from version, error form)].  From GCC 14
# -Wc11-c2x-compat is an alias of -Wc11-c23-compat, and GCC 14 rejects -Werror=c11-c2x-compat
# ("is not an option that controls warnings"); GCC 13 has no -Wc11-c23-compat.
ERROR_FORMS = {("GCC", "-Wc11-c2x-compat"): [("14", "-Werror=c11-c23-compat")]}
# Flags that do nothing without an option the module does not add (GCC 13 and 14:
# "'-Wstrict-flex-arrays' is ignored when '-fstrict-flex-arrays' is not present").  The
# description says so.
NEEDS_OPTION = {("GCC", "-Wstrict-flex-arrays"): "-fstrict-flex-arrays"}
# The module only passes options to C and C++ compilations.
SKIPPED_CATEGORIES = {"Objective-C"}
# "-Wfoo=<this>" stands for a value, not for a separate warning (-Wshadow=local is one).
PLACEHOLDER = re.compile(r"\d+|n|level|type|value|kind|byte-size|\[.*\]")
# Flags with a value whose bare form GCC rejects ("unrecognized command-line option
# '-Wlarger-than'"; checked with GCC 13 and 14), and the two later flags whose manual entry
# only shows them with a value.  The other flags with a value take it optionally
# (-Wformat or -Wformat=2; checked the same way).
#
# Also required: -Waligned-new, whose -Werror= form must repeat the level (GCC 13 and 14
# reject -Werror=aligned-new: "not an option that controls warnings", but accept
# -Werror=aligned-new=all), and -Wabi, which on its own "won't warn about anything" (GCC 13 and
# 14) unless an older -fabi-version is chosen.
VALUE_REQUIRED = {"-Walloc-size-larger-than", "-Walloca-larger-than", "-Wframe-larger-than",
                  "-Wlarger-than", "-Wstack-usage", "-Wvla-larger-than",
                  "-Wleading-whitespace", "-Wzero-init-padding-bits", "-Waligned-new", "-Wabi"}
# Values that a manual only describes in the text: flag -> (first version, what the value is).
# The GCC 5 manual is the first with -Wabi=n.
TEXT_VALUES = {("GCC", "-Wabi"): ("5", "an ABI version, such as 11")}
# Values the manual's heading only names ("-Wleading-whitespace=kind"), from the GCC 15 text.
VALUE_HINTS = {("GCC", "-Wleading-whitespace"): "spaces, tabs, blanks or none",
               ("GCC", "-Wtrailing-whitespace"): "blanks, any or none"}
# First version accepting the value form, where flag_history.csv dates it too late: the GCC 7
# manual describes -Waligned-new=all in the text of -Waligned-new, but only GCC 16's lists it in
# the option's heading; GCC 13 and 14 accept it.
VALUE_SINCE = {("GCC", "-Waligned-new"): "7"}
# A flag whose name is a concept that maps the compiler to an equivalent flag: it adds nothing.
SAME_AS_CONCEPT = {
    ("CLANG", "-Wdelete-non-virtual-dtor"),  # the parent of the two groups DELETE_NON_VIRTUAL_DTOR uses
    ("GCC", "-Wshadow=global"),              # "Same as -Wshadow" (GCC manual), as SHADOW_GLOBAL uses
}

# GCC documents warnings that are on by default by their -Wno- form ("Do not warn about ...").
# The ID describes the warning, so those sentences are turned round.
POSITIVE = [
    (r"^If -Wformat is specified, do not warn about (.*?)\.?$", r"Warn about \1 (with -Wformat)."),
    (r"^(?:Do not|Don't) warn\b", "Warn"),
    (r"^Do not error on\b", "Diagnose"),
    (r"^Don't diagnose\b", "Diagnose"),
    (r"^Suppress warnings? (about|when|if|for)\b", r"Warn \1"),
    (r"^Suppress warnings from\b", "Warnings from"),
    (r"^Suppress warning messages\b", "Warning messages"),
    (r"^Disable (?:the )?warnings? (about|when|if|for)\b", r"Warn \1"),
    (r"^Disable the warning\b", "Warn"),
    (r"^Disable the diagnostic for\b", "Diagnose"),
    (r"^Disable pedwarn for\b", "Pedantic warning for"),
    (r", do not warn\b", ", warn"),
]

# Clang groups whose diagnostics the reference does not list.
CLANG_DESCRIPTIONS = {
    "-W#warnings": "#warning directives",
    "-W#pragma-messages": "#pragma message directives",
    "-Wuser-defined-warnings": "Warnings from diagnose_if attributes",
    "-Wapinotes": "Problems in API notes files",
    "-Wclangir": "Diagnostics from the ClangIR code generator",
    "-Wpass-failed": "An optimization pass that was asked for (such as #pragma clang loop) failed",
    "-Winline-asm": "Diagnostics from the integrated assembler about inline assembly",
    "-Wsource-mgr": "Diagnostics the backend reports against the source, such as from inline assembly",
}


def read(path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def lookup(rows_by_flag, flag):
    """Row for a flag, falling back to the documented '=arg' spelling (-Wbidi-chars=[...])."""
    if flag in rows_by_flag:
        return rows_by_flag[flag]
    for key, row in rows_by_flag.items():
        if key.startswith(flag + "="):
            return row
    return None


def gcc_lang(note):
    """'C', 'CXX' or '' (both) from the manual's language note."""
    tokens = re.findall(r"Objective-C\+\+|Objective-C|C\+\+|C(?![A-Za-z+])", note)
    has_c, has_cxx = "C" in tokens, "C++" in tokens
    if has_cxx and not has_c:
        return "CXX"
    if has_c and not has_cxx:
        return "C"
    return ""


def lang_set(code):
    return {"C"} if code == "C" else {"CXX"} if code == "CXX" else {"C", "CXX"}


def gcc_lang_segments(since, history_row, trunk_lang):
    """[(version, languages added at that version)] for one GCC flag.

    Each release's language note is intersected with trunk's, so a restriction that only
    later manuals spell out applies to every release, while a flag that was opened up to
    another language (e.g. -Wenum-conversion, C only in GCC 10) gains it from that release.
    """
    trunk = lang_set(trunk_lang)
    points = []
    for item in history_row.get("language_by_release", "").split():
        version, lang = item.rsplit(":", 1)
        points.append((release_since(version, "GCC"), lang_set(lang) & trunk))
    points.append((GCC_SURVEYED, trunk))
    if not points[0][1]:
        points[0] = (points[0][0], trunk)
    segments, have = [], set()
    for version, langs in points:
        added = langs - have
        if added:
            segments.append((since if not segments else version, added))
            have |= added
    return segments


def release_since(version, compiler):
    """'7.1' -> '7' (first GCC 7 release), '4.8' stays, Clang '18.1' -> '18'."""
    major, minor = (version.split(".") + ["0"])[:2]
    if compiler == "GCC" and int(major) < 5:
        return f"{major}.{minor}"
    return major


def vkey(version):
    return tuple(int(x) for x in version.split("."))


def later(a, b):
    return a if vkey(a) >= vkey(b) else b


def merge_takes_value(a, b):
    return "REQUIRED" if "REQUIRED" in (a, b) else (a or b)


def msvc_since(introduced):
    m = re.search(r"compiler version (\d+)\.(\d+)", introduced)
    return f"{int(m.group(1))}.{m.group(2)}" if m else ""


def cmake_quote(text):
    text = text.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace(";", ",")
    return f'"{text}"'


def wrap_comment(text, width=100):
    words, lines, line = text.split(), [], "#"
    for w in words:
        if len(line) + 1 + len(w) > width:
            lines.append(line)
            line = "#  "
        line += " " + w
    if line.strip("# "):
        lines.append(line)
    return lines


def flag_id(flag):
    """-Wuseless-cast -> USELESS_CAST, -Wc++20-compat -> CXX20_COMPAT, -W#warnings -> HASH_WARNINGS."""
    name = flag[2:].replace("++", "XX").replace("#", "HASH-")
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").upper()


def shorten(text, limit=160):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def gcc_summary(row):
    """The first sentence of a GCC manual entry (the second, after -fanalyzer boilerplate)."""
    sentences = re.split(r"(?<=\.)\s+(?=[A-Z]|-W)", " ".join(row["description"].split()))
    first = sentences[0]
    if first.startswith("This warning requires -fanalyzer") and len(sentences) > 1:
        first = sentences[1]
    if row["listed_in_manual_as"].startswith("-Wno-"):
        for pattern, replacement in POSITIVE:
            first = re.sub(pattern, replacement, first)
    return shorten(first.rstrip(":"))


def clang_summary(row):
    if row["flag"] in CLANG_DESCRIPTIONS:
        return CLANG_DESCRIPTIONS[row["flag"]]
    examples = [e.strip() for e in row["example_diagnostics"].split("||")
                if e.strip() and not e.strip().startswith("...")]
    if examples:
        text = "; ".join(examples[:2])
        return shorten(text[0].upper() + text[1:])
    if row["kind"].startswith("alias of "):
        return "Alias of " + row["kind"][len("alias of "):]
    if row["controls"]:
        return shorten("Controls " + ", ".join(row["controls"].split()))
    return "Clang warning group " + row["flag"]


def value_hint(spellings):
    """'1 or 2', 'none, global or all', 'a size in bytes' from the documented =values."""
    numbers = sorted({s for s in spellings if s.isdigit()}, key=int)
    choices = [c for s in spellings if s.startswith("[") for c in s.strip("[]").split("|")]
    words = choices or numbers
    if words:
        return ", ".join(words[:-1]) + " or " + words[-1] if len(words) > 1 else words[0]
    if "byte-size" in spellings:
        return "a size in bytes"
    if spellings & {"n", "level"}:
        return "a level"
    return "see the GCC manual"


class Registry:
    """Builds the registry entries of GCC and Clang flags."""

    def __init__(self, history, gcc_rows):
        self.history = history
        self.gcc = gcc_rows
        self.stats = {"GCC": 0, "CLANG": 0, "MSVC": 0}
        self.problems = []

    def entries(self, cid, family, flag, value=None):
        """[(since, lang, spec, off, prerequisite, err)] for one GCC or Clang flag; off and err
        are empty for the derived forms.

        value: None, or (required, value_since) for a flag that takes a value.
        """
        doc_flag = DOCUMENTED_AS.get((family, flag), flag)
        hist = lookup(self.history.get(family, {}), doc_flag)
        if hist is None:
            self.problems.append(f"{cid}: no history for {family} {flag}")
            return []
        since = release_since(hist["first_documented_in"], family)
        tested = TESTED_SINCE.get((family, flag))
        if tested and vkey(tested) < vkey(since):
            since = tested
        segments = [(since, {"C", "CXX"})]
        if family == "GCC":
            g = lookup(self.gcc, doc_flag)
            if g is None:
                self.problems.append(f"{cid}: {flag} not in gcc_warnings.csv")
                return []
            segments = gcc_lang_segments(since, hist, GCC_LANG.get(flag) or gcc_lang(g["language"]))
        out = []
        for seg_since, langs in segments:
            lang = "" if langs == {"C", "CXX"} else next(iter(langs))
            if (family, flag) in SPECIAL:
                on, off = SPECIAL[(family, flag)]
                out.append((seg_since, lang, on, off, "", ""))
                continue
            required = REQUIRES.get((family, flag), "")
            if value is None:
                out.append((seg_since, lang, flag, "", required, ""))
                continue
            needs_value, value_since = value
            value_since = later(value_since, seg_since)
            if needs_value:
                out.append((value_since, lang, flag + "={VALUE}", "-Wno-" + flag[2:], required, ""))
                continue
            if value_since != seg_since:  # the bare flag first, its value form from a later version
                out.append((seg_since, lang, flag, "", required, ""))
            out.append((value_since, lang, flag + "[={VALUE}]", "", required, ""))
        for err_since, err in ERROR_FORMS.get((family, flag), []):
            # From that version on the flag has another error form: an entry of that version
            # supersedes each older one (the newest entry for a flag wins).
            updated = []
            for e in out:
                if vkey(e[0]) < vkey(err_since):
                    updated += [e, (err_since,) + e[1:5] + (err,)]
                else:
                    updated.append(e[:5] + (err,))
            out = updated
        return out

    def property_values(self, family, entries):
        """The stored entries ("since|lang|on|off|err|valued") for some (since, lang, spec, off,
        prerequisite, err) tuples, oldest first, and whether the ID takes a value.

        Builds exactly what uniform_warnings_register() would store (tests/test_resolution.cmake
        checks every entry against it): -Wno-<flag> unless OFF is given, -Werror=<flag> (for
        Clang without any "=value"), and for "-Wfoo[={VALUE}]" the bare flag plus the valued form.
        """
        values, takes_value, seen_prerequisites = [], "", set()
        for since, lang, spec, off, required, err in sorted(entries, key=lambda e: vkey(e[0])):
            lang = lang or "ALL"
            if required and (since, lang, required) not in seen_prerequisites:
                seen_prerequisites.add((since, lang, required))
                values.append(f"{since}|{lang}|{required}|||")
            valued = ""
            flag = spec
            if spec.endswith("[={VALUE}]"):
                flag = spec[:-len("[={VALUE}]")]
                valued = flag + "={VALUE}"
            name = flag[2:]
            if family == "CLANG":
                name = name.split("=", 1)[0]
            values.append(f"{since}|{lang}|{flag}|{off or '-Wno-' + flag[2:]}|{err or '-Werror=' + name}|{valued}")
            if "{VALUE}" in flag:
                takes_value = "REQUIRED"
            elif valued:
                takes_value = merge_takes_value(takes_value, "OPTIONAL")
            self.stats[family] += 1
        return values, takes_value


def property_lines(cid, category, quality, description, families, takes_value=""):
    """set_property() lines for one ID: what uniform_warnings_define() and _register() store."""
    out = [f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_{cid}_CATEGORY {cmake_quote(category)})",
           f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_{cid}_QUALITY {cmake_quote(quality)})",
           f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_{cid}_DESCRIPTION {cmake_quote(description)})"]
    for family, values in families:
        if not values:
            continue
        if len(values) == 1:
            out.append(f'set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_{cid}_{family} "{values[0]}")')
        else:
            out.append(f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_{cid}_{family}")
            out += [f'  "{v}"' for v in values]
            out[-1] += ")"
    if takes_value:
        out.append(f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_{cid}_TAKES_VALUE {takes_value})")
    return out


def msvc_values(codes):
    """Entries for (since, number) pairs: /w1N to enable, /wdN to disable, /weN as an error."""
    return [f"{since}|ALL|/w1{code}|/wd{code}|/we{code}|" for since, code in codes]


def collect_flags(gcc_rows, clang_rows, history):
    """{ID: {family: {"flag", "row", "value", "hint"}}} for every GCC and Clang warning flag."""
    ids = {}
    values = {}  # (family, base) -> set of documented "=value" spellings
    for family, rows in (("GCC", gcc_rows), ("CLANG", clang_rows)):
        for row in rows:
            flag = row["flag"]
            if row["category"] in SKIPPED_CATEGORIES or flag in NOT_WARNINGS or flag == "-W":
                continue
            if family == "CLANG" and row["kind"].startswith("no-op"):
                continue  # accepted for GCC compatibility, does nothing
            if (family, flag) in SKIPPED_FLAGS:
                continue
            flag = MISPRINTS.get((family, flag), flag)
            if "=" in flag:
                base, arg = flag.split("=", 1)
                if family == "CLANG" or PLACEHOLDER.fullmatch(arg):
                    values.setdefault((family, base), set()).add(arg)
                    flag = base
            entry = ids.setdefault(flag_id(flag), {}).setdefault(family, {"flag": flag, "row": None})
            # Describe a flag by its own entry, unless that only says how to turn it off
            # ("Disable -Wlarger-than= warnings.") and its =value entry describes the warning.
            negative = row.get("listed_in_manual_as", "").startswith("-Wno-")
            if entry["row"] is None or (flag == row["flag"] and not negative) or (
                    entry["row"].get("listed_in_manual_as", "").startswith("-Wno-")
                    and entry["row"]["description"].startswith("Disable -W") and not negative):
                entry["row"] = row
    # Whether each flag with a value needs it, and from which version the value is accepted.
    for families in ids.values():
        for family, entry in families.items():
            spellings = values.get((family, entry["flag"]))
            entry["value"] = None
            entry["hint"] = ""
            if (family, entry["flag"]) in TEXT_VALUES:
                since, entry["hint"] = TEXT_VALUES[(family, entry["flag"])]
                entry["value"] = (entry["flag"] in VALUE_REQUIRED, since)
                continue
            if not spellings or spellings == {""}:
                continue  # Clang's -Wframe-larger-than= alias: the concept handles it
            if "attribute-name" in spellings:
                continue  # -Wsuggest-attribute=: each attribute is its own warning
            dates = [history[family][f"{entry['flag']}={s}"]["first_documented_in"]
                     for s in spellings if f"{entry['flag']}={s}" in history[family]]
            since = release_since(min(dates, key=vkey), family) if dates else "4.8"
            since = VALUE_SINCE.get((family, entry["flag"]), since)
            entry["value"] = (entry["flag"] in VALUE_REQUIRED, since)
            entry["hint"] = VALUE_HINTS.get((family, entry["flag"])) or value_hint(spellings)
    return ids


def main(project):
    mapping = read(os.path.join(project, "cross_compiler_warning_map.csv"))
    gcc_list = read(os.path.join(project, "gcc_warnings.csv"))
    clang_list = read(os.path.join(project, "clang_warnings.csv"))
    gcc = {r["flag"]: r for r in gcc_list}
    msvc_list = read(os.path.join(project, "msvc_warnings.csv"))
    msvc = {r["code"]: r for r in msvc_list}
    history = {}
    for r in read(os.path.join(project, "flag_history.csv")):
        history.setdefault(r["compiler"].upper(), {})[r["flag"]] = r

    msvc_surveyed = max((msvc_since(r["introduced_in"]) for r in msvc.values() if r["introduced_in"]),
                        key=vkey)
    reg = Registry(history, gcc)
    all_ids = []

    # Per-flag IDs, and which flags belong to a concept of the same name instead.
    flags = collect_flags(gcc_list, clang_list, history)
    concepts = {row["cmake_id"]: row for row in mapping}
    own_value = {}  # (concept, family, flag) -> value info, for a concept named after the flag
    renamed = []
    for name in sorted(flags):
        if name not in concepts:
            continue
        row = concepts[name]
        for family in list(flags[name]):
            entry = flags[name][family]
            mapped = row["gcc_flags" if family == "GCC" else "clang_flags"].split()
            if entry["flag"] in mapped or (family, entry["flag"]) in SAME_AS_CONCEPT:
                own_value[(name, family, entry["flag"])] = entry["value"]
            else:  # the concept means something else on this compiler: keep the flag apart
                new = f"{family}_{name}"
                assert new not in flags and new not in concepts, new
                flags.setdefault(new, {})[family] = entry
                renamed.append(f"{new} ({entry['flag']}; {name} uses "
                               f"{' '.join(mapped) or 'nothing'} on {FAMILY_NAME[family]})")
            del flags[name][family]
        if not flags[name]:
            del flags[name]

    out = [
        "# Generated by tools/generate_registry.py - do not edit by hand.",
        "#",
        "# For each warning ID, the properties uniform_warnings_define() and uniform_warnings_register()",
        "# would set, written out so that including the module stays fast.  Each compiler entry is",
        "# \"<since>|<lang>|<enable>|<disable>|<error>|<enable with a value>\"; an entry with no disable",
        "# form is a prerequisite, added when enabling.  To add IDs or mappings, call those functions",
        "# after include(UniformWarnings) instead of editing this file.",
        "#",
        "# Sources: cross_compiler_warning_map.csv (concepts and flags), gcc_warnings.csv,",
        "# clang_warnings.csv and msvc_warnings.csv (every other warning), flag_history.csv (first",
        "# GCC or Clang release whose manual documents a flag), msvc_warnings.csv (the compiler version",
        "# Microsoft lists as introducing a warning).  GCC versions are majors (7 = the GCC 7.1 release)",
        "# except 4.8 and 4.9; Clang versions are majors.  A version equal to the oldest release",
        "# surveyed (GCC 4.8, Clang 4) means \"that release or earlier\".  MSVC codes that Microsoft's",
        f"# by-version page does not list are registered at {MSVC_UNKNOWN_SINCE} (VS 2002).",
        "",
        f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_GCC {GCC_SURVEYED})",
        f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_CLANG {CLANG_SURVEYED})",
        f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_MSVC {msvc_surveyed})",
        "",
        f"# {'#' * 98}",
        "# Concepts: equivalent warnings of GCC, Clang and MSVC under one name",
        f"# {'#' * 98}",
    ]
    category = None
    for row in mapping:
        cid = row["cmake_id"]
        if row["category"] != category:
            category = row["category"]
            out += ["", f"# {'=' * 98}", f"# {category}", f"# {'=' * 98}"]
        out.append("")
        out.append(f"# {row['id']}: {row['concept']}")
        if row["notes"]:
            out += wrap_comment("Note: " + row["notes"])
        unknown = [c for c in row["msvc_warnings"].split() if c not in msvc or not msvc[c]["introduced_in"]]
        if unknown:
            out.append(f"#   MSVC {', '.join(unknown)}: not on Microsoft's by-version page, "
                       f"so registered at {MSVC_UNKNOWN_SINCE}.")
        families, takes_value = [], ""
        for family, col in (("GCC", "gcc_flags"), ("CLANG", "clang_flags")):
            entries = []
            for flag in row[col].split():
                if flag in UMBRELLA:
                    out.append(f"#   {family}: only reported under {flag}, which is not registered "
                               f"because it controls many unrelated warnings.")
                    continue
                entries += reg.entries(cid, family, flag, own_value.get((cid, family, flag)))
            values, value_kind = reg.property_values(family, entries)
            families.append((family, values))
            takes_value = merge_takes_value(takes_value, value_kind)
        codes = []
        for code in row["msvc_warnings"].split():
            since = msvc_since(msvc[code]["introduced_in"]) if code in msvc else ""
            codes.append((since or MSVC_UNKNOWN_SINCE, code[1:]))
        codes.sort(key=lambda c: vkey(c[0]))  # stable: codes of one version keep their order
        families.append(("MSVC", msvc_values(codes)))
        reg.stats["MSVC"] += len(codes)
        out += property_lines(cid, row["category"], row["match_quality"], row["concept"], families,
                              takes_value)
        all_ids.append(cid)
    concept_count = len(all_ids)

    out += ["", "", f"# {'#' * 98}",
            "# GCC and Clang warnings, one ID each, named after the flag (shared when both have it)",
            f"# {'#' * 98}"]
    if renamed:
        out.append("#")
        out.append("# Flags whose name is a concept that means something else on that compiler:")
        out += [f"#   {r}" for r in renamed]
    shared = 0
    for name in sorted(flags):
        families = flags[name]
        first = families.get("GCC") or families["CLANG"]
        if "GCC" in families:
            description = gcc_summary(families["GCC"]["row"])
        else:
            description = clang_summary(families["CLANG"]["row"])
        hints = [f"{f['hint']}{' (' + FAMILY_NAME[fam] + ')' if len(families) > 1 else ''}"
                 for fam, f in sorted(families.items()) if f["value"]]
        if hints:
            needs = any(f["value"][0] for f in families.values() if f["value"])
            description += f" [{'value' if needs else 'optional value'}: {'; '.join(hints)}]"
        options = [NEEDS_OPTION[(fam, f["flag"])] for fam, f in sorted(families.items())
                   if (fam, f["flag"]) in NEEDS_OPTION]
        if options:
            description += f" [needs {', '.join(options)}]"
        quality = "Same flag" if len(families) == 2 else "One compiler"
        shared += len(families) == 2
        families_out, takes_value = [], ""
        for family in ("GCC", "CLANG"):
            if family in families:
                f = families[family]
                values, value_kind = reg.property_values(
                    family, reg.entries(name, family, f["flag"], f["value"]))
                families_out.append((family, values))
                takes_value = merge_takes_value(takes_value, value_kind)
        out.append("")
        out += property_lines(name, first["row"]["category"], quality, description, families_out,
                              takes_value)
        all_ids.append(name)

    out += ["", "", f"# {'#' * 98}", "# MSVC warnings, one ID each, named after the warning number",
            f"# {'#' * 98}"]
    for row in sorted(msvc_list, key=lambda r: int(r["code"][1:])):
        code = row["code"]
        description = row["message"]
        status = row["status"].lower()
        if "no longer emitted" in status:
            description += " (no longer emitted)"
        elif "error" in status:
            description += " (an error by default)"
        since = msvc_since(row["introduced_in"]) or MSVC_UNKNOWN_SINCE
        out.append("")
        out += property_lines(code, row["category"], "One compiler", shorten(description),
                              [("MSVC", msvc_values([(since, code[1:])]))])
        all_ids.append(code)
        reg.stats["MSVC"] += 1

    assert len(all_ids) == len(set(all_ids)), "duplicate IDs"
    out += ["", "", "# Every ID, in the order uniform_warnings_list() gives them.",
            "set_property(GLOBAL APPEND PROPERTY UNIFORM_WARNINGS_IDS"]
    for i in range(0, len(all_ids), 6):
        out.append("  " + " ".join(all_ids[i:i + 6]))
    out[-1] += ")"
    # The IDs that are not concepts, for uniform_warnings_list(... CONCEPTS).  One list rather
    # than a property per ID: only that option needs it.
    out += ["", "# The IDs of single compiler warnings (every ID after the concepts).",
            "set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_COMPILER_WARNING_IDS"]
    single = all_ids[concept_count:]
    for i in range(0, len(single), 6):
        out.append("  " + " ".join(single[i:i + 6]))
    out[-1] += ")"

    target = os.path.join(project, "cmake", "UniformWarningsRegistry.cmake")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"wrote {target}: {len(all_ids)} IDs ({len(mapping)} concepts, {len(flags)} GCC/Clang flags "
          f"of which {shared} shared, {len(msvc_list)} MSVC warnings); registered flags GCC "
          f"{reg.stats['GCC']}, Clang {reg.stats['CLANG']}, MSVC codes {reg.stats['MSVC']}")
    for r in renamed:
        print("renamed:", r)
    for p in reg.problems:
        print("PROBLEM:", p)
    return 1 if reg.problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
