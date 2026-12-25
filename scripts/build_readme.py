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
    rings = "".join(
        f'<circle cx="690" cy="90" r="{r}" fill="none" stroke="#{c["accent"]}" stroke-opacity="{o}"/>'
        for r, o in ((66, 0.45), (96, 0.28), (128, 0.16), (162, 0.09)))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="180" viewBox="0 0 840 180" role="img" font-family="{FONT}">
<title>{escape(h["name"])}, {escape(h["subtitle"])}</title>
<defs>
<clipPath id="card"><rect width="840" height="180" rx="8"/></clipPath>
<mask id="moon"><circle cx="690" cy="90" r="38" fill="#fff"/><circle cx="707" cy="79" r="33" fill="#000"/></mask>
</defs>
<rect x="0.5" y="0.5" width="839" height="179" rx="8" fill="#{c["bg"]}" stroke="#{c["border"]}"/>
<g clip-path="url(#card)">{rings}<circle cx="690" cy="90" r="38" fill="#{c["accent"]}" mask="url(#moon)"/></g>
<text x="40" y="92" font-size="52" font-weight="700" letter-spacing="-1" fill="#{c["title"]}">{escape(h["name"])}</text>
<text x="42" y="127" font-size="20" fill="#{c["text"]}">{escape(h["subtitle"])}</text>
</svg>
'''


def header():
    links = " · ".join(f'[{l["label"]}]({l["url"]})' for l in h.get("links", []))
    alt = escape(f'{h["name"]}, {h["subtitle"]}', quote=True)
    return f'''<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
  <img src="assets/header-light.svg" width="100%" alt="{alt}">
</picture>
</p>

{h["intro"].strip()}

{links}
'''


def project(p):
    title = f'[{p["name"]}]({p["url"]})' if p.get("url") else p["name"]
    role = f' · {p["role"]}' if p.get("role") else ""
    parts = [f"### {title}{role}", p["description"]]
    if p.get("stack"):
        parts.append(" ".join(f"`{s}`" for s in p["stack"]))
    if p.get("items"):
        rows = "\n".join(f'| **{i["name"]}** | {i["description"]} |' for i in p["items"])
        parts.append(f'<details>\n<summary>{p.get("items_title", "Details")}</summary>\n\n'
                     f"| Component | What it does |\n| --- | --- |\n{rows}\n\n</details>")
    return "\n\n".join(parts) + "\n"


projects = "\n".join(project(p) for p in cfg.get("projects", []))
stack = "| Area | Technologies |\n| --- | --- |\n" + "\n".join(
    f'| **{s["area"]}** | {", ".join(s["items"])} |' for s in cfg.get("stack", [])) + "\n"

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
