#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日抽象生成艺术（纯图形 · 无任何文字）
======================================
以日期为随机种子，确定性地生成三张带 SMIL 动画的 SVG：

  assets/banner.svg   流场粒子 + 星点 + 呼吸光晕（宽幅）
  assets/orbits.svg   同心轨道 + 行星 + 黄金螺旋（方形）
  assets/waves.svg    多层正弦波形/远山，横向流动（方形）

仅使用 Python 标准库，可直接在 GitHub Actions (ubuntu) 上运行。

用法：
  python3 scripts/generate_art.py --out assets
  python3 scripts/generate_art.py --out assets --date 2026-12-13
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import random
from pathlib import Path
from zoneinfo import ZoneInfo

# ---------------------------------------------------------------------------
# 配色：墨黑 · 鎏金 · 雾蓝 · 幽紫
# ---------------------------------------------------------------------------
BG_DEEP = "#0b0a10"
BG_MID = "#171322"
GOLD = "#c9a86a"
GOLD_SOFT = "#8d7d58"
INK = "#e8e2d4"
BLUE_GREY = "#7d8aa8"
VIOLET = "#8b7bb8"

PALETTE = [GOLD, GOLD, BLUE_GREY, VIOLET]


def today_in_shanghai(date_str: str | None) -> dt.date:
    if date_str:
        return dt.date.fromisoformat(date_str)
    return dt.datetime.now(ZoneInfo("Asia/Shanghai")).date()


def defs_block(prefix: str, w: int, h: int) -> str:
    return f"""<defs>
<radialGradient id="{prefix}-bg" cx="50%" cy="42%" r="78%">
  <stop offset="0%" stop-color="{BG_MID}"/>
  <stop offset="62%" stop-color="{BG_DEEP}"/>
  <stop offset="100%" stop-color="#07060a"/>
</radialGradient>
<radialGradient id="{prefix}-glow" cx="50%" cy="50%" r="50%">
  <stop offset="0%" stop-color="{GOLD}" stop-opacity="0.12"/>
  <stop offset="100%" stop-color="{GOLD}" stop-opacity="0"/>
</radialGradient>
<radialGradient id="{prefix}-veil" cx="50%" cy="50%" r="55%">
  <stop offset="0%" stop-color="{BG_DEEP}" stop-opacity="0.34"/>
  <stop offset="70%" stop-color="{BG_DEEP}" stop-opacity="0.12"/>
  <stop offset="100%" stop-color="{BG_DEEP}" stop-opacity="0"/>
</radialGradient>
</defs>"""


# ---------------------------------------------------------------------------
# 1. 流场横幅
# ---------------------------------------------------------------------------

def flow_angle(x: float, y: float) -> float:
    return (
        math.sin(x * 0.0035 + y * 0.0021)
        + 0.7 * math.sin(x * 0.0012 - y * 0.0043 + 1.7)
        + 0.4 * math.cos(x * 0.0060 + y * 0.0015)
    ) * 1.15


def build_banner(day: dt.date) -> str:
    W, H = 1280, 420
    rng = random.Random(f"banner-{day.isoformat()}")
    p = "bn"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        defs_block(p, W, H),
        f'<rect width="{W}" height="{H}" fill="url(#{p}-bg)"/>',
    ]

    # 呼吸光晕
    for _ in range(3):
        cx, cy = rng.uniform(150, W - 150), rng.uniform(80, H - 80)
        r, dur = rng.uniform(180, 320), rng.uniform(9, 16)
        out.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="url(#{p}-glow)">'
            f'<animate attributeName="opacity" values="0.35;0.9;0.35" '
            f'dur="{dur:.1f}s" repeatCount="indefinite"/></circle>'
        )

    # 星点
    for _ in range(80):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r, op = rng.uniform(0.4, 1.3), rng.uniform(0.12, 0.55)
        if rng.random() < 0.35:
            dur = rng.uniform(2.5, 6)
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{INK}" opacity="{op:.2f}">'
                f'<animate attributeName="opacity" values="{op:.2f};0.04;{op:.2f}" '
                f'dur="{dur:.1f}s" repeatCount="indefinite"/></circle>'
            )
        else:
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{INK}" opacity="{op:.2f}"/>'
            )

    # 流场粒子线
    for _ in range(160):
        x, y = rng.uniform(-60, W + 60), rng.uniform(-20, H + 20)
        steps, step_len = rng.randint(70, 150), rng.uniform(3.2, 5.2)
        d = f"M{x:.1f},{y:.1f}"
        for _ in range(steps):
            a = flow_angle(x, y)
            x += math.cos(a) * step_len
            y += math.sin(a) * step_len
            if x < -80 or x > W + 80 or y < -80 or y > H + 80:
                break
            d += f"L{x:.1f},{y:.1f}"
        out.append(
            f'<path d="{d}" fill="none" stroke="{rng.choice(PALETTE)}" '
            f'stroke-width="{rng.uniform(0.5, 1.0):.2f}" stroke-linecap="round" '
            f'opacity="{rng.uniform(0.08, 0.22):.3f}"/>'
        )

    # 主气流
    for _ in range(18):
        x, y = rng.uniform(-60, W * 0.4), rng.uniform(20, H - 20)
        steps, step_len = rng.randint(120, 200), rng.uniform(4.5, 6.5)
        d = f"M{x:.1f},{y:.1f}"
        for _ in range(steps):
            a = flow_angle(x, y)
            x += math.cos(a) * step_len
            y += math.sin(a) * step_len
            if x > W + 80 or y < -80 or y > H + 80:
                break
            d += f"L{x:.1f},{y:.1f}"
        out.append(
            f'<path d="{d}" fill="none" stroke="{GOLD}" stroke-width="1.1" '
            f'stroke-linecap="round" opacity="{rng.uniform(0.18, 0.34):.3f}"/>'
        )

    # 微弱中心暗角，增加纵深
    out.append(f'<rect width="{W}" height="{H}" fill="url(#{p}-veil)"/>')
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 2. 轨道几何（方形）
# ---------------------------------------------------------------------------

