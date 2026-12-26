#!/usr/bin/env python3
"""Merge the three strata into candidates.csv (name, url, stratum, launched, evidence, source), applying the rules
that hold across strata, and list every row left out, with the reason, in build_dropped.tsv.

Rules applied here (kits/f27-protocol.md, deviations 26.12):
- Stratum 3, launch date: for an address on its own domain, the domain's registration date by RDAP when RDAP gives
  it, otherwise the first Wayback capture of the address, must be 2026-09-01 or later (address_dates.jsonl); the
  dates and their sources go into `evidence`. An address with neither date is kept: it has no public trace before
  the window.
- Not a product, read by hand (NOT_PRODUCT, each with the words that show it): a login wall, listings that advertise
  betting brands, a video.
- Stratum 2: a Wayback capture of the address before 2026-09-01 is noted in `evidence`, and the row is kept.
- One row per site in all strata: one per host (www does not count), except on github.com, a user's github.io site,
  apps.apple.com and play.google.com, where one per address; among rows of one site the earliest launched is kept.
  Ties are broken by stratum, address, name and evidence, so the order of the input files changes nothing.
- One row per GitHub repository: two addresses that GitHub answers with the same repository id (s1_repo_ids.tsv,
  read through the API on 26 December 2026; a repository moved or renamed keeps its id) are one product, and the row
  of the address GitHub gives now is kept.
- Not a product: an automated mirror of another repository (the owner actions-marketplace-validations copies GitHub
  Marketplace actions for validation).
Writes candidates.csv sorted by stratum, launch date and address."""
import csv, json, os, sys, urllib.parse
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from freeze_sample import normal_url  # noqa: E402

REFERRAL = {"from", "via", "ref", "src", "s", "lang", "hl", "campaign"}
PER_ADDRESS = ("github.com", "apps.apple.com", "play.google.com", "chromewebstore.google.com", "chrome.google.com",
               "marketplace.visualstudio.com", "addons.mozilla.org", "microsoftedge.microsoft.com")
PER_ADDRESS_SUFFIX = (".github.io", ".itch.io", ".neocities.org")   # one user's site holds one project per path
# Rows that are not products, read by hand, with the words that show it (normal address: reason).
NOT_PRODUCT = {
    "campusfix-diya17.vercel.app": "not a public product: the showcase lists the host's login wall (title "
                                   "'Protected Deployment - Vercel', text 'Log in to Vercel to manage your projects')",
    "kheloyar365.ind.in": "not a product made with the builder: the listing advertises a betting brand ('a trusted "
                          "online betting and gaming platform ... live sports betting, casino games')",
    "lotus365indi.com": "not a product made with the builder: the listing advertises a betting brand ('sports and "
                        "gaming experiences ... cricket, football')",
    "github.com/sujee/visual-stories": "not a product: a video ('I made a Linux history (35 yrs!) video'), and the "
                                       "address is a folder of a collection repository",
}
MIRROR_OWNERS = ("actions-marketplace-validations",)
TRACE_FROM = "2026-09-01"


def clean_url(url):
    """Drop referral parameters the makers added for the launch post (?from=hn, ?via=hn), so one product is one address."""
    parts = urllib.parse.urlsplit(url.strip())
    q = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in REFERRAL]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(q)))


def site(url):
    addr = normal_url(url)
    host = addr.split("/")[0].split("?")[0]
    return addr if host in PER_ADDRESS or host.endswith(PER_ADDRESS_SUFFIX) else host


