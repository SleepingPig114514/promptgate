# -*- coding: utf-8 -*-
"""check_sources.py —— 核对当前规则集里每条规则的出处是否都在本工具的 skills/ 备份内。

只读：不改任何文件。按 `文件:行号` 找到备份文件并核行号不超界。

扫描范围：<规则集>/*/*.yaml 的活单元（默认集 rulesets/v0.1_antidestroy，用 --ruleset 换）。跳过
  - 任何 `_` 开头的路径段（备份／已合并目录，与 pipeline._is_live_unit 同判据）
  - `sub/`（标签库，不是规则）
  - `packs/`（由 build_packs.py 从 L* 生成，selfcheck 已校验逐字节同步，重复计入只会噪声）
`source:` 行里可含多个出处，用 ＋ ／ ｜ ｜ , 分隔；`／:63` 这类省略文件名的写法沿用同一行前一个文件。

输出四类：
  ① 未备份    —— 引用的文件在 skills/ 下找不到
  ② 行号超界  —— 文件在，引用行号大于文件总行数
  ③ 无文件:行号 —— 该条 source 里没有任何 `文件:行号` 形式的引用（无法自动核对，如「用户准则」）
  ④ 引文漂移  —— `文件:行号` 后面紧跟的「引文」已经不在那一行（行号漂了，或原文被改写）。
                 行号不超界、内容却换了，是 ② 抓不到的一类失效，所以单列。

④ 的判定（对每处引用）：
  · 取引用后面紧跟的「…」原文（允许中间夹 `§3.7`／`｜` 这类标签；支持嵌套「」）。
  · 取目标行（`a-b` 取整段，并向后多看 2 行容许引文换行）原文 → 归一化
    （去空白、去全半角标点与 Markdown 符号 `*` `#` `>` `|`、全角数字转半角）。
  · 主探针 = 引文核心的前 20 字（先剥 `§一`／`原则 25`／`症状表` 这类引用标签）。
  · 主探针不中 → 算「有序块覆盖率」：引文里 ≥70% 的字是否仍按顺序写在该行（只认 ≥3 字的命中块）。
    引文被原文插了括号、或作者自己缩写（`tactics……观众看到的是…`）时主探针必断，靠这条兜住。
  · 三类：相符（探针命中或覆盖率达标）／漂移（两者都不中）／无法比对（无引文、引文过短、未备份）。

exit：④ 漂移 > 0 → 6（优先，好与 ①② 的 1 区分）；否则 ① 或 ② → 1（原有语义）；全过 → 0；③ 仅提示，不计入。
"""

import argparse
import glob
import io
import os
import re
import sys
from difflib import SequenceMatcher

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
        m = re.match(r"^(\d+)(?:\s*[-–—]\s*(\d+))?$", part)
        if not m:
            continue
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        nums.append(hi)  # 只核上界
    return nums


# ── ④ 引文漂移：核对「引文」是否还写在引用的那一行 ──────────────────────────
QUOTE_OPEN, QUOTE_CLOSE = "「", "」"
PROBE_LEN = 20            # 主探针长度：引文核心前 20 字
MIN_CORE = 6              # 核心短于此 → 无法比对
MIN_BLOCK = 3             # 覆盖率只认 ≥3 字的有序命中块（零散单字不算）
COVER_MIN = 0.7           # 覆盖率阈值：引文里 ≥70% 的字仍按顺序写在目标行
WINDOW = 2                # 比对窗口向后多看 N 行（引文允许换行）
DRIFT_EXIT = 6            # ④ 有漂移时的退出码（0/1/2 已被 正常/①②/参数错 占用）

# 归一化时丢弃的字符：空白 + 全半角标点 + Markdown 符号
_DROP = frozenset(
    " \t\r\n\u3000\u00a0"                              # 空白
    "*`#>|~^_=+-–—"                                    # Markdown/连接符号
    "'\"‘’“”「」『』《》〈〉【】〔〕（）()[]{}｛｝"        # 引号 / 括号
    "，,。.、；;：:！!？?／/·…％%＃＠＆＊＋＝｜\\/§$&@%"  # 全半角标点
)
# 引用后面的标签间隔：`§3.7「…」`、`:28｜「…」`（不跨到下一处引用：路径含字母/汉字，不在集合内）
_GAP_RE = re.compile(r"[ \t§0-9.．,、:：|｜]{0,12}(?=「)")
# 引用标签：剥掉再取探针（`原则 25` / `§一` / `症状表·` 是作者加的标注，不是被引原文）
_LABEL_RE = re.compile(
    r"^(?:§[\s0-9.．一二三四五六七八九十]*|原则\s*\d+|症状表|"
    r"第[一二三四五六七八九十百]+[章节条]|详见|例如)"
)


def norm_text(s):
    """归一化：全角→半角、去空白/标点/Markdown 符号、去圈号（①②）。"""
    out = []
    for ch in s:
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:          # 全角 ASCII
            ch = chr(o - 0xFEE0)
            o = ord(ch)
        if ch in _DROP:
            continue
        if 0x2460 <= o <= 0x2473:          # ①-⑳
            continue
        out.append(ch)
    return "".join(out)


def quote_at(text, pos):
    """从 pos 起取「…」，允许前面夹 `§3.7`／`｜` 这类标签；支持嵌套「」。

    返回 (引文, 结束位置)；取不到返回 (None, pos)。
    """
    if pos < len(text) and text[pos] == QUOTE_OPEN:
        start = pos
    else:
        m = _GAP_RE.match(text, pos)
        if not m:
            return None, pos
        start = m.end()
    depth = 0
    for j in range(start, len(text)):
        if text[j] == QUOTE_OPEN:
            depth += 1
        elif text[j] == QUOTE_CLOSE:
            depth -= 1
            if depth == 0:
                return text[start + 1:j], j + 1
    return text[start + 1:], len(text)


