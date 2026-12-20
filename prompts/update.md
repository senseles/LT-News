# Afternoon update

The morning issue `issues/<TODAY>.json` is already published. You add a short afternoon update: the few stories that broke or changed since the morning. Accuracy matters more than speed.

The workflow gives you TODAY (Europe/Vilnius date) and TIME (the update time, for example 14:00). Write exactly one file: `work/update.json`. Do not edit the issue or any other file. A script merges your file into the issue.

## 1. What is already published
Read `work/morning.md`. It lists every morning headline and its url. Do not repeat those stories. A story from the morning may return only if there is a real new development since then, for example a vote result, a resignation, a court ruling or a new death toll. Then say clearly what changed, and use a url to the new article, never the morning url.

## 2. Research
Read `prompts/saltiniai.md` for the preferred outlets, then `feeds.md`. The workflow downloaded it just before you started and it holds only the last hours. Each line is `time | title | summary | link`. The rules of `prompts/daily.md` section 2 for feeds.md apply here too: Guardian entries may be used as article text, Reuters Google News links are never a url, other summaries are only a lead.
Then search for the biggest news of the day: "breaking news today", "Reuters", "AP news" with today's date, and LRT for Lithuania. Open https://www.lrt.lt/naujienos/lietuvoje and https://www.aljazeera.com/news/. The sites listed as blocked in `prompts/daily.md` block WebFetch: never try to open them.
Make about 20 to 30 research calls, not more.

## 3. What to choose
Pick 3 to 8 stories. Only stories that happened or changed since the morning issue, and that a well-informed reader would want to know today. Prefer, in this order: big world news, Lithuania, money and prices, technology. Fewer strong stories beat a full list. If only 3 stories are worth it, write 3.
Never pad with old stories, small local events or speculation.

## 4. Verification
The verification rules of `prompts/daily.md` section 2 apply in full. In short:
- Every story falls inside today. Check the year and the tense.
- Confirm each fact with two independent sources, or one primary source.
- Every claim comes from a page you opened in this run, or a feeds.md entry. Never fill gaps from memory.
- Name an outlet only if you read that outlet's own article in this run.
- Keep the source's strength. Take titles and roles from current sources.
- Your own forecast only in `opinion`, or in a final body paragraph that starts with "Mano vertinimas:".

## 5. Writing
Same rules as `prompts/daily.md` section 3: Lithuanian, short sentences of about 8 to 10 words, facts first, no em-dashes, no hyphen used as a dash, no parenthetical asides, no filler. Never write about your own work in the text: no "straipsnio atidaryti nepavyko", "remiantis antrašte", "šaltinio atsisiųsti nepavyko". Write only what happened. A fact you could not confirm is left out.
Each item has `body`: 3 to 5 paragraphs, about 150 to 250 words, written in your own structure and words, never a sentence by sentence translation. Cover what happened, key numbers, who said what, background and what comes next.

## 6. JSON format
```json
{
  "time": "<TIME>",
  "items": [
    {"section": "Pasaulis", "label": "optional short topic", "text": "one or two sentences with the facts", "why": "optional one line on why it matters", "url": "https://direct link to the main article", "body": ["paragraph 1", "paragraph 2", "paragraph 3"]}
  ]
}
```
`section` is one of: Pasaulis, Lietuva, Namų ūkiui, Rinkos, Technologijos ir AI, Mokslas, Darbas ir karjera, Sportas, Kultūra, Gerosios naujienos, Įdomūs faktai. Put the most important story first: it becomes the push notification. Every `url` is the direct article you opened, starts with https:// and is not in `work/morning.md`.

## 7. Check
Run `python3 update.py check work/update.json issues/<TODAY>.json`. You are not done until it prints `ok`. Then stop.
