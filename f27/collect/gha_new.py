#!/usr/bin/env python3
"""Stratum 1 of F27, GH Archive route: for each hour of data.gharchive.org read, one line per repository with an
id of at least MINID that was pushed to in that hour: day, hour, repository id, name, pushes, and 1 if a branch named
claude/, codex/, copilot/ or cursor/ was created in it in that hour (else 0). Read by s1_gha_check.py.

Coverage rule: two hours of each day of the window 2026-10-01..2026-12-26, hour 04 and hour 16 UTC. GH Archive's
files for some hours carry no PushEvent at all (the events of those hours were not archived); for such an hour the
next hour of the same day that does carry push events is read instead (04, 05, ... 23, 00, ... 03, skipping an hour
already used that day). A day none of whose hours carries push events has no coverage. Every hour read and the
count of its push events go to stderr ('#hour day hour pushes').

Usage: gha_new.py HOURS MINID [HAVE]
  HOURS like 4,16; HAVE, a file of 'YYYY-MM-DD<TAB>H' lines already read (with push events), whose targets are
  taken as covered, so a second run only fills what the first one lacked."""
import datetime as dt, gzip, json, os, sys, time, urllib.request, collections
start = dt.date(2026, 10, 1); end = dt.date(2026, 12, 26)
hours = [int(h) for h in sys.argv[1].split(",")]; MINID = int(sys.argv[2])
have = collections.defaultdict(set)
if len(sys.argv) > 3:
    for l in open(sys.argv[3]):
        if l.strip():
            d, h = l.split()[:2]
            have[d].add(int(h))
AGENT_BRANCH = ("claude/", "codex/", "copilot/", "cursor/")


def one_hour(d, h):
    """(number of push events in the hour, output lines), or (None, []) if the file cannot be read."""
    url = f"https://data.gharchive.org/{d}-{h}.json.gz"
    for attempt in range(4):
        pushes = collections.Counter(); names = {}; agentbranch = set(); all_pushes = 0
        try:
            resp = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8.0"}), timeout=300)
            for line in gzip.GzipFile(fileobj=resp):
                try:
                    e = json.loads(line)
                    rid = e["repo"]["id"]
                except Exception:
                    continue
                if e.get("type") == "PushEvent":
                    all_pushes += 1
                if rid < MINID:
                    continue
                names[rid] = e["repo"]["name"]
                if e.get("type") == "PushEvent":
                    pushes[rid] += 1
                if e.get("type") == "CreateEvent" and str((e.get("payload") or {}).get("ref", "")).startswith(AGENT_BRANCH):
                    agentbranch.add(rid)
            return all_pushes, [f"{d}\t{h}\t{rid}\t{names[rid]}\t{n}\t{int(rid in agentbranch)}" for rid, n in pushes.items()]
        except Exception as e:
            print("#retry", url, e, file=sys.stderr, flush=True)
            time.sleep(30 * (attempt + 1))
    print("#fail", url, file=sys.stderr, flush=True)
    return None, []


PART = os.environ.get("PART", "0/1")   # k/n: this run reads only every n-th day from the k-th (runs in parallel)
k, n_parts = map(int, PART.split("/"))
d = start
while d <= end:
    if (d - start).days % n_parts != k:
        d += dt.timedelta(days=1)
        continue
    covered = have.get(str(d), set())
    used, empty = set(covered), set()
    for target in [t for t in hours if t not in covered][:max(0, len(hours) - len(covered))]:
        for h in [(target + i) % 24 for i in range(24)]:
            if h in used or h in empty:
                continue
            n, lines = one_hour(d, h)
            print("#hour", d, h, n, file=sys.stderr, flush=True)
            if not n:
                empty.add(h)
                continue
            used.add(h)
            if lines:
                print("\n".join(lines), flush=True)
            break
    d += dt.timedelta(days=1)
