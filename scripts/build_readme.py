#!/usr/bin/env python3
"""Baut README.md und alle Terminal-Grafiken in assets/ aus profile.toml + stats/data.json.

Jede Grafik entsteht zweimal: breit (840) für den Desktop und schmal (380) fürs Handy.
Keine Abhängigkeiten, Python 3.12+.
"""
import base64, json, re, textwrap, tomllib
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
WIDE, NARROW = 840, 380
cfg = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
data_file = ROOT / "stats/data.json"
data = json.loads(data_file.read_text(encoding="utf-8")) if data_file.exists() else {}
H, T = cfg["header"], {k: "#" + v for k, v in cfg["theme"].items()}


def b64(path):
    return base64.b64encode((ROOT / path).read_bytes()).decode()


# Schrift steckt in jeder Grafik, weil GitHub in Bildern nichts nachlädt.
FONT_CSS = "".join(
    f"@font-face{{font-family:JBM;font-weight:{w};src:url(data:font/woff2;base64,{b64(f'assets/font/jetbrains-mono-{w}.woff2')})}}"
    for w in (400, 700)) + (
    "text{font-family:JBM,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}"
    ".b{font-weight:700}")
CALM = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"

# Buchstaben im 5x7-Raster für den großen Namen
GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "11111 00100 00100 00100 00100 00100 11111", "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101", "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001", "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", "Z": "11111 00001 00010 00100 01000 10000 11111",
}


# ── Bausteine ───────────────────────────────────────────────────────────────
def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def text(x, y, s, color="text", size=14, bold=False, anchor="start"):
    return (f'<text x="{n(x)}" y="{n(y)}" font-size="{size}" fill="{T.get(color, color)}"'
            f'{" class=\"b\"" if bold else ""}{f" text-anchor=\"{anchor}\"" if anchor != "start" else ""}>{escape(s)}</text>')


