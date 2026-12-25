#!/usr/bin/env python3
"""Baut README.md und assets/header-*.svg aus README.template.md + profile.toml.

Keine Abhängigkeiten, Python 3.11+.
"""
import tomllib
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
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


def header():
    links = " · ".join(f'[{l["label"]}]({l["url"]})' for l in h.get("links", []))
    facts = "".join(f'. {f["label"]}: {f["value"]}' for f in h.get("facts", []))
    alt = escape(f'{h["name"]}, {h["subtitle"]}{facts}', quote=True)
    return f'''<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
  <img src="assets/header-light.svg" width="100%" alt="{alt}">
</picture>
</p>

{h["intro"].strip()}

{links}
'''


def table(rows):
    body = "\n".join("  <tr>\n" + "\n".join(f"    {cell}" for cell in row) + "\n  </tr>" for row in rows)
    return f"<table>\n{body}\n</table>\n"


def project(p):
    title = f'[{p["name"]}]({p["url"]})' if p.get("url") else p["name"]
    parts = [f"### {title}", p["description"]]
    if p.get("items"):  # zwei Spalten
        cells = [f'<td width="420" valign="top"><b>{escape(i["name"])}</b><br>{escape(i["description"])}</td>'
                 for i in p["items"]]
        parts.append(table([cells[i:i + 2] for i in range(0, len(cells), 2)]).rstrip())
    if p.get("stack"):
        parts.append(f'<sub><b>Built with</b> {", ".join(p["stack"])}</sub>')
    return "\n\n".join(parts) + "\n"


projects = "\n".join(project(p) for p in cfg.get("projects", []))
areas = cfg.get("stack", [])
stack = table([
    [f'<th width="{840 // len(areas)}" align="left">{escape(s["area"])}</th>' for s in areas],
    [f'<td valign="top">{"<br>".join(escape(i) for i in s["items"])}</td>' for s in areas],
]) if areas else ""

assets = ROOT / "assets"
assets.mkdir(exist_ok=True)
for theme, colors in cfg["theme"].items():
    (assets / f"header-{theme}.svg").write_text(header_svg(colors), encoding="utf-8")

tpl = (ROOT / "README.template.md").read_text(encoding="utf-8")
tpl = tpl.split("\n", 1)[1] if tpl.startswith("<!-- Diese Datei") else tpl
for key, value in (("HEADER", header()), ("PROJECTS", projects), ("STACK", stack)):
    tpl = tpl.replace("{{" + key + "}}\n", value + "\n")
(ROOT / "README.md").write_text(tpl, encoding="utf-8")
print("README.md aktualisiert")
