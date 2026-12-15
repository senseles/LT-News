#!/usr/bin/env python3
"""One-time setup of phone notifications. Run it yourself, from the repo root, after `npx wrangler login`.

It creates the Workers KV namespace, deploys push-worker/, generates the VAPID key pair and a PUSH_TOKEN,
stores the secrets in GitHub (gh) and in the worker (wrangler), and writes the public values to push.json.
The private VAPID value and the token are never printed.

Needs: gh logged in to the repo, Node with npx, and `pip install cryptography`.
"""
import base64
import json
import pathlib
import re
import secrets
import subprocess
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

ROOT = pathlib.Path(__file__).parent
WORKER = ROOT / "push-worker"


def run(cmd, cwd=ROOT, stdin=None):
    r = subprocess.run(cmd, cwd=cwd, input=stdin, text=True, capture_output=True)
    if r.returncode != 0:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
    return r.stdout + r.stderr


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def main():
    if json.loads((ROOT / "push.json").read_text()).get("vapid_public") and "--force" not in sys.argv:
        sys.exit("push is already set up. New keys would cut off every subscriber. Use --force to redo it anyway.")
    toml_path = WORKER / "wrangler.toml"
    toml = toml_path.read_text()
    if "[[kv_namespaces]]" not in toml:
        out = run(["npx", "wrangler", "kv", "namespace", "create", "SUBS"], cwd=WORKER)
        m = re.search(r'"?id"?\s*[=:]\s*"([0-9a-f]{32})"', out)
        if not m:
            sys.exit(f"could not find the namespace id in wrangler output:\n{out}")
        toml_path.write_text(toml + f'\n[[kv_namespaces]]\nbinding = "SUBS"\nid = "{m.group(1)}"\n')
        print("KV namespace created")

    out = run(["npx", "wrangler", "deploy"], cwd=WORKER)
    m = re.search(r"https://[\w.-]+\.workers\.dev", out)
    if not m:
        sys.exit(f"could not find the worker url in wrangler output:\n{out}")
    worker_url = m.group(0)
    print("worker deployed:", worker_url)

    priv = ec.generate_private_key(ec.SECP256R1())
    priv_raw = priv.private_numbers().private_value.to_bytes(32, "big")
    pub_raw = priv.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    token = secrets.token_urlsafe(32)

    run(["gh", "secret", "set", "VAPID_PRIVATE_KEY"], stdin=b64(priv_raw))
    run(["gh", "secret", "set", "PUSH_TOKEN"], stdin=token)
    run(["npx", "wrangler", "secret", "put", "PUSH_TOKEN"], cwd=WORKER, stdin=token)
    print("secrets stored in GitHub and in the worker")

    (ROOT / "push.json").write_text(json.dumps({"worker": worker_url, "vapid_public": b64(pub_raw)}, indent=2) + "\n")
    print("push.json updated. Commit push.json and push-worker/wrangler.toml, then push.")


if __name__ == "__main__":
    main()
