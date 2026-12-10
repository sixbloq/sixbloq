#!/usr/bin/env python3
"""Genera las láminas SVG del perfil (secciones 01-05 y 07).

Mismo sistema visual que assets/stats.svg: papel / tinta / bermellón,
grid duro, tipografía mono + CJK y franja negra de cabecera.

    python3 scripts/gen_widgets.py [--out assets]

La sección 06 (estadísticas) es dinámica y vive en scripts/gen_stats.py.
"""
from __future__ import annotations

import argparse
from pathlib import Path

PAPER = "#E9E4D8"
INK = "#141414"
RED = "#D8312A"
MONO = ("'JetBrains Mono','SFMono-Regular',Consolas,"
        "'Liberation Mono',Menlo,monospace")
JP = ("'Noto Sans CJK JP','Noto Sans JP',"
      "'Hiragino Kaku Gothic ProN','Yu Gothic',sans-serif")

W = 1200
HEADER_H = 56
PAD = 40
BOTTOM = 6


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def tw(text: str, size: float) -> float:
    """Ancho aproximado de un texto (mono latino / CJK a ancho completo)."""
    total = 0.0
    for ch in text:
        total += size if ord(ch) > 0x2E80 else size * 0.6
    return total


def t(x: float, y: float, text: str, size: float = 15, weight: int = 400,
      fill: str = INK, anchor: str = "start", ls: float = 0,
      opacity: float = 1, jp: bool = False) -> str:
    font = JP if jp else MONO
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{ls}" fill="{fill}" '
            f'text-anchor="{anchor}" opacity="{opacity}">{esc(text)}</text>')


def r(x: float, y: float, w: float, h: float, fill: str = "none",
      stroke: str = INK, sw: float = 2) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def header(num: str, jp: str, en: str) -> str:
    x_en = 78 + tw(jp, 19) + 12
    return f"""
  <rect x="0" y="0" width="{W}" height="{HEADER_H}" fill="{INK}"/>
  <rect x="0" y="0" width="{HEADER_H}" height="{HEADER_H}" fill="{RED}"/>
  {t(28, 37, num, 22, 900, PAPER, "middle")}
  {t(78, 36, jp, 19, 700, PAPER, jp=True)}
  {t(x_en, 36, f'/ {en}', 14, 700, PAPER, ls=3, opacity=0.85)}
  {t(W - 24, 35, '6_BLOQ ── PROFILE', 12, 400, PAPER, 'end', ls=2,
     opacity=0.7)}"""