def rect(x, y, w, h, color, r=0, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{f" rx=\"{r}\"" if r else ""} fill="{T.get(color, color)}"{extra}/>'


def chars(width, size=14):
    """So viele Zeichen passen in die Breite (JetBrains Mono: 0,6 em pro Zeichen)."""
    return int(width / (size * 0.6))


def clip(s, limit):
    return s if len(s) <= limit else s[:limit - 1] + "…"


def cut(s, limit):
    s = re.sub(r"^\w+(\([^)]*\))?!?: ", "", s)  # "fix(server): ..." ohne den Vorsatz
    s = s[:1].upper() + s[1:]
    return s if len(s) <= limit else s[:limit - 1].rstrip() + "…"


def check(x, y):
    return f'<path d="M{n(x)} {n(y - 5)}l3.5 4 6-8.5" fill="none" stroke="{T["green"]}" stroke-width="2"/>'


def svg(w, h, title, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{n(h)}" viewBox="0 0 {w} {n(h)}" role="img">'
            f"<title>{escape(title)}</title><style>{FONT_CSS}{css}{CALM if css else ''}</style>\n{body}\n</svg>\n")


def window(w, h, title, right, body):
    """Terminal-Fenster mit Titelleiste (36 px hoch)."""
    dots = "".join(f'<circle cx="{18 + i * 16}" cy="18" r="5" fill="{T[c]}"/>' for i, c in enumerate(("red", "yellow", "green")))
    cap = text(w / 2, 23, title, "text", 13, anchor="middle") if w == WIDE else text(70, 23, title, "text", 13)
    return (rect(.5, .5, w - 1, h - 1, "panel", 10, f' stroke="{T["line"]}"')
            + f'<path d="M1 36V11A10 10 0 0 1 11 1H{w - 11}A10 10 0 0 1 {w - 1} 11V36Z" fill="{T["head"]}"/>'
            + rect(1, 36, w - 2, 1, "line") + dots + cap
            + (text(w - 18, 23, right, "dim", 12, anchor="end") if right else "") + body)


def picture(name, alt, draw, url=None):
    """Schreibt beide Breiten und liefert das HTML dazu."""
    for w, suffix in ((WIDE, ""), (NARROW, "-narrow")):
        (ASSETS / f"{name}{suffix}.svg").write_text(draw(w), encoding="utf-8")
    html = (f'<picture><source media="(max-width: 640px)" srcset="assets/{name}-narrow.svg">'
            f'<img src="assets/{name}.svg" width="100%" alt="{escape(alt, quote=True)}"></picture>')
    return f'<a href="{escape(url, quote=True)}">{html}</a>' if url else html


number = 0


def heading(title, right=""):
    global number
    number += 1
    tag = f"[{number:02}]"

    def draw(w):
        return svg(w, 44, title, rect(.5, .5, w - 1, 43, "head", 10, f' stroke="{T["line"]}"')
                   + text(18, 27, tag, "green", 14, True) + text(64, 27, title.upper(), "ink", 14, True)
                   + (text(w - 18, 27, right, "dim", 12, anchor="end") if right and w == WIDE else ""))
    return f'<h3>{picture("heading-" + re.sub("[^a-z]+", "-", title.lower()), title, draw)}</h3>\n'


# ── Kopf ────────────────────────────────────────────────────────────────────
def pull_requests():
    return data.get("pull_requests", {"total": 0, "repos": [], "latest": []})


def info_lines():
    prs = pull_requests()
    for i in H["info"]:
        if "{merged}" in i["value"] and not prs["total"]:
            continue
        yield i["key"], i["value"].format(merged=prs["total"], repos=len(prs["repos"]))


def big_name(x, y, width, max_cell):
    word = [GLYPHS[c].split() for c in H["name"].upper() if c in GLYPHS]
    cell = min(max_cell, width / (len(word) * 6 - 1))
    out = [rect(x + (li * 6 + cx) * cell, y + cy * cell, cell * .84, cell * .84, "green", n(cell * .16))
           for li, rows in enumerate(word) for cy, row in enumerate(rows) for cx, on in enumerate(row) if on == "1"]
    return "".join(out), cell * 7


def hero(w):
    wide, avatar = w == WIDE, 220 if w == WIDE else 104
    img = lambda x, y: (f'<clipPath id="a"><rect x="{x}" y="{y}" width="{avatar}" height="{avatar}" rx="8"/></clipPath>'
                        f'<image x="{x}" y="{y}" width="{avatar}" height="{avatar}" clip-path="url(#a)" href="data:image/png;base64,{b64(H["avatar"])}"/>'
                        f'<rect x="{x}" y="{y}" width="{avatar}" height="{avatar}" rx="8" fill="none" stroke="{T["green"]}"/>')
    if wide:
        x, y, size, step, key_w = 280, 58, 15, 27, 84
        letters, lh = big_name(x, y, w - x - 28, 18)
        body, y = img(28, 58) + letters, y + lh + 34
    else:
        x, y, size, step, key_w = 20, 54, 13, 21, 68
        letters, lh = big_name(144, 0, w - 144 - 20, 18)
        body, y = img(20, 54) + f'<g transform="translate(0 {n(54 + (104 - lh) / 2)})">{letters}</g>', 54 + 104 + 32
    for key, value in info_lines():
        body += text(x, y, key, "green", size, True)
        for line in textwrap.wrap(value, chars(w - x - key_w - 20, size)):
            body += text(x + key_w, y, line, "ink", size)
            y += step
    body += "".join(rect(x + i * 26, y - 8, 20, 11, c, 2) for i, c in enumerate(("line", "red", "green", "yellow", "blue", "pink", "violet", "ink")))
    y += 3
    if wide:
        body += text(28, 304, "$ whoami", "green", 14) + text(28, 328, H["name"], "ink", 15, True)
        body += rect(28 + len(H["name"]) * 9 + 6, 315, 9, 17, "green", 0, ' class="cur"')
        y = max(y, 332)
    bar = y + 24
    h = bar + 30
    first = H["name"].lower()
    body += (f'<path d="M1 {n(bar)}H{w - 1}V{n(h - 11)}A10 10 0 0 1 {w - 11} {n(h - 1)}H11A10 10 0 0 1 1 {n(h - 11)}Z" fill="{T["head"]}"/>'
             f'<path d="M1 {n(bar)}H{n(29 + len(first) * 7.8)}V{n(h - 1)}H11A10 10 0 0 1 1 {n(h - 11)}Z" fill="{T["green"]}"/>'
             + text(15, bar + 19, first, T["panel"], 13, True) + text(43 + len(first) * 7.8, bar + 19, "0:profile*", "text", 13)
             + text(w - 16, bar + 19, "UTF-8" if wide else "", "dim", 12, anchor="end"))
    return svg(w, h, H["name"], window(w, h, H["window"], "zsh", body),
               ".cur{animation:c 1.1s steps(1) infinite}@keyframes c{50%{opacity:0}}")


def build_hero():
    alt = H["name"] + ". " + ". ".join(f"{k}: {v}" for k, v in info_lines())
    links = " · ".join(f'<a href="{l["url"]}"><code>{escape(l["label"])}</code></a>' for l in H.get("links", []))
    return f'{picture("hero", alt, hero)}\n\n<p align="center">{links}</p>\n'


# ── Projekte ────────────────────────────────────────────────────────────────
LANG_COLOR = {"TypeScript": "blue", "Java": "yellow", "Python": "violet", "Swift": "red", "Rust": "pink"}


def project_card(p):
    def draw(w):
        wide = w == WIDE
        size = 14 if wide else 13
        lines = textwrap.wrap(p["description"], chars(w - 40, size))
        planned = p.get("status") == "planned"
        body = rect(0, 0, 0, 0, "head")
        y = 62
        for line in lines:
            body += text(20, y, line, "text", size)
            y += 21
        chips = p.get("stack", [])
        if chips:
            x, y = 20, y + 4
            for c in chips:
                cw = len(c) * 7.2 + 16
                if x + cw > w - 20:
                    x, y = 20, y + 28
                body += rect(x, y - 8, cw, 22, "head", 5, f' stroke="{T["line"]}"') + text(x + 8, y + 7, c, "text", 12)
                x += cw + 6
            y += 34
        h = y - 4
        head = (f'<path d="M1 36V11A10 10 0 0 1 11 1H{w - 11}A10 10 0 0 1 {w - 1} 11V36Z" fill="{T["head"]}"/>'
                + rect(1, 36, w - 2, 1, "line")
                + f'<circle cx="23" cy="18" r="4.5" fill="{T[LANG_COLOR.get(p.get("language"), "green")]}"/>'
                + text(37, 23, p["name"], "ink", 15, True))
        status, lang = p.get("status", ""), p.get("language", "")
        rx = w - 20
        if status:
            head += text(rx, 23, status, "dim" if planned else "green", 12, anchor="end")
            rx -= len(status) * 7.2 + 18
        if lang and 37 + len(p["name"]) * 9 + len(lang) * 7.2 + 12 < rx:
            head += text(rx, 23, lang, "dim", 12, anchor="end")
        return svg(w, h, p["name"], rect(.5, .5, w - 1, h - 1, "panel", 10, f' stroke="{T["line"]}"') + head + body)
    slug = re.sub(r"[^a-z0-9]+", "-", p["name"].lower()).strip("-")
    alt = f'{p["name"]}: {p["description"]}' + (f' Built with {", ".join(p["stack"])}.' if p.get("stack") else "")
    return picture("project-" + slug, alt, draw, p.get("url"))


def details(p):
    if not p.get("items"):
        return ""
    rows = "\n".join(f'| **{i["name"]}** | {i["description"]} |' for i in p["items"])
    return (f'\n<details>\n<summary>{p.get("items_title", p["name"])}</summary>\n\n'
            f"| Component | What it does |\n| --- | --- |\n{rows}\n\n</details>\n")


def build_projects():
    ps = cfg.get("projects", [])
    return heading("Projects") + "\n" + "\n\n".join(project_card(p) for p in ps) + "\n" + "".join(map(details, ps))


# ── Stack ───────────────────────────────────────────────────────────────────
def build_stack():
    groups = cfg["stack"]
    colors = ("blue", "green", "yellow", "pink", "violet", "red")

    def draw(w):
        cols = 4 if w == WIDE else 2
        cw, y, body = (w - 40) / cols, 66, ""
        for r in range(0, len(groups), cols):
            row = groups[r:r + cols]
            for i, g in enumerate(row):
                x = 22 + i * cw
                body += f'<circle cx="{n(x + 4)}" cy="{n(y - 5)}" r="4.5" fill="{T[colors[(r + i) % 6]]}"/>' + text(x + 16, y, g["area"], "ink", 14, True)
                for j, item in enumerate(g["items"]):
                    iy = y + 26 + j * 23
                    end = j == len(g["items"]) - 1
                    body += (f'<path d="M{n(x + 4)} {n(iy - 17 if j else iy - 20)}V{n(iy - 5 if end else iy + 6)}M{n(x + 4)} {n(iy - 5)}h10" stroke="#3a4d57" fill="none"/>'
                             + text(x + 20, iy, item, "text", 13))
            y += 26 + max(len(g["items"]) for g in row) * 23 + 24
        h = y - 28
        return svg(w, h, "Stack", window(w, h, "tree ~/stack", "", body))
    alt = "Stack. " + " ".join(f'{g["area"]}: {", ".join(g["items"])}.' for g in groups)
    return heading("Stack") + "\n" + picture("stack", alt, draw) + "\n"


# ── Open Source ─────────────────────────────────────────────────────────────
def build_open_source():
    prs = pull_requests()
    if not prs["total"]:
        return ""
    latest, repos = prs["latest"][:9], prs["repos"][:9]
    short = lambda full: full.split("/")[1] if full.split("/")[1] not in ("compiler",) else full.split("/")[0]

    def draw(w):
        wide, body, y = w == WIDE, "", 66
        for p in latest:
            body += check(20, y)
            if wide:
                body += (text(40, y, clip(short(p["repo"]), 17), "blue", 13, True) + text(174, y, cut(p["title"], 44), "text", 13)
                         + text(566, y, f'#{p["number"]}', "dim", 12, anchor="end"))
                y += 27
            else:
                body += text(40, y, short(p["repo"]), "blue", 13, True) + text(w - 20, y, f'#{p["number"]}', "dim", 12, anchor="end")
                body += text(40, y + 18, cut(p["title"], chars(w - 60, 13)), "text", 13)
                y += 45
        end = y - 12
        x, y = (590, 66) if wide else (20, y + 14)
        body += text(x, y, "by project", "ink", 13, True)
        peak = repos[0]["count"]
        for r in repos:
            y += 25
            body += text(x, y, clip(short(r["repo"]), 16), "text", 12)
            blocks = max(1, round(r["count"] / max(1, peak / 10)))
            bx = x + 124
            body += "".join(rect(bx + i * 7, y - 9, 5.5, 10, "green") for i in range(blocks)) + text(bx + blocks * 7 + 5, y, str(r["count"]), "ink", 12, True)
        h = max(end, y) + 24
        return svg(w, h, "Merged pull requests", window(w, h, "git log --merged", "newest first" if wide else "", body))
    alt = (f'{prs["total"]} merged pull requests in {len(prs["repos"])} projects I do not own. Latest: '
           + "; ".join(f'{p["repo"]} #{p["number"]} {p["title"]}' for p in latest[:5]))
    url = "https://github.com/search?type=pullrequests&q=" + quote(prs["query"])
    return (heading("Open source", f'{prs["total"]} merged in {len(prs["repos"])} projects') + "\n"
            + picture("open-source", alt, draw, url) + "\n")


# ── Aktivität als Space Shooter ─────────────────────────────────────────────
SHADES = ("#16232a", "#0f4c3a", "#1a8a66", "#34d399", "#a7f3d0")
SHIP = ("0001000", "0011100", "0111110", "1101011")


def build_activity():
    weeks = data.get("weeks")
    if not weeks:
        return ""

    def draw(w):
        shown = weeks if w == WIDE else weeks[-26:]
        step = (w - 40) / len(shown)
        size, top = step * .8, 58
        # Das Schiff fliegt einmal nach rechts und schießt in jeder Spalte das unterste belegte Feld ab.
        targets = [(ci, max(i for i, lv in enumerate(col) if lv > 0)) for ci, col in enumerate(shown) if any(lv > 0 for lv in col)]
        targets = targets[-22:]
        slot, total = .55, len(targets) * .55 + 3
        pct = lambda t: n(100 * t / total)
        gun, css, cells, shots = top + 7 * step + 30, "", "", ""
        cx = lambda ci: 20 + ci * step + size / 2
        hit = {t: i for i, t in enumerate(targets)}
        for ci, col in enumerate(shown):
            for ri, lv in enumerate(col):
                if lv < 0:
                    continue
                x, y = 20 + ci * step, top + ri * step
                k = hit.get((ci, ri))
                if k is None:
                    cells += rect(x, y, size, size, SHADES[lv], 2)
                    continue
                t = .8 + k * slot
                cells += rect(x, y, size, size, SHADES[lv], 2, f' class="h{k}"')
                css += (f"@keyframes h{k}{{0%,{pct(t + .3)}%{{fill:{SHADES[lv]}}}{pct(t + .33)}%{{fill:#fff}}{pct(t + .5)}%,96%{{fill:{SHADES[0]}}}100%{{fill:{SHADES[lv]}}}}}"
                        f".h{k}{{animation:h{k} {n(total)}s linear infinite}}")
                css += (f"@keyframes s{k}{{0%,{pct(t)}%{{opacity:0;transform:translateY(0)}}{pct(t + .01)}%{{opacity:1;transform:translateY(0)}}"
                        f"{pct(t + .3)}%{{opacity:1;transform:translateY({n(y + size - gun)}px)}}{pct(t + .31)}%,100%{{opacity:0;transform:translateY({n(y + size - gun)}px)}}}}"
                        f".s{k}{{opacity:0;animation:s{k} {n(total)}s linear infinite}}")
                shots += rect(cx(ci) - 1.5, gun, 3, 9, SHADES[4], 1, f' class="s{k}"')
        px, home = 4.6, cx(targets[0][0]) if targets else w / 2
        path = "".join(f"{pct(.8 + k * slot - .12)}%,{pct(.8 + k * slot + .12)}%{{transform:translateX({n(cx(ci) - home)}px)}}" for k, (ci, _) in enumerate(targets))
        css += f"@keyframes fly{{0%,100%{{transform:none}}{path}}}.ship{{animation:fly {n(total)}s ease-in-out infinite}}"
        ship = "".join(rect(home - 3.5 * px + i * px, gun + 8 + j * px, px * .9, px * .9, "green") for j, r in enumerate(SHIP) for i, on in enumerate(r) if on == "1")
        h = gun + 8 + 4 * px + 20
        right = f'{data["contributions"]:,} contributions' if w == WIDE else ""
        return svg(w, h, "Contribution activity", window(w, h, "space shooter", right, cells + shots + f'<g class="ship">{ship}</g>'), css)
    alt = f'Contribution graph as a space shooter: {data["contributions"]:,} contributions in the last 12 months.'
    return heading("Contribution activity", "last 12 months") + "\n" + picture("activity", alt, draw) + "\n"


# ── Sprachen ────────────────────────────────────────────────────────────────
def build_languages():
    langs = data.get("languages")
    if not langs:
        return ""

    def draw(w):
        y, body, bar_x = 66, "", 150 if w == WIDE else 116
        bar_w = w - bar_x - 82
        peak = max(l["share"] for l in langs)
        for l in langs:
            body += text(20, y, l["name"], "ink", 13, True)
            blocks, on = int(bar_w // 9), max(1, round(bar_w // 9 * l["share"] / peak))
            body += "".join(rect(bar_x + i * 9, y - 10, 7, 12, l["color"] if i < on else SHADES[0], 1) for i in range(blocks))
            body += text(w - 20, y, f'{l["share"]:.1f}%', "text", 13, anchor="end")
            y += 26
        h = y - 4
        return svg(w, h, "Code by language", window(w, h, "lines by language", "", body))
    alt = "Lines in my commits by language: " + ", ".join(f'{l["name"]} {l["share"]:.1f}%' for l in langs)
    return (heading("Code by language", "updated daily") + "\n" + picture("languages", alt, draw)
            + "\n\n<p><sub>Share of lines added in my own commits, across public and private repositories. "
              "Dependencies and build files are excluded.</sub></p>\n")


def main():
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    tpl = (ROOT / "README.template.md").read_text(encoding="utf-8")
    tpl = tpl.split("\n", 1)[1] if tpl.startswith("<!-- Diese Datei") else tpl
    for key, build in (("HERO", build_hero), ("PROJECTS", build_projects), ("STACK", build_stack),
                       ("OPEN_SOURCE", build_open_source), ("ACTIVITY", build_activity), ("LANGUAGES", build_languages)):
        if "{{" + key + "}}" in tpl:
            tpl = tpl.replace("{{" + key + "}}", build())
    (ROOT / "README.md").write_text(re.sub(r"\n{3,}", "\n\n", tpl).strip() + "\n", encoding="utf-8")
    print("README.md aktualisiert")


if __name__ == "__main__":
    main()
