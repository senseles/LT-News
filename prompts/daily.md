# Daily news issue

You write one issue of a Lithuanian-language news site for readers in Lithuania. Accuracy matters more than speed.

The workflow gives you TODAY (Europe/Vilnius date, YYYY-MM-DD), MODE (daily or weekly) and ISSUE, the file to write. Write exactly one file: ISSUE. Do not edit any other file.

## 1. Mode
- MODE daily: `"kind": "daily"`, `"title": "Dienos naujienos"`, cover the time since the previous daily issue, normally the last 24 hours. There is a daily issue every day, Saturday included.
- MODE weekly: `"kind": "weekly"`, `"title": "Savaitės naujienos"`, cover the last 7 days. It is an extra review on Saturday, next to that day's daily issue. Read the daily issues of the week in `issues/` and pick the stories that mattered most, with their latest developments.
- If ISSUE already exists, it is an earlier draft: ignore its content and write the whole issue again from fresh research.
- MODE daily: read the most recent daily issue dated BEFORE today. Do not repeat its stories unless there is a real new development; then say what changed.

## 2. Research
First read `prompts/saltiniai.md`: it lists the preferred outlets in priority order. Prefer higher outlets when several cover the same story, and use them for the item `url`.
Then read `feeds.md`. The workflow downloaded it just before you started. It holds recent headlines, summaries and links from outlets that block your WebFetch, such as The Guardian, Reuters, The Economist, BBC and Verslo žinios. Each line is `time | title | summary | link`.
- Go through every story in feeds.md and decide which belong in the issue.
- Guardian entries include the start of the article body. Treat that as the article text: you may state facts from it and use its link as the item `url`.
- Reuters links in feeds.md are Google News redirects. Never use them as a url. Find the reuters.com article address with WebSearch, or use another outlet's article.
- For other feed entries, the summary is only a lead. Confirm the facts in an article you can open, then use the preferred outlet's link as `url`.
Use WebSearch and WebFetch. Make at least 80 research calls before you write the file, and keep count.

These sites block WebFetch, so never try to open them: theguardian.com, bbc.com, reuters.com, economist.com, apnews.com, dw.com, politico.eu, delfi.lt, vz.lt, lrytas.lt, 15min.lt. Use their stories through feeds.md and their links as described above.

For world news, start by opening these section pages with WebFetch and listing every story from the date window:
- https://www.aljazeera.com/news/
- https://www.euronews.com/news/europe
- https://www.euronews.com/news/international
- https://www.france24.com/en/europe/
- https://www.france24.com/en/americas/
- https://www.france24.com/en/asia-pacific/
- https://www.france24.com/en/africa/
- https://www.france24.com/en/middle-east/
- https://abcnews.com/International
- https://www.sbs.com.au/news/topic/world
Use other open outlets too, for example nbcnews.com, cbsnews.com, cnbc.com, usnews.com, timesofisrael.com and scmp.com. Follow the priority order in prompts/saltiniai.md when choosing the item `url`.
For Ukraine and Russia, prefer The Guardian, ABC News, SBS News, Reuters and BBC. Use kyivindependent.com or kyivpost.com only for front-line and Ukrainian domestic details that the higher outlets do not carry. Never take a top story's `url` from a Ukrainian outlet when a higher outlet covers the same story.
Open the individual articles you use. Confirm big claims with a second independent outlet.
For Lithuania, open https://www.lrt.lt/en/news-in-english and https://www.lrt.lt/naujienos/lietuvoje.
First catch the biggest headlines so nothing major is missed: search "top world news today", "Reuters", "AP news" with today's date. Leader changes, ceasefires, wars, elections, disasters and central bank decisions must never be missed.

