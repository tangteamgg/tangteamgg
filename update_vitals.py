#!/usr/bin/env python3
"""Refresh the hand-built GitHub vitals cards.

The script uses only the Python standard library. In GitHub Actions it reads
live data through the GraphQL API; locally it falls back to the public REST API.
It writes vitals-dark.svg and vitals-light.svg next to this file.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parent
W = 1200
H = 552
WEEKS = 26

PALETTES = {
    "dark": {
        "bg1": "#080B12",
        "bg2": "#0D1522",
        "ink": "#F3EEE3",
        "soft": "#C6C8CE",
        "muted": "#8F9BAD",
        "accent": "#E5BF80",
        "accent_hi": "#F6D9A5",
        "accent2": "#70D6C2",
        "line": "#2A3546",
        "line_soft": "#1B2635",
        "glow": "#E5BF80",
        "glow2": "#70D6C2",
        "bar": "#172233",
        "empty": "#243044",
        "gold1": "#8E6635",
        "gold2": "#F0CB8A",
    },
    "light": {
        "bg1": "#FBF6EC",
        "bg2": "#F1E8D8",
        "ink": "#17212B",
        "soft": "#47515D",
        "muted": "#6E6A5F",
        "accent": "#8F5D20",
        "accent_hi": "#B37C36",
        "accent2": "#167A70",
        "line": "#D4C7AF",
        "line_soft": "#E3D8C4",
        "glow": "#E4C487",
        "glow2": "#7CC9BB",
        "bar": "#EDE1CC",
        "empty": "#DED2BD",
        "gold1": "#8E5B23",
        "gold2": "#CB9A59",
    },
}

LANGUAGE_FALLBACK_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Rust": "#DEA584",
    "Go": "#00ADD8",
    "C++": "#F34B7D",
    "C": "#555555",
    "Java": "#B07219",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Shell": "#89E051",
    "Jupyter Notebook": "#DA5B0B",
    "Vue": "#41B883",
    "Svelte": "#FF3E00",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
}


def _headers(token: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "tangteamgg-profile-vitals",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _request_json(url: str, token: str | None = None, payload: dict | None = None):
    data = None
    headers = _headers(token)
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def _fmt_number(value: int) -> str:
    value = max(0, int(value))
    return f"{value:02d}" if value < 100 else str(value)


def _week_window(now: datetime | None = None):
    """Return the Monday that opens the 26-week window and the current UTC day."""
    now = now or datetime.now(timezone.utc)
    today = now.date()
    monday = today - timedelta(days=today.weekday())
    start = monday - timedelta(weeks=WEEKS - 1)
    return start, today


def fetch_graphql(owner: str, token: str, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    start, _ = _week_window(now)
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        login
        followers { totalCount }
        repositories(
          privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false,
          first: 100, orderBy: {field: UPDATED_AT, direction: DESC}
        ) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 12, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name color } }
            }
          }
        }
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            weeks {
              contributionDays { date contributionCount }
            }
          }
        }
      }
    }
    """
    variables = {
        "login": owner,
        "from": start.isoformat() + "T00:00:00Z",
        "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    result = _request_json(
        "https://api.github.com/graphql",
        token,
        {"query": query, "variables": variables},
    )
    if result.get("errors"):
        raise RuntimeError("; ".join(str(e.get("message", e)) for e in result["errors"]))
    user = result["data"]["user"]
    if not user:
        raise RuntimeError(f"GitHub user {owner!r} was not found")

    repos = user["repositories"]["nodes"]
    stars = sum(int(repo.get("stargazerCount") or 0) for repo in repos)
    language_sizes: dict[str, int] = defaultdict(int)
    language_colors: dict[str, str] = {}
    for repo in repos:
        for edge in (repo.get("languages") or {}).get("edges", []):
            name = (edge.get("node") or {}).get("name")
            if not name:
                continue
            language_sizes[name] += int(edge.get("size") or 0)
            language_colors[name] = (edge.get("node") or {}).get("color") or ""

    buckets = [0] * WEEKS
    calendar = user["contributionsCollection"]["contributionCalendar"]
    for week in calendar.get("weeks", []):
        for day in week.get("contributionDays", []):
            try:
                day_value = date.fromisoformat(day["date"][:10])
            except (ValueError, KeyError):
                continue
            index = (day_value - start).days // 7
            if 0 <= index < WEEKS:
                buckets[index] += int(day.get("contributionCount") or 0)

    total_size = sum(language_sizes.values())
    languages = [
        {
            "name": name,
            "pct": (size * 100.0 / total_size) if total_size else 0.0,
            "color": language_colors.get(name, ""),
        }
        for name, size in sorted(language_sizes.items(), key=lambda item: -item[1])[:4]
    ]
    return {
        "owner": owner,
        "contributions": sum(buckets),
        "repositories": int(user["repositories"]["totalCount"]),
        "stars": stars,
        "followers": int(user["followers"]["totalCount"]),
        "weeks": buckets,
        "languages": languages,
        "updated": now.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "GitHub GraphQL",
    }