def build_orbits(day: dt.date) -> str:
    S = 640
    c = S / 2
    rng = random.Random(f"orbits-{day.isoformat()}")
    p = "ob"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" '
        f'viewBox="0 0 {S} {S}">',
        defs_block(p, S, S),
        f'<rect width="{S}" height="{S}" fill="url(#{p}-bg)"/>',
        f'<circle cx="{c}" cy="{c}" r="200" fill="url(#{p}-glow)"/>',
    ]

    # 背景星点
    for _ in range(40):
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        r, op = rng.uniform(0.4, 1.1), rng.uniform(0.1, 0.4)
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{INK}" opacity="{op:.2f}"/>'
        )

    # 黄金螺旋（中心区域，缓慢旋转）
    theta_max = 4.6 * math.pi
    a = 6.2
    pts = []
    for i in range(220):
        t = theta_max * i / 219
        r = a * math.exp(0.215 * t)
        pts.append((c + r * math.cos(t), c + r * math.sin(t)))
    spiral_d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    out.append(
        f'<g opacity="0.30">'
        f'<animateTransform attributeName="transform" type="rotate" '
        f'from="0 {c} {c}" to="360 {c} {c}" dur="140s" repeatCount="indefinite"/>'
        f'<path d="{spiral_d}" fill="none" stroke="{GOLD}" stroke-width="1.1"/>'
        f'</g>'
    )

    # 同心轨道 + 行星
    radii = [78, 112, 148, 186, 226, 268]
    for idx, radius in enumerate(radii):
        color = rng.choice(PALETTE)
        op = rng.uniform(0.14, 0.30)
        dash = rng.choice(["none", "2 9", "1 7", "6 10", "1 5"])
        dash_attr = "" if dash == "none" else f' stroke-dasharray="{dash}"'
        out.append(
            f'<circle cx="{c}" cy="{c}" r="{radius}" fill="none" '
            f'stroke="{color}" stroke-width="1"{dash_attr} opacity="{op:.2f}"/>'
        )

        # 每条轨道 1~2 颗行星，反向/不同速度旋转
        planet_count = rng.randint(1, 2)
        duration = rng.uniform(28, 80)
        reverse = rng.random() < 0.4
        for j in range(planet_count):
            pr = rng.uniform(2.2, 4.0)
            pcolor = GOLD if rng.random() < 0.6 else INK
            angle0 = rng.uniform(0, 360)
            direction = -360 if reverse else 360
            begin = rng.uniform(0, duration)
            out.append(
                f'<g transform="rotate({angle0:.1f} {c} {c})">'
                f'<animateTransform attributeName="transform" type="rotate" '
                f'from="{angle0:.1f} {c} {c}" to="{angle0 + direction:.1f} {c} {c}" '
                f'dur="{duration:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite"/>'
                f'<circle cx="{c + radius}" cy="{c}" r="{pr * 3.2:.1f}" '
                f'fill="{pcolor}" opacity="0.10"/>'
                f'<circle cx="{c + radius}" cy="{c}" r="{pr:.1f}" fill="{pcolor}"/>'
                f'</g>'
            )

    # 中心呼吸核心
    out.append(
        f'<circle cx="{c}" cy="{c}" r="16" fill="{GOLD}" opacity="0.14">'
        f'<animate attributeName="r" values="12;20;12" dur="5s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.10;0.22;0.10" dur="5s" repeatCount="indefinite"/>'
        f'</circle>'
    )
    out.append(
        f'<circle cx="{c}" cy="{c}" r="5" fill="{INK}">'
        f'<animate attributeName="opacity" values="0.75;1;0.75" dur="5s" repeatCount="indefinite"/>'
        f'</circle>'
    )

    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 3. 流动波形（方形）
