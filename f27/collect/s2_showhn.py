#!/usr/bin/env python3
"""Stratum 2 of F27: Show HN posts of the window whose maker says the product was built with a coding agent
or an agent app builder. Source: hn.algolia.com/api/v1/search_by_date, tags=show_hn. Writes s2_rows.jsonl."""
import datetime as dt, gzip, html, json, os, re, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = dt.date(2026, 10, 1), dt.date(2026, 12, 26)
TERMS = ["Claude Code", "Claude", "Cursor", "Codex", "Copilot", "Lovable", "Bolt", "Replit", "v0", "Windsurf",
         "Gemini CLI", "Aider", "Devin", "Kiro", "Cline", "OpenHands", "Jules", "Amp", "vibe coded", "vibe-coded",
         "vibe coding", "coding agent", "AI agent", "built with AI", "written by AI", "Base44", "Opus", "Sonnet",
         "agentic", "Antigravity", "Firebase Studio", "Zed agent", "Roo Code", "Kilo Code", "Factory droid"]
AGENT = (r"(claude(?:\s+code)?|opus(?:\s*[45](?:\.\d)?)?|sonnet(?:\s*[45](?:\.\d)?)?|cursor|codex|(?:github\s+)?copilot|"
         r"lovable|bolt(?:\.new)?|replit(?:\s+agent)?|v0(?:\.dev|\.app)?|windsurf|gemini(?:\s+cli)?|aider|devin|kiro|"
         r"cline|openhands|jules|antigravity|base44|firebase studio|roo code|kilo code|opencode|"
         r"(?:an?\s+)?(?:ai\s+)?coding agents?|agentic coding|(?:an?\s+)?(?:ai\s+)?coding assistants?)")
BUILD = r"(built(?!-in)|build|made|coded|wrote|written|created|developed|generated|shipped|vibe[- ]?coded|implemented|programmed|crafted)"
BAD_GAP = re.compile(r"\b(for|so|to|that|which|lets?|allows?|helps?|work|works|working|use|uses|run|runs|talk|chat|"
                     r"interact\w*|integrat\w*|compatible|support\w*|between|connect\w*|people|users|you|your|agents)\b", re.I)
API = re.compile(r"^\s*(api|sdk|agent sdk|models?|'s api)\b", re.I)
PAT_A = re.compile(BUILD + r"\b(?P<gap>[^.!?\n;]{0,45}?)\b(with|using|by|via|through|in)\s+(?:the\s+help\s+of\s+)?(?:the\s+)?" + AGENT + r"\b", re.I)
PAT_B = re.compile(r"\b" + AGENT + r"\s+(?:\w+\s+){0,2}?(wrote|built|generated|coded|implemented)\b", re.I)
PAT_C = re.compile(r"\b(I|we)\s+(?:have\s+|just\s+)?vibe[- ]?coded\b|\bvibe[- ]?coded\s+(a|an|this|the|it|my)\b|"
                   r"\((?:fully\s+|100%\s+|mostly\s+)?vibe[- ]?coded|\b(was|is|been|being|fully|entirely|totally|100%|mostly)\s+vibe[- ]?coded|"
                   r"^Show HN:\s*(?:A |An |My )?vibe[- ]?coded", re.I)
PAT_D = re.compile(r"\b(100%|entirely|fully|completely|almost entirely|mostly|all of the code|all the code|every line)\b"
                   r"[^.!?\n]{0,30}?\b(written|built|coded|generated|made|by)\b[^.!?\n]{0,20}?\b(ai|claude|codex|cursor|an? agent|agents|llms?)\b"
                   r"|\b(mostly|entirely)\s+(claude|codex|ai|agent)[- ](built|written|coded|generated)\b", re.I)
HELP_OF = re.compile(r"\bhelp\s+of\b", re.I)
CODE_WORDS = re.compile(r"\bcod(?:e|ed|es|ing|ebase)\b|vibe[- ]?cod|\bprogramm", re.I)
NEG = re.compile(r"\bwithout\b|\bno\s+ai\b|\bnot\s+(vibe|ai|written|built)|\bnon[- ]ai\b|\bhand[- ]?(written|coded)\b", re.I)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


HELP_ONLY = []   # sentences left out by the "help of" rule, kept for COLLECTION.md


def quote(title, text):
    for s in [title] + sentences(text):
        if NEG.search(s):
            continue
        for m in PAT_A.finditer(s):
            if BAD_GAP.search(m.group("gap")) or API.match(s[m.end():]):
                continue
            # "built with the help of X" says no more than that X helped; kept only when the sentence speaks of code
            if HELP_OF.search(m.group(0)) and not CODE_WORDS.search(s):
                HELP_ONLY.append(s[:400])
                continue
            return s[:400]
        for p in (PAT_B, PAT_C, PAT_D):
            if p.search(s):
                return s[:400]
    return None


