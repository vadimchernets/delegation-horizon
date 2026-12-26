# F27 candidates: how they were found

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
| 1-github | 557 |
| 2-launch-site | 160 |
| 3-showcase | 101 |
| all | 818 |

| Stratum and source | Candidates |
|---|---|
| 1-github / GH Archive push events, agent branch | 544 |
| 2-launch-site / Show HN (hn.algolia.com) | 160 |
| 3-showcase / madewithlovable.com | 51 |
| 3-showcase / vibecodinglist.com | 50 |
| 1-github / GitHub commit search | 11 |
| 1-github / GH Archive push events, trial without the branch condition | 2 |

Rules across strata (`collect/build_candidates.py`): one row per site in every stratum, the earliest launched (one per
host, `www` not counting; on github.com, a user's github.io site, apps.apple.com and play.google.com one per address);
one row per GitHub repository (two addresses that GitHub answers with one repository id, because the repository was
moved or renamed, are one product, and the address GitHub gives now is kept: `collect/s1_repo_ids.tsv`, read through
the GitHub API on 26 December 2026); an automated mirror of another repository is not a product (the owner
`actions-marketplace-validations` copies GitHub Marketplace actions); rows read by hand as not products (a login wall
listed by a showcase, two listings that advertise betting brands, a video), each with the words that show it in
`collect/build_dropped.tsv`; in stratum 3, for an address on its own domain the domain's registration date by RDAP
when RDAP gives it, otherwise the first Wayback capture of the address, on or after 1 September 2026 (a capture older
than the domain's registration is of an earlier owner). Stores of apps and extensions (Chrome Web Store, Visual Studio
Marketplace and the like) and a user's site on github.io, itch.io or neocities.org count one row per address. Rows of
one address and one day are ordered by every column, so the order of the input files changes nothing. Duplicates
across strata were also looked for by product name and by a repository name that matches another row's host: the rows
that share a name are different products (different owners, histories and descriptions), so none is left out on that
ground.

| Stratum | Left out by the rules across strata | Rows |
|---|---|---|
| 1-github | not a product: an automated mirror of another repository | 1 |
| 1-github | same GitHub repository as another row (one repository id) | 2 |
| 2-launch-site | not a product, read by hand (a login wall, a betting advertisement, a video; reasons in build_dropped.tsv) | 2 |
| 2-launch-site | same address as an earlier row | 2 |
| 2-launch-site | same site as an earlier row | 1 |
| 3-showcase | not a product, read by hand (a login wall, a betting advertisement, a video; reasons in build_dropped.tsv) | 3 |
| 3-showcase | stratum 3, no date of the address on or after 2026-09-01 | 100 |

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
   (`collect/s1_github.py`). GitHub's secondary rate limit on commit search held it to 41 queries of the
   planned passes (`collect/s1_search.jsonl` lists each query and the repositories it returned); the repositories of
   the first 7 queries were checked, and the others were left unchecked once route 2 gave more.
2. GH Archive (data.gharchive.org): the repositories with a repository id above the first id of 1 October 2026
   (1,398,500,000) that were pushed to in the hours read and in which a branch named `claude/`, `codex/`, `copilot/`
   or `cursor/` was created in those hours (`collect/gha_new.py`, `collect/s1_gha_check.py`). GH Archive push events
   no longer carry commit messages, and a branch opened by an agent is the trace they still carry. A trial on every
   new repository pushed to on 1 October, without the branch condition, kept 2 of 354.

   **Coverage.** Two hours of each day are read: 04 and 16 UTC. GH Archive's files for many hours of the window carry
   no push events at all (the events of those hours were not archived; the other event types are there), so for
   such an hour the next hour of the same day that carries push events is read instead (04, 05, ... 23, 00, ... 03,
   skipping an hour already used that day). A first run read hours 04 and 16; a second run of `gha_new.py` filled
   every hour of the first that held no push events. Every hour read is in `collect/gha_hours.tsv`
   (with its count of push events for the hours of the second run; the first run kept no count). Of the 87 days of the
   window, 70 are covered by two hours, 0 by one, and
   17 by none, because no hour of the day carries push events in GH Archive
   (2026-10-07, 2026-10-15, 2026-10-16, 2026-10-17, 2026-10-27, 2026-10-28, 2026-10-29, 2026-10-30, 2026-10-31,
   2026-11-01, 2026-11-07, 2026-11-10, 2026-11-28, 2026-11-29, 2026-12-12, 2026-12-19, 2026-12-20); 66 of the 140
   hours used are 04 or 16 UTC.

**What the stratum leans towards.** Of the 557 repositories of stratum 1, 447 were launched in October, 64 in November
and 46 in December: GH Archive's push events of the window hold far fewer new repositories with an agent branch after
late October, though as many hours were read. A stream of events read for two hours a day finds a repository more
readily the more it is pushed to, so the stratum leans towards busy repositories: the median count of commits is 269
for the GH Archive routes and 30 for commit search. The first-month share of trailers is read from at most 500 commits
of the first 30 days, the latest of them (five pages of the GitHub API); 170 repositories reached that cap, and for
them the share is of those 500. 53 repositories were launched after 26 November 2026, so their first 30 days were not
over on the day of the check. The scorecard reports the share of stratum 1 by month of launch beside the others
(`tools/f27_score.py`).

| Route | Repositories checked | Pass the rule |
|---|---|---|
| commit search | 369 | 12 |
| GH Archive, trial without the branch condition | 354 | 2 |
| GH Archive, agent branch | 1446 | 546 |

| Result of the check | Repositories |
|---|---|
| under half of first-month commits carry a trailer | 593 |
| pass the rule (before the rules across strata) | 560 |
| gone | 452 |
| created outside window | 353 |
| fork or template | 86 |
| fewer than five commits | 43 |
| name or description says template/tutorial/exercise | 42 |
| first commit outside window | 28 |
| fewer than five commits in first month | 12 |

**Repositories already gone.** A repository deleted between its launch and the day of the check (26 December 2026)
cannot enter stratum 1, so the stratum is drawn from products that survived to that day; strata 2 and 3 were collected
without any check of whether the product still answers, so products already dead on 26 December 2026 can be in them,
and the correction below is for stratum 1 only. Of the 1800 repositories found through GH Archive and checked, 452 no
longer existed on GitHub on the day of the check: 208 of the 1446 of the agent-branch route, of whose 1238 existing
repositories 546 pass the rule, and 244 of the 354 of the trial without the branch condition, of whose 110 existing
repositories 2 pass it. The 369 repositories of commit search were found by searching repositories that still existed,
so that route has no count of the deleted. Their eligibility cannot be checked any more. The registration of the pool
fixes three sensitivity lines, reported beside the share that decides F27 and not changing it: stratum 1's retired
share becomes (G + 557 x r1) / (G + 557), where r1 is the retired share of the stratum 1 sample, with G = 96 (the
deleted repositories expected to pass the rule: 208 x 546/1238 + 244 x 2/110 = 96.2, each route at the rate of its
existing repositories) and with G = 208 (every deleted repository of the agent-branch route; the trial's deleted
repositories, of which about 4 would pass at its rate, are inside the margin), with a third line at G = 452, every
deleted repository found, as the extreme.

## Stratum 2: launch sites, the maker's own words

Hacker News "Show HN" posts of the window, found through the Algolia HN API (`hn.algolia.com/api/v1/search_by_date`,
`tags=show_hn`) with the terms listed in `collect/s2_showhn.py` (names of coding agents and agent app builders,
"vibe coded", "coding agent"): 6939 posts (`collect/raw/s2_hits.json.gz`). A post is kept when a sentence of
its title or text by the maker says the product was built, written or coded with or by a coding agent or an agent
app builder, or that it was vibe-coded; the sentence is quoted in `evidence` with the link to the post. A sentence
that says only that the product was built "with the help of" an agent or model, with no word about code (code,
coded, coding, codebase, vibe-coded, programming), is not such a claim: 2 posts are left out by this rule. The
product's address is the post's link, or the first link in its text; posts that link only to a social post or a
video are left out. Every kept sentence was read; 33 whose sentence is
not such a claim are left out by hand (`collect/s2_manual_drop.tsv`). Kept by `s2_showhn.py`: 165 rows. A
Wayback Machine capture of the product's address before 1 September 2026 is noted in `evidence` and does not leave
the product out (13 of the 160 candidates of the stratum). Product Hunt was not collected:
its API needs a developer token and its pages do not serve scripts (protocol, deviation 5).

## Stratum 3: showcases of products made with agent builders

Both sources are public showcases run by third parties, not by the builders (protocol, deviation 6).

1. madewithlovable.com, the public gallery of products made with Lovable: every project page whose sitemap date is
   in the window; launched is the page's publication date (`datePublished`), the address is the product's link
   (`collect/s3_showcase.py`). Pages read: 140; kept 102; left out: no address 19, outside window 19.
2. vibecodinglist.com, the public gallery of products listed with the tools they were made with (field `aiTools`,
   `collect/raw/vcl_projects.json.gz`): every approved public project listed in the window (`createdAt`), not a
   prototype, at least one of whose labels names a coding agent or an agent app builder alone (`collect/s3_vcl.py`).
   The site's glued labels that join a company's chat app and its coding agent in one choice ("Claude.ai / Claude
   Code", "ChatGPT / Codex") do not count: they do not say which of the two was used. Of the 1091
   projects listed in the window, 450 carry some agent label; 102 carry an unambiguous one and are kept.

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
`evidence`. Of the 101 candidates kept, 82 have a date on or after 1 September 2026
and 19 have neither date.

## Rows that `freeze_sample.py` leaves out

The tool keeps one row per address (the earliest launched) across strata, and drops rows without a date in the
window, evidence, address or stratum; its count is in `pool-digest.txt`.

## Raw downloads

| File | Bytes | SHA-256 |
|---|---|---|
| `collect/raw/f27_new_day1.tsv.gz` | 544,824 | `a3fee8e30b30db5e8dc1dd711c614c0564173388be79001f669d7387ff7e9221` |
| `collect/raw/f27_new_fill.tsv.gz` | 4,878,479 | `884a2b7fadc6dceab800690f555dbdecfa903875fc8e794419e5479cb444f069` |
| `collect/raw/f27_new_rest.tsv.gz` | 12,174,271 | `35191f766a57270926bdcceec5cf0fbf16bc20b7a72e105f6e50412fc563ed0e` |
| `collect/raw/mwl_pages.jsonl.gz` | 1,745,360 | `edbdddf4b41c4e4c3706edca727fd730d5af2c82b4e36304846c35a8f35adad4` |
| `collect/raw/s2_hits.json.gz` | 2,863,685 | `a19e751e98321f47e54a82ef64c195ee99cde4014cd36d11d312e3a931b4efa8` |
| `collect/raw/vcl_projects.json.gz` | 891,349 | `655844704ed6653a1a2ff03b54529b01842342573b6fa4b8992d52ea4dd791d9` |

`f27_new_day1.tsv.gz` and `f27_new_rest.tsv.gz` are the first run of `gha_new.py` (the first with a lower id bound,
for the trial on 1 October), `f27_new_fill.tsv.gz` the run that filled the hours without push events;
`s2_hits.json.gz`
is every post the Show HN queries returned; `vcl_projects.json.gz` is
`https://vibecodinglist.com/api/projects?limit=5000`
as fetched on 26 December 2026; `mwl_pages.jsonl.gz` holds every madewithlovable.com project page read for stratum 3
(address, time
of the fetch, status and the full HTML), fetched again on 26 December 2026 after the pool closed so the pages behind
`s3_rows.jsonl` are kept; `s1_repo_ids.tsv` keeps the GitHub repository id of every stratum 1 address.
