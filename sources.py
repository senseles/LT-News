#!/usr/bin/env python3
"""Download the source articles once and check our texts against them with plain rules.

  python3 sources.py fetch issues/<date>.json   save the text of every linked article in work/sources/
  python3 sources.py lint issues/<date>.json    write work/flags.json: texts the fact check must look at
Both also take work/update.json, the afternoon update; then every update item is flagged for the fact check.

The writer and the fact checker read the saved texts instead of fetching every page again, and the
fact checker looks only at flagged texts and top stories. That keeps the Claude steps short.
The rules are deliberately rough: a flag means "look here", not "this is wrong".
"""
import concurrent.futures
import html.parser
import json
import os
import pathlib
import re
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).parent
from build import PROCESS_NOTE  # noqa: E402
WORK = ROOT / "work"
SRC = WORK / "sources"
UA = "Mozilla/5.0 (compatible; LT-News/1.0; +https://senseles.github.io/LT-News/)"
MAX_CHARS = 12000
MIN_CHARS = 600  # less than this is a paywall, a consent page or a blocked site

OUTLETS = {
    "BBC": "bbc.", "Reuters": "reuters.", "The Economist": "economist.", "Guardian": "theguardian.",
    "Euronews": "euronews.", "France 24": "france24.", "Al Jazeera": "aljazeera.", "ABC News": "abcnews.",
    "SBS": "sbs.com.au", "NBC": "nbcnews.", "CBS": "cbsnews.", "CNN": "cnn.", "Bloomberg": "bloomberg.",
    "Financial Times": "ft.com", "New York Times": "nytimes.", "Washington Post": "washingtonpost.",
    "Associated Press": "apnews.", "Politico": "politico.", "Kyiv Independent": "kyivindependent.",
    "LRT": "lrt.lt", "15min": "15min.lt", "BNS": "bns.lt", "Delfi": "delfi.",
}
BAD_TERMS = {
    "planiniai sviediniai": "glide bomb is \"planuojančioji aviacinė bomba\"",
    "planinė bomba": "glide bomb is \"planuojančioji aviacinė bomba\"",
}
WORD_NUMBERS = {w: str(n) for n, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}
WORD_NUMBERS.update({"thirty": "30", "forty": "40", "fifty": "50", "hundred": "100", "dozen": "12"})


class Text(html.parser.HTMLParser):
    """Collect the text of <p> elements, skipping scripts, styles and navigation."""
    SKIP = {"script", "style", "nav", "footer", "aside", "form"}

    def __init__(self):
        super().__init__()
        self.depth_p = self.depth_skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.depth_skip += 1
        elif tag == "p":
            self.depth_p += 1
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth_skip:
            self.depth_skip -= 1
        elif tag == "p" and self.depth_p:
            self.depth_p -= 1

    def handle_data(self, data):
        if self.depth_p and not self.depth_skip:
            self.parts.append(data)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en,lt;q=0.8"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


