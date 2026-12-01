#!/usr/bin/env python3
"""Make the gallery grid thumbnails and point each tile at them.

Each gallery tile (<a class="g-item" href="<full photo>"><img ...></a> in
pages/gallery.main.html) links to the full-size photo, which the full-screen
viewer shows. The grid itself only needs a small image: the tiles are cropped
to 4:3 and are at most ~360px wide (the three-column layout around 1100px), so
this writes two center-cropped 4:3 thumbnails per photo, 480px and 800px wide
(never larger than the photo itself), into a thumbs/ folder next to it, and
rewrites the tile's <img> with srcset/sizes so the browser picks 480 on regular
screens and 800 on high-res ones (retina laptops, iPads, 3x phones).

Run it after adding or changing gallery photos (needs Pillow, which isn't
available in Netlify's build, so the thumbnails are committed):
    cd src && python3 make_gallery_thumbs.py
It is safe to run again: it rebuilds every tile's <img> from its href.
"""
import re
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
PAGE = SRC / "pages" / "gallery.main.html"
WIDTHS = (480, 800)
# The 800px copies are only picked on high-res screens, where each image pixel is tiny and
# compression doesn't show, so they can use a lower quality than the 480px ones.
QUALITY = {480: 82, 800: 74}
RATIO = 4 / 3
SIZES = "(max-width:720px) 50vw, 360px"

TILE_RE = re.compile(r'(<a class="g-item" href="(?P<href>[^"]+)"[^>]*>)(?P<img><img [^>]*>)')
ALT_RE = re.compile(r'alt="([^"]*)"')


def thumbs_for(href):
    """Write the thumbnails for one photo; return [(url, width, height)], smallest first."""
    full = SRC / "assets" / href.removeprefix("/assets/")
    im = Image.open(full).convert("RGB")
    w, h = im.size
    if w / h > RATIO:                       # wider than 4:3: trim the sides
        cw, ch = round(h * RATIO), h
    else:                                   # taller: trim top and bottom
        cw, ch = w, round(w / RATIO)
    left, top = (w - cw) // 2, (h - ch) // 2
    crop = im.crop((left, top, left + cw, top + ch))
    out_dir = full.parent / "thumbs"
    out_dir.mkdir(exist_ok=True)
    made = []
    for target in WIDTHS:
        tw = min(target, cw)                # never upscale a small photo
        th = round(tw / RATIO)
        if made and tw == made[-1][1]:      # photo too small for the bigger size
            continue
        name = f"{full.stem}-{tw}.webp"
        crop.resize((tw, th), Image.LANCZOS).save(out_dir / name, "WEBP", quality=QUALITY[target], method=6)
        made.append((f"{href.rsplit('/', 1)[0]}/thumbs/{name}", tw, th))
    return made


def main():
    html = PAGE.read_text(encoding="utf-8")
    count = 0

    def fix(m):
        nonlocal count
        alt = ALT_RE.search(m["img"])
        assert alt, f"gallery tile without alt text: {m['href']}"
        made = thumbs_for(m["href"])
        src, w, h = made[-1]
        srcset = ", ".join(f"{u} {tw}w" for u, tw, _ in made)
        count += 1
        img = (f'<img src="{src}" srcset="{srcset}" sizes="{SIZES}" alt="{alt.group(1)}" '
               f'width="{w}" height="{h}" loading="lazy" decoding="async" />')
        return m.group(1) + img

    html = TILE_RE.sub(fix, html)
    PAGE.write_text(html, encoding="utf-8")
    print(f"updated {count} gallery tiles")


if __name__ == "__main__":
    main()
