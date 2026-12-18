"""Find the first GCC / Clang release whose documentation lists each warning flag.

usage:
  python -I survey_history.py download <cache_dir>
  python -I survey_history.py parse <cache_dir> <gcc_warnings.csv> <clang_warnings.csv> <out_csv>

`download` fetches the release manuals into <cache_dir> (one file per page, skipped
if already present).  `parse` reads them and writes, for every flag in the two CSVs,
the earliest surveyed release that documents it and, for GCC, the language
restriction ("C", "CXX" or "all") noted in each release's option title.

What "documented" means:
  GCC   - the flag appears as an option entry (<dt>) or option-index anchor in the
          Warning-Options or C++-Dialect-Options page of that release's manual.
  Clang - the flag has its own section in that release's DiagnosticsReference.html
          and the section does not say the flag "has no effect in Clang".
Documentation can lag the implementation, so the result is a conservative upper
bound on when a flag became available.  A flag already present in the oldest
surveyed release is reported as that release ("or earlier").
"""
import csv
import gzip
import html
import os
import re
import sys
import urllib.error
import urllib.request

GCC_RELEASES = ["4.8.0", "4.9.0", "5.1.0", "6.1.0", "7.1.0", "8.1.0", "9.1.0", "10.1.0",
                "11.1.0", "12.1.0", "13.1.0", "14.1.0", "15.1.0", "16.1.0"]
GCC_PAGES = {"warn": "Warning-Options.html", "cxx": "C_002b_002b-Dialect-Options.html",
             "analyzer": "Static-Analyzer-Options.html"}  # the analyzer page exists from GCC 10
GCC_URL = "https://gcc.gnu.org/onlinedocs/gcc-{v}/gcc/{page}"

CLANG_MAJORS = list(range(4, 24))
CLANG_URL = "https://releases.llvm.org/{v}/tools/clang/docs/DiagnosticsReference.html"

# Trunk versions that were surveyed for the main CSVs (gcc_warnings.csv, clang_warnings.csv).
GCC_TRUNK = "17.0"
CLANG_TRUNK = "24.0"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (doc-fetch)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return gunzip(r.read())


def gunzip(data):
    # Some release servers send gzip bodies without a Content-Encoding header.
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def read_doc(path):
    return gunzip(open(path, "rb").read()).decode("utf-8", errors="replace")


def download(cache):
    os.makedirs(cache, exist_ok=True)
    for v in GCC_RELEASES:
        for key, page in GCC_PAGES.items():
            name = os.path.join(cache, f"gcc-{v}-{key}.html")
            if os.path.exists(name):
                continue
            try:
                data = fetch(GCC_URL.format(v=v, page=page))
                open(name, "wb").write(data)
                print(f"OK   gcc {v} {key} {len(data)}")
            except Exception as e:  # noqa: BLE001 - report and continue
                print(f"FAIL gcc {v} {key} {e}")
    for major in CLANG_MAJORS:
        if any(f.startswith(f"clang-{major}.") for f in os.listdir(cache)):
            continue
        for minor, patch in [(0, 0), (0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8)]:
            v = f"{major}.{minor}.{patch}"
            try:
                data = fetch(CLANG_URL.format(v=v))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    continue
                print(f"FAIL clang {v} {e}")
                break
            except Exception as e:  # noqa: BLE001
                print(f"FAIL clang {v} {e}")
                break
            open(os.path.join(cache, f"clang-{v}.html"), "wb").write(data)
            print(f"OK   clang {v} {len(data)}")
            break
        else:
            print(f"MISS clang {major}: no release docs found")


def vkey(v):
    return tuple(int(x) for x in v.split("."))


def short(v):
    parts = v.split(".")
    return ".".join(parts[:2])


FLAG_RE = re.compile(r"-W[A-Za-z0-9#+_=,|\[\]-]+")


