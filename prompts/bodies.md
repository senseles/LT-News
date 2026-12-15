# Longer texts for every item

The issue `issues/<TODAY>.json` is already written and checked. Now you write the longer text a reader opens with "Skaityti čia", so they can read the story on our site without leaving it. The link to the original article stays under it.

## Files
The workflow split the items into chunk files in `work/bodies/`. Each file is a JSON list of entries like this:
```json
{"section": "Pasaulis", "s": 0, "i": 3, "text": "the short item text", "url": "https://...", "body": []}
```
Fill `body` with 3 to 5 paragraphs, one string each. Change nothing else in the entry: not `s`, `i`, `text` or `url`. Do not edit the issue file or any other file.

Work file by file. Read one chunk, write all its bodies, save it with Write, then go on. After every few files run `python3 bodies.py check`. It lists what is still missing. Stop when it prints `ok`.

## What to write
- 3 to 5 paragraphs, about 150 to 250 words in total. A small item may be closer to 120 words.
- Cover what happened, the key numbers, who said what, the background and what comes next.
- Use the item text, the article at `url`, and `feeds.md`. Open the article with WebFetch when it is on an open site. The sites listed as blocked in `prompts/daily.md` block WebFetch: use `feeds.md` and other open outlets for those stories.
- Only facts you found in the sources. Never invent numbers, quotes or details. If you know little beyond the item text, write 3 shorter paragraphs rather than padding.
- Your own words. Never copy or translate the source article sentence by sentence. Quote a person only in a short phrase, with their name.
- A forecast goes only in a final paragraph that starts with "Mano vertinimas:".

## Writing rules
Lithuanian. Short sentences, about 8 to 10 words. Facts first. No em-dashes and no hyphen used as a dash. No parenthetical asides. No filler and no closing phrases.
