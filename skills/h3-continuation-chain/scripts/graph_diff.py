#!/usr/bin/env python
"""对比两份 ComfyUI API 格式工作流（模板 / 存档 / 实跑快照）。

用法：
    py graph_diff.py A.json B.json            # A=左（基线），B=右（新版）
    py graph_diff.py A.json B.json --quiet    # 只列差异，不列共同项

输出三栏，正是判断「两份图是否真的同构」需要的东西：
  1. 仅左 / 仅右有的节点（带 class_type）
  2. 连线差异：节点.输入: 旧源 → 新源
  3. 共有节点的参数差异（非连线值）

为什么不用肉眼：节点一多（30+）一定漏，而且漏的正好是连线——
连线错不会报错，只会静默跑成另一回事。
"""
import json
import sys


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def edges(d):
    e = {}
    for k, n in d.items():
        for a, v in n.get("inputs", {}).items():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                e[(k, a)] = v[0]
    return e


def params(d):
    out = {}
    for k, n in d.items():
        for a, v in n.get("inputs", {}).items():
            if not (isinstance(v, list) and len(v) == 2 and isinstance(v[0], str)):
                out[(k, a)] = v
    return out


def key(item):
    k = item[0]
    return (int(k) if k.isdigit() else 10 ** 9, k)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pa, pb = sys.argv[1], sys.argv[2]
    quiet = "--quiet" in sys.argv
    A, B = load(pa), load(pb)
    print(f"== {pa}  vs  {pb} ==")
    print(f"节点数 {len(A)} vs {len(B)}")

    onlyA = sorted(set(A) - set(B), key=lambda k: (int(k) if k.isdigit() else 10 ** 9, k))
    onlyB = sorted(set(B) - set(A), key=lambda k: (int(k) if k.isdigit() else 10 ** 9, k))
    if onlyA:
        print("\n仅左有:")
        for k in onlyA:
            print(f"  {k:>5} {A[k].get('class_type')}")
    if onlyB:
        print("\n仅右有:")
        for k in onlyB:
            print(f"  {k:>5} {B[k].get('class_type')}")
    if not onlyA and not onlyB and not quiet:
        print("\n节点集合：完全一致")

    ea, eb = edges(A), edges(B)
    chg = [(k, a, ea[(k, a)], eb[(k, a)]) for (k, a) in ea if (k, a) in eb and ea[(k, a)] != eb[(k, a)]]
    if chg:
        print("\n连线改了:")
        for k, a, x, y in sorted(chg, key=key):
            print(f"  {k}.{a}: [{x}] → [{y}]")
    gone = [(k, a, ea[(k, a)]) for (k, a) in ea if (k, a) not in eb]
    if gone:
        print("\n左有右无的连边:")
        for k, a, x in sorted(gone, key=key)[:12]:
            print(f"  {k}.{a} ← [{x}]")
    new = [(k, a, eb[(k, a)]) for (k, a) in eb if (k, a) not in ea]
    if new:
        print("\n右新增连边:")
        for k, a, x in sorted(new, key=key)[:12]:
            print(f"  {k}.{a} ← [{x}]")

    pa_, pb_ = params(A), params(B)
    pd = [(k, a, pa_[(k, a)], pb_[(k, a)]) for (k, a) in pa_ if (k, a) in pb_ and pa_[(k, a)] != pb_[(k, a)]]
    if pd:
        print("\n参数不同:")
        for k, a, x, y in sorted(pd, key=key):
            print(f"  {k}.{a}: {x!r} → {y!r}")
    if not (onlyA or onlyB or chg or gone or new or pd):
        print("\n两份图逐节点、逐连线、逐参数完全一致")


if __name__ == "__main__":
    main()
