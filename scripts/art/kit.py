"""Drawing kit for the columns: faceless silhouettes, flat red and cream, Gemara-page text.

A column's drawings live in scripts/art/SLUG.py:

    from kit import *
    save({
        "door": red(door() + person(530, 600, 2.15)),
        "page": gemara("SLUG", "כותרת", person(600, 512, 1)),
    })

Run it from the repository: python scripts/art/SLUG.py. Each drawing is saved as
assets/img/NAME.jpg, 1200x630, and sheet.jpg in the current folder shows them all together.
Coordinates: 1200x630. A person is 200 high at scale 1, and (x, y) is where the feet stand.
Keep to: no faces, 1-3 figures, one idea, meaning through size, light, shadow or distance.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INK, RED, FLOOR, CREAM, PAPER, BROWN = "#1b1210", "#d8432b", "#b9341f", "#fbe7c6", "#efe4cb", "#2d2418"
BODY = "M-6,-176 L-6.5,-163 C-19,-160 -26,-157 -28,-146 L-33.5,-116 C-34.5,-108 -29,-100 -25,-94 L-25,-76 H-21.5 L-17.5,-7 C-19,-3 -24,-1 -25,2 H-6.5 L-3,-70 H3 L7.5,2 H26 C25,-1 20,-3 18.5,-7 L21.5,-76 H25 L25,-94 C29,-100 34.5,-108 33.5,-116 L28,-146 C26,-157 19,-160 6.5,-163 L6,-176 Z"
ARM = "M14,-162 C32,-163 48,-160 66,-155 C71,-153 70,-145 65,-145 C50,-146 38,-143 26,-138 Z"
ARCH = "M468,512 V320 C468,205 732,205 732,320 V512 Z"


def shape(d, color, extra=""):
    return f'<path d="{d}" fill="{color}" {extra}/>'


def person(x, y, scale=1, color=INK):
    return f'<g transform="translate({x},{y}) scale({scale})"><ellipse cy="-184" rx="11.5" ry="14" fill="{color}"/>{shape(BODY, color)}</g>'


def pair(x, y, scale=1, color=INK):
    """Father and son from behind, the father's hand on the son's neck."""
    return f'<g transform="translate({x},{y}) scale({scale})">{person(0, 0, 1, color)}{shape(ARM, color)}{person(62, 0, .92, color)}</g>'


def door(x=770, inside=""):
    """An open door with light falling out of it."""
    return (f'<rect x="{x}" y="110" width="190" height="360" fill="{CREAM}"/>'
            + shape(f"M{x},470 H{x + 190} L{x + 270},630 H{x - 390} Z", CREAM) + inside)


def red(inner, floor=520):
    return _svg(f'<rect width="1200" height="630" fill="{RED}"/>{shape(f"M0,{floor} H1200 V630 H0 Z", FLOOR)}{inner}')


def gemara(slug, title, inner, arch=RED, paper=PAPER, ink=BROWN):
    """The column's own words set like a page of Gemara around an arched doorway."""
    text = (ROOT / f"_turim/{slug}.md").read_text(encoding="utf-8").split("---\n", 2)[2].split("\n---\n")[0]
    text = " ".join(re.sub(r"!\[[^\]]*\]\([^)]+\)|\[|\]\([^)]+\)|\*", "", text).split())
    while len(text) < 7600:
        text += " " + text
    box = "position:absolute;overflow:hidden;text-align:justify;text-align-last:justify;font:400 18px/22px F;"
    wide, side = "left:60px;right:60px;height:66px;", "width:300px;top:94px;height:440px;"
    return (f'<div style="position:absolute;inset:0;background:{paper};color:{ink}">'
            f'<div style="{box}{wide}top:28px">{text[:900]}</div><div style="{box}{side}right:60px">{text[900:3600]}</div>'
            f'<div style="{box}{side}left:60px">{text[3600:6300]}</div><div style="{box}{wide}top:534px">{text[6300:7600]}</div>'
            f'<div style="position:absolute;left:360px;width:480px;top:106px;text-align:center;font:900 {max(34, min(78, 800 // max(len(title), 1)))}px/1 F">{title}</div></div>'
            + _svg(shape(ARCH, arch) + inner))


def _svg(inner):
    grain = '<filter id="g" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3"/><feColorMatrix values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -1.1 .62"/></filter>'
    return f'<svg viewBox="0 0 1200 630" style="position:absolute;inset:0"><defs>{grain}</defs>{inner}<rect width="1200" height="630" filter="url(#g)" opacity=".28"/></svg>'


def save(drawings, folder="assets/img"):
    from PIL import Image
    from playwright.sync_api import sync_playwright
    font = (Path(__file__).parent / "frank-ruhl-libre.woff2").as_uri()
    page = Path("sheet.html").resolve()
    page.write_text(f'<meta charset="utf-8"><style>@font-face{{font-family:F;src:url({font});font-weight:300 900}}body{{margin:0;direction:rtl}}div.d{{position:relative;width:1200px;height:630px;overflow:hidden}}</style>'
                    + "".join(f'<div class="d" id="{n}">{d}</div>' for n, d in drawings.items()), encoding="utf-8")
    target = ROOT / folder
    target.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            browser = p.chromium.launch(channel="chrome")
        tab = browser.new_page(viewport={"width": 1200, "height": 630})
        tab.goto(page.as_uri())
        tab.wait_for_timeout(500)
        for name in drawings:
            tab.locator(f"#{name}").screenshot(path=str(target / f"{name}.jpg"), type="jpeg", quality=84)
            Image.open(target / f"{name}.jpg").convert("RGB").save(target / f"{name}.webp", quality=78, method=6)  # the light copy the page shows
    page.unlink()
    rows = -(-len(drawings) // 2)
    sheet = Image.new("RGB", (1220, rows * 325), "white")
    for i, name in enumerate(drawings):
        sheet.paste(Image.open(target / f"{name}.jpg").resize((600, 315)), ((i % 2) * 620, i // 2 * 325))
    sheet.save("sheet.jpg", quality=80)
