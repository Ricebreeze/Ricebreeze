#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日脉冲线（纯图形 · 无文字 · 随机长周期）
==========================================
白底黑线的滚动脉冲：随机漂移基线 + 多种随机脉冲形态
（经典 QRS / 尖锐单峰 / 衰减震荡 / 宽幅力量波），
脉冲间距、振幅、宽度、冲击环全部随机；
整个波形是一个很长的周期（约 4 个视口宽），
滚动近一分钟才循环一次，视觉上不重复。

以日期为种子；也可用 --seed 传入任意整数立即换一版。
同时生成浅色 / 深色两个主题，由 README 的 <picture> 自动切换。

仅使用 Python 标准库。

用法：
  python3 scripts/generate_art.py --out assets
  python3 scripts/generate_art.py --out assets --date 2026-12-13
  python3 scripts/generate_art.py --out assets --seed 42
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import random
from pathlib import Path
from zoneinfo import ZoneInfo

W, H = 1280, 360
L = W * 4  # 长周期：4 个视口宽，滚动约 1 分钟才循环
MID = H * 0.60

THEMES = {
    "light": {"bg": "#ffffff", "line": "#141414"},
    "dark": {"bg": "#0d1117", "line": "#e6edf3"},
}

# 脉冲类型权重
KINDS = ["qrs", "spike", "ring", "wide"]
KIND_WEIGHTS = [0.34, 0.24, 0.24, 0.18]


def today_in_shanghai(date_str: str | None) -> dt.date:
    if date_str:
        return dt.date.fromisoformat(date_str)
    return dt.datetime.now(ZoneInfo("Asia/Shanghai")).date()


def gauss(t: float, sigma: float) -> float:
    return math.exp(-(t * t) / (2 * sigma * sigma))


def periodic_noise(rng: random.Random, controls: int, amplitude: float):
    """周期化的平滑随机噪声：首尾控制点相同，保证循环无缝。"""
    vals = [rng.uniform(-1, 1) for _ in range(controls)]
    vals.append(vals[0])

    def f(x: float) -> float:
        u = (x % L) / L * controls
        i = int(u)
        frac = u - i
        s = (1 - math.cos(frac * math.pi)) / 2  # cosine 平滑
        return amplitude * (vals[i] * (1 - s) + vals[i + 1] * s)

    return f


def pulse_shape(kind: str, t: float, amp: float, width: float) -> float:
    """单个脉冲的纵向位移（y 向下为正，向上冲为负）。"""
    tt = t / width
    if kind == "qrs":
        # 经典心电图：P 波、Q 下凹、R 陡峰、S 深谷、T 回弹
        return (
            -0.10 * amp * gauss(tt + 38, 9)
            + 0.12 * amp * gauss(tt + 11, 3)
            - amp * gauss(tt, 4.0)
            + 0.34 * amp * gauss(tt - 10, 5.5)
            - 0.16 * amp * gauss(tt - 38, 13)
        )
    if kind == "spike":
        # 尖锐单峰 + 快速回落
        return -amp * gauss(tt, 3.4) + 0.28 * amp * gauss(tt - 16, 8)
    if kind == "ring":
        # 主峰后衰减振荡，像冲击波 / 地震波
        main = -amp * gauss(tt, 3.6)
        if tt >= 0:
            main += 0.55 * amp * math.exp(-tt / 30.0) * math.sin(tt * 0.42)
        return main
    # wide：宽幅力量波，缓起陡落
    return -amp * gauss(tt, 15) + 0.30 * amp * gauss(tt - 32, 18)


