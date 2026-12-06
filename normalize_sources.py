# -*- coding: utf-8 -*-
"""把判据 source 里的「技能 §节名」补成「技能:行号」（$0）。
覆盖率之所以只有 4%，是因为 182 条判据里大部分 source 只写节名、没写行号，
核不到就等于没引用。这个脚本按节名在技能文件里找到标题行号，补进去。
用法：python normalize_sources.py --dry     # 只看会改哪些
      python normalize_sources.py           # 真改
"""
import glob
import io
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from audit_all_skills import SKILLS, find_skill  # noqa: E402


def headings(path):
    """{归一化标题: 行号}，标题去掉编号与符号。"""
    out = {}
    for i, l in enumerate(io.open(path, encoding="utf-8", errors="replace").read().splitlines(), 1):
        s = l.strip()
        if not (s.startswith("## ") or s.startswith("### ") or s.startswith("# ")):
            continue
        t = s.lstrip("#").strip()
        out[re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", t)] = i
        m = re.match(r"([0-9]+(?:\.[0-9]+)*)", t)
        if m:
            out[m.group(1)] = i
    return out


def main():
    dry = "--dry" in sys.argv
    idx = {}
    for sk in SKILLS:
        p = find_skill(sk)
        if p:
            idx[sk] = headings(p)
    changed = same = failed = 0
    fails = []
    for path in glob.glob(os.path.join(ROOT, "rules_v2", "**", "*.yaml"), recursive=True):
        if os.sep + "_" in path:
            continue
        d = yaml.safe_load(io.open(path, encoding="utf-8"))
        if not isinstance(d, dict) or not d.get("items"):
            continue
        dirty = False
        for it in d["items"]:
            src = str(it.get("source", ""))
            if not src:
                continue
            if re.search(r"[a-zA-Z0-9_\-]+[:：]\s*\d", src):
                same += 1
                continue
            new = src
            for sk, hd in idx.items():
                if sk not in new and not any(k in new for k in ("guide", "writing", "ksr", "cinema", "fight", "scene")):
                    continue
                if sk not in new and sk not in src:
                    continue
                # 在 source 里找 §X.Y 或节名，换成 技能:X
                mm = re.search(r"§?\s*([0-9]+\.[0-9]+)", new)
                if mm and mm.group(1) in hd:
                    new = new.replace(mm.group(0), "%s:%d" % (sk, hd[mm.group(1)]), 1)
                else:
                    # 按节名模糊匹配
                    for key, ln in hd.items():
                        if len(key) >= 4 and key in re.sub(r"[^\u4e00-\u9fa5A-Za-z0-9]", "", src):
                            new = new + "；行号 %s:%d" % (sk, ln)
                            break
            if new != src:
                it["source"] = new
                dirty = True
                changed += 1
            else:
                failed += 1
                fails.append((path.split("rules_v2")[-1], it.get("id"), src[:60]))
        if dirty and not dry:
            io.open(path, "w", encoding="utf-8").write(
                yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200))
    print("补行号：改 %d 条，已有 %d 条，补不上 %d 条%s" %
          (changed, same, failed, "（dry，未写盘）" if dry else ""))
    for f in fails[:15]:
        print("  补不上 %s %s ← %s" % f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
