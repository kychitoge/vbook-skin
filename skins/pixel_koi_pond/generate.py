#!/usr/bin/env python3
"""Generate procedural pond and koi assets for ``skins/pixel_koi_pond/``.

All backgrounds, koi sprites, river stones, lily pads, water lily blossoms, and
preview images are rendered mathematically from SVG using headless Chrome or
Edge. No third-party raster generators or ImageMagick binaries are required.

Usage:
    python skins/pixel_koi_pond/generate.py
"""
import math
import os
import pathlib
import random
import re
import shutil
import subprocess
import tempfile

OUT = pathlib.Path(__file__).resolve().parent
ROOT = OUT.parent.parent
IMG = OUT / "images"


def find_browser() -> str:
    env = os.environ.get("CHROME")
    if env and pathlib.Path(env).is_file():
        return env
    for path in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ):
        if pathlib.Path(path).is_file():
            return path
    for cmd in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(cmd)
        if found:
            return found
    raise FileNotFoundError("Chrome/Edge not found. Set CHROME env var.")


BROWSER = find_browser()
TEMP_DIR = pathlib.Path(tempfile.gettempdir()) / "ascii_koi_render_v6"
TEMP_DIR.mkdir(parents=True, exist_ok=True)


def render_svg(svg_text: str, target: pathlib.Path, transparent: bool = True) -> None:
    w = int(float(re.search(r'width="([\d.]+)"', svg_text).group(1)))
    h = int(float(re.search(r'height="([\d.]+)"', svg_text).group(1)))
    target.parent.mkdir(parents=True, exist_ok=True)
    html_path = TEMP_DIR / f"{target.stem}.html"
    bg_css = "transparent" if transparent else "#000000"
    html_path.write_text(
        f'<!doctype html><html><head><meta charset="utf-8">'
        f'<style>html,body{{margin:0;padding:0;width:{w}px;height:{h}px;overflow:hidden;background:{bg_css};}}</style>'
        f'</head><body>{svg_text}</body></html>',
        encoding="utf-8",
    )
    args = [
        BROWSER,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--user-data-dir={TEMP_DIR / 'chrome_profile'}",
        f"--window-size={w},{h}",
        f"--screenshot={target}",
    ]
    if transparent:
        args.append("--default-background-color=00000000")
    args.append(html_path.as_uri())
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Chrome failed ({proc.returncode}) for {target.name}: {proc.stderr[:400]}")
    html_path.unlink(missing_ok=True)


