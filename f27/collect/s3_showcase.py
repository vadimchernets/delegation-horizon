#!/usr/bin/env python3
"""Stratum 3 of F27: products in public showcases of agent app builders, dated in the window.
Sources: madewithlovable.com and madewithbolt.com (project pages carry JSON-LD datePublished and the product address).
A page whose sitemap lastmod is before the window cannot have been published in it, so only later pages are fetched.
Writes s3_rows.jsonl."""
import datetime as dt, html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = "2026-10-01", "2026-12-26"
SITES = {"madewithlovable.com": "Lovable", "madewithbolt.com": "Bolt"}
AUTHOR = re.compile(r"polyhelper|vadimchernets", re.I)


def fetch(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (f27-collector)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            print("retry", url, e, file=sys.stderr); time.sleep(3 * (i + 1))
    return ""


def main():
    rows, seen = [], 0
    for site, builder in SITES.items():
        sm = fetch(f"https://{site}/sitemap_projects.xml")
        entries = re.findall(r"<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?", sm)
        for loc, lastmod in entries:
            if "/projects/" not in loc or (lastmod and lastmod[:10] < START):
                continue
            seen += 1
            page = fetch(loc)
            m = re.search(r'"datePublished":\s*"(\d{4}-\d{2}-\d{2})', page)
            added = re.search(r"Added\s+([A-Z][a-z]+ \d{1,2}, \d{4})", re.sub(r"<[^>]+>", " ", page))
            date = m.group(1) if m else (dt.datetime.strptime(added.group(1), "%B %d, %Y").date().isoformat() if added else "")
            name = re.search(r'"name":\s*"([^"]+)"', page)
            title = html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1)).strip() if "<title>" in page else ""
            # the product address: first external link that is not the showcase, a social site or the builder itself
            links = [html.unescape(u) for u in re.findall(r'href="(https?://[^"]+)"', page)]
            ext = [u for u in links if site not in u and not re.search(
                r"lovable\.dev|bolt\.new/?$|stackblitz|twitter\.com|x\.com|linkedin|facebook|instagram|youtube|"
                r"tiktok|discord|github\.com/sponsors|googletagmanager|google\.com|fonts\.|cdn\.|plausible|"
                r"statamic|julienlegrand|nicklaunches|producthunt|launchpanda|ko-fi|buymeacoffee|aardvark", u)]
            j = re.search(r'"@type":\s*"WebApplication".*?"url":\s*"([^"]+)"', page, re.S)
            near = re.search(r'Added\s+[A-Z][a-z]+ \d{1,2}, \d{4}</p>\s*<a href="(https?://[^"]+)"', page)
            url = html.unescape(j.group(1)) if j else (html.unescape(near.group(1)) if near else "")
            rec = {"name": (html.unescape(name.group(1)) if name else title)[:80], "url": url,
                   "stratum": "3-showcase", "launched": date,
                   "evidence": f"{site} showcase of projects made with {builder}: {loc} (dated {date})",
                   "source": site}
            if not url or not date or AUTHOR.search(url) or not START <= date <= END:
                rec["drop"] = "no address" if not url else ("no date" if not date else
                                                            ("author" if AUTHOR.search(url) else "outside window"))
            rows.append(rec)
            print(site, date, url, rec.get("drop", "KEEP"), flush=True)
            time.sleep(0.4)
    with open(os.path.join(HERE, "s3_rows.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(seen, "pages;", sum("drop" not in r for r in rows), "kept")


if __name__ == "__main__":
    main()
