#!/usr/bin/env python3
"""Genera assets/stats.svg con las estadísticas públicas de GitHub.

Estilo: brutalismo japonés (papel / tinta / bermellón, mono + CJK).
Solo usa la biblioteca estándar. Ejecutar desde cualquier sitio:

    python3 scripts/gen_stats.py [--user sixbloq] [--out assets/stats.svg]

Si GITHUB_TOKEN está definido se usa para autenticar (recomendado en CI:
sube el límite de peticiones de 60/h a 5000/h).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

API = "https://api.github.com"

# Paleta y tipografías del perfil (ver assets/banner.svg).
PAPER = "#E9E4D8"
INK = "#141414"
RED = "#D8312A"
MONO = ("'JetBrains Mono','SFMono-Regular',Consolas,"
        "'Liberation Mono',Menlo,monospace")
JP = ("'Noto Sans CJK JP','Noto Sans JP',"
      "'Hiragino Kaku Gothic ProN','Yu Gothic',sans-serif")

W, H = 1200, 400
HEADER_H = 56
FOOTER_Y = 344


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def api_get(url: str) -> tuple[object, dict]:
    headers = {
        "User-Agent": "sixbloq-stats-widget",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response), dict(response.headers)


def fetch_user(user: str) -> dict:
    data, _ = api_get(f"{API}/users/{user}")
    return data  # type: ignore[return-value]


def fetch_repos(user: str) -> list[dict]:
    repos: list[dict] = []
    url: str | None = f"{API}/users/{user}/repos?per_page=100&type=owner"
    while url:
        data, headers = api_get(url)
        repos.extend(data)  # type: ignore[arg-type]
        url = None
        for part in headers.get("Link", "").split(","):
            if 'rel="next"' in part:
                url = part[part.find("<") + 1:part.find(">")]
    return [r for r in repos if not r.get("fork")]


def fetch_languages(repos: list[dict]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for repo in repos:
        if not repo.get("languages_url"):
            continue
        data, _ = api_get(repo["languages_url"])
        for lang, size in data.items():  # type: ignore[union-attr]
            totals[lang] = totals.get(lang, 0) + int(size)
    return totals


def bar_rows(languages: dict[str, int], limit: int = 4) -> list[tuple[str, float]]:
    total = sum(languages.values()) or 1
    ranked = sorted(languages.items(), key=lambda kv: kv[1], reverse=True)
    rows = [(name.upper(), size / total * 100) for name, size in ranked[:limit]]
    rest = sum(size for _, size in ranked[limit:])
    if rest:
        rows.append(("OTROS", rest / total * 100))
    return rows


def metric_cell(x: int, y: int, jp: str, en: str, value: str,
                value_size: int = 64) -> str:
    return f"""
  <!-- {en} -->
  <rect x="{x + 22}" y="{y + 30}" width="9" height="9" fill="{RED}"/>
  <text x="{x + 40}" y="{y + 39}" font-family="{JP}" font-size="15"
        fill="{INK}" opacity="0.75">{esc(jp)}</text>
  <text x="{x + 22}" y="{y + 62}" font-family="{MONO}" font-size="12"
        font-weight="700" letter-spacing="3" fill="{INK}">{esc(en)}</text>
  <text x="{x + 20}" y="{y + 122}" font-family="{MONO}" font-size="{value_size}"
        font-weight="800" letter-spacing="-2" fill="{INK}">{esc(value)}</text>"""


def render(user: dict, repos: list[dict], languages: dict[str, int]) -> str:
    repos_count = int(user.get("public_repos") or len(repos))
    stars = sum(int(r.get("stargazers_count") or 0) for r in repos)
    created = str(user.get("created_at") or "2022")[:4]
    years = max(1, date.today().year - int(created))
    rows = bar_rows(languages)
    top_lang = rows[0][0] if rows else "─"

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    login = esc(str(user.get("login") or "sixbloq"))

    # Grid tenue de fondo (se tapa con las franjas negras).
    grid = []
    for gx in range(0, W + 1, 40):
        grid.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{H}"/>')
    for gy in range(0, H + 1, 40):
        grid.append(f'<line x1="0" y1="{gy}" x2="{W}" y2="{gy}"/>')

    # Barras de lenguajes.
    bars = []
    track_x, track_w = 812, 300
    for index, (name, pct) in enumerate(rows):
        cy = 140 + index * 40
        fill = RED if index == 0 else INK
        width = max(3.0, track_w * pct / 100)
        bars.append(f"""
  <text x="700" y="{cy + 5}" font-family="{MONO}" font-size="13"
        font-weight="700" letter-spacing="1" fill="{INK}">{esc(name)}</text>
  <text x="1176" y="{cy + 5}" text-anchor="end" font-family="{MONO}"
        font-size="12" fill="{INK}" opacity="0.7">{pct:.1f}%</text>
  <rect x="{track_x}" y="{cy - 7}" width="{track_w}" height="14"
        fill="none" stroke="{INK}" stroke-width="2"/>
  <rect x="{track_x}" y="{cy - 7}" width="{width:.1f}" height="14"
        fill="{fill}"/>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"
     viewBox="0 0 {W} {H}" role="img"
     aria-label="Estadísticas de GitHub de {login}">
  <!-- 統計 / STATS ── generado por scripts/gen_stats.py · {today} -->
  <rect width="{W}" height="{H}" fill="{PAPER}"/>

  <!-- grid -->
  <g stroke="{INK}" stroke-width="1" opacity="0.05">
    {''.join(grid)}
  </g>

  <!-- cuerpo: métricas (izquierda) / lenguajes (derecha) -->
  <g stroke="{INK}" stroke-width="2">
    <line x1="672" y1="{HEADER_H}" x2="672" y2="{FOOTER_Y}"/>
    <line x1="336" y1="{HEADER_H}" x2="336" y2="200"/>
    <line x1="0" y1="200" x2="672" y2="200"/>
  </g>

  {metric_cell(0, HEADER_H, "リポジトリ", "REPOS", str(repos_count))}
  {metric_cell(336, HEADER_H, "スター", "STARS", str(stars))}
  {metric_cell(0, 200, "年", "YEARS", f"{years:02d}")}
  {metric_cell(336, 200, "言語", "TOP LANG", top_lang, value_size=42)}

  <!-- 言語 / LANGUAGES -->
  <rect x="700" y="80" width="9" height="9" fill="{RED}"/>
  <text x="718" y="89" font-family="{JP}" font-size="15" fill="{INK}"
        opacity="0.75">言語</text>
  <text x="752" y="89" font-family="{MONO}" font-size="12" font-weight="700"
        letter-spacing="3" fill="{INK}">/ LANGUAGES</text>
  <text x="1176" y="89" text-anchor="end" font-family="{MONO}" font-size="10"
        letter-spacing="1" fill="{INK}" opacity="0.55">BYTES · {today}</text>
  {''.join(bars)}

  <!-- cabecera -->
  <rect x="0" y="0" width="{W}" height="{HEADER_H}" fill="{INK}"/>
  <rect x="0" y="0" width="{HEADER_H}" height="{HEADER_H}" fill="{RED}"/>
  <text x="28" y="40" text-anchor="middle" font-family="{JP}" font-size="30"
        font-weight="900" fill="{PAPER}">六</text>
  <text x="78" y="37" font-family="{MONO}" font-size="20" font-weight="700"
        letter-spacing="4" fill="{PAPER}">STATS / 統計</text>
  <text x="1176" y="35" text-anchor="end" font-family="{MONO}" font-size="13"
        letter-spacing="2" fill="{PAPER}" opacity="0.8">SIXBLOQ ── GITHUB.COM/SIXBLOQ</text>

  <!-- pie -->
  <rect x="0" y="{FOOTER_Y}" width="{W}" height="{H - FOOTER_Y}" fill="{INK}"/>
  <text x="24" y="{FOOTER_Y + 33}" font-family="{MONO}" font-size="12"
        letter-spacing="2" fill="{PAPER}" opacity="0.8">GENERADO {today} ── GITHUB API</text>
  <text x="1176" y="{FOOTER_Y + 33}" text-anchor="end" font-family="{JP}"
        font-size="13" fill="{PAPER}" opacity="0.8">日本ブルータリズム ── JAPANESE BRUTALISM</text>
</svg>
"""


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", default="sixbloq")
    parser.add_argument("--out", default=str(root / "assets" / "stats.svg"))
    args = parser.parse_args()

    try:
        user = fetch_user(args.user)
        repos = fetch_repos(args.user)
        languages = fetch_languages(repos)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
        print(f"error: no se pudo leer la API de GitHub: {error}",
              file=sys.stderr)
        return 1

    svg = render(user, repos, languages)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(svg, encoding="utf-8")
    tmp.replace(out)
    print(f"ok: {out} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