def koi_svg_group(
    cx: float,
    cy: float,
    scale: float,
    phase: float,
    angle_deg: float,
    body_color: str,
    spot_color: str,
    spot2_color: str,
    fin_color: str,
    eye_color: str,
    outline_color: str,
    pattern: tuple = (1, 2, 3, 6, 7, 11),
    accent_idx: tuple = (),
    cell: int = 4,
    with_ripple: bool = True,
    ripple_color: str = "#5F857F",
    ripple_op: float = 0.40,
    opacity: float = 1.0,
    with_shadow: bool = True,
    shadow_color: str = "#0B2429",
) -> str:
    """Draw a graceful, crisp sinusoidal pixel/ASCII koi with subtle underwater drop shadow."""
    op_attr = f' opacity="{opacity:.2f}"' if opacity < 1.0 else ""
    parts = [f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({angle_deg:.1f}) scale({scale:.2f})"{op_attr}>']

    if with_ripple:
        r1 = 19 + 2 * math.sin(phase)
        r2 = 29 + 3 * math.cos(phase * 0.8)
        r3 = 40 + 2 * math.sin(phase * 0.6)
        parts.append(
            f'<ellipse cx="-4" cy="0" rx="{r1:.1f}" ry="{r1*0.48:.1f}" fill="none" '
            f'stroke="{ripple_color}" stroke-width="1.2" stroke-dasharray="4 4" opacity="{ripple_op:.2f}"/>'
        )
        parts.append(
            f'<ellipse cx="-13" cy="0" rx="{r2:.1f}" ry="{r2*0.44:.1f}" fill="none" '
            f'stroke="{ripple_color}" stroke-width="0.9" stroke-dasharray="3 5" opacity="{ripple_op*0.65:.2f}"/>'
        )
        parts.append(
            f'<ellipse cx="-22" cy="0" rx="{r3:.1f}" ry="{r3*0.40:.1f}" fill="none" '
            f'stroke="{ripple_color}" stroke-width="0.7" stroke-dasharray="2 6" opacity="{ripple_op*0.40:.2f}"/>'
        )

    segs = []
    n = 14
    for i in range(n):
        t = i / (n - 1)
        x = 24 - t * 50
        sway = math.sin(phase - t * 3.5) * (1.5 + t * 6.0)
        half_w = math.sin(math.pow(t, 0.52) * math.pi) * 10.6
        if t < 0.14:
            half_w = max(half_w, 5.2)
        if t > 0.86:
            half_w = max(half_w, 2.2)
        segs.append((x, sway, half_w, t))

    # Underwater depth shadow beneath fish
    if with_shadow:
        parts.append('<g transform="translate(5, 7)" opacity="0.16">')
        for x, y, hw, _ in segs:
            parts.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{cell*0.95:.1f}" ry="{hw:.1f}" fill="{shadow_color}"/>')
        parts.append("</g>")

    # Pectoral fins
    hx, hy, _, _ = segs[2]
    fin_wave = math.sin(phase + 0.6) * 2.2
    parts.append(
        f'<polygon points="{hx+3:.1f},{hy-6:.1f} {hx-8:.1f},{hy-20+fin_wave:.1f} {hx-15:.1f},{hy-12+fin_wave:.1f} {hx-7:.1f},{hy-5:.1f}" '
        f'fill="{fin_color}" stroke="{outline_color}" stroke-width="0.9" opacity="0.90"/>'
    )
    parts.append(
        f'<polygon points="{hx+3:.1f},{hy+6:.1f} {hx-8:.1f},{hy+20-fin_wave:.1f} {hx-15:.1f},{hy+12-fin_wave:.1f} {hx-7:.1f},{hy+5:.1f}" '
        f'fill="{fin_color}" stroke="{outline_color}" stroke-width="0.9" opacity="0.90"/>'
    )

    # Forked tail fin
    tx, ty, _, _ = segs[-1]
    tw = math.sin(phase - 4.0) * 5.8
    parts.append(
        f'<polygon points="{tx+2:.1f},{ty:.1f} {tx-16:.1f},{ty-13+tw:.1f} {tx-10:.1f},{ty+tw*0.4:.1f} {tx-16:.1f},{ty+13+tw:.1f}" '
        f'fill="{fin_color}" stroke="{outline_color}" stroke-width="0.9" opacity="0.92"/>'
    )

    # Body segments
    for i, (x, y, hw, t) in enumerate(segs):
        gx = round(x / cell) * cell
        gy = round(y / cell) * cell
        bw = max(cell, round((hw * 2) / cell) * cell)
        if i in accent_idx:
            fill = spot2_color
        elif i in pattern:
            fill = spot_color
        else:
            fill = body_color
        parts.append(
            f'<rect x="{gx - cell*0.75:.1f}" y="{gy - bw/2:.1f}" width="{cell*1.5:.1f}" height="{bw:.1f}" '
            f'rx="1.2" fill="{fill}" stroke="{outline_color}" stroke-width="0.68"/>'
        )

    # Eyes
    ex, ey, _, _ = segs[1]
    parts.append(f'<rect x="{ex+1.2:.1f}" y="{ey-5.5:.1f}" width="2.8" height="2.8" rx="0.6" fill="{eye_color}"/>')
    parts.append(f'<rect x="{ex+1.2:.1f}" y="{ey+2.7:.1f}" width="2.8" height="2.8" rx="0.6" fill="{eye_color}"/>')
    # Dorsal dots
    for i in (3, 5, 7, 9):
        rx, ry, _, _ = segs[i]
        parts.append(f'<rect x="{rx-1:.1f}" y="{ry-1:.1f}" width="2.2" height="2.2" fill="{fin_color}" opacity="0.88"/>')
    parts.append("</g>")
    return "".join(parts)


def river_stone_svg(cx: float, cy: float, rx: float, ry: float, rot: float, fill: str, hi: str, stroke: str, op: float = 0.78) -> str:
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f})" opacity="{op:.2f}">'
        f'<ellipse cx="4" cy="6" rx="{rx:.1f}" ry="{ry:.1f}" fill="#081C20" opacity="0.18"/>'
        f'<ellipse cx="0" cy="0" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
        f'<ellipse cx="{-rx*0.22:.1f}" cy="{-ry*0.24:.1f}" rx="{rx*0.42:.1f}" ry="{ry*0.26:.1f}" fill="{hi}" opacity="0.35"/>'
        f'</g>'
    )


def lily_pad_svg(cx: float, cy: float, r: float, rot: float, fill: str, stroke: str, op: float = 0.60) -> str:
    notch = 24
    a1 = math.radians(rot + notch)
    a2 = math.radians(rot + 360 - notch)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    x2, y2 = cx + r * math.cos(a2), cy + r * math.sin(a2)
    veins = []
    for k in range(5):
        ang = math.radians(rot + 75 + k * 52)
        veins.append(
            f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx+r*0.76*math.cos(ang):.1f}" '
            f'y2="{cy+r*0.76*math.sin(ang):.1f}" stroke="{stroke}" stroke-width="1.1" opacity="0.45"/>'
        )
    return (
        f'<g opacity="{op:.2f}">'
        f'<circle cx="{cx+5:.1f}" cy="{cy+7:.1f}" r="{r:.1f}" fill="#081C20" opacity="0.14"/>'
        f'<path d="M {cx:.1f} {cy:.1f} L {x1:.1f} {y1:.1f} A {r:.1f} {r:.1f} 0 1 1 {x2:.1f} {y2:.1f} Z" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="2.0"/>'
        f'{"".join(veins)}'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(3, r*0.06):.1f}" fill="{stroke}" opacity="0.65"/>'
        f'</g>'
    )


