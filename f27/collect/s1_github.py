#!/usr/bin/env python3
"""Stratum 1 of F27: GitHub commit search, one query per day of the window and per trailer of F30.
Phase A (search) writes s1_search.jsonl; phase B (check) writes s1_checked.jsonl, one line per repository.
Uses the gh CLI token. Search limit 30/min, core 5000/h."""
import datetime as dt, json, os, re, subprocess, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = dt.date(2026, 10, 1), dt.date(2026, 12, 26)
QUERIES = ['"Co-Authored-By: Claude"', '"Generated with Claude Code"', '"Co-authored-by: Copilot"',
           '"Co-authored-by: Codex"', '"Co-authored-by: Cursor"', '"Co-authored-by: Gemini"']
TRAILER = [re.compile(r"^Co-Authored-By: .*(Claude|Copilot|Codex|Gemini|Cursor|Devin|Aider|Jules|Amp|OpenHands).*$", re.I | re.M),
           re.compile(r"Generated with \[?Claude Code", re.I),
           re.compile(r"^Assisted-by: .*(AI|agent).*$", re.I | re.M)]
AUTHOR = {"vadimchernets"}
NOT_PRODUCT = re.compile(r"template|starter|boilerplate|tutorial|course|homework|exercise|assignment|lesson|"
                         r"dotfiles|kata|leetcode|practice|learning|bootcamp|workshop|scaffold|skeleton|"
                         r"\btest\b|playground|sandbox|example|demo-|-demo|^demo$", re.I)
TOKEN = subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def api(path, accept="application/vnd.github+json", want_headers=False):
    import urllib.request, urllib.error
    url = path if path.startswith("http") else "https://api.github.com" + path
    for attempt in range(6):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}", "Accept": accept,
                                                   "User-Agent": "f27-collector"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.loads(r.read().decode())
                return (body, dict(r.headers)) if want_headers else body
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code == 403 and "rate limit" not in body.lower():
                print("  403 not a rate limit:", url, body[:120], file=sys.stderr, flush=True)
                return (None, {}) if want_headers else None
            if e.code in (403, 429):
                print("  ", e.code, body[:100], file=sys.stderr, flush=True)
                reset = int(e.headers.get("x-ratelimit-reset", time.time() + 60))
                ra = e.headers.get("retry-after")
                wait = max(5, reset - time.time() + 2) if e.headers.get("x-ratelimit-remaining") == "0" else (int(ra) + 1 if ra else 60 * (attempt + 1))
                print(f"  rate limit, waiting {int(wait)} s", file=sys.stderr, flush=True)
                time.sleep(min(wait, 900))
                continue
            if e.code in (404, 409, 451):
                return (None, {}) if want_headers else None
            if e.code == 422:
                return (None, {}) if want_headers else None
            time.sleep(5)
        except Exception as e:  # network
            print("  net", e, file=sys.stderr)
            time.sleep(5)
    return (None, {}) if want_headers else None


def search():
    out = os.path.join(HERE, "s1_search.jsonl")
    done = set()
    if os.path.exists(out):
        for line in open(out):
            done.add(json.loads(line)["q"])
    days = [START + dt.timedelta(days=i) for i in range((END - START).days + 1)]
    combos = [('"Co-Authored-By: Claude"', 1), ('"Co-authored-by: Copilot"', 1), ('"Co-authored-by: Codex"', 1),
              ('"Generated with Claude Code"', 2), ('"Co-authored-by: Cursor"', 1), ('"Co-authored-by: Gemini"', 1),
              ('"Co-Authored-By: Claude"', 2), ('"Co-Authored-By: Claude"', 3)]
    with open(out, "a") as fh:
        for q, page in combos:          # one pass over every day per query, so stopping early keeps the window even
            for d in days:
                full = f"{q} committer-date:{d}..{d} page={page}"
                if full in done:
                    continue
                res = api(f"/search/commits?per_page=100&page={page}&q=" + urllib.parse.quote(full.rsplit(" page=", 1)[0]))
                repos = {}
                for it in (res or {}).get("items", []):
                    r = it.get("repository") or {}
                    if r.get("full_name"):
                        repos[r["full_name"]] = bool(r.get("fork"))
                fh.write(json.dumps({"q": full, "day": str(d), "total": (res or {}).get("total_count"),
                                     "repos": repos}) + "\n")
                fh.flush()
                print(full, (res or {}).get("total_count"), len(repos), flush=True)
                time.sleep(float(os.environ.get("PACE", "8")))


