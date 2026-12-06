# -*- coding: utf-8 -*-
"""在 latent 张量里核对续接锚：钉住区对不对、裁几帧、有没有内部 spike。

零 GPU、不采样——比“跑一段看掉不掉帧”快三个量级，也比看观感可靠。

必须用带 torch 的解释器跑（本机是 python_embeded，`py`/`python` 里没有 torch）：

    D:/.../python_embeded/python.exe latent_align.py clip_00001.safetensors clip_00002.safetensors
    ... latent_align.py a.safetensors b.safetensors --pin-tokens 12

输出三块：
  1) B 前若干 token 在 A 里各自最像哪一个 —— 应严格是 A 的尾部、且逐 token 递增 1
  2) 钉住区残差对比（对位 vs 错开一个 token），差 4 倍以上才算对齐判据成立
  3) 各自内部相邻 token 距离，看钉住区边界有没有 spike
"""
import argparse
import os
import sys


def load(path):
    try:
        from safetensors import safe_open
    except ImportError:
        sys.exit("需要 safetensors：用 ComfyUI 的 python_embeded 解释器跑")
    with safe_open(path, framework="pt") as f:
        keys = list(f.keys())
        if "video" not in keys:
            sys.exit(f"{os.path.basename(path)} 里没有 video 键，实际键：{keys}")
        return f.get_tensor("video")[0]      # (C, T, H, W)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prev")
    ap.add_argument("cur")
    ap.add_argument("--pin-tokens", type=int, default=12,
                    help="上下文占多少 latent token（39 帧=12，22 帧=7，5 帧=2）")
    ap.add_argument("--head", type=int, default=14, help="打印前多少个 token 的最近邻")
    a = ap.parse_args()

    A, B = load(a.prev), load(a.cur)
    Ta, Tb = A.shape[1], B.shape[1]
    print(f"  {os.path.basename(a.prev)}  {tuple(A.shape)}   T={Ta}")
    print(f"  {os.path.basename(a.cur)}  {tuple(B.shape)}   T={Tb}")

    d = lambda x, y: float((x - y).abs().mean())

    print("\n  1) 本段前部 token 在上一段里的最近邻")
    for t in range(min(a.head, Tb)):
        best = min(range(Ta), key=lambda s: d(B[:, t], A[:, s]))
        print(f"     B[{t:>2}] → A[{best:>2}]   {d(B[:, t], A[:, best]):7.4f}")
    print("     ↑ 前 pin-tokens 个应严格等于 A 的尾部连续段；之后应跳到“内容无关”的初值")

    m = min(a.pin_tokens, Tb, Ta)
    print(f"\n  2) 钉住区残差（取前 {m} 个 token）")
    on = [d(B[:, t], A[:, Ta - m + t]) for t in range(m)]
    off = [d(B[:, t], A[:, Ta - m + t - 1]) for t in range(1, m)]
    if on:
        print(f"     对位     均值 {sum(on)/len(on):.4f}   最大 {max(on):.4f}")
    if off:
        print(f"     错开一 token 均值 {sum(off)/len(off):.4f}   最大 {max(off):.4f}")
        ratio = (sum(off) / len(off)) / max(1e-9, sum(on) / len(on))
        print(f"     倍数 {ratio:.1f}×  " +
              ("✓ 对位成立，裁切数与上下文一致" if ratio > 2 else
               "✗ 对位不成立——上下文长度或 trim 与真实重叠不符"))

    print("\n  3) 各自内部相邻 token 距离（边界看第 %d→%d）" % (m - 1, m))
    for name, X in (("prev", A), ("cur", B)):
        vals = [d(X[:, k], X[:, k + 1]) for k in range(X.shape[1] - 1)]
        mean = sum(vals) / len(vals)
        print(f"     {name}: 均值 {mean:.4f}  中位 {sorted(vals)[len(vals)//2]:.4f}  最大 {max(vals):.4f}")
        if len(vals) > m:
            band = vals[max(0, m - 3):m + 3]
            print(f"       边界附近 {[round(v, 3) for v in band]}" +
                  ("  ← 与均值持平，断裂不在 latent 里" if max(band) < mean * 1.6 else
                   "  ← 边界 spike，生成侧在钉住区结束处断开了"))


if __name__ == "__main__":
    main()