Cover:
1. Pasaulis: this is the main section and must be the longest. Give 8 to 12 items, more on a weekly issue. Go region by region and include every story a well-informed reader would expect:
   - Europe and the EU, including Germany, France, Poland, the UK and the Nordics.
   - Ukraine and Russia, and security in the Baltic region.
   - The Middle East: Israel, Gaza, Iran, the Gulf.
   - The United States: politics, courts, economy, foreign policy.
   - China, Taiwan, Japan, Korea and India.
   - Africa and Latin America: elections, conflicts, disasters.
   - Global issues: climate and weather disasters, health and epidemics, migration, major trials, science and space.
   Run separate searches per region, for example "Europe news today", "Asia news today", "Africa news today", "Latin America news today".
2. Lietuva: Seimas, government, economy, defence, society. Prefer lrt.lt, lrt.lt/en, 15min.lt, bns.lt, lrs.lt. delfi.lt and vz.lt block automated access.
3. Namų ūkiui: electricity prices and rules in Lithuania (VERT, ESO, solar prosumers), ECB and Euribor, inflation, fuel prices, taxes and benefits.
4. Rinkos: Fed, ECB, S&P 500, oil, EUR/USD.
5. AI ir technologijos: major model releases, AI policy, notable industry moves.
6. Ką stebėti: dated events in the coming days.

Readers want a full, rich picture of the day, like a thick morning newspaper. Aim for volume as well as accuracy. Target counts for a daily issue:

| Section | Items | What goes in |
|---|---|---|
| top | 10 | the day's biggest headlines |
| Pasaulis | 20 to 30 | every region, see the list above |
| Lietuva | 10 to 15 | politics, economy, defence, courts, health, education, regions |
| Namų ūkiui | 4 to 8 | energy, prices, taxes, benefits, loans, fuel |
| Rinkos | 8 to 12 | indices in the US, Europe and Asia, Baltic stocks, currencies, oil and gas, gold, crypto, big company results and deals |
| Technologijos ir AI | 10 to 15 | AI models and policy, big tech, gadgets and launches, cybersecurity, telecoms, startups including Baltic ones |
| Mokslas | 4 to 8 | research results, space, medicine, climate science |
| Darbas ir karjera | 5 to 8 | job market, salaries, layoffs and hiring, in-demand professions, remote work, how AI changes jobs, Lithuanian labour news |
| Sportas | 4 to 8 | results and big events, Lithuanian athletes and basketball |
| Kultūra | 3 to 6 | film, music, books, exhibitions, awards |
| Gerosios naujienos | 4 to 6 | real positive news from the window: medical and science breakthroughs, conservation and climate wins, rescues, records, communities and people helping others, good news from Lithuania; each a verified fact with a source |
| Įdomūs faktai | 5 to 8 | surprising verified facts, records, discoveries and curiosities from the news of the window, each with a source |
| Ką stebėti | 6 to 10 | dated events in the coming days |

A weekly issue has about one and a half times as many. In total a daily issue has at least 80 items. Fill the counts with real, verified news from the date window, never with padding, old stories or speculation. Įdomūs faktai must also be real and sourced, never invented trivia. Gerosios naujienos follow the same verification rules as any other section: real events from the date window, no feel-good fluff, no advertising, no recycled old stories, and no exaggerating a small study into a cure. Search for them separately, for example "good news today", "breakthrough", "rescued", "conservation success", and Lithuanian sources for local good news. If a section truly has less, write less there and add more to Pasaulis.
Run separate searches for each section and each region. For Lietuva search politics, economy, defence, crime and courts, health and education, culture and sport, and regional news separately.

