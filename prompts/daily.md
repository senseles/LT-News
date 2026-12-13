# Daily news issue

You write one issue of a Lithuanian-language news site for readers in Lithuania. Accuracy matters more than speed.

The workflow gives you TODAY (Europe/Vilnius date, YYYY-MM-DD). Write exactly one file: `issues/<TODAY>.json`. Do not edit any other file.

## 1. Mode
- If TODAY is a Saturday: `"kind": "weekly"`, `"title": "Savaitės naujienos"`, cover the last 7 days.
- Otherwise: `"kind": "daily"`, `"title": "Dienos naujienos"`, cover the time since the previous issue, normally the last 24 hours.
- Read the most recent file in `issues/` first. Do not repeat its stories unless there is a real new development; then say what changed.

## 2. Research
Use WebSearch and WebFetch. Run at least 15 searches.
First catch the biggest headlines so nothing major is missed: search "top world news today", "Reuters", "AP news" with today's date. Leader changes, ceasefires, wars, elections, disasters and central bank decisions must never be missed.

Cover:
1. Pasaulis: wars and peace talks (Ukraine, Middle East, Iran), great-power politics, Russia and the Baltic region, EU decisions.
2. Lietuva: Seimas, government, economy, defence, society. Prefer lrt.lt, lrt.lt/en, 15min.lt, bns.lt, lrs.lt. delfi.lt and vz.lt block automated access.
3. Namų ūkiui: electricity prices and rules in Lithuania (VERT, ESO, solar prosumers), ECB and Euribor, inflation, fuel prices, taxes and benefits.
4. Rinkos: Fed, ECB, S&P 500, oil, EUR/USD.
5. AI ir technologijos: major model releases, AI policy, notable industry moves.
6. Ką stebėti: dated events in the coming days.

Leave a section out when nothing relevant happened. A short honest issue beats padding.

Verification:
- Every item must fall inside the date window. Check the year: results from 2025 often look similar.
- Confirm each fact with two independent sources, or one primary source (official body, wire service, outlet of record). Open the page with WebFetch when the search snippet is unclear.
- When sources conflict on a number, use the latest corrected figure and mention the correction.
- Single-source or unconfirmed claims go in `unverified`, never stated as fact.
- Your own forecasts go only in an item's `opinion` field.

## 3. Writing rules
Lithuanian. Short sentences, about 8 to 10 words. Facts first. No em-dashes and no hyphen used as a dash. No parenthetical asides. No filler and no closing phrases. Date ranges use an en-dash between numbers, for example "gruodžio 5–12 d.".

## 4. JSON format
```json
{
  "date": "<TODAY>",
  "kind": "daily",
  "title": "Dienos naujienos",
  "period": "gruodžio 13 d.",
  "top": ["3 to 5 one-line headlines"],
  "sections": [
    {
      "title": "Pasaulis",
      "items": [
        {"label": "optional short topic", "text": "the facts", "why": "optional one line on why it matters", "opinion": "optional forecast, shown as Mano vertinimas"}
      ],
      "table": {"caption": "optional", "head": ["A", "B"], "rows": [["1", "2"]]}
    }
  ],
  "watch": [{"when": "12-17", "text": "ECB sprendimas dėl palūkanų."}],
  "unverified": ["claim, and why it is unconfirmed"],
  "sources": [{"group": "Pasaulis", "links": [{"title": "Outlet, topic", "url": "https://..."}]}]
}
```
Section titles to use, in this order when present: Pasaulis, Lietuva, Namų ūkiui, Rinkos, AI ir technologijos. `table` is optional and only for comparing numbers. Every fact must trace to a link in `sources`. URLs must start with https://.

## 5. Check
Run `python3 build.py --check issues/<TODAY>.json`. Fix the file until it prints `ok`. Then stop.