def gcc_flags(text):
    """Option names a GCC manual page documents (positive spelling, with =arg kept)."""
    found = set()
    # Option-index anchors: index-Wshadow_003dlocal, index-Wno-unused-1, ...
    for m in re.finditer(r'(?:name|id)="index-(W[^"]+)"', text):
        a = m.group(1)
        a = re.sub(r"_([0-9a-f]{4})", lambda x: chr(int(x.group(1), 16)), a)
        a = re.sub(r"-\d+$", "", a)
        found.add("-" + a)
    # Option entries: <dt>...<code>-Wfoo</code>...  (manuals before GCC 7 do not close <dt>)
    for dt in re.finditer(r"<dt\b[^>]*>(.*?)(?=<dt\b|<dd\b|</dt>|</dl>)", text, re.S | re.I):
        plain = html.unescape(re.sub(r"<[^>]+>", "", dt.group(1)))
        for f in FLAG_RE.findall(plain):
            found.add(f.rstrip(",|"))
    out = set()
    for f in found:
        if f.startswith("-Wno-"):
            f = "-W" + f[5:]
        out.add(f)
        if "=" in f:
            base, arg = f.split("=", 1)
            out.add(base + "=")  # "-Wfoo=" : the flag takes an argument
            if re.fullmatch(r"[a-z][a-z-]*", arg):
                out.add(f)  # keyword forms such as -Wshadow=local
    return out


PLACEHOLDER_ARGS = {"n", "level", "type", "value", "byte-size", "kind", "attribute-name"}


def note_lang(note):
    """'C', 'CXX' or 'all' from a manual language note such as 'C and Objective-C only'."""
    tokens = re.findall(r"Objective-C\+\+|Objective-C|C\+\+|C(?![A-Za-z+])", note)
    has_c, has_cxx = "C" in tokens, "C++" in tokens
    if has_cxx and not has_c:
        return "CXX"
    if has_c and not has_cxx:
        return "C"
    return "all"


def gcc_title_langs(text):
    """{flag: 'C'|'CXX'|'all'} from the language note in each option's <dt> title.

    A few entries give it in their own text instead ("This warning is specific to C").
    """
    langs = {}
    for dt in re.finditer(r"<dt\b[^>]*>(.*?)(?=<dt\b|<dd\b|</dt>|</dl>)", text, re.S | re.I):
        title = html.unescape(re.sub(r"<[^>]+>", "", dt.group(1)))
        m = re.search(r"\(([^()]*only)\)", title)
        lang = note_lang(m.group(1)) if m else "all"
        dd = None if m else re.compile(r"<dd\b", re.I).search(text, dt.end())
        if dd:  # the description, which several <dt> may share
            end = re.compile(r"<dt\b|</dl>", re.I).search(text, dd.end())
            body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text[dd.end():end.start() if end else None]))
            bm = re.search(r"\bspecific to (C\+\+|C)(?![\w+])", body)
            if bm:
                lang = note_lang(bm.group(1))
        for f in FLAG_RE.findall(title):
            f = f.rstrip(",|")
            if f.startswith("-Wno-"):
                f = "-W" + f[5:]
            for key in {f, f.split("=", 1)[0]}:
                langs.setdefault(key, lang)
    return langs


def gcc_lang(flag, langs):
    if flag in langs:
        return langs[flag]
    return langs.get(flag.split("=", 1)[0])


def gcc_has(flag, docs):
    if flag in docs:
        return True
    if "=" not in flag:
        return flag in docs or (flag + "=") in docs
    base, arg = flag.split("=", 1)
    if arg in PLACEHOLDER_ARGS or arg.startswith("["):
        # Only a manual that shows the "=": -Warray-bounds is older than -Warray-bounds=n.
        return (base + "=") in docs
    if arg.isdigit():
        return (base + "=") in docs  # -Wformat=2: the flag takes a numeric level
    return False  # keyword forms (-Wshadow=local, -Wsuggest-attribute=cold) must be listed as such


