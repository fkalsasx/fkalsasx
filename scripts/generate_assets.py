#!/usr/bin/env python3
"""
Fkalsasx GitHub Profile — Windows XP Luna Pixel-Art SVG Asset Generator.
Zero external dependencies (Python 3.10+ stdlib only).

Fetches live public metadata from GitHub API (with graceful fallback) and
generates crisp, optimized, edge-aligned Windows XP Luna pixel-art SVGs:
  - assets/hero.svg           (1200x520)  Bliss desktop + Welcome.exe + XP user tile + live status
  - assets/btn-repos.svg      (300x52)    Quick-Launch: C:\Projects
  - assets/btn-aegiscore.svg  (300x52)    Quick-Launch: AegisCore latest .exe
  - assets/btn-traceglass.svg (300x52)    Quick-Launch: Traceglass Live Demo
  - assets/btn-contact.svg    (300x52)    Quick-Launch: Mail / Contact
  - assets/aegiscore.svg      (1200x268)  Flagship #1: AegisCore Endpoint Security
  - assets/traceglass.svg     (1200x252)  Flagship #2: Traceglass HAR Workbench
  - assets/crashguard.svg     (600x288)   2-Col Left:  CrashGuard Engine
  - assets/mimo.svg           (600x288)   2-Col Right: Mimo & the Bloombop
  - assets/riftevora.svg      (600x288)   2-Col Left:  Riftevora 3.1
  - assets/veskoryn.svg       (600x288)   2-Col Right: Veskoryn Browser Engine
  - assets/telemetry.svg      (1200x256)  Windows XP Task Manager — Live GitHub Telemetry
  - assets/toolkit.svg        (1200x260)  Windows XP System Properties — Stack & Craft
  - assets/signature.svg      (1200x68)   Windows XP Taskbar Footer
"""

from __future__ import annotations

import json
import math
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape

USERNAME = "fkalsasx"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")

FALLBACK_STATS = {
    "public_repos": 7,
    "total_stars": 6,
    "shipped_releases": 5,
    "aegiscore_version": "v6.0.0",
    "traceglass_version": "v2.1.0",
    "riftevora_version": "v3.1.0",
    "crashguard_version": "v1.0.0",
    "mimo_release": "Windows ZIP",
    "languages": {
        "C#": 724138,
        "Python": 407917,
        "JavaScript": 379067,
        "HTML / CSS": 132739,
        "C++ / Rust": 20565,
    },
    "updated_date": "2026-11-28",
}


