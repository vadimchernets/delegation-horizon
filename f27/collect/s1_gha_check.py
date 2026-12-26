#!/usr/bin/env python3
"""Stratum 1 of F27, second route: repositories created in the window (repository id above the first id of
2026-10-01) that were pushed to in the GH Archive hours read by gha_new.py (04 and 16 UTC of each day, or the next
hour of that day that carries push events; raw/*.tsv.gz), checked by the same rules as the
commit-search route (s1_github.check_repo). Repositories where an agent created a branch (claude/, codex/, copilot/,
cursor/) only (ONLY_AB), by number of pushes; days interleaved. Appends to s1_checked.jsonl."""
import collections, gzip, json, os, sys
import s1_github as g
HERE = os.path.dirname(os.path.abspath(__file__))
MINID = 1398500000
ONLY_AB = True   # 26.12: the full route kept 1 in 300 repositories; agent-branch repositories keep about 1 in 4
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 400
info = {}
for path in sys.argv[1].split(","):
    for line in (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")):
        p = line.rstrip("\n").split("\t")
        if len(p) < 6 or int(p[2]) < MINID or (ONLY_AB and p[5] != "1"):
            continue
        day, name, n, ab = p[0], p[3], int(p[4]), int(p[5])
        if g.AUTHOR & {name.split("/")[0].lower()}:
            continue
        d = info.setdefault(name, {"day": day, "pushes": 0, "ab": 0})
        d["pushes"] += n; d["ab"] = max(d["ab"], ab)
out = os.path.join(HERE, "s1_checked.jsonl")
done = {json.loads(l)["repo"] for l in open(out)} if os.path.exists(out) else set()
kept = sum(1 for l in open(out) if "drop" not in json.loads(l)) if os.path.exists(out) else 0
by_day = collections.defaultdict(list)
for name, d in info.items():
    if name not in done:
        by_day[d["day"]].append(name)
for day in by_day:
    by_day[day].sort(key=lambda r: (-info[r]["ab"], -info[r]["pushes"], r))
order = []
while any(by_day.values()):
    for day in sorted(by_day):
        if by_day[day]:
            order.append(by_day[day].pop(0))
print(f"{len(info)} new repositories, {len(order)} to check, {kept} kept so far", flush=True)
from concurrent.futures import ThreadPoolExecutor
def one(r):
    rec = g.check_repo(r); rec["route"] = "gharchive"; rec["agent_branch"] = info[r]["ab"]
    return rec
with open(out, "a") as fh, ThreadPoolExecutor(int(os.environ.get("THREADS", "1"))) as pool:
    for rec in pool.map(one, order):
        fh.write(json.dumps(rec) + "\n"); fh.flush()
        kept += "drop" not in rec
        print(rec["repo"], rec.get("drop", f"KEEP {rec.get('share')}"), kept, flush=True)
