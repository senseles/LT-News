#!/usr/bin/env python3
"""Build the static news site from issues/*.json into site/.

Usage:
  python3 build.py            build the whole site
  python3 build.py --check F  validate one issue file and exit
  python3 build.py --clean F  drop notes about the writing process from "Nepatvirtinta"
"""
import json
import shutil
import urllib.parse
import pathlib
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape

import update as afternoon

ROOT = pathlib.Path(__file__).parent
ISSUES = ROOT / "issues"
SITE = ROOT / "site"
STATIC = ROOT / "static"
PUSH = json.loads((ROOT / "push.json").read_text(encoding="utf-8"))
BASE_URL = "https://senseles.github.io/LT-News/"
SITE_NAME = "Naujienos"

MONTHS = ["sausio", "vasario", "kovo", "balandžio", "gegužės", "birželio",
          "liepos", "rugpjūčio", "rugsėjo", "spalio", "lapkričio", "gruodžio"]


class IssueError(ValueError):
    pass


def need(cond, msg):
    if not cond:
        raise IssueError(msg)


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def top_text(t):
    return t if isinstance(t, str) else t["text"]


def is_story(t):
    return isinstance(t, dict) and "body" in t


def validate_top(t):
    if isinstance(t, str):
        return is_str(t)
    if not (isinstance(t, dict) and is_str(t.get("text"))):
        return False
    if "body" in t and not (isinstance(t["body"], list) and 2 <= len(t["body"]) <= 6 and all(is_str(b) for b in t["body"])):
        return False
    return "url" not in t or (is_str(t["url"]) and t["url"].startswith("https://"))


def validate(issue, filename):
    need(isinstance(issue, dict), "issue must be an object")
    need(is_str(issue.get("date")), "date missing")
    datetime.strptime(issue["date"], "%Y-%m-%d")
    need(issue.get("kind") in ("daily", "weekly"), "kind must be daily or weekly")
    # A daily issue is <date>.json. The Saturday weekly review is <date>-savaite.json, so both exist side by side.
    want = issue["date"] + ("-savaite" if issue["kind"] == "weekly" else "")
    need(filename.stem == want, f"a {issue['kind']} issue dated {issue['date']} must be in {want}.json, not {filename.name}")
    need(is_str(issue.get("title")), "title missing")
    need(is_str(issue.get("period")), "period missing")
    top = issue.get("top")
    need(isinstance(top, list) and 3 <= len(top) <= 12, "top must have 3-12 entries")
    for t in top:
        need(validate_top(t), f"top entry must be a string or {{text, body: 2-6 paragraphs, url}}: {str(t)[:80]}")
    sections = issue.get("sections")
    need(isinstance(sections, list) and sections, "sections must be a non-empty list")
    for s in sections:
        need(is_str(s.get("title")), "section title missing")
        items = s.get("items", [])
        need(isinstance(items, list), "items must be a list")
        need(items or s.get("table"), f"section {s.get('title')} is empty")
        for it in items:
            need(is_str(it.get("text")), f"item text missing in {s['title']}")
            for k in ("label", "why", "opinion"):
                need(k not in it or is_str(it[k]), f"{k} must be a non-empty string")
            need("url" not in it or (is_str(it["url"]) and it["url"].startswith("https://")), f"item url must start with https://: {it.get('url')}")
            need("body" not in it or (isinstance(it["body"], list) and 2 <= len(it["body"]) <= 6 and all(is_str(b) for b in it["body"])),
                 f"item body must be 2-6 paragraphs: {it['text'][:50]}")
        if "table" in s:
            t = s["table"]
            need(isinstance(t.get("head"), list) and isinstance(t.get("rows"), list), "table needs head and rows")
            for r in t["rows"]:
                need(isinstance(r, list) and len(r) == len(t["head"]), "table row length must match head")
    if "update" in issue:
        try:
            afternoon.validate(issue["update"])
        except afternoon.UpdateError as e:
            raise IssueError(str(e))
    for w in issue.get("watch", []):
        need(is_str(w.get("when")) and is_str(w.get("text")), "watch entries need when and text")
    need(all(is_str(u) for u in issue.get("unverified", [])), "unverified must be strings")
    sources = issue.get("sources")
    need(isinstance(sources, list) and sources, "sources must be a non-empty list")
    for g in sources:
        need(is_str(g.get("group")), "source group missing")
        for l in g.get("links", []):
            need(is_str(l.get("title")), "source title missing")
            need(isinstance(l.get("url"), str) and l["url"].startswith("https://"), f"source url must start with https://: {l.get('url')}")


