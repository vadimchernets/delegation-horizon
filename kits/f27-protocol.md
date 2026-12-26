# The F27 sample: the protocol as fixed on 26 December 2026

*Fixed on 26 December 2026 from `kits/f27-sample.md` (repository commit 1dab3e5), after the candidates were collected
and before the pool digest is registered and the key of the draw exists. The defaults of the table below hold except
where a deviation listed here changes or makes them precise; each deviation is also marked in the table. Every rule
below, including how the verdict of 31 December 2028 is computed, is registered with the pool, before the sample
exists and before any product of it has been checked for liveness.*

## Deviations from `kits/f27-sample.md` and from the words of F27

1. **Seal: OSF registrations with the files attached, a git tag and Software Heritage, instead of Zenodo.** F27's words say "frozen on Zenodo". The sample is sealed by the annotated
   tag `f27-sample-2026` of this repository, whose message carries the SHA-256 of each sealed file, and by the
   registration of those hashes on OSF (step 6 and the row "Where the sample is sealed"). Why: the Zenodo account
   that held the series' deposits is closed, and its records are no longer available (repository commit 1dab3e5), so
   a new deposit there cannot be made or kept. The seal a scorecard checks was never the deposit: it is the SHA-256
   registered on OSF, which cannot be changed. A git tag names one commit, the commit names the exact bytes of every
   file by hash, and the tag message repeats the SHA-256 of each sealed file, so anyone can check the files against
   the OSF registration without trusting the host; a comment on the registration VW6P9 records the tag, and after the
   push the tag is saved in Software Heritage, whose identifier (SWHID) is added to the sealing registration. The
   sealed files themselves (the sample, the candidates file, this protocol, `tools/freeze_sample.py`,
   `tools/liveness.py`, `tools/f27_score.py` and the printed outputs) are attached to the OSF registrations, which
   keep them unchanged. F27's condition, a sample frozen by 31 December 2026, is met by the OSF registration of the
   hashes before that date. This deviation is registered before the key of the draw exists, so it cannot depend on
   which products are drawn. If the sealing registration is not public by 31 December 2026 23:59 UTC, the authors
   record F27 as unresolved under its own clause.
2. **The protocol is registered after collection, not before it** (step 1 asked for it before). The candidates were
   collected on 26 December 2026; the rules each stratum applied are written in `f27/COLLECTION.md` and in the
   scripts of `f27/collect/`, and are registered with this protocol and the pool digest before the beacon round
   exists. No product's key could be known while collecting, whatever the order of these steps.
3. **The pool closed on 26 December 2026.** Products launched 27 to 31 December 2026 are not in the pool, though
   F27's window runs to 31 December; every stratum applies the window 1 October to 26 December 2026.
4. **Stratum 1 also found repositories through GH Archive.** GitHub's commit search, the route of step 2, was held
   by its rate limit to a few dozen queries. Repositories were also found in GH Archive push events: repositories
   created in the window in which a branch named `claude/`, `codex/`, `copilot/` or `cursor/` was created (two hours
   of each day for which GH Archive holds push events; `f27/COLLECTION.md` gives the hours and the days it lacks).
   The branch only finds a repository to check: every repository of either route is kept or left out by the same
   rule of the table (at least half of its first-month commits carry a trailer of `predictions/resolve/F30.md`).
   Repositories deleted before the check (26 December 2026) cannot be checked and are not in the pool; their number,
   route by route, is in `f27/COLLECTION.md`, and deviation 11 fixes three sensitivity lines of the final share for
   them.
5. **Stratum 2 is Show HN only.** Product Hunt was not collected: its API needs a developer token and its pages do
   not serve scripts. A post whose claim is only "built with the help of" an agent or model, with no word about code
   in the sentence (code, coded, coding, codebase, vibe-coded, programming), is left out: it says that the agent
   helped, not that it built the product. A Wayback Machine capture of the product's address before 1 September 2026
   is noted in `evidence` and does not leave the product out.