def build_pulse(day: dt.date, theme_name: str, seed_override: str | None) -> str:
    theme = THEMES[theme_name]
    seed = seed_override or day.isoformat()
    rng = random.Random(f"pulse-{seed}-{theme_name}")

    # 基线：缓慢漂移 + 中频抖动，都周期化
    drift = periodic_noise(rng, rng.randint(5, 8), rng.uniform(10, 20))
    tremble = periodic_noise(rng, rng.randint(18, 28), rng.uniform(2.5, 5.5))

    # 随机脉冲事件：随机间隔，偶尔出现爆发簇
    density = rng.uniform(0.85, 1.25)
    events: list[tuple[float, str, float, float]] = []
    x = rng.uniform(140, 320)
    while x < L - 140:
        kind = rng.choices(KINDS, weights=KIND_WEIGHTS, k=1)[0]
        amp = rng.uniform(62, 122)
        if kind == "ring":
            amp *= rng.uniform(1.05, 1.2)
        width = rng.uniform(0.8, 1.35)
        events.append((x, kind, amp, width))

        if rng.random() < 0.18:
            # 爆发簇：短时间内连续两个小脉冲
            x += rng.uniform(70, 120)
            kind2 = rng.choice(["spike", "qrs"])
            events.append((x, kind2, rng.uniform(45, 80), rng.uniform(0.7, 1.0)))
            x += rng.uniform(280, 540) / density
        else:
            x += rng.uniform(300, 620) / density

    def y_at(px: float) -> float:
        y = MID + drift(px) + tremble(px)
        for p, kind, amp, width in events:
            # 周期距离，跨边界也连续
            t = ((px - p + L / 2) % L) - L / 2
            y += pulse_shape(kind, t, amp, width)
        return y

    # 采样（覆盖 -L ~ 2L，平移过程不露白）
    step = 3
    points = []
    px = -L
    while px <= 2 * L:
        points.append((px, y_at(px)))
        px += step
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)

    scroll_dur = L / rng.uniform(62, 82)  # 滚动秒数

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{theme["bg"]}"/>',
        f'<g>'
        f'<animateTransform attributeName="transform" type="translate" '
        f'from="-{L} 0" to="0 0" dur="{scroll_dur:.1f}s" '
        f'repeatCount="indefinite"/>',
        f'<path d="{d}" fill="none" stroke="{theme["line"]}" '
        f'stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>',
    ]

    # 脉冲顶点 + 随机冲击环（只给一部分脉冲加环）
    for p, kind, amp, width in events:
        peak_y = y_at(p)
        for copy in (-1, 0, 1):
            cx = p + copy * L
            parts.append(
                f'<circle cx="{cx:.1f}" cy="{peak_y:.1f}" r="3.4" '
                f'fill="{theme["line"]}"/>'
            )
            if rng.random() < 0.62:
                ring_count = 2 if rng.random() < 0.4 else 1
                for ri in range(ring_count):
                    dur = rng.uniform(2.2, 3.8)
                    delay = rng.uniform(0, dur) + ri * rng.uniform(0.7, 1.1)
                    max_r = rng.uniform(58, 104) * (1.0 if ri == 0 else 1.25)
                    max_op = rng.uniform(0.30, 0.55)
                    parts.append(
                        f'<circle cx="{cx:.1f}" cy="{peak_y:.1f}" r="8" '
                        f'fill="none" stroke="{theme["line"]}" stroke-width="2.2" '
                        f'opacity="0">'
                        f'<animate attributeName="r" values="8;{max_r:.0f}" '
                        f'dur="{dur:.2f}s" begin="{delay:.2f}s" '
                        f'repeatCount="indefinite"/>'
                        f'<animate attributeName="opacity" '
                        f'values="{max_op:.2f};0" dur="{dur:.2f}s" '
                        f'begin="{delay:.2f}s" repeatCount="indefinite"/>'
                        f'</circle>'
                    )

    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(description="生成随机长周期脉冲线 SVG")
    parser.add_argument("--out", default="assets", help="输出目录")
    parser.add_argument("--date", default=None, help="指定日期 YYYY-MM-DD")
    parser.add_argument("--seed", default=None, help="随机种子（任意字符串/数字）")
    args = parser.parse_args()

    day = today_in_shanghai(args.date)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme_name in THEMES:
        name = f"pulse-{theme_name}.svg"
        (out_dir / name).write_text(
            build_pulse(day, theme_name, args.seed), encoding="utf-8"
        )
        print(f"generated {out_dir / name}")


if __name__ == "__main__":
    main()