def frame(num: str, jp: str, en: str, body: str, height: float) -> str:
    h = HEADER_H + height + BOTTOM
    grid = []
    for gx in range(0, W + 1, 40):
        grid.append(f'<line x1="{gx}" y1="0" x2="{gx}" y2="{h}"/>')
    for gy in range(0, int(h) + 1, 40):
        grid.append(f'<line x1="0" y1="{gy}" x2="{W}" y2="{gy}"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}"
     height="{h:.0f}" viewBox="0 0 {W} {h:.0f}" role="img"
     aria-label="6_BLOQ ─ {en}">
  <!-- {num} / {jp} ── generado por scripts/gen_widgets.py -->
  <rect width="{W}" height="{h:.0f}" fill="{PAPER}"/>
  <g stroke="{INK}" stroke-width="1" opacity="0.05">
    {''.join(grid)}
  </g>
  {body}
  {header(num, jp, en)}
  <rect x="0" y="{h - BOTTOM:.0f}" width="{W}" height="{BOTTOM}" fill="{INK}"/>
  <rect x="0" y="{h - BOTTOM:.0f}" width="120" height="{BOTTOM}" fill="{RED}"/>
</svg>
"""


# ── 01 ── 自己紹介 / ABOUT ────────────────────────────────────────────

def widget_about() -> str:
    rows = [
        ("NAME", "名前", "Ignacio Adonis Saavedra Guerra"),
        ("ALIAS", "別名", "sixbloq ── 6_bloq"),
        ("BASE", "拠点", "Santiago, Chile ── UTC-3"),
        ("ROLE", "職種", "Desarrollo de software · Ciberseguridad (Pentesting)"),
        ("FOCUS", "焦点", "Backend · FiveM · VR · Seguridad ofensiva"),
        ("FACT", "雑学", "Duermo mucho"),
    ]
    parts, y = [], 100.0
    for en, jp, value in rows:
        parts.append(t(PAD, y, en, 11, 700, ls=2))
        parts.append(t(PAD + 130, y, value, 16))
        parts.append(t(W - PAD, y, jp, 13, anchor="end", opacity=0.45, jp=True))
        parts.append(f'<line x1="{PAD}" y1="{y + 14}" x2="{W - PAD}" '
                     f'y2="{y + 14}" stroke="{INK}" stroke-width="1" '
                     f'opacity="0.12"/>')
        y += 42
    y += 14
    for jp, text in [
        ("現在", "NOW ─ estudiando Ciberseguridad (Pentesting) y hacking ético."),
        ("依頼", "ASK ME ─ RolePlay · Backend · Diseño · Animación · Edición."),
    ]:
        parts.append(r(PAD, y - 10, 9, 9, fill=RED))
        parts.append(t(PAD + 20, y, text, 13))
        parts.append(t(W - PAD, y, jp, 13, anchor="end", opacity=0.45, jp=True))
        y += 30
    return frame("01", "自己紹介", "ABOUT", "".join(parts), y + 10 - HEADER_H)


# ── 02 ── 技術 / STACK ──────────────────────────────────────────────

def chips(x0: float, y: float, max_x: float, items: list[str],
          accent: bool = False) -> tuple[str, float]:
    parts, x = [], x0
    for item in items:
        w = tw(item, 12) + 26
        if x + w > max_x:
            x = x0
            y += 36
        parts.append(r(x, y - 20, w, 28, RED if accent else "none"))
        parts.append(t(x + 13, y, item, 12, 700,
                       PAPER if accent else INK, ls=0.5))
        x += w + 8
    return "".join(parts), y + 36


def group(y: float, jp: str, en: str, items: list[str],
          accent: bool = False) -> tuple[str, float]:
    parts = [
        r(PAD, y - 10, 9, 9, fill=RED),
        t(PAD + 20, y, jp, 14, opacity=0.8, jp=True),
        t(PAD + 20 + tw(jp, 14) + 10, y, f"/ {en}", 11, 700, ls=2),
    ]
    chip_svg, next_y = chips(PAD, y + 32, W - PAD, items, accent)
    return "".join(parts) + chip_svg, next_y + 14


def widget_stack() -> str:
    groups = [
        ("言語", "LENGUAJES", ["JavaScript", "Python", "Node.js", "C++",
                              "Lua", "Bash", "Git"], False),
        ("データ", "BASES DE DATOS", ["MySQL", "PostgreSQL", "MongoDB",
                                     "SQLite"], False),
        ("セキュリティ", "PENTESTING", ["Kali Linux", "BlackArch",
                                       "Arch Linux", "Burp Suite",
                                       "Wireshark", "Linux"], False),
        ("仮想現実", "VR", ["Unity", "Unreal Engine", "Meta Quest",
                            "OpenXR", "VRChat", "Udon", "Blender"], False),
        ("FiveM", "GTA RP", ["FiveM Scripting", "ESX", "QBCore", "QBox"],
         True),
    ]
    parts, y = [], 96.0
    for jp, en, items, accent in groups:
        svg, y = group(y, jp, en, items, accent)
        parts.append(svg)
    return frame("02", "技術", "STACK", "".join(parts), y - HEADER_H)


# ── 03 ── 技能 / SKILLS ─────────────────────────────────────────────

def widget_skills() -> str:
    rows = [
        ("Lua", 4, "中〜上級"),
        ("Python", 4, "中〜上級"),
        ("Bash", 4, "中〜上級"),
        ("VR ─ Unity / Unreal", 3, "初中級"),
        ("Bases de datos", 3, "初中級"),
        ("C++", 3, "初中級"),
        ("JavaScript", 3, "初中級"),
        ("Node.js", 2, "初級"),
        ("Pentesting ─ Kali / BlackArch", 2, "初級"),
    ]
    parts, y = [], 100.0
    for index, (name, level, jp_level) in enumerate(rows, start=1):
        parts.append(t(PAD, y, f"{index:02d}", 11, opacity=0.45))
        parts.append(t(PAD + 34, y, name, 14, 700))
        for segment in range(5):
            parts.append(r(400 + segment * 50, y - 13, 44, 16,
                           fill=INK if segment < level else "none"))
        parts.append(t(400 + 5 * 50 + 10, y, f"{level}/5", 11, opacity=0.6))
        parts.append(t(W - PAD, y, jp_level, 13, anchor="end",
                       opacity=0.45, jp=True))
        y += 40
    return frame("03", "技能", "SKILLS", "".join(parts), y + 16 - HEADER_H)


# ── 04 / 05 ── listas ───────────────────────────────────────────────

def widget_list(num: str, jp: str, en: str, rows: list[tuple[str, str]]) -> str:
    parts, y = [], 100.0
    for text, jp_tag in rows:
        parts.append(r(PAD, y - 10, 9, 9, fill=RED))
        parts.append(t(PAD + 20, y, text, 14, 700))
        parts.append(t(W - PAD, y, jp_tag, 13, anchor="end", opacity=0.45,
                       jp=True))
        y += 38
    return frame(num, jp, en, "".join(parts), y + 14 - HEADER_H)


# ── 07 ── 連絡 / CONTACT ────────────────────────────────────────────

def widget_contact() -> str:
    items = [
        ("GITHUB", "github.com/sixbloq"),
        ("MAIL", "ignacio.saavedra@sixbloq.dev"),
        ("MAIL", "supernsprivado@gmail.com"),
        ("DISCORD", "923050489262800928"),
        ("YOUTUBE", "@6_bloq"),
        ("INSTAGRAM", "@6_bloq"),
        ("LINKEDIN", "ignacio-saavedra-guerra"),
    ]
    columns = [items[:4], items[4:]]
    parts = []
    for col_index, column in enumerate(columns):
        x, y = PAD + col_index * 520, 104.0
        for label, value in column:
            box_w = tw(label, 10) + 18
            parts.append(r(x, y - 14, box_w, 20, stroke=RED))
            parts.append(t(x + 9, y + 1, label, 10, 700, RED, ls=1.5))
            parts.append(t(x, y + 27, value, 13))
            y += 52
    parts.append(r(W - 150, 180, 76, 76, fill=RED))
    parts.append(t(W - 112, 236, "六", 48, 900, PAPER, "middle", jp=True))
    return frame("07", "連絡", "CONTACT", "".join(parts), 300)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="assets")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    widgets = {
        "about.svg": widget_about(),
        "stack.svg": widget_stack(),
        "skills.svg": widget_skills(),
        "vr.svg": widget_list("04", "仮想現実", "VIRTUAL REALITY", [
            ("Creación y setup de avatares para VRChat", "アバター"),
            ("Scripting básico en Udon (VRChat)", "スクリプト"),
            ("Explorando Unity, Unreal Engine y OpenXR", "エンジン"),
        ]),
        "fivem.svg": widget_list("05", "FiveM", "GTA RP", [
            ("Scripting de recursos para FiveM", "スクリプト"),
            ("Frameworks: ESX · QBCore · QBox", "フレームワーク"),
            ("Mapping de mapas e interiores para servidores RP", "マッピング"),
        ]),
        "contact.svg": widget_contact(),
    }
    for name, svg in widgets.items():
        path = out / name
        path.write_text(svg, encoding="utf-8")
        print(f"ok: {path} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
