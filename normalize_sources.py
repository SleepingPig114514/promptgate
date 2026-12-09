# -*- coding: utf-8 -*-
"""把判据 source 里的「技能 §节名」补成「技能:行号」（$0）。

覆盖率之所以只有 4%，是因为 182 条判据里大部分 source 只写节名、没写行号，
核不到就等于没引用。这个脚本按节名在技能文件里找到标题行号，补进去。

扫描范围与 check_sources.py 同一套（ruleset_loader.unit_files）：只碰活单元，
跳过 `_`/`.` 开头的备份目录、集根散放的 META.yaml、`sub/` 标签库。

四类结果（按此顺序判，**同一 id 多文件出现只计一次**）：
    已有    source 里本来就带「技能:行号」——可核，不再动
    例外    source 写「用户准则／实测经验／无技能原文对应」——本就不该有行号，不是缺陷
    改      按节名查到真实行号并补上
    补不上  既没行号、也不是例外，且查不到——真缺陷
例外必须先于「补不上」判，否则规则集里的用户准则条会被天天报成缺陷。

用法：
    python normalize_sources.py --help
    python normalize_sources.py --dry      # 默认集，只看会改哪些
    python normalize_sources.py --dry --ruleset rulesets/v0.2_promptwriting
    python normalize_sources.py            # 真改（先 --dry 看清再动）
"""
import argparse
import glob
import io
import os
import re
import sys

import yaml

import ruleset_loader as rl

ROOT = os.path.dirname(os.path.abspath(__file__))
FALLBACK_RULESET = None   # 不兜底旧集：读不到 META 的 default 就报错，见 ruleset_loader.default_set()

# source 命中这些词 = 出处本来就不在技能里（用户准则 / 实测经验 / 明确写了无原文），
# 本来就不该有行号 → 例外，不是缺陷，不进「补不上」。
EXEMPT_RE = re.compile(r"用户准则|实测经验|无技能原文")

# 同一 id 的多份副本（L*/ 一份 + packs/ 一份）若判出不同状态，按最需要处理的那个记
RANK = {"exempt": 0, "same": 1, "failed": 2, "changed": 3}

# ── 技能定位：内联自 _archive/audit_all_skills.py ────────────────────────────
# 原来是 `from audit_all_skills import SKILLS, find_skill`；那模块归档进 _archive/ 后
# 根层直接 ModuleNotFoundError。真需要的只有这两个常量 + 一个函数，内联即可，
# 不把归档件搬回根层（根层只放活脚本）。本工具 `skills/` 查源备份优先，其次本机活技能目录。
SKILL_DIRS = [os.path.join(ROOT, "skills"),
              r"C:/Users/12/AppData/Local/hermes/profiles/comfyui/skills",
              r"D:/AI_agent_workspace/comfyUI/.agents/skills"]

# 本管线实际会读的技能（视频生成/AGENTS.md 五层清单 + 按题材加的）
SKILLS = [
    "h3-prompt-guide", "h3-prompt-writing", "h3-realtime-toon-cgi",
    "ksr-director-plus", "cinematic-storyboard-design", "cinema-director",
    "fight-video-create", "scene-tone-calibration", "ksrsdv7",
    "short-drama-video-prompts",
]


def find_skill(name):
    """技能名 → SKILL.md 绝对路径；找不到返回 None。"""
    for d in SKILL_DIRS:
        p = os.path.join(d, name, "SKILL.md")
        if os.path.exists(p):
            return p
        hits = glob.glob(os.path.join(d, "**", name, "SKILL.md"), recursive=True)
        if hits:
            return hits[0]
    return None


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


def normalize_source(src, idx):
    """把一条 source 里的「§节名」换成「技能:行号」；换不动就原样返回。"""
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
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="给判据 source 补「技能:行号」（零成本，纯本地查表）")
    ap.add_argument("--ruleset", default=None,
                    help="规则集名或路径（默认取 rulesets/*/META.yaml 里 default: true 的集）")
    ap.add_argument("--dry", action="store_true", help="只看会改哪些，不写盘")
    a = ap.parse_args(argv)

    try:
        dirs = rl.set_dirs(a.ruleset)
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        return 2

    idx = {}
    for sk in SKILLS:
        p = find_skill(sk)
        if p:
            idx[sk] = headings(p)
    # 计数按 id 去重：同一条判据在 L*/ 与 packs/ 各存一份，数两次会把结果放大一倍
    stats = {}       # id → changed / same / exempt / failed
    fails = {}       # id → (相对路径, id, source 摘要)
    exempts = {}     # id → (相对路径, id)
    files = rl.unit_files(dirs)
    for _, path in files:
        d = rl.read_doc(path)
        if not isinstance(d, dict) or not d.get("items"):
            continue
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        dirty = False
        for n, it in enumerate(d["items"]):
            if not isinstance(it, dict):
                continue
            src = str(it.get("source", ""))
            if not src:
                continue
            key = str(it.get("id") or "%s#%d" % (rel, n))
            if re.search(r"[a-zA-Z0-9_\-]+[:：]\s*\d", src):
                # 已有「技能:行号」= 可核；哪怕同时写了「用户准则」，也不该降级成例外
                st = "same"
            elif EXEMPT_RE.search(src):
                st = "exempt"
                exempts.setdefault(key, (rel, key))
            else:
                new = normalize_source(src, idx)
                if new != src:
                    it["source"] = new
                    dirty = True
                    st = "changed"
                else:
                    st = "failed"
                    fails.setdefault(key, (rel, key, src[:60]))
            prev = stats.get(key)
            if RANK.get(st, 9) > (RANK[prev] if prev else -1):
                stats[key] = st
        if dirty and not a.dry:
            io.open(path, "w", encoding="utf-8").write(
                yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200))
    cnt = {k: sum(1 for v in stats.values() if v == k)
           for k in ("changed", "same", "exempt", "failed")}
    _set_name = os.path.basename(os.path.normpath(dirs[0])) if dirs else a.ruleset
    print("规则集：%s（活单元 %d 个文件，定位到技能 %d / %d，判据 %d 条去重计）" %
          (_set_name, len(files), len(idx), len(SKILLS), len(stats)))
    print("补行号：改 %d 条，已有 %d 条，例外 %d 条（不核行号），补不上 %d 条%s" %
          (cnt["changed"], cnt["same"], cnt["exempt"], cnt["failed"],
           "（dry，未写盘）" if a.dry else ""))
    for rel, key in exempts.values():
        print("  例外 %s %s（source 声明为用户准则/实测经验/无原文，不核行号）" % (rel, key))
    for f in list(fails.values())[:15]:
        print("  补不上 %s %s ← %s" % f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
