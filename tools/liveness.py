#!/usr/bin/env python3
"""liveness.py: is each product in a frozen sample still alive on a given date?

Teaches: how prediction F27 (Table A6) is scored. A sample of agent-built products is frozen first
(a CSV with name and url, tools/freeze_sample.py), and the same test is applied to every product at every
scoring date, so nobody chooses after the fact which products count. F27 counts a product as retired when
it is "unreachable or not updated for 12 months", and this script follows those words and nothing else:
  - unreachable: the address answers 404, 410 or 451, or no server answers at all after the retries;
  - not updated for 12 months: for a GitHub repository, no push since the same day a calendar year before as_of
    (the default 365 means F27's 12 calendar months; another --max-days counts days).
    Being archived is not in F27's words: it is written in its own column and does not retire a product.
An answer that says nothing about the product (403, 429, 5xx, GitHub's rate limit after the waits) is
"unknown": it is listed for the hand check, never counted as retired by the script.
A page that answers 200 is not always the product (kits/f27-protocol.md, "Retired on 31 December 2028"):
  - the address follows its redirects, and the final address is written down (column final_url);
  - a page that a hosting platform shows for a deleted project (Vercel's DEPLOYMENT_NOT_FOUND, GitHub Pages'
    "There isn't a GitHub Pages site here", Heroku's "no such app" and the like) or a parked domain offered for
    sale is unreachable: the product is not there, whatever the status code;
  - a redirect to the home page of a hosting platform or builder (lovable.dev, vercel.com, netlify.com and the like)
    is unreachable too; a redirect to any other domain is "unknown", and the hand check decides whether the new
    address is the same product.
For an address outside GitHub the script writes the page's title and the SHA-256 of its visible text (digits left
out, whitespace made single) and of its list of scripts and stylesheets (a new build of a single-page app changes
it), so a later run or a Wayback snapshot can be compared with the baseline. A bot check page (Cloudflare's "Just a
moment...") is "unknown". Addresses with characters outside ASCII are sent in IDNA and percent-encoding.
GitHub, as of the scoring date: when the repository was pushed after as_of (the script runs after the date), the
latest commit up to as_of is read from the commits list (column last_commit_as_of) and decides.
Confirming: --recheck <earlier output> checks again only the rows that were not alive in that run and keeps the
others; a row is unreachable only if it was unreachable in every pass (the protocol asks for three passes: on the
scoring date, at least four hours later, and seven days later).
GitHub's public API allows 60 calls an hour from one address without a key. The script reads an optional
token from the environment (GITHUB_TOKEN, 5,000 calls an hour), and without one it waits for the reset the
API names and goes on, so 100 repositories take under two hours; it says so on the screen while it waits.
Dates: the column checked is the day the script ran; as_of is the scoring date. A push after as_of is
marked "updated after the date" and goes to the hand check against a Wayback Machine snapshot of as_of.
Limits: an answering page is not a used product, and for an address outside GitHub the script cannot see
when the product was last updated: the Wayback Machine snapshots named as F27's fallback source show it.
Treat the result as the first filter of a hand check, and keep the output files: the series of dated CSVs
is the evidence.
Usage:
  python3 tools/liveness.py sample.csv --out liveness-2027-10-09.csv [--as-of 2027-10-09] [--max-days 365]
  GITHUB_TOKEN=... python3 tools/liveness.py f27-sample.csv --out liveness-2028-12-31.csv --as-of 2028-12-31
sample.csv columns: name,url (more columns are kept as they are).
Licence: MIT
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.error
import urllib.request

AGENT = "delegation-horizon-liveness/1.2 (research; +https://github.com/vadimchernets/delegation-horizon)"
MAX_DAYS = 365      # F27: retired when "unreachable or not updated for 12 months"; 365 means 12 calendar months
GONE = {404, 410, 451}          # unreachable: the address says the product is not there
RETRIES = 3                     # tries after the first for 403, 429, 5xx and network failures
MAX_WAIT = 3900                 # longest single wait for GitHub's rate limit to reset, in seconds

# Pages a hosting platform serves when the project is gone, and pages of parked domains (lower case).
GONE_PAGES = (
    "deployment_not_found", "the deployment could not be found on vercel", "deployment has been disabled",
    "there isn't a github pages site here", "heroku | no such app", "herokucdn.com/error-pages/no-such-app",
    "not found - request id:", "site not found · github pages", "this site can’t be found on netlify",
    "project not found | lovable", "this project has been deleted", "repl not found", "this repl is not available",
    "the requested service has been suspended", "this service has been suspended", "x-render-routing: no-server",
    "app not found | railway", "there is no app configured at that hostname",
    "page not found | bolt", "this deployment is no longer available", "error 1001 dns resolution error",
)
PARKED = (
    "this domain is for sale", "this domain may be for sale", "buy this domain", "domain is parked",
    "the domain name is for sale", "sedoparking.com", "parkingcrew.net", "bodis.com/parking", "afternic.com/forsale",
    "hugedomains.com", "dan.com/buy-domain", "domain has expired", "this domain has expired",
)
# Hosts whose subdomains belong to different owners: the registrable unit is one label below them.
SHARED = (
    "github.io", "gitlab.io", "lovable.app", "vercel.app", "netlify.app", "onrender.com", "replit.app", "repl.co",
    "replit.dev", "pages.dev", "workers.dev", "web.app", "firebaseapp.com", "streamlit.app", "herokuapp.com",
    "fly.dev", "surge.sh", "glitch.me", "bolt.host", "base44.app", "hf.space", "carrd.co", "framer.website",
    "framer.app", "webflow.io", "wixsite.com", "azurewebsites.net", "up.railway.app", "deno.dev", "val.run",
    "manus.space", "v0.app", "vusercontent.net", "blogspot.com", "substack.com", "notion.site", "itch.io",
    "neocities.org", "emergent.host", "softr.app", "glide.page", "bubbleapps.io",
)
# Home pages a deleted project is sent to by its platform or builder.
PLATFORMS = (
    "lovable.dev", "lovable.app", "vercel.com", "vercel.app", "netlify.com", "netlify.app", "render.com",
    "onrender.com", "replit.com", "replit.app", "heroku.com", "railway.app", "railway.com", "bolt.new", "v0.dev",
    "v0.app", "base44.com", "pages.dev", "cloudflare.com", "fly.io", "firebase.google.com",
    "streamlit.io", "hostinger.com", "godaddy.com", "namecheap.com", "squarespace.com", "wix.com", "itch.io",
    "neocities.org",
)
# Pages that stand between the script and the product (a bot check): they say nothing about the product.
CHALLENGE = ("<title>just a moment...</title>", "cf-browser-verification", "challenges.cloudflare.com",
             "checking if the site connection is secure", "attention required! | cloudflare")


def pause(seconds):
    time.sleep(seconds)


def github_repo(url):
    """owner/repo when the address is a GitHub repository, written in any of the usual ways; else None."""
    url = url.strip()
    parts = urllib.parse.urlsplit(url if "://" in url else "https://" + url)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if host != "github.com":
        return None
    segs = [s for s in parts.path.split("/") if s][:2]
    if len(segs) < 2:
        return None
    owner, repo = segs
    if repo.lower().endswith(".git"):
        repo = repo[:-4]
    return f"{owner}/{repo}"


def to_uri(url):
    """An address as a request can carry it: the host in IDNA (punycode), other non-ASCII characters percent-encoded."""
    parts = urllib.parse.urlsplit(url)
    try:
        host = (parts.hostname or "").encode("idna").decode("ascii")
    except UnicodeError:
        host = parts.hostname or ""
    netloc = host + (f":{parts.port}" if parts.port else "")
    if parts.username:
        netloc = parts.username + (":" + parts.password if parts.password else "") + "@" + netloc
    keep = "/%:@!$&'()*+,;=-._~?#[]"
    return urllib.parse.urlunsplit((parts.scheme, netloc, urllib.parse.quote(parts.path, safe=keep),
                                    urllib.parse.quote(parts.query, safe=keep), urllib.parse.quote(parts.fragment, safe=keep)))


def fetch(url, timeout, headers=None):
    """Return (status code, body bytes, response headers, final address after redirects); network errors and bad
    addresses become status 0. The body of an error page is kept too: a platform's "not found" page names itself."""
    try:
        req = urllib.request.Request(to_uri(url), headers={"User-Agent": AGENT, **(headers or {})})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(200000), dict(resp.headers), resp.geturl()
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read(200000)
        except Exception:   # noqa: BLE001 - an unreadable error body says nothing more
            body = b""
        return exc.code, body, dict(exc.headers or {}), exc.geturl() or url
    except (urllib.error.URLError, OSError, ValueError):
        return 0, b"", {}, url