def water_lily_flower_svg(cx: float, cy: float, r: float, outer_col: str, inner_col: str, core_col: str, stroke: str, op: float = 0.90) -> str:
    """Layered blooming water lily (hoa súng) with outer & inner petals + golden center."""
    parts = [f'<g transform="translate({cx:.1f},{cy:.1f})" opacity="{op:.2f}">']
    for i in range(8):
        ang = i * 45
        parts.append(
            f'<ellipse cx="0" cy="{-r*0.58:.1f}" rx="{r*0.24:.1f}" ry="{r*0.54:.1f}" '
            f'fill="{outer_col}" stroke="{stroke}" stroke-width="0.9" transform="rotate({ang})"/>'
        )
    for i in range(8):
        ang = i * 45 + 22.5
        parts.append(
            f'<ellipse cx="0" cy="{-r*0.42:.1f}" rx="{r*0.20:.1f}" ry="{r*0.40:.1f}" '
            f'fill="{inner_col}" stroke="{stroke}" stroke-width="0.7" transform="rotate({ang})"/>'
        )
    parts.append(f'<circle cx="0" cy="0" r="{r*0.20:.1f}" fill="{core_col}" opacity="0.95"/>')
    parts.append(f'<circle cx="0" cy="0" r="{r*0.09:.1f}" fill="{outer_col}" opacity="0.6"/>')
    parts.append("</g>")
    return "".join(parts)