6. **Stratum 3 comes from third-party showcases, disclosed as such.** The builders' own galleries (Lovable's
   Discover page, v0's community) list templates without launch dates, and Bolt and Replit show no dated public
   gallery, so stratum 3 is drawn from two public showcases run by others: madewithlovable.com (products made with
   Lovable) and vibecodinglist.com (products listed with the coding agent or builder they were made with). Two rules
   make "made with the builder" and "launched in the window" checkable from `evidence`:
   - **The label is unambiguous.** A vibecodinglist.com product is kept only when at least one of its labels names
     a coding agent or an agent app builder alone (Cursor, Lovable, Google AI Studio, GitHub Copilot, Antigravity,
     Gemini CLI, OpenCode, Replit, v0, Base44, Devin, Kiro and the like). The site's glued labels that join a
     company's chat app and its coding agent in one choice ("Claude.ai / Claude Code", "ChatGPT / Codex") do not say
     which of the two was used and do not count.
   - **The address is new.** For an address on its own domain, the domain's registration date by RDAP, when RDAP
     gives it, must be 1 September 2026 or later (a Wayback capture older than the registration is of an earlier
     owner); otherwise the first Wayback Machine capture of the product's address (CDX) must be; on a shared host
     (a subdomain of lovable.app, vercel.app, github.io and the like) only the first capture of the address itself
     counts. An address with neither date has no public trace before the window and is kept. The dates and their
     source are in `evidence`.
7. **One row per site and per product, in every stratum.** Among rows of one host (`www` does not count) the earliest
   launched is kept; on github.com, a user's site on github.io, itch.io or neocities.org, the app stores and the
   stores of browser and editor extensions, which hold many products under one host, one row per address. Two GitHub addresses that GitHub answers with one repository id (a
   repository moved or renamed) are one product, and the address GitHub gives now is kept
   (`f27/collect/s1_repo_ids.tsv`, read on 26 December 2026). An automated mirror of another repository is not a
   product, and so are four rows read by hand, each with the words that show it in
   `f27/collect/build_dropped.tsv`: a login wall that a showcase listed, two listings that advertise betting brands,
   and a video. Rows of one address and one day are ordered by every column, so the order of the candidates file never
   decides which row stays (`tools/freeze_sample.py` and `f27/collect/build_candidates.py`). Rows that share a product
   name across strata were compared by hand and are different products (`f27/COLLECTION.md`).