def wait_for(status, headers, attempt, now=None):
    """Seconds to wait before the next try, from GitHub's rate-limit headers when it gives them."""
    low = {k.lower(): v for k, v in (headers or {}).items()}
    if low.get("retry-after", "").strip().isdigit():
        return min(int(low["retry-after"]), MAX_WAIT)
    if status in (403, 429) and low.get("x-ratelimit-remaining") == "0" and low.get("x-ratelimit-reset", "").isdigit():
        now = time.time() if now is None else now
        return max(1, min(int(low["x-ratelimit-reset"]) - int(now) + 1, MAX_WAIT))
    return 5 * 2 ** attempt


def get(url, timeout, headers=None, retries=RETRIES, final=False):
    """fetch with retries for answers that say nothing about the product; with final=True also the final address."""
    for attempt in range(retries + 1):
        res = fetch(url, timeout, headers) if headers else fetch(url, timeout)
        status, body = res[0], res[1]
        hdrs = res[2] if len(res) > 2 else {}
        last = res[3] if len(res) > 3 else url
        if status == 200 or (200 <= status < 400) or status in GONE or attempt == retries:
            return (status, body, last) if final else (status, body)
        seconds = wait_for(status, hdrs, attempt)
        if status in (403, 429):
            print(f"  {url}: answer {status} (rate limit or refusal); waiting {seconds} s, try {attempt + 2} of "
                  f"{retries + 1}" + ("" if os.environ.get("GITHUB_TOKEN") else "; set GITHUB_TOKEN to go faster"),
                  file=sys.stderr)
        pause(seconds)
    return (status, body, last) if final else (status, body)


