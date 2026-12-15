#!/usr/bin/env python3
"""Check that every URL answers HTTP 200 (GET, follows redirects). Usage: check_links.py URL [URL...]
YouTube watch URLs are checked through the oEmbed endpoint (must return a title and channel)."""
import re, sys, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
UA = {"User-Agent": "Mozilla/5.0 (AgnoHire dataset link check)"}
YT = re.compile(r"^https://(www\.)?youtube\.com/watch\?v=([\w-]{11})$")
def chk(u):
    try:
        m = YT.match(u)
        if m:
            o = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(u, safe="")
            d = json.load(urllib.request.urlopen(urllib.request.Request(o, headers=UA), timeout=25))
            return u, bool(d.get("title") and d.get("author_name")), (d.get("title"), d.get("author_name"))
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25)
        return u, r.status == 200, r.status
    except Exception as e:
        return u, False, str(e)[:80]
if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex:
        bad = 0
        for u, ok, info in ex.map(chk, sys.argv[1:]):
            print("OK  " if ok else "FAIL", u, info)
            bad += not ok
    sys.exit(1 if bad else 0)
