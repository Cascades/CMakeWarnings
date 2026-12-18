"""Generate cmake/UniformWarningsRegistry.cmake from the warning CSVs.

usage: python -I generate_registry.py <project_dir>

Reads, from <project_dir>:
  cross_compiler_warning_map.csv  - the abstract warnings (cmake_id) and their flags/codes
  gcc_warnings.csv                - which language each GCC flag applies to (trunk manual)
  msvc_warnings.csv               - the compiler version that introduced each MSVC warning
  flag_history.csv                - the first GCC/Clang release documenting each flag, and the
                                    language each GCC release allows it in
and writes <project_dir>/cmake/UniformWarningsRegistry.cmake.
"""
import csv
import os
import re
import sys

GCC_SURVEYED = "17"     # GCC trunk manual (17.0.0) used for gcc_warnings.csv
CLANG_SURVEYED = "24"   # Clang trunk reference (24.0.0git) used for clang_warnings.csv
MSVC_UNKNOWN_SINCE = "13.00"  # codes absent from Microsoft's by-version page predate it (VS 2002)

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
    ("GCC", "-Wdeprecated-copy-dtor"): "13",  # first documented in GCC 16.1; GCC 13.3 accepts it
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


def main(project):
    mapping = read(os.path.join(project, "cross_compiler_warning_map.csv"))
    gcc = {r["flag"]: r for r in read(os.path.join(project, "gcc_warnings.csv"))}
    msvc = {r["code"]: r for r in read(os.path.join(project, "msvc_warnings.csv"))}
    history = {}
    for r in read(os.path.join(project, "flag_history.csv")):
        history.setdefault(r["compiler"].upper(), {})[r["flag"]] = r

    msvc_surveyed = max((msvc_since(r["introduced_in"]) for r in msvc.values() if r["introduced_in"]),
                        key=lambda v: tuple(int(x) for x in v.split(".")))

    out = [
        "# Generated by tools/generate_registry.py - do not edit by hand.",
        "#",
        "# One uniform_warnings_define() per abstract warning, followed by one",
        "# uniform_warnings_register() per compiler and first version that supports it.",
        "#",
        "# Sources: cross_compiler_warning_map.csv (concepts and flags), flag_history.csv (first GCC",
        "# or Clang release whose manual documents a flag), msvc_warnings.csv (the compiler version",
        "# Microsoft lists as introducing a warning).  GCC versions are majors (7 = the GCC 7.1 release)",
        "# except 4.8 and 4.9; Clang versions are majors.  A version equal to the oldest release",
        "# surveyed (GCC 4.8, Clang 4) means \"that release or earlier\".  MSVC codes that Microsoft's",
        f"# by-version page does not list are registered at {MSVC_UNKNOWN_SINCE} (VS 2002) and marked.",
        "",
        f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_GCC {GCC_SURVEYED})",
        f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_CLANG {CLANG_SURVEYED})",
        f"set_property(GLOBAL PROPERTY UNIFORM_WARNINGS_SURVEYED_MSVC {msvc_surveyed})",
        "",
    ]
    stats = {"GCC": 0, "CLANG": 0, "MSVC": 0}
    problems = []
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
        out.append(f"uniform_warnings_define({cid}")
        out.append(f"  CATEGORY {cmake_quote(row['category'])}")
        out.append(f"  QUALITY {row['match_quality']}")
        out.append(f"  DESCRIPTION {cmake_quote(row['concept'])})")

        for family, col in (("GCC", "gcc_flags"), ("CLANG", "clang_flags")):
            groups = {}  # (since, lang, prerequisite) -> [flags]
            specials = []
            for flag in row[col].split():
                if flag in UMBRELLA:
                    out.append(f"#   {family}: only reported under {flag}, which is not registered "
                               f"because it controls many unrelated warnings.")
                    continue
                hist = lookup(history.get(family, {}), flag)
                if hist is None:
                    problems.append(f"{cid}: no history for {family} {flag}")
                    continue
                since = release_since(hist["first_documented_in"], family)
                tested = TESTED_SINCE.get((family, flag))
                if tested and vkey(tested) < vkey(since):
                    since = tested
                segments = [(since, {"C", "CXX"})]
                if family == "GCC":
                    g = lookup(gcc, flag)
                    if g is None:
                        problems.append(f"{cid}: {flag} not in gcc_warnings.csv")
                        continue
                    segments = gcc_lang_segments(since, hist, gcc_lang(g["language"]))
                for seg_since, langs in segments:
                    lang = "" if langs == {"C", "CXX"} else next(iter(langs))
                    if (family, flag) in SPECIAL:
                        specials.append((seg_since, lang, *SPECIAL[(family, flag)]))
                    else:
                        required = REQUIRES.get((family, flag), "")
                        groups.setdefault((seg_since, lang, required), []).append(flag)
            for (since, lang, required), flags in groups.items():
                lang_arg = f" LANG {lang}" if lang else ""
                requires_arg = f' REQUIRES "{required}"' if required else ""
                out.append(f"uniform_warnings_register({cid} {family} {since}{lang_arg} "
                           + " ".join(f'"{f}"' for f in flags) + requires_arg + ")")
                stats[family] += len(flags)
            for since, lang, on, off in specials:
                lang_arg = f" LANG {lang}" if lang else ""
                out.append(f'uniform_warnings_register({cid} {family} {since}{lang_arg} "{on}" OFF "{off}")')
                stats[family] += 1

        groups = {}
        for code in row["msvc_warnings"].split():
            since = msvc_since(msvc[code]["introduced_in"]) if code in msvc else ""
            groups.setdefault(since, []).append(code[1:])
        for since, codes in sorted(groups.items()):
            line = f"uniform_warnings_register({cid} MSVC {since or MSVC_UNKNOWN_SINCE} {' '.join(codes)})"
            if not since:
                line += "  # not on Microsoft's by-version page"
            out.append(line)
            stats["MSVC"] += len(codes)

    target = os.path.join(project, "cmake", "UniformWarningsRegistry.cmake")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"wrote {target}: {len(mapping)} warnings; registered flags GCC {stats['GCC']}, "
          f"Clang {stats['CLANG']}, MSVC codes {stats['MSVC']}")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
