#!/usr/bin/env python3
"""Strata 2 and 3 of F27: the public dates of each product address, from two sources nobody in this study
controls.
  1. Wayback Machine CDX (web.archive.org/cdx/search/cdx): the first capture of the address itself, as the frozen
     file writes it (host and path; scheme, www and trailing slash do not count).
  2. RDAP (rdap.org, which forwards to the registry): the registration date of the address's own domain. Not asked
     for an address on a shared host (a subdomain of lovable.app, vercel.app, github.io and the like, or a page of
     github.com, apps.apple.com, play.google.com): there the domain says nothing about the product, and only the
     first capture of the address itself counts.
build_candidates.py reads the result: in stratum 3 a product is kept only if one of the two dates is 2026-09-01 or
later (an address with neither has no public trace before the window and is kept); in stratum 2 an earlier capture
is only noted in `evidence`. Writes address_dates.jsonl, one line per address."""
import json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from freeze_sample import normal_url  # noqa: E402

SHARED = ("lovable.app", "vercel.app", "github.io", "pages.dev", "netlify.app", "onrender.com", "web.app",
          "firebaseapp.com", "replit.app", "repl.co", "bolt.host", "base44.app", "streamlit.app", "herokuapp.com",
          "fly.dev", "railway.app", "surge.sh", "glitch.me", "wixsite.com", "framer.website", "framer.app",
          "webflow.io", "carrd.co", "notion.site", "itch.io", "workers.dev", "azurewebsites.net", "manus.space",
          "emergent.host", "v0.app", "lovableproject.com", "github.com", "apps.apple.com", "play.google.com",
          "gitlab.io", "codeberg.page", "huggingface.co", "hf.space", "deno.dev", "val.run", "glide.page",
          "softr.app", "bubbleapps.io", "neocities.org", "blogspot.com", "substack.com", "medium.com",
          "chromewebstore.google.com", "chrome.google.com", "addons.mozilla.org", "marketplace.visualstudio.com")
TWO_PART = ("co.uk", "org.uk", "ac.uk", "com.au", "net.au", "org.au", "co.nz", "co.jp", "co.kr", "co.in", "ind.in",
            "com.br", "com.mx", "com.ar", "com.tr", "com.cn", "co.za", "com.sg", "com.hk", "co.il", "com.ua")
UA = {"User-Agent": "f27-collector (research sample; one request at a time)"}
START = "2026-09-01"


def get(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, ""
            if e.code not in (429, 500, 502, 503, 504):
                return e.code, ""
        except Exception:
            pass
        time.sleep(5 * (i + 1))
    return None, ""


REFERRAL = {"from", "via", "ref", "src", "s", "lang", "hl", "campaign"}   # as build_candidates.py drops them


def clean_url(url):
    parts = urllib.parse.urlsplit(url.strip())
    q = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in REFERRAL]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(q)))


def shared_host(host):
    return any(host == s or host.endswith("." + s) for s in SHARED)


def own_domain(host):
    parts = host.split(".")
    n = 3 if ".".join(parts[-2:]) in TWO_PART else 2
    return ".".join(parts[-n:])


def first_capture(addr):
    q = urllib.parse.urlencode({"url": addr, "limit": "1", "fl": "timestamp", "output": "json"})
    code, body = get("https://web.archive.org/cdx/search/cdx?" + q)
    if code != 200:
        return None, f"CDX answered {code}"
    try:
        rows = json.loads(body) if body.strip() else []
    except ValueError:
        return None, "CDX answer not JSON"
    if len(rows) < 2:
        return "", "no capture"
    t = rows[1][0]
    return f"{t[:4]}-{t[4:6]}-{t[6:8]}", "ok"


def registered(domain):
    code, body = get("https://rdap.org/domain/" + domain, tries=3)
    if code != 200:
        return None, f"RDAP answered {code}" if code else "RDAP did not answer"
    try:
        ev = json.loads(body).get("events") or []
    except ValueError:
        return None, "RDAP answer not JSON"
    for e in ev:
        if e.get("eventAction") == "registration" and e.get("eventDate"):
            return e["eventDate"][:10], "ok"
    return None, "RDAP gives no registration date"


def one(url):
    addr = normal_url(url)
    host = addr.split("/")[0].split("?")[0]
    rec = {"address": addr}
    rec["first_capture"], rec["cdx"] = first_capture(addr)
    if shared_host(host):
        rec["domain"] = None
    else:
        rec["domain"] = own_domain(host)
        rec["registered"], rec["rdap"] = registered(rec["domain"])
    return rec


def main():
    urls = []
    for f in ("s2_rows.jsonl", "s3_rows.jsonl", "s3_vcl_rows.jsonl"):
        for line in open(os.path.join(HERE, f)):
            x = json.loads(line)
            if "drop" not in x and x["url"].strip():
                urls.append(clean_url(x["url"]))
    out = os.path.join(HERE, "address_dates.jsonl")
    done = {}
    if os.path.exists(out):
        for line in open(out):
            r = json.loads(line)
            if r.get("cdx") in ("ok", "no capture"):
                done[r["address"]] = r
    todo = sorted({normal_url(u) for u in urls} - set(done))
    print(len(todo), "addresses to look up", flush=True)
    with ThreadPoolExecutor(int(os.environ.get("THREADS", "2"))) as pool:
        for rec in pool.map(one, todo):
            done[rec["address"]] = rec
            print(json.dumps(rec), flush=True)
    with open(out, "w") as fh:
        for a in sorted(done):
            fh.write(json.dumps(done[a], sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
