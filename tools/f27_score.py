#!/usr/bin/env python3
"""f27_score.py: the verdict of F27 and every number its scorecard reports, computed one registered way.

Teaches: a forecast scored years later is only as honest as the arithmetic fixed before the outcome exists. This
script is that arithmetic, registered (by its SHA-256) with the F27 pool before the draw (kits/f27-protocol.md,
"How the verdict is computed"). It reads the hand-checked file of the scoring date: the output of tools/liveness.py
for the frozen sample, with the column `alive` set by the hand check to yes, no or unknown (unknown = still
unresolved after the hand check), plus the columns `stratum` and `archived`, and, when the hand check filled them,
`retired_by` (unreachable or not updated) and `evidence_ok` (yes or no, the re-check of the evidence column).
  - Verdict: F27 came true if fewer than half of the frozen sample are retired, every row still unresolved counted
    as retired (with 303 rows: retired + unresolved <= 151); otherwise it did not come true.
  - Shares: retired / all rows (lower bound), (retired + unresolved) / all rows (the share that decides), and
    retired / decided rows; per stratum with a 95% Wilson interval; the overall share is the mean of the strata's
    shares (equal strata, so it equals the pooled share); stratum 1 by month of launch; a note when the unresolved
    rows alone decide the verdict.
  - Sensitivity lines, all printed whatever the outcome, none changing the verdict: S1 stratum 1 corrected for the
    repositories deleted before the pool closed (G = 96, 208 and 452); S2 the unresolved as alive; S3 archived
    repositories as retired; S4 without the rows flagged on launch (stratum 2: a Wayback capture before
    1 September 2026; stratum 3: neither a capture nor a registration date, or a capture of the address older than
    the registration of its domain); S5 unreachable only, unresolved rows not counted (if retired_by is filled); S6 strata weighted by the size of their pools (--pool); S7 without rows whose evidence failed the
    re-check (if evidence_ok is filled).
Usage:
  python3 tools/f27_score.py f27/hand-check-2028-12-31.csv --sample f27/f27-sample.csv --sha256 <registered> \
      --pool f27/candidates.csv
It refuses a file that is not the frozen sample row for row (same addresses, 101 per stratum, frozen columns
unchanged; the hand check only adds columns and sets `alive`, `retired_by` and `evidence_ok`).
Licence: MIT
"""
import argparse
import csv
import hashlib
import math
import re
import sys
from collections import Counter, defaultdict

STRATUM1 = "1-github"
GONE_LINES = (("G = 96, expected eligible among the deleted", 96),
              ("G = 208, every deleted repository of the agent-branch route", 208),
              ("G = 452, every deleted repository found, the extreme", 452))
PER_STRATUM = 101


def wilson(k, n, z=1.959964):
    if not n:
        return (float("nan"), float("nan"))
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (mid - half, mid + half)


def flagged(row):
    ev = row.get("evidence", "")
    if row["stratum"].startswith("2"):
        return "noted: first Wayback capture" in ev
    if row["stratum"].startswith("3"):
        tail = ev.split("date of the address:")[-1]
        if "no Wayback capture" in tail and " registered " not in tail:
            return True
        m = re.search(r"first Wayback capture of the address (\d{4}-\d{2}-\d{2})", tail)
        return bool(m and m.group(1) < "2026-09-01")     # an older capture, the domain registered again since
    return False


def shares(rows, retired=lambda r: r["alive"] == "no", unresolved=lambda r: r["alive"] == "unknown"):
    """{stratum: (retired, unresolved, n)}"""
    out = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        c = out[r["stratum"]]
        c[0] += retired(r)
        c[1] += unresolved(r) and not retired(r)
        c[2] += 1
    return {s: tuple(v) for s, v in out.items()}


def mean_share(by, upper=True, weights=None):
    total = sum((weights or {}).get(s, 1) for s in by)
    return sum((weights or {}).get(s, 1) * (k + (u if upper else 0)) / n for s, (k, u, n) in by.items()) / total