def has_trailer(msg):
    return any(t.search(msg) for t in TRAILER)


def check_repo(name):
    rec = {"repo": name}
    meta = api(f"/repos/{name}")
    if not meta:
        rec["drop"] = "gone"; return rec
    rec.update(created=meta["created_at"][:10], fork=meta["fork"], template=meta.get("is_template", False),
               archived=meta.get("archived"), description=(meta.get("description") or "")[:200],
               homepage=meta.get("homepage") or "", stars=meta.get("stargazers_count"), private=meta.get("private"))
    owner = name.split("/")[0].lower()
    created = dt.date.fromisoformat(rec["created"])
    if owner in AUTHOR:
        rec["drop"] = "author"; return rec
    if meta["fork"] or meta.get("is_template"):
        rec["drop"] = "fork or template"; return rec
    if not START <= created <= END:
        rec["drop"] = "created outside window"; return rec
    if NOT_PRODUCT.search(name.split("/")[1]) or NOT_PRODUCT.search(rec["description"] or ""):
        rec["drop"] = "name or description says template/tutorial/exercise"; return rec
    first_page, h = api(f"/repos/{name}/commits?per_page=1", want_headers=True)
    if not first_page:
        rec["drop"] = "no commits"; return rec
    link = h.get("Link") or h.get("link") or ""
    m = re.search(r'[?&]page=(\d+)>; rel="last"', link)
    total = int(m.group(1)) if m else 1
    rec["commits_total"] = total
    if total < 5:
        rec["drop"] = "fewer than five commits"; return rec
    oldest = api(f"/repos/{name}/commits?per_page=1&page={total}") if total > 1 else first_page
    first = oldest[0]["commit"]["committer"]["date"]
    rec["first_commit"] = first[:10]
    since = dt.datetime.fromisoformat(first.replace("Z", "+00:00"))
    until = since + dt.timedelta(days=30)
    msgs, page = [], 1
    while page <= 5:
        cs = api(f"/repos/{name}/commits?per_page=100&page={page}&since={first}&until={until.strftime('%Y-%m-%dT%H:%M:%SZ')}")
        if not cs:
            break
        msgs += [c["commit"]["message"] for c in cs]
        if len(cs) < 100:
            break
        page += 1
    n = len(msgs); k = sum(has_trailer(x) for x in msgs)
    rec.update(month_commits=n, month_trailer=k, share=round(k / n, 3) if n else 0)
    if n < 5:
        rec["drop"] = "fewer than five commits in first month"
    elif k * 2 < n:
        rec["drop"] = "under half of first-month commits carry a trailer"
    elif not START <= dt.date.fromisoformat(rec["first_commit"]) <= END:
        rec["drop"] = "first commit outside window"
    return rec


def check(limit):
    seen = {}
    for line in open(os.path.join(HERE, "s1_search.jsonl")):
        x = json.loads(line)
        for r, fork in x["repos"].items():
            if not fork:
                seen.setdefault(r, x["day"])
    out = os.path.join(HERE, "s1_checked.jsonl")
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["repo"] for l in open(out)}
    todo = [r for r in seen if r not in done]
    # spread across the window: interleave by day
    by_day = {}
    for r in todo:
        by_day.setdefault(seen[r], []).append(r)
    order = []
    while any(by_day.values()):
        for d in sorted(by_day):
            if by_day[d]:
                order.append(by_day[d].pop(0))
    kept = sum(1 for l in open(out) if "drop" not in json.loads(l)) if os.path.exists(out) else 0
    print(f"{len(seen)} repos found, {len(todo)} to check, {kept} kept so far", flush=True)
    with open(out, "a") as fh:
        for r in order:
            if kept >= limit:
                break
            rec = check_repo(r)
            fh.write(json.dumps(rec) + "\n"); fh.flush()
            if "drop" not in rec:
                kept += 1
            print(r, rec.get("drop", f"KEEP {rec.get('share')}"), kept, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "search":
        search()
    else:
        check(int(sys.argv[2]) if len(sys.argv) > 2 else 400)