def make_app_pond_bg(dark: bool) -> str:
    """1080x2400 living pond with water depth, river stones, pebbles, lily pads, blossoms & 6 koi."""
    w, h = 1080, 2400
    rnd = random.Random(21 if not dark else 37)

    # Water depth pools (shallow banks -> deep calm basin)
    if not dark:
        defs = (
            '<defs>'
            '<radialGradient id="depth1" cx="50%" cy="46%" r="62%">'
            '<stop offset="0%" stop-color="#B9D6CC" stop-opacity="0.70"/>'
            '<stop offset="55%" stop-color="#CFE4DC" stop-opacity="0.32"/>'
            '<stop offset="100%" stop-color="#DCE9E3" stop-opacity="0"/>'
            '</radialGradient>'
            '<radialGradient id="depth2" cx="28%" cy="74%" r="36%">'
            '<stop offset="0%" stop-color="#9DC2B6" stop-opacity="0.45"/>'
            '<stop offset="100%" stop-color="#DCE9E3" stop-opacity="0"/>'
            '</radialGradient>'
            '<radialGradient id="depth3" cx="76%" cy="24%" r="32%">'
            '<stop offset="0%" stop-color="#A6C8BC" stop-opacity="0.40"/>'
            '<stop offset="100%" stop-color="#DCE9E3" stop-opacity="0"/>'
            '</radialGradient>'
            '</defs>'
        )
        glyph_color = "#1F4D47"
        glyph_op = 0.19
        lily_fill = "#9BC4B2"
        lily_fill2 = "#B3D6C6"
        lily_stroke = "#2F6649"
        flower_outer = "#F6E2E4"
        flower_inner = "#FFF9F4"
        flower_core = "#E8A93A"
        flower_stroke = "#B87882"
        stone_fill, stone_hi, stone_stroke = "#9CB2AA", "#DDE8E3", "#58706A"
        ripple_stroke = "#4D7972"
        shadow_color = "#0C2D2B"
    else:
        defs = (
            '<defs>'
            '<radialGradient id="depth1" cx="50%" cy="46%" r="62%">'
            '<stop offset="0%" stop-color="#050F16" stop-opacity="0.78"/>'
            '<stop offset="55%" stop-color="#091822" stop-opacity="0.40"/>'
            '<stop offset="100%" stop-color="#0B1821" stop-opacity="0"/>'
            '</radialGradient>'
            '<radialGradient id="depth2" cx="28%" cy="74%" r="36%">'
            '<stop offset="0%" stop-color="#040D13" stop-opacity="0.62"/>'
            '<stop offset="100%" stop-color="#0B1821" stop-opacity="0"/>'
            '</radialGradient>'
            '<radialGradient id="depth3" cx="76%" cy="24%" r="32%">'
            '<stop offset="0%" stop-color="#06141E" stop-opacity="0.55"/>'
            '<stop offset="100%" stop-color="#0B1821" stop-opacity="0"/>'
            '</radialGradient>'
            '</defs>'
        )
        glyph_color = "#86B8C0"
        glyph_op = 0.24
        lily_fill = "#194036"
        lily_fill2 = "#215044"
        lily_stroke = "#5CC498"
        flower_outer = "#E7CFD6"
        flower_inner = "#F8ECEE"
        flower_core = "#FFC966"
        flower_stroke = "#8E6E7B"
        stone_fill, stone_hi, stone_stroke = "#243B46", "#5E808F", "#12232B"
        ripple_stroke = "#4B7E8F"
        shadow_color = "#02080C"

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{defs}']
    # Pond water depth layers
    parts.append('<rect width="1080" height="2400" fill="url(#depth1)"/>')
    parts.append('<rect width="1080" height="2400" fill="url(#depth2)"/>')
    parts.append('<rect width="1080" height="2400" fill="url(#depth3)"/>')

    # Subtle river stones & pebble clusters along banks/corners
    stones = [
        (82, 165, 58, 38, -18), (154, 198, 28, 20, 14), (42, 232, 22, 16, 40),
        (986, 412, 64, 42, 22), (918, 466, 26, 18, -15), (1026, 488, 20, 15, 10),
        (958, 2210, 74, 48, -12), (866, 2258, 34, 24, 18), (1030, 2138, 30, 20, 32),
        (110, 2080, 56, 36, 16), (186, 2124, 26, 18, -22), (56, 2144, 22, 15, 8),
        (78, 1210, 44, 28, -28), (132, 1254, 18, 13, 12),
    ]
    for sx, sy, srx, sry, srot in stones:
        parts.append(river_stone_svg(sx, sy, srx, sry, srot, stone_fill, stone_hi, stone_stroke, 0.72 if dark else 0.68))

    # ASCII water ripples & currents
    streams = ["~~~", "≈≈", "~ ≈ ~", "· ◦ ·", "─ ~ ─", "≈ · ≈", "~"]
    for row in range(80, h - 50, 96):
        for col in range(44, w - 44, 138):
            if rnd.random() < 0.36:
                txt = rnd.choice(streams)
                fs = rnd.choice((24, 28, 32))
                jx = col + rnd.randint(-16, 16)
                jy = row + rnd.randint(-12, 12)
                parts.append(
                    f'<text x="{jx}" y="{jy}" font-family="Consolas, Menlo, monospace" '
                    f'font-size="{fs}" font-weight="600" fill="{glyph_color}" '
                    f'opacity="{glyph_op * rnd.uniform(0.65, 1.25):.2f}">{txt}</text>'
                )

    # Concentric water ripple rings
    for cx, cy, rads in (
        (260, 470, (68, 118, 170)),
        (800, 1760, (82, 138, 198)),
        (790, 740, (62, 108)),
        (270, 1540, (58, 104)),
    ):
        for idx, r in enumerate(rads):
            parts.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{ripple_stroke}" '
                f'stroke-width="1.8" stroke-dasharray="10 10" opacity="{0.34 - idx * 0.08:.2f}"/>'
            )

    # 6 distinct graceful koi fish swimming across the pond!
    if not dark:
        koi_specs = [
            # (cx, cy, scale, phase, angle, body, spot, spot2, fin, eye, outline, pattern, accent, op)
            (790, 1710, 3.25, 0.50, -140, "#FAF7F2", "#B23A1E", "#1A2E32", "#D5E5DE", "#13262A", "#2C524E", (1, 2, 3, 6, 7, 11), (), 0.78),  # Kohaku
            (295, 620, 2.85, 2.10, 26, "#18333A", "#D9562E", "#FAF7F2", "#CFE2DA", "#FAF7F2", "#13262A", (1, 2, 6, 7, 10), (4, 8), 0.74),     # Showa
            (815, 760, 2.55, 3.70, 148, "#FAF7F2", "#C98222", "#13262A", "#DDEBE5", "#13262A", "#4A6E68", (2, 3, 4, 8, 9), (), 0.70),          # Yamabuki
            (250, 1870, 2.70, 4.40, -32, "#FAF7F2", "#B23A1E", "#1D2F33", "#D8E8E1", "#13262A", "#3D615C", (1, 2, 5, 6, 10), (3, 9), 0.72),    # Sanke
            (590, 1210, 2.40, 1.30, -162, "#F6F4EF", "#B23A1E", "#13262A", "#DCEAE4", "#13262A", "#4E726D", (1, 2), (), 0.58),                 # Tancho
            (240, 1280, 2.30, 5.20, 44, "#243F45", "#F6F4EF", "#C98222", "#CFE0D9", "#FAF7F2", "#13262A", (2, 3, 7, 8), (), 0.62),             # Shiro Utsuri
        ]
    else:
        koi_specs = [
            (790, 1710, 3.25, 0.50, -140, "#EBF3EF", "#F48C64", "#132630", "#2C5868", "#0B1821", "#7AD1A6", (1, 2, 3, 6, 7, 11), (), 0.82),
            (295, 620, 2.85, 2.10, 26, "#1F3E4F", "#FF9A6E", "#EBF3EF", "#336073", "#F0F7F4", "#9AB8BE", (1, 2, 6, 7, 10), (4, 8), 0.78),
            (815, 760, 2.55, 3.70, 148, "#F2EEE5", "#F7C568", "#152936", "#315D6E", "#0B1821", "#8CB6BD", (2, 3, 4, 8, 9), (), 0.74),
            (250, 1870, 2.70, 4.40, -32, "#EBF3EF", "#F48C64", "#1B3340", "#2E5A6A", "#0B1821", "#7AD1A6", (1, 2, 5, 6, 10), (3, 9), 0.76),
            (590, 1210, 2.40, 1.30, -162, "#F2F6F4", "#F48C64", "#0B1821", "#335F70", "#0B1821", "#9AB8BE", (1, 2), (), 0.62),
            (240, 1280, 2.30, 5.20, 44, "#284B5E", "#EBF3EF", "#F7C568", "#356578", "#F0F7F4", "#9AB8BE", (2, 3, 7, 8), (), 0.68),
        ]

    for spec in koi_specs:
        cx, cy, sc, ph, ang, bc, sp, sp2, fc, ec, oc, pat, acc, op = spec
        parts.append(
            koi_svg_group(
                cx, cy, sc, ph, ang, bc, sp, sp2, fc, ec, oc,
                pattern=pat, accent_idx=acc, cell=4,
                with_ripple=True, ripple_color=ripple_stroke, ripple_op=0.40,
                opacity=op, with_shadow=True, shadow_color=shadow_color,
            )
        )

    # Layered lily pads & blooming water lilies (hoa súng) over the surface
    parts.append(lily_pad_svg(122, 326, 114, 24, lily_fill, lily_stroke, 0.56 if dark else 0.54))
    parts.append(lily_pad_svg(248, 224, 68, 148, lily_fill2, lily_stroke, 0.50))
    parts.append(water_lily_flower_svg(112, 294, 42, flower_outer, flower_inner, flower_core, flower_stroke, 0.92))

    parts.append(lily_pad_svg(956, 1986, 122, 208, lily_fill, lily_stroke, 0.56 if dark else 0.54))
    parts.append(lily_pad_svg(820, 2108, 74, 296, lily_fill2, lily_stroke, 0.50))
    parts.append(water_lily_flower_svg(948, 1952, 46, flower_outer, flower_inner, flower_core, flower_stroke, 0.92))

    parts.append(lily_pad_svg(982, 558, 78, 172, lily_fill, lily_stroke, 0.48))
    parts.append(water_lily_flower_svg(972, 540, 30, flower_outer, flower_inner, flower_core, flower_stroke, 0.88))

    parts.append(lily_pad_svg(92, 1650, 72, 55, lily_fill2, lily_stroke, 0.46))
    parts.append(water_lily_flower_svg(86, 1638, 28, flower_outer, flower_inner, flower_core, flower_stroke, 0.86))

    parts.append("</svg>")
    return "".join(parts)