def article(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    key = os.environ.get("GUARDIAN_API_KEY")
    if host.endswith("theguardian.com") and key:
        path = urllib.parse.urlsplit(url).path
        q = urllib.parse.urlencode({"show-fields": "headline,bodyText", "api-key": key})
        f = json.loads(get(f"https://content.guardianapis.com{path}?{q}"))["response"]["content"]["fields"]
        return f.get("headline", "") + "\n" + f.get("bodyText", "")
    p = Text()
    p.feed(get(url))
    text = re.sub(r"[ \t\r\f\v]+", " ", "".join(p.parts))
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def urls_of(issue):
    if "sections" not in issue:  # the afternoon update file
        return list(dict.fromkeys(it["url"] for it in issue["items"] if it.get("url")))
    out = [t["url"] for t in issue["top"] if isinstance(t, dict) and t.get("url")]
    out += [it["url"] for s in issue["sections"] for it in s.get("items", []) if it.get("url")]
    return list(dict.fromkeys(out))


def fetch(path):
    issue = json.loads(path.read_text(encoding="utf-8"))
    SRC.mkdir(parents=True, exist_ok=True)
    for old in SRC.glob("*"):
        old.unlink()
    urls = urls_of(issue)

    def one(n_url):
        n, url = n_url
        try:
            text = article(url)
        except Exception as e:  # a blocked site must not stop the others
            return url, None, type(e).__name__
        if len(text) < MIN_CHARS:
            return url, None, f"only {len(text)} characters"
        name = f"{n:03d}.txt"
        (SRC / name).write_text(f"URL: {url}\n\n{text[:MAX_CHARS]}", encoding="utf-8")
        return url, f"work/sources/{name}", None

    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        results = list(ex.map(one, enumerate(urls)))
    index = {url: f for url, f, _ in results}
    (SRC / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    failed = [(u, why) for u, f, why in results if not f]
    print(f"saved {len(urls) - len(failed)} of {len(urls)} articles in {SRC}")
    for u, why in failed:
        print(f"  not saved: {urllib.parse.urlsplit(u).hostname}: {why}")


def numbers_lt(text):
    """Numbers in our Lithuanian text, normalised. Day numbers in dates are skipped."""
    text = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", text)
    text = re.sub(r"\b\d{1,2}(?=\s*d\.)", " ", text)
    out = set()
    for m in re.finditer(r"\d+(?:,\d+)?", text):
        out.add(m.group().replace(",", ".").rstrip("0").rstrip(".") if "," in m.group() else m.group())
    return out


def numbers_src(text):
    text = text.lower()
    out = {WORD_NUMBERS[w] for w in re.findall(r"[a-z]+", text) if w in WORD_NUMBERS}
    text = re.sub(r"(?<=\d)[,   ](?=\d{3}\b)", "", text)
    for m in re.finditer(r"\d+(?:[.,]\d+)?", text):
        g = m.group().replace(",", ".")
        out.add(g.rstrip("0").rstrip(".") if "." in g else g)
    return out


def problems(text, url, src_text, have_sources=True):
    found = []
    for term, fix in BAD_TERMS.items():
        if term in text.lower():
            found.append(f"wrong term \"{term}\": {fix}")
    if PROCESS_NOTE.search(text):
        found.append("talks about how the text was made (headline, could not open), delete that and any claim resting on a headline")
    if "—" in text or "– " in text or " - " in text:
        found.append("dash used, the style rules forbid it")
    host = urllib.parse.urlsplit(url or "").hostname or ""
    for name, dom in OUTLETS.items():
        if re.search(rf"\b{re.escape(name)}\b", text) and dom not in host and (not src_text or name not in src_text):
            found.append(f"names {name}, but the linked article is from {host or 'nowhere'} and does not mention it")
    if src_text is None:
        if have_sources:  # without any download, flagging every text would make the fact check check everything
                found.append("source article could not be downloaded, check the claims another way")
    else:
        missing = sorted(numbers_lt(text) - numbers_src(src_text), key=lambda x: float(x))
        if missing:
            found.append("numbers not in the linked article: " + ", ".join(missing))
    return found


def lint(path):
    issue = json.loads(path.read_text(encoding="utf-8"))
    index = json.loads((SRC / "index.json").read_text(encoding="utf-8")) if (SRC / "index.json").exists() else {}

    def source(url):
        f = index.get(url)
        return (ROOT / f).read_text(encoding="utf-8") if f else None

    flags, checked = [], 0

    def add(where, text, url, always=False):
        nonlocal checked
        checked += 1
        found = problems(text, url, source(url), bool(index))
        if found or always:
            flags.append({"where": where, "url": url, "source": index.get(url), "problems": found})

    if "sections" not in issue:  # the afternoon update file: few items, so the fact check reads them all
        for n, it in enumerate(issue["items"]):
            text = "\n".join([it.get(k, "") for k in ("text", "why", "opinion")] + it.get("body", []))
            add(f"{path} items[{n}]", text, it.get("url"), always=True)
        issue = {"top": [], "sections": []}
    for n, t in enumerate(issue["top"]):
        if isinstance(t, dict):
            add(f"issue top[{n}]", t["text"] + "\n" + "\n".join(t.get("body", [])), t.get("url"), always=True)
    for si, s in enumerate(issue["sections"]):
        for ii, it in enumerate(s.get("items", [])):
            text = "\n".join(it.get(k, "") for k in ("text", "why", "opinion"))
            add(f"issue sections[{si}] \"{s['title']}\" items[{ii}]", text, it.get("url"))
    for f in sorted((WORK / "bodies").glob("*.json")) if issue["sections"] else []:
        for e in json.loads(f.read_text(encoding="utf-8")):
            if e.get("body"):
                add(f"{f.relative_to(ROOT)} s={e['s']} i={e['i']} body", "\n".join(e["body"]), e.get("url"))

    WORK.mkdir(exist_ok=True)
    (WORK / "flags.json").write_text(json.dumps(flags, ensure_ascii=False, indent=1), encoding="utf-8")
    flagged = sum(1 for x in flags if x["problems"])
    print(f"checked {checked} texts, flagged {flagged}, plus {len(flags) - flagged} top stories without flags; see work/flags.json")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("fetch", "lint"):
        sys.exit(__doc__)
    {"fetch": fetch, "lint": lint}[sys.argv[1]](pathlib.Path(sys.argv[2]))
