"""Emails a new column to the subscribers through Kit (free plan, api.kit.com v4).

A column is mailed once, only in the 3 days after its date. Columns that wait together go in one email. "mail: false" in the column skips it.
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
    found = []
    for f in sorted(Path("_turim").glob("*.md")):
        c = yaml.safe_load(f.read_text(encoding="utf-8").split("---\n", 2)[1])
        if c.get("mail", True) and c.get("published", True) and timedelta(0) <= today - c["date"] <= timedelta(days=3):
            found.append((f.stem, c))
    return sorted(found, key=lambda x: x[1]["date"])


def live(url):
    for _ in range(40):
        try:
            if urllib.request.urlopen(url, timeout=20).status == 200:
                return True
        except urllib.error.URLError:
            pass
        time.sleep(15)
    return False


def block(slug, c):
    url, image = f"{SITE}/{slug}/", (c.get("image") or {}).get("path")
    picture = f'<p><a href="{url}"><img src="{SITE}{image}" alt="{escape(c["image"].get("alt", ""), True)}" width="360" style="width:100%;max-width:360px;height:auto"></a></p>' if image else ""
    return (f'<h1>{escape(c["title"])}</h1><p>{escape(c.get("subtitle", ""))}</p>{picture}'
            f'<p><a href="{url}">לקריאת הטור המלא</a></p>')


def body(columns):
    return ('<div dir="rtl" style="direction:rtl;text-align:right;font-size:18px;line-height:1.6">'
            + "<hr>".join(block(*x) for x in columns) + f'<p>אסף לכט</p><p><a href="{SITE}/">לכל הטורים</a></p></div>')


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
    sent = {x for b in kit(API + "?per_page=500")["broadcasts"] for x in (b.get("description") or "").split()}
    waiting = [(slug, c) for slug, c in columns if f"column:{slug}" not in sent]
    if not waiting:
        return print("Everything was already mailed.")
    for slug, _ in waiting:
        if not live(f"{SITE}/{slug}/"):
            sys.exit(f"{slug} is not live, not mailed")
    waiting.reverse()  # the newest first
    first = waiting[0][1]
    more = " | ".join(c["title"] for _, c in waiting[1:])
    at = (datetime.now(timezone.utc) + timedelta(minutes=WAIT)).strftime("%Y-%m-%dT%H:%M:%SZ")
    b = kit(API, {"subject": first["title"] + (f" | {more}" if more else ""), "preview_text": first.get("subtitle", ""), "content": body(waiting),
                  "description": " ".join(f"column:{slug}" for slug, _ in waiting),
                  "public": False, "published_at": at, "send_at": at, "subscriber_filter": []})["broadcast"]
    print(", ".join(slug for slug, _ in waiting), "goes out at", b["send_at"])


if __name__ == "__main__":
    main()
