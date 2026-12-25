"""Emails a new column to the subscribers through Kit (free plan, api.kit.com v4).

A column is mailed once, only in the 3 days after its date. "mail: false" in the column skips it.
Kit itself remembers what was sent (the slug is kept in the broadcast's description),
and adds the unsubscribe link to every email. Needs the KIT_API_KEY secret.
"""
import json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
import yaml

SITE, API, WAIT = "https://asaf-lecht.github.io", "https://api.kit.com/v4/broadcasts", 15


def kit(url, data=None):
    req = urllib.request.Request(url, json.dumps(data).encode() if data else None,
                                 {"X-Kit-Api-Key": os.environ["KIT_API_KEY"], "Content-Type": "application/json", "User-Agent": "asaf-lecht-blog"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(f"Kit answered {e.code}: {e.read().decode()[:300]}")


def due(today):
    for f in sorted(Path("_turim").glob("*.md")):
        c = yaml.safe_load(f.read_text(encoding="utf-8").split("---\n", 2)[1])
        if c.get("mail", True) and c.get("published", True) and timedelta(0) <= today - c["date"] <= timedelta(days=3):
            yield f.stem, c


def live(url):
    for _ in range(40):
        try:
            if urllib.request.urlopen(url, timeout=20).status == 200:
                return True
        except urllib.error.URLError:
            pass
        time.sleep(15)
    return False


def body(slug, c):
    url, image = f"{SITE}/{slug}/", (c.get("image") or {}).get("path")
    picture = f'<p><a href="{url}"><img src="{SITE}{image}" alt="{escape(c["image"].get("alt", ""), True)}" width="600" style="width:100%;height:auto"></a></p>' if image else ""
    return (f'<div dir="rtl" style="direction:rtl;text-align:right;font-size:18px;line-height:1.6"><h1>{escape(c["title"])}</h1>'
            f'<p>{escape(c.get("subtitle", ""))}</p>{picture}<p><a href="{url}">לקריאת הטור המלא</a></p><p>אסף לכט</p></div>')


def main():
    if not os.environ.get("KIT_API_KEY"):
        return print("::notice::No KIT_API_KEY secret yet, nothing was mailed.")
    for f in kit(API.replace("broadcasts", "forms"))["forms"]:
        print("Form", f["id"], f["name"])  # the number for kit_form in _config.yml
    if os.environ.get("CHECK") == "true":
        return print("Connected, nothing was mailed.")
    columns = list(due(datetime.now(timezone.utc).date()))
    if not columns:
        return print("No new column.")
    sent = {b.get("description") for b in kit(API + "?per_page=500")["broadcasts"]}
    for slug, c in columns:
        if f"column:{slug}" in sent:
            print(slug, "was already mailed")
            continue
        if not live(f"{SITE}/{slug}/"):
            sys.exit(f"{slug} is not live, not mailed")
        at = (datetime.now(timezone.utc) + timedelta(minutes=WAIT)).strftime("%Y-%m-%dT%H:%M:%SZ")
        b = kit(API, {"subject": c["title"], "preview_text": c.get("subtitle", ""), "content": body(slug, c), "description": f"column:{slug}",
                      "public": False, "published_at": at, "send_at": at, "subscriber_filter": []})["broadcast"]
        print(slug, "goes out at", b["send_at"])


if __name__ == "__main__":
    main()
