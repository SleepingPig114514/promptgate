# -*- coding: utf-8 -*-
"""check_sources.py —— 核对当前规则集里每条规则的出处是否都在本工具的 skills/ 备份内。

只读：不改任何文件。按 `文件:行号` 找到备份文件并核行号不超界。

扫描范围：<规则集>/*/*.yaml 的活单元（默认集 rulesets/v0.1_antidestroy，用 --ruleset 换）。跳过
  - 任何 `_` 开头的路径段（备份／已合并目录，与 pipeline._is_live_unit 同判据）
  - `sub/`（标签库，不是规则）
  - `packs/`（由 build_packs.py 从 L* 生成，selfcheck 已校验逐字节同步，重复计入只会噪声）
`source:` 行里可含多个出处，用 ＋ ／ ｜ ｜ , 分隔；`／:63` 这类省略文件名的写法沿用同一行前一个文件。

输出三类：
  ① 未备份    —— 引用的文件在 skills/ 下找不到
  ② 行号超界  —— 文件在，引用行号大于文件总行数
  ③ 无文件:行号 —— 该条 source 里没有任何 `文件:行号` 形式的引用（无法自动核对，如「用户准则」）

exit：存在 ① 或 ② → 1；③ 仅提示，不计入退出码。
"""

import argparse
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(ROOT, "skills")

# ── 规则集解析：与 judge.py / pipeline.py 同一套（CLI > env > 默认集）──
DEFAULT_RULESET = "rulesets/v0.1_antidestroy"   # 默认集（相对 ROOT 的路径；换集用 --ruleset）
RULESETS_DIR = os.path.join(ROOT, "rulesets")


def _looks_like_ruleset(path):
    """一个目录算规则集：含 packs/ 或 L1_space/（有实体单元，不是空骨架）。"""
    return (os.path.isdir(path)
            and (os.path.isdir(os.path.join(path, "packs"))
                 or os.path.isdir(os.path.join(path, "L1_space"))))


def _ruleset_candidates(name):
    """规则集名/相对路径 → 候选目录：先按相对 ROOT 的路径，再按 rulesets/<名>。"""
    return (os.path.join(ROOT, name), os.path.join(RULESETS_DIR, name))


def available_rulesets():
    """可用的规则集（相对 ROOT 的路径，如 rulesets/v0.1_antidestroy），报错时列给人看。"""
    out, seen = [], set()
    names = [DEFAULT_RULESET] + [os.path.basename(p)
                                for p in sorted(glob.glob(os.path.join(RULESETS_DIR, "*")))]
    for nm in names:
        for cand in _ruleset_candidates(nm):
            if _looks_like_ruleset(cand):
                key = os.path.abspath(cand)
                if key not in seen:
                    seen.add(key)
                    out.append(os.path.relpath(key, ROOT).replace("\\", "/"))
                break
    return out


def resolve_ruleset(name=None):
    """规则集名/相对路径 → 绝对路径。先试 <ROOT>/<名>，再试 <ROOT>/rulesets/<名>；都没有 → exit 2。"""
    nm = (name or os.environ.get("PROMPTGATE_RULESET") or DEFAULT_RULESET).strip() or DEFAULT_RULESET
    for cand in _ruleset_candidates(nm):
        if _looks_like_ruleset(cand):
            return os.path.abspath(cand)
    avail = available_rulesets()
    print("【参数错】找不到规则集：%s（可用：%s）" % (nm, "、".join(avail) if avail else "无"))
    sys.exit(2)

DETAIL_CAP = 40

# 路径:行号。路径允许中文（references 下的中文文件名），但不带空格、括号、引号。
CITE_RE = re.compile(
    r"(?P<path>[A-Za-z0-9_\-./\u4e00-\u9fff]+?)[:：]"
    r"(?P<lines>\d+(?:\s*[-\u2013\u2014]\s*\d+)?(?:\s*[,，]\s*\d+(?:\s*[-\u2013\u2014]\s*\d+)?)*)"
)
# 省略文件名的续写：`／:63`、`｜:181`、`,:12`
BARE_RE = re.compile(
    r"(?:／|｜|\||＋|\+|,|，|、)\s*[:：](\d+(?:\s*[-\u2013\u2014]\s*\d+)?)"
)


def skill_units():
    """skills/ 下的技能目录名（不含 creative 两层里的，另外单独拼）。"""
    out = []
    if not os.path.isdir(SKILLS):
        return out
    for e in sorted(os.listdir(SKILLS)):
        p = os.path.join(SKILLS, e)
        if os.path.isdir(p) and not e.startswith("."):
            out.append(e)
    return out


UNITS = skill_units()


def _file_in(d):
    """目录优先取 SKILL.md；不是目录就当文件。"""
    if os.path.isdir(d):
        s = os.path.join(d, "SKILL.md")
        return s if os.path.isfile(s) else None
    return d if os.path.isfile(d) else None