def fetch_rest(owner: str, token: str | None = None, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    start, _ = _week_window(now)
    user = _request_json(f"https://api.github.com/users/{urllib.parse.quote(owner)}", token)
    repos = _request_json(
        f"https://api.github.com/users/{urllib.parse.quote(owner)}/repos"
        "?per_page=100&type=owner&sort=updated",
        token,
    )
    repos = [r for r in repos if not r.get("fork") and not r.get("private")]
    stars = sum(int(repo.get("stargazers_count") or 0) for repo in repos)
    language_sizes: dict[str, int] = defaultdict(int)
    buckets = [0] * WEEKS
    since = start.isoformat() + "T00:00:00Z"

    for repo in repos:
        full_name = repo["full_name"]
        try:
            languages = _request_json(f"https://api.github.com/repos/{full_name}/languages", token)
            for name, size in (languages or {}).items():
                language_sizes[name] += int(size or 0)
        except urllib.error.HTTPError:
            pass
        try:
            commits = _request_json(
                f"https://api.github.com/repos/{full_name}/commits"
                f"?author={urllib.parse.quote(owner)}&since={urllib.parse.quote(since)}&per_page=100",
                token,
            )
            for commit in commits or []:
                raw_date = (
                    ((commit.get("commit") or {}).get("author") or {}).get("date")
                    or ((commit.get("commit") or {}).get("committer") or {}).get("date")
                )
                if not raw_date:
                    continue
                try:
                    stamp = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
                except ValueError:
                    continue
                if stamp.tzinfo is None:
                    stamp = stamp.replace(tzinfo=timezone.utc)
                index = (stamp.astimezone(timezone.utc).date() - start).days // 7
                if 0 <= index < WEEKS:
                    buckets[index] += 1
        except urllib.error.HTTPError:
            # Empty repositories return a 409; protected branches may return 403.
            pass

    total_size = sum(language_sizes.values())
    languages = [
        {
            "name": name,
            "pct": (size * 100.0 / total_size) if total_size else 0.0,
            "color": LANGUAGE_FALLBACK_COLORS.get(name, ""),
        }
        for name, size in sorted(language_sizes.items(), key=lambda item: -item[1])[:4]
    ]
    return {
        "owner": owner,
        "contributions": sum(buckets),
        "repositories": len(repos),
        "stars": stars,
        "followers": int(user.get("followers") or 0),
        "weeks": buckets,
        "languages": languages,
        "updated": now.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "GitHub REST",
    }


def fetch_snapshot(owner: str | None = None, now: datetime | None = None) -> dict:
    owner = owner or os.getenv("GITHUB_REPOSITORY_OWNER") or "tangteamgg"
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if token:
        try:
            return fetch_graphql(owner, token, now=now)
        except Exception as exc:  # The public REST fallback keeps the card alive.
            print(f"GraphQL unavailable, falling back to REST: {exc}", file=sys.stderr)
    return fetch_rest(owner, token, now=now)


def _css(mode: str) -> str:
    return f"""
    .serif {{ font-family: Georgia, 'Times New Roman', 'Noto Serif SC', 'Songti SC', 'STSong', 'SimSun', serif; }}
    .cn {{ font-family: 'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', 'Hiragino Sans GB', sans-serif; }}
    .cnserif {{ font-family: 'Noto Serif SC', 'Songti SC', 'STSong', 'SimSun', Georgia, serif; }}
    .mono {{ font-family: Consolas, 'SFMono-Regular', Menlo, 'DejaVu Sans Mono', monospace; }}
    .pulse {{ animation: pulse 3.6s ease-in-out infinite; }}
    @keyframes pulse {{ 0%,100% {{ opacity:.35; }} 50% {{ opacity:1; }} }}
    @media (prefers-reduced-motion: reduce) {{ .pulse {{ animation:none; }} }}
    """


def _vignette(p: dict, uid: str) -> str:
    return f"""
    <radialGradient id="glowA{uid}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{p['glow']}" stop-opacity=".16"/>
      <stop offset="1" stop-color="{p['glow']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowB{uid}" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="{p['glow2']}" stop-opacity=".10"/>
      <stop offset="1" stop-color="{p['glow2']}" stop-opacity="0"/>
    </radialGradient>
    """


def _star(x: float, y: float, r: float, fill: str, opacity: float = 1) -> str:
    return (
        f'<path d="M {x:.1f} {y-r:.1f} C {x+r*.18:.1f} {y-r*.2:.1f} {x+r*.2:.1f} {y-r*.18:.1f} {x+r:.1f} {y:.1f} '
        f'C {x+r*.2:.1f} {y+r*.18:.1f} {x+r*.18:.1f} {y+r*.2:.1f} {x:.1f} {y+r:.1f} '
        f'C {x-r*.18:.1f} {y+r*.2:.1f} {x-r*.2:.1f} {y+r*.18:.1f} {x-r:.1f} {y:.1f} '
        f'C {x-r*.2:.1f} {y-r*.18:.1f} {x-r*.18:.1f} {y-r*.2:.1f} {x:.1f} {y-r:.1f} Z" '
        f'fill="{fill}" opacity="{opacity}"/>'
    )


def _pulse_chart(snapshot: dict, p: dict, uid: str = "") -> str:
    weeks = list(snapshot.get("weeks") or [0] * WEEKS)
    # Pad older weeks on the left; keep the most recent WEEKS values.
    weeks = ([0] * WEEKS + weeks)[-WEEKS:]
    maximum = max(weeks) or 1
    x0, bar_w, step, base = 52.0, 18.0, 24.6, 459.0
    parts = [
        f'<line x1="52" y1="{base+1}" x2="688" y2="{base+1}" stroke="{p["line"]}" stroke-width="1"/>'
    ]
    for index, value in enumerate(weeks):
        x = x0 + index * step
        if value <= 0:
            parts.append(
                f'<rect x="{x:.1f}" y="{base-2:.1f}" width="{bar_w:.1f}" height="2" rx="1" fill="{p["empty"]}" opacity=".85"/>'
            )
            continue
        height = max(9.0, 76.0 * value / maximum)
        top = base - height
        latest = index == WEEKS - 1
        fill = f"url(#barGold{uid})" if latest else p["accent"]
        opacity = "1" if latest else ".72"
        parts.append(
            f'<rect x="{x:.1f}" y="{top:.1f}" width="{bar_w:.1f}" height="{height:.1f}" rx="4" fill="{fill}" opacity="{opacity}"/>'
        )
        parts.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{top - 6:.1f}" text-anchor="middle" class="mono" font-size="10" fill="{p["accent"]}">{value}</text>'
        )
        if latest:
            parts.append(
                f'<circle cx="{x + bar_w / 2:.1f}" cy="{top - 18:.1f}" r="2.2" fill="{p["accent2"]}"/>'
            )
    parts += [
        f'<text x="52" y="485" class="mono" font-size="9.5" letter-spacing="1.3" fill="{p["muted"]}">26 WEEKS AGO</text>',
        f'<text x="688" y="485" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.3" fill="{p["muted"]}">THIS WEEK</text>',
    ]
    return "\n".join(parts)


