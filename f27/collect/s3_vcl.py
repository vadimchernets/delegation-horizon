#!/usr/bin/env python3
"""Stratum 3 of F27, second showcase: vibecodinglist.com, a public gallery of products listed with the coding agent
or agent app builder they were made with (field aiTools). Source: https://vibecodinglist.com/api/projects?limit=5000
(saved as raw/vcl_projects.json.gz). Kept: approved, public, not a prototype, listed 2026-10-01..2026-12-26, and at least
one listed tool is, without doubt, a coding agent or an agent app builder. Writes s3_vcl_rows.jsonl.
Rule for the label (26.12): the site offers some labels that glue a company's chat app and its coding agent into one
choice ("Claude.ai / Claude Code", "ChatGPT / Codex"); such a label does not say which of the two was used, so it does
not count. A product is kept only when at least one of its labels names a coding agent or an agent app builder
alone (Cursor, Lovable, Google AI Studio, GitHub Copilot, Antigravity, Gemini CLI, OpenCode, Replit, v0, Base44,
Devin, Kiro and the like)."""
import gzip, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
AGENT_TOOLS = re.compile(r"claude|codex|cursor|lovable|copilot|antigravity|google ai studio|replit|bolt|\bv0\b|base44|"
                         r"windsurf|kiro|cline|aider|devin|jules|gemini cli|opencode|firebase studio|emergent|rork|same\.new", re.I)
GLUED = re.compile(r"\b(claude\.ai|chatgpt|gemini app)\b\s*/|/\s*(claude\.ai|chatgpt)\b", re.I)
AUTHOR = re.compile(r"polyhelper|vadimchernets", re.I)


def main():
    rows = []
    for x in json.load(gzip.open(os.path.join(HERE, "raw", "vcl_projects.json.gz"), "rt", encoding="utf-8")):
        day = x["createdAt"][:10]
        tools = [t for t in (x.get("aiTools") or []) if AGENT_TOOLS.search(t) and not GLUED.search(t)]
        if not ("2026-10-01" <= day <= "2026-12-26") or not tools or not x.get("approved") or x.get("isDeleted") \
                or x.get("isPrototype") or x.get("visibility") != "public" or not (x.get("url") or "").strip() \
                or AUTHOR.search(x.get("url") or ""):
            continue
        rows.append({"name": " ".join(x["name"].replace("\u2014", " - ").split())[:80], "url": x["url"].strip(), "stratum": "3-showcase", "launched": day,
                     "evidence": f"vibecodinglist.com lists it as built with {', '.join(tools)}: "
                                 f"https://vibecodinglist.com/projects/{x['slug']} (listed {day})",
                     "source": "vibecodinglist.com"})
    with open(os.path.join(HERE, "s3_vcl_rows.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(rows), "kept")


if __name__ == "__main__":
    main()
