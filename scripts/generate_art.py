#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日脉冲线（纯图形 · 无文字）
============================
白底黑线的心电图 / 冲击波：一条折线持续向右滚动，
周期性出现有力的尖峰（QRS 波形），尖峰处扩散冲击环。

以日期为随机种子，每天的节奏、振幅、速度都不同。
同时生成浅色（GitHub 浅色界面）与深色（GitHub 深色界面）两个版本，
由 README 中的 <picture> 按系统主题自动切换。

仅使用 Python 标准库。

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

W, H = 1280, 360
PERIOD = W  # 波形周期 = 视口宽度，保证平移循环无缝
MID = H * 0.60  # 偏下，给向上扩散的冲击环留足空间

THEMES = {
    "light": {"bg": "#ffffff", "line": "#141414", "ring": "#141414"},
    "dark": {"bg": "#0d1117", "line": "#e6edf3", "ring": "#e6edf3"},
}


def today_in_shanghai(date_str: str | None) -> dt.date:
    if date_str:
        return dt.date.fromisoformat(date_str)
    return dt.datetime.now(ZoneInfo("Asia/Shanghai")).date()


def gauss(t: float, sigma: float) -> float:
    return math.exp(-(t * t) / (2 * sigma * sigma))


def build_pulse(day: dt.date, theme_name: str) -> str:
    theme = THEMES[theme_name]
    rng = random.Random(f"pulse-{day.isoformat()}-{theme_name}")

    # 基线微噪声：整数倍频率，保证周期无缝
    freqs = [2, 5, 11]
    amps = [rng.uniform(6.5, 9.5), rng.uniform(3.2, 5.0), rng.uniform(1.4, 2.4)]
    phases = [rng.uniform(0, 2 * math.pi) for _ in freqs]

    # 周期内的尖峰位置（避开左右边界），间距足够大
    count = rng.choice([2, 3])
    positions: list[float] = []
    attempts = 0
    while len(positions) < count and attempts < 200:
        attempts += 1
        p = rng.uniform(170, PERIOD - 170)
        if all(abs(p - q) > 280 for q in positions):
            positions.append(p)
    positions.sort()
    amplitudes = [rng.uniform(78, 108) for _ in positions]

    def y_at(x: float) -> float:
        y = MID
        for f, a, ph in zip(freqs, amps, phases):
            y += a * math.sin(2 * math.pi * f * x / PERIOD + ph)

        for p, amp in zip(positions, amplitudes):
            # 周期距离，跨边界也能正确叠加
            t = ((x - p + PERIOD / 2) % PERIOD) - PERIOD / 2

            # P 波（小隆起）
            y -= 0.10 * amp * gauss(t + 38, 9)
            # Q 波（小下凹）
            y += 0.12 * amp * gauss(t + 11, 3)
            # R 峰（陡峭上冲，力量感来源）
            y -= amp * gauss(t, 4.0)
            # S 波（深下凹）
            y += 0.34 * amp * gauss(t - 10, 5.5)
            # T 波（宽缓回弹）
            y -= 0.16 * amp * gauss(t - 38, 13)
        return y

    # 采样范围覆盖 [-PERIOD, 2PERIOD]，平移过程不露白
    step = 2
    x0, x1 = -PERIOD, 2 * PERIOD
    points = []
    x = x0
    while x <= x1:
        points.append((x, y_at(x)))
        x += step
    d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in points)

    scroll_dur = rng.uniform(15, 20)  # 秒，一个周期滚动时长

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{theme["bg"]}"/>',
        # 滚动层：从 -PERIOD 平移到 0，内容向右冲
        f'<g>'
        f'<animateTransform attributeName="transform" type="translate" '
        f'from="-{PERIOD} 0" to="0 0" dur="{scroll_dur:.1f}s" '
        f'repeatCount="indefinite"/>',
        f'<path d="{d}" fill="none" stroke="{theme["line"]}" '
        f'stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>',
    ]

    # 每个尖峰在三个周期副本上放置顶点与扩散冲击环
    for k, (p, amp) in enumerate(zip(positions, amplitudes)):
        peak_y = y_at(p)
        for copy in (-1, 0, 1):
            cx = p + copy * PERIOD
            # 顶点实心点
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{peak_y:.1f}" r="3.6" '
                f'fill="{theme["line"]}"/>'
            )
            # 两层错峰扩散环
            for ring_i, (dur, delay, max_r, max_op) in enumerate([
                (2.6, k * 1.15, 78, 0.55),
                (3.6, k * 1.15 + 0.9, 108, 0.32),
            ]):
                parts.append(
                    f'<circle cx="{cx:.1f}" cy="{peak_y:.1f}" r="8" '
                    f'fill="none" stroke="{theme["ring"]}" stroke-width="2.2" '
                    f'opacity="0">'
                    f'<animate attributeName="r" values="8;{max_r}" '
                    f'dur="{dur}s" begin="{delay:.2f}s" '
                    f'repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" '
                    f'values="{max_op};0" dur="{dur}s" '
                    f'begin="{delay:.2f}s" repeatCount="indefinite"/>'
                    f'</circle>'
                )

    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description="生成每日脉冲线 SVG（浅色+深色）")
    parser.add_argument("--out", default="assets", help="输出目录")
    parser.add_argument("--date", default=None, help="指定日期 YYYY-MM-DD")
    args = parser.parse_args()

    day = today_in_shanghai(args.date)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in THEMES:
        name = f"pulse-{theme_name}.svg"
        (out_dir / name).write_text(
            build_pulse(day, theme_name), encoding="utf-8"
        )
        print(f"generated {out_dir / name}")


if __name__ == "__main__":
    main()