def resolve(path, line_text=""):
    """按 技能目录 / 技能.md / 技能/SKILL.md / creative 两层 / 工具根 的顺序找备份文件。

    找不到、且路径是相对写法（`flows/x.md`、`SKILL.md`）时，用同一行里出现过的技能名补前缀。
    """
    p = path.replace("\\", "/")
    cands = []
    has_sep = "/" in p or "." in p
    if has_sep:
        cands.append(os.path.join(SKILLS, p))
        cands.append(os.path.join(SKILLS, "creative", p))
        cands.append(os.path.join(ROOT, p))
    for c in cands:
        f = _file_in(c)
        if f:
            return f
    if p.startswith("../") or p.startswith("skills/"):
        return None
    # 裸技能名：h3-prompt-guide:203
    if not has_sep:
        for c in (os.path.join(SKILLS, p), os.path.join(SKILLS, p + ".md"),
                  os.path.join(SKILLS, p, "SKILL.md"),
                  os.path.join(SKILLS, "creative", p),
                  os.path.join(SKILLS, "creative", p, "SKILL.md"),
                  os.path.join(ROOT, p + ".py")):
            f = _file_in(c)
            if f:
                return f
    # 相对写法：同一行里先出现的技能名做前缀（fight-video-create … flows/01-完整模式.md）
    if has_sep and not os.path.isabs(p):
        for u in UNITS:
            if u in line_text and not p.startswith(u + "/"):
                for c in (os.path.join(SKILLS, u, p), os.path.join(SKILLS, "creative", u, p)):
                    f = _file_in(c)
                    if f:
                        return f
    return None


def line_count(path):
    b = open(path, "rb").read()
    if not b:
        return 0
    return b.count(b"\n") + (0 if b.endswith(b"\n") else 1)


def live_yaml(root):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "*", "*.yaml"))):
        segs = os.path.relpath(p, root).replace("\\", "/").split("/")
        if any(s.startswith("_") for s in segs):
            continue
        if segs[0] in ("sub", "packs"):
            continue
        out.append(p)
    return out


def parse_numbers(expr):
    nums = []
    for part in re.split(r"[,，]", expr):
        part = part.strip()
        m = re.match(r"^(\d+)(?:\s*[-\u2013\u2014]\s*(\d+))?$", part)
        if not m:
            continue
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        nums.append(hi)  # 只核上界
    return nums


def main():
    ap = argparse.ArgumentParser(description="核对规则集每条规则的出处是否都在 skills/ 备份内（只读）")
    ap.add_argument("--ruleset", default=None,
                    help="规则集名/路径（默认 rulesets/v0.1_antidestroy，也可用 PROMPTGATE_RULESET）")
    _a = ap.parse_args()
    root = resolve_ruleset(_a.ruleset)
    files = live_yaml(root)
    missing, over, nofmt = [], [], []
    n_src = n_ref = 0
    for path in files:
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        item = None
        for line in io.open(path, encoding="utf-8"):
            m = re.match(r"\s*-\s*id:\s*(\S+)", line)
            if m:
                item = m.group(1)
            m = re.match(r"\s*source:\s*(.*)$", line)
            if not m:
                continue
            n_src += 1
            text = m.group(1).strip()
            events = [(x.start(), "cite", x) for x in CITE_RE.finditer(text)]
            events += [(x.start(), "bare", x) for x in BARE_RE.finditer(text)]
            events.sort(key=lambda t: t[0])
            last = None  # (path, resolved)
            found = 0
            for _, kind, mm in events:
                if kind == "cite":
                    p = mm.group("path")
                    # 中文路径片段（如「轴线：180°」）不当文件
                    if ":" in p or "：" in p:
                        continue
                    if "/" not in p and "." not in p and not re.match(r"^[a-z0-9][a-z0-9-]{2,}$", p):
                        continue
                    expr = mm.group("lines")
                    fpath = resolve(p, text)
                    last = (p, fpath)
                else:
                    if not last:
                        continue
                    p, fpath = last
                    expr = mm.group(1)
                for n in parse_numbers(expr):
                    n_ref += 1
                    if not fpath:
                        missing.append((rel, item, p, expr))
                        break
                    total = line_count(fpath)
                    if n > total:
                        over.append((rel, item, p, expr, total,
                                     os.path.relpath(fpath, ROOT).replace("\\", "/")))
                        break
                found += 1
            if not found:
                nofmt.append((rel, item, text[:80]))

    print("== check_sources：%s 出处 vs skills/ 备份 =="
          % os.path.relpath(root, ROOT).replace("\\", "/"))
    print("单元文件 %d 个 · source 行 %d 条 · 可解析引用 %d 处" % (len(files), n_src, n_ref))
    print("① 未备份 %d 条 · ② 行号超界 %d 条 · ③ 无可核对引用 %d 条" %
          (len(missing), len(over), len(nofmt)))
    print("（③ 不计入退出码：多为「用户准则／实测经验」这类本来就没有技能原文的条目）")

    shown = 0
    for rel, item, p, expr in missing:
        if shown >= DETAIL_CAP:
            break
        print("  [未备份] %s · %s → %s:%s" % (rel, item, p, expr))
        shown += 1
    for rel, item, p, expr, total, f in over:
        if shown >= DETAIL_CAP:
            break
        print("  [行号超界] %s · %s → %s:%s（文件仅 %d 行：%s）" % (rel, item, p, expr, total, f))
        shown += 1
    for rel, item, text in nofmt:
        if shown >= DETAIL_CAP:
            break
        print("  [无可核对] %s · %s → %s" % (rel, item, text))
        shown += 1
    if shown >= DETAIL_CAP and (len(missing) + len(over) + len(nofmt)) > DETAIL_CAP:
        print("  …… 明细只印前 %d 行，共 %d 条" %
              (DETAIL_CAP, len(missing) + len(over) + len(nofmt)))

    return 1 if (missing or over) else 0


if __name__ == "__main__":
    sys.exit(main())
