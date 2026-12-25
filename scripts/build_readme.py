#!/usr/bin/env python3
"""Baut README.md und die Grafiken in assets/ aus README.template.md + profile.toml.

Keine Abhängigkeiten, Python 3.11+.
"""
import re
import tomllib
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
ASSETS = ROOT / "assets"
TILE = 412  # zwei Kacheln nebeneinander, auf dem Handy untereinander
cfg = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
h = cfg["header"]


def header_svg(c):
    facts = "".join(
        f'<text x="{40 + i * 262}" y="158" font-size="13" fill="#{c["text"]}">{escape(f["label"])}</text>'
        f'<text x="{40 + i * 262}" y="181" font-size="16" font-weight="600" fill="#{c["title"]}">{escape(f["value"])}</text>'
        for i, f in enumerate(h.get("facts", [])))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="212" viewBox="0 0 840 212" role="img" font-family="{FONT}">
<title>{escape(h["name"])}, {escape(h["subtitle"])}</title>
<clipPath id="card"><rect width="840" height="212" rx="8"/></clipPath>
<rect x="0.5" y="0.5" width="839" height="211" rx="8" fill="#{c["bg"]}" stroke="#{c["border"]}"/>
<rect width="840" height="4" fill="#{c["accent"]}" clip-path="url(#card)"/>
<text x="39" y="71" font-size="40" font-weight="700" letter-spacing="-0.8" fill="#{c["title"]}">{escape(h["name"])}</text>
<text x="40" y="101" font-size="19" fill="#{c["text"]}">{escape(h["subtitle"])}</text>
<path d="M40 128.5H800" stroke="#{c["border"]}"/>
{facts}
</svg>
'''


def icon(name, x, y, size, color):
    """Bettet assets/icons/<name>.svg ein: Lucide-Icons als Linie, Logos als Fläche."""
    src = (ASSETS / "icons" / f"{name}.svg").read_text(encoding="utf-8")
    inner = re.search(r"<svg.*?>(.*)</svg>", src, re.S)[1]
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S).strip()
    paint = (f'fill="none" stroke="#{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
             if 'stroke="currentColor"' in src else f'fill="#{color}"')
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" {paint}>{inner}</svg>'


def card(w, h_, c, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h_}" viewBox="0 0 {w} {h_}" font-family="{FONT}">\n'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h_ - 1}" rx="8" fill="#{c["bg"]}" stroke="#{c["border"]}"/>\n'
            f"{body}\n</svg>\n")


def module_svg(m, c, _theme):
    return card(TILE, 84, c, (
        f'<rect x="18" y="18" width="48" height="48" rx="10" fill="#{c["accent"]}" fill-opacity="0.13"/>'
        + icon(m["icon"], 30, 30, 24, c["accent"])
        + f'<text x="84" y="39" font-size="17" font-weight="600" fill="#{c["title"]}">{escape(m["name"])}</text>'
        f'<text x="84" y="61" font-size="14.5" fill="#{c["text"]}">{escape(m["text"])}</text>'))


def stack_svg(s, c, theme):
    cols, col_w = 4, (TILE - 24) / 4
    body = [f'<text x="20" y="33" font-size="15" font-weight="600" fill="#{c["title"]}">{escape(s["area"])}</text>']
    for i, t in enumerate(s["items"]):
        cx, y = 12 + col_w * (i % cols + 0.5), 54 + (i // cols) * 80
        color = t.get("color_dark", t["color"]) if theme == "dark" else t["color"]
        body.append(icon(t["icon"], round(cx - 16, 1), y, 32, color)
                    + f'<text x="{cx:.1f}" y="{y + 52}" font-size="13.5" text-anchor="middle" fill="#{c["text"]}">{escape(t["name"])}</text>')
    rows = -(-len(s["items"]) // cols)
    return card(TILE, 46 + rows * 80, c, "\n".join(body))


def picture(name, alt, width):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" width="{width}" alt="{escape(alt, quote=True)}"></picture>')


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


themes = cfg["theme"].items()


def write(name, render, *args):
    for theme, colors in themes:
        (ASSETS / f"{name}-{theme}.svg").write_text(render(*args, colors, theme), encoding="utf-8")


write("header", lambda c, _: header_svg(c))
facts = "".join(f'. {f["label"]}: {f["value"]}' for f in h.get("facts", []))
site, p = cfg["website"], cfg["project"]
header = (f'<p>{picture("header", h["name"] + ", " + h["subtitle"] + facts, 828)}</p>\n\n'
          f'[{site["label"]}]({site["url"]}) · [{p["url"].split("//")[1]}]({p["url"]})\n')

tiles = []
for m in p["modules"]:
    name = f'module-{slug(m["name"])}'
    write(name, module_svg, m)
    tiles.append(f'<a href="{p["url"]}">{picture(name, m["name"] + ": " + m["text"], TILE)}</a>')
project = f'## {p["name"]}\n\n{p["description"]}\n\n<p>\n' + "\n".join(tiles) + "\n</p>\n"

cards = []
for s in cfg["stack"]:
    name = f'stack-{slug(s["area"])}'
    write(name, stack_svg, s)
    cards.append(picture(name, s["area"] + ": " + ", ".join(t["name"] for t in s["items"]), TILE))
stack = "<p>\n" + "\n".join(cards) + "\n</p>\n"

tpl = (ROOT / "README.template.md").read_text(encoding="utf-8")
tpl = tpl.split("\n", 1)[1] if tpl.startswith("<!-- Diese Datei") else tpl
for key, value in (("HEADER", header), ("PROJECT", project), ("STACK", stack)):
    tpl = tpl.replace("{{" + key + "}}\n", value + "\n")
(ROOT / "README.md").write_text(tpl, encoding="utf-8")
print("README.md aktualisiert")