def repo_ids():
    """{owner/repo in lower case: (repository id, the address GitHub gives now in lower case)}"""
    out = {}
    with open(os.path.join(HERE, "s1_repo_ids.tsv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            out[r["repo"].lower()] = (r["repository_id"], r["full_name_on_2026-12-26"].lower())
    return out


def s1_row(x):
    route = ("GitHub commit search" if x.get("route") != "gharchive" else "GH Archive push events, agent branch"
             if x.get("agent_branch") else "GH Archive push events, trial without the branch condition")
    return {"name": x["repo"].split("/")[1], "url": "https://github.com/" + x["repo"], "stratum": "1-github",
            "launched": x["first_commit"],
            "evidence": f"{x['month_trailer']} of {x['month_commits']} commits in the first 30 days carry an F30 "
                        f"trailer (share {x['share']}); {x['commits_total']} commits; created {x['created']}",
            "source": route}


def trace(d):
    """(True if the address passes the stratum 3 rule, words for evidence)"""
    words, dates = [], []
    if d.get("first_capture"):
        words.append(f"first Wayback capture of the address {d['first_capture']}")
        dates.append(d["first_capture"])
    else:
        words.append("no Wayback capture of the address")
    if d.get("domain"):
        if d.get("registered"):
            words.append(f"domain {d['domain']} registered {d['registered']} (RDAP)")
            dates.append(d["registered"])
        else:
            words.append(f"registration date of {d['domain']} not given ({d.get('rdap')})")
    else:
        words.append("address on a shared host, so the address itself counts")
    # an address on its own domain is dated by the domain's registration when RDAP gives it (a capture before it is
    # of an earlier owner); otherwise by the first capture of the address
    date = d["registered"] if d.get("domain") and d.get("registered") else d.get("first_capture")
    return (not date or date >= TRACE_FROM), "; ".join(words)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "candidates.csv")
    dates = {}
    for line in open(os.path.join(HERE, "address_dates.jsonl")):
        d = json.loads(line)
        dates[d["address"]] = d
    rows, dropped = [], []
    ids = repo_ids()
    s1 = [json.loads(l) for l in open(os.path.join(HERE, "s1_checked.jsonl"))]
    s1 = [x for x in s1 if "drop" not in x]
    by_id = {}
    for x in s1:
        by_id.setdefault(ids[x["repo"].lower()][0], []).append(x["repo"].lower())
    for x in s1:
        rid, now = ids[x["repo"].lower()]
        if x["repo"].split("/")[0].lower() in MIRROR_OWNERS:
            dropped.append((s1_row(x), "not a product: an automated mirror of another repository"))
            continue
        if len(by_id[rid]) > 1 and x["repo"].lower() != now:
            dropped.append((s1_row(x), f"same repository as another row: GitHub repository id {rid}, now github.com/{now}"))
            continue
        rows.append(s1_row(x))
    for f in ("s2_rows.jsonl", "s3_rows.jsonl", "s3_vcl_rows.jsonl"):
        for l in open(os.path.join(HERE, f)):
            x = json.loads(l)
            if "drop" in x:
                continue
            r = {k: x[k] for k in ("name", "url", "stratum", "launched", "evidence", "source")}
            r["url"] = clean_url(r["url"])
            if normal_url(r["url"]) in NOT_PRODUCT:
                dropped.append((r, NOT_PRODUCT[normal_url(r["url"])]))
                continue
            d = dates.get(normal_url(r["url"]))
            if d is None or d.get("cdx") not in ("ok", "no capture"):
                sys.exit(f"build_candidates.py: no Wayback answer for {r['url']}; run address_dates.py again")
            new, words = trace(d)
            if r["stratum"] == "3-showcase":
                if not new:
                    dropped.append((r, f"stratum 3: no date of the address on or after {TRACE_FROM} ({words})"))
                    continue
                r["evidence"] += f"; date of the address: {words}"
            elif d.get("first_capture") and d["first_capture"] < TRACE_FROM:
                r["evidence"] += f"; noted: first Wayback capture of the address {d['first_capture']}"
            rows.append(r)
    order = lambda r: (r["launched"], r["stratum"], normal_url(r["url"]), r["name"], r["evidence"])
    best = {}
    for r in sorted(rows, key=order):
        s = site(r["url"])
        if s in best:
            k = best[s]
            why = "same address as" if normal_url(k["url"]) == normal_url(r["url"]) else "same site as"
            dropped.append((r, f"{why} an earlier row: {k['stratum']} {k['launched']} {k['url']}"))
        else:
            best[s] = r
    for r in best.values():   # the repository's house rule: no long dash in its text files
        for k in ("name", "evidence"):
            r[k] = " ".join(r[k].replace("\u2014", " - ").split())
    kept = sorted(best.values(), key=lambda r: (r["stratum"], r["launched"], normal_url(r["url"]), r["name"], r["evidence"]))
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "url", "stratum", "launched", "evidence", "source"], lineterminator="\n")
        w.writeheader(); w.writerows(kept)
    with open(os.path.join(HERE, "build_dropped.tsv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["stratum", "launched", "url", "name", "reason"])
        for r, why in sorted(dropped, key=lambda t: (t[0]["stratum"], t[0]["launched"], normal_url(t[0]["url"]), t[1])):
            w.writerow([r["stratum"], r["launched"], r["url"], r["name"], why])
    print("before:", dict(sorted(Counter(r["stratum"] for r in rows).items())), len(rows))
    print("left out:", dict(Counter(why.split(":")[0] if why.startswith(("stratum 3", "not a product", "same repository")) else why.split(" an earlier")[0]
                                     for _, why in dropped)))
    print("kept:", dict(sorted(Counter(r["stratum"] for r in kept).items())), len(kept), "->", out)


if __name__ == "__main__":
    main()