def clean(t):
    t = re.sub(r"<p>", "\n", t or ""); t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t)


AUTHOR = re.compile(r"polyhelper|vadimchernets|delegation-horizon", re.I)
URL_IN_TEXT = re.compile(r'href="(https?://[^"]+)"')


def get(params):
    url = "https://hn.algolia.com/api/v1/search_by_date?" + urllib.parse.urlencode(params)
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "f27-collector"}), timeout=60) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            print("retry", e); time.sleep(5 * (i + 1))
    return {"hits": [], "nbPages": 0}


def main():
    t0 = int(dt.datetime(START.year, START.month, START.day, tzinfo=dt.timezone.utc).timestamp())
    t1 = int(dt.datetime(END.year, END.month, END.day, tzinfo=dt.timezone.utc).timestamp()) + 86400
    cache = os.path.join(HERE, "raw", "s2_hits.json.gz")   # every post the queries returned, as fetched on 26.12
    hits = json.load(gzip.open(cache, "rt", encoding="utf-8")) if os.path.exists(cache) else {}
    # split the window in ~10-day slices so each query stays under Algolia's 1000-hit page limit
    edges = list(range(t0, t1, 10 * 86400)) + [t1]
    for term in ([] if hits else TERMS):
        for a, b in zip(edges, edges[1:]):
            page = 0
            while True:
                d = get({"tags": "show_hn", "query": term, "hitsPerPage": 1000, "page": page,
                         "numericFilters": f"created_at_i>={a},created_at_i<{b}"})
                for h in d.get("hits", []):
                    hits[h["objectID"]] = h
                page += 1
                if page >= d.get("nbPages", 0):
                    break
            print(term, len(hits), flush=True)
    if not os.path.exists(cache):
        with gzip.GzipFile(cache, "wb", mtime=0) as fh:
            fh.write(json.dumps(hits).encode("utf-8"))
    rows, drops = [], {}
    for oid, h in hits.items():
        title = h.get("title") or ""
        text = clean(h.get("story_text"))
        before_help = len(HELP_ONLY)
        q = quote(title, text)
        if not q and len(HELP_ONLY) > before_help:
            drops["'with the help of' and no word about code"] = drops.get("'with the help of' and no word about code", 0) + 1; continue
        if not q:
            drops["no maker claim"] = drops.get("no maker claim", 0) + 1; continue
        url = h.get("url") or ""
        if not url:
            links = [u for u in URL_IN_TEXT.findall(h.get("story_text") or "") if "ycombinator.com" not in u]
            url = html.unescape(links[0]) if links else ""
        if not url:
            drops["no product address"] = drops.get("no product address", 0) + 1; continue
        if re.search(r"//(www\.)?(twitter\.com|x\.com|youtube\.com|youtu\.be|news\.ycombinator\.com)/", url):
            drops["address is a post or video, not a product"] = drops.get("address is a post or video, not a product", 0) + 1; continue
        if AUTHOR.search(url + title):
            drops["author"] = drops.get("author", 0) + 1; continue
        name = re.sub(r"^Show HN:\s*", "", title).split(" – ")[0].split(" - ")[0].split(":")[0].split(",")[0].strip()[:80]
        rows.append({"name": name, "url": url, "stratum": "2-launch-site", "launched": h["created_at"][:10],
                     "evidence": f'Show HN {h["created_at"][:10]} https://news.ycombinator.com/item?id={oid} maker: "{q}"',
                     "source": "Show HN (hn.algolia.com)", "title": title})
    manual = os.path.join(HERE, "s2_manual_drop.tsv")
    if os.path.exists(manual):   # rows read by hand whose matched sentence is not a claim of being built with an agent
        ids = {l.split("\t")[0] for l in open(manual)}
        before = len(rows)
        rows = [r for r in rows if re.search(r"item\?id=(\d+)", r["evidence"]).group(1) not in ids]
        drops["read by hand: no claim"] = before - len(rows)
    with open(os.path.join(HERE, "s2_rows.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    json.dump({"posts": len(hits), "kept": len(rows), "left out": drops}, open(os.path.join(HERE, "s2_counts.json"), "w"),
              indent=1, sort_keys=True)
    print(len(hits), "posts;", len(rows), "kept;", drops)


if __name__ == "__main__":
    main()
