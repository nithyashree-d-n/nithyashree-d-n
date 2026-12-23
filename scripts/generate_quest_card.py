#!/usr/bin/env python3
"""Generate dark & light Explorer's Atlas RPG Quest Card SVGs from live GitHub stats."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "nithyashree-d-n")
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "assets"

LANG_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Java": "#B07219",
    "C": "#555555",
    "SQL": "#E38C00",
    "Vue": "#41B883",
    "Jupyter Notebook": "#DA5B0B",
}

THEMES = {
    "dark": {
        "bg": "#0D1117",
        "panel": "#161B22",
        "border": "#2B3A4A",
        "text": "#E6EDF3",
        "muted": "#8B949E",
        "teal": "#2DD4BF",
        "gold": "#FBBF24",
        "coral": "#FB7185",
        "bar_track": "#21262D",
        "chip_bg": "#111A24",
    },
    "light": {
        "bg": "#FFFFFF",
        "panel": "#F4F9F9",
        "border": "#CBD5E1",
        "text": "#0F172A",
        "muted": "#475569",
        "teal": "#0D9488",
        "gold": "#D97706",
        "coral": "#E11D48",
        "bar_track": "#E2E8F0",
        "chip_bg": "#ECFDF5",
    },
}


def fetch_json(url: str) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "explorers-atlas-quest-card/1.0",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_rank(level: int) -> str:
    if level >= 15:
        return "Grand Cartographer"
    if level >= 10:
        return "Master Pathfinder"
    if level >= 6:
        return "Trailblazer"
    if level >= 3:
        return "Field Scout"
    return "Apprentice Explorer"


def collect_stats() -> dict:
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    repos = fetch_json(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner"
    )

    public_repos = int(user.get("public_repos", len(repos)))
    followers = int(user.get("followers", 0))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    total_forks = sum(int(r.get("forks_count", 0)) for r in repos)

    lang_counts: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    sorted_langs = sorted(lang_counts.items(), key=lambda item: (-item[1], item[0]))
    total_lang_repos = sum(count for _, count in sorted_langs) or 1
    top_langs = [
        {
            "name": name,
            "count": count,
            "pct": round(count * 100 / total_lang_repos),
            "color": LANG_COLORS.get(name, "#2DD4BF"),
        }
        for name, count in sorted_langs[:5]
    ]

    unique_langs = len(lang_counts)
    xp = (
        public_repos * 120
        + total_stars * 80
        + total_forks * 60
        + followers * 25
        + unique_langs * 90
    )
    xp_per_level = 500
    level = max(1, xp // xp_per_level + 1)
    xp_in_level = xp % xp_per_level
    xp_pct = round(xp_in_level * 100 / xp_per_level)

    created = user.get("created_at", "")[:10] or "2025-04-19"
    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    return {
        "username": USERNAME,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "followers": followers,
        "unique_langs": unique_langs,
        "top_langs": top_langs,
        "xp": xp,
        "xp_in_level": xp_in_level,
        "xp_per_level": xp_per_level,
        "xp_pct": xp_pct,
        "level": level,
        "rank": compute_rank(level),
        "created": created,
        "updated": updated,
    }


def render_svg(stats: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    bar_width = 390
    filled_w = max(8, round(bar_width * stats["xp_pct"] / 100))

    # Build segmented language bar & legend
    lang_bar_x = 0
    lang_bar_total_w = 400
    lang_segments = []
    legend_items = []
    for i, item in enumerate(stats["top_langs"]):
        seg_w = round(lang_bar_total_w * item["pct"] / 100)
        if i == len(stats["top_langs"]) - 1:
            seg_w = max(4, lang_bar_total_w - lang_bar_x)
        seg_w = max(4, seg_w)
        lang_segments.append(
            f'<rect x="{lang_bar_x}" y="0" width="{seg_w}" height="10" fill="{item["color"]}"/>'
        )
        lang_bar_x += seg_w

        col = i % 2
        row = i // 2
        lx = col * 204
        ly = row * 24
        safe_name = html.escape(item["name"])
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="5" r="4.5" fill="{item["color"]}"/>'
            f'<text x="16" y="9" class="muted" font-size="12.5">'
            f'{safe_name} <tspan fill="{t["text"]}" font-weight="700">{item["pct"]}%</tspan>'
            f"</text></g>"
        )

    rank_esc = html.escape(stats["rank"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 265" width="100%" role="img" aria-label="Explorer's Atlas RPG Quest Card for {USERNAME}">
  <defs>
    <linearGradient id="xp-grad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['teal']}"/>
      <stop offset="60%" stop-color="{t['gold']}"/>
      <stop offset="100%" stop-color="{t['coral']}"/>
    </linearGradient>
    <clipPath id="lang-clip-{theme_name}">
      <rect x="0" y="0" width="{lang_bar_total_w}" height="10" rx="5"/>
    </clipPath>
    <style>
      .sans {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Arial, sans-serif; }}
      .mono {{ font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace; }}
      .title {{ font-family: 'Segoe UI', -apple-system, sans-serif; font-weight: 800; fill: {t['text']}; }}
      .muted {{ font-family: 'Segoe UI', -apple-system, sans-serif; fill: {t['muted']}; }}
      .stat-val {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 22px; font-weight: 700; fill: {t['text']}; }}
      .stat-lbl {{ font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 10.5px; letter-spacing: 0.8px; fill: {t['muted']}; }}
    </style>
  </defs>

  <!-- Outer Card -->
  <rect x="1" y="1" width="918" height="263" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="1" y="1" width="918" height="4" rx="2" fill="url(#xp-grad-{theme_name})"/>

  <!-- Left Panel: Explorer Status & XP -->
  <g transform="translate(28, 30)">
    <text class="mono" x="0" y="12" font-size="11.5" font-weight="700" fill="{t['teal']}" letter-spacing="1.4">&#x25C8; EXPLORER STATUS CARD</text>
    <text class="title" x="0" y="42" font-size="23">Level {stats['level']} &#x00B7; <tspan fill="{t['gold']}">{rank_esc}</tspan></text>
    <text class="muted" x="0" y="64" font-size="13">Class: Dual-Degree Builder (BE CSE &#x00D7; BS Data Science)</text>

    <!-- XP Progress Bar -->
    <g transform="translate(0, 82)">
      <text class="mono" x="0" y="0" font-size="11.5" fill="{t['muted']}">TOTAL XP: <tspan fill="{t['text']}" font-weight="700">{stats['xp']:,}</tspan></text>
      <text class="mono" x="{bar_width}" y="0" font-size="11.5" fill="{t['teal']}" text-anchor="end">{stats['xp_in_level']} / {stats['xp_per_level']} to LVL {stats['level'] + 1}</text>
      <rect x="0" y="10" width="{bar_width}" height="12" rx="6" fill="{t['bar_track']}"/>
      <rect x="0" y="10" width="{filled_w}" height="12" rx="6" fill="url(#xp-grad-{theme_name})"/>
    </g>

    <!-- 4 Stat Tiles -->
    <g transform="translate(0, 128)">
      <rect x="0" y="0" width="90" height="62" rx="10" fill="{t['panel']}" stroke="{t['border']}"/>
      <text class="stat-val" x="45" y="30" text-anchor="middle" fill="{t['teal']}">{stats['public_repos']}</text>
      <text class="stat-lbl" x="45" y="48" text-anchor="middle">REPOS</text>

      <rect x="100" y="0" width="90" height="62" rx="10" fill="{t['panel']}" stroke="{t['border']}"/>
      <text class="stat-val" x="145" y="30" text-anchor="middle" fill="{t['gold']}">{stats['unique_langs']}</text>
      <text class="stat-lbl" x="145" y="48" text-anchor="middle">LANGUAGES</text>

      <rect x="200" y="0" width="90" height="62" rx="10" fill="{t['panel']}" stroke="{t['border']}"/>
      <text class="stat-val" x="245" y="30" text-anchor="middle" fill="{t['coral']}">{stats['total_stars']}</text>
      <text class="stat-lbl" x="245" y="48" text-anchor="middle">STARS</text>

      <rect x="300" y="0" width="90" height="62" rx="10" fill="{t['panel']}" stroke="{t['border']}"/>
      <text class="stat-val" x="345" y="30" text-anchor="middle">{stats['followers']}</text>
      <text class="stat-lbl" x="345" y="48" text-anchor="middle">FOLLOWERS</text>
    </g>

    <text class="mono" x="0" y="214" font-size="10.5" fill="{t['muted']}">GUILD: IIT MADRAS BS &#x00B7; JNNCE CSE &#x00B7; IEEE</text>
  </g>

  <!-- Vertical Divider -->
  <line x1="454" y1="30" x2="454" y2="236" stroke="{t['border']}" stroke-width="1.2" stroke-dasharray="4 4"/>

  <!-- Right Panel: Academic Loadout & Top Languages -->
  <g transform="translate(486, 30)">
    <text class="mono" x="0" y="12" font-size="11.5" font-weight="700" fill="{t['gold']}" letter-spacing="1.4">&#x25C8; DUAL-DEGREE STATS &amp; TECH MIX</text>

    <!-- Academic GPA Badges -->
    <g transform="translate(0, 28)">
      <rect x="0" y="0" width="194" height="54" rx="10" fill="{t['chip_bg']}" stroke="{t['teal']}" stroke-opacity="0.45"/>
      <text class="mono" x="14" y="21" font-size="10.5" fill="{t['teal']}">BE CSE &#x00B7; JNNCE</text>
      <text class="title" x="14" y="42" font-size="16">CGPA 9.28 <tspan class="muted" font-size="11" font-weight="400">/ 10</tspan></text>

      <rect x="206" y="0" width="194" height="54" rx="10" fill="{t['chip_bg']}" stroke="{t['gold']}" stroke-opacity="0.45"/>
      <text class="mono" x="220" y="21" font-size="10.5" fill="{t['gold']}">BS DS &#x00B7; IIT MADRAS</text>
      <text class="title" x="220" y="42" font-size="16">CGPA 8.64 <tspan class="muted" font-size="11" font-weight="400">/ 10</tspan></text>
    </g>

    <!-- Language Distribution -->
    <g transform="translate(0, 102)">
      <text class="mono" x="0" y="0" font-size="11" fill="{t['muted']}">PUBLIC REPOSITORY LANGUAGES</text>
      <g transform="translate(0, 12)" clip-path="url(#lang-clip-{theme_name})">
        <rect x="0" y="0" width="{lang_bar_total_w}" height="10" fill="{t['bar_track']}"/>
        {"".join(lang_segments)}
      </g>
      <g transform="translate(0, 36)">
        {"".join(legend_items)}
      </g>
    </g>

    <text class="mono" x="400" y="214" font-size="10.5" fill="{t['muted']}" text-anchor="end">SINCE {stats['created']} &#x00B7; UPDATED {stats['updated']}</text>
  </g>
</svg>
"""


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        stats = collect_stats()
    except urllib.error.URLError as exc:
        raise SystemExit(f"Failed to fetch GitHub stats for {USERNAME}: {exc}") from exc

    for theme_name in ("dark", "light"):
        out_path = OUTPUT_DIR / f"quest-card-{theme_name}.svg"
        out_path.write_text(render_svg(stats, theme_name), encoding="utf-8")
        print(f"Wrote {out_path} (Level {stats['level']}, XP {stats['xp']})")


if __name__ == "__main__":
    main()
