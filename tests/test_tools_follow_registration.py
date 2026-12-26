"""Tools that score registered measurements must read them as registered (predictions/predictions.csv and
predictions/resolve/, frozen on OSF on 9 October 2026). Each test pairs a tool's behaviour with the frozen words it
follows, so a change to either shows. Standard library only, no network: python3 -m unittest"""
import contextlib
import csv
import datetime as dt
import hashlib
import io
import json
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import f27_score  # noqa: E402
import liveness  # noqa: E402
import name_race  # noqa: E402

TABLE = ROOT / "predictions" / "predictions.csv"
NAMES_RACE = ROOT / "predictions" / "resolve" / "names-race.md"
NAMES_FILE = ROOT / "tools" / "names-table-a2.txt"


def frozen(pid):
    with TABLE.open(newline="", encoding="utf-8") as fh:
        return next(r for r in csv.DictReader(fh) if r["id"] == pid)


class F27Liveness(unittest.TestCase):
    """F27: a product is retired when it is "unreachable or not updated for 12 months"."""

    def test_the_frozen_words_say_12_months(self):
        self.assertIn("not updated for 12 months", frozen("F27")["measure"])
        self.assertEqual(liveness.MAX_DAYS, 365)

    def run_cli(self, pushed_days_ago, *extra):
        as_of = dt.date(2028, 12, 31)
        pushed = (as_of - dt.timedelta(days=pushed_days_ago)).isoformat() + "T00:00:00Z"
        body = json.dumps({"pushed_at": pushed, "archived": False}).encode()
        with tempfile.TemporaryDirectory() as d:
            sample, out = Path(d) / "sample.csv", Path(d) / "out.csv"
            sample.write_text("name,url\nP1,https://github.com/a/b\n", encoding="utf-8")
            argv = ["liveness.py", str(sample), "--out", str(out), "--as-of", as_of.isoformat(), *extra]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(liveness, "fetch", return_value=(200, body)), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                liveness.main()
            with out.open(newline="", encoding="utf-8") as fh:
                return next(csv.DictReader(fh))["alive"]

    def test_by_default_a_repository_pushed_200_days_ago_is_alive(self):
        self.assertEqual(self.run_cli(200), "yes")       # 180 days, the old default, would have retired it

    def test_by_default_a_repository_pushed_400_days_ago_is_retired(self):
        self.assertEqual(self.run_cli(400), "no")

    def test_archived_is_not_in_the_registered_words(self):
        body = json.dumps({"pushed_at": "2028-06-01T00:00:00Z", "archived": True}).encode()
        with mock.patch.object(liveness, "fetch", return_value=(200, body)):
            r = liveness.check("https://github.com/a/b", dt.date(2028, 12, 31), liveness.MAX_DAYS, 5)
        self.assertEqual((r["alive"], r["archived"]), ("yes", "yes"))

    def test_twelve_months_are_calendar_months(self):
        """2028 is a leap year: a push on 2027-12-31 is 366 days before 2028-12-31 and still inside 12 months."""
        self.assertEqual(self.run_cli(366), "yes")
        self.assertEqual(self.run_cli(367), "no")

    def test_the_window_can_still_be_set(self):
        self.assertEqual(self.run_cli(200, "--max-days", "180"), "no")

    def plain(self, url, status, body, final):
        with mock.patch.object(liveness, "fetch", return_value=(status, body, {}, final)), \
                mock.patch.object(liveness, "pause"):
            return liveness.check(url, dt.date(2028, 12, 31), liveness.MAX_DAYS, 5)

    def test_a_page_that_is_not_the_product_is_unreachable(self):
        """"Unreachable": a platform's page for a deleted project or a parked domain answers 200 but has no product."""
        for body in (b"<html><title>404: NOT_FOUND</title>Code: DEPLOYMENT_NOT_FOUND</html>",
                     b"<html><body>This domain is for sale! Make an offer</body></html>"):
            with self.subTest(body=body):
                r = self.plain("https://tool.example", 200, body, "https://tool.example/")
                self.assertEqual(r["alive"], "no")
                self.assertIn("hand check confirms", r["note"])

    def test_redirects_are_followed_and_judged(self):
        cases = [("https://app.lovable.app/", "https://lovable.dev/", "no"),           # sent to the builder: gone
                 ("https://tool.example/", "https://www.tool.example/en/home", "yes"),  # its own domain
                 ("https://tool.lovable.app/", "https://tool.com/", "unknown")]        # moved, or someone else's?
        for url, final, alive in cases:
            with self.subTest(url=url, final=final):
                r = self.plain(url, 200, b"<title>Tool</title>", final)
                self.assertEqual((r["alive"], r["final_url"]), (alive, final))

    def test_an_address_outside_ascii_is_sent_encoded(self):
        with mock.patch("urllib.request.urlopen") as op:
            op.side_effect = lambda req, timeout: (_ for _ in ()).throw(AssertionError(req.full_url)) \
                if any(ord(c) > 127 for c in req.full_url) else (_ for _ in ()).throw(OSError("offline"))
            self.assertEqual(liveness.fetch("https://chromewebstore.google.com/detail/si-\u2192-ai/x", 1)[0], 0)
        self.assertEqual(liveness.to_uri("https://b\u00fccher.de/\u2192"), "https://xn--bcher-kva.de/%E2%86%92")

    def test_a_deleted_itch_io_page_sent_to_itch_io_is_gone(self):
        r = self.plain("https://someone.itch.io/game", 200, b"<title>itch.io</title>", "https://itch.io/")
        self.assertEqual(r["alive"], "no")

    def test_a_bot_check_is_unknown(self):
        r = self.plain("https://t.example", 200, b"<html><title>Just a moment...</title></html>", "https://t.example")
        self.assertEqual(r["alive"], "unknown")

    def test_the_baseline_of_a_page_ignores_digits_and_spacing(self):
        a = self.plain("https://t.example", 200, b"<title>T</title><p>Visits: 120</p><script>x()</script>", "https://t.example")
        b = self.plain("https://t.example", 200, b"<title>T</title>\n<p>Visits:   9981</p>", "https://t.example")
        c = self.plain("https://t.example", 200, b"<title>T</title><p>New feature: export</p>", "https://t.example")
        self.assertEqual(a["title"], "T")
        self.assertEqual(a["text_sha256"], b["text_sha256"])
        self.assertNotEqual(a["text_sha256"], c["text_sha256"])

    def test_a_run_after_the_scoring_date_reads_the_last_commit_up_to_it(self):
        repo = (200, json.dumps({"pushed_at": "2029-02-10T00:00:00Z"}).encode(), {})
        old = (200, json.dumps([{"commit": {"committer": {"date": "2027-06-01T00:00:00Z"}}}]).encode(), {})
        recent = (200, json.dumps([{"commit": {"committer": {"date": "2028-11-01T00:00:00Z"}}}]).encode(), {})
        for commits, alive in ((old, "no"), (recent, "yes")):
            with self.subTest(alive=alive), mock.patch.object(liveness, "fetch", side_effect=[repo, commits]) as f:
                r = liveness.check("https://github.com/a/b", dt.date(2028, 12, 31), liveness.MAX_DAYS, 5)
                self.assertEqual(r["alive"], alive)
                self.assertIn("until=2028-12-31T23:59:59Z", f.call_args[0][0])

    def test_recheck_keeps_the_alive_and_confirms_the_rest(self):
        with tempfile.TemporaryDirectory() as d:
            sample, first, second = Path(d) / "s.csv", Path(d) / "1.csv", Path(d) / "2.csv"
            sample.write_text("name,url\nA,https://a.example\nB,https://b.example\nC,https://c.example\n", encoding="utf-8")
            for argv, up in ((["--out", str(first)], {"https://a.example"}),
                             (["--out", str(second), "--recheck", str(first)], {"https://b.example"})):
                answer = lambda url, timeout, up=up: (200, b"") if url in up else (0, b"")  # noqa: E731
                with mock.patch.object(sys, "argv", ["liveness.py", str(sample), "--as-of", "2028-12-31", *argv]), \
                        mock.patch.object(liveness, "fetch", side_effect=answer), \
                        mock.patch.object(liveness, "pause"), \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    liveness.main()
            with second.open(newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual([r["alive"] for r in rows], ["yes", "yes", "no"])
            self.assertEqual([r["passes"] for r in rows], ["1", "2", "2"])


class F27Score(unittest.TestCase):
    """F27 came true if "fewer than 50% of the frozen sample are retired"; a row unresolved after the hand check counts
    as retired for the verdict (kits/f27-protocol.md, "How the verdict is computed")."""

    def sample(self, retired, unresolved):
        rows = []
        for i in range(303):
            alive = "no" if i < retired else "unknown" if i < retired + unresolved else "yes"
            rows.append({"stratum": ("1-github", "2-launch-site", "3-showcase")[i % 3], "alive": alive,
                         "archived": "", "evidence": ""})
        return rows

    def test_the_threshold_of_the_frozen_words(self):
        self.assertIn("Fewer than 50% of the frozen sample", frozen("F27")["came_true_if"])
        self.assertTrue(f27_score.score(self.sample(151, 0))[0])      # 151 of 303 is under half
        self.assertFalse(f27_score.score(self.sample(152, 0))[0])

    def test_the_unresolved_count_as_retired_for_the_verdict(self):
        self.assertTrue(f27_score.score(self.sample(145, 6))[0])
        came, lines = f27_score.score(self.sample(145, 7))
        self.assertFalse(came)
        self.assertTrue(any(line.startswith("NOTE: the unresolved rows decide") for line in lines))

    def test_s5_does_not_count_the_unresolved_as_unreachable(self):
        rows = self.sample(0, 30)
        rows[0].update(alive="no", retired_by="unreachable")
        text = "\n".join(f27_score.score(rows)[1])
        self.assertIn("S5 unreachable only (unresolved rows not counted): 0.3%", text)

    def test_every_sensitivity_line_is_printed(self):
        _, lines = f27_score.score(self.sample(100, 5), pool=[{"stratum": "1-github"}] * 557)
        text = "\n".join(lines)
        for tag in ("S1 G = 96", "S1 G = 208", "S2", "S3", "S4", "S6", "95% Wilson"):
            self.assertIn(tag, text)
        self.assertEqual(f27_score.wilson(0, 0)[0] != f27_score.wilson(0, 0)[0], True)   # nan without rows

    def test_only_the_frozen_sample_is_scored(self):
        rows = self.sample(100, 0)
        for i, r in enumerate(rows):
            r["url"] = f"https://p{i}.example"
        with tempfile.TemporaryDirectory() as d:
            frozen = Path(d) / "s.csv"
            with frozen.open("w", newline="", encoding="utf-8") as fh:
                w = csv.DictWriter(fh, fieldnames=["url", "stratum"], lineterminator="\n")
                w.writeheader()
                w.writerows({"url": r["url"], "stratum": r["stratum"]} for r in rows)
            sha = hashlib.sha256(frozen.read_bytes()).hexdigest()
            f27_score.check_complete(rows, frozen, sha)
            with self.assertRaises(ValueError):
                f27_score.check_complete(rows[:-1], frozen, sha)
            with self.assertRaises(ValueError):
                f27_score.check_complete(rows, frozen, "0" * 64)


class NameRace(unittest.TestCase):
    """The annual race of names counts "OpenAlex (title and abstract), Crossref (title)"."""

    def urls(self):
        seen = []
        with mock.patch.object(name_race, "get_json", side_effect=lambda url, **kw: seen.append(url) or None):
            name_race.openalex_count("agent manager", 2026)
            name_race.crossref_count("agent manager", 2026)
        return [urllib.parse.parse_qs(urllib.parse.urlparse(u).query) for u in seen]

    def test_the_frozen_words(self):
        text = NAMES_RACE.read_text(encoding="utf-8")
        self.assertIn("OpenAlex (title and abstract)", text)
        self.assertIn("Crossref (title)", text)

    def test_openalex_reads_title_and_abstract_only(self):
        openalex, _ = self.urls()
        self.assertEqual(openalex["search.title_and_abstract"], ['"agent manager"'])
        self.assertNotIn("search", openalex)               # the plain parameter also reads full texts
        self.assertEqual(openalex["filter"], ["publication_year:2026"])

    def test_crossref_reads_the_title(self):
        _, crossref = self.urls()
        self.assertEqual(crossref["query.title"], ["agent manager"])
        self.assertNotIn("query.bibliographic", crossref)

    def test_the_list_of_table_a2_reads_and_has_no_name_twice(self):
        names = name_race.read_names(str(NAMES_FILE))
        lowered = [n.lower() for n in names]
        self.assertEqual(len(lowered), len(set(lowered)))
        for name in ("builder", "agent manager", "principal", "agentwright", "guarantor",
                     "verified delegation horizon", "amplification gain", "credential crossover point"):
            self.assertIn(name, lowered)
        self.assertGreaterEqual(len(names), len(name_race.DEFAULT_NAMES))


if __name__ == "__main__":
    unittest.main()
