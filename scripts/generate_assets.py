#!/usr/bin/env python3
"""Generate cohesive Glacier-Cyan (折雪青蓝) dark & light SVG assets for zhanglove2003 profile.

Syncs live metrics from:
- GitHub REST API (public original repos, public commits 1Y, stars, followers, equal-weight languages)
- npm API (downloads & latest version for middleware-auto-health)

Uses only the Python standard library so it runs anywhere with zero extra installs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import http.client
import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USERNAME = "zhanglove2003"
NPM_PACKAGE = "middleware-auto-health"
ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

FONT_SANS = (
    "'Segoe UI', 'PingFang SC', 'Microsoft YaHei', -apple-system, "
    "BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
)
FONT_MONO = (
    "'JetBrains Mono', 'Cascadia Code', 'Fira Code', ui-monospace, "
    "SFMono-Regular, Menlo, Monaco, Consolas, monospace"
)

THEMES = {
    "dark": {
        "bg": "#0B1220",
        "bg_alt": "#0F172A",
        "card_bg": "#0D1526",
        "card_top": "#101B31",
        "border": "#1E293B",
        "grid": "#38BDF8",
        "grid_opacity": "0.05",
        "text": "#F1F5F9",
        "text_sub": "#94A3B8",
        "text_muted": "#64748B",
        "accent": "#38BDF8",
        "accent_strong": "#7DD3FC",
        "pill_bg": "#0C243E",
        "pill_border": "#164E63",
        "pill_text": "#7DD3FC",
        "pill_main_bg": "#0B2942",
        "pill_main_border": "#0284C7",
        "pill_main_text": "#38BDF8",
        "pill_side_bg": "#152033",
        "pill_side_border": "#334155",
        "pill_side_text": "#94A3B8",
        "pill_npm_bg": "#0B2A36",
        "pill_npm_border": "#0E7490",
        "pill_npm_text": "#67E8F9",
        "kpi_bg": "#0F1A2E",
        "bar_bg": "#162033",
        "snow": "#E0F2FE",
        "glow_opacity": "0.18",
        "star": "#38BDF8",
        "langs": {
            "C": "#38BDF8",
            "Python": "#0EA5E9",
            "ArkTS": "#22D3EE",
            "JavaScript": "#60A5FA",
            "C#": "#818CF8",
            "C++": "#64748B",
            "Skill": "#38BDF8",
            "Other": "#334155",
        },
    },
    "light": {
        "bg": "#F8FAFC",
        "bg_alt": "#FFFFFF",
        "card_bg": "#FFFFFF",
        "card_top": "#F4F9FD",
        "border": "#DCE6F0",
        "grid": "#0284C7",
        "grid_opacity": "0.045",
        "text": "#0F172A",
        "text_sub": "#475569",
        "text_muted": "#64748B",
        "accent": "#0284C7",
        "accent_strong": "#0369A1",
        "pill_bg": "#E0F2FE",
        "pill_border": "#BAE6FD",
        "pill_text": "#0369A1",
        "pill_main_bg": "#E0F2FE",
        "pill_main_border": "#7DD3FC",
        "pill_main_text": "#0284C7",
        "pill_side_bg": "#F1F5F9",
        "pill_side_border": "#CBD5E1",
        "pill_side_text": "#475569",
        "pill_npm_bg": "#ECFEFF",
        "pill_npm_border": "#67E8F9",
        "pill_npm_text": "#0E7490",
        "kpi_bg": "#FFFFFF",
        "bar_bg": "#E2E8F0",
        "snow": "#0284C7",
        "glow_opacity": "0.10",
        "star": "#0284C7",
        "langs": {
            "C": "#0284C7",
            "Python": "#0EA5E9",
            "ArkTS": "#0891B2",
            "JavaScript": "#2563EB",
            "C#": "#4F46E5",
            "C++": "#475569",
            "Skill": "#0891B2",
            "Other": "#94A3B8",
        },
    },
}

# Curated showcase metadata (3 main tracks + 3 side tracks for 2x3 symmetric grid)
PROJECTS = [
    {
        "repo": "iir-inspection-robot",
        "track": "main",
        "badge": "主线 · ROBOTICS",
        "title": "iir-inspection-robot",
        "line1": "智能巡检机器人平台 · STM32F407 安全底盘",
        "line2": "OrangePi 5 Pro · ROS 2 · RKNN 视觉 · FastAPI OTA",
        "lang": "C / ROS 2",
        "lang_key": "C",
        "tags": ["STM32F407", "FreeRTOS", "Rust"],
        "stars_fallback": 2,
    },
    {
        "repo": "stm32-lora-env-monitor",
        "track": "main",
        "badge": "主线 · EMBEDDED",
        "title": "stm32-lora-env-monitor",
        "line1": "STM32F103 + LoRa 双节点环境监测系统",
        "line2": "OneNet MQTT 上云 · 连续运行 48h · 3D 接线表",
        "lang": "C",
        "lang_key": "C",
        "tags": ["STM32", "LoRa", "MQTT"],
        "stars_fallback": 1,
    },
    {
        "repo": "esp8266-stm32-bridge-firmware",
        "track": "main",
        "badge": "主线 · FIRMWARE",
        "title": "esp8266-stm32-bridge-firmware",
        "line1": "ESP8266 独立桥接固件 · WiFi 管理与串口转发",
        "line2": "ThingsBoard MQTT 遥测/RPC · PlatformIO + CI",
        "lang": "C / C++",
        "lang_key": "C++",
        "tags": ["ESP8266", "PlatformIO", "CI"],
        "stars_fallback": 1,
    },
    {
        "repo": "magpie-middleware-auto-health",
        "track": "side",
        "badge": "辅线 · AI GATEWAY",
        "title": "magpie-middleware-auto-health",
        "line1": "Magpie AI 网关智能健康路由中间件（已发 npm）",
        "line2": "Stall-aware 熔断探测与配额驱逐加权分发",
        "lang": "JavaScript",
        "lang_key": "JavaScript",
        "tags": ["LLM Gateway", "Routing"],
        "stars_fallback": 2,
        "npm_package": NPM_PACKAGE,
    },
    {
        "repo": "job-hunter-shield",
        "track": "side",
        "badge": "辅线 · AI SKILL",
        "title": "job-hunter-shield",
        "line1": "求职避雷与简历制作 AI Agent Skill",
        "line2": "三大协作模式 + 五张避雷雷达，开源共建词条",
        "lang": "Markdown / Skill",
        "lang_key": "Skill",
        "tags": ["Agent Skill", "Resume", "Open Data"],
        "stars_fallback": 1,
    },
    {
        "repo": "ye-standby-harmony",
        "track": "side",
        "badge": "辅线 · HARMONYOS",
        "title": "ye-standby-harmony",
        "line1": "液 · 液态玻璃待机台钟 (Ye Standby Clock)",
        "line2": "HarmonyOS 原生 ArkTS 开发 · 翻页时钟与沉浸动效",
        "lang": "ArkTS",
        "lang_key": "ArkTS",
        "tags": ["HarmonyOS", "Glass UI", "Clock"],
        "stars_fallback": 0,
    },
]

# Verified snapshot fallback (2026-12-24 via gh api & npmjs API)
FALLBACK_STATS = {
    "public_original_repos": 10,
    "commits_1y": 339,
    "total_stars": 9,
    "followers": 4,
    "updated_date": "2026-12-24",
    "languages": [
        ("C", 24.1),
        ("Python", 19.1),
        ("ArkTS", 16.5),
        ("JavaScript", 15.7),
        ("C#", 11.3),
        ("C++", 5.1),
        ("Other", 8.2),
    ],
    "repo_stars": {p["repo"]: p["stars_fallback"] for p in PROJECTS},
    "npm": {
        "package": NPM_PACKAGE,
        "version": "1.3.0",
        "downloads_month": 570,
        "downloads_total": 570,
        "daily": [300, 211, 8, 25, 17, 9],
    },
}


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fmt_compact(n: int) -> str:
    if n >= 10000:
        return f"{n / 1000:.1f}k"
    if n >= 1000:
        return f"{n / 1000:.2f}k".rstrip("0").rstrip(".")
    return f"{n:,}"


def http_get_json(url: str, headers: dict[str, str] | None = None, retries: int = 3) -> dict | list:
    req_headers = {"User-Agent": f"{USERNAME}-profile-generator"}
    if headers:
        req_headers.update(headers)
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=req_headers)
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, http.client.HTTPException, json.JSONDecodeError) as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(1.0 * (attempt + 1))
    assert last_err is not None
    raise last_err


def gh_get(path: str, token: str | None) -> dict | list:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return http_get_json(f"https://api.github.com/{path.lstrip('/')}", headers=headers)


def fetch_npm_stats(pkg: str) -> dict:
    today = dt.date.today()
    month_data = http_get_json(f"https://api.npmjs.org/downloads/point/last-month/{pkg}")
    total_data = http_get_json(f"https://api.npmjs.org/downloads/point/2024-01-01:{today.isoformat()}/{pkg}")
    range_data = http_get_json(f"https://api.npmjs.org/downloads/range/last-month/{pkg}")
    meta = http_get_json(f"https://registry.npmjs.org/{pkg}/latest")

    active_days = [int(d.get("downloads", 0)) for d in range_data.get("downloads", []) if int(d.get("downloads", 0)) > 0]
    daily_tail = active_days[-14:] if active_days else FALLBACK_STATS["npm"]["daily"]

    return {
        "package": pkg,
        "version": str(meta.get("version", FALLBACK_STATS["npm"]["version"])),
        "downloads_month": int(month_data.get("downloads", FALLBACK_STATS["npm"]["downloads_month"])),
        "downloads_total": int(total_data.get("downloads", FALLBACK_STATS["npm"]["downloads_total"])),
        "daily": daily_tail,
    }


def fetch_live_stats(token: str | None) -> dict:
    user = gh_get(f"users/{USERNAME}", token)
    repos = gh_get(f"users/{USERNAME}/repos?per_page=100", token)
    original_repos = [r for r in repos if not r.get("fork")]

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in original_repos)
    repo_stars = {r["name"]: int(r.get("stargazers_count", 0)) for r in original_repos}

    start = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    q = urllib.parse.quote(f"author:{USERNAME} author-date:>={start}")
    try:
        commit_res = gh_get(f"search/commits?q={q}", token)
        commits_1y = int(commit_res.get("total_count", FALLBACK_STATS["commits_1y"]))
    except Exception:
        commits_1y = FALLBACK_STATS["commits_1y"]

    # Equal-weight language share across original code repositories
    shares: dict[str, float] = {}
    counted_repos = 0
    for r in original_repos:
        if r["name"] in {USERNAME, "ye-standby-privacy"}:
            continue
        langs = gh_get(f"repos/{USERNAME}/{r['name']}/languages", token)
        total_bytes = sum(langs.values())
        if total_bytes <= 0:
            continue
        counted_repos += 1
        for lang, b in langs.items():
            shares[lang] = shares.get(lang, 0.0) + (b / total_bytes)

    if counted_repos > 0:
        primary_keys = ["C", "Python", "ArkTS", "JavaScript", "C#", "C++"]
        ordered: list[tuple[str, float]] = []
        other = 0.0
        for lang, val in shares.items():
            pct = (val / counted_repos) * 100.0
            if lang in primary_keys:
                ordered.append((lang, pct))
            else:
                other += pct
        ordered.sort(key=lambda x: x[1], reverse=True)
        if other >= 0.5:
            ordered.append(("Other", other))
        rounded = [(k, round(v, 1)) for k, v in ordered]
        diff = round(100.0 - sum(v for _, v in rounded), 1)
        if rounded and abs(diff) <= 0.5:
            k0, v0 = rounded[-1]
            rounded[-1] = (k0, round(max(0.1, v0 + diff), 1))
        languages = rounded
    else:
        languages = FALLBACK_STATS["languages"]

    try:
        npm_stats = fetch_npm_stats(NPM_PACKAGE)
    except Exception as exc:
        print(f"[warn] npm API unavailable ({exc}), keeping fallback npm stats")
        npm_stats = FALLBACK_STATS["npm"]

    return {
        "public_original_repos": len(original_repos),
        "commits_1y": commits_1y,
        "total_stars": total_stars,
        "followers": int(user.get("followers", FALLBACK_STATS["followers"])),
        "updated_date": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d"),
        "languages": languages,
        "repo_stars": repo_stars,
        "npm": npm_stats,
    }


def snowflake_paths(cx: float, cy: float, r: float) -> str:
    parts = []
    for i in range(6):
        ang = math.radians(i * 60 - 90)
        x2 = cx + r * math.cos(ang)
        y2 = cy + r * math.sin(ang)
        parts.append(f"M{cx:.1f},{cy:.1f} L{x2:.1f},{y2:.1f}")
        for frac, blen in ((0.45, 0.24), (0.74, 0.19)):
            bx = cx + r * frac * math.cos(ang)
            by = cy + r * frac * math.sin(ang)
            for delta in (-48, 48):
                bang = ang + math.radians(delta)
                parts.append(
                    f"M{bx:.1f},{by:.1f} L{bx + r * blen * math.cos(bang):.1f},{by + r * blen * math.sin(bang):.1f}"
                )
    return " ".join(parts)


def hex_polygon(cx: float, cy: float, r: float) -> str:
    pts = []
    for i in range(6):
        ang = math.radians(i * 60 - 90)
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    return " ".join(pts)


def render_banner(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 960, 224
    flake_main = snowflake_paths(776, 108, 66)
    flake_small = snowflake_paths(866, 56, 22)
    hex_outer = hex_polygon(776, 108, 76)
    hex_inner = hex_polygon(776, 108, 34)

    grid_lines = []
    for x in range(48, w, 48):
        grid_lines.append(
            f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="{t["grid"]}" stroke-opacity="{t["grid_opacity"]}" stroke-width="1"/>'
        )
    for y in range(44, h, 44):
        grid_lines.append(
            f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="{t["grid"]}" stroke-opacity="{t["grid_opacity"]}" stroke-width="1"/>'
        )

    wave_pts = []
    for x in range(0, w + 16, 12):
        y = (
            190
            - 9 * math.sin(x * 0.017)
            - 5 * math.cos(x * 0.043 + 0.6)
            - 3 * math.sin(x * 0.09)
        )
        wave_pts.append(f"{x},{y:.1f}")
    wave_d = "M" + " L".join(wave_pts)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Snow Plucking — 折雪青蓝 Profile Banner">
  <defs>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="65%" stop-color="{t['bg_alt']}"/>
      <stop offset="100%" stop-color="{t['card_top']}"/>
    </linearGradient>
    <radialGradient id="aura" cx="81%" cy="46%" r="38%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['text']}"/>
      <stop offset="72%" stop-color="{t['text']}"/>
      <stop offset="100%" stop-color="{t['accent_strong']}"/>
    </linearGradient>
    <linearGradient id="waveGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="25%" stop-color="{t['accent']}" stop-opacity="0.32"/>
      <stop offset="75%" stop-color="{t['accent_strong']}" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16"/>
    </clipPath>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      /* Unified motion language: transform and opacity only, restrained cadence */
      @keyframes pulse {{ 0%, 100% {{ opacity: 0.92; }} 50% {{ opacity: 0.38; }} }}
      @keyframes slowSpin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes drift {{ 0%, 100% {{ transform: translateY(0px); opacity: 0.62; }} 50% {{ transform: translateY(-4px); opacity: 0.96; }} }}
      .dot-live {{ animation: pulse 3.2s cubic-bezier(0.45, 0, 0.55, 1) infinite; }}
      .flake-rot {{ transform-origin: 776px 108px; animation: slowSpin 96s linear infinite; }}
      .snow-1 {{ animation: drift 5.8s cubic-bezier(0.45, 0, 0.55, 1) infinite; }}
      .snow-2 {{ animation: drift 7.2s cubic-bezier(0.45, 0, 0.55, 1) infinite 1.2s; }}
      .snow-3 {{ animation: drift 6.4s cubic-bezier(0.45, 0, 0.55, 1) infinite 0.5s; }}
      @media (prefers-reduced-motion: reduce) {{
        .dot-live, .flake-rot, .snow-1, .snow-2, .snow-3 {{ animation: none; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect width="{w}" height="{h}" fill="url(#bgGrad)"/>
    <rect width="{w}" height="{h}" fill="url(#aura)"/>
    {''.join(grid_lines)}

    <rect x="0" y="0" width="{w}" height="2.5" fill="url(#waveGrad)"/>

    <path d="{wave_d}" fill="none" stroke="url(#waveGrad)" stroke-width="1.5"/>
    <path d="{wave_d} L{w},{h} L0,{h} Z" fill="{t['accent']}" fill-opacity="0.032"/>

    <g opacity="0.9">
      <polygon points="{hex_outer}" fill="none" stroke="{t['accent']}" stroke-opacity="0.18" stroke-width="1" stroke-dasharray="4 6"/>
      <polygon points="{hex_inner}" fill="{t['accent']}" fill-opacity="0.05" stroke="{t['accent']}" stroke-opacity="0.28" stroke-width="1"/>
      <g class="flake-rot">
        <path d="{flake_main}" fill="none" stroke="{t['accent']}" stroke-opacity="0.48" stroke-width="1.6" stroke-linecap="round"/>
      </g>
      <circle cx="776" cy="108" r="4.5" fill="{t['accent_strong']}" fill-opacity="0.9"/>
      <path d="{flake_small}" fill="none" stroke="{t['accent']}" stroke-opacity="0.28" stroke-width="1.1" stroke-linecap="round"/>
      <circle class="snow-1" cx="688" cy="64" r="2.2" fill="{t['snow']}" fill-opacity="0.55"/>
      <circle class="snow-2" cx="892" cy="148" r="2.6" fill="{t['accent_strong']}" fill-opacity="0.5"/>
      <circle class="snow-3" cx="722" cy="166" r="1.8" fill="{t['snow']}" fill-opacity="0.45"/>
      <circle class="snow-2" cx="834" cy="172" r="1.5" fill="{t['accent']}" fill-opacity="0.45"/>
      <circle cx="660" cy="130" r="1.6" fill="{t['accent']}" fill-opacity="0.35"/>
    </g>

    <circle class="dot-live" cx="50" cy="48" r="3.6" fill="{t['accent']}"/>
    <text x="62" y="52" class="sans" font-size="12.5" font-weight="600" letter-spacing="1.4" fill="{t['accent']}">折雪 <tspan class="mono" font-size="11.5" letter-spacing="1.8">· ZHEXUE · @{USERNAME.upper()}</tspan></text>

    <text x="46" y="106" class="sans" font-size="42" font-weight="700" letter-spacing="-0.6" fill="url(#titleGrad)">Snow Plucking</text>
    <text x="48" y="139" class="sans" font-size="16" font-weight="500" fill="{t['text_sub']}">嵌入式与机器人工程 · 从硬件底盘到 AI 工具与全栈落地</text>

    <g transform="translate(48, 158)">
      <rect x="0" y="0" width="84" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="42" y="16" text-anchor="middle" class="mono" font-size="11" font-weight="600" fill="{t['pill_text']}">STM32</text>

      <rect x="92" y="0" width="74" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="129" y="16" text-anchor="middle" class="mono" font-size="11" font-weight="600" fill="{t['pill_text']}">ROS 2</text>

      <rect x="174" y="0" width="88" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="218" y="16" text-anchor="middle" class="mono" font-size="11" font-weight="600" fill="{t['pill_text']}">FreeRTOS</text>

      <rect x="270" y="0" width="96" height="24" rx="12" fill="{t['pill_side_bg']}" stroke="{t['pill_side_border']}" stroke-width="1"/>
      <text x="318" y="16" text-anchor="middle" class="mono" font-size="11" font-weight="500" fill="{t['pill_side_text']}">AI Tooling</text>

      <rect x="374" y="0" width="102" height="24" rx="12" fill="{t['pill_side_bg']}" stroke="{t['pill_side_border']}" stroke-width="1"/>
      <text x="425" y="16" text-anchor="middle" class="mono" font-size="11" font-weight="500" fill="{t['pill_side_text']}">HarmonyOS</text>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def render_stats(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    w, h = 960, 200
    npm = stats["npm"]

    kpis = [
        ("公开原创仓库", "REPOS", str(stats["public_original_repos"]), t["accent"]),
        ("公开近一年提交", "COMMITS · 1Y", f'{stats["commits_1y"]:,}', t["accent"]),
        ("获得星标", "STARS", str(stats["total_stars"]), t["accent"]),
        ("关注者", "FOLLOWERS", str(stats["followers"]), t["accent"]),
        ("npm 累计下载", f"v{npm['version']}", fmt_compact(npm["downloads_total"]), t["pill_npm_text"]),
    ]

    kpi_nodes = []
    gap = 12
    pad = 24
    tile_w = (w - pad * 2 - gap * 4) / 5
    for i, (label_zh, label_en, value, bar_col) in enumerate(kpis):
        x = pad + i * (tile_w + gap)
        highlight = i == 4
        tile_fill = t["pill_npm_bg"] if highlight else t["kpi_bg"]
        tile_border = t["pill_npm_border"] if highlight else t["border"]
        val_color = t["pill_npm_text"] if highlight else t["text"]
        kpi_nodes.append(
            f'''<g transform="translate({x:.1f}, 20)">
      <rect width="{tile_w:.1f}" height="70" rx="10" fill="{tile_fill}" stroke="{tile_border}" stroke-width="1"/>
      <rect x="13" y="14" width="2.5" height="13" rx="1.25" fill="{bar_col}"/>
      <text x="22" y="25" class="sans" font-size="11.5" font-weight="600" fill="{t['text_sub']}">{esc(label_zh)}</text>
      <text x="13" y="55" class="mono" font-size="22.5" font-weight="700" fill="{val_color}">{esc(value)}</text>
      <text x="{tile_w - 13:.1f}" y="54" text-anchor="end" class="mono" font-size="9.5" letter-spacing="0.5" fill="{t['text_muted']}">{esc(label_en)}</text>
    </g>'''
        )

    bar_x, bar_y, bar_w, bar_h = pad, 132, w - pad * 2, 12
    langs = stats["languages"]
    total_pct = sum(v for _, v in langs) or 100.0
    seg_nodes = []
    cur_x = float(bar_x)
    seg_gap = 2.5
    usable_w = bar_w - seg_gap * max(0, len(langs) - 1)
    for idx, (lang, pct) in enumerate(langs):
        sw = max(4.0, (pct / total_pct) * usable_w)
        if idx == len(langs) - 1:
            sw = max(4.0, (bar_x + bar_w) - cur_x)
        color = t["langs"].get(lang, t["langs"]["Other"])
        seg_nodes.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{sw:.1f}" height="{bar_h}" rx="3" fill="{color}"/>'
        )
        cur_x += sw + seg_gap

    legend_nodes = []
    lx = float(bar_x)
    ly = 168
    for lang, pct in langs:
        color = t["langs"].get(lang, t["langs"]["Other"])
        txt = f"{lang} {pct:.1f}%"
        est_w = 14 + len(txt) * 7.2 + 20
        legend_nodes.append(
            f'<circle cx="{lx + 4:.1f}" cy="{ly - 4}" r="4" fill="{color}"/>'
            f'<text x="{lx + 13:.1f}" y="{ly}" class="mono" font-size="11.5" font-weight="500" fill="{t["text_sub"]}">{esc(lang)} '
            f'<tspan fill="{t["text_muted"]}">{pct:.1f}%</tspan></text>'
        )
        lx += est_w

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="GitHub Overview Stats, npm Downloads, and Languages">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{t['card_bg']}" stroke="{t['border']}" stroke-width="1"/>
  {''.join(kpi_nodes)}

  <text x="{bar_x}" y="118" class="sans" font-size="12" font-weight="600" fill="{t['text_sub']}">语言分布 · 等权代码仓库统计</text>
  <text x="{w - pad}" y="118" text-anchor="end" class="mono" font-size="10.5" fill="{t['text_muted']}">UPDATED {esc(stats['updated_date'])} · NPM: {esc(npm['package'])}</text>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="4" fill="{t['bar_bg']}"/>
  {''.join(seg_nodes)}
  {''.join(legend_nodes)}
</svg>
'''


def mini_bars_svg(daily: list[int], x0: float, y0: float, bw: float, bh: float, color: str) -> str:
    """Restrained micro bar sparkline showing real npm download trend."""
    if not daily:
        return ""
    pts = daily[-8:]
    mx = max(pts) or 1
    n = len(pts)
    gap = 2.0
    col_w = max(2.5, (bw - gap * (n - 1)) / n)
    rects = []
    for i, val in enumerate(pts):
        ch = max(2.5, (val / mx) * bh)
        x = x0 + i * (col_w + gap)
        y = y0 + (bh - ch)
        opacity = "0.95" if i == n - 1 else f"{0.32 + 0.45 * (val / mx):.2f}"
        rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{col_w:.1f}" height="{ch:.1f}" rx="1.2" fill="{color}" fill-opacity="{opacity}"/>'
        )
    return "".join(rects)


def render_project_card(theme_name: str, proj: dict, stars: int, npm: dict | None = None) -> str:
    t = THEMES[theme_name]
    w, h = 472, 154
    is_main = proj["track"] == "main"
    has_npm = bool(proj.get("npm_package") and npm)
    b_bg = t["pill_main_bg"] if is_main else (t["pill_npm_bg"] if has_npm else t["pill_side_bg"])
    b_bd = t["pill_main_border"] if is_main else (t["pill_npm_border"] if has_npm else t["pill_side_border"])
    b_tx = t["pill_main_text"] if is_main else (t["pill_npm_text"] if has_npm else t["pill_side_text"])
    lang_color = t["langs"].get(proj["lang_key"], t["accent"])
    accent_bar_color = t["pill_npm_text"] if has_npm else t["accent"]
    accent_bar_opacity = "0.88" if is_main else ("0.72" if has_npm else "0.38")

    badge_text = proj["badge"]
    badge_w = 104 if is_main else 112
    if "AI GATEWAY" in badge_text:
        badge_w = 114
    elif "HARMONYOS" in badge_text:
        badge_w = 110
    elif "AI SKILL" in badge_text:
        badge_w = 102

    title_fs = 13.0 if len(proj["title"]) >= 26 else 14.5
    star_x = max(112, int(35 + len(proj["lang"]) * 6.9 + 16))
    meta_extra = ""
    if has_npm and npm is not None:
        dl_text = f"↓ {fmt_compact(npm['downloads_total'])} npm"
        dl_x = star_x + 34
        meta_extra = (
            f'<rect x="{dl_x}" y="115" width="84" height="20" rx="10" fill="{t["pill_npm_bg"]}" stroke="{t["pill_npm_border"]}" stroke-width="0.9"/>'
            f'<text x="{dl_x + 42}" y="128.5" text-anchor="middle" class="mono" font-size="9.8" font-weight="600" fill="{t["pill_npm_text"]}">{esc(dl_text)}</text>'
            + mini_bars_svg(npm["daily"], w - 20 - 38, 66, 38, 22, t["pill_npm_text"])
            + f'<text x="{w - 20}" y="61" text-anchor="end" class="mono" font-size="9" fill="{t["text_muted"]}">v{esc(npm["version"])}</text>'
        )

    tag_nodes = []
    tx = w - 20
    for tag in reversed(proj["tags"]):
        tw = max(48, len(tag) * 6.7 + 16)
        tx -= tw
        tag_nodes.append(
            f'<rect x="{tx:.1f}" y="115" width="{tw:.1f}" height="20" rx="6" fill="{t["pill_side_bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{tx + tw / 2:.1f}" y="128.5" text-anchor="middle" class="mono" font-size="9.8" font-weight="500" fill="{t["text_sub"]}">{esc(tag)}</text>'
        )
        tx -= 6

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(proj['title'])}">
  <defs>
    <clipPath id="c">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{w}" height="{h}" fill="{t['card_bg']}"/>
    <rect x="0" y="0" width="3.5" height="{h}" fill="{accent_bar_color}" fill-opacity="{accent_bar_opacity}"/>

    <g transform="translate(20, 22)" fill="none" stroke="{accent_bar_color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
      <path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H19v18H6.5a2.5 2.5 0 0 1 0-5H19" transform="scale(0.68)"/>
    </g>
    <text x="39" y="33.5" class="mono" font-size="{title_fs}" font-weight="700" fill="{t['text']}">{esc(proj['title'])}</text>

    <rect x="{w - 20 - badge_w}" y="18" width="{badge_w}" height="21" rx="10.5" fill="{b_bg}" stroke="{b_bd}" stroke-width="0.9"/>
    <text x="{w - 20 - badge_w / 2:.1f}" y="32" text-anchor="middle" class="sans" font-size="10" font-weight="600" fill="{b_tx}">{esc(badge_text)}</text>

    <text x="20" y="66" class="sans" font-size="13" font-weight="500" fill="{t['text_sub']}">{esc(proj['line1'])}</text>
    <text x="20" y="88" class="sans" font-size="12.5" font-weight="400" fill="{t['text_muted']}">{esc(proj['line2'])}</text>

    <line x1="20" y1="104" x2="{w - 20}" y2="104" stroke="{t['border']}" stroke-width="1"/>

    <circle cx="25" cy="125" r="4.2" fill="{lang_color}"/>
    <text x="35" y="128.5" class="mono" font-size="11" font-weight="500" fill="{t['text_sub']}">{esc(proj['lang'])}</text>

    <g transform="translate({star_x}, 119)">
      <path d="M6 .6l1.65 3.34 3.69.54-2.67 2.6.63 3.68L6 9.02l-3.3 1.74.63-3.68-2.67-2.6 3.69-.54z" fill="{t['star']}" fill-opacity="0.9"/>
    </g>
    <text x="{star_x + 16}" y="128.5" class="mono" font-size="11" font-weight="600" fill="{t['text_sub']}">{stars}</text>

    {meta_extra}
    {''.join(tag_nodes)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Use verified snapshot fallback instead of calling live APIs")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    if args.offline:
        stats = FALLBACK_STATS
    else:
        try:
            stats = fetch_live_stats(token)
        except Exception as exc:
            print(f"[warn] Live API unavailable ({exc}), falling back to snapshot")
            stats = FALLBACK_STATS

    for theme_name in ("dark", "light"):
        (ASSETS_DIR / f"banner-{theme_name}.svg").write_text(
            render_banner(theme_name), encoding="utf-8"
        )
        (ASSETS_DIR / f"stats-{theme_name}.svg").write_text(
            render_stats(theme_name, stats), encoding="utf-8"
        )
        for proj in PROJECTS:
            stars = stats["repo_stars"].get(proj["repo"], proj["stars_fallback"])
            npm = stats["npm"] if proj.get("npm_package") else None
            (ASSETS_DIR / f"card-{proj['repo']}-{theme_name}.svg").write_text(
                render_project_card(theme_name, proj, stars, npm), encoding="utf-8"
            )

    import xml.etree.ElementTree as ET
    for svg_file in sorted(ASSETS_DIR.glob("*.svg")):
        ET.parse(svg_file)

    npm = stats["npm"]
    print(
        f"[ok] Generated assets in {ASSETS_DIR} "
        f"(repos={stats['public_original_repos']}, commits={stats['commits_1y']}, "
        f"stars={stats['total_stars']}, followers={stats['followers']}, "
        f"npm={npm['package']}@{npm['version']} dl={npm['downloads_total']})"
    )


if __name__ == "__main__":
    main()
