#!/usr/bin/env python3
"""Sammelt die Zahlen fürs Profil in stats/data.json, inklusive privater Repos.

- Anteil der Sprachen an deinen geschriebenen Zeilen (aus git log --numstat deiner Commits)
- zusammengeführte Pull Requests in öffentlichen Projekten, die dir nicht gehören
- Beitragsaktivität der letzten zwölf Monate (nur Stufe 0 bis 4 pro Tag)

Die Grafiken zeichnet danach scripts/build_readme.py.

Braucht ein Token mit Lesezugriff auf private Repos in der Umgebungsvariable GH_TOKEN.
Gibt bewusst keine Repo-Namen aus: Action-Logs eines öffentlichen Repos sind öffentlich.
Konfiguration: stats.toml. Keine Abhängigkeiten außer git und Python 3.11+.
"""
import fnmatch, json, os, re, subprocess, sys, tempfile, time, tomllib, urllib.error, urllib.parse, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = tomllib.loads((ROOT / "stats.toml").read_text(encoding="utf-8"))
TOKEN = os.environ.get("GH_TOKEN") or sys.exit("GH_TOKEN fehlt – Secret STATS_TOKEN anlegen")
EMAILS = {e.lower() for e in CFG["authors"]["emails"]}

LANG = {
    ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin", ".py": "Python", ".rs": "Rust",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".cjs": "JavaScript", ".swift": "Swift", ".cs": "C#",
    ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".cc": "C++",
    ".ps1": "PowerShell", ".psm1": "PowerShell", ".psd1": "PowerShell",
    ".sh": "Shell", ".bash": "Shell", ".html": "HTML", ".css": "CSS", ".scss": "SCSS",
    ".sql": "SQL", ".glsl": "GLSL", ".vert": "GLSL", ".frag": "GLSL", ".fsh": "GLSL", ".vsh": "GLSL",
    ".go": "Go", ".php": "PHP", ".lua": "Lua", ".vue": "Vue", ".svelte": "Svelte",
    ".astro": "Astro", ".nsi": "NSIS", ".bat": "Batchfile", ".cmd": "Batchfile",
}
FILENAMES = {"Dockerfile": "Dockerfile", "CMakeLists.txt": "CMake"}
COLORS = {  # GitHub-Linguist-Farben
    "Java": "#b07219", "Kotlin": "#A97BFF", "Python": "#3572A5", "Rust": "#dea584",
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Swift": "#F05138", "C#": "#178600",
    "C": "#555555", "C++": "#f34b7d", "PowerShell": "#5391FE", "Shell": "#89e051",
    "HTML": "#e34c26", "CSS": "#663399", "SCSS": "#c6538c", "SQL": "#e38c00", "PLpgSQL": "#336790",
    "GLSL": "#5686a5", "Go": "#00ADD8", "PHP": "#4F5D95", "Lua": "#000080", "Vue": "#41b883",
    "Svelte": "#ff3e00", "Astro": "#ff5a03", "NSIS": "#cccccc", "Batchfile": "#C1F12E",
    "Dockerfile": "#384d54", "CMake": "#DA3434", "Groovy": "#4298b8", "MDX": "#fcb32c",
}


# ── GitHub-API ──────────────────────────────────────────────────────────────
def fetch(req, attempts=5):
    """GET mit Wiederholung bei vorübergehenden Fehlern (5xx, Rate-Limit, Netzwerk)."""
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                m = re.search(r'<([^>]+)>; rel="next"', r.headers.get("Link", ""))
                return json.load(r), (m[1] if m else None)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                sys.exit("Token ungültig oder abgelaufen (401) – Secret STATS_TOKEN prüfen")
            retry = e.code >= 500 or e.code == 429 or (e.code == 403 and e.headers.get("X-RateLimit-Remaining") == "0")
            if not retry or attempt == attempts:
                sys.exit(f"GitHub-API-Fehler {e.code} – Token braucht den Scope 'repo'" if e.code in (403, 404)
                         else f"GitHub-API-Fehler {e.code} nach {attempt} Versuchen")
        except (urllib.error.URLError, TimeoutError):
            if attempt == attempts:
                raise
        wait = 5 * 2 ** (attempt - 1)
        print(f"GitHub antwortet nicht, neuer Versuch in {wait}s …")
        time.sleep(wait)


def api(path):
    items, url = [], f"https://api.github.com{path}"
    while url:
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"})
        data, url = fetch(req)
        if not isinstance(data, list):
            return data
        items += data
    return items


def list_repos():
    me = api("/user")["login"]
    repos = []
    for owner in CFG["repos"]["owners"]:
        if owner.lower() == me.lower():
            rs = api("/user/repos?affiliation=owner&per_page=100")
        else:
            rs = api(f"/orgs/{owner}/repos?type=all&per_page=100")
        repos += [r["full_name"] for r in rs if not r["fork"]]
    excl = set(CFG["repos"].get("exclude", []))
    return sorted(set(repos) - excl)


# ── Zeilen aus der Git-Historie ─────────────────────────────────────────────
def lang_of(path):
    name = path.rsplit("/", 1)[-1]
    if name in FILENAMES:
        return FILENAMES[name]
    return LANG.get("." + name.rsplit(".", 1)[-1].lower()) if "." in name else None


def real_path(p):  # "src/{a => b}/x.java" bzw. "a => b"
    m = re.match(r"(.*)\{(.*) => (.*)\}(.*)", p)
    return (m[1] + m[3] + m[4]).replace("//", "/") if m else p.split(" => ")[-1]


