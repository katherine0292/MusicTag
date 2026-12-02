#!/usr/bin/env python3
"""Build the self-contained MusicTag case page.

index.src.html references pictures as assets/... and img/...; this script compresses every picture the page uses into
WebP, embeds each one once as a data URI and writes index.html, so the page shows every picture on a poor connection.
The recording (assets/recordings/phone-full.mp4) stays a separate file and shows its embedded poster until it loads.

Usage (repository root):  python3 build_inline.py
"""
import base64, io, json, re, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import scale_css
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC, OUT = HERE / "index.src.html", HERE / "index.html"
RULES = {"screens": (403, 78), "art": (240, 80), "archive": (1000, 76), "recordings": (402, 76)}


def to_webp(path, width, quality):
    im = Image.open(path)
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=quality, method=6)
    return buf.getvalue()


def main():
    html = SRC.read_text(encoding="utf-8")
    used = set(re.findall(r"assets/(?:screens|art|archive|recordings)/[A-Za-z0-9_\-]+\.(?:jpg|png|webp)", html))
    used.add("assets/recordings/phone-poster.jpg")
    for folder in ("screens", "art"):                       # paths that scripts assemble at run time
        used |= {f"assets/{folder}/{p.name}" for p in (HERE / "assets" / folder).glob("*.webp")}
    img_map, total = {}, 0
    for rel in sorted(used):
        p = HERE / rel
        w, q = RULES.get(p.parent.name, (900, 76))
        b = to_webp(p, w, q); total += len(b)
        img_map[rel] = "data:image/webp;base64," + base64.b64encode(b).decode()
    html = html.replace('src="assets/', 'data-s="assets/')
    leftover = re.findall(r'(?:src|href)="assets/(?:screens|art|archive)/', html)
    assert not leftover, leftover
    resolver = (
        "<script>window.IMG_MAP=" + json.dumps(img_map, separators=(",", ":")) + ";"
        "window.U=function(p){return IMG_MAP[p]||p};"
        "(function(){function fix(n){if(n.nodeType!==1)return;var a=[];if(n.matches&&n.matches('[data-s]'))a.push(n);"
        "if(n.querySelectorAll)a=a.concat([].slice.call(n.querySelectorAll('[data-s]')));"
        "a.forEach(function(e){if(e.dataset.s&&!e.getAttribute('src'))e.src=U(e.dataset.s)})}"
        "new MutationObserver(function(ms){ms.forEach(function(m){m.addedNodes.forEach(fix)})}).observe(document.documentElement,{childList:true,subtree:true});"
        "document.addEventListener('DOMContentLoaded',function(){fix(document.body)})})();</script>\n"
    )
    html = html.replace("<body>", "<body>\n" + resolver, 1)
    html = scale_css.apply(html)
    OUT.write_text(html, encoding="utf-8")
    print(f"{len(img_map)} images, {total/1024:.0f} KB compressed, index.html {OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