def _languages(snapshot: dict, p: dict) -> str:
    langs = snapshot.get("languages") or []
    if not langs:
        return f"""
        <g>
          <circle cx="773" cy="405" r="25" fill="none" stroke="{p['accent']}" stroke-opacity=".38" stroke-width="1.2"/>
          <circle cx="773" cy="405" r="18" fill="none" stroke="{p['accent']}" stroke-opacity=".18" stroke-width="1" stroke-dasharray="2 5"/>
          <path d="M773 390 A15 15 0 0 1 788 405" fill="none" stroke="{p['accent2']}" stroke-width="1.6" stroke-linecap="round"/>
          {_star(773, 405, 7, p['accent'], .9)}
          <circle cx="790" cy="392" r="2.2" fill="{p['accent2']}"/>
          <text x="812" y="398" class="cnserif" font-size="17" font-weight="600" fill="{p['ink']}">等待第一门语言点亮</text>
          <text x="812" y="424" class="cn" font-size="12.5" fill="{p['muted']}">当第一段代码被提交，</text>
          <text x="812" y="445" class="cn" font-size="12.5" fill="{p['muted']}">这里会自动长出你的语言光谱。</text>
        </g>
        """
    rows = []
    for index, lang in enumerate(langs[:4]):
        name = escape(str(lang["name"]))
        pct = max(0.0, min(100.0, float(lang.get("pct") or 0)))
        color = lang.get("color") or LANGUAGE_FALLBACK_COLORS.get(name) or p["accent"]
        y_name = 352 + index * 36
        y_bar = y_name + 9
        width = max(5.0, 404.0 * pct / 100.0)
        rows += [
            f'<circle cx="749" cy="{y_name-4}" r="3.5" fill="{color}"/>',
            f'<text x="762" y="{y_name}" class="mono" font-size="11" letter-spacing="1.1" fill="{p["ink"]}">{name.upper()}</text>',
            f'<text x="1148" y="{y_name}" text-anchor="end" class="mono" font-size="10.5" fill="{p["muted"]}">{pct:.1f}%</text>',
            f'<rect x="744" y="{y_bar}" width="404" height="6" rx="3" fill="{p["line_soft"]}"/>',
            f'<rect x="744" y="{y_bar}" width="{width:.1f}" height="6" rx="3" fill="{color}"/>',
        ]
    return "\n".join(rows)


