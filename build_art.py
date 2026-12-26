#!/usr/bin/env python3
"""Build the hand-drawn SVG artwork for TANGTEAMGG's GitHub profile.

Usage:
    python build_art.py

The palette and metrics helpers are shared with update_vitals.py. Every SVG is
self-contained: no external fonts, scripts, trackers or remote images.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from update_vitals import PALETTES, fetch_snapshot, write_cards


ROOT = Path(__file__).resolve().parent

EXTRA = {
    "dark": {
        "card1": "#121B2B",
        "card2": "#0B111D",
        "sheen": "#1A2539",
        "on_gold": "#10151E",
    },
    "light": {
        "card1": "#FFFCF6",
        "card2": "#F8F0E2",
        "sheen": "#FFFFFF",
        "on_gold": "#FFF9EE",
    },
}

CSS = """
.serif { font-family: Georgia, 'Times New Roman', 'Noto Serif SC', 'Songti SC', 'STSong', 'SimSun', serif; }
.cn { font-family: 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', 'Hiragino Sans GB', sans-serif; }
.cnserif { font-family: 'Noto Serif SC', 'Songti SC', 'STSong', 'SimSun', Georgia, serif; }
.mono { font-family: Consolas, 'SFMono-Regular', Menlo, 'DejaVu Sans Mono', monospace; }
.sans { font-family: 'Segoe UI', 'Helvetica Neue', 'Noto Sans', Arial, sans-serif; }
.tw { animation: twinkle 4.8s ease-in-out infinite; }
.tw2 { animation: twinkle 6.6s ease-in-out -2.1s infinite; }
.tw3 { animation: twinkle 5.7s ease-in-out -3.6s infinite; }
.glow { animation: breathe 5.5s ease-in-out infinite; }
@keyframes twinkle { 0%, 100% { opacity: .28; } 50% { opacity: 1; } }
@keyframes breathe { 0%, 100% { opacity: .45; } 50% { opacity: .85; } }
@media (prefers-reduced-motion: reduce) { .tw, .tw2, .tw3, .glow { animation: none; } }
"""


def palette(mode: str) -> dict:
    p = dict(PALETTES[mode])
    p.update(EXTRA[mode])
    return p


def star(x: float, y: float, r: float, fill: str, opacity: float = 1, cls: str = "") -> str:
    klass = f' class="{cls}"' if cls else ""
    return (
        f'<path{klass} d="M {x:.1f} {y-r:.1f} C {x+r*.18:.1f} {y-r*.2:.1f} {x+r*.2:.1f} {y-r*.18:.1f} {x+r:.1f} {y:.1f} '
        f'C {x+r*.2:.1f} {y+r*.18:.1f} {x+r*.18:.1f} {y+r*.2:.1f} {x:.1f} {y+r:.1f} '
        f'C {x-r*.18:.1f} {y+r*.2:.1f} {x-r*.2:.1f} {y+r*.18:.1f} {x-r:.1f} {y:.1f} '
        f'C {x-r*.2:.1f} {y-r*.18:.1f} {x-r*.18:.1f} {y-r*.2:.1f} {x:.1f} {y-r:.1f} Z" '
        f'fill="{fill}" opacity="{opacity}"/>'
    )


def icon(name: str, color: str, stroke: float = 1.8) -> str:
    shapes = {
        "compass": f"""
          <circle cx="0" cy="0" r="19"/>
          <path d="M 0 -13 L 6 6 L 0 13 L -6 -6 Z"/>
          <circle cx="0" cy="0" r="2.1" fill="{color}" stroke="none"/>
        """,
        "gem": """
          <path d="M -19 -3 L -10 -15 H 10 L 19 -3 L 0 18 Z"/>
          <path d="M -19 -3 H 19 M -10 -15 L -5 -3 L 0 18 M 10 -15 L 5 -3 L 0 18"/>
        """,
        "plane": """
          <path d="M -20 -15 L 22 -2 L -20 15 L -12 2 L 6 -2 L -12 -5 Z"/>
          <path d="M -12 2 L 22 -2" opacity=".55"/>
        """,
        "book": """
          <path d="M -18 -12 C -10 -15 -3 -13 0 -8 C 3 -13 10 -15 18 -12 V 13 C 10 10 3 12 0 17 C -3 12 -10 10 -18 13 Z"/>
          <path d="M 0 -8 V 17 M -12 -6 C -8 -5 -5 -4 -3 -3 M -12 -1 C -8 0 -5 1 -3 2 M 5 -3 C 8 -4 11 -5 13 -6 M 5 2 C 8 1 11 0 13 -1" opacity=".7"/>
        """,
        "terminal": """
          <rect x="-19" y="-15" width="38" height="30" rx="6"/>
          <path d="M -10 -5 L -4 1 L -10 7 M 1 7 H 10"/>
        """,
        "wave": """
          <path d="M -19 1 H -13 L -8 -12 L -2 13 L 4 -8 L 8 4 H 19"/>
          <circle cx="-19" cy="1" r="1.8" fill="currentColor" stroke="none"/>
          <circle cx="19" cy="4" r="1.8" fill="currentColor" stroke="none"/>
        """,
    }
    return (
        f'<g fill="none" stroke="{color}" color="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{shapes[name]}</g>'
    )


def hero(mode: str) -> str:
    p = palette(mode)
    u = "d" if mode == "dark" else "l"
    dark = mode == "dark"
    cx, cy = 964.0, 222.0
    deep_glow = 0.20 if dark else 0.38
    mid_glow = 0.085 if dark else 0.16
    star_specs = [
        (716, 82, 4.2, "tw", 0.88, "star"),
        (1130, 70, 5.0, "tw2", 0.86, "star"),
        (1122, 386, 3.5, "tw3", 0.6, "star"),
        (718, 360, 3.0, "tw2", 0.55, "star"),
        (1171, 264, 2.0, "tw", 0.6, "dot"),
        (779, 46, 1.7, "tw3", 0.5, "dot"),
        (1026, 429, 2.1, "tw", 0.55, "dot"),
        (694, 214, 1.6, "tw2", 0.46, "dot"),
        (738, 132, 1.5, "tw3", 0.43, "dot"),
        (1104, 428, 1.6, "tw2", 0.5, "dot"),
        (800, 398, 1.4, "tw", 0.4, "dot"),
        (1154, 178, 1.4, "tw3", 0.5, "dot"),
        (646, 62, 1.3, "tw", 0.38, "dot"),
        (1160, 322, 1.1, "tw2", 0.33, "dot"),
    ]
    stars = []
    for x, y, r, cls, opacity, kind in star_specs:
        if kind == "star":
            stars.append(star(x, y, r, p["accent"], opacity, cls))
        else:
            stars.append(
                f'<circle class="{cls}" cx="{x}" cy="{y}" r="{r}" fill="{p["accent"]}" opacity="{opacity}"/>'
            )

    ticks = []
    for i in range(48):
        deg = i * 7.5
        rad = math.radians(deg)
        major = i % 4 == 0
        r1 = 156 if major else 161
        r2 = 168
        x1, y1 = cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)
        x2, y2 = cx + r2 * math.cos(rad), cy + r2 * math.sin(rad)
        op = 0.62 if major else 0.32
        sw = 1.5 if major else 1.0
        ticks.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{p["accent"]}" stroke-width="{sw}" opacity="{op}"/>'
        )

    chips = []
    chip_data = [("EST. 2026", 76, 108), ("OPEN SOURCE", 196, 130), ("ALWAYS CURIOUS", 338, 152)]
    for label, x, width in chip_data:
        chips.append(
            f'<rect x="{x}" y="372" width="{width}" height="32" rx="16" fill="{p["accent"]}" fill-opacity=".07" stroke="{p["accent"]}" stroke-opacity=".30" stroke-width="1"/>'
        )
        chips.append(
            f'<text x="{x + width / 2:.1f}" y="392.5" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="1.4" fill="{p["accent"]}">{label}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="460" viewBox="0 0 1200 460" role="img" aria-labelledby="title desc">
  <title id="title">TANGTEAMGG · 在代码与想象之间，建造自己的光。</title>
  <desc id="desc">个人主页主视觉：@tangteamgg，数字花园，自 2026 年起。A small universe, built one commit at a time. 画面右侧是一枚镌刻着 T 的金色星盘，被轨道、刻度与微光环绕。</desc>
  <defs>
    <linearGradient id="bg{u}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['bg1']}"/>
      <stop offset=".56" stop-color="{p['bg1']}"/>
      <stop offset="1" stop-color="{p['bg2']}"/>
    </linearGradient>
    <radialGradient id="halo{u}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{p['glow']}" stop-opacity="{deep_glow}"/>
      <stop offset=".52" stop-color="{p['glow']}" stop-opacity="{mid_glow}"/>
      <stop offset="1" stop-color="{p['glow']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cool{u}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{p['accent2']}" stop-opacity="{'.10' if dark else '.15'}"/>
      <stop offset="1" stop-color="{p['accent2']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="core{u}" cx="50%" cy="35%" r="75%">
      <stop offset="0" stop-color="{p['gold2']}" stop-opacity="{'.10' if dark else '.10'}"/>
      <stop offset="1" stop-color="{p['accent']}" stop-opacity=".02"/>
    </radialGradient>
    <linearGradient id="gold{u}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{p['gold2']}"/>
      <stop offset="1" stop-color="{p['gold1']}"/>
    </linearGradient>
    <linearGradient id="frame{u}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['accent']}" stop-opacity=".48"/>
      <stop offset=".5" stop-color="{p['line']}" stop-opacity=".55"/>
      <stop offset="1" stop-color="{p['accent2']}" stop-opacity=".25"/>
    </linearGradient>
    <linearGradient id="sweep{u}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{p['accent']}" stop-opacity=".58"/>
      <stop offset="1" stop-color="{p['line']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="clip{u}"><rect width="1200" height="460" rx="24"/></clipPath>
    <style><![CDATA[{CSS}]]></style>
  </defs>
  <g clip-path="url(#clip{u})">
    <rect width="1200" height="460" fill="url(#bg{u})"/>
    <circle cx="{cx}" cy="{cy}" r="308" fill="url(#halo{u})"/>
    <circle cx="1084" cy="354" r="210" fill="url(#cool{u})"/>
    <circle cx="120" cy="430" r="260" fill="url(#cool{u})" opacity=".45"/>
    <path d="M -40 460 C 200 420 322 460 552 460" fill="none" stroke="{p['line']}" stroke-opacity=".25" stroke-width="1"/>
    <path d="M 0 430 C 240 390 430 438 660 420" fill="none" stroke="{p['line']}" stroke-opacity=".18" stroke-width="1"/>

    {''.join(stars)}

    <!-- Right: the inner compass -->
    <g>
      <line x1="{cx-190}" y1="{cy}" x2="{cx+190}" y2="{cy}" stroke="{p['line']}" stroke-opacity=".55" stroke-width="1" stroke-dasharray="2 7"/>
      <line x1="{cx}" y1="{cy-186}" x2="{cx}" y2="{cy+186}" stroke="{p['line']}" stroke-opacity=".55" stroke-width="1" stroke-dasharray="2 7"/>
      <circle cx="{cx}" cy="{cy}" r="170" fill="none" stroke="{p['accent']}" stroke-opacity=".52" stroke-width="1.2" stroke-dasharray="1.5 9.5" stroke-linecap="round"/>
      {''.join(ticks)}
      <circle cx="{cx}" cy="{cy}" r="154" fill="none" stroke="{p['accent']}" stroke-opacity=".33" stroke-width="1.1"/>
      <circle cx="{cx}" cy="{cy}" r="124" fill="none" stroke="{p['line']}" stroke-opacity=".9" stroke-width="1.1"/>
      <circle cx="{cx}" cy="{cy}" r="90" fill="url(#core{u})" stroke="{p['accent']}" stroke-opacity=".45" stroke-width="1.2"/>
      <g>
        <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="72s" repeatCount="indefinite"/>
        <circle cx="{cx}" cy="{cy}" r="140" fill="none" stroke="{p['accent']}" stroke-opacity=".58" stroke-width="1.5" stroke-dasharray="1.5 9" stroke-linecap="round"/>
      </g>
      <g>
        <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="30s" repeatCount="indefinite"/>
        <circle cx="{cx}" cy="{cy-154}" r="13" fill="{p['accent']}" opacity=".13" class="glow"/>
        <circle cx="{cx}" cy="{cy-154}" r="4.8" fill="{p['accent_hi'] if dark else p['accent']}"/>
      </g>
      <g>
        <animateTransform attributeName="transform" type="rotate" from="150 {cx} {cy}" to="510 {cx} {cy}" dur="42s" repeatCount="indefinite"/>
        <circle cx="{cx}" cy="{cy-124}" r="10" fill="{p['accent2']}" opacity=".13" class="glow"/>
        <circle cx="{cx}" cy="{cy-124}" r="3.8" fill="{p['accent2']}"/>
      </g>
      <circle cx="{cx}" cy="{cy-170}" r="2.2" fill="{p['accent']}" opacity=".75"/>
      <circle cx="{cx+170}" cy="{cy}" r="2.2" fill="{p['accent']}" opacity=".5"/>
      <circle cx="{cx}" cy="{cy+170}" r="2.2" fill="{p['accent']}" opacity=".5"/>
      <circle cx="{cx-170}" cy="{cy}" r="2.2" fill="{p['accent']}" opacity=".5"/>
      {star(cx-154, cy-66, 5.0, p['accent2'], .78, 'tw3')}
      {star(cx+122, cy+96, 4.2, p['accent'], .7, 'tw')}
      {star(cx+44, cy-158, 3.3, p['accent'], .7, 'tw2')}
      <text x="{cx}" y="261" text-anchor="middle" class="serif" font-size="132" fill="url(#gold{u})">T</text>
      <text x="{cx}" y="300" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="2.3" fill="{p['muted']}">ORIGIN · 01</text>
    </g>

    <!-- Left: typographic masthead -->
    <g>
      <line x1="76" y1="68" x2="103" y2="68" stroke="{p['accent']}" stroke-width="1.5"/>
      <circle cx="112" cy="68" r="2" fill="{p['accent2']}"/>
      <text x="126" y="72" class="mono" font-size="11" letter-spacing="2.25">
        <tspan fill="{p['accent']}">@TANGTEAMGG</tspan><tspan fill="{p['muted']}"> / PERSONAL TRANSMISSION</tspan>
      </text>

      <text x="72" y="188" class="serif" font-size="126" letter-spacing="8" fill="{p['ink']}">TANG</text>
      <line x1="506" y1="97" x2="506" y2="188" stroke="{p['line']}" stroke-width="1"/>
      <circle cx="506" cy="92" r="2.2" fill="{p['accent']}"/>
      <text x="530" y="148" class="sans" font-size="26" font-weight="600" letter-spacing="11" fill="{p['ink']}">TEAMGG</text>
      <text x="531" y="177" class="mono" font-size="10.5" letter-spacing="2.2">
        <tspan fill="{p['accent']}">DIGITAL GARDEN</tspan><tspan fill="{p['muted']}"> / EST. 2026</tspan>
      </text>

      <line x1="76" y1="224" x2="640" y2="224" stroke="{p['line']}" stroke-width="1" opacity=".9"/>
      <line x1="76" y1="224" x2="160" y2="224" stroke="url(#sweep{u})" stroke-width="1.8"/>

      <text x="76" y="281" class="cn" font-size="30" font-weight="500" letter-spacing=".8" fill="{p['ink']}">在代码与想象之间，建造自己的<tspan fill="{p['accent']}">光</tspan>。</text>
      <text x="79" y="321" class="mono" font-size="11.2" letter-spacing="2.45" fill="{p['muted']}">A SMALL UNIVERSE, BUILT ONE COMMIT AT A TIME.</text>
      {''.join(chips)}
    </g>

    <rect x="1" y="1" width="1198" height="458" rx="23.5" fill="none" stroke="url(#frame{u})" stroke-width="1.2"/>
  </g>
</svg>
"""


def ribbon(mode: str) -> str:
    p = palette(mode)
    u = mode[0]
    phrases = ["STAY CURIOUS", "MAKE IT REAL", "LESS, BUT BETTER", "KEEP SHIPPING"]
    pieces = []
    for i, phrase in enumerate(phrases):
        pieces.append(f'<tspan fill="{p["accent"]}">{phrase}</tspan>')
        if i < len(phrases) - 1:
            pieces.append(f'<tspan fill="{p["accent2"]}" opacity=".8">&#160;&#160;✦&#160;&#160;</tspan>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="58" viewBox="0 0 1200 58" role="img" aria-labelledby="title">
  <title id="title">STAY CURIOUS ✦ MAKE IT REAL ✦ LESS, BUT BETTER ✦ KEEP SHIPPING</title>
  <defs>
    <style><![CDATA[.r {{ font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; font-size: 12.5px; font-weight: 600; letter-spacing: 3px; }}]]></style>
  </defs>
  <line x1="28" y1="1" x2="1172" y2="1" stroke="{p['line']}" stroke-opacity=".65" stroke-width="1"/>
  <line x1="28" y1="57" x2="1172" y2="57" stroke="{p['line']}" stroke-opacity=".65" stroke-width="1"/>
  <line x1="132" y1="29" x2="212" y2="29" stroke="{p['accent']}" stroke-opacity=".45" stroke-width="1"/>
  <line x1="988" y1="29" x2="1068" y2="29" stroke="{p['accent']}" stroke-opacity=".45" stroke-width="1"/>
  <text x="600" y="34" text-anchor="middle" class="r">{''.join(pieces)}</text>
  <circle cx="222" cy="29" r="2" fill="{p['accent']}" opacity=".7"/>
  <circle cx="978" cy="29" r="2" fill="{p['accent']}" opacity=".7"/>
</svg>
"""


def principles(mode: str) -> str:
    p = palette(mode)
    u = mode[0]
    data = [
        ("compass", "01 / STAY CURIOUS", "保持好奇", ["先理解，再优化。对世界多问一步，", "答案就会更深一层。"]),
        ("plane", "02 / MAKE IT REAL", "把手弄脏", ["再好的想法，也要经过原型的检验。", "先做出来，再把它做好。"]),
        ("gem", "03 / LESS, BUT BETTER", "少即是多", ["删去多余的装饰，直到每个像素、", "每一行代码都有存在的理由。"]),
        ("book", "04 / KEEP SHIPPING", "长期主义", ["不追求一夜惊艳，只愿每天都比", "昨天更完整一点。"]),
    ]
    cards = []
    for index, (icon_name, kicker, title, lines) in enumerate(data):
        x = 36 if index % 2 == 0 else 612
        y = 28 if index < 2 else 264
        w, h = 552, 216
        tx, ty = x + 28, y + 34
        cards.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="url(#card{u})" stroke="{p["line_soft"]}" stroke-width="1.2"/>'
        )
        cards.append(
            f'<text x="{x + w - 28}" y="{y + 81}" text-anchor="end" class="serif" font-size="68" fill="{p["accent"]}" opacity=".12">{index + 1:02d}</text>'
        )
        cards += [
            f'<rect x="{tx}" y="{ty}" width="68" height="68" rx="19" fill="{p["accent"]}" fill-opacity=".075" stroke="{p["accent"]}" stroke-opacity=".30" stroke-width="1.1"/>',
            f'<g transform="translate({tx + 34},{ty + 34})">{icon(icon_name, p["accent"])}</g>',
            f'<text x="{x + 116}" y="{y + 58}" class="mono" font-size="11" letter-spacing="2.1" fill="{p["accent"]}">{kicker}</text>',
            f'<text x="{x + 116}" y="{y + 103}" class="cn" font-size="28" font-weight="600" letter-spacing=".7" fill="{p["ink"]}">{title}</text>',
            f'<text x="{x + 116}" y="{y + 143}" class="cn" font-size="15.5" fill="{p["soft"]}">{lines[0]}</text>',
            f'<text x="{x + 116}" y="{y + 170}" class="cn" font-size="15.5" fill="{p["soft"]}">{lines[1]}</text>',
            star(x + w - 35, y + h - 34, 4.2, p["accent"], .55),
        ]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="512" viewBox="0 0 1200 512" role="img" aria-labelledby="title desc">
  <title id="title">四条工作信条 · Operating Principles</title>
  <desc id="desc">01 保持好奇 Stay curious：先理解，再优化。对世界多问一步，答案就会更深一层。02 把手弄脏 Make it real：再好的想法，也要经过原型的检验。先做出来，再把它做好。03 少即是多 Less, but better：删去多余的装饰，直到每个像素、每一行代码都有存在的理由。04 长期主义 Keep shipping：不追求一夜惊艳，只愿每天都比昨天更完整一点。</desc>
  <defs>
    <linearGradient id="card{u}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['card1']}"/>
      <stop offset="1" stop-color="{p['card2']}"/>
    </linearGradient>
    <style><![CDATA[{CSS}]]></style>
  </defs>
  {''.join(cards)}
</svg>
"""


def now(mode: str) -> str:
    p = palette(mode)
    u = mode[0]
    data = [
        (
            "book", p["accent"], "INPUT / 输入", "SIGNAL 01", "保持好奇",
            ["读书、拆解好作品，也向每一个", "有趣的人学习。"], "ALWAYS ON",
        ),
        (
            "terminal", p["accent2"], "OUTPUT / 输出", "SIGNAL 02", "把想法做成原型",
            ["写代码、做实验，在真实反馈里", "持续迭代。"], "ITERATING",
        ),
        (
            "wave", p["accent"], "RHYTHM / 节奏", "SIGNAL 03", "公开构建",
            ["记录过程，让每一步有迹可循，", "也让同行的人找到你。"], "IN PUBLIC",
        ),
    ]
    cards = []
    for col, (icon_name, color, kicker, signal, title, lines, status) in enumerate(data):
        x = 40 + col * 384
        y = 6
        w, h = 352, 314
        cards += [
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="url(#card{u})" stroke="{p["line_soft"]}" stroke-width="1.2"/>',
            f'<rect x="{x + 28}" y="{y + 30}" width="52" height="52" rx="16" fill="{color}" fill-opacity=".08" stroke="{color}" stroke-opacity=".34" stroke-width="1.1"/>',
            f'<g transform="translate({x + 54},{y + 56}) scale(.88)">{icon(icon_name, color, 1.9)}</g>',
            f'<text x="{x + 96}" y="{y + 49}" class="mono" font-size="11.2" letter-spacing="1.7" fill="{color}">{kicker}</text>',
            f'<text x="{x + 96}" y="{y + 70}" class="mono" font-size="9.3" letter-spacing="1.55" fill="{p["muted"]}">{signal} · LIVE</text>',
            f'<text x="{x + 28}" y="{y + 136}" class="cn" font-size="26" font-weight="600" letter-spacing=".5" fill="{p["ink"]}">{title}</text>',
            f'<text x="{x + 28}" y="{y + 174}" class="cn" font-size="15.5" fill="{p["soft"]}">{lines[0]}</text>',
            f'<text x="{x + 28}" y="{y + 201}" class="cn" font-size="15.5" fill="{p["soft"]}">{lines[1]}</text>',
            f'<rect x="{x + 28}" y="{y + 248}" width="126" height="30" rx="15" fill="{color}" fill-opacity=".07" stroke="{color}" stroke-opacity=".32" stroke-width="1"/>',
            f'<circle class="glow" cx="{x + 46}" cy="{y + 263}" r="3.2" fill="{color}"/>',
            f'<text x="{x + 58}" y="{y + 267.5}" class="mono" font-size="10" letter-spacing="1.3" fill="{color}">{status}</text>',
            f'<path d="M {x + 302} {y + 26} A 28 28 0 0 1 {x + 330} {y + 54}" fill="none" stroke="{color}" stroke-opacity=".28" stroke-width="1.1" stroke-linecap="round"/>',
            f'<circle cx="{x + 302}" cy="{y + 26}" r="2" fill="{color}" opacity=".6"/>',
        ]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="332" viewBox="0 0 1200 332" role="img" aria-labelledby="title desc">
  <title id="title">此刻 · Now / In Motion</title>
  <desc id="desc">三个持续运行的频道。输入 Input：保持好奇，读书、拆解好作品，也向每一个有趣的人学习，Always on。输出 Output：把想法做成原型，写代码、做实验，在真实反馈里持续迭代，Iterating。节奏 Rhythm：公开构建，记录过程，让每一步都有迹可循，也让同行的人找到你，In public。</desc>
  <defs>
    <linearGradient id="card{u}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['card1']}"/>
      <stop offset="1" stop-color="{p['card2']}"/>
    </linearGradient>
    <style><![CDATA[{CSS}]]></style>
  </defs>
  {''.join(cards)}
</svg>
"""


def cta(mode: str) -> str:
    p = palette(mode)
    u = mode[0]
    dark = mode == "dark"
    fg = p["on_gold"] if dark else "#F8F2E6"
    star_color = fg
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="520" height="82" viewBox="0 0 520 82" role="img" aria-labelledby="title">
  <title id="title">留下一束信号 · Leave a signal</title>
  <defs>
    <linearGradient id="pill{u}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{'#F1D5A0' if dark else '#1F2B39'}"/>
      <stop offset="1" stop-color="{'#CFA059' if dark else '#101823'}"/>
    </linearGradient>
    <style><![CDATA[{CSS}]]></style>
  </defs>
  <rect x="1" y="2" width="518" height="76" rx="38" fill="url(#pill{u})" stroke="{'#FBE7C0' if dark else p['accent']}" stroke-opacity="{'.55' if dark else '.55'}" stroke-width="1.2"/>
  {star(63, 40, 6.2, star_color, .8)}
  <text x="88" y="48.5" class="cn" font-size="23" font-weight="600" letter-spacing="1" fill="{fg}">留下一束信号</text>
  <line x1="246" y1="29" x2="246" y2="51" stroke="{fg}" stroke-opacity=".28" stroke-width="1"/>
  <text x="263" y="47.5" class="mono" font-size="10.5" letter-spacing="1.8" fill="{fg}">LEAVE A SIGNAL</text>
  <circle cx="450" cy="40" r="20" fill="{fg}" fill-opacity=".12"/>
  <path d="M 442 40 H 458 M 451 33 L 458 40 L 451 47" fill="none" stroke="{fg}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def footer(mode: str) -> str:
    p = palette(mode)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="172" viewBox="0 0 1200 172" role="img" aria-labelledby="title">
  <title id="title">STAY CURIOUS. KEEP BUILDING. © 2026 TANGTEAMGG</title>
  <defs><style><![CDATA[{CSS}]]></style></defs>
  <line x1="52" y1="18" x2="1148" y2="18" stroke="{p['accent']}" stroke-opacity=".32" stroke-width="1"/>
  <line x1="52" y1="18" x2="196" y2="18" stroke="{p['accent']}" stroke-opacity=".8" stroke-width="1.4"/>
  <line x1="1004" y1="18" x2="1148" y2="18" stroke="{p['accent']}" stroke-opacity=".8" stroke-width="1.4"/>
  <circle cx="600" cy="48" r="23" fill="{p['card1']}" stroke="{p['accent']}" stroke-opacity=".45" stroke-width="1.2"/>
  <text x="600" y="57" text-anchor="middle" class="serif" font-size="27" fill="{p['accent']}">T</text>
  <line x1="476" y1="48" x2="557" y2="48" stroke="{p['line']}" stroke-width="1" opacity=".9"/>
  <line x1="643" y1="48" x2="724" y2="48" stroke="{p['line']}" stroke-width="1" opacity=".9"/>
  {star(458, 48, 3.8, p['accent'], .65, 'tw')}
  {star(742, 48, 3.8, p['accent2'], .65, 'tw2')}
  <text x="600" y="109" text-anchor="middle" class="serif" font-size="25" letter-spacing="4.6" fill="{p['ink']}">STAY CURIOUS. KEEP BUILDING.</text>
  <text x="600" y="137" text-anchor="middle" class="mono" font-size="10" letter-spacing="2.1" fill="{p['muted']}">© 2026 TANGTEAMGG / DESIGNED AND BUILT IN PUBLIC</text>
  <line x1="546" y1="155" x2="566" y2="155" stroke="{p['accent']}" stroke-opacity=".6" stroke-width="1"/>
  {star(600, 155, 3.2, p['accent'], .7)}
  <line x1="634" y1="155" x2="654" y2="155" stroke="{p['accent']}" stroke-opacity=".6" stroke-width="1"/>
</svg>
"""


def main() -> int:
    for mode in ("dark", "light"):
        (ROOT / f"hero-{mode}.svg").write_text(hero(mode), encoding="utf-8", newline="\n")
        (ROOT / f"ribbon-{mode}.svg").write_text(ribbon(mode), encoding="utf-8", newline="\n")
        (ROOT / f"principles-{mode}.svg").write_text(principles(mode), encoding="utf-8", newline="\n")
        (ROOT / f"now-{mode}.svg").write_text(now(mode), encoding="utf-8", newline="\n")
        (ROOT / f"cta-{mode}.svg").write_text(cta(mode), encoding="utf-8", newline="\n")
        (ROOT / f"footer-{mode}.svg").write_text(footer(mode), encoding="utf-8", newline="\n")
    try:
        snapshot = fetch_snapshot()
        write_cards(snapshot)
        print("vitals refreshed from live GitHub data")
    except Exception as exc:
        print(f"warning: vitals not refreshed ({exc})", file=sys.stderr)
    print("artwork written to", ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