def make_ripple_rule(dark: bool) -> str:
    w, h = 720, 26
    c1 = "#3F6878" if dark else "#84A39D"
    c2 = "#F48C64" if dark else "#B23A1E"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    parts.append(f'<line x1="0" y1="13" x2="{w}" y2="13" stroke="{c1}" stroke-width="1.3" stroke-dasharray="6 6" opacity="0.72"/>')
    parts.append(f'<circle cx="{w/2}" cy="13" r="3.5" fill="{c2}"/>')
    parts.append(f'<circle cx="{w/2 - 18}" cy="13" r="2" fill="{c1}" opacity="0.7"/>')
    parts.append(f'<circle cx="{w/2 + 18}" cy="13" r="2" fill="{c1}" opacity="0.7"/>')
    parts.append("</svg>")
    return "".join(parts)


def make_greeting(dark: bool) -> str:
    """Large bold twin koi for the weather/greeting card, with blossom & pebbles."""
    w, h = 720, 340
    ripple = "#5CC498" if dark else "#4D7972"
    lily_fill = "#194036" if dark else "#9BC4B2"
    lily_stroke = "#5CC498" if dark else "#2F6649"
    flower_outer = "#E7CFD6" if dark else "#F6E2E4"
    flower_inner = "#F8ECEE" if dark else "#FFF9F4"
    flower_core = "#FFC966" if dark else "#E8A93A"
    flower_stroke = "#8E6E7B" if dark else "#B87882"
    stone_fill = "#243B46" if dark else "#9CB2AA"
    stone_hi = "#5E808F" if dark else "#DDE8E3"
    stone_stroke = "#12232B" if dark else "#58706A"
    shadow_color = "#02080C" if dark else "#0C2D2B"

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    parts.append(river_stone_svg(66, 286, 46, 28, -14, stone_fill, stone_hi, stone_stroke, 0.72))
    parts.append(river_stone_svg(122, 304, 22, 14, 18, stone_fill, stone_hi, stone_stroke, 0.65))
    parts.append(lily_pad_svg(640, 82, 58, 200, lily_fill, lily_stroke, 0.70))
    parts.append(water_lily_flower_svg(634, 72, 26, flower_outer, flower_inner, flower_core, flower_stroke, 0.94))
    parts.append(lily_pad_svg(72, 84, 46, 35, lily_fill, lily_stroke, 0.62))

    if not dark:
        parts.append(
            koi_svg_group(
                268, 138, 3.65, 0.45, -16,
                "#FAF7F2", "#B23A1E", "#13262A", "#D5E5DE", "#13262A", "#2C524E",
                (1, 2, 3, 6, 7, 11), (), 4, True, ripple, 0.42, 1.0, True, shadow_color,
            )
        )
        parts.append(
            koi_svg_group(
                456, 224, 3.05, 2.25, 162,
                "#18333A", "#D9562E", "#FAF7F2", "#CFE2DA", "#FAF7F2", "#13262A",
                (1, 2, 6, 7, 10), (4, 8), 4, True, ripple, 0.36, 1.0, True, shadow_color,
            )
        )
    else:
        parts.append(
            koi_svg_group(
                268, 138, 3.65, 0.45, -16,
                "#EBF3EF", "#F48C64", "#132630", "#2C5868", "#0B1821", "#7AD1A6",
                (1, 2, 3, 6, 7, 11), (), 4, True, ripple, 0.48, 1.0, True, shadow_color,
            )
        )
        parts.append(
            koi_svg_group(
                456, 224, 3.05, 2.25, 162,
                "#1F3E4F", "#FF9A6E", "#EBF3EF", "#336073", "#F0F7F4", "#9AB8BE",
                (1, 2, 6, 7, 10), (4, 8), 4, True, ripple, 0.42, 1.0, True, shadow_color,
            )
        )
    parts.append("</svg>")
    return "".join(parts)


