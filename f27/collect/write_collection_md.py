#!/usr/bin/env python3
"""Write COLLECTION.md: how the F27 candidates were found, with the counts taken from the collection files.
Usage: write_collection_md.py OUT CANDIDATES"""
import collections, csv, gzip, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
out, cand = sys.argv[1], sys.argv[2]


def jl(name):
    return [json.loads(l) for l in open(os.path.join(HERE, name), encoding="utf-8")]


def lines(counter):
    return "\n".join(f"| {k} | {v} |" for k, v in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0])))


s1 = jl("s1_checked.jsonl")
route = collections.Counter((("gharchive-ab" if x.get("agent_branch") else "gharchive-all") if x.get("route") == "gharchive"
                             else "search", "drop" not in x) for x in s1)
ab = [x for x in s1 if x.get("route") == "gharchive" and x.get("agent_branch")]
ab_gone = sum(x.get("drop") == "gone" for x in ab)
ab_kept = sum("drop" not in x for x in ab)
gha = [x for x in s1 if x.get("route") == "gharchive"]
gha_gone = sum(x.get("drop") == "gone" for x in gha)
gha_kept = sum("drop" not in x for x in gha)
trial_gone = gha_gone - ab_gone
trial_n = len(gha) - len(ab)
trial_kept = gha_kept - ab_kept
g_exact = ab_gone * ab_kept / (len(ab) - ab_gone) + trial_gone * trial_kept / (trial_n - trial_gone)
trial_g = trial_gone * trial_kept / (trial_n - trial_gone)
g_est = round(g_exact)
s1_drop = collections.Counter(x.get("drop", "kept") for x in s1)
search_q = jl("s1_search.jsonl")
hours = list(csv.DictReader(open(os.path.join(HERE, "gha_hours.tsv"), encoding="utf-8"), delimiter="\t"))
used = [h for h in hours if h["used"] == "1"]
days_used = collections.Counter(h["day"] for h in used)
n_days = 87
at_04_16 = sum(h["hour"] in ("4", "16") for h in used)
two = sum(1 for d, n in days_used.items() if n >= 2)
one = sum(1 for d, n in days_used.items() if n == 1)
import datetime as _dt
all_days = [str(_dt.date(2026, 10, 1) + _dt.timedelta(days=i)) for i in range(n_days)]
none_list = [d for d in all_days if d not in days_used]
none_days = len(none_list)
def short(d):
    return f"{int(d[8:])} {['October', 'November', 'December'][int(d[5:7]) - 10]}"
s2c = json.load(open(os.path.join(HERE, "s2_counts.json")))
import statistics as _st
_kept1 = {r["url"].split("github.com/")[1].lower(): r for r in csv.DictReader(open(cand, encoding="utf-8")) if r["stratum"] == "1-github"}
_s1k = [x for x in s1 if "drop" not in x and x["repo"].lower() in _kept1]
s1_month = collections.Counter(x["first_commit"][5:7] for x in _s1k)
s1_median_gha = int(_st.median(x["commits_total"] for x in _s1k if x.get("route") == "gharchive"))
s1_median_search = int(_st.median(x["commits_total"] for x in _s1k if x.get("route") != "gharchive"))
s1_capped = sum(x["month_commits"] >= 500 for x in _s1k)
s1_young = sum(x["first_commit"] > "2026-11-26" for x in _s1k)
s3 = jl("s3_rows.jsonl")
s3_drop = collections.Counter(x.get("drop", "kept") for x in s3)
vcl = len(jl("s3_vcl_rows.jsonl"))
vcl_all = json.load(gzip.open(os.path.join(HERE, "raw", "vcl_projects.json.gz"), "rt", encoding="utf-8"))
sys.path.insert(0, HERE)
from s3_vcl import AGENT_TOOLS as AGENT  # noqa: E402
vcl_window = [x for x in vcl_all if "2026-10-01" <= x["createdAt"][:10] <= "2026-12-26" and x.get("approved")
              and not x.get("isDeleted") and not x.get("isPrototype") and x.get("visibility") == "public"
              and (x.get("url") or "").strip()]
