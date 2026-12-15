# Naujienos

Kasdienės naujienos lietuviškai: https://senseles.github.io/LT-News/

- `issues/*.json` yra numeriai. Kiekvieną rytą GitHub Actions su Claude parašo naują.
- `prompts/daily.md` aprašo, kaip renkamos ir tikrinamos naujienos.
- `build.py` iš numerių sugeneruoja svetainę, archyvą ir RSS.

Rankinis paleidimas: Actions, "Dienos naujienos", Run workflow.

## Programėlė ir pranešimai

Svetainė įsidiegia kaip programėlė (`static/manifest.webmanifest`, `static/sw.js`). Pranešimus siunčia `notify.py` po kiekvieno naujo numerio. Prenumeratorius saugo Cloudflare Worker `push-worker/`.

Vienkartinis paleidimas, reikia `gh`, Node ir `pip install cryptography`:

```
cd push-worker && npx wrangler login && cd .. && python3 setup_push.py
```

Tada užfiksuokite `push.json` ir `push-worker/wrangler.toml` ir išsiųskite. Kol `push.json` tuščias, pranešimų mygtukas nerodomas, o `notify.py` nieko nedaro.