def make_spine_ribbon(dark: bool) -> str:
    w, h = 64, 280
    ribbon = "#F48C64" if dark else "#B23A1E"
    ink = "#1E0D07" if dark else "#FFFFFF"
    edge = "#FFC573" if dark else "#6B200E"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    parts.append(
        f'<polygon points="14,0 50,0 50,248 32,224 14,248" fill="{ribbon}" stroke="{edge}" stroke-width="2.2"/>'
    )
    parts.append(
        f'<line x1="32" y1="8" x2="32" y2="206" stroke="{ink}" stroke-width="1.4" stroke-dasharray="5 6" opacity="0.62"/>'
    )
    parts.append(f'<polygon points="32,88 40,98 32,108 24,98" fill="{ink}" opacity="0.95"/>')
    parts.append("</svg>")
    return "".join(parts)


def make_koi_frame(frame_idx: int, total: int, dark: bool) -> str:
    w, h = 256, 128
    phase = (frame_idx / total) * math.tau
    y_bob = math.sin(phase) * 5.0
    ripple = "#5CC498" if dark else "#4D7972"
    if not dark:
        koi = koi_svg_group(
            132, 64 + y_bob, 2.25, phase, math.cos(phase) * 4.5,
            "#FAF7F2", "#B23A1E", "#13262A", "#D5E5DE", "#13262A", "#2C524E",
            (1, 2, 3, 6, 7, 11), (), 4, True, ripple, 0.42, 1.0, True, "#0C2D2B",
        )
    else:
        koi = koi_svg_group(
            132, 64 + y_bob, 2.25, phase, math.cos(phase) * 4.5,
            "#EBF3EF", "#F48C64", "#132630", "#2C5868", "#0B1821", "#7AD1A6",
            (1, 2, 3, 6, 7, 11), (), 4, True, ripple, 0.48, 1.0, True, "#02080C",
        )
    dot_x = 24 + (frame_idx * 26) % 200
    dot_y = 22 + (frame_idx * 11) % 22
    glyph = ("~", "≈", "·", "◦", "-", "·", "~", ":")[frame_idx % 8]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f'<text x="{dot_x}" y="{dot_y}" font-family="Consolas, Menlo, monospace" font-size="22" '
        f'font-weight="700" fill="{ripple}" opacity="0.58">{glyph}</text>'
        f'{koi}</svg>'
    )


