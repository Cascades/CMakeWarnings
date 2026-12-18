"""Download documentation pages.

usage: python -I download.py <dest_dir> (<name> <url> | @<list_file>)...

A list file has one "<name> <url>" pair per line; lines starting with # are ignored.
"""
import gzip
import os
import sys
import urllib.request

if len(sys.argv) < 3:
    sys.exit(__doc__)
dest = sys.argv[1]
pairs = []
args = sys.argv[2:]
while args:
    a = args.pop(0)
    if a.startswith("@"):
        for line in open(a[1:], encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                pairs.append(tuple(line.split()[:2]))
    else:
        pairs.append((a, args.pop(0)))
os.makedirs(dest, exist_ok=True)
for name, url in pairs:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (doc-fetch)"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        if data[:2] == b"\x1f\x8b":  # some servers send gzip bodies without saying so
            data = gzip.decompress(data)
        with open(os.path.join(dest, name), "wb") as f:
            f.write(data)
        print(f"OK   {name:35s} {len(data):>9d} bytes")
    except Exception as e:  # noqa: BLE001 - report and continue
        print(f"FAIL {name:35s} {e}")
