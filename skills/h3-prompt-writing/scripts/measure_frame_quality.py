#!/usr/bin/env python
"""画面质量分项度量：区分「发灰/发糊（缺中频）」与「条痕」。

用法（必须用带 cv2 的解释器，Windows 上是 `py`）：
    py measure_frame_quality.py ours.png ref_a.png ref_b.png
    py measure_frame_quality.py *.png --json

输出两类数字：
  全局：平均饱和 / 灰度均值 / 全局对比(std) / 动态范围(p2-p98)
  分块（默认 64 px）：块内对比中位与 p90 / 近空白块占比 / 高频能量中位与 p90

判读（经验区间，见 references/style-control-layers.md 「二·B」）：
  块内对比中位 ≈13 + 近空白块 ≥27% + 高频中位 ≈14  → 缺中频，删 haze / 景深 / bloom，改硬光比
  以上三项靠近干净参照（18-23 / 3-22% / 60-115）→ 不是发灰问题，去查条痕与编码
全局饱和和对比往往不区分好坏（实测我们的反而更高），不要拿它们下结论。
"""

import json
import sys

import cv2
import numpy as np


def measure(path, block=64):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        return {"file": path, "error": "cannot read"}
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    stds, laps = [], []
    for y in range(0, h - block + 1, block):
        for x in range(0, w - block + 1, block):
            blk = gray[y:y + block, x:x + block]
            stds.append(float(blk.std()))
            laps.append(float(cv2.Laplacian(blk, cv2.CV_32F).var()))
    stds = np.array(stds) if stds else np.array([0.0])
    laps = np.array(laps) if laps else np.array([0.0])
    p2, p98 = np.percentile(gray, 2), np.percentile(gray, 98)

    return {
        "file": path,
        "size": f"{w}x{h}",
        "sat": round(float(hsv[..., 1].mean()), 1),
        "gray_mean": round(float(gray.mean()), 1),
        "global_std": round(float(gray.std()), 1),
        "range_p2_p98": round(float(p98 - p2), 1),
        "blocks": int(len(stds)),
        "block_std_median": round(float(np.median(stds)), 1),
        "block_std_p90": round(float(np.percentile(stds, 90)), 1),
        "empty_block_pct": round(float((stds < 5).mean() * 100), 1),
        "hf_median": round(float(np.median(laps)), 1),
        "hf_p90": round(float(np.percentile(laps, 90)), 1),
    }


def main(argv):
    as_json = "--json" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    rows = [measure(p) for p in paths]
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    head = (f"{'file':28} {'size':11} {'sat':>6} {'gstd':>6} {'range':>6}"
            f"{'blkStd':>7} {'空块%':>7} {'hfMed':>7} {'hfP90':>8}")
    print(head)
    print("-" * len(head))
    for r in rows:
        if "error" in r:
            print(f"{r['file'][:28]:28} {r['error']}")
            continue
        name = r["file"].split("/")[-1].split("\\")[-1][:28]
        print(f"{name:28} {r['size']:11} {r['sat']:6.1f} {r['global_std']:6.1f}"
              f" {r['range_p2_p98']:6.1f} {r['block_std_median']:7.1f}"
              f" {r['empty_block_pct']:7.1f} {r['hf_median']:7.1f} {r['hf_p90']:8.1f}")
    print("\n判读：blkStd 中位 ≈13、空块 ≥27%、hfMed ≈14 → 缺中频（删 haze/景深/bloom，改硬光比）")
    print("      三项接干净参照（18-23 / 3-22% / 60-115）→ 不是发灰问题，去查条痕与编码")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
