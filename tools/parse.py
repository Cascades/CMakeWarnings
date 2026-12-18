"""Parse downloaded GCC / Clang / MSVC warning docs into JSON.

usage: python -I parse.py <download_dir> <out_json>
"""
import sys, os, re, json, html
from html.parser import HTMLParser

DL, OUT = sys.argv[1], sys.argv[2]

# --------------------------------------------------------------------------- tiny DOM
VOID = {"br", "img", "hr", "meta", "link", "input", "wbr", "col", "area", "base",
        "source", "embed", "param", "track"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.children, self.parent = tag, dict(attrs), [], parent

    def text(self):
        out = []
        for c in self.children:
            out.append(c if isinstance(c, str) else c.text())
        return "".join(out)

    def iter(self, tag=None):
        for c in self.children:
            if isinstance(c, Node):
                if tag is None or c.tag == tag:
                    yield c
                yield from c.iter(tag)

    def kids(self, tag=None):
        return [c for c in self.children if isinstance(c, Node) and (tag is None or c.tag == tag)]

    def cls(self):
        return self.attrs.get("class") or ""


class DOM(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(path):
    d = DOM()
    with open(path, encoding="utf-8", errors="replace") as f:
        d.feed(f.read())
    return d.root


def norm(s):
    return re.sub(r"\s+", " ", s.replace("¶", "")).strip()


# --------------------------------------------------------------------------- GCC
GCC_PAGES = [
    ("gcc_warning_options.html", "Warning-Options", "https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html"),
    ("gcc_cxx_dialect.html", "C++ Dialect Options", "https://gcc.gnu.org/onlinedocs/gcc/C_002b_002b-Dialect-Options.html"),
    ("gcc_analyzer.html", "Static Analyzer Options", "https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html"),
]


def gcc_group_list(root, flag_id):
    """Return the flags listed in the <pre> block of -Wall / -Wextra."""
    for a in root.iter("a"):
        if a.attrs.get("id") == flag_id:
            dt = a.parent
            while dt is not None and dt.tag != "dt":
                dt = dt.parent
            dl = dt.parent
            sib = dl.kids()
            i = sib.index(dt)
            for n in sib[i + 1:]:
                if n.tag == "dd":
                    pre = next(n.iter("pre"), None)
                    txt = pre.text() if pre else ""
                    flags = re.findall(r"(-W[\w+#=-]+)", txt)
                    return flags
    return []


def gcc_parse():
    entries = {}
    anchored = []  # options known only by an index anchor in another option's text
    wall, wextra = [], []
    for fn, page, url in GCC_PAGES:
        root = parse(os.path.join(DL, fn))
        if fn == "gcc_warning_options.html":
            wall = gcc_group_list(root, "index-Wall")
            wextra = gcc_group_list(root, "index-W")
        for dl in root.iter("dl"):
            pending = []
            for n in dl.kids():
                if n.tag == "dt":
                    pending.append(n)
                elif n.tag == "dd":
                    dts, pending = pending, []
                    paras = [norm(p.text()) for p in n.kids("p")]
                    full = norm(" ".join(t if isinstance(t, str) else (t.text() if t.tag != "dl" else "")
                                         for t in n.children))
                    desc = paras[0] if paras else full
                    notes_here = []
                    for dt in dts:
                        code = next(dt.iter("code"), None)
                        if code is None:
                            continue
                        raw = norm(code.text())
                        m = re.match(r"(-W[^\s(]+)", raw)
                        if not m:
                            continue
                        listed = m.group(1)
                        note = ""
                        nm = re.search(r"\(([^)]*)\)", raw)
                        if nm:
                            note = nm.group(1)
                        else:
                            # A few entries say so in the text instead ("This warning is
                            # specific to C", -Wreturn-mismatch).
                            bm = re.search(r"\bspecific to (C\+\+|C)(?![\w+])", full)
                            if bm:
                                note = bm.group(1) + " only"
                        anchor = ""
                        for a in dt.iter("a"):
                            if a.attrs.get("id"):
                                anchor = a.attrs["id"]
                        if anchor.startswith("index-Wno-") and not listed.startswith("-Wno-"):
                            # prefer positive anchor if present
                            for a in dt.iter("a"):
                                if a.attrs.get("id", "").startswith("index-W") and not a.attrs["id"].startswith("index-Wno-"):
                                    anchor = a.attrs["id"]
                        notes_here.append(note)
                        key = listed
                        if key in entries:
                            continue
                        entries[key] = dict(listed_as=listed, lang_note=note, description=desc, paras=paras,
                                            full=full, page=page, url=url + ("#" + anchor if anchor else ""))
                    # An option with no <dt> of its own: only an index anchor inside this
                    # description, followed by its paragraph (trunk's -Wcast-align=strict).
                    kids = n.kids()
                    for i, a in enumerate(kids):
                        aid = a.attrs.get("id", "")
                        if (a.tag != "a" or "index-entry-id" not in a.cls()
                                or not aid.startswith("index-W") or aid.startswith("index-Wno-")):
                            continue
                        name = re.sub(r"_([0-9a-f]{4})", lambda x: chr(int(x.group(1), 16)), aid[len("index-"):])
                        name = re.sub(r"-\d+$", "", name)
                        para = next((k for k in kids[i + 1:] if k.tag == "p"), None)
                        if para is not None:
                            text = norm(para.text())
                            anchored.append(("-" + name, dict(
                                listed_as="-" + name, lang_note=notes_here[0] if notes_here else "",
                                description=text, paras=[text], full=text, page=page, url=url + "#" + aid)))
    for key, entry in anchored:  # after every page, so a real <dt> entry always wins
        entries.setdefault(key, entry)
    return entries, wall, wextra


# --------------------------------------------------------------------------- Clang
def flatten_cells(tr):
    parts = []
    sev = ""
    for td in tr.kids("td"):
        inner = next((t for t in td.iter("table")), None)
        if inner is not None:
            alts = []
            for r in inner.iter("tr"):
                alts.append(norm(r.text()))
            parts.append("{" + "|".join(alts) + "}")
        else:
            t = td.text()
            for sp in td.iter("span"):
                c = sp.cls()
                if c in ("warning", "error", "remark", "note", "fatal"):
                    sev = sev or c
            parts.append(t)
    s = norm(" ".join(parts))
    s = re.sub(r"^(warning|error|remark|note|fatal):\s*", "", s)
    return sev, s


def clang_parse():
    root = parse(os.path.join(DL, "clang_diag_ref.html"))
    out = {}
    version = ""
    title = root
    for sec in root.iter("section"):
        h = next((k for k in sec.kids() if k.tag in ("h2", "h3")), None)
        if h is None:
            continue
        flag = norm("".join(c if isinstance(c, str) else ("" if "headerlink" in c.cls() else c.text())
                            for c in h.children))
        if not flag.startswith("-W") and not flag.startswith("-R"):
            continue
        info = dict(default="", noop=False, controls=[], also_controls=[], synonym="",
                    diagnostics=[], severities=[], anchor=sec.attrs.get("id", ""))
        for p in sec.kids("p"):
            t = norm(p.text())
            refs = [norm(a.text()) for a in p.iter("a")]
            if t.startswith("This diagnostic is enabled by default"):
                info["default"] = "yes"
            elif t.startswith("Some of the diagnostics controlled by this flag are enabled by default"):
                info["default"] = "some"
            elif "exists for GCC compatibility" in t:
                info["noop"] = True
            elif t.startswith("Also controls"):
                info["also_controls"] = refs
            elif t.startswith("Controls"):
                info["controls"] = refs
            elif t.startswith("Synonym for"):
                info["synonym"] = refs[0] if refs else t.replace("Synonym for", "").strip(" .")
        for wrap in sec.kids("div"):
            tbl = next(wrap.iter("table"), None)
            if tbl is None:
                continue
            body = next((k for k in tbl.kids() if k.tag == "tbody"), tbl)
            for tr in body.kids("tr"):
                sev, s = flatten_cells(tr)
                info["diagnostics"].append(s)
                info["severities"].append(sev)
        out[flag] = info
    return out


# --------------------------------------------------------------------------- MSVC
MSVC_RANGE = ["msvc_c4000_through_c4199.html", "msvc_c4200_c4399.html", "msvc_c4400_c4599.html",
              "msvc_c4600_c4799.html", "msvc_c4800_c4999.html", "msvc_c5000_c5199.html", "msvc_c5200_c5399.html"]
LEARN = "https://learn.microsoft.com/en-us/cpp/error-messages/compiler-warnings/"


def main_of(root):
    return next((n for n in root.iter("main")), root)


def msvc_parse():
    out = {}
    for fn in MSVC_RANGE:
        root = main_of(parse(os.path.join(DL, fn)))
        for tbl in root.iter("table"):
            for tr in tbl.iter("tr"):
                tds = tr.kids("td")
                if len(tds) < 2:
                    continue
                left = norm(tds[0].text())
                m = re.search(r"\b(C\d{4})\b", left)
                if not m:
                    continue
                code = m.group(1)
                paren = re.search(r"\(([^)]*)\)", left)
                ptxt = paren.group(1) if paren else ""
                href = ""
                a = next(tds[0].iter("a"), None)
                if a is not None:
                    href = a.attrs.get("href", "").split("?")[0]
                levels = sorted(set(re.findall(r"\b([1-4])\b", ptxt)))
                status = [s.strip() for s in ptxt.split(",")[1:]] if ptxt else []
                if ptxt and not levels:
                    status = [ptxt]
                out[code] = dict(code=code, label=left, levels=levels, status=status,
                                 message=norm(tds[1].text()),
                                 url=(LEARN + href) if href and not href.startswith("http") else href)
    # off by default
    root = main_of(parse(os.path.join(DL, "msvc_off_by_default.html")))
    off = set()
    stop = False
    for n in root.iter():
        if n.tag in ("h2", "h3") and "earlier versions" in norm(n.text()).lower():
            stop = True
        if stop or n.tag != "tr":
            continue
        tds = n.kids("td")
        if tds:
            m = re.search(r"\b(C\d{4})\b", tds[0].text())
            if m:
                off.add(m.group(1))
    # by version
    root = main_of(parse(os.path.join(DL, "msvc_by_version.html")))
    intro = {}
    current = None
    for n in root.iter():
        if n.tag in ("h2", "h3"):
            t = norm(n.text())
            mm = re.match(r"Warnings introduced in (.*)", t)
            current = mm.group(1) if mm else None
        elif n.tag == "tr" and current:
            tds = n.kids("td")
            if tds:
                m = re.search(r"\b(C\d{4})\b", tds[0].text())
                if m:
                    intro[m.group(1)] = current  # page is newest->oldest, keep oldest
                    if m.group(1) not in out:
                        out[m.group(1)] = dict(code=m.group(1), label=norm(tds[0].text()), levels=[], status=["listed only in by-version page"],
                                               message=norm(tds[1].text()) if len(tds) > 1 else "", url="")
    for c, v in out.items():
        v["off_by_default"] = c in off
        v["introduced"] = intro.get(c, "")
    missing_off = sorted(off - set(out))
    return out, missing_off


if __name__ == "__main__":
    gcc, wall, wextra = gcc_parse()
    clang = clang_parse()
    msvc, missing_off = msvc_parse()
    json.dump(dict(gcc=gcc, gcc_wall=wall, gcc_wextra=wextra, clang=clang, msvc=msvc), open(OUT, "w", encoding="utf-8"), indent=1)
    print("gcc entries:", len(gcc), " -Wall list:", len(wall), " -Wextra list:", len(wextra))
    print("clang flags:", len(clang), " noop:", sum(v['noop'] for v in clang.values()))
    print("msvc warnings:", len(msvc), " off-by-default:", sum(v['off_by_default'] for v in msvc.values()),
          " with intro version:", sum(bool(v['introduced']) for v in msvc.values()))
    print("off-by-default codes not in range tables:", missing_off)