# "Nepatvirtinta" is for open questions in the news, not for notes about how the issue was made.
# These phrases mark such notes; --clean drops them before an issue is committed.
PROCESS_NOTE = re.compile(r"atidaryti nepavyko|neatidar|antrašt|pavadinime|paieškos rezultat|santrauk|šio leidimo|"
                          r"leidimo rengimo|rasti nepavyko|patvirtinti nepavyko|atsisiųsti nepavyko|tik iš|paimt", re.I)


def clean(path):
    raw = path.read_text(encoding="utf-8")
    issue = json.loads(raw)
    before = issue.get("unverified", [])
    keep = [u for u in before if not PROCESS_NOTE.search(u)]
    if len(keep) != len(before):
        # Rewrite only the "unverified" list in the file's own layout, so the diff shows just the dropped notes.
        m = re.search(r'\n([ \t]*)"unverified": \[(.*?)\n([ \t]*)\]', raw, re.S)
        if m:
            first = m.group(2).split("\n")[1] if "\n" in m.group(2) else m.group(1) + " "
            inner = first[:len(first) - len(first.lstrip())]
            body = ",".join(f"\n{inner}{json.dumps(u, ensure_ascii=False)}" for u in keep)
            new = f'\n{m.group(1)}"unverified": [{body}\n{m.group(3)}]' if keep else f'\n{m.group(1)}"unverified": []'
            raw = raw[:m.start()] + new + raw[m.end():]
        else:
            issue["unverified"] = keep
            raw = json.dumps(issue, ensure_ascii=False, indent=1) + "\n"
        need(json.loads(raw).get("unverified") == keep, f"clean failed on {path}")
        path.write_text(raw, encoding="utf-8")
    print(f"clean {path}: dropped {len(before) - len(keep)} of {len(before)} unverified notes")
    for u in before:
        if u not in keep:
            print(f"  dropped: {u}")


def load_issues():
    out = []
    for f in sorted(ISSUES.glob("*.json")):
        issue = json.loads(f.read_text(encoding="utf-8"))
        validate(issue, f)
        issue["_slug"] = f.stem
        out.append(issue)
    # Newest first; on the same date the daily issue comes before the weekly review.
    out.sort(key=lambda i: (i["date"], i["kind"] == "daily"), reverse=True)
    return out


def lt_date(d):
    dt = datetime.strptime(d, "%Y-%m-%d")
    return f"{dt.year} m. {MONTHS[dt.month - 1]} {dt.day} d."