def quote_core(q):
    """剥掉引文开头的引用标签（§一／原则 25／症状表…）。"""
    s = q.strip()
    for _ in range(4):
        s2 = _LABEL_RE.sub("", s).strip()
        if not s2 or s2 == s:
            break
        s = s2
    return s


def parse_spans(expr):
    """`131` / `117-118` / `203,258` → [(lo, hi), …]"""
    spans = []
    for part in re.split(r"[,，]", expr):
        m = re.match(r"^(\d+)(?:\s*[-–—]\s*(\d+))?$", part.strip())
        if not m:
            continue
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        spans.append((lo, hi))
    return spans


_LINES = {}


def file_lines(fp):
    """读文件行（带缓存，避免同一文件重复读）。"""
    if fp not in _LINES:
        try:
            _LINES[fp] = io.open(fp, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            _LINES[fp] = []
    return _LINES[fp]


def cover_ratio(nq, seg):
    """引文有多少字仍按顺序出现在目标行里（只认 ≥MIN_BLOCK 字的命中块）。

    比「连续子串命中」宽容：引文里被原文插了括号、或作者自己缩写了（tactics……观众看到的是…）
    时，主探针必然断，但实质内容还在，这里按有序块占比判定。
    """
    if not nq:
        return 0.0
    sm = SequenceMatcher(None, nq, seg, autojunk=False)
    got = sum(b.size for b in sm.get_matching_blocks() if b.size >= MIN_BLOCK)
    return got / float(len(nq))


def quote_verdict(q, fp, expr):
    """核对一处引用：→ ("ok"|"drift"|"skip", info)。

    ok    ：主探针命中，或有序块覆盖率达标（引文是节引/缩写/中间插了括号）
    drift ：两者都不中 —— 该行已经不写这句话了
    skip  ：无引文 / 引文过短 / 文件未备份（未备份已计入 ①）
    """
    if not q:
        return "skip", {"why": "无引文"}
    if not fp:
        return "skip", {"why": "未备份"}
    core = quote_core(q)
    nc = norm_text(core)
    if len(nc) < MIN_CORE:
        return "skip", {"why": "引文过短"}

    probe = nc[:PROBE_LEN]
    lines = file_lines(fp)
    actual, best = "", 0.0
    for lo, hi in parse_spans(expr):
        head = lo - 1
        seg = norm_text("\n".join(lines[max(0, head):hi + WINDOW]))
        if not actual and 0 <= head < len(lines):
            actual = lines[head]
        if probe in seg:
            return "ok", {"cov": 1.0}
        cov = cover_ratio(nc, seg)
        best = max(best, cov)
        if cov >= COVER_MIN:
            return "ok", {"cov": cov}

    where = 0
    needle = nc[:12]
    for i, ln in enumerate(lines, 1):
        if needle in norm_text(ln):
            where = i
            break
    return "drift", {"actual": actual, "cov": best, "where": where}



def main():
    ap = argparse.ArgumentParser(description="核对规则集每条规则的出处是否都在 skills/ 备份内（只读）")
    ap.add_argument("--ruleset", default=None,
                    help="规则集名/路径（默认 rulesets/v0.1_antidestroy，也可用 PROMPTGATE_RULESET）")
    _a = ap.parse_args()
    root = resolve_ruleset(_a.ruleset)
    files = live_yaml(root)
    missing, over, nofmt = [], [], []
    drift = []                      # ④ (rel, item, path, expr, 引文, info)
    n_src = n_ref = 0
    n_qok = n_qskip = 0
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
                # ④ 引文漂移：核对紧跟这处引用的「引文」是否还写在该行（未备份的已由 ① 计入，不再重复）
                q, _ = quote_at(text, mm.end())
                verdict, info = quote_verdict(q, fpath, expr)
                if verdict == "drift":
                    drift.append((rel, item, p, expr, q, info))
                elif verdict == "ok":
                    n_qok += 1
                elif fpath:
                    n_qskip += 1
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
    print("④ 引文漂移 %d 条 · 引文相符 %d 条 · 无法比对 %d 条（共比对 %d 处引用）" %
          (len(drift), n_qok, n_qskip, len(drift) + n_qok + n_qskip))
    print("（④ 核的是「这一行是否还写着引号里那句话」；行号没超界但内容被改写／行号漂了，② 抓不到）")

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

    # ④ 明细单独一块，别打乱上面 ①②③ 的输出
    for rel, item, p, expr, q, info in drift[:DETAIL_CAP]:
        print("  [漂移] %s · %s → %s:%s" % (rel, item, p, expr))
        print("        引文：%s…" % (q or "")[:20].replace("\n", " "))
        actual = (info.get("actual") or "").strip() or "（空行）"
        print("        实际：%s…" % actual[:20].replace("\n", " "))
        if info.get("where"):
            print("        （这句引文现位于第 %d 行）" % info["where"])
    if len(drift) > DETAIL_CAP:
        print("  …… 漂移明细只印前 %d 条，共 %d 条" % (DETAIL_CAP, len(drift)))

    if drift:
        print("（④ 有 %d 条漂移 → exit %d；①② 单独出现仍是 exit 1，两者同时出现时按 ④ 报 %d）"
              % (len(drift), DRIFT_EXIT, DRIFT_EXIT))
        return DRIFT_EXIT
    if missing or over:
        return 1                      # ① 未备份 / ② 行号超界：原有语义
    return 0


if __name__ == "__main__":
    sys.exit(main())