def host_of(url):
    parts = urllib.parse.urlsplit(url if "://" in url else "https://" + url)
    host = (parts.hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def registrable(host):
    """The unit one owner holds: example.com, example.co.uk, or name.lovable.app on a shared host."""
    labels = host.split(".")
    for shared in SHARED:
        if host == shared or host.endswith("." + shared):
            return ".".join(labels[-(len(shared.split(".")) + 1):])
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in ("co", "com", "org", "net", "ac", "gov", "edu"):
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def visible_text(body):
    """The page's title and visible text: scripts, styles and tags out, entities read, digits out, one space."""
    text = body.decode("utf-8", "replace")
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
    title = " ".join(html.unescape(m.group(1)).split()) if m else ""
    text = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", text, flags=re.I | re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return title, " ".join(re.sub(r"\d+", "", text).split())


def assets(body):
    """SHA-256 of the sorted list of script and stylesheet addresses: a new build of a page whose text is drawn by
    JavaScript (a single-page app) changes them even when its HTML text does not."""
    text = body.decode("utf-8", "replace")
    found = sorted(set(re.findall(r"<script[^>]+src=[\"']([^\"']+)", text, re.I) +
                       re.findall(r"<link[^>]+href=[\"']([^\"']+\.css[^\"']*)", text, re.I)))
    return hashlib.sha256("\n".join(found).encode("utf-8")).hexdigest() if found else ""


def page_says_gone(body):
    low = body.decode("utf-8", "replace").lower()
    for sign in GONE_PAGES:
        if sign in low:
            return f"platform page for a deleted project ({sign})"
    for sign in PARKED:
        if sign in low:
            return f"parked domain or domain for sale ({sign})"
    return ""


def redirect_verdict(url, final):
    """'' when the final address is the product's own domain; else a verdict and a note."""
    a, b = host_of(url), host_of(final)
    if not b or registrable(a) == registrable(b):
        return "", ""
    if b in PLATFORMS:
        return "no", f"redirected to the platform's own site {final}: project gone"
    return "unknown", f"redirected to another domain {final}: hand check, same product or not"


def verdict(status):
    if 200 <= status < 400:
        return "yes"
    if status in GONE or status == 0:
        return "no"
    return "unknown"


def last_commit_until(repo, as_of, timeout, headers, retries):
    """Date (YYYY-MM-DD) of the latest commit of the default branch up to the end of as_of, or ''."""
    url = f"https://api.github.com/repos/{repo}/commits?until={as_of.isoformat()}T23:59:59Z&per_page=1"
    status, body = get(url, timeout, headers, retries)
    if status != 200:
        return ""
    try:
        data = json.loads(body.decode("utf-8") or "[]")
        return (data[0]["commit"]["committer"]["date"] or "")[:10] if isinstance(data, list) and data else ""
    except (ValueError, KeyError, TypeError, IndexError):
        return ""


def updated_in_window(last, as_of, max_days):
    """12 months are calendar months: updated on or after the same day a year before as_of (2027-12-31 for the verdict
    of 2028-12-31, a leap year); any other --max-days counts days."""
    if max_days == MAX_DAYS:
        try:
            start = as_of.replace(year=as_of.year - 1)
        except ValueError:          # 29 February
            start = as_of.replace(year=as_of.year - 1, day=28)
        return start <= last <= as_of
    return 0 <= (as_of - last).days <= max_days


def check(url, as_of, max_days, timeout, retries=RETRIES):
    """Return a dict with status, last_push and archived (GitHub only), alive (yes, no, unknown) and note."""
    repo = github_repo(url)
    if repo:
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        headers = {"Authorization": f"Bearer {token}"} if token else None
        status, body = get(f"https://api.github.com/repos/{repo}", timeout, headers, retries)
        out = {"status": status, "last_push": "", "last_commit_as_of": "", "archived": "", "alive": verdict(status),
               "note": "", "final_url": "", "title": "", "text_sha256": "", "assets_sha256": ""}
        if status == 200:
            data = json.loads(body.decode("utf-8") or "{}")
            out["last_push"] = (data.get("pushed_at") or "")[:10]
            out["archived"] = "yes" if data.get("archived") else "no"
            if not out["last_push"]:
                out.update(alive="unknown", note="no push date")
            else:
                age = (as_of - dt.date.fromisoformat(out["last_push"])).days
                if age < 0:
                    last = last_commit_until(repo, as_of, timeout, headers, retries)
                    if last:
                        out["last_commit_as_of"] = last
                        out["alive"] = "yes" if updated_in_window(dt.date.fromisoformat(last), as_of, max_days) else "no"
                        out["note"] = "updated after the date; decided by the latest commit up to as_of"
                    else:
                        out.update(alive="unknown", note="updated after the date: hand check of a snapshot of as_of")
                else:
                    out["alive"] = "yes" if updated_in_window(dt.date.fromisoformat(out["last_push"]), as_of, max_days) else "no"
        elif out["alive"] == "unknown":
            out["note"] = "no usable answer from GitHub: hand check"
        return out
    status, body, final = get(url, timeout, None, retries, final=True)
    alive = verdict(status)
    out = {"status": status, "last_push": "", "last_commit_as_of": "", "archived": "", "alive": alive, "note": "",
           "final_url": final, "title": "", "text_sha256": "", "assets_sha256": ""}
    if body:
        out["assets_sha256"] = assets(body)
        title, text = visible_text(body)
        out["title"] = title[:200]
        out["text_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest() if text else ""
    gone = page_says_gone(body) if body else ""
    redirect, why = redirect_verdict(url, final) if alive == "yes" else ("", "")
    challenge = body and any(c in body.decode("utf-8", "replace").lower() for c in CHALLENGE)
    if challenge and not gone:
        out.update(alive="unknown", note="a bot check stood before the page: hand check")
    elif gone:
        out.update(alive="no", note=gone + ": hand check confirms")
    elif redirect:
        out.update(alive=redirect, note=why)
    elif alive != "no":
        out["note"] = "hand check: update within 12 months, Wayback Machine"
    return out


def main():
    ap = argparse.ArgumentParser(description="Check a frozen sample of products for liveness (F27's rule).")
    ap.add_argument("sample", help="CSV with at least the columns name,url")
    ap.add_argument("--out", required=True, help="CSV to write (one row per product, dated)")
    ap.add_argument("--as-of", default=dt.date.today().isoformat(), help="the scoring date (default today)")
    ap.add_argument("--max-days", type=int, default=MAX_DAYS,
                    help="a GitHub repo must be pushed within this many days (default 365: F27's 12 months)")
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--retries", type=int, default=RETRIES, help="tries after the first for 403, 429, 5xx (3)")
    ap.add_argument("--recheck", help="an earlier output of this script: check again only its rows not alive")
    args = ap.parse_args()
    as_of = dt.date.fromisoformat(args.as_of)
    with open(args.sample, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows or not {"name", "url"} <= set(rows[0]):
        sys.exit("the sample needs the columns name and url")
    if not os.environ.get("GITHUB_TOKEN"):
        print("No GITHUB_TOKEN: GitHub allows 60 calls an hour; the script waits for each reset.", file=sys.stderr)
    added = ["checked", "as_of", "status", "last_push", "last_commit_as_of", "archived", "alive", "note", "final_url",
             "title", "text_sha256", "assets_sha256", "passes"]
    fields = [f for f in rows[0] if f not in added] + added
    earlier = {}
    if args.recheck:
        with open(args.recheck, newline="", encoding="utf-8") as fh:
            earlier = {r["url"]: r for r in csv.DictReader(fh)}
    count = {"yes": 0, "no": 0, "unknown": 0}
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            before = earlier.get(row["url"])
            if before and before.get("alive") == "yes":
                out = before          # alive in an earlier pass: alive
            else:
                result = check(row["url"], as_of, args.max_days, args.timeout, args.retries)
                passes = int(before.get("passes") or 1) + 1 if before else 1
                out = {**row, "checked": dt.date.today().isoformat(), "as_of": as_of.isoformat(), **result,
                       "passes": passes}
            count[out["alive"]] += 1
            w.writerow(out)
    known = count["yes"] + count["no"]
    share = f"{100 * count['no'] / known:.1f}%" if known else "n/a"
    n = len(rows)
    print(f"{count['yes']} of {n} alive, {count['no']} retired ({share} of the {known} decided), "
          f"{count['unknown']} unknown (hand check) as of {as_of.isoformat()}; written to {args.out}")
    print(f"share of the whole sample: {count['no']}/{n} retired = {100 * count['no'] / n:.1f}%; with every unknown "
          f"counted retired {count['no'] + count['unknown']}/{n} = {100 * (count['no'] + count['unknown']) / n:.1f}% "
          "(before the hand check)")


if __name__ == "__main__":
    main()