def make_reader_preview() -> str:
    """Clean borderless reader preview with unified sans font & no day/night clutter."""
    w, h = 480, 640
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    parts.append('<rect width="480" height="640" fill="#F6F9F7"/>')
    parts.append(
        koi_svg_group(
            406, 54, 0.98, 0.55, -8,
            "#FAF7F2", "#B23A1E", "#13262A", "#D5E5DE", "#13262A", "#2C524E",
            (1, 2, 3, 6, 7, 11), (), 4, True, "#4D7972", 0.36, 1.0, True, "#0C2D2B",
        )
    )
    parts.append('<text x="28" y="42" font-family="Segoe UI, sans-serif" font-size="11" font-weight="700" letter-spacing="1.0" fill="#B23A1E">ASCII KOI POND</text>')
    parts.append('<text x="28" y="68" font-family="Segoe UI, sans-serif" font-size="18" font-weight="700" fill="#13262A">Chương I · Mặt nước</text>')
    parts.append('<line x1="28" y1="88" x2="452" y2="88" stroke="#84A39D" stroke-width="1.2" stroke-dasharray="5 5"/>')
    lines = [
        "Buổi sáng, mặt hồ phẳng lặng như một trang",
        "giấy xanh ngọc còn đọng sương. Từng ký tự",
        "nhỏ gợn nhẹ theo nhịp thở của làn nước.",
        "",
        "Dưới tán lá súng thưa, những chú cá Koi",
        "đỏ son khẽ quẫy đuôi. Những vòng sóng",
        "mảnh tan ra rồi lặng xuống, không làm xao",
        "động nhịp đọc êm ái giữa trưa yên tĩnh.",
        "",
        "Khi đêm buông, mực nước chuyển sâu hơn,",
        "chữ sáng dịu trên nền tối để mắt được nghỉ",
        "ngơi qua từng chương truyện dài.",
    ]
    y = 148
    for ln in lines:
        if ln:
            parts.append(f'<text x="32" y="{y}" font-family="Segoe UI, sans-serif" font-size="17" fill="#13262A">{ln}</text>')
        y += 30
    parts.append('<rect x="28" y="572" width="424" height="4" rx="2" fill="#C4DBD2"/>')
    parts.append('<rect x="28" y="572" width="178" height="4" rx="2" fill="#B23A1E"/>')
    parts.append('<text x="28" y="604" font-family="Segoe UI, sans-serif" font-size="12" font-weight="600" fill="#365156">12 / 28 · 42%</text>')
    parts.append('</svg>')
    return "".join(parts)


