#!/usr/bin/env python3
"""One small picture of a column as a phone shows it: light, dark and the end of the text.

  preview.py SLUG [OUT.png] [--audio]      needs: pip install "python-liquid<2" markdown pyyaml playwright pillow
"""
import json, re, sys
from pathlib import Path
from urllib.parse import quote_plus

import markdown, yaml
from liquid import Environment, FileSystemLoader
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if a != "--audio"]
slug, out = args[0], Path(args[1] if len(args) > 1 else "preview.png").resolve()
config = yaml.safe_load((root / "_config.yml").read_text(encoding="utf-8"))
_, front, body = (root / f"_turim/{slug}.md").read_text(encoding="utf-8").split("---\n", 2)
page = {**yaml.safe_load(front), "url": f"/{slug}/", "slug": slug, "collection": "turim"}
if "--audio" in sys.argv:
    page["audio"] = True

env = Environment(loader=FileSystemLoader(str(root / "_includes")))
env.add_filter("relative_url", lambda v: root.as_uri() + v if v.startswith("/assets") else v)
env.add_filter("absolute_url", lambda v: config["url"] + v)
env.add_filter("jsonify", lambda v: json.dumps(v, ensure_ascii=False))
env.add_filter("url_encode", lambda v: quote_plus(v))
layout = (root / "_layouts/default.html").read_text(encoding="utf-8").replace("{% seo title=false %}", "")


def include(m):
    text = (root / "_includes" / m[1]).read_text(encoding="utf-8")
    given = dict(re.findall(r"(\w+)=([\w.]+)", m[2]))
    text = re.sub(r"include\.(\w+)", lambda x: given.get(x[1], "nothing"), text)
    return re.sub(r"{% include ([\w.-]+)(.*?)%}", include, text)


layout = re.sub(r"{% include ([\w.-]+)(.*?)%}", include, layout)
config["static_files"] = [{"path": "/assets/img/" + f.name, "extname": f.suffix} for f in (root / "assets/img").iterdir()]
html = markdown.markdown(body).replace('src="/assets', f'src="{root.as_uri()}/assets')
tmp = out.with_suffix(".html")
tmp.write_text(env.from_string(layout).render(page=page, content=html, site=config), encoding="utf-8")

with sync_playwright() as p:
    try:
        browser = p.chromium.launch()
    except Exception:
        browser = p.chromium.launch(channel="chrome")
    shots = []
    for scheme, end in (("light", False), ("dark", False), ("light", True)):
        tab = browser.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        tab.add_init_script("navigator.share = navigator.share || (() => Promise.resolve()); navigator.canShare = navigator.canShare || (() => true)")
        tab.goto(tmp.as_uri())
        tab.wait_for_timeout(400)
        if end:
            tab.locator(".act").last.scroll_into_view_if_needed()
        if tab.evaluate("document.documentElement.scrollWidth") > 390:
            errors.append("page is wider than the phone")
        broken = tab.evaluate("[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src)")
        errors += [f"missing image {b}" for b in broken]
        shot = out.with_name(f"_{len(shots)}.png")
        tab.screenshot(path=str(shot))
        shots.append(shot)
    print("\n".join(errors) or "No problems found.")
sheet = Image.new("RGB", (390 * 3 + 20, 844), "gray")
for i, s in enumerate(shots):
    sheet.paste(Image.open(s), ((2 - i) * 400, 0))
    s.unlink()
sheet.save(out)
tmp.unlink()