8. **Size: 101 per stratum, 303 in all** (the default asked for 100 per stratum, "more if collection allows, the
   same number in each stratum"). The rule fixed before the draw: 150 per stratum if every stratum has at least 150
   eligible candidates, otherwise the size of the smallest stratum, and never fewer than 100. The pool holds 557
   eligible candidates in stratum 1, 160 in stratum 2 and 101 in stratum 3, so every candidate of stratum 3 is in the
   sample (stratum 3 is a census of its admitted pool), and the draw chooses in strata 1 and 2: a candidate's chance
   of being drawn is 101/557 in stratum 1, 101/160 in stratum 2 and 1 in stratum 3. A drawn product is never
   replaced, whatever its later state. Step 2 asked to collect at least 150 per stratum; stratum 3 has
   fewer, because its two rules (deviation 6) leave out the products the showcases cannot show to be new or made with
   an agent.
9. **The beacon round** is the round named in the registration of the pool digest, published no earlier than
   24 hours and 10 minutes after that registration (the default said "the first round published at least 24 hours
   after"; a round named in advance can be checked by anyone, the first round after a moment depends on when the
   registration went through). If the registration's `date_registered` (OSF API) is later than the named round's
   time minus 24 hours and 10 minutes, the key is instead, by this rule and no later choice, the first round whose
   time is no earlier than `date_registered` plus 24 hours and 10 minutes, rounded up to the next 00:00, 06:00, 12:00
   or 18:00 UTC; round = (time - 1595431050) / 30 + 1. If the round so named is never published, the key is the
   first round published after it. The round's JSON, with its signature, is fetched from two independent relays
   (`api.drand.sh` and `drand.cloudflare.com`), compared and kept with the sample; on the default chain the
   randomness is the SHA-256 of the signature, and any drand client checks the signature against the chain's public
   key.
10. **"Retired" made precise.** F27's words, "unreachable or not updated for 12 months", are applied by the rules of
    the section "Retired on 31 December 2028: the rule and the hand check" below, fixed now so that no judgment is
    left for the scoring date: what counts as an update of a product outside GitHub, what a page that answers but is
    not the product counts as, how unreachability is confirmed, and that a row still unresolved after the hand check
    counts as retired for the verdict.
11. **The verdict and every reported number are fixed now** (section "How the verdict is computed"), with the
    script that computes them (`tools/f27_score.py`) and a closed list of sensitivity lines, all reported whatever
    the outcome.

*Paper: Section 11.4 and Table A6 (prediction F27, agent-built products outlive the forecast).*
*For: whoever collects and freezes the F27 sample before 31 December 2026, and anyone who checks the scorecards.*

F27 is registered with a date that falls before its first check. Its frozen words (`predictions/predictions.csv`):
"A sample of at least 300 public products built mainly with coding agents, launched October to December 2026,
frozen on Zenodo by 31 December 2026; liveness checked by the companion script. Came true if fewer than 50% are
retired (unreachable or not updated for 12 months) on 31 December 2028." It is unresolved if "the sample was not
frozen by 31 December 2026", and its fallback source is "Wayback Machine snapshots of each product". The forecast
it bets against is Gartner's: 60% of vibe-coded applications retired by 2028 (Tyagi, 2026).

## What the registration leaves open, and the default taken here

Each line is one decision; a line changed or made precise by a deviation above names it.

| Question | Default | Why |
|---|---|---|
| Where candidates come from (deviations 3 to 7) | Three strata: (1) public GitHub repositories created in the window whose commits carry an agent trailer of `predictions/resolve/F30.md`; (2) products launched in the window on a public launch site (Product Hunt, Show HN) whose makers say they were built with a coding agent or an agent app builder; (3) products published in the window in the public showcase of an agent app builder | Three routes by which agent-built products reach the public; no single source holds them all |
| Built mainly with coding agents (deviations 5 and 6) | (1) at least half of the repository's commits in its first month carry a trailer; (2) the maker's own words on the launch page, quoted in `evidence` ("with the help of" only with a word about code); (3) the showcase presents the product as made with the builder, by an unambiguous label | One rule per stratum that someone else can check from the evidence column |
| Launched (deviations 3 and 6) | (1) the date of the first commit; (2) the launch date on the launch site; (3) the date the showcase gives, for an address first captured, or whose own domain was registered, on or after 1 September 2026; window 1 October to 26 December 2026 | The earliest public date of each route |
| What is not a product (deviation 7) | Forks, templates and starter kits; automated mirrors of another repository; repositories with fewer than five commits; tutorials and course exercises; products of the paper's author; a second row of the same site or of the same GitHub repository | They were never released for users to rely on, or are one product counted twice |
| Key of the draw (deviation 9) | Commit, then reveal: the SHA-256 of the closed pool of eligible candidates (`--digest`) is registered on OSF first; the key is then the randomness of a public beacon round, drand's default chain (League of Entropy, https://docs.drand.love): the round named in that registration, published no earlier than 24 hours and 10 minutes after it (deviation 9 gives the rule if the registration is late); the file of the pool lines (`--lines`) is registered with the digest, and the keys of every candidate (`--keys`) are sealed with the sample | Nobody can know a product's key while collecting, so nobody can pick which products are drawn, and a list changed after the registration no longer matches the registered digest; election audits draw their samples the same way (a public seed after the manifest is published) |
| Size (deviation 8) | 101 per stratum, 303 in all: 150 per stratum if every stratum has at least 150 eligible candidates, otherwise the size of the smallest stratum, never fewer than 100 (F27's minimum is 300 in all) | F27's minimum; equal strata keep one route from outweighing the others |
| Where the sample is sealed (deviation 1) | The tag `f27-sample-2026` of github.com/vadimchernets/delegation-horizon on the commit that adds the sample, the candidates file, this protocol, the keys of the draw, the baseline of the sample and the printed outputs under `f27/`; the tag message lists the SHA-256 of each and of the three scripts; the hashes are registered on OSF with the files attached, and a comment on the registration VW6P9 gives the tag, its commit and the hashes | The Zenodo account is closed; the OSF registration of the hashes, which cannot be changed, is what a scorecard checks, and a git commit fixes the bytes by hash |
| Retired on 31 December 2028 (deviation 10) | `tools/liveness.py` (SHA-256 registered with the pool) with its default of 12 calendar months, then the hand check, by the rules of the section below: unreachable (404, 410, 451, no server after the retries and the three passes, a platform's page for a deleted project, a parked domain, a redirect to a platform's own site or to another product), or not updated for 12 months (a GitHub repository with no commit in the 12 calendar months up to the scoring date; outside GitHub, no update by the rule below); being archived is written in its own column and does not retire a product. A row still unresolved after the hand check counts as retired for the verdict | F27's words, "unreachable or not updated for 12 months", and its fallback source |

## Steps

1. **Fix the protocol before collecting.** Copy this file, confirm or change each default, date it, hash it
   (`shasum -a 256 f27-protocol.md`) and register it on OSF as an addition to the registration: Appendix D says
   that anything added later is registered separately and carries its own date.
2. **Collect candidates** into one CSV with the columns `name`, `url`, `stratum`, `launched` (YYYY-MM-DD) and
   `evidence`, plus any others you keep (for example how the product was found). Collect more than you draw: at
   least 150 per stratum.
   - Stratum 1, without cost: GitHub's commit search, one query per day of the window and per trailer of F30
     (for example `"Co-Authored-By: Claude" committer-date:2026-10-01..2026-10-01`), since one query returns at
     most 1,000 results. Keep repositories created in the window that pass the rules above, and put the share of
     commits with a trailer in `evidence`.
   - Stratum 2: Product Hunt's daily lists and Hacker News "Show HN" posts of the window. Keep a product when its
     maker says it was built with a coding agent or an agent app builder, and quote the words in `evidence`.
   - Stratum 3: the public showcases or galleries of agent app builders, products dated in the window.
3. **Close the pool and register its digest:**

   ```sh
   python3 tools/freeze_sample.py f27/candidates.csv --digest --lines f27/pool-lines.txt
   ```

   It leaves out every row the protocol does not admit, says how many and why, and prints the pool digest, the
   SHA-256 of the candidates file, of `freeze_sample.py` and of `liveness.py`; `f27/pool-lines.txt` holds the exact
   lines whose SHA-256 is the digest. Register these hashes on OSF with the SHA-256 of `tools/f27_score.py`, of this
   protocol and of `f27/MANIFEST.sha256` (the SHA-256 of every collection script, raw download and list of left-out
   rows), with the files attached, and name in the same registration the drand round that will give the key.
4. **Draw, once that round is published** (its randomness is at `https://api.drand.sh/public/<round>`, and the same
   at `https://drand.cloudflare.com/public/<round>`; the two must agree):

   ```sh
   python3 tools/freeze_sample.py f27/candidates.csv --beacon <randomness of the round> --per-stratum 101 --out f27/f27-sample.csv --keys f27/draw-keys.csv
   ```

   It keeps one row per product, written one way, draws by the key, writes the key and rank of every eligible
   candidate and prints the SHA-256 of the sample.
5. **Baseline of the sample, the same day, before sealing:**

   ```sh
   python3 tools/liveness.py f27/f27-sample.csv --out f27/baseline-<date of the draw>.csv --as-of <date of the draw>
   ```

   and a Save Page Now copy in the Wayback Machine of every address of the sample (its address and the time are
   written in `f27/baseline-archive.csv`). The baseline gives, for each address, the status, the final address after
   redirects, the page's title and the SHA-256 of its visible text: the state of December 2026 that the hand check of
   2028 compares with, and the proof that a domain of 2028 is still the product that was drawn. It is taken after the
   draw, so it cannot change which products are drawn.
6. **Seal by 31 December 2026:** commit the sample, the keys, the baseline, the drand JSON and the printed outputs
   under `f27/`, tag the commit `f27-sample-2026` with a message that lists the SHA-256 of each of them, of the
   candidates file, of this protocol and of the three scripts, and push the commit and the tag. Register on OSF, in
   the same week and no later than 31 December 2026, the same SHA-256 with the tag and its commit, the files attached
   (a registration of its own, linked to VW6P9, as in steps 1 and 3), and add a comment on the registration VW6P9
   that gives the tag, its commit and the hashes. A tag can be moved by whoever holds the repository; the OSF
   registration cannot be changed, so it is the registered hash, not the tag alone, that a scorecard checks against.
7. **Every month to January 2029**, the workflow `.github/workflows/archive-sources.yml` asks the Wayback Machine to
   save every address of the sample outside GitHub (a repository is dated by its commits), trying again when the
   save service refuses, and commits the dated list with the result of each save (`f27/archive-log/`), so the hand
   check of 2028 has a capture inside the 12 months for each product, whether or not anyone else archived it.
8. **On every scoring date** (the scorecard of October 2027, and 31 December 2028 for the verdict):

   ```sh
   python3 tools/freeze_sample.py --check f27/f27-sample.csv --sha256 <the hash registered in step 6>
   GITHUB_TOKEN=<optional> python3 tools/liveness.py f27/f27-sample.csv --out f27/liveness-2028-12-31.csv --as-of 2028-12-31
   python3 tools/liveness.py f27/f27-sample.csv --out f27/liveness-2028-12-31-b.csv --as-of 2028-12-31 --recheck f27/liveness-2028-12-31.csv
   python3 tools/liveness.py f27/f27-sample.csv --out f27/liveness-2029-01-07.csv --as-of 2028-12-31 --recheck f27/liveness-2028-12-31-b.csv
   python3 tools/f27_score.py f27/hand-check-2028-12-31.csv --sample f27/f27-sample.csv --sha256 <the hash registered in step 6> --pool f27/candidates.csv
   ```

   The second pass runs at least four hours after the first and the third seven days later; each checks again only
   the rows that were not alive, so a free host's slow start or a day of outages does not retire a product. Without a
   token GitHub allows 60 calls an hour, and the script waits for each reset; a token raises the limit to 5,000. Then
   do the hand check (section below) of every row the script did not decide for good and of every address outside
   GitHub, and write its result in `f27/hand-check-2028-12-31.csv`, which `f27_score.py` reads. Keep every dated
   output: the series of files is the evidence. If the script runs after the scoring date, a repository pushed after
   it is decided by its latest commit up to that date (column `last_commit_as_of`).

## Retired on 31 December 2028: the rule and the hand check

Fixed now, applied as written on the scoring date (as_of), whatever the result:

- **Unreachable.** The address answers 404, 410 or 451, or no server answers, in each of the three passes of step 8;
  or it answers with a page that is not the product: a hosting platform's page for a deleted or suspended project,
  a parked domain or a domain offered for sale, a redirect to a platform's or builder's own site, or a redirect to
  another domain that the hand check finds is not the same product. A redirect to the same product under a new
  address is followed, and the new address is judged by the same rules. An app removed from its store is
  unreachable. `tools/liveness.py` marks the cases it can see (column `note`); the hand check confirms each of them.
- **The 12 months** are calendar months: from the same day a year before as_of to as_of, both included (for the
  verdict, 31 December 2027 to 31 December 2028; 2028 is a leap year, so this is 367 days, not 365).
- **Not updated for 12 months, GitHub.** No commit inside the 12 months: `pushed_at`, or, when the repository was
  pushed after as_of, the latest commit up to as_of.
- **Not updated for 12 months, outside GitHub.** The product is updated within the 12 months if at least one of these
  is true, checked in this order:
  1. a dated release, changelog entry, version or post of the product, dated inside the 12 months, on its own pages,
     its store listing (an app store's "updated" date counts) or its package registry (a CLI or library: a release
     on npm, PyPI, crates.io and the like counts);
  2. a public repository linked from the product's pages received a commit inside those 12 months;
  3. the visible text of the product's page (the text `tools/liveness.py` hashes: title and text, scripts, styles and
     tags left out, digits left out, whitespace made single) in the Wayback Machine capture nearest to as_of differs
     from that of the capture nearest to the first day of the 12 months, both captures inside the 12 months (the
     monthly captures of step 7 and the baseline of step 5 make them exist). For a page whose text is drawn by
     JavaScript (a single-page app, whose HTML text barely changes), a change of its list of scripts and
     stylesheets between the same two captures (`assets_sha256`) is a new build, and counts as an update.
  A capture alone is not an update, and neither is a change that the maker did not make: the date or weekday in
  words, counters, third-party feeds, comments or reviews by users, a copyright year alone, a consent banner. A page behind a login is reachable; its public pages and the rules above decide
  whether it was updated. A product finished on purpose and left as it is counts by F27's words: not updated, so
  retired. A product taken over by another owner and still the same product is judged as before; a domain that now
  serves something else is unreachable. When none of the three holds, the product is not updated, and retired. When the
  captures needed for (3) do not exist and neither (1) nor (2) holds, the row is unresolved.
- **GitHub, which branch.** `pushed_at` counts a push to any branch; when the script runs after as_of, the commits
  of the default branch up to as_of decide, and the hand check looks at the other branches of a repository that this
  makes retired.
- **The hand check.** Two independent coders, independent of each other and of the makers of the products, decide each row the script did not decide for good, and every address
  outside GitHub, each on their own, without seeing the other's decision or any running share. Each fills one form
  per row (decision, rule applied, the evidence with its address or capture), and the forms are published with the
  scorecard, together with `f27/hand-check-2028-12-31.csv` (the liveness output with the columns `alive`,
  `retired_by`, `evidence_ok`, `rule`, `evidence`, `coder_a`, `coder_b` added). A disagreement between rules is
  settled by their order (the first rule that holds decides); a disagreement that the order does not settle (both
  coders apply the same rule and differ) makes the row unresolved. Settled rows are marked; Cohen's kappa of the two coders is reported (`tools/kappa.py`).
- **Unresolved.** A row that the hand check still cannot decide is listed by name with the reason, and counts as
  retired for the verdict. Archived repositories are alive if updated (F27's words do not name archiving) and are
  counted retired in a sensitivity line.

## How the verdict is computed

The estimand: the share of the 303 drawn products retired on 31 December 2028, among products launched 1 October to
26 December 2026 and findable by the three registered routes in the registered hours (`f27/COLLECTION.md`: GH
Archive read for two hours a day with 17 days missing, 41 commit search queries, Show HN only, two showcases), each
route weighted equally. F27's words ask for "a sample"; the sample is random within this pool and makes no claim to
cover every agent-built product of the quarter.

`tools/f27_score.py`, registered with the pool, reads the hand-checked file and prints:

- **The verdict.** F27 came true if fewer than half of the 303 are retired with every unresolved row counted as
  retired (retired plus unresolved at most 151); otherwise it did not come true. Nothing else decides.
- **The shares.** Retired over 303 (lower bound), retired plus unresolved over 303 (the deciding share), and retired
  over the decided rows; per stratum the counts of retired, alive and unresolved, the deciding share and its 95%
  Wilson interval; the counts by source (GH Archive, commit search, Show HN, each showcase). With 101 per stratum
  the overall share is the mean of the three strata's shares. The script scores only the frozen sample: it refuses
  a file whose addresses, strata or frozen columns differ from the registered sample, row for row.
- **The comparison with Gartner.** Gartner's forecast, as summarised by Tray.ai, is that "by 2028, 60% of vibe-coded
  applications will be retired" (Tyagi, 2026, Gartner document 8068765; Tray.ai page archived on 9 October 2026:
  https://web.archive.org/web/20261009104106/https://tray.ai/guides/gartner-govern-vibe-coding/). "By 2028" is read
  as by 31 December 2028; Gartner gives no public operational meaning of "retired", so F27 fixes its own. What is
  compared: Gartner speaks of applications retired because they fail to deliver business value, mostly in companies;
  F27 measures whether public products launched by their makers are still reachable and updated. F27 is therefore
  not an estimate of Gartner's rate: the 60% is the public benchmark F27 is set against, and the scorecard says so.
  The forecast is one-sided: F27 coming true (under 50%) means that, on F27's own measure and for this population,
  far fewer products are retired than Gartner's 60%; F27 not coming true does not confirm Gartner's figure. A deciding share from 50% to 60% is reported as "F27 did not come true; the
  share is below Gartner's 60%, for a narrower population than Gartner's".
- **Sensitivity lines**, a closed list, all printed whatever the outcome, none changing the verdict: S1 stratum 1
  corrected for the repositories deleted before the pool closed, (G + 557 x r1) / (G + 557) with G = 96 (the deleted
  repositories expected to pass the rule, route by route) and G = 208 (every deleted repository of the agent-branch
  route), and G = 452 (every deleted repository found, the extreme); S2 unresolved rows counted alive; S3 archived repositories counted retired; S4 without the rows flagged on
  launch (stratum 2: a Wayback capture of the address before 1 September 2026; stratum 3: neither a capture nor a
  registration date, or a capture of the address older than the registration of its domain); a note is printed when
  the unresolved rows alone decide the verdict, and the authors work to keep them few (the monthly captures, the
  baseline); S5 unreachable only, staleness left aside and unresolved rows not counted; S6 strata weighted by the size of their pools
  (557, 160, 101); S7 without the rows whose evidence fails the re-check below. Beside these, `tools/liveness.py`
  alone, without the hand check, is run over the whole pool and over the sample, and the two automatic shares are
  reported side by side as a check of the draw.

## Commitments from the registration of the pool to the verdict

- No candidate was checked for liveness before the draw: the only data on the products are those of collection
  (stratum 1 repositories existed on 26 December 2026 by construction). The size rule was fixed before the digest
  was registered and before any data on outcomes existed.
- After the draw, two independent coders re-check the evidence column of the 303 drawn rows against the rule of
  their stratum (forms published); a row whose evidence fails stays in the sample and is left out only in S7.
- Nobody of the authors contacts the makers of drawn products about their products, contributes to their
  repositories or promotes them before the verdict; any unavoidable contact is recorded and published with the
  scorecard.

## What the draw guarantees

Each candidate's key is the SHA-256 of the text "<pool digest>:<beacon>:<address>" in UTF-8, where the beacon is
the round's randomness in lower-case hex and the address is written one way (scheme, case, `www`, a trailing slash,
a fragment and tracking parameters do not count; on GitHub only owner/repository, so `/tree/main` or `.git` do not
count either), and each stratum gives the candidates with the smallest keys. The pool digest is the SHA-256 of the
file `f27/pool-lines.txt`: one line "stratum<TAB>address" per eligible candidate, sorted, ending in a line feed,
UTF-8. The pool is closed and registered before the beacon round exists, so no key can be known while candidates are
collected, and entering or dropping a product afterwards changes the registered digest. The file
`f27/draw-keys.csv`, sealed with the sample, gives every candidate's address, key, rank in its stratum and whether it
was drawn; anyone holding it, the pool lines and the round can check every key with any SHA-256 tool, without this
repository's code, and see why each product is in the sample and each other one is not; the order of the file and
the version of Python change nothing (dates are read by one rule on every version). Before the digest is
registered, what shows how the pool was made is the raw downloads, the scripts and the lists of rows left out, all
listed by hash in `f27/MANIFEST.sha256`. The sample is as wide as the collection: a route of agent-built products
that the candidates miss is missing from the sample too, which is why the strata, their sources and the search
queries are written down.
