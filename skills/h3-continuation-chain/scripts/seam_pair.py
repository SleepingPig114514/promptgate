# -*- coding: utf-8 -*-
"""逐缝对量：每条接缝用自己的局部基准判「真跳 / 正常 / 重复帧」。

为什么不跟全片中位比：同一成片里各段的帧内运动能量不同（实测相邻两段
5.51 与 9.72），全局中位会把一条好缝和一条烂缝读成差不多的数。

用法（必须用 py 跑，本机 python 无 cv2）：
    py seam_pair.py 段1.mp4 段2.mp4 [段3.mp4 ...]
    py seam_pair.py 段1.mp4 段2.mp4 --dir "D:/.../output/video"
"""
import os
import sys

import cv2
import numpy as np


def load_gray(path):
    cap = cv2.VideoCapture(path)
    out = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        out.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    return out


def d(a, b):
    return float(np.mean(np.abs(a - b)))


def judge(ratio):
    if ratio < 0.5:
        return "重复帧：该段多裁 1-3 帧（音频同量）"
    if ratio <= 1.25:
        return "正常接续"
    if ratio <= 1.3:
        return "边缘，肉眼看片再定"
    return "真跳：内容变了，去生成侧查（首段精修路径 / 上下文 / 参考）"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    base = "."
    if "--dir" in sys.argv:
        base = sys.argv[sys.argv.index("--dir") + 1]
        args = [a for a in args if a != base]
    if len(args) < 2:
        print(__doc__)
        return 2

    clips = []
    for name in args:
        p = name if os.path.isabs(name) or os.path.exists(name) else os.path.join(base, name)
        if not os.path.exists(p):
            print(f"  找不到 {p}")
            return 2
        clips.append((os.path.basename(p), load_gray(p)))

    print(f"  {'接缝':<30}{'段内基准':>10}{'A末→B首':>10}{'倍数':>8}   判定")
    bad = 0
    for i in range(len(clips) - 1):
        (na, fa), (nb, fb) = clips[i], clips[i + 1]
        inside_a = d(fa[-2], fa[-1]) if len(fa) > 1 else float("nan")
        inside_b = d(fb[0], fb[1]) if len(fb) > 1 else float("nan")
        seam = d(fa[-1], fb[0])
        ref = inside_a if inside_a > 1e-6 else inside_b
        ratio = seam / ref if ref > 1e-6 else float("inf")
        verdict = judge(ratio)
        if ratio < 0.5 or ratio > 1.3:
            bad += 1
        print(f"  {na[:13]} → {nb[:13]:<14}{ref:>10.2f}{seam:>10.2f}{ratio:>8.2f}×   {verdict}")
        # 后段自身节奏，用来区分「跳一下就好」还是「整段错位」
        tail = "  ".join(
            f"B{k}={d(fb[0], fb[k]):.2f}" for k in (1, 2, 3) if len(fb) > k
        )
        print(f"      B 内部: {tail}   (B首→B2 若与上面倍数同量级，说明 B 自身节奏就大)")

    print(f"\n  异常缝 {bad} / {len(clips) - 1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
