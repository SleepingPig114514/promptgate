#!/usr/bin/env python
"""接缝动作连续性诊断：逐帧帧差 + 光流平均位移。

为什么需要它：帧差只能回答「接得顺不顺」，回答不了「动没动」——接缝两侧两帧几乎
相同时，帧差同样很低，于是接缝在指标上「完美」，观感上却是停顿。光流（Farneback
平均位移幅度）给出的才是「每帧动了多少」。

判读：
  光流 < 20% 全片中位 = 近静止帧
  近静止帧的间隔如果恒定（例如全是 6）= 周期性重复帧（时间维压缩残留），不是慢动作
  接缝后 3 帧的均值远低于接缝前 = 段开头在复述锚帧

用法（本机 cv2 只在 py 里，用 py 跑）：
    py motion_flow.py 成片.mp4 --seams 124,248
"""

from __future__ import annotations

import argparse
import collections
import sys

import numpy as np


def load_gray(path: str):
    import cv2

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise SystemExit(f"打不开视频：{path}")
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    cap.release()
    if not frames:
        raise SystemExit(f"读不到帧：{path}")
    return frames


def analyse(path: str, seams: list[int], ratio: float):
    import cv2

    gray = load_gray(path)
    n = len(gray)
    small = [cv2.resize(g, (192, 112)) for g in gray]

    diffs = np.array(
        [np.abs(gray[i].astype(np.float32) - gray[i - 1].astype(np.float32)).mean()
         for i in range(1, n)]
    )
    flow = np.zeros(len(small) - 1)
    for i in range(1, len(small)):
        f = cv2.calcOpticalFlowFarneback(small[i - 1], small[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
        flow[i - 1] = np.sqrt((f ** 2).sum(axis=2)).mean()

    med_d, med_f = float(np.median(diffs)), float(np.median(flow))
    thr = med_f * ratio
    # 1 基帧号：第 i 帧（i>=2）的运动量是 flow[i-2]
    static = [i + 1 for i, v in enumerate(flow) if v < thr]

    print(f"  文件 {path}")
    print(f"  {n} 帧  帧差中位数 {med_d:.3f}  光流中位数 {med_f:.3f}")
    print(f"  近静止帧（光流 < {ratio:.0%} 中位 = {thr:.3f}）：{len(static)}/{len(flow)} "
          f"({len(static) / len(flow) * 100:.0f}%)")

    if static:
        gaps = [static[i + 1] - static[i] for i in range(len(static) - 1)]
        print(f"  近静止帧位置（前 40）：{static[:40]}")
        if gaps:
            hist = collections.Counter(gaps)
            top = sorted(hist.items(), key=lambda kv: -kv[1])[:4]
            print("  相邻间隔分布（最常见的几档）：" + "  ".join(f"{g}帧×{c}次" for g, c in top))
            main_gap, main_cnt = top[0]
            if main_cnt >= max(3, len(gaps) * 0.5) and main_gap > 1:
                print(f"  => 间隔高度集中在 {main_gap} 帧：这是周期性重复帧，不是慢动作")
                print(f"     丢弃方案：select='not(eq(mod(n,{main_gap}),0))' "
                      f"+ 帧率降到 {24 * (main_gap - 1) / main_gap:.0f}（24fps 时）")
                print(f"     注意 n 是 0 基输出帧号；上面报的帧号是 1 基，换算 (帧号-1) % {main_gap}")

    for seam in seams:
        if not (1 <= seam <= len(flow) + 1):
            print(f"  接缝 {seam} 超出范围，跳过")
            continue
        before = flow[max(0, seam - 4):seam - 1]
        after = flow[seam - 1:seam + 2]
        if len(before) == 0 or len(after) == 0:
            continue
        b, a = float(before.mean()) / med_f, float(after.mean()) / med_f
        flag = "  <-- 接缝后明显发停" if a < 0.5 * max(b, 1e-6) else ""
        print(f"  接缝@{seam}: 前3帧 {b:.2f}× 中位  后3帧 {a:.2f}× 中位{flag}")
        print("     邻域光流(×中位): " + " ".join(
            f"{v / med_f:.2f}" for v in flow[max(0, seam - 5):seam + 4]))

    if med_f > 0 and len(static) / len(flow) > 0.08:
        print("  => 近静止帧超过 8%，观感上会「一顿一顿」；先按上面的周期丢帧，再考虑加步数/拉长段长")
    elif med_f <= 0:
        print("  => 光流中位为 0，视频可能全是静态帧")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="接缝动作连续性诊断（帧差 + 光流）")
    ap.add_argument("video")
    ap.add_argument("--seams", default="", help="接缝帧号（1 基，逗号分隔），例如 124,248")
    ap.add_argument("--ratio", type=float, default=0.2, help="近静止阈值，占光流中位的比例")
    args = ap.parse_args()

    seams = [int(x) for x in args.seams.split(",") if x.strip()] if args.seams else []
    return analyse(args.video, seams, args.ratio)


if __name__ == "__main__":
    sys.exit(main())
