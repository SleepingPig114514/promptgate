#!/usr/bin/env python
"""量两段接缝：seg1 末 N 帧 vs seg2 头 N 帧，逐帧 PSNR。

用法：
    py seam_measure.py seg1.mp4 seg2.mp4 [--tail 22] [--fps 24]

判据（PSNR）：>=30 dB 视为同一画面，人眼难辨；25-30 轻微差异；<25 能看出跳变。
二采路线下 22 帧锚不是逐位相等，实测落在 12 dB 量级也可能只是「精修过」，
所以先量一采 1 采基线的接缝做参照，再看二采有没有更差——单看绝对值容易误判。

两个 ffmpeg 坑（都踩过）：
  1. `-vsync` 在新版已移除，传了直接报 Option not found，退出码非 0。
  2. 不要用 `-ss`，尤其不要放在 `-i` 前面（那是关键帧快速 seek）。
     取指定帧号用滤镜 `select='gte(n\\,N)'`，才是精确的第 N 帧。
  3. 给原生 ffmpeg 的路径写 `C:/...`；MSYS 形式 `/c/...` 它不认（路径转换已关）。

读图用 PIL，不用 cv2——本机常有 cv2 与 numpy 的 ABI 冲突，PIL 更稳。
"""
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=nb_frames,width,height", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True).stdout.strip()
    w, h, n = out.split(",")[:3]
    return int(w), int(h), int(n)


def extract(src, outdir, count, start_frame=None):
    """精确抽帧：start_frame 用 select 滤镜，不用 -ss。"""
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        os.remove(os.path.join(outdir, f))
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", src]
    if start_frame is not None:
        # 逗号在滤镜里必须转义
        cmd += ["-vf", f"select='gte(n\\,{start_frame})',setpts=N/24/TB"]
    cmd += ["-frames:v", str(count), "-start_number", "0",
            os.path.join(outdir, "%03d.png")]
    subprocess.run(cmd, check=True)
    return sorted(os.path.join(outdir, f) for f in os.listdir(outdir))


def compare(a, b):
    ia = np.asarray(Image.open(a).convert("RGB"), dtype=np.int16)
    ib = np.asarray(Image.open(b).convert("RGB"), dtype=np.int16)
    if ia.shape != ib.shape:
        return None
    mse = float(((ia - ib).astype(np.float64) ** 2).mean())
    psnr = 10 * np.log10(255.0 ** 2 / mse) if mse > 0 else 99.0
    return mse, psnr, int(np.abs(ia - ib).max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("seg1")
    ap.add_argument("seg2")
    ap.add_argument("--tail", type=int, default=22, help="重叠帧数，ref2va 链路恒为 22")
    args = ap.parse_args()

    w1, h1, n1 = probe(args.seg1)
    w2, h2, n2 = probe(args.seg2)
    print(f"seg1: {w1}x{h1} {n1} 帧")
    print(f"seg2: {w2}x{h2} {n2} 帧")
    if (w1, h1) != (w2, h2):
        print(f"[!] 分辨率不一致，接缝无法逐像素比：{w1}x{h1} vs {w2}x{h2}")

    tmp = tempfile.mkdtemp(prefix="seam_")
    a = extract(args.seg1, os.path.join(tmp, "a"), args.tail, max(0, n1 - args.tail))
    b = extract(args.seg2, os.path.join(tmp, "b"), args.tail)
    print(f"\n提取：seg1 末 {len(a)} 帧（起自第 {n1-args.tail} 帧），seg2 头 {len(b)} 帧\n")

    rows = []
    print(f"{'帧':>3}  {'MSE':>10}  {'PSNR(dB)':>9}  {'最大差':>7}")
    for i, (fa, fb) in enumerate(zip(a, b), 1):
        r = compare(fa, fb)
        if r is None:
            continue
        mse, psnr, mx = r
        rows.append((i, mse, psnr, mx))
        if i <= 5 or i >= len(b) - 1:
            print(f"{i:>3}  {mse:>10.1f}  {psnr:>9.2f}  {mx:>7}")

    if not rows:
        print("\n[!] 没比出结果（尺寸不符或抽帧失败）")
        return
    ps = [r[2] for r in rows]
    print(f"\n平均 PSNR = {np.mean(ps):.2f} dB   最低 = {min(ps):.2f} dB（帧 {rows[ps.index(min(ps))][0]}）")
    print("判据：>=30 同一画面 / 25-30 轻微差异 / <25 能看出跳变")
    print("注意：二采后 22 帧锚本来就不是逐位相等，要和 1 采基线的接缝对照看，不要单看绝对值。")


if __name__ == "__main__":
    main()