def render_vitals(snapshot: dict, mode: str) -> str:
    p = PALETTES[mode]
    uid = "d" if mode == "dark" else "l"
    updated = escape(str(snapshot.get("updated") or "—"))
    source = escape(str(snapshot.get("source") or "GitHub API"))
    years = snapshot.get("window_label") or "近 26 周 · 所有贡献"
    metrics = [
        ("CONTRIBUTIONS", _fmt_number(snapshot.get("contributions", 0)), years),
        ("PUBLIC REPOS", _fmt_number(snapshot.get("repositories", 0)), "公开仓库 · 原创项目"),
        ("STARS EARNED", _fmt_number(snapshot.get("stars", 0)), "来自同行的星标"),
        ("FOLLOWERS", _fmt_number(snapshot.get("followers", 0)), "一路同行的人"),
    ]
    metric_parts = []
    for index, (label, value, caption) in enumerate(metrics):
        x = 52 + index * 272
        if index:
            metric_parts.append(
                f'<line x1="{x-20}" y1="162" x2="{x-20}" y2="270" stroke="{p["line_soft"]}" stroke-width="1"/>'
            )
        value_fill = f"url(#goldText{uid})" if index == 0 else p["ink"]
        metric_parts += [
            f'<text x="{x}" y="174" class="mono" font-size="10.5" letter-spacing="1.7" fill="{p["accent"]}">{label}</text>',
            f'<text x="{x-1}" y="238" class="serif" font-size="68" font-weight="400" fill="{value_fill}">{value}</text>',
            f'<text x="{x}" y="266" class="cn" font-size="13" fill="{p["muted"]}">{escape(caption)}</text>',
        ]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
  <title id="title">开源星图 · Live Vitals</title>
  <desc id="desc">实时 GitHub 数据：近 26 周贡献 {snapshot.get('contributions', 0)}，公开仓库 {snapshot.get('repositories', 0)}，星标 {snapshot.get('stars', 0)}，关注者 {snapshot.get('followers', 0)}。数据更新于 {updated}。</desc>
  <defs>
    <linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['bg1']}"/>
      <stop offset="1" stop-color="{p['bg2']}"/>
    </linearGradient>
    <linearGradient id="frame{uid}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{p['accent']}" stop-opacity=".42"/>
      <stop offset=".48" stop-color="{p['line']}" stop-opacity=".55"/>
      <stop offset="1" stop-color="{p['accent2']}" stop-opacity=".22"/>
    </linearGradient>
    <linearGradient id="goldText{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{p['accent_hi']}"/>
      <stop offset="1" stop-color="{p['gold1']}"/>
    </linearGradient>
    <linearGradient id="barGold{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{p['accent_hi']}"/>
      <stop offset="1" stop-color="{p['accent']}"/>
    </linearGradient>
    {_vignette(p, uid)}
    <clipPath id="clip{uid}"><rect width="{W}" height="{H}" rx="24"/></clipPath>
    <style><![CDATA[{_css(mode)}]]></style>
  </defs>
  <g clip-path="url(#clip{uid})">
    <rect width="{W}" height="{H}" fill="url(#bg{uid})"/>
    <circle cx="1110" cy="20" r="330" fill="url(#glowA{uid})"/>
    <circle cx="64" cy="540" r="300" fill="url(#glowB{uid})"/>
    {''.join(_star(x, y, r, p['accent'], op) for x, y, r, op in [(650, 76, 2.2, .35), (706, 112, 1.4, .28), (1096, 118, 1.7, .32), (1124, 92, 1.1, .36), (760, 60, 1.2, .3), (1148, 142, 1.3, .25)])}
    <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="23.5" fill="none" stroke="url(#frame{uid})" stroke-width="1.2"/>

    <line x1="52" y1="54" x2="82" y2="54" stroke="{p['accent']}" stroke-width="1.5"/>
    <text x="94" y="58" class="mono" font-size="11" letter-spacing="2.4" fill="{p['muted']}">OPEN SOURCE TELEMETRY / 开源星图</text>
    <text x="52" y="106" class="cnserif" font-size="33" font-weight="500" fill="{p['ink']}">每一个数字，都是时间的刻度。</text>
    <text x="52" y="130" class="serif" font-style="italic" font-size="13.5" fill="{p['muted']}">Every number is a unit of time.</text>

    <g>
      <rect x="948" y="44" width="200" height="30" rx="15" fill="{p['accent']}" fill-opacity=".07" stroke="{p['accent']}" stroke-opacity=".32" stroke-width="1"/>
      <circle class="pulse" cx="967" cy="59" r="3.2" fill="{p['accent2']}"/>
      <text x="980" y="63" class="mono" font-size="10.5" letter-spacing="1.5" fill="{p['accent']}">AUTO-SYNC / 每日更新</text>
    </g>

    <line x1="52" y1="144" x2="1148" y2="144" stroke="{p['line_soft']}" stroke-width="1"/>
    {''.join(metric_parts)}
    <line x1="52" y1="290" x2="1148" y2="290" stroke="{p['line_soft']}" stroke-width="1"/>

    <text x="52" y="321" class="mono" font-size="11" letter-spacing="1.8" fill="{p['accent']}">26-WEEK PULSE / 提交脉冲</text>
    {_pulse_chart(snapshot, p, uid)}

    <line x1="712" y1="310" x2="712" y2="486" stroke="{p['line_soft']}" stroke-width="1"/>
    <text x="744" y="321" class="mono" font-size="11" letter-spacing="1.8" fill="{p['accent']}">LANGUAGES / 语言光谱</text>
    {_languages(snapshot, p)}

    <line x1="52" y1="502" x2="1148" y2="502" stroke="{p['line_soft']}" stroke-width="1"/>
    <text x="52" y="527" class="mono" font-size="9.5" letter-spacing="1.25" fill="{p['muted']}">SOURCE · {source.upper()}   /   UPDATED · {updated.upper()}   /   CYCLE · DAILY</text>
    <text x="1148" y="527" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.25" fill="{p['accent']}" opacity=".9">TANGTEAMGG / VITALS 1.0</text>
  </g>
</svg>
"""


def write_cards(snapshot: dict) -> list[Path]:
    outputs = []
    for mode in ("dark", "light"):
        path = ROOT / f"vitals-{mode}.svg"
        path.write_text(render_vitals(snapshot, mode), encoding="utf-8", newline="\n")
        outputs.append(path)
    return outputs


def main() -> int:
    snapshot = fetch_snapshot()
    outputs = write_cards(snapshot)
    for path in outputs:
        print(f"wrote {path.name} ({path.stat().st_size:,} bytes)")
    print(
        "data:",
        snapshot["contributions"],
        "contributions,",
        snapshot["repositories"],
        "repositories,",
        snapshot["stars"],
        "stars,",
        snapshot["followers"],
        "followers,",
        f"{len(snapshot['languages'])} language(s)",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