def clang_sections(text):
    """{flag: section_text} for one DiagnosticsReference page."""
    secs = {}
    heads = list(re.finditer(r"<h3[^>]*>(.*?)</h3>", text, re.S | re.I))
    for i, h in enumerate(heads):
        title = html.unescape(re.sub(r"<a class=\"headerlink\".*?</a>", "", h.group(1), flags=re.S))
        title = re.sub(r"<[^>]+>", "", title).replace("¶", "").strip()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = html.unescape(re.sub(r"<[^>]+>", " ", text[h.end():end]))
        if title.startswith("-W"):
            secs[title] = body
    return secs


def clang_has(flag, secs):
    body = secs.get(flag)
    if body is None:
        return False
    return "has no effect in Clang" not in re.sub(r"\s+", " ", body)


def parse(cache, gcc_csv, clang_csv, out_csv):
    files = os.listdir(cache)
    gcc_versions = sorted({f.split("-")[1] for f in files if f.startswith("gcc-")}, key=vkey)
    clang_versions = sorted({f[len("clang-"):-len(".html")] for f in files if f.startswith("clang-")}, key=vkey)

    gcc_docs, gcc_langs = {}, {}
    for v in gcc_versions:
        s, langs = set(), {}
        for key in GCC_PAGES:
            p = os.path.join(cache, f"gcc-{v}-{key}.html")
            if os.path.exists(p):
                text = read_doc(p)
                s |= gcc_flags(text)
                for k, lang in gcc_title_langs(text).items():
                    langs.setdefault(k, lang)
        gcc_docs[v] = s
        gcc_langs[v] = langs
    clang_docs = {v: clang_sections(read_doc(os.path.join(cache, f"clang-{v}.html"))) for v in clang_versions}

    rows = []

    def summarise(compiler, flag, versions, has, trunk, lang_of=None):
        present = [v for v in versions if has(v)]
        changes = []
        if lang_of:
            for v in present:
                lang = lang_of(v) or "all"
                if not changes or changes[-1][1] != lang:
                    changes.append((short(v), lang))
        first = short(present[0]) if present else trunk
        gaps = []
        if present:
            seen = False
            for v in versions:
                if v == present[0]:
                    seen = True
                if seen and not has(v):
                    gaps.append(short(v))
        oldest = bool(present) and present[0] == versions[0]
        note = []
        if oldest:
            note.append(f"present in the oldest surveyed release ({short(versions[0])}); may be older")
        if not present:
            note.append("not in any surveyed release manual; only in trunk docs")
        if gaps:
            note.append("missing from later release docs: " + " ".join(gaps))
        rows.append({"compiler": compiler, "flag": flag, "first_documented_in": first,
                     "or_earlier": "yes" if oldest else "",
                     "releases_documenting": " ".join(short(v) for v in present),
                     "language_by_release": " ".join(f"{v}:{lang}" for v, lang in changes),
                     "notes": "; ".join(note)})

    for r in csv.DictReader(open(gcc_csv, encoding="utf-8-sig")):
        flag = r["flag"]
        summarise("GCC", flag, gcc_versions, lambda v, f=flag: gcc_has(f, gcc_docs[v]), GCC_TRUNK,
                  lambda v, f=flag: gcc_lang(f, gcc_langs[v]))
    for r in csv.DictReader(open(clang_csv, encoding="utf-8-sig")):
        flag = r["flag"]
        summarise("Clang", flag, clang_versions, lambda v, f=flag: clang_has(f, clang_docs[v]), CLANG_TRUNK)

    with open(out_csv, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"GCC releases: {' '.join(gcc_versions)}")
    print(f"Clang releases: {' '.join(clang_versions)}")
    print(f"wrote {len(rows)} rows to {out_csv}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "download":
        download(sys.argv[2])
    elif len(sys.argv) == 6 and sys.argv[1] == "parse":
        parse(*sys.argv[2:])
    else:
        sys.exit(__doc__)