# ---------------------------------------------------------------------------

def build_waves(day: dt.date) -> str:
    S = 640
    rng = random.Random(f"waves-{day.isoformat()}")
    p = "wv"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" '
        f'viewBox="0 0 {S} {S}">',
        defs_block(p, S, S),
        f'<rect width="{S}" height="{S}" fill="url(#{p}-bg)"/>',
    ]

    # 上方呼吸的“月”
    moon_x, moon_y, moon_r = rng.uniform(430, 520), rng.uniform(110, 170), rng.uniform(46, 64)
    out.append(
        f'<circle cx="{moon_x:.1f}" cy="{moon_y:.1f}" r="{moon_r * 2.2:.1f}" '
        f'fill="url(#{p}-glow)">'
        f'<animate attributeName="opacity" values="0.5;1;0.5" dur="7s" repeatCount="indefinite"/>'
        f'</circle>'
    )
    out.append(
        f'<circle cx="{moon_x:.1f}" cy="{moon_y:.1f}" r="{moon_r:.1f}" '
        f'fill="{GOLD}" opacity="0.16"/>'
    )

    # 多层波形：金色填充由远及近渐强，彩色描边勾勒层次
    layer_count = 8
    edge_palette = [GOLD, BLUE_GREY, GOLD, VIOLET]
    for i in range(layer_count):
        base_y = 288 + i * 39 + rng.uniform(-6, 6)
        amp = rng.uniform(14, 30) * (0.75 + i * 0.06)
        n1 = rng.choice([1, 2])
        n2 = rng.choice([2, 3])
        phase1 = rng.uniform(0, 2 * math.pi)
        phase2 = rng.uniform(0, 2 * math.pi)
        edge_color = edge_palette[i % len(edge_palette)]
        fill_op = 0.045 + i * 0.022
        edge_op = 0.22 + i * 0.032

        # 采样宽度为 3S，平移一个 S 实现无缝循环
        samples = 240
        xs = [3 * S * k / samples for k in range(samples + 1)]

        def y_at(x: float) -> float:
            return (
                base_y
                + amp * math.sin(2 * math.pi * n1 * x / S + phase1)
                + amp * 0.45 * math.sin(2 * math.pi * n2 * x / S + phase2)
            )

        fill_d = f"M0,{S} L0,{y_at(0):.1f}"
        line_d = f"M0,{y_at(0):.1f}"
        for x in xs[1:]:
            y = y_at(x)
            fill_d += f"L{x:.1f},{y:.1f}"
            line_d += f"L{x:.1f},{y:.1f}"
        fill_d += f"L{3*S},{S} Z"

        duration = rng.uniform(26, 55)
        reverse = i % 2 == 1
        if reverse:
            anim = (
                f'<animateTransform attributeName="transform" type="translate" '
                f'from="-{S} 0" to="0 0" dur="{duration:.1f}s" repeatCount="indefinite"/>'
            )
        else:
            anim = (
                f'<animateTransform attributeName="transform" type="translate" '
                f'from="0 0" to="-{S} 0" dur="{duration:.1f}s" repeatCount="indefinite"/>'
            )

        out.append(f'<g>{anim}')
        out.append(
            f'<path d="{fill_d}" fill="{GOLD}" opacity="{fill_op:.3f}"/>'
        )
        out.append(
            f'<path d="{line_d}" fill="none" stroke="{edge_color}" stroke-width="1.2" '
            f'opacity="{edge_op:.3f}"/>'
        )
        out.append("</g>")

    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="生成每日纯抽象 SVG 视觉资产")
    parser.add_argument("--out", default="assets", help="输出目录")
    parser.add_argument("--date", default=None, help="指定日期 YYYY-MM-DD（默认今天，上海时区）")
    args = parser.parse_args()

    day = today_in_shanghai(args.date)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    files = {
        "banner.svg": build_banner(day),
        "orbits.svg": build_orbits(day),
        "waves.svg": build_waves(day),
    }
    for name, content in files.items():
        (out_dir / name).write_text(content, encoding="utf-8")
        print(f"generated {out_dir / name}")


if __name__ == "__main__":
    main()
