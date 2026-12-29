# Naujienos

Kasdienės naujienos lietuviškai: https://senseles.github.io/LT-News/

- `issues/*.json` yra numeriai. Kiekvieną rytą GitHub Actions su Claude parašo naują.
- `prompts/daily.md` aprašo, kaip renkamos ir tikrinamos naujienos.
- `build.py` iš numerių sugeneruoja svetainę, archyvą ir RSS.

Apie 14 val. `update.yml` prie dienos numerio prideda 3–8 naujas naujienas. Claude rašo tik `work/update.json` pagal `prompts/update.md`, faktus tikrina pagal `prompts/update-verify.md`, o `update.py` papildymą įrašo į numerį kaip laukelį `update`.

Dienos numeris `issues/<data>.json` būna kasdien, ir šeštadienį. Šeštadienį 10 val. atskiru paleidimu dar parašoma savaitės apžvalga `issues/<data>-savaite.json`.

Visus paleidimus pradeda Cloudflare Worker cron `push-worker/wrangler.toml`. GitHub schedule tik atsarginis. Kas dvi valandas, nuo 08:15 iki 20:15 žiemą, Worker patikrina svetainę ir, jei šiandienos numerio nėra, paleidžia jį iš naujo.

Rankinis paleidimas: Actions, "Dienos naujienos" arba "Popietinis papildymas", Run workflow.

## Programėlė ir pranešimai

Svetainė įsidiegia kaip programėlė (`static/manifest.webmanifest`, `static/sw.js`). Pranešimus siunčia `notify.py` po kiekvieno naujo numerio. Prenumeratorius saugo Cloudflare Worker `push-worker/`.

Vienkartinis paleidimas, reikia `gh`, Node ir `pip install cryptography`:

```
cd push-worker && npx wrangler login && cd .. && python3 setup_push.py
```

Tada užfiksuokite `push.json` ir `push-worker/wrangler.toml` ir išsiųskite. Kol `push.json` tuščias, pranešimų mygtukas nerodomas, o `notify.py` nieko nedaro.