def my_commits(git_dir):
    excl, max_file = CFG["exclude"]["paths"], CFG["limits"]["max_lines_per_file_change"]
    log = subprocess.run(
        ["git", "-C", git_dir, "log", "--all", "--no-merges", "--numstat",
         "--format=\x01%ae|%at|%s"],
        capture_output=True, text=True, errors="replace").stdout
    for block in log.split("\x01")[1:]:
        head, *lines = block.strip("\n").split("\n")
        email, ts, subject = head.split("|", 2)
        if email.lower() not in EMAILS:
            continue
        files = []
        for line in lines:
            parts = line.split("\t")
            if len(parts) != 3 or parts[0] == "-":
                continue
            added, deleted, path = int(parts[0]), int(parts[1]), real_path(parts[2])
            lang = lang_of(path)
            if lang and added <= max_file and not any(fnmatch.fnmatch(path, x) for x in excl):
                files.append((lang, added, deleted))
        yield (email.lower(), ts, subject), files


def collect(repos, workdir):
    best, used, failed = {}, [], []
    for i, full in enumerate(repos, 1):
        git_dir = os.path.join(workdir, f"r{i}.git")
        url = f"https://x-access-token:{TOKEN}@github.com/{full}.git"
        ok = False
        for attempt in range(3):  # Klonen bei Serverfehlern wiederholen
            subprocess.run(["rm", "-rf", git_dir])
            if subprocess.run(["git", "clone", "-q", "--bare", url, git_dir],
                              capture_output=True).returncode == 0:
                ok = True
                break
            time.sleep(10 * (attempt + 1))
        if not ok:
            failed.append(i)
            continue
        found = False
        # Abgespaltene Repos (filter-repo) haben dieselben Commits mit neuen Hashes:
        # über (Autor, Zeit, Betreff) zusammenfassen, vollständigste Fassung behalten.
        for key, files in my_commits(git_dir):
            found = True
            total = sum(a for _, a, _ in files)
            if key not in best or total > best[key][0]:
                best[key] = (total, files)
        if found:
            used.append(full)
        subprocess.run(["rm", "-rf", git_dir])
    lines, commits, skipped = defaultdict(int), 0, 0
    for total, files in best.values():
        if total > CFG["limits"]["max_lines_per_commit"]:
            skipped += 1
            continue
        commits += 1
        for lang, added, _ in files:
            lines[lang] += added
    if failed:
        # Lieber abbrechen als halbe Zahlen veröffentlichen (Nummern statt Namen, Logs sind öffentlich)
        sys.exit(f"{len(failed)} Repos konnten nicht geklont werden (Nr. {failed}) – Token-Rechte prüfen")
    lines = {k: v for k, v in lines.items() if v > 0}
    if not commits:
        sys.exit("Keine eigenen Commits gefunden – E-Mails in stats.toml prüfen")
    return used, lines, commits, skipped


# ── Pull Requests und Aktivität ─────────────────────────────────────────────
def pull_requests(login):
    """Nur öffentliche Projekte (is:public), damit kein privater Repo-Name ins Profil gerät."""
    own = " ".join(f"-user:{o}" for o in CFG["repos"]["owners"])
    query = f"is:pr is:merged is:public author:{login} {own}"
    items, page = [], 1
    while True:  # die Suche liefert höchstens 1000 Treffer
        d = api("/search/issues?" + urllib.parse.urlencode({"q": query, "per_page": 100, "page": page}))
        items += d["items"]
        if len(d["items"]) < 100 or page == 10:
            break
        page += 1
    items.sort(key=lambda i: i["pull_request"]["merged_at"], reverse=True)
    repo = lambda i: i["repository_url"].split("/repos/")[1]
    return {
        "query": query, "total": d["total_count"],
        "repos": [{"repo": r, "count": c} for r, c in Counter(map(repo, items)).most_common()],
        "latest": [{"repo": repo(i), "number": i["number"], "title": i["title"]} for i in items[:10]],
    }


def activity(login):
    query = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
      totalContributions weeks { contributionDays { weekday contributionLevel } } } } } }"""
    d, _ = fetch(urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}))
    if d.get("errors"):
        sys.exit("Beitragsaktivität nicht lesbar: " + d["errors"][0].get("type", "unbekannter Fehler"))
    cal = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    levels = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
    weeks = []
    for w in cal["weeks"]:
        col = [-1] * 7  # -1 = Tag liegt außerhalb des Zeitraums
        for day in w["contributionDays"]:
            col[day["weekday"]] = levels.index(day["contributionLevel"])
        weeks.append(col)
    return cal["totalContributions"], weeks


def language_shares(lines):
    items = sorted(lines.items(), key=lambda x: -x[1])
    count = CFG["cards"]["top_languages"]
    head, rest = items[:count], sum(v for _, v in items[count:])
    if rest:
        head.append(("Other", rest))
    total = sum(lines.values())
    return [{"name": k, "share": round(100 * v / total, 1), "color": COLORS.get(k, "#8b949e")} for k, v in head]


def main():
    login = api("/user")["login"]
    prs = pull_requests(login)
    contributions, weeks = activity(login)
    repos = list_repos()
    with tempfile.TemporaryDirectory() as tmp:
        used, lines, commits, skipped = collect(repos, tmp)
    out = ROOT / "stats"
    out.mkdir(exist_ok=True)
    data = {"login": login, "languages": language_shares(lines), "pull_requests": prs,
            "contributions": contributions, "weeks": weeks}
    # Listen von Zahlen einzeilig, damit die täglichen Diffs lesbar bleiben
    raw = re.sub(r"\[\s+(-?\d[\d,\s-]*?)\s+\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]",
                 json.dumps(data, indent=2, ensure_ascii=False))
    (out / "data.json").write_text(raw + "\n", encoding="utf-8")
    print(f"{len(used)} Repos, {commits} Commits, {sum(lines.values())} Zeilen, {skipped} Großcommits übersprungen, "
          f"{prs['total']} Pull Requests")


if __name__ == "__main__":
    main()
