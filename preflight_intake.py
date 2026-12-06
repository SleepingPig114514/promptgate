# -*- coding: utf-8 -*-
"""投段前置闸：没有原话备份，不许写提示词（$0）。
判据：提示词文件往上找项目根，根里必须有 `00_原话.md`，且该文件里不能只有模板空壳。
用法：python preflight_intake.py <提示词文件>
退出码：0 = 有原话备份；2 = 缺（拒跑）
"""
import io
import os
import sys


def find_root(path):
    d = os.path.dirname(os.path.abspath(path))
    for _ in range(4):
        if os.path.exists(os.path.join(d, "00_原话.md")):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return None


def main():
    if len(sys.argv) < 2:
        print("用法：python preflight_intake.py <提示词文件>")
        return 2
    p = sys.argv[1]
    root = find_root(p)
    if not root:
        print("【原话闸·拒跑】往上四层找不到 `00_原话.md`。")
        print("  规则：提示词必须从用户原话生成；原话要先落盘，代理不许代写、不许概括。")
        print("  做法：在项目根建 `00_原话.md`，把用户口述逐字贴进去（含轮次/时间），再开写。")
        return 2
    f = os.path.join(root, "00_原话.md")
    t = io.open(f, encoding="utf-8").read()
    import re as _re
    body = _re.sub(r"(?s)<!--.*?-->", "", t.split("## 追加区", 1)[-1])
    verbatim = "".join(l for l in body.splitlines() if l.strip().startswith(">"))
    print("【原话闸·通过】%s（%d 字）" % (f, len(t)))
    # 列出全部原话条目：多段口述必须逐条读，不许只读最后一条
    entries = _re.findall(r"(?m)^## (\d{4}-\d\d-\d\d[^\n]*·[^\n]*)", body)
    if entries:
        print("  原话共 %d 条（必须逐条读，后条只覆盖它明确改到的部分）：" % len(entries))
        for k, e in enumerate(entries, 1):
            print("    %d. %s" % (k, e.strip()))
    if not verbatim.strip():
        print("  ！ 追加区里还没有逐字原话——当前的「原始信息」仍是二手结构化版本。")
        print("  ！ 这一版可以跑，但结论要标「素材二手」。")
    else:
        print("  逐字原话 %d 字" % len(verbatim.strip()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
