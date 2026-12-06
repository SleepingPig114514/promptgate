#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""音频包络与接缝跳变量测（纯标准库，任何解释器都能跑）。

用途：判「接缝处音频断不断」时，不要靠耳朵也不要比形容词。逐段和成片各量一条 RMS 曲线，
段尾与下段头一并排，跳变倍数直接算出来。

用法：
    py audio_env.py 成片.mp4 [段2.mp4 段3.mp4 ...] [--step 0.25] [--seam 5.15,10.30]

输出：
    - 每个文件：时长、开头 1 秒均值、结尾 1 秒均值、按 step 的 RMS 曲线
    - --seam 给的每个时间点：之前 3 个窗 / 之后 3 个窗的 RMS，以及跳变倍数

ffmpeg 定位顺序：--ffmpeg 参数 → $FFMPEG → ComfyUI 便携包里的 imageio_ffmpeg → PATH。
注意 ffmpeg 是原生程序：绝对路径写 C:/… 形式，MSYS 的 /c/… 会报 No such file or directory。
"""

from __future__ import annotations

import argparse
import array
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

COMFY_CANDIDATES = [
    r"D:/AI_agent_workspace/comfyUI/ComfyUI_windows_portable/python_embeded/Lib/site-packages/imageio_ffmpeg/binaries",
]


def find_ffmpeg(explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("FFMPEG")
    if env and Path(env).exists():
        return env
    for d in COMFY_CANDIDATES:
        p = Path(d)
        if p.is_dir():
            for f in sorted(p.glob("ffmpeg*.exe")):
                return str(f)
    which = shutil.which("ffmpeg")
    if which:
        return which
    raise SystemExit("找不到 ffmpeg：用 --ffmpeg 指定，或设 $FFMPEG")


def to_wav(ffmpeg: str, src: Path) -> Path:
    """转成 16k 单声道 wav，放在当前目录（相对路径不会触发 MSYS 路径转换问题）。"""
    out = Path(tempfile.mkstemp(suffix=".wav", prefix="_env_")[1])
    cmd = [ffmpeg, "-y", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "16000", "-f", "wav", out.name]
    r = subprocess.run(cmd, cwd=str(out.parent))
    if r.returncode != 0 or not out.exists():
        raise SystemExit(f"ffmpeg 转换失败：{src}")
    return out


def load(wav_path: Path) -> tuple[array.array, int]:
    w = wave.open(str(wav_path))
    sr = w.getframerate()
    raw = w.readframes(w.getnframes())
    w.close()
    a = array.array("h")
    a.frombytes(raw)
    return a, sr


def rms(samples: array.array, sr: int, t0: float, t1: float) -> float:
    i0 = max(0, int(t0 * sr))
    i1 = min(len(samples), int(t1 * sr))
    if i1 <= i0:
        return 0.0
    s = 0.0
    for v in samples[i0:i1]:
        s += v * v
    return math.sqrt(s / (i1 - i0)) / 32768.0


def envelope(samples: array.array, sr: int, step: float):
    dur = len(samples) / sr
    rows = []
    t = 0.0
    while t + step <= dur + 1e-6:
        rows.append((round(t, 2), rms(samples, sr, t, t + step)))
        t += step
    return dur, rows


def main() -> int:
    ap = argparse.ArgumentParser(description="音频包络与接缝跳变")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--step", type=float, default=0.25, help="包络窗口秒数")
    ap.add_argument("--seam", default="", help="接缝时间点，逗号分隔绝对秒数")
    ap.add_argument("--ffmpeg", default=None)
    args = ap.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    seams = [float(x) for x in args.seam.split(",") if x.strip()]

    for name in args.files:
        src = Path(name)
        if not src.exists():
            print(f"  缺失 {src}", file=sys.stderr)
            continue
        tmp = to_wav(ffmpeg, src)
        try:
            samples, sr = load(tmp)
            dur, rows = envelope(samples, sr, args.step)
            first = rms(samples, sr, 0.0, 1.0)
            last = rms(samples, sr, max(0.0, dur - 1.0), dur)
            print(f"\n  {src.name}  {dur:.2f}s  开头1秒 {first:.4f}  结尾1秒 {last:.4f}")
            print("     " + "  ".join(f"{t:.2f}:{v:.3f}" for t, v in rows))
            for seam in seams:
                if seam <= 0.3 or seam >= dur - 0.3:
                    continue
                pre = [rms(samples, sr, seam - k * args.step, seam - (k - 1) * args.step) for k in (3, 2, 1)]
                post = [rms(samples, sr, seam + (k - 1) * args.step, seam + k * args.step) for k in (1, 2, 3)]
                ratio = post[0] / max(pre[-1], 1e-6)
                flag = "OK" if 0.5 <= ratio <= 2.0 else "跳变"
                print(f"     接缝 {seam:.2f}s  前 {'/'.join(f'{v:.4f}' for v in pre)}"
                      f"  后 {'/'.join(f'{v:.4f}' for v in post)}  {ratio:.2f}x  {flag}")
        finally:
            tmp.unlink(missing_ok=True)

    print("\n  判据：接缝前后 0.5–2.0× 为连续；>2× 是“下段开头突然顶起来”（先查 non_diegetic_music 是否写了音乐）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
