# -*- coding: utf-8 -*-
"""check_sources.py —— 核对 rules_v2 里每条规则的出处是否都在本工具的 skills/ 备份内。

只读：不改任何文件。按 `文件:行号` 找到备份文件并核行号不超界。

扫描范围：rules_v2/*/*.yaml 的活单元。跳过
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

import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(ROOT, "skills")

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


def live_yaml():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "rules_v2", "*", "*.yaml"))):
        segs = os.path.relpath(p, os.path.join(ROOT, "rules_v2")).replace("\\", "/").split("/")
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
    files = live_yaml()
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

    print("== check_sources：rules_v2 出处 vs skills/ 备份 ==")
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
