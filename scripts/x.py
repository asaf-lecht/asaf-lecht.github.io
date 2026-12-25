"""Posts a new column to X: title, subtitle and link (X adds the picture from the page itself).

Once per column (remembered in _data/x.yml), only in the 3 days after its date. "x: false" in the column skips it.
Needs four secrets from the X developer console: X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, X_ACCESS_SECRET.
X charges for every post with a link ($0.20 in December 2026).
"""
import base64, hashlib, hmac, json, os, secrets, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
import yaml
from mail import SITE, due, live

SENT, API = Path("_data/x.yml"), "https://api.x.com/2"
KEYS = ["X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"]


def header(method, url, key, secret, token, token_secret, nonce=None, stamp=None):
    esc = lambda s: quote(str(s), safe="~")
    o = {"oauth_consumer_key": key, "oauth_nonce": nonce or secrets.token_hex(16), "oauth_signature_method": "HMAC-SHA1",
         "oauth_timestamp": stamp or str(int(time.time())), "oauth_token": token, "oauth_version": "1.0"}
    base = "&".join([method, esc(url), esc("&".join(f"{esc(k)}={esc(o[k])}" for k in sorted(o)))])
    o["oauth_signature"] = base64.b64encode(hmac.new(f"{esc(secret)}&{esc(token_secret)}".encode(), base.encode(), hashlib.sha1).digest()).decode()
    return "OAuth " + ", ".join(f'{esc(k)}="{esc(v)}"' for k, v in sorted(o.items()))


def call(method, path, data=None):
    url = API + path
    req = urllib.request.Request(url, json.dumps(data).encode() if data else None,
                                 {"Authorization": header(method, url, *(os.environ[k].strip() for k in KEYS)), "Content-Type": "application/json"}, method=method)
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))["data"]
    except urllib.error.HTTPError as e:
        sys.exit(f"X answered {e.code}: {e.read().decode()[:300]}")


def text(c, url):
    head, sub = c["title"], c.get("subtitle", "")
    room = 280 - 23 - 4 - len(head)  # X counts every link as 23 characters
    if len(sub) > room:
        sub = sub[:room - 1].rsplit(" ", 1)[0] + "…"
    return "\n\n".join(p for p in (head, sub, url) if p)


def main():
    if not all(os.environ.get(k) for k in KEYS):
        return print("::notice::No X keys yet, nothing was posted.")
    if os.environ.get("CHECK") == "true":
        return print("Connected as", call("GET", "/users/me")["username"], "- nothing was posted.")
    sent = (yaml.safe_load(SENT.read_text(encoding="utf-8")) if SENT.exists() else None) or []
    for slug, c in due(datetime.now(timezone.utc).date()):
        if slug in sent or c.get("x") is False:
            continue
        url = f"{SITE}/{slug}/"
        if not live(url):
            sys.exit(f"{slug} is not live, not posted")
        call("POST", "/tweets", {"text": text(c, url)})
        sent.append(slug)
        SENT.write_text(yaml.safe_dump(sent), encoding="utf-8")
        print("Posted", slug)


if __name__ == "__main__":
    main()