CSS = """
:root{--bg:#f6f8f7;--surface:#fff;--fg:#17211d;--muted:#56645e;--line:#d9e1dd;--accent:#0f6b4a;--accent-soft:#e2f0ea;--warn:#8a5a00;--warn-soft:#fbf1dc;
--display:"Literata",Georgia,"Times New Roman",serif;--body:"Source Sans 3",-apple-system,"Segoe UI",Roboto,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#101614;--surface:#17201c;--fg:#e4ebe7;--muted:#9aaba3;--line:#2a3832;--accent:#5cc79a;--accent-soft:#1b3329;--warn:#e3b55a;--warn-soft:#33290f;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--body);font-size:17px;line-height:1.6}
.wrap{max-width:760px;margin:0 auto;padding:32px max(16px,env(safe-area-inset-right,0px)) 64px max(16px,env(safe-area-inset-left,0px));display:grid;gap:36px}
nav{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;font-size:15px}
nav .brand{font-family:var(--display);font-weight:700;font-size:20px;color:var(--fg);text-decoration:none;margin-right:auto}
nav a{color:var(--accent);text-decoration:none}
nav a:hover,nav a:focus-visible{text-decoration:underline}
header{display:grid;gap:8px}
.kicker{font-family:var(--mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.new{background:var(--accent);color:var(--bg);border-radius:4px;padding:1px 6px}
h1{font-family:var(--display);font-weight:700;font-size:clamp(28px,6vw,42px);line-height:1.15;margin:0;text-wrap:balance}
h2{font-family:var(--display);font-weight:500;font-size:23px;margin:0 0 12px;text-wrap:balance}
section{min-width:0}
ul,ol{margin:0;padding-left:20px;display:grid;gap:10px}
li::marker{color:var(--accent)}
b{font-weight:600}
.why{display:block;color:var(--muted);font-size:15px}
.more{display:block;width:fit-content;font-family:var(--mono);font-size:12px;color:var(--accent);text-decoration:none;margin-top:2px}
.more:hover{text-decoration:underline}
.top{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:20px 22px}
.top li::marker{font-family:var(--mono)}
.tbl{overflow-x:auto;margin:4px 0 14px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:16px}
caption{text-align:left;font-weight:600;padding-bottom:6px}
th,td{text-align:left;padding:8px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
th{font-family:var(--mono);font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:500}
.opinion{display:inline-block;font-family:var(--mono);font-size:11px;letter-spacing:.06em;text-transform:uppercase;background:var(--accent-soft);color:var(--accent);padding:1px 6px;border-radius:4px;margin-right:4px;vertical-align:2px}
.unverified{background:var(--warn-soft);border-radius:10px;padding:18px 22px}
.unverified h2{color:var(--warn)}
.when{font-family:var(--mono);font-size:14px;color:var(--accent);margin-right:6px}
.src{font-size:15px;color:var(--muted);display:grid;gap:12px}
.src h3{font-family:var(--mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;margin:0 0 4px;color:var(--fg);font-weight:500}
.src a{color:var(--accent);text-decoration:none;margin-right:12px;display:inline-block}
a:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:2px}
.archive{list-style:none;padding:0;gap:0}
.archive li{border-bottom:1px solid var(--line);padding:12px 0;display:flex;gap:14px;flex-wrap:wrap}
.archive a{color:var(--fg);font-weight:600;text-decoration:none}
.archive a:hover{color:var(--accent)}
.archive .d{font-family:var(--mono);font-size:14px;color:var(--muted);min-width:100px}
.sub{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:18px 22px;display:grid;gap:10px}
.sub code{font-family:var(--mono);font-size:14px;background:var(--accent-soft);padding:2px 6px;border-radius:4px;word-break:break-all}
.btn{font:inherit;font-size:15px;background:var(--accent);color:var(--bg);border:0;border-radius:6px;padding:6px 14px;cursor:pointer;justify-self:start}
.toc{display:flex;flex-wrap:wrap;gap:8px}.toc a{font-size:15px;color:var(--fg);text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:4px 12px;background:var(--surface)}.toc a:hover,.toc a:focus-visible{border-color:var(--accent);color:var(--accent)}.toc span{font-family:var(--mono);font-size:12px;color:var(--muted)}
section{scroll-margin-top:12px}
footer{color:var(--muted);font-size:14px;border-top:1px solid var(--line);padding-top:16px}
.story summary{display:inline-block;font-family:var(--mono);font-size:12px;color:var(--accent);cursor:pointer;margin-top:2px;list-style:none}
.story summary::-webkit-details-marker{display:none}
.story summary::after{content:" ▾"}.story[open] summary::after{content:" ▴"}
.story summary:hover,.story summary:focus-visible{text-decoration:underline}
.story .body{display:grid;gap:10px;margin:10px 0 4px;padding-left:14px;border-left:2px solid var(--accent-soft)}
.story .body p{margin:0}
.jump{color:inherit;text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
.upd{background:var(--surface);border:2px solid var(--accent);border-radius:10px;padding:20px 22px}
.upd h2{color:var(--accent)}
.upd .sec{font-family:var(--mono);font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-right:6px}
.jump:hover,.jump:focus-visible{color:var(--accent);text-decoration-color:var(--accent)}
li[id]{scroll-margin-top:16px}
li:target{background:var(--accent-soft);border-radius:6px;box-shadow:0 0 0 6px var(--accent-soft)}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,500;7..72,700'
         '&family=Source+Sans+3:wght@400;600&family=IBM+Plex+Mono:wght@500&display=swap">')

NEW_BADGE_JS = """<script>
(function(){try{var k='naujienos-last-seen',d=document.body.dataset.latest,s=localStorage.getItem(k);
if(s&&d>s){var b=document.getElementById('new');if(b)b.hidden=false}
localStorage.setItem(k,d)}catch(e){}})();
</script>"""


def page(title, body, rel, latest_date):
    return f"""<!doctype html>
