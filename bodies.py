#!/usr/bin/env python3
"""Longer "Skaityti čia" texts for the Pasaulis and Lietuva items, written in a separate Claude step.

  python3 bodies.py prepare issues/<date>.json   split the items into work/bodies/*.json chunks with empty bodies
  python3 bodies.py check                        report which chunks are still incomplete or invalid
  python3 bodies.py merge issues/<date>.json     copy finished bodies into the issue
  python3 bodies.py guard BEFORE AFTER           fail if the fact check changed structure, labels, urls or sources

Claude fills only the "body" lists in the chunk files. The merge matches each chunk entry to its item by
section, index and text, so a miscounted or edited entry is skipped instead of landing on the wrong item.
"""
import json
import pathlib
import sys

WORK = pathlib.Path(__file__).parent / "work" / "bodies"
CHUNK = 8
# Longer texts cost the most Claude time, so only these sections get them.
SECTIONS = {"Pasaulis", "Lietuva"}


def good_body(b):
    return isinstance(b, list) and 3 <= len(b) <= 5 and all(isinstance(p, str) and p.strip() for p in b)


def prepare(path):
    issue = json.loads(path.read_text(encoding="utf-8"))
    WORK.mkdir(parents=True, exist_ok=True)
    for old in WORK.glob("*.json"):
        old.unlink()
    idx = WORK.parent / "sources" / "index.json"
    saved = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
    # Items behind a Trumpai headline already show that headline's longer text.
    top_urls = {t.get("url") for t in issue["top"] if isinstance(t, dict) and t.get("body")}
    first = {}
    for si, s in enumerate(issue["sections"]):
        for ii, it in enumerate(s.get("items", [])):
            first.setdefault(it.get("url"), (si, ii))
    shown = {first[u] for u in top_urls if u in first}
    n = 0
    for si, s in enumerate(issue["sections"]):
        if s["title"] not in SECTIONS:
            continue
        items = [(ii, it) for ii, it in enumerate(s.get("items", [])) if (si, ii) not in shown]
        for start in range(0, len(items), CHUNK):
            entries = [{"section": s["title"], "s": si, "i": ii, "text": it["text"], "url": it.get("url", ""),
                        "source": saved.get(it.get("url")), "body": []}
                       for ii, it in items[start:start + CHUNK]]
            (WORK / f"{si:02d}-{start:03d}.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
            n += len(entries)
    print(f"prepared {n} items in {len(list(WORK.glob('*.json')))} chunks in {WORK}")


def check():
    todo = []
    for f in sorted(WORK.glob("*.json")):
        try:
            entries = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as e:
            todo.append(f"{f.name}: invalid JSON, {e}")
            continue
        missing = [e["i"] for e in entries if not good_body(e.get("body"))]
        if missing:
            todo.append(f"{f.name}: items {missing} need a body of 3-5 non-empty paragraphs")
    print("\n".join(todo) if todo else "ok: every chunk is complete")


def merge(path):
    issue = json.loads(path.read_text(encoding="utf-8"))
    done = skipped = 0
    for f in sorted(WORK.glob("*.json")):
        try:
            entries = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            print(f"skipping {f.name}: invalid JSON")
            continue
        for e in entries:
            try:
                item = issue["sections"][e["s"]]["items"][e["i"]]
            except (KeyError, IndexError, TypeError):
                skipped += 1
                continue
            # The fact check may reword an item's text; the url still ties the body to its item.
            same = item["text"] == e.get("text") or (e.get("url") and item.get("url") == e["url"])
            if not same or not good_body(e.get("body")):
                skipped += 1
                continue
            item["body"] = [p.strip() for p in e["body"]]
            done += 1
    path.write_text(json.dumps(issue, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    total = sum(len(s.get("items", [])) for s in issue["sections"])
    print(f"merged {done} bodies, skipped {skipped}, {total} items in the issue")


def shape(issue):
    """Everything the fact checker must not change: sections, item count, labels, urls, top urls."""
    return ([(s["title"], [(it.get("label"), it.get("url")) for it in s.get("items", [])]) for s in issue["sections"]],
            [t.get("url") if isinstance(t, dict) else None for t in issue["top"]],
            issue.get("sources"))


def guard(before, after):
    a = json.loads(before.read_text(encoding="utf-8"))
    b = json.loads(after.read_text(encoding="utf-8"))
    if shape(a) != shape(b):
        sys.exit("guard: the fact check changed sections, items, labels, urls or sources")
    print("guard: structure unchanged")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "guard" and len(sys.argv) == 4:
        guard(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
        sys.exit(0)
    if cmd == "prepare" and len(sys.argv) == 3:
        prepare(pathlib.Path(sys.argv[2]))
    elif cmd == "check":
        check()
    elif cmd == "merge" and len(sys.argv) == 3:
        merge(pathlib.Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