# ---------------------------------------------------------------------------
# GitHub API Live Data Fetcher (Zero Dependencies)
# ---------------------------------------------------------------------------
def _gh_get(path: str) -> tuple[int, object | None]:
    url = f"https://api.github.com/{path.lstrip('/')}"
    headers = {
        "User-Agent": "fkalsasx-profile-generator/2.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, None
    except Exception:
        return 0, None


def fetch_live_stats() -> dict:
    stats = json.loads(json.dumps(FALLBACK_STATS))
    stats["updated_date"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if os.environ.get("OFFLINE_MODE") == "1":
        return stats

    st_u, user = _gh_get(f"users/{USERNAME}")
    st_r, repos = _gh_get(f"users/{USERNAME}/repos?per_page=100&sort=updated")
    if st_u != 200 or st_r != 200 or not isinstance(user, dict) or not isinstance(repos, list):
        return stats

    stats["public_repos"] = int(user.get("public_repos", len(repos)))
    stats["total_stars"] = sum(int(r.get("stargazers_count", 0)) for r in repos if isinstance(r, dict))

    lang_totals: dict[str, int] = {}
    shipped = 0
    partial_error = False
    for r in repos:
        if not isinstance(r, dict):
            continue
        name = r.get("name", "")
        if not name or name.lower() == USERNAME.lower():
            continue

        st_l, langs = _gh_get(f"repos/{USERNAME}/{name}/languages")
        if st_l == 200 and isinstance(langs, dict):
            for k, v in langs.items():
                if isinstance(v, (int, float)):
                    lang_totals[k] = lang_totals.get(k, 0) + int(v)
        else:
            partial_error = True

        st_rel, rel = _gh_get(f"repos/{USERNAME}/{name}/releases/latest")
        if st_rel == 200 and isinstance(rel, dict) and rel.get("tag_name"):
            shipped += 1
            tag = str(rel["tag_name"])
            short_tag = tag.split("-")[0] if tag.startswith("v") else tag
            if name == "AegisCore":
                stats["aegiscore_version"] = short_tag
            elif name == "traceglass":
                stats["traceglass_version"] = short_tag
            elif name == "riftevora":
                stats["riftevora_version"] = short_tag
            elif name == "CrashGuard-Engine":
                stats["crashguard_version"] = short_tag
        elif st_rel != 404:
            partial_error = True

    # Only overwrite aggregate totals when all repo queries completed without rate-limit errors
    if not partial_error:
        if shipped > 0:
            stats["shipped_releases"] = shipped

        if lang_totals:
            grouped = {
                "C#": lang_totals.get("C#", 0),
                "Python": lang_totals.get("Python", 0),
                "JavaScript": lang_totals.get("JavaScript", 0),
                "HTML / CSS": lang_totals.get("HTML", 0) + lang_totals.get("CSS", 0),
                "C++ / Rust": lang_totals.get("C++", 0) + lang_totals.get("Rust", 0),
            }
            grouped = {k: v for k, v in grouped.items() if v > 0}
            if grouped:
                stats["languages"] = dict(sorted(grouped.items(), key=lambda kv: kv[1], reverse=True))

    return stats


# ---------------------------------------------------------------------------
# Pixel Sprite Renderer (RLE-compressed horizontal spans for crisp tiny SVGs)
# ---------------------------------------------------------------------------
def render_sprite(grid: list[str], palette: dict[str, str], x0: int, y0: int, px: int = 2, cls: str = "") -> str:
    rects: list[str] = []
    for row_idx, row in enumerate(grid):
        col = 0
        n = len(row)
        while col < n:
            ch = row[col]
            if ch in (".", " ") or ch not in palette:
                col += 1
                continue
            start = col
            while col < n and row[col] == ch:
                col += 1
            w = (col - start) * px
            rects.append(
                f'<rect x="{x0 + start * px}" y="{y0 + row_idx * px}" width="{w}" height="{px}" fill="{palette[ch]}"/>'
            )
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<g shape-rendering="crispEdges"{cls_attr}>' + "".join(rects) + "</g>"


# ---------------------------------------------------------------------------
# Shared Pixel-Art Sprites
# ---------------------------------------------------------------------------
ICON_COMPUTER = (
    [
        "..OOOOOOOOOOOO..",
        ".OLLLLLLLLLLLLO.",
        ".OLBBBBBBBBBBBO.",
        ".OLBCCCCCCCCBBO.",
        ".OLBCWWWWCCCBBO.",
        ".OLBCCCCCCCCBBO.",
        ".OLBBBBBBBBBBBO.",
        ".OLLLLLLLLLLLLO.",
        "..OOOOOOOOOOOO..",
        ".....OSSSSO.....",
        "..OOOOOOOOOOOO..",
        ".OLLLLLLLLGGLLO.",
        ".OSSSSSSSSSSSSO.",
        "..OOOOOOOOOOOO..",
    ],
    {
        "O": "#1E293B",
        "L": "#E2E8F0",
        "B": "#1D4ED8",
        "C": "#38BDF8",
        "W": "#E0F2FE",
        "S": "#94A3B8",
        "G": "#22C55E",
    },
)

ICON_SHIELD = (
    [
        "....OOOOOOOO....",
        "..OOCCCCCCCCOO..",
        ".OCCWWWWWWWWCCO.",
        ".OCWWBBBBBBWWCO.",
        ".OCWBBGGGGGBWCO.",
        ".OCWBGWWGGGBWCO.",
        ".OCWBGWWGGGBWCO.",
        ".OCWBBGGGGGBWCO.",
        "..OCWBBBBBBWCO..",
        "..OCCWBBBBWCCO..",
        "...OCCWWWWCCO...",
        "....OCCCCCCOO...",
        ".....OCCCCO.....",
        "......OOOO......",
    ],
    {
        "O": "#0B2559",
        "C": "#22D3EE",
        "W": "#E0F2FE",
        "B": "#1D4ED8",
        "G": "#4ADE80",
    },
)

ICON_TERMINAL = (
    [
        "OOOOOOOOOOOOOOOO",
        "OBBBBBBBBBBBBBBO",
        "OOOOOOOOOOOOOOOO",
        "ODDDDDDDDDDDDDDO",
        "ODGGDDDDDDDDDDDO",
        "ODDGGDDDDDDDDDDO",
        "ODGGDDWWWWDDDDDO",
        "ODDDDDDDDDDDDDDO",
        "ODDDDDDDDDDDDDDO",
        "ODDDDDDDDDDDDDDO",
        "OOOOOOOOOOOOOOOO",
    ],
    {
        "O": "#0F172A",
        "B": "#2563EB",
        "D": "#111827",
        "G": "#4ADE80",
        "W": "#F8FAFC",
    },
)

ICON_GAMEPAD = (
    [
        "..OOOOOOOOOOOO..",
        ".OSSSSSSSSSSSSO.",
        ".OSSOOSSSSRRSSO.",
        ".OSOOOOSSBYYSBO.",
        ".OSSOOSSSSGGSSO.",
        ".OSSSSSSSSSSSSO.",
        ".OSSOOOOOOOOSSO.",
        ".OSSO......OSSO.",
        "..OO........OO..",
    ],
    {
        "O": "#1E293B",
        "S": "#CBD5E1",
        "R": "#EF4444",
        "B": "#3B82F6",
        "Y": "#FACC15",
        "G": "#22C55E",
    },
)

ICON_RECYCLE = (
    [
        "...OOOOOOOOOO...",
        "..OSSSSSSSSSSO..",
        ".OOOOOOOOOOOOOO.",
        "..OWWWWWWWWWWO..",
        "..OWWGGGGGGWWO..",
        "..OWGWWWWWWGWO..",
        "..OWGGWWWWGGWO..",
        "..OWWGWWWWGWWO..",
        "..OWWGGGGGGWWO..",
        "..OWWWWWWWWWWO..",
        "...OSSSSSSSSO...",
        "...ODDDDDDDDO...",
        "....OOOOOOOO....",
    ],
    {
        "O": "#1E293B",
        "S": "#CBD5E1",
        "W": "#F8FAFC",
        "G": "#16A34A",
        "D": "#94A3B8",
    },
)

ICON_FOLDER = (
    [
        ".OOOOOO.........",
        "OYYYYYYO........",
        "OYYYYYYYOOOOOOO.",
        "OYYYYYYYYYYYYYYO",
        "OLLLLLLLLLLLLLLO",
        "OYYYYYYYYYYYYYYO",
        "OYYYYYYYYYYYYYYO",
        "OYYYYYYYYYYYYYYO",
        "OYYYYYYYYYYYYYYO",
        "ODDDDDDDDDDDDDDO",
        ".OOOOOOOOOOOOOO.",
    ],
    {
        "O": "#854D0E",
        "Y": "#FACC15",
        "L": "#FEF08A",
        "D": "#CA8A04",
    },
)

ICON_MAIL = (
    [
        "OOOOOOOOOOOOOOOO",
        "OWWWWWWWWWWWWWWO",
        "OWOWWWWWWWWWWOWO",
        "OWWOOYYYYYYOOWWO",
        "OWWWOOYYYYOOWWWO",
        "OWWWWOOYYOOWWWWO",
        "OWWWWWOOOOOWWWWO",
        "OWWWOWWWWWOWWWWO",
        "OWWOWWWWWWWOWWWO",
        "OWWWWWWWWWWWWWWO",
        "OOOOOOOOOOOOOOOO",
    ],
    {
        "O": "#1E293B",
        "W": "#F8FAFC",
        "Y": "#FDBA74",
    },
)

ICON_WRENCH = (
    [
        "........OOOO....",
        ".......OLLLLOO..",
        "......OLLOOLLO..",
        ".....OLLO..OO...",
        "....OLLO........",
        "...OLLO.........",
        "..OLLO..........",
        ".OLLO...........",
        ".OLLO...........",
        "..OO............",
    ],
    {"O": "#1E293B", "L": "#E2E8F0"},
)

ICON_SWORD_CROWN = (
    [
        "....OO....OO....",
        "...OYYO..OYYO...",
        "..OYYYYOOYYYYO..",
        ".OYYYYYYYYYYYYO.",
        ".OYRYYBYYBYYRYO.",
        ".OYYYYYYYYYYYYO.",
        "..OLLLLLLLLLLO..",
        "..ODDDDDDDDDDO..",
        "...OOOOOOOOOO...",
    ],
    {
        "O": "#1E293B",
        "Y": "#FACC15",
        "L": "#FEF08A",
        "D": "#CA8A04",
        "R": "#EF4444",
        "B": "#38BDF8",
    },
)

ICON_CROSSHAIR = (
    [
        "......OO......",
        "....OOGGOO....",
        "...OGDDDDGO...",
        "..OGDDGGDDGO..",
        ".OGDDGDDGDDGO.",
        ".OGGGGGGGGGGO.",
        ".OGDDGDDGDDGO.",
        "..OGDDGGDDGO..",
        "...OGDDDDGO...",
        "....OOGGOO....",
        "......OO......",
    ],
    {
        "O": "#052E16",
        "G": "#4ADE80",
        "D": "#14532D",
    },
)

ICON_XP_FLAG = (
    [
        "...RRRR.........",
        ".RRRRRRR........",
        "RRRRRRRR..GGGG..",
        "RRRRRRR..GGGGG..",
        "RRRRRRR.GGGGGG..",
        ".RRRRRR.GGGGGG..",
        "........GGGGGG..",
        ".BBBBBB..GGGGG..",
        "BBBBBBB.........",
        "BBBBBBB.YYYYYY..",
        "BBBBBBB.YYYYYY..",
        ".BBBBBB.YYYYYY..",
        ".......YYYYYYY..",
        ".......YYYYYY...",
    ],
    {
        "R": "#F25022",
        "G": "#7FBA00",
        "B": "#00A4EF",
        "Y": "#FFB900",
    },
)

ICON_GLOBE = (
    [
        "...OOOO....",
        ".OOBBBBOO..",
        "OBBGBBGBBO.",
        "OBGGBBGGGO.",
        "OBBGBBBBBO.",
        "OBBBBGGGBO.",
        "OBBBGGGGBO.",
        "OBBBBGGBBO.",
        ".OOBBBBOO..",
        "...OOOO....",
    ],
    {"O": "#0B2559", "B": "#38BDF8", "G": "#4ADE80"},
)

# Pixel-art homage to Fkalsasx's actual GitHub blue slime avatar (with pink cheeks & twin ears!)
AVATAR_BLUE_SLIME = (
    [
        "...OOO....OOO...",
        "..OCCCO..OCCCO..",
        ".OCWWCCOOCWWCCO.",
        ".OCBBBBBBBBBBCO.",
        "OCBWWWWWWWWWWBCO",
        "OCBWBBBBBBBBWBCO",
        "OCBBKBBBBBBKBBCO",
        "OCBBKKBBBBKKBBCO",
        "OCBBKWBBBBKWBBCO",
        "OCBBBBBBBBBBBBCO",
        "OCBPPBBKKBBPPBCO",
        "OCBPPBBBBBBPPBCO",
        ".OCBBBBBBBBBBCO.",
        "..OCCCCCCCCCCO..",
        "...OOOOOOOOOO...",
    ],
    {
        "O": "#0F172A",
        "C": "#38BDF8",
        "W": "#E0F2FE",
        "B": "#2563EB",
        "K": "#0F172A",
        "P": "#FB7185",
    },
)

MIMO_SLIME = (
    [
        "...OOOOOOOO...",
        ".OOGGGGGGGGOO.",
        "OGGLLLLLLLLGGO",
        "OGLLGGGGGGLLGO",
        "OGOWWGOOWWGGGO",
        "OGOKKGOOKKGGGO",
        "OGGGGGGGGGGGGO",
        "OGGGPGGGGPGGGO",
        "OGGGGPPPPGGGGO",
        ".ODDDDDDDDDDO.",
        "..OOOOOOOOOO..",
    ],
    {
        "O": "#14532D",
        "G": "#4ADE80",
        "L": "#BBF7D0",
        "W": "#FFFFFF",
        "K": "#0F172A",
        "P": "#F472B6",
        "D": "#16A34A",
    },
)

# 5x7 crisp pixel font for FKALSASX.
PIXEL_FONT: dict[str, list[str]] = {
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    ".": ["00", "00", "00", "00", "00", "11", "11"],
}


def render_pixel_word(word: str, x0: int, y0: int, px: int = 8) -> str:
    out: list[str] = []
    cx = x0
    for ch in word:
        glyph = PIXEL_FONT[ch]
        w_cols = len(glyph[0])
        # Shadow layer
        for r, row in enumerate(glyph):
            c = 0
            while c < w_cols:
                if row[c] == "1":
                    start = c
                    while c < w_cols and row[c] == "1":
                        c += 1
                    out.append(
                        f'<rect x="{cx + start * px + 4}" y="{y0 + r * px + 4}" '
                        f'width="{(c - start) * px}" height="{px}" fill="#BFDBFE"/>'
                    )
                else:
                    c += 1
        # Main foreground + top highlight
        for r, row in enumerate(glyph):
            c = 0
            while c < w_cols:
                if row[c] == "1":
                    start = c
                    while c < w_cols and row[c] == "1":
                        c += 1
                    span_w = (c - start) * px
                    out.append(
                        f'<rect x="{cx + start * px}" y="{y0 + r * px}" '
                        f'width="{span_w}" height="{px}" fill="#0B3B9E"/>'
                    )
                    if r == 0:
                        out.append(
                            f'<rect x="{cx + start * px}" y="{y0}" '
                            f'width="{span_w}" height="2" fill="#3B82F6"/>'
                        )
                else:
                    c += 1
        cx += (w_cols + 1) * px
    return '<g shape-rendering="crispEdges">' + "".join(out) + "</g>"


# ---------------------------------------------------------------------------
# Reusable Windows XP Luna Chrome Primitives (only emitting used defs!)
# ---------------------------------------------------------------------------
GRADIENT_TEMPLATES = {
    "title": """  <linearGradient id="{p}_title" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#3B8AFF"/>
    <stop offset="12%" stop-color="#0A5CE8"/>
    <stop offset="55%" stop-color="#0050DF"/>
    <stop offset="88%" stop-color="#0044C6"/>
    <stop offset="100%" stop-color="#003399"/>
  </linearGradient>""",
    "btn_blue": """  <linearGradient id="{p}_btn_blue" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#6EB0FF"/>
    <stop offset="50%" stop-color="#1E6BF2"/>
    <stop offset="100%" stop-color="#0B44B8"/>
  </linearGradient>""",
    "btn_red": """  <linearGradient id="{p}_btn_red" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#FF9B85"/>
    <stop offset="48%" stop-color="#E54328"/>
    <stop offset="100%" stop-color="#B01D0B"/>
  </linearGradient>""",
    "start": """  <linearGradient id="{p}_start" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#6DD060"/>
    <stop offset="15%" stop-color="#3FB035"/>
    <stop offset="55%" stop-color="#2F9E26"/>
    <stop offset="92%" stop-color="#22801B"/>
    <stop offset="100%" stop-color="#196414"/>
  </linearGradient>""",
    "taskbar": """  <linearGradient id="{p}_taskbar" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#4A95F8"/>
    <stop offset="14%" stop-color="#2462DC"/>
    <stop offset="85%" stop-color="#1F56C7"/>
    <stop offset="100%" stop-color="#153E99"/>
  </linearGradient>""",
    "tray": """  <linearGradient id="{p}_tray" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#29AEF5"/>
    <stop offset="18%" stop-color="#138FE4"/>
    <stop offset="88%" stop-color="#0D7CD0"/>
    <stop offset="100%" stop-color="#0A64AD"/>
  </linearGradient>""",
    "xpbtn": """  <linearGradient id="{p}_xpbtn" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#FFFFFF"/>
    <stop offset="55%" stop-color="#F2F0E8"/>
    <stop offset="100%" stop-color="#D9D5C5"/>
  </linearGradient>""",
    "sidebar": """  <linearGradient id="{p}_sidebar" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#7AA1E6"/>
    <stop offset="100%" stop-color="#6375D6"/>
  </linearGradient>""",
}


def xp_defs(prefix: str, keys: list[str], extra: str = "") -> str:
    blocks = [GRADIENT_TEMPLATES[k].format(p=prefix) for k in keys]
    if extra:
        blocks.append(extra)
    return "<defs>\n" + "\n".join(blocks) + "\n</defs>"


def xp_window_frame(
    x: int,
    y: int,
    w: int,
    h: int,
    prefix: str,
    title: str,
    icon_tuple: tuple[list[str], dict[str, str]],
    body_fill: str = "#ECE9D8",
    right_badge: str = "",
) -> str:
    # Authentic XP Luna rounded-pixel titlebar window + crisp shadow
    bx_min = x + w - 74
    bx_max = x + w - 50
    bx_cls = x + w - 26
    by = y + 5

    # Close X crisp pixels
    close_x_rects = []
    for i in range(8):
        close_x_rects.append(f'<rect x="{bx_cls + 5 + i}" y="{by + 5 + i}" width="2" height="2" fill="#FFFFFF"/>')
        close_x_rects.append(f'<rect x="{bx_cls + 12 - i}" y="{by + 5 + i}" width="2" height="2" fill="#FFFFFF"/>')

    icon_svg = render_sprite(icon_tuple[0], icon_tuple[1], x + 10, y + 7, px=1)
    title_esc = escape(title)

    badge_svg = ""
    if right_badge:
        bw = len(right_badge) * 7 + 16
        bx = bx_min - bw - 10
        badge_svg = (
            f'<g shape-rendering="crispEdges">'
            f'<rect x="{bx}" y="{y + 7}" width="{bw}" height="16" fill="#002D8A"/>'
            f'<rect x="{bx + 1}" y="{y + 8}" width="{bw - 2}" height="14" fill="#1745A3"/>'
            f'</g>'
            f'<text x="{bx + bw // 2}" y="{y + 19}" text-anchor="middle" fill="#BAE6FD" '
            f'font-family="Consolas,\'Courier New\',monospace" font-size="10" font-weight="700">{escape(right_badge)}</text>'
        )

    return f"""<g shape-rendering="crispEdges">
  <rect x="{x + 4}" y="{y + 6}" width="{w}" height="{h - 2}" fill="#00143D" fill-opacity="0.34"/>
  <rect x="{x + 4}" y="{y}" width="{w - 8}" height="{h}" fill="#0044C6"/>
  <rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="{h - 2}" fill="#0044C6"/>
  <rect x="{x}" y="{y + 4}" width="{w}" height="{h - 4}" fill="#0044C6"/>
  <rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="{h - 3}" fill="#0A5CE8"/>
  <rect x="{x + 4}" y="{y + 1}" width="{w - 8}" height="2" fill="#82C0FF"/>
  <rect x="{x + 4}" y="{y + 2}" width="{w - 8}" height="2" fill="url(#{prefix}_title)"/>
  <rect x="{x + 2}" y="{y + 4}" width="{w - 4}" height="26" fill="url(#{prefix}_title)"/>
  <rect x="{x + 3}" y="{y + 30}" width="{w - 6}" height="{h - 33}" fill="{body_fill}"/>
  <rect x="{x + 3}" y="{y + 30}" width="{w - 6}" height="1" fill="#002D8A"/>
  <rect x="{bx_min}" y="{by}" width="20" height="20" fill="#FFFFFF"/>
  <rect x="{bx_min + 1}" y="{by + 1}" width="18" height="18" fill="url(#{prefix}_btn_blue)"/>
  <rect x="{bx_min + 5}" y="{by + 13}" width="8" height="3" fill="#FFFFFF"/>
  <rect x="{bx_max}" y="{by}" width="20" height="20" fill="#FFFFFF"/>
  <rect x="{bx_max + 1}" y="{by + 1}" width="18" height="18" fill="url(#{prefix}_btn_blue)"/>
  <rect x="{bx_max + 4}" y="{by + 4}" width="12" height="3" fill="#FFFFFF"/>
  <rect x="{bx_max + 4}" y="{by + 7}" width="2" height="8" fill="#FFFFFF"/>
  <rect x="{bx_max + 14}" y="{by + 7}" width="2" height="8" fill="#FFFFFF"/>
  <rect x="{bx_max + 4}" y="{by + 14}" width="12" height="2" fill="#FFFFFF"/>
  <rect x="{bx_cls}" y="{by}" width="20" height="20" fill="#FFFFFF"/>
  <rect x="{bx_cls + 1}" y="{by + 1}" width="18" height="18" fill="url(#{prefix}_btn_red)"/>
  {''.join(close_x_rects)}
</g>
{icon_svg}
<text x="{x + 31}" y="{y + 21}" fill="#001F6B" font-family="Tahoma,Verdana,sans-serif" font-size="13" font-weight="700">{title_esc}</text>
<text x="{x + 30}" y="{y + 20}" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="13" font-weight="700">{title_esc}</text>
{badge_svg}"""


def xp_pill(x: int, y: int, label: str, accent: str) -> tuple[str, int]:
    w = max(56, len(label) * 7 + 22)
    svg = (
        f'<g shape-rendering="crispEdges">'
        f'<rect x="{x}" y="{y}" width="{w}" height="22" fill="#7F9DB9"/>'
        f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="20" fill="#FFFFFF"/>'
        f'<rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="18" fill="#F4F2E8"/>'
        f'<rect x="{x + 2}" y="{y + 2}" width="4" height="18" fill="{accent}"/>'
        f'</g>'
        f'<text x="{x + 11}" y="{y + 15}" fill="#1E293B" font-family="Consolas,\'Courier New\',monospace" '
        f'font-size="11" font-weight="700">{escape(label)}</text>'
    )
    return svg, w + 8


def xp_cta_button(x: int, y: int, w: int, h: int, prefix: str, label: str) -> str:
    return (
        f'<g shape-rendering="crispEdges">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#003C74"/>'
        f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" fill="url(#{prefix}_xpbtn)"/>'
        f'<rect x="{x + 1}" y="{y + 1}" width="{w - 2}" height="2" fill="#FFFFFF"/>'
        f'<rect x="{x + 1}" y="{y + h - 3}" width="{w - 2}" height="2" fill="#C4BFA8"/>'
        f'<rect x="{x + 3}" y="{y + 3}" width="{w - 6}" height="1" fill="#FACC15" fill-opacity="0.55"/>'
        f'</g>'
        f'<text x="{x + w // 2}" y="{y + h // 2 + 4}" text-anchor="middle" fill="#0B2559" '
        f'font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">{escape(label)}</text>'
    )


def desktop_icon_label(cx: int, y: int, label: str) -> str:
    esc = escape(label)
    # 4-way crisp outline + deep XP drop shadow for razor-sharp readability over sky/horizon/grass
    return (
        f'<text x="{cx + 1}" y="{y + 1}" text-anchor="middle" fill="#07193D" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">{esc}</text>'
        f'<text x="{cx - 1}" y="{y + 1}" text-anchor="middle" fill="#07193D" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">{esc}</text>'
        f'<text x="{cx + 1}" y="{y - 1}" text-anchor="middle" fill="#07193D" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">{esc}</text>'
        f'<text x="{cx}" y="{y + 2}" text-anchor="middle" fill="#07193D" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">{esc}</text>'
        f'<text x="{cx}" y="{y}" text-anchor="middle" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">{esc}</text>'
    )


# ---------------------------------------------------------------------------
# 1. HERO SVG (1200x520) — Windows XP Bliss Desktop + Welcome.exe
# ---------------------------------------------------------------------------
def build_hero(stats: dict) -> str:
    # Dithered pixel Bliss sky + rolling hills (clean RLE columns)
    sky_bands = ["#1E6CE5", "#297BEF", "#388CF6", "#4D9EFA", "#67B2FD", "#86C6FE", "#A7DBFF", "#C8EBFF"]
    dither_defs = "".join(
        f'<pattern id="dith_{i}" width="16" height="4" patternUnits="userSpaceOnUse">'
        f'<rect x="0" y="0" width="8" height="4" fill="{sky_bands[i + 1]}"/></pattern>'
        for i in range(len(sky_bands) - 1)
    )
    extra_defs = (
        f"  {dither_defs}\n"
        '  <pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">'
        '<rect width="4" height="2" fill="#000000" fill-opacity="0.16"/></pattern>\n'
        '  <linearGradient id="avatar_frame" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#E0F2FE"/><stop offset="100%" stop-color="#93C5FD"/></linearGradient>'
    )

    sky_rects = []
    for i, col in enumerate(sky_bands):
        y = i * 44
        sky_rects.append(f'<rect x="0" y="{y}" width="1200" height="44" fill="{col}"/>')
        if i < len(sky_bands) - 1:
            sky_rects.append(f'<rect x="0" y="{y + 40}" width="1200" height="4" fill="url(#dith_{i})"/>')

    # Rolling pixel Bliss hills (24px steps for cleaner lightweight SVG!)
    hills = []
    for i in range(50):
        x = i * 24
        t = x / 1200.0
        back_y = int(round((280 - 16 * math.sin(t * math.pi * 1.45) + 42 * t) / 4) * 4)
        front_y = int(round((376 - 58 * math.sin(t * math.pi * 1.15 - 0.55) - 24 * t) / 4) * 4)
        hills.append(f'<rect x="{x}" y="{back_y}" width="24" height="{484 - back_y}" fill="#59B82E"/>')
        hills.append(f'<rect x="{x}" y="{back_y}" width="24" height="4" fill="#8AE052"/>')
        hills.append(f'<rect x="{x}" y="{front_y}" width="24" height="{484 - front_y}" fill="#3B9B1E"/>')
        hills.append(f'<rect x="{x}" y="{front_y}" width="24" height="6" fill="#68CC37"/>')
        if i % 3 == 0:
            hills.append(f'<rect x="{x + 6}" y="{front_y + 18}" width="4" height="4" fill="#2D7E14"/>')
        if i % 4 == 1:
            hills.append(f'<rect x="{x + 10}" y="{front_y + 26}" width="4" height="4" fill="#FEF08A"/>')
        if i % 5 == 2:
            hills.append(f'<rect x="{x + 14}" y="{front_y + 34}" width="4" height="4" fill="#FFFFFF"/>')

    def cloud(x: int, y: int, s: int, cls: str) -> str:
        rows = [
            (6, 0, 6, "#FFFFFF"),
            (4, 1, 10, "#FFFFFF"),
            (2, 2, 14, "#FFFFFF"),
            (1, 3, 18, "#FFFFFF"),
            (0, 4, 20, "#FFFFFF"),
            (0, 5, 20, "#FFFFFF"),
            (1, 6, 18, "#DBEAFE"),
            (3, 7, 14, "#DBEAFE"),
        ]
        body = "".join(
            f'<rect x="{x + rx * s}" y="{y + ry * s}" width="{rw * s}" height="{s}" fill="{c}"/>'
            for rx, ry, rw, c in rows
        )
        return f'<g shape-rendering="crispEdges" class="{cls}">{body}</g>'

    # Desktop icons (left column)
    desktop_icons = (
        render_sprite(ICON_COMPUTER[0], ICON_COMPUTER[1], 36, 30, 2)
        + desktop_icon_label(52, 74, "My Computer")
        + render_sprite(ICON_SHIELD[0], ICON_SHIELD[1], 36, 118, 2)
        + desktop_icon_label(52, 162, "AegisCore")
        + render_sprite(ICON_TERMINAL[0], ICON_TERMINAL[1], 36, 208, 2)
        + desktop_icon_label(52, 248, "Traceglass")
        + render_sprite(ICON_GAMEPAD[0], ICON_GAMEPAD[1], 36, 296, 2)
        + desktop_icon_label(52, 334, "Games")
        + render_sprite(ICON_RECYCLE[0], ICON_RECYCLE[1], 36, 382, 2)
        + desktop_icon_label(52, 426, "Recycle Bin")
    )

    # Main Welcome.exe window (x=142, y=28, w=1024, h=430)
    win = xp_window_frame(
        142,
        28,
        1024,
        430,
        "hero",
        "Fkalsasx — C:\\Users\\Fkalsasx\\Welcome.exe",
        ICON_COMPUTER,
        body_fill="#FFFFFF",
    )

    # Menu bar + Address bar
    toolbar = f"""<g shape-rendering="crispEdges">
  <rect x="145" y="58" width="1018" height="24" fill="#ECE9D8"/>
  <rect x="145" y="81" width="1018" height="1" fill="#ACA899"/>
  <rect x="145" y="82" width="1018" height="1" fill="#FFFFFF"/>
  <rect x="145" y="83" width="1018" height="28" fill="#ECE9D8"/>
  <rect x="145" y="110" width="1018" height="1" fill="#ACA899"/>
  <rect x="218" y="87" width="870" height="20" fill="#7F9DB9"/>
  <rect x="219" y="88" width="868" height="18" fill="#FFFFFF"/>
  <rect x="1094" y="87" width="60" height="20" fill="#22801B"/>
  <rect x="1095" y="88" width="58" height="18" fill="url(#hero_start)"/>
</g>
<text x="156" y="74" fill="#1F2937" font-family="Tahoma,Verdana,sans-serif" font-size="11.5">File    Edit    View    Favorites    Tools    Help</text>
<text x="156" y="101" fill="#4B5563" font-family="Tahoma,Verdana,sans-serif" font-size="11">Address</text>
{render_sprite(ICON_FOLDER[0], ICON_FOLDER[1], 224, 91, 1)}
<text x="244" y="101" fill="#111827" font-family="Consolas,'Courier New',monospace" font-size="11.5">C:\\Users\\Fkalsasx\\Desktop\\Portfolio</text>
<text x="1124" y="101" text-anchor="middle" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">Go ►</text>"""

    # Explorer blue sidebar (aligned to actual shipped work!)
    sidebar = """<g shape-rendering="crispEdges">
  <rect x="145" y="111" width="224" height="344" fill="url(#hero_sidebar)"/>
  <rect x="157" y="125" width="200" height="24" fill="#215DC6"/>
  <rect x="157" y="149" width="200" height="126" fill="#D6DFF7"/>
  <rect x="157" y="149" width="200" height="1" fill="#FFFFFF"/>
  <rect x="157" y="289" width="200" height="24" fill="#215DC6"/>
  <rect x="157" y="313" width="200" height="128" fill="#D6DFF7"/>
  <rect x="157" y="313" width="200" height="1" fill="#FFFFFF"/>
</g>
<text x="167" y="141" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">Developer Profile</text>
<text x="167" y="170" fill="#1E3A8A" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">▸ Independent Dev</text>
<text x="167" y="192" fill="#1E3A8A" font-family="Tahoma,Verdana,sans-serif" font-size="11">▸ Windows &amp; Security</text>
<text x="167" y="214" fill="#1E3A8A" font-family="Tahoma,Verdana,sans-serif" font-size="11">▸ DevTools &amp; Network</text>
<text x="167" y="236" fill="#1E3A8A" font-family="Tahoma,Verdana,sans-serif" font-size="11">▸ Pixel-Art &amp; Web Games</text>
<text x="167" y="260" fill="#15803D" font-family="Consolas,'Courier New',monospace" font-size="11" font-weight="700">● STATUS: ONLINE</text>

<text x="167" y="305" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">Details</text>
<text x="167" y="334" fill="#0F172A" font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">Fkalsasx</text>
<text x="167" y="354" fill="#334155" font-family="Tahoma,Verdana,sans-serif" font-size="11">Location: Türkiye</text>
<text x="167" y="374" fill="#334155" font-family="Tahoma,Verdana,sans-serif" font-size="11">Core: C# · Python · JS</text>
<text x="167" y="394" fill="#334155" font-family="Tahoma,Verdana,sans-serif" font-size="11">Native: C++ · Rust · WASM</text>
<text x="167" y="420" fill="#1D4ED8" font-family="Consolas,'Courier New',monospace" font-size="10.5" font-weight="700">ZERO BLOAT -&gt; SHIPPED</text>"""

    # Iconic Windows XP User Account Tile featuring Fkalsasx's blue slime avatar!
    user_tile = f"""<g shape-rendering="crispEdges">
  <rect x="984" y="129" width="154" height="122" fill="#ACA899"/>
  <rect x="985" y="130" width="152" height="120" fill="#F7F5EC"/>
  <rect x="986" y="131" width="150" height="20" fill="#215DC6"/>
  <!-- Authentic XP Glossy User Picture Frame -->
  <rect x="1024" y="156" width="74" height="68" fill="#0B3B9E"/>
  <rect x="1025" y="157" width="72" height="66" fill="#FFFFFF"/>
  <rect x="1028" y="160" width="66" height="60" fill="url(#avatar_frame)"/>
  <!-- Pixel grass ground inside avatar frame -->
  <rect x="1028" y="206" width="66" height="14" fill="#4ADE80"/>
  <rect x="1028" y="212" width="66" height="8" fill="#15803D"/>
</g>
<text x="1061" y="145" text-anchor="middle" fill="#FFFFFF" font-family="Consolas,'Courier New',monospace" font-size="10.5" font-weight="700">USER: FKALSASX</text>
{render_sprite(AVATAR_BLUE_SLIME[0], AVATAR_BLUE_SLIME[1], 1037, 165, 3, cls="floaty")}
<text x="1061" y="241" text-anchor="middle" fill="#15803D" font-family="Consolas,'Courier New',monospace" font-size="10" font-weight="700">CRAFT · CODE · PLAY</text>"""

    # CMD window inside Welcome.exe
    cmd_box = f"""<g shape-rendering="crispEdges">
  <rect x="395" y="259" width="743" height="146" fill="#003C74"/>
  <rect x="397" y="261" width="739" height="22" fill="url(#hero_title)"/>
  <rect x="397" y="283" width="739" height="120" fill="#0C111B"/>
  <rect x="397" y="283" width="739" height="120" fill="url(#scanlines)"/>
</g>
<text x="405" y="276" fill="#FFFFFF" font-family="Consolas,'Courier New',monospace" font-size="11" font-weight="700">C:\\WINDOWS\\system32\\cmd.exe</text>
<text x="411" y="307" fill="#93C5FD" font-family="Consolas,'Courier New',monospace" font-size="12.5">Microsoft Windows XP [Version 5.1.2600 — Fkalsasx Edition]</text>
<text x="411" y="331" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="12.5">C:\\Users\\Fkalsasx&gt; <tspan fill="#F8FAFC">whoami --mission</tspan></text>
<text x="411" y="355" fill="#E2E8F0" font-family="Consolas,'Courier New',monospace" font-size="12.5">&gt; Building <tspan fill="#38BDF8" font-weight="700">Windows security engines</tspan>, <tspan fill="#FACC15" font-weight="700">local-first devtools</tspan> &amp; <tspan fill="#4ADE80" font-weight="700">pixel games</tspan>.</text>
<text x="411" y="381" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="12.5">C:\\Users\\Fkalsasx&gt; <tspan fill="#94A3B8">dir /flagship  [AegisCore | Traceglass | CrashGuard | Bloombop]</tspan></text>
<rect x="980" y="369" width="9" height="14" fill="#4ADE80" class="blink" shape-rendering="crispEdges"/>"""

    # Bottom XP Status & Live Telemetry Strip (fixes empty white bottom strip!)
    repos_cnt = stats["public_repos"]
    rel_cnt = stats["shipped_releases"]
    stars_cnt = stats["total_stars"]
    status_strip = f"""<g shape-rendering="crispEdges">
  <!-- Animated XP Progress Bar (Left) -->
  <rect x="395" y="418" width="332" height="24" fill="#7F9DB9"/>
  <rect x="396" y="419" width="330" height="22" fill="#FFFFFF"/>
  <rect x="397" y="420" width="328" height="20" fill="#F1EFE2"/>
  <!-- Live Inset Telemetry Cells (Right) -->
  <rect x="739" y="418" width="128" height="24" fill="#ACA899"/>
  <rect x="740" y="419" width="126" height="22" fill="#F7F5EC"/>
  <rect x="740" y="419" width="4" height="22" fill="#0A5CE8"/>

  <rect x="875" y="418" width="136" height="24" fill="#ACA899"/>
  <rect x="876" y="419" width="134" height="22" fill="#F7F5EC"/>
  <rect x="876" y="419" width="4" height="22" fill="#16A34A"/>

  <rect x="1019" y="418" width="119" height="24" fill="#ACA899"/>
  <rect x="1020" y="419" width="117" height="22" fill="#F7F5EC"/>
  <rect x="1020" y="419" width="4" height="22" fill="#EA580C"/>
</g>
<clipPath id="progClip"><rect x="399" y="423" width="324" height="14"/></clipPath>
<g clip-path="url(#progClip)" shape-rendering="crispEdges">
  <g class="xpbar">
    <rect x="395" y="423" width="14" height="14" fill="#2EE03B"/><rect x="395" y="423" width="14" height="4" fill="#8BFF8F"/>
    <rect x="413" y="423" width="14" height="14" fill="#2EE03B"/><rect x="413" y="423" width="14" height="4" fill="#8BFF8F"/>
    <rect x="431" y="423" width="14" height="14" fill="#2EE03B"/><rect x="431" y="423" width="14" height="4" fill="#8BFF8F"/>
    <rect x="449" y="423" width="14" height="14" fill="#2EE03B"/><rect x="449" y="423" width="14" height="4" fill="#8BFF8F"/>
  </g>
</g>
<text x="805" y="434" text-anchor="middle" fill="#0B2559" font-family="Consolas,'Courier New',monospace" font-size="11" font-weight="700">REPOS: {repos_cnt} PUB</text>
<text x="945" y="434" text-anchor="middle" fill="#14532D" font-family="Consolas,'Courier New',monospace" font-size="11" font-weight="700">RELEASES: {rel_cnt} LIVE</text>
<text x="1080" y="434" text-anchor="middle" fill="#9A3412" font-family="Consolas,'Courier New',monospace" font-size="11" font-weight="700">STARS: {stars_cnt} ★</text>"""

    # Bottom XP Taskbar
    taskbar = f"""<g shape-rendering="crispEdges">
  <rect x="0" y="480" width="1200" height="40" fill="url(#hero_taskbar)"/>
  <rect x="0" y="480" width="1200" height="2" fill="#68B0FF"/>
  <rect x="0" y="480" width="116" height="40" fill="url(#hero_start)"/>
  <rect x="116" y="482" width="4" height="36" fill="url(#hero_start)"/>
  <rect x="120" y="486" width="4" height="28" fill="url(#hero_start)"/>
  <rect x="124" y="492" width="2" height="16" fill="url(#hero_start)"/>
  <rect x="0" y="480" width="116" height="2" fill="#9AF08F"/>
  <rect x="116" y="482" width="4" height="2" fill="#9AF08F"/>
  <rect x="124" y="492" width="2" height="16" fill="#175B12" fill-opacity="0.55"/>

  <rect x="134" y="486" width="184" height="28" fill="#18439E"/>
  <rect x="135" y="487" width="182" height="26" fill="#1C52BE"/>
  <rect x="135" y="487" width="182" height="2" fill="#4B88F5"/>

  <rect x="326" y="486" width="166" height="28" fill="#1D50B8"/>
  <rect x="327" y="487" width="164" height="26" fill="#3B7DF0"/>
  <rect x="327" y="487" width="164" height="2" fill="#77B3FF"/>

  <rect x="500" y="486" width="154" height="28" fill="#1D50B8"/>
  <rect x="501" y="487" width="152" height="26" fill="#3B7DF0"/>
  <rect x="501" y="487" width="152" height="2" fill="#77B3FF"/>

  <rect x="1032" y="480" width="168" height="40" fill="url(#hero_tray)"/>
  <rect x="1032" y="480" width="2" height="40" fill="#0D5AA6"/>
  <rect x="1034" y="480" width="166" height="2" fill="#63CCF9"/>
</g>
{render_sprite(ICON_XP_FLAG[0], ICON_XP_FLAG[1], 14, 487, 2)}
<text x="50" y="506" fill="#0F470B" font-family="Tahoma,Verdana,sans-serif" font-size="18" font-weight="700" font-style="italic">start</text>
<text x="49" y="505" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="18" font-weight="700" font-style="italic">start</text>
{render_sprite(ICON_COMPUTER[0], ICON_COMPUTER[1], 143, 493, 1)}
<text x="164" y="504" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">Fkalsasx Portfolio</text>
{render_sprite(ICON_SHIELD[0], ICON_SHIELD[1], 335, 493, 1)}
<text x="356" y="504" fill="#E0F2FE" font-family="Tahoma,Verdana,sans-serif" font-size="11.5">AegisCore.exe</text>
{render_sprite(ICON_TERMINAL[0], ICON_TERMINAL[1], 508, 495, 1)}
<text x="530" y="504" fill="#E0F2FE" font-family="Tahoma,Verdana,sans-serif" font-size="11.5">cmd.exe</text>
{render_sprite(ICON_SHIELD[0], ICON_SHIELD[1], 1049, 493, 1, cls="pulse")}
{render_sprite(ICON_GLOBE[0], ICON_GLOBE[1], 1074, 495, 1)}
<text x="1144" y="505" text-anchor="middle" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="12" font-weight="700">XP • TR</text>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="520" viewBox="0 0 1200 520" role="img" aria-labelledby="t d">
<title id="t">Fkalsasx — Windows XP Pixel Desktop</title>
<desc id="d">Pixel-art Windows XP Luna desktop welcoming visitors to Fkalsasx's GitHub profile: Windows security software, local-first developer tools, and pixel games.</desc>
{xp_defs("hero", ["title", "btn_blue", "btn_red", "start", "taskbar", "tray", "sidebar"], extra_defs)}
<style>
  .cloud1{{animation:c1 26s linear infinite}}
  .cloud2{{animation:c2 34s linear infinite}}
  .cloud3{{animation:c3 22s linear infinite}}
  .blink{{animation:blink 1.05s steps(1) infinite}}
  .xpbar{{animation:xpbar 3.6s linear infinite}}
  .floaty{{animation:floaty 3.0s steps(2) infinite}}
  .pulse{{animation:pulse 2.2s steps(2) infinite}}
  @keyframes c1{{0%{{transform:translateX(0)}}50%{{transform:translateX(36px)}}100%{{transform:translateX(0)}}}}
  @keyframes c2{{0%{{transform:translateX(0)}}50%{{transform:translateX(-42px)}}100%{{transform:translateX(0)}}}}
  @keyframes c3{{0%{{transform:translateX(0)}}50%{{transform:translateX(28px)}}100%{{transform:translateX(0)}}}}
  @keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
  @keyframes xpbar{{0%{{transform:translateX(-90px)}}100%{{transform:translateX(340px)}}}}
  @keyframes floaty{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-3px)}}}}
  @keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:0.45}}}}
  @media(prefers-reduced-motion:reduce){{.cloud1,.cloud2,.cloud3,.blink,.xpbar,.floaty,.pulse{{animation:none}}}}
</style>
<g shape-rendering="crispEdges">
  <rect x="0" y="0" width="1200" height="520" fill="#1E6CE5"/>
  {''.join(sky_rects)}
</g>
{cloud(130, 36, 4, "cloud1")}
{cloud(560, 20, 5, "cloud2")}
{cloud(980, 54, 4, "cloud3")}
<g shape-rendering="crispEdges">{''.join(hills)}</g>
{desktop_icons}
{win}
{toolbar}
{sidebar}
{render_pixel_word("FKALSASX.", 395, 134, 8)}
<text x="395" y="217" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="21" font-weight="700">Thoughtful software. Distinctive experiences.</text>
<text x="395" y="241" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13.5">Independent developer in Türkiye — crafting Windows security engines, devtools &amp; pixel games.</text>
{user_tile}
{cmd_box}
{status_strip}
{taskbar}
<rect x="0.5" y="0.5" width="1199" height="519" fill="none" stroke="#002D8A" stroke-width="1"/>
</svg>
"""


# ---------------------------------------------------------------------------
# 2. QUICK-LAUNCH XP BUTTONS (4 x 300x52 -> width="25%" each = 100% flush!)
# ---------------------------------------------------------------------------
def build_xp_action_button(
    prefix: str,
    title: str,
    kicker: str,
    subtitle: str,
    icon_tuple: tuple[list[str], dict[str, str]],
    colors: tuple[str, str, str, str, str],
    pad_left: int,
    pad_right: int,
) -> str:
    # colors = (border, top_hi, grad_top, grad_bot, kicker_color)
    border, top_hi, g_top, g_bot, k_col = colors
    x = pad_left
    w = 300 - pad_left - pad_right
    h = 44
    y = 4

    icon_h = len(icon_tuple[0]) * 2
    icon_w = len(icon_tuple[0][0]) * 2
    ix = x + 14 + (32 - icon_w) // 2
    iy = y + (h - icon_h) // 2

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="300" height="52" viewBox="0 0 300 52" role="img" aria-labelledby="t">
<title id="t">{escape(title)}</title>
<defs>
  <linearGradient id="{prefix}_bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{g_top}"/>
    <stop offset="100%" stop-color="{g_bot}"/>
  </linearGradient>
</defs>
<g shape-rendering="crispEdges">
  <rect x="{x + 2}" y="{y + 3}" width="{w}" height="{h}" fill="#00143D" fill-opacity="0.32"/>
  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{border}"/>
  <rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="{h - 4}" fill="url(#{prefix}_bg)"/>
  <rect x="{x + 2}" y="{y + 2}" width="{w - 4}" height="2" fill="{top_hi}"/>
  <rect x="{x + 2}" y="{y + h - 3}" width="{w - 4}" height="1" fill="#000000" fill-opacity="0.25"/>
  <!-- Left icon well -->
  <rect x="{x + 10}" y="{y + 7}" width="38" height="30" fill="#000000" fill-opacity="0.22"/>
  <rect x="{x + 11}" y="{y + 8}" width="36" height="28" fill="#FFFFFF" fill-opacity="0.12"/>
</g>
{render_sprite(icon_tuple[0], icon_tuple[1], ix, iy, 2)}
<text x="{x + 58}" y="{y + 18}" fill="{k_col}" font-family="Consolas,'Courier New',monospace" font-size="10.5" font-weight="700">{escape(kicker)}</text>
<text x="{x + 58}" y="{y + 35}" fill="#000000" fill-opacity="0.45" font-family="Tahoma,Verdana,sans-serif" font-size="13.5" font-weight="700">{escape(subtitle)}</text>
<text x="{x + 57}" y="{y + 34}" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="13.5" font-weight="700">{escape(subtitle)}</text>
</svg>
"""


# ---------------------------------------------------------------------------
# 3. FLAGSHIP #1: AEGISCORE (1200x268)
# ---------------------------------------------------------------------------
def build_aegiscore(stats: dict) -> str:
    ver = stats["aegiscore_version"]
    win = xp_window_frame(
        4,
        4,
        1188,
        256,
        "ac",
        f"AegisCore.exe — Windows Security Center [SuperLX 1.0 & AEGIS-VORTEX]",
        ICON_SHIELD,
        right_badge=f"RELEASE {ver}",
    )
    pills_data = [
        ("C# .NET 8", "#0A5CE8"),
        ("Python 3.10", "#16A34A"),
        ("Node.js", "#22C55E"),
        ("C++ / Rust", "#EA580C"),
        ("Win32 API", "#0284C7"),
        ("Setup.exe", "#DC2626"),
    ]
    px = 424
    pills_svg = []
    for label, acc in pills_data:
        s, adv = xp_pill(px, 184, label, acc)
        pills_svg.append(s)
        px += adv

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="268" viewBox="0 0 1200 268" role="img" aria-labelledby="t d">
<title id="t">AegisCore Endpoint Security ({escape(ver)})</title>
<desc id="d">Zero-dependency polyglot Windows endpoint security suite with C# .NET 8 native scanner, Python SuperLX/VORTEX daemon, C++/Rust modules, and standalone .exe installer.</desc>
{xp_defs("ac", ["title", "btn_blue", "btn_red", "xpbtn"])}
<style>
  .shieldPulse{{animation:sp 2.4s steps(2) infinite}}
  .scanSweep{{animation:sw 3.2s linear infinite}}
  @keyframes sp{{0%,100%{{opacity:1}}50%{{opacity:0.78}}}}
  @keyframes sw{{0%{{transform:translateX(-60px)}}100%{{transform:translateX(300px)}}}}
  @media(prefers-reduced-motion:reduce){{.shieldPulse,.scanSweep{{animation:none}}}}
</style>
{win}
<g shape-rendering="crispEdges">
  <rect x="24" y="48" width="376" height="196" fill="#7F9DB9"/>
  <rect x="25" y="49" width="374" height="194" fill="#0F172A"/>
  <rect x="26" y="50" width="372" height="24" fill="#1E3A8A"/>
  <rect x="40" y="88" width="116" height="104" fill="#162238"/>
  <rect x="41" y="89" width="114" height="102" fill="#0B1324"/>
  <rect x="40" y="204" width="344" height="18" fill="#1E293B"/>
  <rect x="42" y="206" width="286" height="14" fill="#22C55E"/>
  <rect x="42" y="206" width="286" height="4" fill="#86EFAC"/>
</g>
<clipPath id="acScanClip"><rect x="42" y="206" width="286" height="14"/></clipPath>
<g clip-path="url(#acScanClip)" shape-rendering="crispEdges">
  <rect x="42" y="206" width="44" height="14" fill="#FFFFFF" fill-opacity="0.35" class="scanSweep"/>
</g>
<text x="36" y="66" fill="#E0F2FE" font-family="Consolas,'Courier New',monospace" font-size="11.5" font-weight="700">SHIELD MONITOR // {escape(ver)}</text>
{render_sprite(ICON_SHIELD[0], ICON_SHIELD[1], 66, 112, 4, cls="shieldPulse")}
<text x="172" y="110" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="12" font-weight="700">● REAL-TIME: ACTIVE</text>
<text x="172" y="134" fill="#38BDF8" font-family="Consolas,'Courier New',monospace" font-size="11.5">SUPERLX : 19/19 PASS</text>
<text x="172" y="156" fill="#E2E8F0" font-family="Consolas,'Courier New',monospace" font-size="11.5">VORTEX  : 6+1 LAYERS</text>
<text x="172" y="178" fill="#FACC15" font-family="Consolas,'Courier New',monospace" font-size="11.5">MEMORY  : ~90 MB CORE</text>
<text x="336" y="217" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="11" font-weight="700">100%</text>

<text x="424" y="68" fill="#0A5CE8" font-family="Consolas,'Courier New',monospace" font-size="11.5" font-weight="700">FEATURED RELEASE · FLAGSHIP WINDOWS SECURITY</text>
<text x="424" y="104" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="28" font-weight="700">AegisCore Endpoint Security</text>
<text x="424" y="134" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="14">Zero-dependency polyglot endpoint protection for Windows 10/11.</text>
<text x="424" y="156" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13">C# .NET 8 scanner + SuperLX/VORTEX daemon, kernel TCP/UDP-PID firewall &amp; AES-256 vault.</text>
{''.join(pills_svg)}
{xp_cta_button(1010, 208, 162, 30, "ac", "Explore AegisCore →")}
</svg>
"""


# ---------------------------------------------------------------------------
# 4. FLAGSHIP #2: TRACEGLASS (1200x252)
# ---------------------------------------------------------------------------
def build_traceglass(stats: dict) -> str:
    ver = stats["traceglass_version"]
    win = xp_window_frame(
        4,
        4,
        1188,
        240,
        "tg",
        "traceglass.exe — Local HAR Network Workbench",
        ICON_TERMINAL,
        right_badge=f"{ver} · MIT",
    )
    rows = [
        ("GET  /index.html", "200", 246, 44, "#22C55E", "#F8FAFC"),
        ("GET  /app.bundle", "200", 264, 92, "#3B82F6", "#EEF4FF"),
        ("POST /api/session", "201", 298, 76, "#0EA5E9", "#F8FAFC"),
        ("GET  /api/diff", "200", 328, 62, "#F59E0B", "#EEF4FF"),
        ("GET  /export.har", "200", 348, 42, "#8B5CF6", "#F8FAFC"),
    ]
    wf_svg = []
    for idx, (req, code, bx, bw, col, bg) in enumerate(rows):
        ry = 76 + idx * 29
        wf_svg.append(
            f'<g shape-rendering="crispEdges"><rect x="26" y="{ry}" width="372" height="27" fill="{bg}"/>'
            f'<rect x="{bx}" y="{ry + 7}" width="{bw}" height="12" fill="{col}" class="wfbar"/>'
            f'<rect x="{bx}" y="{ry + 7}" width="{bw}" height="3" fill="#FFFFFF" fill-opacity="0.35"/></g>'
            f'<text x="34" y="{ry + 17}" fill="#0F172A" font-family="Consolas,\'Courier New\',monospace" font-size="10.5">{req}</text>'
            f'<text x="180" y="{ry + 17}" fill="#15803D" font-family="Consolas,\'Courier New\',monospace" font-size="10.5" font-weight="700">{code}</text>'
        )

    pills_data = [
        ("JavaScript", "#CA8A04"),
        ("Local-First", "#0A5CE8"),
        ("Zero-Deps", "#16A34A"),
        ("HAR Diff", "#7C3AED"),
        ("Web + CLI", "#0284C7"),
    ]
    px = 424
    pills_svg = []
    for label, acc in pills_data:
        s, adv = xp_pill(px, 176, label, acc)
        pills_svg.append(s)
        px += adv

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="252" viewBox="0 0 1200 252" role="img" aria-labelledby="t d">
<title id="t">Traceglass — Local HAR Workbench ({escape(ver)})</title>
<desc id="d">See the whole request. A local HAR workbench with waterfalls, before/after comparisons, sanitized exports and a zero-dependency CLI.</desc>
{xp_defs("tg", ["title", "btn_blue", "btn_red", "xpbtn"])}
<style>
  .wfbar{{animation:wf 3.4s steps(4) infinite}}
  @keyframes wf{{0%,100%{{opacity:1}}50%{{opacity:0.75}}}}
  @media(prefers-reduced-motion:reduce){{.wfbar{{animation:none}}}}
</style>
{win}
<g shape-rendering="crispEdges">
  <rect x="24" y="48" width="376" height="180" fill="#7F9DB9"/>
  <rect x="25" y="49" width="374" height="178" fill="#FFFFFF"/>
  <rect x="25" y="49" width="374" height="24" fill="#ECE9D8"/>
  <rect x="25" y="72" width="374" height="1" fill="#ACA899"/>
</g>
<text x="34" y="65" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">Request</text>
<text x="178" y="65" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">Status</text>
<text x="234" y="65" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="11" font-weight="700">Waterfall Timeline</text>
{''.join(wf_svg)}

<text x="424" y="68" fill="#0A5CE8" font-family="Consolas,'Courier New',monospace" font-size="11.5" font-weight="700">DEVELOPER TOOL · LIVE WEB DEMO + CLI</text>
<text x="424" y="102" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="27" font-weight="700">Traceglass</text>
<text x="424" y="132" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="14">See the whole request — right in your browser or terminal.</text>
<text x="424" y="154" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13">Local HAR waterfall explorer with before/after request diffs, sanitized sharing &amp; zero dependencies.</text>
{''.join(pills_svg)}
{xp_cta_button(1010, 194, 162, 30, "tg", "Open Traceglass →")}
</svg>
"""


# ---------------------------------------------------------------------------
# 5. HALF-WIDTH CARD HELPER (600x288, side="left" or "right" for 50%+50%=100% flush!)
# ---------------------------------------------------------------------------
def _half_card_offsets(side: str) -> int:
    # Left card: x=4..590 (shadow 8..594). Right card: x=6..592 (global 606..1192, shadow 610..1196).
    # Matches full-width 1200px windows (4..1192, shadow 8..1196) to the exact pixel with a clean 16px center gutter!
    return 4 if side == "left" else 6


def build_crashguard(stats: dict) -> str:
    ver = stats["crashguard_version"]
    ox = _half_card_offsets("left")
    win = xp_window_frame(
        ox,
        4,
        586,
        276,
        "cg",
        "CrashGuard.exe — System Integrity & Recovery",
        ICON_WRENCH,
        right_badge=f"{ver} .exe",
    )
    px = ox + 18
    pills = []
    for lbl, acc in [("C#", "#0A5CE8"), (".NET 8", "#7C3AED"), ("WPF", "#0284C7"), ("SQLite", "#16A34A")]:
        s, adv = xp_pill(px, 236, lbl, acc)
        pills.append(s)
        px += adv

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="288" viewBox="0 0 600 288" role="img" aria-labelledby="t d">
<title id="t">CrashGuard Engine ({escape(ver)})</title>
<desc id="d">Windows game integrity checks, crash analysis, and safer recovery with a read-only-first workflow. C#, .NET 8, WPF, SQLite.</desc>
{xp_defs("cg", ["title", "btn_blue", "btn_red", "xpbtn"])}
{win}
<g shape-rendering="crispEdges">
  <rect x="{ox + 18}" y="48" width="550" height="72" fill="#7F9DB9"/>
  <rect x="{ox + 19}" y="49" width="548" height="70" fill="#0B2C6B"/>
  <rect x="{ox + 29}" y="59" width="50" height="50" fill="#1745A3"/>
  <rect x="{ox + 31}" y="61" width="46" height="46" fill="#0F2147"/>
</g>
{render_sprite(ICON_COMPUTER[0], ICON_COMPUTER[1], ox + 38, 70, 2)}
<text x="{ox + 94}" y="76" fill="#93C5FD" font-family="Consolas,'Courier New',monospace" font-size="11.5" font-weight="700">READ-ONLY INTEGRITY SCANNER</text>
<text x="{ox + 94}" y="96" fill="#FFFFFF" font-family="Consolas,'Courier New',monospace" font-size="11">CHECK: Steam / Epic / GOG Verified</text>
<text x="{ox + 94}" y="112" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="10.5">STATUS: SAFE ROLLBACK WORKFLOW READY</text>

<text x="{ox + 18}" y="158" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="22" font-weight="700">CrashGuard Engine</text>
<text x="{ox + 18}" y="184" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="13">Windows game integrity scanning, crash log diagnostics,</text>
<text x="{ox + 18}" y="204" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13">and safer recovery built on a read-only-first workflow.</text>
{''.join(pills)}
{xp_cta_button(ox + 438, 232, 130, 28, "cg", "View Repo →")}
</svg>
"""


def build_mimo(stats: dict) -> str:
    ox = _half_card_offsets("right")
    win = xp_window_frame(
        ox,
        4,
        586,
        276,
        "mm",
        "mimo_bloombop.exe — Pixel Echo-Puzzle Adventure",
        ICON_GAMEPAD,
        right_badge="FREE ZIP",
    )
    px = ox + 18
    pills = []
    for lbl, acc in [("Godot", "#0284C7"), ("Pixel Art", "#16A34A"), ("TR / EN", "#EA580C"), ("Win x64", "#7C3AED")]:
        s, adv = xp_pill(px, 236, lbl, acc)
        pills.append(s)
        px += adv

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="288" viewBox="0 0 600 288" role="img" aria-labelledby="t d">
<title id="t">Mimo and the Bloombop</title>
<desc id="d">A Turkish and English pixel-art echo-puzzle adventure for Windows with recorded-movement puzzles and a three-phase boss.</desc>
{xp_defs("mm", ["title", "btn_blue", "btn_red", "xpbtn"])}
<style>
  .hop{{animation:hop 1.4s steps(2) infinite}}
  @keyframes hop{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
  @media(prefers-reduced-motion:reduce){{.hop{{animation:none}}}}
</style>
{win}
<g shape-rendering="crispEdges">
  <rect x="{ox + 18}" y="48" width="550" height="72" fill="#7F9DB9"/>
  <rect x="{ox + 19}" y="49" width="548" height="70" fill="#1E293B"/>
  <rect x="{ox + 19}" y="49" width="548" height="44" fill="#3B82F6"/>
  <rect x="{ox + 19}" y="75" width="548" height="18" fill="#60A5FA"/>
  <rect x="{ox + 19}" y="93" width="548" height="8" fill="#4ADE80"/>
  <rect x="{ox + 19}" y="101" width="548" height="18" fill="#15803D"/>
  <rect x="{ox + 60}" y="57" width="32" height="8" fill="#FFFFFF"/>
  <rect x="{ox + 68}" y="53" width="16" height="4" fill="#FFFFFF"/>
  <rect x="{ox + 440}" y="61" width="40" height="8" fill="#FFFFFF"/>
  <rect x="{ox + 450}" y="57" width="20" height="4" fill="#FFFFFF"/>
  <rect x="{ox + 116}" y="85" width="6" height="6" fill="#BAE6FD"/>
  <rect x="{ox + 132}" y="85" width="6" height="6" fill="#7DD3FC"/>
  <rect x="{ox + 148}" y="85" width="6" height="6" fill="#38BDF8"/>
  <rect x="{ox + 480}" y="55" width="76" height="16" fill="#0F172A" fill-opacity="0.72"/>
  <rect x="{ox + 486}" y="59" width="10" height="8" fill="#EF4444"/>
  <rect x="{ox + 500}" y="59" width="10" height="8" fill="#EF4444"/>
  <rect x="{ox + 514}" y="59" width="10" height="8" fill="#EF4444"/>
  <rect x="{ox + 528}" y="59" width="20" height="8" fill="#FACC15"/>
</g>
<g opacity="0.45">{render_sprite(MIMO_SLIME[0], MIMO_SLIME[1], ox + 72, 70, 2)}</g>
{render_sprite(MIMO_SLIME[0], MIMO_SLIME[1], ox + 172, 68, 2, cls="hop")}
<text x="{ox + 231}" y="85" fill="#0B2559" font-family="Consolas,'Courier New',monospace" font-size="12" font-weight="700">ECHO PUZZLE · 3-PHASE BOSS</text>
<text x="{ox + 230}" y="84" fill="#FFFFFF" font-family="Consolas,'Courier New',monospace" font-size="12" font-weight="700">ECHO PUZZLE · 3-PHASE BOSS</text>

<text x="{ox + 18}" y="158" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="22" font-weight="700">Mimo and the Bloombop</text>
<text x="{ox + 18}" y="184" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="13">Turkish / English pixel-art echo-puzzle adventure for</text>
<text x="{ox + 18}" y="204" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13">Windows with recorded-movement puzzles &amp; a 3-phase boss.</text>
{''.join(pills)}
{xp_cta_button(ox + 438, 232, 130, 28, "mm", "Play Game →")}
</svg>
"""


def build_riftevora(stats: dict) -> str:
    ver = stats["riftevora_version"]
    ox = _half_card_offsets("left")
    win = xp_window_frame(
        ox,
        4,
        586,
        276,
        "rf",
        f"Riftevora.exe — League Artwork & Mod Library",
        ICON_SWORD_CROWN,
        right_badge=f"{ver} ZIP",
    )
    px = ox + 18
    pills = []
    for lbl, acc in [("C#", "#0A5CE8"), (".NET", "#7C3AED"), ("LTK Mods", "#CA8A04"), ("TR / EN", "#EA580C")]:
        s, adv = xp_pill(px, 236, lbl, acc)
        pills.append(s)
        px += adv

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="288" viewBox="0 0 600 288" role="img" aria-labelledby="t d">
<title id="t">Riftevora ({escape(ver)}) — League Artwork &amp; Mod Manager</title>
<desc id="d">A free Windows companion for browsing official League of Legends artwork, comparing skins, and managing community mod packages.</desc>
{xp_defs("rf", ["title", "btn_blue", "btn_red", "xpbtn"])}
{win}
<g shape-rendering="crispEdges">
  <rect x="{ox + 18}" y="48" width="550" height="72" fill="#7F9DB9"/>
  <rect x="{ox + 19}" y="49" width="548" height="70" fill="#0B1324"/>
  <!-- Split skin comparison mini-cards -->
  <rect x="{ox + 29}" y="57" width="64" height="54" fill="#1E293B"/>
  <rect x="{ox + 31}" y="59" width="60" height="36" fill="#1D4ED8"/>
  <rect x="{ox + 31}" y="59" width="60" height="10" fill="#38BDF8"/>
  <rect x="{ox + 31}" y="97" width="40" height="6" fill="#FACC15"/>
  <rect x="{ox + 99}" y="57" width="64" height="54" fill="#1E293B"/>
  <rect x="{ox + 101}" y="59" width="60" height="36" fill="#7C3AED"/>
  <rect x="{ox + 101}" y="59" width="60" height="10" fill="#C084FC"/>
  <rect x="{ox + 101}" y="97" width="44" height="6" fill="#4ADE80"/>
  <!-- VS badge -->
  <rect x="{ox + 87}" y="75" width="18" height="16" fill="#FACC15"/>
</g>
<text x="{ox + 96}" y="87" text-anchor="middle" fill="#0F172A" font-family="Consolas,'Courier New',monospace" font-size="9.5" font-weight="700">VS</text>
<text x="{ox + 178}" y="74" fill="#FACC15" font-family="Consolas,'Courier New',monospace" font-size="11.5" font-weight="700">CATALOG // 173 CHAMPIONS</text>
<text x="{ox + 178}" y="94" fill="#E2E8F0" font-family="Consolas,'Courier New',monospace" font-size="11">SKINS: 2,121  ·  CHROMAS: 7,119</text>
<text x="{ox + 178}" y="111" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="10.5">MOD LIBRARY: INTEGRITY &amp; LTK SYNC</text>

<text x="{ox + 18}" y="158" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="22" font-weight="700">Riftevora</text>
<text x="{ox + 18}" y="184" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="13">Free Windows companion for exploring League artwork,</text>
<text x="{ox + 18}" y="204" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13">side-by-side skin comparison &amp; safe mod management.</text>
{''.join(pills)}
{xp_cta_button(ox + 438, 232, 130, 28, "rf", "View Repo →")}
</svg>
"""


def build_veskoryn(stats: dict) -> str:
    ox = _half_card_offsets("right")
    win = xp_window_frame(
        ox,
        4,
        586,
        276,
        "vk",
        "veskoryn.wasm — Browser Xash3D / CS16Client",
        ICON_CROSSHAIR,
        right_badge="WASM · MIT",
    )
    px = ox + 18
    pills = []
    for lbl, acc in [("JavaScript", "#CA8A04"), ("WebAssembly", "#7C3AED"), ("Xash3D", "#16A34A"), ("MIT", "#0284C7")]:
        s, adv = xp_pill(px, 236, lbl, acc)
        pills.append(s)
        px += adv

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="600" height="288" viewBox="0 0 600 288" role="img" aria-labelledby="t d">
<title id="t">Veskoryn — Browser Xash3D / CS16Client</title>
<desc id="d">A browser-playable Xash3D FWGS / CS16Client experience with a classic menu, live server browser, favorites, and local caching.</desc>
{xp_defs("vk", ["title", "btn_blue", "btn_red", "xpbtn"])}
{win}
<g shape-rendering="crispEdges">
  <rect x="{ox + 18}" y="48" width="550" height="72" fill="#7F9DB9"/>
  <!-- Classic Half-Life / CS 1.6 olive-green HUD menu preview -->
  <rect x="{ox + 19}" y="49" width="548" height="70" fill="#2A3524"/>
  <rect x="{ox + 29}" y="57" width="146" height="54" fill="#3B4933"/>
  <rect x="{ox + 30}" y="58" width="144" height="52" fill="#1F281B"/>
  <rect x="{ox + 187}" y="57" width="370" height="54" fill="#3B4933"/>
  <rect x="{ox + 188}" y="58" width="368" height="52" fill="#182015"/>
  <rect x="{ox + 196}" y="78" width="352" height="1" fill="#3B4933"/>
</g>
<text x="{ox + 38}" y="73" fill="#FACC15" font-family="Consolas,'Courier New',monospace" font-size="10.5" font-weight="700">► Find Servers</text>
<text x="{ox + 38}" y="89" fill="#CBD5E1" font-family="Consolas,'Courier New',monospace" font-size="10.5">  New Game</text>
<text x="{ox + 38}" y="104" fill="#CBD5E1" font-family="Consolas,'Courier New',monospace" font-size="10.5">  Options</text>

<text x="{ox + 198}" y="72" fill="#94A3B8" font-family="Consolas,'Courier New',monospace" font-size="10">LIVE SERVER BROWSER          MAP          PING</text>
<text x="{ox + 198}" y="91" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="10.5">● EU-West Classic Arena     de_dust2     24ms</text>
<text x="{ox + 198}" y="105" fill="#CBD5E1" font-family="Consolas,'Courier New',monospace" font-size="10">CACHE: Service Worker SHA-256 Verified</text>

<text x="{ox + 18}" y="158" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="22" font-weight="700">Veskoryn</text>
<text x="{ox + 18}" y="184" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="13">Browser-playable Xash3D FWGS / CS16Client shell with</text>
<text x="{ox + 18}" y="204" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="13">classic green menu, live server list &amp; local caching.</text>
{''.join(pills)}
{xp_cta_button(ox + 438, 232, 130, 28, "vk", "View Repo →")}
</svg>
"""


# ---------------------------------------------------------------------------
# 6. LIVE TELEMETRY — WINDOWS XP TASK MANAGER (1200x256)
# ---------------------------------------------------------------------------
def build_telemetry(stats: dict) -> str:
    win = xp_window_frame(
        4,
        4,
        1188,
        244,
        "tm",
        "Windows Task Manager — Live GitHub Telemetry (taskmgr.exe)",
        ICON_TERMINAL,
        right_badge=f"SYNC {stats['updated_date']}",
    )

    langs = stats["languages"]
    total_bytes = max(1, sum(langs.values()))
    lang_colors = {
        "C#": "#3B82F6",
        "Python": "#22C55E",
        "JavaScript": "#FACC15",
        "HTML / CSS": "#F97316",
        "C++ / Rust": "#EC4899",
    }

    # Stacked horizontal language bar inside dark Task Manager graph box
    bar_x = 40
    bar_w = 500
    bar_rects = []
    legend_items = []
    cur_x = bar_x
    sorted_langs = list(langs.items())[:5]
    for idx, (lname, lbytes) in enumerate(sorted_langs):
        pct = lbytes / total_bytes
        seg_w = max(8, int(round(pct * bar_w)))
        if idx == len(sorted_langs) - 1:
            seg_w = max(4, bar_x + bar_w - cur_x)
        col = lang_colors.get(lname, "#38BDF8")
        bar_rects.append(f'<rect x="{cur_x}" y="170" width="{seg_w}" height="14" fill="{col}"/>')
        bar_rects.append(f'<rect x="{cur_x}" y="170" width="{seg_w}" height="3" fill="#FFFFFF" fill-opacity="0.3"/>')
        cur_x += seg_w

        # 2-row legend under the bar
        lx = 40 + (idx % 3) * 172
        ly = 202 if idx < 3 else 220
        legend_items.append(
            f'<rect x="{lx}" y="{ly - 9}" width="10" height="10" fill="{col}" shape-rendering="crispEdges"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#E2E8F0" font-family="Consolas,\'Courier New\',monospace" font-size="10.5">'
            f'{escape(lname)} <tspan fill="#94A3B8">{pct * 100:.1f}%</tspan></text>'
        )

    # Classic XP Task Manager dark green grid + pixel performance waveform
    grid_lines = []
    for gx in range(52, 540, 24):
        grid_lines.append(f'<rect x="{gx}" y="68" width="1" height="84" fill="#14532D"/>')
    for gy in range(82, 152, 16):
        grid_lines.append(f'<rect x="40" y="{gy}" width="500" height="1" fill="#14532D"/>')

    # Pixel step waveform representing shipped activity across projects
    wave_pts = [
        78, 76, 72, 74, 66, 62, 68, 56, 48, 54, 44, 38, 42, 34, 46, 36, 28, 32, 24, 30, 22, 18, 24, 16, 20,
    ]
    wave_rects = []
    for i, val in enumerate(wave_pts):
        wx = 42 + i * 20
        wy = 68 + val
        wh = 152 - wy
        wave_rects.append(f'<rect x="{wx}" y="{wy}" width="18" height="{wh}" fill="#22C55E" fill-opacity="0.20"/>')
        wave_rects.append(f'<rect x="{wx}" y="{wy}" width="18" height="3" fill="#4ADE80"/>')

    # Right panel: 4 KPI cards + Shipped Releases box
    kpis = [
        ("PUBLIC REPOS", str(stats["public_repos"]), "#0A5CE8"),
        ("RELEASES", str(stats["shipped_releases"]), "#16A34A"),
        ("TOTAL STARS", str(stats["total_stars"]), "#EA580C"),
        ("RUNTIME DEPS", "0 CORE", "#7C3AED"),
    ]
    kpi_svg = []
    for i, (klbl, kval, kacc) in enumerate(kpis):
        kx = 576 + i * 150
        kpi_svg.append(
            f'<g shape-rendering="crispEdges">'
            f'<rect x="{kx}" y="48" width="140" height="58" fill="#ACA899"/>'
            f'<rect x="{kx + 1}" y="49" width="138" height="56" fill="#FCFCFA"/>'
            f'<rect x="{kx + 1}" y="49" width="138" height="4" fill="{kacc}"/>'
            f'</g>'
            f'<text x="{kx + 12}" y="70" fill="#475569" font-family="Consolas,\'Courier New\',monospace" font-size="9.5" font-weight="700">{klbl}</text>'
            f'<text x="{kx + 12}" y="95" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="20" font-weight="700">{escape(kval)}</text>'
        )

    releases_rows = [
        ("AegisCore", stats["aegiscore_version"], "Windows Setup.exe + Portable ZIP", "#16A34A"),
        ("Riftevora", stats["riftevora_version"], "Portable .NET Desktop ZIP", "#0A5CE8"),
        ("Traceglass", stats["traceglass_version"], "Live Web App + Zero-Dep CLI", "#0284C7"),
        ("CrashGuard Engine", stats["crashguard_version"], "Windows x64 Executable (SHA-256)", "#7C3AED"),
        ("Mimo & Bloombop", stats["mimo_release"], "Standalone Windows Game Archive", "#EA580C"),
    ]
    rel_svg = []
    for idx, (rname, rver, rdesc, rcol) in enumerate(releases_rows):
        ry = 143 + idx * 19
        bg = "#F8FAFC" if idx % 2 == 0 else "#EEF4FF"
        rel_svg.append(
            f'<rect x="578" y="{ry - 12}" width="586" height="18" fill="{bg}" shape-rendering="crispEdges"/>'
            f'<rect x="584" y="{ry - 7}" width="7" height="7" fill="{rcol}" shape-rendering="crispEdges"/>'
            f'<text x="598" y="{ry}" fill="#0F172A" font-family="Consolas,\'Courier New\',monospace" font-size="10.5" font-weight="700">{escape(rname)}</text>'
            f'<text x="762" y="{ry}" fill="{rcol}" font-family="Consolas,\'Courier New\',monospace" font-size="10.5" font-weight="700">{escape(rver)}</text>'
            f'<text x="874" y="{ry}" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="10.5">{escape(rdesc)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="256" viewBox="0 0 1200 256" role="img" aria-labelledby="t d">
<title id="t">Fkalsasx — Live GitHub Engineering Telemetry</title>
<desc id="d">Windows XP Task Manager style live summary of repositories, releases, stars, and code language breakdown auto-updated via GitHub Actions.</desc>
{xp_defs("tm", ["title", "btn_blue", "btn_red"])}
{win}
<!-- Left Panel: XP Task Manager Dark Graph & Language Footprint -->
<g shape-rendering="crispEdges">
  <rect x="24" y="48" width="532" height="184" fill="#7F9DB9"/>
  <rect x="25" y="49" width="530" height="182" fill="#07160B"/>
  <rect x="25" y="49" width="530" height="18" fill="#0F2A17"/>
  {''.join(grid_lines)}
  {''.join(wave_rects)}
  <rect x="40" y="152" width="500" height="2" fill="#22C55E"/>
  <!-- Language Stack Bar -->
  <rect x="39" y="169" width="502" height="16" fill="#1E293B"/>
  {''.join(bar_rects)}
</g>
<text x="36" y="62" fill="#4ADE80" font-family="Consolas,'Courier New',monospace" font-size="10.5" font-weight="700">CODEBASE FOOTPRINT // POLYGLOT DISTRIBUTION</text>
<text x="540" y="62" text-anchor="end" fill="#86EFAC" font-family="Consolas,'Courier New',monospace" font-size="10">AUTO-SYNCED</text>
{''.join(legend_items)}

<!-- Right Panel: KPI Tiles + Shipped Releases Table -->
{''.join(kpi_svg)}
<g shape-rendering="crispEdges">
  <rect x="576" y="114" width="590" height="118" fill="#7F9DB9"/>
  <rect x="577" y="115" width="588" height="116" fill="#FFFFFF"/>
  <rect x="577" y="115" width="588" height="14" fill="#ECE9D8"/>
  <rect x="577" y="128" width="588" height="1" fill="#ACA899"/>
</g>
<text x="586" y="125" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="9.5" font-weight="700">SHIPPED RELEASES</text>
<text x="762" y="125" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="9.5" font-weight="700">VERSION</text>
<text x="874" y="125" fill="#1E293B" font-family="Tahoma,Verdana,sans-serif" font-size="9.5" font-weight="700">DISTRIBUTION</text>
{''.join(rel_svg)}
</svg>
"""


# ---------------------------------------------------------------------------
# 7. TOOLKIT — WINDOWS XP SYSTEM PROPERTIES (1200x264)
# ---------------------------------------------------------------------------
def build_toolkit() -> str:
    win = xp_window_frame(
        4,
        4,
        1188,
        252,
        "tk",
        "System Properties — Fkalsasx Toolkit & Environment",
        ICON_COMPUTER,
        right_badge="sysdm.cpl",
    )

    cards = [
        (38, "#0A5CE8", ICON_COMPUTER, "Windows Engineering", ["▪ C# / .NET 8", "▪ WPF & Win32 API", "▪ SQLite & Inno Setup"]),
        (322, "#16A34A", ICON_SHIELD, "Security & Native", ["▪ Python 3.10+", "▪ C++ & Rust Modules", "▪ PE & Heuristic Engines"]),
        (606, "#CA8A04", ICON_TERMINAL, "Web & Dev Tools", ["▪ JavaScript (ES2024)", "▪ Node.js Zero-Deps", "▪ WebAssembly & HAR APIs"]),
        (890, "#DC2626", ICON_GAMEPAD, "Games & Delivery", ["▪ Godot & Pixel Art", "▪ GitHub Actions CI", "▪ Bilingual UI (TR / EN)"]),
    ]

    cards_svg = []
    for cx, acc, icon, heading, bullets in cards:
        icon_y = 104 if icon is ICON_GAMEPAD else 100
        cards_svg.append(
            f'<g shape-rendering="crispEdges">'
            f'<rect x="{cx}" y="84" width="268" height="114" fill="#D0D0BF"/>'
            f'<rect x="{cx + 1}" y="85" width="266" height="112" fill="#F6F5EE"/>'
            f'<rect x="{cx + 1}" y="85" width="266" height="4" fill="{acc}"/>'
            f'</g>'
            + render_sprite(icon[0], icon[1], cx + 14, icon_y, 2)
            + f'<text x="{cx + 52}" y="116" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="13" font-weight="700">{escape(heading)}</text>'
            + f'<text x="{cx + 16}" y="144" fill="#1E293B" font-family="Consolas,\'Courier New\',monospace" font-size="11.5">{escape(bullets[0])}</text>'
            + f'<text x="{cx + 16}" y="164" fill="#334155" font-family="Consolas,\'Courier New\',monospace" font-size="11.5">{escape(bullets[1])}</text>'
            + f'<text x="{cx + 16}" y="184" fill="#475569" font-family="Consolas,\'Courier New\',monospace" font-size="11.5">{escape(bullets[2])}</text>'
        )

    # Authentic Windows XP dialog footer buttons (OK / Cancel / Apply) — fixes tight bottom padding!
    dialog_footer = f"""<text x="24" y="236" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="11">Registered to: <tspan fill="#0B2559" font-weight="700">Fkalsasx</tspan>  ·  Zero-Dependency Engineering Philosophy</text>
{xp_cta_button(922, 220, 80, 24, "tk", "OK")}
{xp_cta_button(1008, 220, 80, 24, "tk", "Cancel")}
<g shape-rendering="crispEdges">
  <rect x="1094" y="220" width="80" height="24" fill="#ACA899"/>
  <rect x="1095" y="221" width="78" height="22" fill="#ECE9D8"/>
</g>
<text x="1134" y="236" text-anchor="middle" fill="#94A3B8" font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">Apply</text>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="264" viewBox="0 0 1200 264" role="img" aria-labelledby="t d">
<title id="t">Fkalsasx Toolkit — Windows XP System Properties</title>
<desc id="d">Developer toolkit organized as a Windows XP System Properties window: Windows Engineering, Security and Native, Web and Dev Tools, Games and Delivery.</desc>
{xp_defs("tk", ["title", "btn_blue", "btn_red", "xpbtn"])}
{win}
<g shape-rendering="crispEdges">
  <rect x="20" y="44" width="110" height="24" fill="#919B9C"/>
  <rect x="21" y="45" width="108" height="23" fill="#FCFCFA"/>
  <rect x="21" y="45" width="108" height="3" fill="#E68B2C"/>
  <rect x="132" y="47" width="108" height="21" fill="#919B9C"/>
  <rect x="133" y="48" width="106" height="19" fill="#ECE9D8"/>
  <rect x="242" y="47" width="118" height="21" fill="#919B9C"/>
  <rect x="243" y="48" width="116" height="19" fill="#ECE9D8"/>
  <rect x="20" y="67" width="1156" height="144" fill="#919B9C"/>
  <rect x="21" y="68" width="1154" height="142" fill="#FCFCFA"/>
  <rect x="21" y="66" width="108" height="3" fill="#FCFCFA"/>
</g>
<text x="75" y="60" text-anchor="middle" fill="#0B2559" font-family="Tahoma,Verdana,sans-serif" font-size="11.5" font-weight="700">Toolkit</text>
<text x="186" y="61" text-anchor="middle" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="11">Architecture</text>
<text x="301" y="61" text-anchor="middle" fill="#475569" font-family="Tahoma,Verdana,sans-serif" font-size="11">Release Craft</text>
{''.join(cards_svg)}
{dialog_footer}
</svg>
"""


# ---------------------------------------------------------------------------
# 8. SIGNATURE TASKBAR FOOTER (1200x68)
# ---------------------------------------------------------------------------
def build_signature() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="68" viewBox="0 0 1200 68" role="img" aria-labelledby="t">
<title id="t">Designed with intent. Built to be used.</title>
{xp_defs("sig", ["start", "taskbar", "tray"])}
<style>
  .glow{{animation:glow 5s linear infinite}}
  @keyframes glow{{0%{{transform:translateX(-160px)}}100%{{transform:translateX(1220px)}}}}
  @media(prefers-reduced-motion:reduce){{.glow{{animation:none;opacity:0}}}}
</style>
<g shape-rendering="crispEdges">
  <rect x="4" y="8" width="1188" height="52" fill="#002D8A"/>
  <rect x="6" y="10" width="1184" height="48" fill="url(#sig_taskbar)"/>
  <rect x="6" y="10" width="1184" height="3" fill="#68B0FF"/>
  <rect x="6" y="10" width="116" height="48" fill="url(#sig_start)"/>
  <rect x="122" y="12" width="4" height="44" fill="url(#sig_start)"/>
  <rect x="126" y="16" width="4" height="36" fill="url(#sig_start)"/>
  <rect x="130" y="22" width="2" height="24" fill="url(#sig_start)"/>
  <rect x="6" y="10" width="116" height="3" fill="#9AF08F"/>
  <rect x="130" y="22" width="2" height="24" fill="#175B12" fill-opacity="0.55"/>
  <rect x="1024" y="10" width="166" height="48" fill="url(#sig_tray)"/>
  <rect x="1024" y="10" width="2" height="48" fill="#0D5AA6"/>
  <rect x="6" y="10" width="120" height="3" fill="#E0F2FE" fill-opacity="0.7" class="glow"/>
</g>
{render_sprite(ICON_XP_FLAG[0], ICON_XP_FLAG[1], 18, 20, 2)}
<text x="54" y="40" fill="#FFFFFF" font-family="Tahoma,Verdana,sans-serif" font-size="16" font-weight="700" font-style="italic">start</text>
<text x="580" y="39" text-anchor="middle" fill="#001D5C" font-family="Consolas,'Courier New',monospace" font-size="14" font-weight="700" letter-spacing="2.5">DESIGNED WITH INTENT. BUILT TO BE USED.</text>
<text x="579" y="38" text-anchor="middle" fill="#FFFFFF" font-family="Consolas,'Courier New',monospace" font-size="14" font-weight="700" letter-spacing="2.5">DESIGNED WITH INTENT. BUILT TO BE USED.</text>
<text x="1108" y="38" text-anchor="middle" fill="#E0F2FE" font-family="Consolas,'Courier New',monospace" font-size="12" font-weight="700">FKALSASX • XP</text>
</svg>
"""


def main() -> int:
    os.makedirs(ASSETS_DIR, exist_ok=True)
    stats = fetch_live_stats()

    outputs = {
        "hero.svg": build_hero(stats),
        "btn-repos.svg": build_xp_action_button(
            "br",
            "Explore All Repositories",
            "C:\\PROJECTS",
            "Explore All Repos ↗",
            ICON_FOLDER,
            ("#002D8A", "#7EB8FF", "#2B7BF6", "#0B46B8", "#DBEAFE"),
            pad_left=4,
            pad_right=6,
        ),
        "btn-aegiscore.svg": build_xp_action_button(
            "ba",
            f"Download AegisCore {stats['aegiscore_version']}",
            f"AEGISCORE {stats['aegiscore_version'].upper()}",
            "Download .exe ↗",
            ICON_SHIELD,
            ("#14532D", "#86EFAC", "#38A832", "#1C7418", "#DCFCE7"),
            pad_left=6,
            pad_right=6,
        ),
        "btn-traceglass.svg": build_xp_action_button(
            "bt",
            "Try Traceglass Live Demo",
            "TRACEGLASS WEB",
            "Try Live Demo ↗",
            ICON_TERMINAL,
            ("#075985", "#7DD3FC", "#0EA5E9", "#0369A1", "#E0F2FE"),
            pad_left=6,
            pad_right=6,
        ),
        "btn-contact.svg": build_xp_action_button(
            "bc",
            "Get in Touch via Email",
            "OUTLOOK // MAIL",
            "Get in Touch ↗",
            ICON_MAIL,
            ("#7C2D12", "#FDBA74", "#EA580C", "#B4370B", "#FFEDD5"),
            pad_left=6,
            pad_right=4,
        ),
        "aegiscore.svg": build_aegiscore(stats),
        "traceglass.svg": build_traceglass(stats),
        "crashguard.svg": build_crashguard(stats),
        "mimo.svg": build_mimo(stats),
        "riftevora.svg": build_riftevora(stats),
        "veskoryn.svg": build_veskoryn(stats),
        "telemetry.svg": build_telemetry(stats),
        "toolkit.svg": build_toolkit(),
        "signature.svg": build_signature(),
    }

    for fname, content in outputs.items():
        path = os.path.join(ASSETS_DIR, fname)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"Generated {fname:18s} ({len(content):6d} bytes)")

    print("Live stats used:", json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