<html lang="lt"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)}</title>
<link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="{rel}feed.xml">
<link rel="manifest" href="{rel}manifest.webmanifest"><meta name="theme-color" content="#0f6b4a">
<link rel="icon" type="image/png" href="{rel}icon-192.png"><link rel="apple-touch-icon" href="{rel}apple-touch-icon.png"><meta name="apple-mobile-web-app-title" content="{SITE_NAME}">
{FONTS}<style>{CSS}</style></head>
<body data-latest="{escape(latest_date)}"><div class="wrap">
<nav><a class="brand" href="{rel}index.html">{SITE_NAME}</a><a href="{rel}archyvas.html">Archyvas</a><a href="{rel}prenumerata.html">Prenumeruoti</a></nav>
{body}
<footer>Naujas numeris kasdien apie 8 val., papildymas apie 14 val. Lietuvos laiku. Faktai tikrinami keliuose šaltiniuose, prognozės pažymėtos „Mano vertinimas“. Parengė Claude.</footer>
</div>{NEW_BADGE_JS}
<script>window.NAUJIENOS_PUSH={json.dumps({"sw": rel + "sw.js", "worker": PUSH["worker"], "vapid": PUSH["vapid_public"]})}</script>
<script src="{rel}app.js" defer></script></body></html>
"""


def render_item(it, anchor="", body=None):
    parts = []
    if "label" in it:
        parts.append(f"<b>{escape(it['label'])}.</b> ")
    parts.append(escape(it["text"]))
    if "opinion" in it:
        parts.append(f' <span class="opinion">Mano vertinimas</span>{escape(it["opinion"])}')
    if "why" in it:
        parts.append(f'<span class="why">{escape(it["why"])}</span>')
    link = ""
    if "url" in it:
        host = urllib.parse.urlsplit(it["url"]).hostname or ""
        host = host.removeprefix("www.")
        link = f'<a class="more" href="{escape(it["url"])}" target="_blank" rel="noopener">Originalas: {escape(host)} →</a>'
    body = body or it.get("body")
    if body:
        paras = "".join(f"<p>{escape(b)}</p>" for b in body)
        parts.append(f'<details class="story"><summary>Skaityti plačiau</summary><div class="body">{paras}</div></details>')
    parts.append(link)
    ident = f' id="{anchor}"' if anchor else ""
    return f"<li{ident}>" + "".join(parts) + "</li>"


def render_top(t, anchors):
    head = escape(top_text(t))
    target = anchors.get(t.get("url")) if isinstance(t, dict) else None
    if target:
        # The longer text is shown on the item the headline jumps to, so Trumpai stays a short list.
        return f'<li><a class="jump" href="#{target}">{head}</a></li>'
    if not is_story(t):
        return f"<li>{head}</li>"
    paras = "".join(f"<p>{escape(b)}</p>" for b in t["body"])
    link = ""
    if "url" in t:
        host = (urllib.parse.urlsplit(t["url"]).hostname or "").removeprefix("www.")
        link = f'<a class="more" href="{escape(t["url"])}" target="_blank" rel="noopener">Originalus straipsnis: {escape(host)} →</a>'
    return (f'<li>{head}<details class="story"><summary>Skaityti plačiau</summary>'
            f'<div class="body">{paras}{link}</div></details></li>')


def stamp(issue):
    """What the "Nauja" badge compares: the date, plus a suffix once the afternoon update is out."""
    return issue["date"] + ("-u" if "update" in issue else "")


def render_update(u):
    items = []
    for it in u["items"]:
        li = render_item(it)
        items.append(li.replace("<li>", f'<li><span class="sec">{escape(it["section"])}</span>', 1))
    return (f'<section class="upd" id="atnaujinta"><h2>Atnaujinta {escape(u["time"])}</h2><ul>'
            + "".join(items) + "</ul></section>")


def render_weekly_link(weekly, rel):
    return (f'<section class="sub"><h2>Savaitės apžvalga</h2><p>Svarbiausios savaitės naujienos vienoje vietoje.</p>'
            f'<a class="more" href="{rel}i/{escape(weekly["_slug"])}.html">{escape(weekly["title"])}, {escape(weekly["period"])} →</a></section>')


def render_issue(issue, is_latest):
    kind = "Savaitės apžvalga" if issue["kind"] == "weekly" else "Dienos naujienos"
    badge = '<span class="new" id="new" hidden>Nauja</span>' if is_latest else ""
    h = [f'<header><div class="kicker"><span>{kind} · {escape(lt_date(issue["date"]))}</span>{badge}</div>'
         f'<h1>{escape(issue["title"])}, {escape(issue["period"])}</h1></header>']
    if "update" in issue:
        h.append(render_update(issue["update"]))
    # Each top headline links to the section item with the same url, so the reader can jump to it.
    anchors = {}
    for n, s in enumerate(issue["sections"]):
        for m, it in enumerate(s.get("items", [])):
            if "url" in it:
                anchors.setdefault(it["url"], f"s{n}-{m}")
    top_bodies = {anchors[t["url"]]: t["body"] for t in issue["top"] if is_story(t) and t.get("url") in anchors}
    h.append('<section class="top"><h2>Trumpai</h2><ol>' +
             "".join(render_top(t, anchors) for t in issue["top"]) + "</ol></section>")
    toc = [(f"s{n}", s["title"], len(s.get("items", []))) for n, s in enumerate(issue["sections"])]
    h.append('<nav class="toc">' + "".join(f'<a href="#{a}">{escape(t)} <span>{c}</span></a>' for a, t, c in toc) + "</nav>")
    for n, s in enumerate(issue["sections"]):
        h.append(f'<section id="s{n}"><h2>{escape(s["title"])}</h2>')
        if "table" in s:
            t = s["table"]
            cap = f"<caption>{escape(t['caption'])}</caption>" if t.get("caption") else ""
            head = "".join(f"<th>{escape(c)}</th>" for c in t["head"])
            rows = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in r) + "</tr>" for r in t["rows"])
            h.append(f'<div class="tbl"><table>{cap}<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>')
        if s.get("items"):
            h.append("<ul>" + "".join(render_item(it, f"s{n}-{m}", top_bodies.get(f"s{n}-{m}")) for m, it in enumerate(s["items"])) + "</ul>")
        h.append("</section>")
    if issue.get("watch"):
        h.append("<section><h2>Ką stebėti</h2><ul>" + "".join(
            f'<li><span class="when">{escape(w["when"])}</span>{escape(w["text"])}</li>' for w in issue["watch"]) + "</ul></section>")
    if issue.get("unverified"):
        h.append('<section class="unverified"><h2>Nepatvirtinta</h2><ul>' +
                 "".join(f"<li>{escape(u)}</li>" for u in issue["unverified"]) + "</ul></section>")
    src = ['<section class="src"><h2>Šaltiniai</h2>']
    for g in issue["sources"]:
        links = "".join(f'<a href="{escape(l["url"])}" rel="noopener">{escape(l["title"])}</a>' for l in g.get("links", []))
        src.append(f"<div><h3>{escape(g['group'])}</h3>{links}</div>")
    src.append("</section>")
    h.append("".join(src))
    return "\n".join(h)


def render_archive(issues):
    rows = "".join(
        f'<li><span class="d">{escape(i["date"])}</span><a href="i/{escape(i["_slug"])}.html">'
        f'{escape(i["title"])}, {escape(i["period"])}</a></li>' for i in issues)
    return f'<header><h1>Archyvas</h1></header><section><ul class="archive">{rows}</ul></section>'


def render_subscribe():
    feed = BASE_URL + "feed.xml"
    return f"""<header><h1>Prenumeruoti</h1></header>