vcl_any = sum(any(AGENT.search(t) for t in (x.get("aiTools") or [])) for x in vcl_window)
dropped = list(csv.DictReader(open(os.path.join(HERE, "build_dropped.tsv"), encoding="utf-8"), delimiter="\t"))
def reason(r):
    w = r["reason"]
    if w.startswith("stratum 3: no date of the address"):
        return "stratum 3, no date of the address on or after 2026-09-01"
    if w.startswith("not a product: an automated"):
        return "not a product: an automated mirror of another repository"
    if w.startswith("not a"):
        return "not a product, read by hand (a login wall, a betting advertisement, a video; reasons in build_dropped.tsv)"
    if w.startswith("same repository"):
        return "same GitHub repository as another row (one repository id)"
    return "same address as an earlier row" if w.startswith("same address") else "same site as an earlier row"
drop_by = collections.Counter((r["stratum"], reason(r)) for r in dropped)
rows = list(csv.DictReader(open(cand, encoding="utf-8")))
by = collections.Counter(r["stratum"] for r in rows)
by_src = collections.Counter(f"{r['stratum']} / {r['source']}" for r in rows)
s2_noted = sum("noted: first Wayback capture" in r["evidence"] for r in rows if r["stratum"] == "2-launch-site")
s3_trace = collections.Counter(("no date" if "no Wayback capture" in r["evidence"] and " registered " not in r["evidence"].split("date of the address:")[1]
                                else "dated") for r in rows if r["stratum"] == "3-showcase")
raw = sorted(f for f in os.listdir(os.path.join(HERE, "raw")) if f.endswith(".gz"))
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
raw_lines = "\n".join(f"| `collect/raw/{f}` | {os.path.getsize(os.path.join(HERE, 'raw', f)):,} | `{sha(os.path.join(HERE, 'raw', f))}` |" for f in raw)
helped = s2c["left out"].get("'with the help of' and no word about code", 0)

