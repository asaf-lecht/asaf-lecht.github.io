"""Safety net: a column with no picture gets one made of its own title and words, so sharing always shows an image."""
from kit import *

made = {}
for f in sorted((ROOT / "_turim").glob("*.md")):
    head = f.read_text(encoding="utf-8").split("---\n", 2)[1]
    if not re.search(r"^image:", head, re.M):
        title = re.search(r'^title:\s*"?(.*?)"?\s*$', head, re.M)[1]
        made[f.stem] = (f, title, gemara(f.stem, title, person(600, 512, 1.15)))
if made:
    save({slug: drawing for slug, (_, _, drawing) in made.items()})
for slug, (f, title, _) in made.items():
    _, head, text = f.read_text(encoding="utf-8").split("---\n", 2)
    head += f'image:\n  path: /assets/img/{slug}.jpg\n  width: 1200\n  height: 630\n  alt: "אדם עומד בפתח, מוקף במילות הטור"\n'
    f.write_text(f"---\n{head}---\n\n![אדם עומד בפתח, מוקף במילות הטור](/assets/img/{slug}.jpg)\n\n{text.lstrip()}", encoding="utf-8")
    print("Made a picture for", slug)