def make_app_preview() -> str:
    w, h = 480, 854
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']
    parts.append('<rect width="480" height="854" fill="#DCE9E3"/>')
    parts.append(river_stone_svg(440, 720, 42, 26, -16, "#9CB2AA", "#DDE8E3", "#58706A", 0.72))
    parts.append(lily_pad_svg(442, 742, 52, 210, "#9BC4B2", "#2F6649", 0.62))
    parts.append(water_lily_flower_svg(432, 732, 22, "#F6E2E4", "#FFF9F4", "#E8A93A", "#B87882", 0.90))
    # Top bar
    parts.append('<rect x="0" y="0" width="480" height="72" fill="#F4F8F6"/>')
    parts.append('<line x1="0" y1="72" x2="480" y2="72" stroke="#84A39D" stroke-width="1.2"/>')
    parts.append('<text x="24" y="45" font-family="Segoe UI, sans-serif" font-size="20" font-weight="700" fill="#13262A">Pixel Koi Pond</text>')
    parts.append('<rect x="380" y="22" width="76" height="28" rx="6" fill="#B23A1E"/>')
    parts.append('<text x="418" y="41" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="13" font-weight="700" fill="#FFFFFF">v6.0</text>')

    # Greeting card with larger twin koi
    parts.append('<rect x="20" y="96" width="440" height="196" rx="12" fill="#F4F8F6" stroke="#84A39D" stroke-width="1.2"/>')
    parts.append(lily_pad_svg(414, 144, 34, 200, "#9BC4B2", "#2F6649", 0.68))
    parts.append(water_lily_flower_svg(408, 138, 16, "#F6E2E4", "#FFF9F4", "#E8A93A", "#B87882", 0.92))
    parts.append(
        koi_svg_group(
            188, 176, 2.30, 0.45, -16,
            "#FAF7F2", "#B23A1E", "#13262A", "#D5E5DE", "#13262A", "#2C524E",
            (1, 2, 3, 6, 7, 11), (), 4, True, "#4D7972", 0.40, 1.0, True, "#0C2D2B",
        )
    )
    parts.append(
        koi_svg_group(
            310, 230, 1.92, 2.25, 162,
            "#18333A", "#D9562E", "#FAF7F2", "#CFE2DA", "#FAF7F2", "#13262A",
            (1, 2, 6, 7, 10), (4, 8), 4, True, "#4D7972", 0.34, 1.0, True, "#0C2D2B",
        )
    )
    parts.append('<text x="36" y="124" font-family="Segoe UI, sans-serif" font-size="12" font-weight="600" fill="#365156">Flat · Material You · Liquid Glass</text>')

    # Chips
    for x, label, active in ((20, "Flat", True), (112, "Material You", False), (248, "Liquid Glass", False)):
        cw = 78 if label == "Flat" else 124
        fill = "#B23A1E" if active else "#CFE4D9"
        fg = "#FFFFFF" if active else "#173A2B"
        parts.append(f'<rect x="{x}" y="312" width="{cw}" height="34" rx="17" fill="{fill}" stroke="#84A39D" stroke-width="1"/>')
        parts.append(f'<text x="{x + cw/2}" y="334" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="13" font-weight="600" fill="{fg}">{label}</text>')

    # Cards
    for idx, (title, sub, prog) in enumerate((
        ("Hồ Cá Koi Mùa Hạ", "Chương 12 · 42%", 168),
        ("Hoa Súng Đêm Mưa", "Chương 08 · 71%", 284),
        ("Ghi Chép Ven Sông", "Chương 03 · 18%", 72),
    )):
        y = 370 + idx * 112
        parts.append(f'<rect x="20" y="{y}" width="440" height="96" rx="12" fill="#F4F8F6" stroke="#84A39D" stroke-width="1.1"/>')
        parts.append(f'<rect x="34" y="{y+14}" width="48" height="68" rx="6" fill="#173840"/>')
        parts.append(f'<text x="98" y="{y+36}" font-family="Segoe UI, sans-serif" font-size="16" font-weight="700" fill="#13262A">{title}</text>')
        parts.append(f'<text x="98" y="{y+58}" font-family="Segoe UI, sans-serif" font-size="12" fill="#365156">{sub}</text>')
        parts.append(f'<rect x="98" y="{y+72}" width="338" height="6" rx="3" fill="#C4DBD2"/>')
        parts.append(f'<rect x="98" y="{y+72}" width="{prog}" height="6" rx="3" fill="#B23A1E"/>')

    # Dark swatch strip
    parts.append('<rect x="20" y="720" width="440" height="46" rx="10" fill="#0B1821" stroke="#3F6878" stroke-width="1.2"/>')
    parts.append('<text x="36" y="748" font-family="Segoe UI, sans-serif" font-size="12" font-weight="600" fill="#E6F0EC">Night · #0B1821 · #F48C64 · WCAG AA ≥ 6:1</text>')

    # Bottom bar
    parts.append('<rect x="0" y="790" width="480" height="64" fill="#F4F8F6"/>')
    parts.append('<line x1="0" y1="790" x2="480" y2="790" stroke="#84A39D" stroke-width="1.2"/>')
    for i, lbl in enumerate(("Kệ sách", "Khám phá", "Koi", "Cài đặt")):
        x = 60 + i * 120
        col = "#B23A1E" if i == 0 else "#365156"
        parts.append(f'<text x="{x}" y="828" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="12" font-weight="600" fill="{col}">{lbl}</text>')
    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    print(f"Using browser: {BROWSER}")
    tasks = [
        (make_app_pond_bg(False), IMG / "pond_ascii_light_v6.png", True),
        (make_app_pond_bg(True), IMG / "pond_ascii_dark_v6.png", True),
        (make_ripple_rule(False), IMG / "ripple_rule_light_v6.png", True),
        (make_ripple_rule(True), IMG / "ripple_rule_dark_v6.png", True),
        (make_greeting(False), IMG / "koi_greeting_light_v6.png", True),
        (make_greeting(True), IMG / "koi_greeting_dark_v6.png", True),
        (make_spine_ribbon(False), IMG / "spine_ribbon_light_v6.png", True),
        (make_spine_ribbon(True), IMG / "spine_ribbon_dark_v6.png", True),
        (make_reader_preview(), OUT / "preview_reader_v6.png", False),
        (make_app_preview(), OUT / "preview_app_v6.png", False),
    ]
    for i in range(1, 9):
        tasks.append((make_koi_frame(i - 1, 8, False), IMG / f"koi_swim_v6_{i:02d}.png", True))
        tasks.append((make_koi_frame(i - 1, 8, True), IMG / f"koi_night_v6_{i:02d}.png", True))

    for svg_text, target, transparent in tasks:
        render_svg(svg_text, target, transparent=transparent)
        print(f"  {target.relative_to(ROOT)} ({target.stat().st_size // 1024} KB)")
    print(f"Generated {len(tasks)} crisp v6 procedural assets.")


if __name__ == "__main__":
    main()
