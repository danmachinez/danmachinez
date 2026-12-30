#!/usr/bin/env python3
"""Gera assets/languages.svg e atualiza a secao dinamica do README do perfil.

Le todos os repositorios do usuario (publicos e privados, se o token permitir),
soma os bytes por linguagem e descobre o repositorio com push mais recente
para a linha "Currently working on".
"""
import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_USER", "danmachinez")
TOKEN = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN", "")

# Tons dessaturados das cores oficiais: mantem a identidade, sem virar arco-iris
COLORS = {
    "Luau": "#5B9BD5", "Lua": "#6E7FB8", "Python": "#6A9BB8",
    "JavaScript": "#C9B458", "TypeScript": "#5B8DB8", "HTML": "#C46A4E",
    "CSS": "#8B7BB8", "Shell": "#8FAE6B", "Java": "#B08A5B",
    "C": "#8B949E", "C++": "#C47B96", "C#": "#5FA36B", "PHP": "#7B84B8",
    "Go": "#5BA8B8", "Rust": "#C49A7B", "Kotlin": "#9B8BC4",
    "Swift": "#C47B5B", "Ruby": "#A65B5B", "Vue": "#6BAE8F",
    "Jupyter Notebook": "#C48A5B", "Dockerfile": "#7B8B99",
}
DEFAULT_COLOR = "#8B949E"
EXCLUDE = {"danmachinez"}  # repo do perfil nao conta


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {TOKEN}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "danmachinez-profile-stats",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def main():
    repos, page = [], 1
    while True:
        batch = api(f"/user/repos?per_page=100&page={page}&affiliation=owner")
        if not batch:
            break
        repos.extend(batch)
        page += 1

    repos = [r for r in repos if not r["fork"] and r["name"] not in EXCLUDE]
    totals = Counter()
    for repo in repos:
        for lang, size in api(f"/repos/{USER}/{repo['name']}/languages").items():
            totals[lang] += size

    total = sum(totals.values()) or 1
    ranked = totals.most_common(6)
    latest = max(repos, key=lambda r: r["pushed_at"]) if repos else None
    latest_lang = (latest or {}).get("language") or "code"
    latest_name = (latest or {}).get("name", "-")
    latest_private = bool((latest or {}).get("private"))
    lock_svg = " 🔒" if latest_private else ""
    lock_md = " 🔒 `private`" if latest_private else ""

    # ---- SVG ----
    width, row_h, pad = 460, 26, 18
    height = pad * 2 + 30 + row_h * len(ranked) + 34
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Helvetica Neue, Arial, sans-serif" letter-spacing="0.2">',
        f'<rect width="{width}" height="{height}" rx="8" fill="#0D1117" stroke="#30363D"/>',
        f'<text x="{pad}" y="{pad + 16}" font-size="15" font-weight="700" letter-spacing="0.6" fill="#E6EDF3">MOST USED LANGUAGES</text>',
    ]
    y = pad + 44
    for lang, size in ranked:
        pct = size / total * 100
        color = COLORS.get(lang, DEFAULT_COLOR)
        bar_w = max(4, (width - pad * 2 - 150) * pct / 100)
        parts += [
            f'<circle cx="{pad + 6}" cy="{y - 4}" r="6" fill="{color}"/>',
            f'<text x="{pad + 20}" y="{y}" font-size="13" fill="#E6EDF3">{lang}</text>',
            f'<rect x="{pad + 140}" y="{y - 11}" width="{bar_w:.0f}" height="10" rx="5" fill="{color}"/>',
            f'<text x="{width - pad}" y="{y}" font-size="12.5" fill="#9BA7B4" text-anchor="end" font-family="ui-monospace, Consolas, monospace">{pct:.1f}%</text>',
        ]
        y += row_h
    stamp = datetime.now(timezone.utc).strftime("%d/%m/%Y")
    parts.append(
        f'<text x="{pad}" y="{height - 14}" font-size="11" fill="#8B949E">'
        f'Currently working with {latest_lang} · latest repo: {latest_name}{lock_svg} · updated {stamp}</text>'
    )
    parts.append("</svg>")
    os.makedirs("assets", exist_ok=True)
    with open("assets/languages.svg", "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))

    # ---- README ----
    lines = ["<!-- LANGUAGES:START -->",
             f"Currently working with **{latest_lang}** — latest active repo: `{latest_name}`{lock_md}.",
             "",
             "![Most used languages](assets/languages.svg)",
             "<!-- LANGUAGES:END -->"]
    block = "\n".join(lines)
    with open("README.md", encoding="utf-8") as fh:
        readme = fh.read()
    if "<!-- LANGUAGES:START -->" in readme:
        start = readme.index("<!-- LANGUAGES:START -->")
        end = readme.index("<!-- LANGUAGES:END -->") + len("<!-- LANGUAGES:END -->")
        readme = readme[:start] + block + readme[end:]
    else:
        readme = readme.rstrip() + "\n\n## Languages\n\n" + block + "\n"
    with open("README.md", "w", encoding="utf-8") as fh:
        fh.write(readme)
    print("OK", ranked, "latest:", latest_name, latest_lang)


if __name__ == "__main__":
    main()