def score(rows, pool=None):
    lines = []
    n = len(rows)
    k = sum(r["alive"] == "no" for r in rows)
    u = sum(r["alive"] == "unknown" for r in rows)
    a = n - k - u
    came_true = (k + u) * 2 < n
    lines.append(f"F27, {n} products: {k} retired, {a} alive, {u} unresolved after the hand check")
    lines.append(f"Verdict: {'came true' if came_true else 'did not come true'} "
                 f"(retired + unresolved = {k + u} of {n} = {100 * (k + u) / n:.1f}%; came true if under 50%)")
    lines.append(f"Retired share: {100 * k / n:.1f}% (lower bound), {100 * (k + u) / n:.1f}% (deciding), "
                 f"{100 * k / (k + a):.1f}% of the decided" if k + a else "Retired share: no decided rows")
    by = shares(rows)
    lines.append("stratum | n | retired | alive | unresolved | deciding share | 95% Wilson")
    for s in sorted(by):
        ks, us, ns = by[s]
        lo, hi = wilson(ks + us, ns)
        lines.append(f"{s} | {ns} | {ks} | {ns - ks - us} | {us} | {100 * (ks + us) / ns:.1f}% | "
                     f"{100 * lo:.1f}% to {100 * hi:.1f}%")
    lines.append(f"Mean of the strata's deciding shares: {100 * mean_share(by):.1f}%")
    if (k * 2 < n) != came_true:
        lines.append(f"NOTE: the unresolved rows decide the verdict: with them counted alive F27 would have "
                     f"come true ({k} retired of {n})")
    months = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["stratum"] == STRATUM1 and r.get("launched"):
            months[r["launched"][:7]][0] += r["alive"] in ("no", "unknown")
            months[r["launched"][:7]][1] += 1
    if months:
        lines.append("stratum 1 by month of launch: " + "; ".join(f"{m} {a}/{b}" for m, (a, b) in sorted(months.items())))
    if any(r.get("source") for r in rows):
        src = defaultdict(lambda: [0, 0])
        for r in rows:
            src[r.get("source", "")][0] += r["alive"] in ("no", "unknown")
            src[r.get("source", "")][1] += 1
        lines.append("by source: " + "; ".join(f"{s or 'no source'} {k}/{n}" for s, (k, n) in sorted(src.items())))
    lines.append("Gartner's baseline: 60% of vibe-coded applications retired by 2028 (Tyagi, 2026), for comparison only:"
                 " F27 measures reachability and visible updates of a public sample, not Gartner's retirement for"
                 " lack of business value")
    lines.append("Sensitivity (reported, not deciding):")
    if STRATUM1 in by:
        ks, us, ns = by[STRATUM1]
        e = sum(1 for r in (pool or []) if r["stratum"] == STRATUM1) or ns
        for name, g in GONE_LINES:
            s1 = (g + e * (ks + us) / ns) / (g + e)
            alt = dict(by)
            alt[STRATUM1] = (s1, 0, 1)
            lines.append(f"  S1 {name}: stratum 1 {100 * s1:.1f}%, overall {100 * mean_share(alt):.1f}%")
    lines.append(f"  S2 unresolved counted alive: {100 * mean_share(by, upper=False):.1f}%")
    s3 = shares(rows, retired=lambda r: r["alive"] == "no" or (r["alive"] == "yes" and r.get("archived") == "yes"))
    lines.append(f"  S3 archived repositories counted retired: {100 * mean_share(s3):.1f}%")
    s4 = shares([r for r in rows if not flagged(r)])
    lines.append(f"  S4 without rows flagged on launch ({sum(flagged(r) for r in rows)} left out): "
                 f"{100 * mean_share(s4):.1f}%")
    if any(r.get("retired_by") for r in rows):
        s5 = shares(rows, retired=lambda r: r["alive"] == "no" and r.get("retired_by") == "unreachable")
        lines.append(f"  S5 unreachable only (unresolved rows not counted): {100 * mean_share(s5, upper=False):.1f}%")
    if pool:
        sizes = Counter(r["stratum"] for r in pool)
        lines.append(f"  S6 strata weighted by pool size ({', '.join(f'{s} {sizes[s]}' for s in sorted(sizes))}): "
                     f"{100 * mean_share(by, weights=sizes):.1f}%")
    if any(r.get("evidence_ok") for r in rows):
        kept = [r for r in rows if r.get("evidence_ok") != "no"]
        lines.append(f"  S7 without rows whose evidence failed the re-check ({n - len(kept)} left out): "
                     f"{100 * mean_share(shares(kept)):.1f}%")
    return came_true, lines


def check_complete(rows, sample_path, sha256):
    """The hand-checked file must be the frozen sample, row for row: same addresses, 112 per stratum, no gaps."""
    with open(sample_path, "rb") as fh:
        data = fh.read()
    if hashlib.sha256(data).hexdigest() != sha256.strip().lower():
        raise ValueError(f"{sample_path} is not the frozen sample (its sha256 differs from the registered one)")
    frozen = list(csv.DictReader(data.decode("utf-8").splitlines()))
    want = {(r["url"], r["stratum"]) for r in frozen}
    have = [(r.get("url", ""), r["stratum"]) for r in rows]
    if len(have) != len(set(have)):
        raise ValueError("the hand-checked file repeats a row")
    if set(have) != want:
        raise ValueError(f"the hand-checked file is not the frozen sample: {len(want - set(have))} rows missing, "
                         f"{len(set(have) - want)} rows not in the sample")
    per = Counter(s for _, s in have)
    if any(n != PER_STRATUM for n in per.values()):
        raise ValueError(f"not {PER_STRATUM} rows in every stratum: {dict(per)}")
    for r, f in zip(sorted(rows, key=lambda r: r["url"]), sorted(frozen, key=lambda r: r["url"])):
        if any(r.get(k) != v for k, v in f.items()):
            raise ValueError(f"a frozen column of {f['url']} was changed in the hand-checked file")


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score F27 from the hand-checked liveness file, one registered way.")
    ap.add_argument("checked", help="tools/liveness.py output after the hand check (columns stratum, alive, archived)")
    ap.add_argument("--pool", help="f27/candidates.csv, for the pool sizes of S1 and S6")
    ap.add_argument("--sample", help="the frozen sample, f27/f27-sample.csv")
    ap.add_argument("--sha256", help="the SHA-256 of the frozen sample registered on OSF")
    ap.add_argument("--trial", action="store_true", help="score a file that is not the frozen sample (tests only)")
    args = ap.parse_args(argv)
    rows = read(args.checked)
    if not args.trial:
        if not (args.sample and args.sha256):
            sys.exit("f27_score.py: give --sample and --sha256: the verdict is computed only on the frozen sample")
        try:
            check_complete(rows, args.sample, args.sha256)
        except ValueError as e:
            sys.exit(f"f27_score.py: {e}")
    if not rows or not {"stratum", "alive"} <= set(rows[0]):
        sys.exit("f27_score.py: the file needs the columns stratum and alive")
    allowed = {"alive": {"yes", "no", "unknown"}, "retired_by": {"", "unreachable", "not updated"},
               "evidence_ok": {"", "yes", "no"}, "archived": {"", "yes", "no"}}
    for col, ok in allowed.items():
        bad = sorted({(r.get(col) or "") for r in rows} - ok)
        if bad:
            sys.exit(f"f27_score.py: {col} must be one of {', '.join(sorted(ok - {''}))}, not {', '.join(bad)}")
    _, lines = score(rows, read(args.pool) if args.pool else None)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