text = f"""# F27 candidates: how they were found

*Collected 26 December 2026 under `kits/f27-protocol.md`, whose list of deviations names every way the collection
differs from `kits/f27-sample.md`. The file `candidates.csv` holds every candidate with the columns `name`, `url`,
`stratum`, `launched`, `evidence` and `source`; `pool-digest.txt` is the output of
`python3 tools/freeze_sample.py f27/candidates.csv --digest`. The scripts in `collect/` produced the rows from the
raw downloads in `collect/raw/` (listed with their SHA-256 at the end); `collect/build_candidates.py` merges the
strata and lists every row it leaves out, with the reason, in `collect/build_dropped.tsv`.*

Window: launched 1 October to 26 December 2026 (the day the pool was closed; F27's window runs to 31 December, and
products launched after the closing day are not in the pool). Products of the paper's author (GitHub owner
`vadimchernets`, polyhelper.ai) are left out in every stratum.

| Stratum | Candidates |
|---|---|
{lines(by)}
| all | {len(rows)} |

| Stratum and source | Candidates |
|---|---|
{lines(by_src)}

Rules across strata (`collect/build_candidates.py`): one row per site in every stratum, the earliest launched (one per host, `www` not counting; on github.com, a user's github.io site, apps.apple.com and play.google.com one per address); one row per GitHub repository (two addresses that GitHub answers with one repository id, because the repository was moved or renamed, are one product, and the address GitHub gives now is kept: `collect/s1_repo_ids.tsv`, read through the GitHub API on 26 December 2026); an automated mirror of another repository is not a product (the owner `actions-marketplace-validations` copies GitHub Marketplace actions); rows read by hand as not products (a login wall listed by a showcase, two listings that advertise betting brands, a video), each with the words that show it in `collect/build_dropped.tsv`; in stratum 3, for an address on its own domain the domain's registration date by RDAP when RDAP gives it, otherwise the first Wayback capture of the address, on or after 1 September 2026 (a capture older than the domain's registration is of an earlier owner). Stores of apps and extensions (Chrome Web Store, Visual Studio Marketplace and the like) and a user's site on github.io, itch.io or neocities.org count one row per address. Rows of one address and one day are ordered by every column, so the order of the input files changes nothing. Duplicates across strata were also looked for by product name and by a repository name that matches another row's host: the rows that share a name are different products (different owners, histories and descriptions), so none is left out on that ground.

| Stratum | Left out by the rules across strata | Rows |
|---|---|---|
{chr(10).join(f"| {s} | {w} | {n} |" for (s, w), n in sorted(drop_by.items()))}

## Stratum 1: GitHub repositories with agent trailers

Rule (protocol): a public repository created in the window, not a fork or template, with at least five commits, at
least half of whose commits in the 30 days from the first commit carry a trailer of `predictions/resolve/F30.md`
(`Co-Authored-By:` naming Claude, Copilot, Codex, Gemini, Cursor, Devin, Aider, Jules, Amp or OpenHands; `Generated
with Claude Code`; `Assisted-by:` naming AI or an agent). Launched is the date of the first commit; `evidence` gives
the share. A repository whose name or description says template, starter, boilerplate, tutorial, course, homework,
exercise, demo and the like is left out as not a product.

Two routes found repositories to check; both apply the same rule (`collect/s1_github.py`, `check_repo`).

1. GitHub commit search, one query per day of the window and per trailer, in the order: `"Co-Authored-By: Claude"`
   (page 1 of each day), then `"Co-authored-by: Copilot"`, `"Co-authored-by: Codex"`, and so on
   (`collect/s1_github.py`). GitHub's secondary rate limit on commit search held it to {len(search_q)} queries of the
   planned passes (`collect/s1_search.jsonl` lists each query and the repositories it returned); the repositories of
   the first 7 queries were checked, and the others were left unchecked once route 2 gave more.
2. GH Archive (data.gharchive.org): the repositories with a repository id above the first id of 1 October 2026
   (1,398,500,000) that were pushed to in the hours read and in which a branch named `claude/`, `codex/`, `copilot/`
   or `cursor/` was created in those hours (`collect/gha_new.py`, `collect/s1_gha_check.py`). GH Archive push events
   no longer carry commit messages, and a branch opened by an agent is the trace they still carry. A trial on every
   new repository pushed to on 1 October, without the branch condition, kept {route[("gharchive-all", True)]} of {route[("gharchive-all", True)] + route[("gharchive-all", False)]}.

   **Coverage.** Two hours of each day are read: 04 and 16 UTC. GH Archive's files for many hours of the window carry
   no push events at all (the events of those hours were not archived; the other event types are there), so for
   such an hour the next hour of the same day that carries push events is read instead (04, 05, ... 23, 00, ... 03,
   skipping an hour already used that day). A first run read hours 04 and 16; a second run of `gha_new.py` filled
   every hour of the first that held no push events. Every hour read is in `collect/gha_hours.tsv`
   (with its count of push events for the hours of the second run; the first run kept no count). Of the {n_days} days of the window, {two} are covered by two hours, {one} by one, and
   {none_days} by none, because no hour of the day carries push events in GH Archive
   ({", ".join(none_list)}); {at_04_16} of the {len(used)} hours used are 04 or 16 UTC.

**What the stratum leans towards.** Of the {by['1-github']} repositories of stratum 1, {s1_month['10']} were launched in October, {s1_month['11']} in November and {s1_month['12']} in December: GH Archive's push events of the window hold far fewer new repositories with an agent branch after late October, though as many hours were read. A stream of events read for two hours a day finds a repository more readily the more it is pushed to, so the stratum leans towards busy repositories: the median count of commits is {s1_median_gha} for the GH Archive routes and {s1_median_search} for commit search. The first-month share of trailers is read from at most 500 commits of the first 30 days, the latest of them (five pages of the GitHub API); {s1_capped} repositories reached that cap, and for them the share is of those 500. {s1_young} repositories were launched after 26 November 2026, so their first 30 days were not over on the day of the check. The scorecard reports the share of stratum 1 by month of launch beside the others (`tools/f27_score.py`).

| Route | Repositories checked | Pass the rule |
|---|---|---|
| commit search | {route[("search", True)] + route[("search", False)]} | {route[("search", True)]} |
| GH Archive, trial without the branch condition | {route[("gharchive-all", True)] + route[("gharchive-all", False)]} | {route[("gharchive-all", True)]} |
| GH Archive, agent branch | {route[("gharchive-ab", True)] + route[("gharchive-ab", False)]} | {route[("gharchive-ab", True)]} |

| Result of the check | Repositories |
|---|---|
{lines(collections.Counter({("pass the rule (before the rules across strata)" if k == "kept" else k): v for k, v in s1_drop.items()}))}

**Repositories already gone.** A repository deleted between its launch and the day of the check (26 December 2026) cannot enter stratum 1, so the stratum is drawn from products that survived to that day; strata 2 and 3 were collected without any check of whether the product still answers, so products already dead on 26 December 2026 can be in them, and the correction below is for stratum 1 only. Of the {len(gha)} repositories found through GH Archive and checked, {gha_gone} no longer existed on GitHub on the day of the check: {ab_gone} of the {len(ab)} of the agent-branch route, of whose {len(ab) - ab_gone} existing repositories {ab_kept} pass the rule, and {trial_gone} of the {trial_n} of the trial without the branch condition, of whose {trial_n - trial_gone} existing repositories {trial_kept} pass it. The {route[("search", True)] + route[("search", False)]} repositories of commit search were found by searching repositories that still existed, so that route has no count of the deleted. Their eligibility cannot be checked any more. The registration of the pool fixes three sensitivity lines, reported beside the share that decides F27 and not changing it: stratum 1's retired share becomes (G + {by['1-github']} x r1) / (G + {by['1-github']}), where r1 is the retired share of the stratum 1 sample, with G = {g_est} (the deleted repositories expected to pass the rule: {ab_gone} x {ab_kept}/{len(ab) - ab_gone} + {trial_gone} x {trial_kept}/{trial_n - trial_gone} = {g_exact:.1f}, each route at the rate of its existing repositories) and with G = {ab_gone} (every deleted repository of the agent-branch route; the trial's deleted repositories, of which about {trial_g:.0f} would pass at its rate, are inside the margin), with a third line at G = {gha_gone}, every deleted repository found, as the extreme.

## Stratum 2: launch sites, the maker's own words

Hacker News "Show HN" posts of the window, found through the Algolia HN API (`hn.algolia.com/api/v1/search_by_date`,
`tags=show_hn`) with the terms listed in `collect/s2_showhn.py` (names of coding agents and agent app builders,
"vibe coded", "coding agent"): {s2c['posts']} posts (`collect/raw/s2_hits.json.gz`). A post is kept when a sentence of
its title or text by the maker says the product was built, written or coded with or by a coding agent or an agent
app builder, or that it was vibe-coded; the sentence is quoted in `evidence` with the link to the post. A sentence
that says only that the product was built "with the help of" an agent or model, with no word about code (code,
coded, coding, codebase, vibe-coded, programming), is not such a claim: {helped} posts are left out by this rule. The
product's address is the post's link, or the first link in its text; posts that link only to a social post or a
video are left out. Every kept sentence was read; {s2c['left out'].get('read by hand: no claim', 0)} whose sentence is
not such a claim are left out by hand (`collect/s2_manual_drop.tsv`). Kept by `s2_showhn.py`: {s2c['kept']} rows. A
Wayback Machine capture of the product's address before 1 September 2026 is noted in `evidence` and does not leave
the product out ({s2_noted} of the {by['2-launch-site']} candidates of the stratum). Product Hunt was not collected:
its API needs a developer token and its pages do not serve scripts (protocol, deviation 5).

## Stratum 3: showcases of products made with agent builders

Both sources are public showcases run by third parties, not by the builders (protocol, deviation 6).

1. madewithlovable.com, the public gallery of products made with Lovable: every project page whose sitemap date is
   in the window; launched is the page's publication date (`datePublished`), the address is the product's link
   (`collect/s3_showcase.py`). Pages read: {len(s3)}; kept {s3_drop['kept']}; left out: {', '.join(f'{k} {v}' for k, v in sorted(s3_drop.items()) if k != 'kept')}.
2. vibecodinglist.com, the public gallery of products listed with the tools they were made with (field `aiTools`,
   `collect/raw/vcl_projects.json.gz`): every approved public project listed in the window (`createdAt`), not a
   prototype, at least one of whose labels names a coding agent or an agent app builder alone (`collect/s3_vcl.py`).
   The site's glued labels that join a company's chat app and its coding agent in one choice ("Claude.ai / Claude
   Code", "ChatGPT / Codex") do not count: they do not say which of the two was used. Of the {len(vcl_window)}
   projects listed in the window, {vcl_any} carry some agent label; {vcl} carry an unambiguous one and are kept.

The builders' own galleries were checked first: Lovable's Discover page and v0's community list templates, which the
protocol does not admit, without launch dates; Bolt and Replit show no public dated gallery; madewithbolt.com has no
project dated after July 2025.

**Launch date checked against the address.** A showcase gives the day a product was listed, which can be long after
it was launched. So a product of stratum 3 is kept only if the domain's registration date by RDAP, for an address on
its own domain whose registration RDAP gives, or else the first Wayback Machine capture of its address (CDX), is
1 September 2026 or later
(`collect/address_dates.py`, results in `collect/address_dates.jsonl`); on a shared host (a subdomain of
lovable.app, vercel.app, github.io and the like) only the first capture of the address itself counts. An address
with neither date has no public trace before the window and is kept. The dates and their source are written in
`evidence`. Of the {by['3-showcase']} candidates kept, {s3_trace['dated']} have a date on or after 1 September 2026
and {s3_trace['no date']} have neither date.

## Rows that `freeze_sample.py` leaves out

The tool keeps one row per address (the earliest launched) across strata, and drops rows without a date in the
window, evidence, address or stratum; its count is in `pool-digest.txt`.

## Raw downloads

| File | Bytes | SHA-256 |
|---|---|---|
{raw_lines}

`f27_new_day1.tsv.gz` and `f27_new_rest.tsv.gz` are the first run of `gha_new.py` (the first with a lower id bound,
for the trial on 1 October), `f27_new_fill.tsv.gz` the run that filled the hours without push events; `s2_hits.json.gz`
is every post the Show HN queries returned; `vcl_projects.json.gz` is `https://vibecodinglist.com/api/projects?limit=5000`
as fetched on 26 December 2026; `mwl_pages.jsonl.gz` holds every madewithlovable.com project page read for stratum 3 (address, time
of the fetch, status and the full HTML), fetched again on 26 December 2026 after the pool closed so the pages behind
`s3_rows.jsonl` are kept; `s1_repo_ids.tsv` keeps the GitHub repository id of every stratum 1 address.
"""
import textwrap  # noqa: E402
fixed = []
for line in text.split("\n"):   # wrap prose lines that the filled-in numbers made long; tables stay as they are
    if len(line) > 118 and not line.startswith("|"):
        ind = " " * (len(line) - len(line.lstrip()))
        fixed += textwrap.wrap(line.strip(), 118, initial_indent=ind, subsequent_indent=ind, break_on_hyphens=False)
    else:
        fixed.append(line)
text = "\n".join(fixed)
open(out, "w", encoding="utf-8").write(text)
print("written", out)
