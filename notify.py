#!/usr/bin/env python3
"""Send a Web Push notification about one issue to every subscriber.

Usage: python3 notify.py issues/<date>.json [--update]
With --update it announces the afternoon update of that issue instead of the issue itself.
Needs PUSH_TOKEN and VAPID_PRIVATE_KEY in the environment and the worker url in push.json.
Without them it prints a note and exits 0, so the workflow keeps working before push is set up.
"""
import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request

from build import BASE_URL, PUSH, lt_date, top_text

UA = "Mozilla/5.0 (compatible; LT-News/1.0; +https://senseles.github.io/LT-News/)"

# VAPID "sub" claim: a contact for push services. py_vapid accepts a mailto: address or a bare https origin,
# so the site's origin without its path.
CONTACT = "https://" + urllib.parse.urlsplit(BASE_URL).hostname


def call(path, method="GET", body=None):
    req = urllib.request.Request(PUSH["worker"] + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {os.environ['PUSH_TOKEN']}",
                                          "Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"null")


def main(path, update=False):
    if not (PUSH.get("worker") and os.environ.get("PUSH_TOKEN") and os.environ.get("VAPID_PRIVATE_KEY")):
        print("push not configured, skipping notifications")
        return
    from pywebpush import webpush, WebPushException

    issue = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if update:
        u = issue["update"]
        msg = {"title": f"Naujienos atnaujintos, {u['time']}", "body": u["items"][0]["text"], "url": "./"}
    else:
        name = "Savaitės apžvalga" if issue["kind"] == "weekly" else "Naujienos"
        url = f"./i/{pathlib.Path(path).stem}.html" if issue["kind"] == "weekly" else "./"
        msg = {"title": f"{name}, {lt_date(issue['date'])}", "body": top_text(issue["top"][0]), "url": url}
    payload = json.dumps(msg, ensure_ascii=False)
    subs = call("/list")
    sent = gone = failed = 0
    for sub in subs:
        try:
            webpush(sub, payload, vapid_private_key=os.environ["VAPID_PRIVATE_KEY"],
                    vapid_claims={"sub": CONTACT}, ttl=12 * 3600)
            sent += 1
        except WebPushException as e:
            status = e.response.status_code if e.response is not None else None
            if status in (404, 410):
                call("/unsubscribe", "POST", {"endpoint": sub["endpoint"]})
                gone += 1
            else:
                failed += 1
                print(f"push failed with status {status}", file=sys.stderr)
        except Exception as e:  # one broken subscription must not stop the others
            failed += 1
            # Only the type: the message can contain the subscription endpoint, and the Actions log is public.
            print(f"push failed: {type(e).__name__}", file=sys.stderr)
    print(f"notifications: {sent} sent, {gone} expired and removed, {failed} failed, {len(subs)} subscribers")


if __name__ == "__main__":
    main(sys.argv[1], "--update" in sys.argv[2:])
