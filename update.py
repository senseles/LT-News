#!/usr/bin/env python3
"""Afternoon update: a few new stories added to today's issue, without touching the morning content.

  python3 update.py morning issues/<date>.json        write work/morning.md, the morning headlines and urls
  python3 update.py check work/update.json            validate the update Claude wrote
  python3 update.py guard BEFORE AFTER                fail if the fact check changed urls, sections or the item count
  python3 update.py merge work/update.json issues/<date>.json   put the update into the issue as "update"

Claude writes only work/update.json. The merge is done by this script, so a mistake in the afternoon
run can never damage the morning issue.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent
WORK = ROOT / "work"
SECTIONS = ["Pasaulis", "Lietuva", "Namų ūkiui", "Rinkos", "Technologijos ir AI", "Mokslas",
            "Darbas ir karjera", "Sportas", "Kultūra", "Gerosios naujienos", "Įdomūs faktai"]
MIN_ITEMS, MAX_ITEMS = 3, 8


class UpdateError(ValueError):
    pass


def need(cond, msg):
    if not cond:
        raise UpdateError(msg)


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def validate(u):
    """Shape check, shared with build.py for the update stored inside an issue."""
    need(isinstance(u, dict), "update must be an object")
    need(is_str(u.get("time")), "update time missing, for example \"14:00\"")
    items = u.get("items")
    need(isinstance(items, list) and MIN_ITEMS <= len(items) <= MAX_ITEMS, f"update needs {MIN_ITEMS} to {MAX_ITEMS} items")
    for it in items:
        need(isinstance(it, dict) and is_str(it.get("text")), "update item text missing")
        need(it.get("section") in SECTIONS, f"update item section must be one of {SECTIONS}: {it.get('section')}")
        for k in ("label", "why", "opinion"):
            need(k not in it or is_str(it[k]), f"{k} must be a non-empty string")
        need(is_str(it.get("url")) and it["url"].startswith("https://"), f"update item url must start with https://: {it.get('url')}")
        b = it.get("body")
        need(isinstance(b, list) and 3 <= len(b) <= 5 and all(is_str(p) for p in b),
             f"update item body must be 3-5 paragraphs: {it['text'][:50]}")


def morning(issue_path):
    issue = json.loads(issue_path.read_text(encoding="utf-8"))
    lines = [f"# Morning issue {issue['date']}: headlines already published", ""]
    for s in issue["sections"]:
        lines.append(f"## {s['title']}")
        for it in s.get("items", []):
            lines.append(f"- {it['text'].split('. ')[0][:160]} | {it.get('url', '')}")
        lines.append("")
    WORK.mkdir(exist_ok=True)
    (WORK / "morning.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {WORK / 'morning.md'}")
    return {it.get("url") for s in issue["sections"] for it in s.get("items", [])}


def check(path, issue_path=None):
    u = json.loads(path.read_text(encoding="utf-8"))
    validate(u)
    urls = [it["url"] for it in u["items"]]
    need(len(set(urls)) == len(urls), "two update items share a url")
    if issue_path:
        issue = json.loads(issue_path.read_text(encoding="utf-8"))
        old = {it.get("url") for s in issue["sections"] for it in s.get("items", [])}
        dup = [x for x in urls if x in old]
        need(not dup, f"these urls are already in the morning issue, the update must bring new stories: {dup}")
    print(f"ok {path}: {len(u['items'])} items")


def shape(u):
    return [(it.get("section"), it.get("label"), it.get("url")) for it in u.get("items", [])]


def guard(before, after):
    a = json.loads(before.read_text(encoding="utf-8"))
    b = json.loads(after.read_text(encoding="utf-8"))
    need(shape(a) == shape(b), "guard: the fact check changed items, sections, labels or urls")
    print("guard: structure unchanged")


def merge(path, issue_path):
    u = json.loads(path.read_text(encoding="utf-8"))
    validate(u)
    issue = json.loads(issue_path.read_text(encoding="utf-8"))
    issue["update"] = {"time": u["time"], "items": u["items"]}
    issue_path.write_text(json.dumps(issue, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"merged {len(u['items'])} update items into {issue_path}")


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["morning"] and len(a) == 2:
            morning(pathlib.Path(a[1]))
        elif a[:1] == ["check"] and len(a) in (2, 3):
            check(pathlib.Path(a[1]), pathlib.Path(a[2]) if len(a) == 3 else None)
        elif a[:1] == ["guard"] and len(a) == 3:
            guard(pathlib.Path(a[1]), pathlib.Path(a[2]))
        elif a[:1] == ["merge"] and len(a) == 3:
            merge(pathlib.Path(a[1]), pathlib.Path(a[2]))
        else:
            sys.exit(__doc__)
    except (UpdateError, ValueError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
