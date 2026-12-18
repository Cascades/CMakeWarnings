import json, sys, re, os, time, html, urllib.request
parsed, outdir, outjson = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(parsed, encoding="utf-8"))
todo = []
for c, v in d["msvc"].items():
    slug = v["url"].rsplit("/", 1)[-1]
    m = re.match(r"compiler-warning-levels?-(.*)-c\d{4}$", slug)
    sl = sorted(set(re.findall(r"\d", m.group(1)))) if m else None
    if sl is not None and sl != v["levels"]:
        todo.append((c, v["url"]))
res = {}
for c, url in todo:
    fn = os.path.join(outdir, c + ".html")
    try:
        if not os.path.exists(fn):
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (doc-fetch)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                open(fn, "wb").write(r.read())
            time.sleep(0.3)
        s = open(fn, encoding="utf-8", errors="replace").read()
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
        title = html.unescape(re.sub(r"<[^>]+>|\s+", " ", h1.group(1))).strip() if h1 else ""
        paren = re.search(r"\(([^)]*)\)", title)
        levels = sorted(set(re.findall(r"\b([1-4])\b", paren.group(1)))) if paren else []
        res[c] = dict(title=title, levels=levels)
    except Exception as e:
        res[c] = dict(error=str(e))
json.dump(res, open(outjson, "w"), indent=1)
for c, v in res.items():
    print(c, v)