<section class="sub"><h2>Programėlė telefone</h2>
<p>Įdiekite svetainę kaip programėlę. Ji atsidarys iš pradžios ekrano be naršyklės juostų. Android telefone spauskite mygtuką arba naršyklės meniu pasirinkite „Įdiegti programą“.</p>
<button class="btn" id="install" type="button" hidden>Įdiegti programėlę</button>
<p id="install-note"></p></section>
<section class="sub"><h2>Pranešimai</h2>
<p>Kas rytą, kai paskelbiamas naujas numeris, ir po pietų, kai jis papildomas, telefone gausite trumpą pranešimą su svarbiausia naujiena.</p>
<button class="btn" id="push" type="button" hidden>Įjungti pranešimus</button>
<p id="push-note"></p></section>
<section class="sub"><h2>Naršyklėje</h2>
<p>Išsisaugokite šį puslapį žymėse. Grįžus, prie naujo numerio matysite žymą „Nauja“.</p></section>
<section class="sub"><h2>RSS skaitytuvu</h2>
<p>Įklijuokite šį adresą į bet kurį RSS skaitytuvą, pavyzdžiui Feedly, Inoreader ar NetNewsWire. Naujas numeris atsiras kiekvieną rytą.</p>
<code id="feed">{escape(feed)}</code>
<button class="btn" id="copy" type="button">Kopijuoti adresą</button></section>
<script>
document.getElementById('copy').addEventListener('click',function(){{var t=document.getElementById('feed').textContent,b=this;
(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){{b.textContent='Nukopijuota'}},function(){{
var r=document.createRange();r.selectNodeContents(document.getElementById('feed'));var s=getSelection();s.removeAllRanges();s.addRange(r)}})}});
</script>"""


def render_feed(issues):
    items = []
    for i in issues[:30]:
        dt = datetime.strptime(i["date"], "%Y-%m-%d").replace(hour=8 if i["kind"] == "weekly" else 6, tzinfo=timezone.utc)
        url = f"{BASE_URL}i/{i['_slug']}.html"
        if "update" in i:
            u = i["update"]
            udesc = "<ul>" + "".join(f"<li>{escape(it['text'])}</li>" for it in u["items"]) + "</ul>"
            items.append(
                f"<item><title>Atnaujinta {escape(u['time'])}, {escape(i['period'])}</title><link>{url}#atnaujinta</link>"
                f"<guid isPermaLink=\"true\">{url}#atnaujinta</guid><pubDate>{format_datetime(dt.replace(hour=12))}</pubDate>"
                f"<description>{escape(udesc)}</description></item>")
        desc = "<ol>" + "".join(f"<li>{escape(top_text(t))}</li>" for t in i["top"]) + "</ol>"
        items.append(
            f"<item><title>{escape(i['title'])}, {escape(i['period'])}</title><link>{url}</link>"
            f"<guid isPermaLink=\"true\">{url}</guid><pubDate>{format_datetime(dt)}</pubDate>"
            f"<description>{escape(desc)}</description></item>")
    now = format_datetime(datetime.now(timezone.utc))
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<rss version="2.0"><channel><title>{SITE_NAME}</title>'
            f"<link>{BASE_URL}</link><description>Kasdienės naujienos lietuviškai: pasaulis, Lietuva, namų ūkis, rinkos ir AI.</description>"
            f"<language>lt</language><lastBuildDate>{now}</lastBuildDate>{''.join(items)}</channel></rss>\n")


def build():
    issues = load_issues()
    need(issues, "no issues found")
    # The front page shows the newest daily issue. A weekly review from the same or the previous day is linked under it.
    latest = next((i for i in issues if i["kind"] == "daily"), issues[0])
    weekly = next((i for i in issues if i["kind"] == "weekly"), None)
    (SITE / "i").mkdir(parents=True, exist_ok=True)
    d = stamp(latest)
    front = render_issue(latest, True)
    if weekly and weekly is not latest and (datetime.strptime(latest["date"], "%Y-%m-%d")
                                            - datetime.strptime(weekly["date"], "%Y-%m-%d")).days <= 1:
        front = front.replace('<section class="top">', render_weekly_link(weekly, "") + '<section class="top">', 1)
    (SITE / "index.html").write_text(page(f"{SITE_NAME}", front, "", d), encoding="utf-8")
    for i in issues:
        (SITE / "i" / f"{i['_slug']}.html").write_text(
            page(f"{i['title']}, {i['period']}", render_issue(i, False), "../", d), encoding="utf-8")
    (SITE / "archyvas.html").write_text(page(f"Archyvas · {SITE_NAME}", render_archive(issues), "", d), encoding="utf-8")
    (SITE / "prenumerata.html").write_text(page(f"Prenumeruoti · {SITE_NAME}", render_subscribe(), "", d), encoding="utf-8")
    (SITE / "feed.xml").write_text(render_feed(issues), encoding="utf-8")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")
    for f in STATIC.iterdir():
        shutil.copy2(f, SITE / f.name)
    print(f"built {len(issues)} issues, latest {d}")


if __name__ == "__main__":
    try:
        if len(sys.argv) >= 3 and sys.argv[1] == "--clean":
            for a in sys.argv[2:]:
                clean(pathlib.Path(a))
        elif len(sys.argv) == 3 and sys.argv[1] == "--check":
            f = pathlib.Path(sys.argv[2])
            issue = json.loads(f.read_text(encoding="utf-8"))
            validate(issue, f)
            # New issues must be full: these minimums apply to --check only, not to old issues.
            items = {s["title"]: len(s.get("items", [])) for s in issue["sections"]}
            total = sum(items.values())
            weekly = issue["kind"] == "weekly"
            mins = {"Pasaulis": 20, "Lietuva": 10, "Namų ūkiui": 3, "Rinkos": 6, "Technologijos ir AI": 8, "Mokslas": 3, "Darbas ir karjera": 4, "Sportas": 3, "Kultūra": 2, "Gerosios naujienos": 3, "Įdomūs faktai": 4}
            need(total >= (110 if weekly else 75), f"only {total} items, need at least {110 if weekly else 75}: {items}")
            for name, n in mins.items():
                need(items.get(name, 0) >= n, f"{name} has {items.get(name, 0)} items, need at least {n}")
            nourl = [s["title"] for s in issue["sections"] for it in s.get("items", []) if "url" not in it]
            need(not nourl, f"{len(nourl)} items have no url, every item needs a link to its main article: {sorted(set(nourl))}")
            need(len(issue["top"]) >= 8, "top needs at least 8 headlines")
            stories = [t for t in issue["top"] if is_story(t)]
            need(len(stories) >= 8, f"only {len(stories)} top entries have body, at least 8 need {{text, body: 3-5 paragraphs, url}}, see prompts/daily.md")
            short = [t["text"][:50] for t in stories if len(t["body"]) < 3 or "url" not in t]
            need(not short, f"top stories need 3-5 body paragraphs and a url: {short}")
            item_urls = {it.get("url") for s in issue["sections"] for it in s.get("items", [])}
            lone = [t["text"][:50] for t in stories if t.get("url") not in item_urls]
            need(not lone, f"each top story url must equal the url of the section item on the same story, so the headline can link to it: {lone}")
            print(f"ok {f}: {total} items {items}")
        else:
            build()
    except (IssueError, ValueError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