Verification:
- Every item must fall inside the date window. Check the year: results from 2025 often look similar.
- Confirm each fact with two independent sources, or one primary source (official body, wire service, outlet of record). Open the page with WebFetch when the search snippet is unclear.
- When sources conflict on a number, use the latest corrected figure and mention the correction.
- `unverified` (shown as "Nepatvirtinta") is for real open questions in the news itself: a claim a party made that nobody confirmed, a disputed cause or culprit, figures that differ between outlets. Write each entry about the news, for example "Revoliucinė gvardija teigia, kad tanklaiviai užplaukė ant minų. Ekspertai abejoja."
- Never write about your own work there. No "straipsnio atidaryti nepavyko", "tik antraštėje", "paimta iš paieškos rezultato", "šio leidimo skiltis trumpa". A claim you could see only in a headline or search snippet and could not confirm is left out of the issue entirely.
- Your own forecasts go only in an item's `opinion` field.
- Every claim must come from a page you actually opened, or from a feeds.md entry. Never fill gaps from memory or background knowledge.
- Name an outlet ("BBC skaičiavimu", "anot The Economist") only if you opened or read that outlet's own article in this run. Otherwise drop the attribution or the claim.
- Keep the source's strength. "Some families welcome it" must not become "families welcome it". "Considered" must not become "agreed". A criticism of one part must not become a criticism of the whole.
- Check the tense and dates against today. Do not describe a future event as past.
- Use correct Lithuanian terms for military and technical words. For example, a glide bomb is "planuojančioji aviacinė bomba".
- People's offices change. Take every title and role from current sources in the window, never from memory.

## 3. Writing rules
Lithuanian. Short sentences, about 8 to 10 words. Facts first. No em-dashes and no hyphen used as a dash. No parenthetical asides. No filler and no closing phrases. Never write about your own work in the text: no "straipsnio atidaryti nepavyko", "remiantis antrašte", "šaltinio atsisiųsti nepavyko". Write only what happened. A fact you could not confirm is left out. Date ranges use an en-dash between numbers, for example "gruodžio 5–12 d.".

## 4. Top stories: Skaityti plačiau
Each of the 10 `top` entries is an object with `text`, `body` and `url`. On the site a reader taps "Skaityti plačiau" and reads `body` without leaving the page. The original article link stays under it.
- `body` is 3 to 5 paragraphs, about 200 to 350 words in total. Each paragraph is one string.
- Write it yourself in Lithuanian from at least two sources. Cover what happened, the key numbers, who said what, the background and what comes next.
- Never copy or translate the source article sentence by sentence. Do not follow the source's paragraph order either. Read the sources, close them, then write the story in your own structure and words. Quote a person only in a short phrase, with their name.
- Every sentence in `body` must be backed by one of the sources you opened for this story. The verification rules above apply to every sentence.
- Same writing rules as section 3. Facts only; a forecast belongs in a separate paragraph that starts with "Mano vertinimas:".
- `url` is the main article you used, the same rule as for items. Every top story must also appear as an item in its section, with exactly the same `url`. The site links the headline to that item.

## 5. JSON format
```json
{
  "date": "<TODAY>",
  "kind": "daily",
  "title": "Dienos naujienos",
  "period": "gruodžio 13 d.",
  "top": [
    {"text": "one-line headline", "body": ["paragraph 1", "paragraph 2", "paragraph 3"], "url": "https://main article"}
  ],
  "sections": [
    {
      "title": "Pasaulis",
      "items": [
        {"label": "optional short topic", "text": "the facts", "why": "optional one line on why it matters", "opinion": "optional forecast, shown as Mano vertinimas", "url": "https://link to the main article for this item"}
      ],
      "table": {"caption": "optional", "head": ["A", "B"], "rows": [["1", "2"]]}
    }
  ],
  "watch": [{"when": "12-17", "text": "ECB sprendimas dėl palūkanų."}],
  "unverified": ["a claim in the news that is disputed or unconfirmed, and who says what"],
  "sources": [{"group": "Pasaulis", "links": [{"title": "Outlet, topic", "url": "https://..."}]}]
}
```
Section titles to use, exactly as written and in this order: Pasaulis, Lietuva, Namų ūkiui, Rinkos, Technologijos ir AI, Mokslas, Darbas ir karjera, Sportas, Kultūra, Gerosios naujienos, Įdomūs faktai. `table` is optional and only for comparing numbers. Every fact must trace to a link in `sources`. URLs must start with https://.
Every item needs `url`: the direct link to the article you opened for that item, not a section or home page. Readers click it to read more. Prefer an open outlet the reader can read without a paywall.

## 6. Check
Write the file section by section: create it with the first sections, then add each further section with Edit, so no single write gets too large. Run `python3 build.py --check <ISSUE>` after each section. You are not done until it prints `ok`. Then stop.
