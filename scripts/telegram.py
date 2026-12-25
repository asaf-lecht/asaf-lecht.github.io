"""Posts a new column to the Telegram channel: picture, title, link, and the recording when there is one.

Once per column (remembered in _data/telegram.yml), only in the 3 days after its date. "telegram: false" in the column skips it.
Needs the TELEGRAM_BOT_TOKEN secret and `telegram:` (the channel's name) in _config.yml.
"""
import json, os, re, sys, urllib.error, urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import yaml
from mail import SITE, due, live

SENT = Path("_data/telegram.yml")


def call(method, **data):
    req = urllib.request.Request(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/{method}", json.dumps(data).encode(), {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=90))["result"]
    except urllib.error.HTTPError as e:
        sys.exit(f"Telegram answered {e.code} to {method}: {json.load(e).get('description')}")


def main():
    channel = (yaml.safe_load(Path("_config.yml").read_text(encoding="utf-8")).get("telegram") or "").strip().lstrip("@")
    if not os.environ.get("TELEGRAM_BOT_TOKEN") or not channel:
        return print("::notice::No bot token or channel name yet, nothing was posted.")
    chat = "@" + channel
    print("Bot", call("getMe")["username"], "channel", call("getChat", chat_id=chat).get("title"))
    if os.environ.get("CHECK") == "true":
        return print("Connected, nothing was posted.")
    sent = (yaml.safe_load(SENT.read_text(encoding="utf-8")) if SENT.exists() else None) or []
    for slug, c in due(datetime.now(timezone.utc).date()):
        if slug in sent or c.get("telegram") is False:
            continue
        url = f"{SITE}/{slug}/"
        if not live(url):
            sys.exit(f"{slug} is not live, not posted")
        text = f'<b>{escape(c["title"])}</b>\n{escape(c.get("subtitle", ""))}\n\n<a href="{url}">לקריאת הטור</a>'
        image = (c.get("image") or {}).get("path")
        if image:
            call("sendPhoto", chat_id=chat, photo=SITE + image, caption=text, parse_mode="HTML")
        else:
            call("sendMessage", chat_id=chat, text=text, parse_mode="HTML")
        sent.append(slug)
        SENT.write_text(yaml.safe_dump(sent), encoding="utf-8")
        if c.get("audio"):
            call("sendAudio", chat_id=chat, audio=f"{SITE}/assets/audio/{slug}.mp3", title=c["title"], performer="אסף לכט")
        print("Posted", slug)


if __name__ == "__main__":
    main()
