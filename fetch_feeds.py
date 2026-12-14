#!/usr/bin/env python3
"""Download the feeds listed in prompts/saltiniai.md into feeds.md for Claude to read.

Usage: python3 fetch_feeds.py [hours]   (default 36)
The Guardian needs GUARDIAN_API_KEY in the environment; without it that feed is skipped.
"""
import datetime as dt
import email.utils
import html
import json
import os
import pathlib
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).parent
UA = "Mozilla/5.0 (compatible; LT-News/1.0; +https://senseles.github.io/LT-News/)"
PER_FEED = 40
LINE = re.compile(r"^- (.+?) \| (\S+)\s*$")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def clean(s, n=None):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n].rsplit(" ", 1)[0] + "..." if n and len(s) > n else s


def rss(url, since):
    root = ET.fromstring(get(url))
    out = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        when = it.findtext("pubDate")
        try:
            t = email.utils.parsedate_to_datetime(when)
        except (TypeError, ValueError):
            t = None
        if t and t < since:
            continue
        out.append((t, title, clean(it.findtext("description"), 300), link))
    return out


def guardian(sections, since, key):
    out = []
    for sec in sections.split(","):
        q = urllib.parse.urlencode({
            "section": sec, "from-date": since.date().isoformat(), "page-size": 25,
            "order-by": "newest", "show-fields": "trailText,bodyText", "api-key": key,
        })
        data = json.loads(get("https://content.guardianapis.com/search?" + q))
        for r in data["response"]["results"]:
            t = dt.datetime.fromisoformat(r["webPublicationDate"].replace("Z", "+00:00"))
            if t < since:
                continue
            f = r.get("fields", {})
            text = clean(f.get("trailText")) + " :: " + clean(f.get("bodyText"), 900)
            out.append((t, f"[{sec}] {r['webTitle']}", text, r["webUrl"]))
    return out


def main():
    hours = int(sys.argv[1]) if len(sys.argv) > 1 else 36
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
    key = os.environ.get("GUARDIAN_API_KEY", "")
    feeds = [m.groups() for l in (ROOT / "prompts/saltiniai.md").read_text(encoding="utf-8").splitlines()
             if (m := LINE.match(l))]
    lines = [f"# Feeds downloaded {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC, last {hours} h", ""]
    for name, src in feeds:
        try:
            if src.startswith("guardian:"):
                if not key:
                    print(f"skip {name}: no GUARDIAN_API_KEY")
                    continue
                items = guardian(src.split(":", 1)[1], since, key)
            else:
                items = rss(src, since)
        except Exception as e:  # one broken feed must not stop the others
            print(f"fail {name}: {type(e).__name__}")
            continue
        items.sort(key=lambda x: x[0] or since, reverse=True)
        limit = PER_FEED * 4 if src.startswith("guardian:") else PER_FEED
        items = items[:limit]
        print(f"ok {name}: {len(items)}")
        lines.append(f"## {name}")
        for t, title, desc, link in items:
            stamp = t.strftime("%m-%d %H:%M") if t else "?"
            lines.append(f"- {stamp} | {title} | {desc} | {link}")
        lines.append("")
    (ROOT / "feeds.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
