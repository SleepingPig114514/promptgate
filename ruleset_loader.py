# -*- coding: utf-8 -*-
"""ruleset_loader.py —— 规则集的唯一加载处（判据条目的读法只在这里定义）。

以前 judge.py / pipeline.py / build_packs.py / skill_intake.py 各自内联读 L*/，
要支持「通用集 + 风格集叠加」就得改四处。现在收拢到这里：

    find_ruleset(name_or_path)  名/相对路径/绝对路径 → 规则集目录绝对路径
    parse_spec(spec)            'A+B' / 'A + B' → 有序目录列表（每集先展开 META.includes）
    load(spec)                  → (items, meta)：按序读 L*/**/*.yaml 的活 items，每条加 _from
    default_set()               → META 里 default: true 的那一个（多于一个报错；没有回退 v0.1）
    list_sets()                 → 每集 {name, total, default, purpose, includes}

口径（与改前的 skill_intake.load_ruleset 逐条一致）：
  · 只读 L*/ 下的 yaml；`_` 开头的备份目录与 packs/sub 跳过；
  · 顶格 `retired:` 之后的条目不计数；
  · 条目字段只取 id/layer/file + name/ask/source/fail_hint/spec（verify 等其余字段不搬）。

叠加语义：`A+B` 先 A 后 B；includes 先基集后本集（父先子后）。同一 id 再出现时——
内容（除 file/_from 外的字段）完全相同 → 去重、保留先出现的；不同 → 直接报错，
把 id 与两个集名都列出来。**不做静默覆盖**：判据冲突必须由人裁决，不许加载器替人挑。

只依赖标准库 + PyYAML。本模块不打印、不 exit——调用方决定怎么报错。
"""
import glob
import os
import re

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
RULESETS_DIR = os.path.join(ROOT, "rulesets")
FALLBACK_DEFAULT = os.path.join("rulesets", "v0.1_antidestroy")

# 条目里会被搬进 dict 的字段（与旧 load_ruleset 完全一致）
ITEM_KEYS = ("name", "ask", "source", "fail_hint", "spec")
# 判「同 id 是否同内容」时不参与比较的字段：它们只说明条目从哪来
NON_CONTENT_KEYS = ("file", "_from")

_ID_RE = re.compile(r"^- id:\s*\S")
_KEY_RE = re.compile(r"^  ([a-z_]+):(.*)$")
_NEXT_KEY_RE = re.compile(r"^  [a-z_]+:")
# 顶格 key（items:/retired:/output_format:/…）：条目块到此为止，不并进条目字段
_TOP_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*:")


class RulesetError(Exception):
    """规则集加载失败（调用方决定退出码）。"""


class RulesetNotFound(RulesetError):
    """名/路径找不到，或目录里没有活判据文件。"""


class RulesetSpecError(RulesetError):
    """spec 写法不合法（空段、includes 成环、找不到被 include 的集）。"""


class RulesetConflict(RulesetError):
    """同一 id 在两个集里内容不同。"""


# ---------------------------------------------------------------- 基础

def _rel(path):
    try:
        r = os.path.relpath(path, ROOT)
    except ValueError:
        r = path
    return r.replace("\\", "/")


def _set_name(rs_dir):
    """集名 = 目录名（与路径怎么写无关，`_from` 和报错都用它）。"""
    return os.path.basename(os.path.normpath(rs_dir))


def _files(rs_dir):
    """L*/**/*.yaml（递归），跳过 `_` 开头的备份目录与 packs/sub。"""
    pat = os.path.join(rs_dir, "L*", "**", "*.yaml")
    out = []
    for f in sorted(glob.glob(pat, recursive=True)):
        inner = os.path.relpath(f, rs_dir).replace("\\", "/").split("/")[:-1]
        if any(s.startswith("_") or s in ("packs", "sub") for s in inner):
            continue
        out.append(f)
    return out


def _read_meta(rs_dir):
    """META.yaml → dict；缺失或坏格式 → {}（不在这里报错，报错留给调用方判）。"""
    p = os.path.join(rs_dir, "META.yaml")
    if not os.path.isfile(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            data = yaml.safe_load(f)
    except Exception:  # noqa: BLE001 —— 坏 META 只影响元信息，不影响判据读取
        return {}
    return data if isinstance(data, dict) else {}


def available_sets():
    """rulesets/ 下的集名（有 META.yaml 或 L*/ yaml 的目录），排序。"""
    out = []
    if not os.path.isdir(RULESETS_DIR):
        return out
    for e in sorted(os.listdir(RULESETS_DIR)):
        d = os.path.join(RULESETS_DIR, e)
        if not os.path.isdir(d) or e.startswith((".", "_")):
            continue
        if os.path.isfile(os.path.join(d, "META.yaml")) or _files(d):
            out.append(e)
    return out


def _looks_like_set(rs_dir):
    return os.path.isdir(rs_dir) and bool(_files(rs_dir))


# ---------------------------------------------------------------- find_ruleset

def find_ruleset(name_or_path):
    """`v0.1_antidestroy` / `rulesets/v0.1_antidestroy` / 绝对路径 → 目录绝对路径。

    找不到 → RulesetNotFound，消息里列可用集名。
    """
    nm = (name_or_path or "").strip()
    if not nm:
        raise RulesetNotFound("规则集名为空（可用：%s）" % ("、".join(available_sets()) or "无"))
    cands = [nm] if os.path.isabs(nm) else [
        os.path.join(ROOT, nm),
        os.path.join(RULESETS_DIR, nm),
        os.path.abspath(nm),
    ]
    for c in cands:
        if _looks_like_set(c):
            return os.path.abspath(c)
    # 目录在但没活判据：说清是哪种失败，别只丢一句「找不到」
    for c in cands:
        if os.path.isdir(c):
            raise RulesetNotFound(
                "规则集目录里没有 L*/ 下的 yaml：%s" % _rel(os.path.abspath(c)))
    raise RulesetNotFound("找不到规则集：%s（可用：%s）"
                          % (nm, "、".join(available_sets()) or "无"))


# ---------------------------------------------------------------- parse_spec

def _expand(rs_dir, spec_so_far, stack):
    """深度优先展开 includes（父先子后）。stack 存路径链，用来报环。"""
    abs_dir = os.path.abspath(rs_dir)
    if abs_dir in stack:
        chain = " → ".join(_set_name(x) for x in stack + [abs_dir])
        raise RulesetSpecError("includes 成环：%s" % chain)
    meta = _read_meta(abs_dir)
    inc = meta.get("includes") or []
    if isinstance(inc, str):
        inc = [inc]
    if not isinstance(inc, list):
        raise RulesetSpecError("%s 的 META.includes 不是列表：%r"
                               % (_set_name(abs_dir), meta.get("includes")))
    got = []
    for one in inc:
        try:
            sub = _resolve_include(str(one), abs_dir)
        except RulesetNotFound as e:
            raise RulesetSpecError("%s 的 includes 里有一项解析不了：%s"
                                   % (_set_name(abs_dir), e))
        got.extend(_expand(sub, spec_so_far, stack + [abs_dir]))
    got.append(abs_dir)
    return got


def _resolve_include(one, host_dir):
    """includes 里的集名：先按全局查找（rulesets/ 下），再按「与本集同级」找。

    同级查找让整套规则集放在 rulesets/ 之外（实验集、别人给的风格包）时
    includes 也能写成相对名，不必写绝对路径。
    """
    try:
        return find_ruleset(one)
    except RulesetNotFound:
        sibling = os.path.join(os.path.dirname(host_dir), one)
        if _looks_like_set(sibling):
            return os.path.abspath(sibling)
        raise


def parse_spec(spec):
    """'A+B' / 'A + B' / 单个 → 有序目录列表（含 includes 展开；重复目录只留第一次）。"""
    raw = (spec or "").strip()
    if not raw:
        raise RulesetSpecError("规则集 spec 为空（可用：%s）"
                               % ("、".join(available_sets()) or "无"))
    parts = [p.strip() for p in raw.split("+")]
    if any(not p for p in parts):
        raise RulesetSpecError("规则集叠加写法有多余的 `+`：%r" % spec)
    out = []
    for p in parts:
        for d in _expand(find_ruleset(p), spec, []):
            if d not in out:
                out.append(d)
    return out


# ---------------------------------------------------------------- 解析 YAML 块

def _unquote(raw):
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        s = s[1:-1]
        if s and raw.strip()[0] == "'":
            s = s.replace("''", "'")
    return s


def _parse_file(path, rs_dir):
    """一个 L*/*.yaml → 活条目 dict 列表（口径同旧 load_ruleset，逐行读）。"""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    file_layer = ""
    for ln in lines:
        if ln.startswith("layer:"):
            file_layer = ln.split(":", 1)[1].strip()
            break
    # 顶格 `retired:` 之后是退役条，不计入活判据
    cut = len(lines)
    for i, ln in enumerate(lines):
        if ln.startswith("retired:"):
            cut = i
            break
    starts = [i for i, ln in enumerate(lines[:cut]) if _ID_RE.match(ln)]
    items = []
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else cut
        # 条目块到下一个 `- id:` 或第一个顶格 key 为止（顶格 key 是整份文件的，
        # 不是这一条的；旧实现把它并进最后一条的字段，属解析串味）
        for j in range(i + 1, end):
            if _TOP_KEY_RE.match(lines[j]):
                end = j
                break
        block = lines[i:end]
        item = {"id": block[0].split(":", 1)[1].strip(),
                "layer": file_layer,
                "file": _rel(path)}
        j = 1
        while j < len(block):
            m = _KEY_RE.match(block[j])
            if not m:
                j += 1
                continue
            key, val = m.group(1), m.group(2)
            if key in ITEM_KEYS:
                buf = [val]
                j += 1
                while j < len(block) and not _NEXT_KEY_RE.match(block[j]):
                    buf.append(block[j])
                    j += 1
                item[key] = _unquote("\n".join(buf))
            else:
                j += 1
        items.append(item)
    return items


def _content(item):
    """判同 id 是否同内容：去掉 file/_from 后的可比较视图。"""
    return {k: v for k, v in item.items() if k not in NON_CONTENT_KEYS}


# ---------------------------------------------------------------- load

def load(spec):
    """按序加载 → (items, meta)。

    items: 每条 dict 带 `_from: <集名>`；同 id 同内容去重（留先出现），同 id 不同内容报错。
    meta:  {spec, sets:[{name, path, purpose, default, includes, version, counts}], total}
    """
    dirs = parse_spec(spec)
    items = []
    seen = {}          # id -> (content, item, set_name)
    sets = []
    for d in dirs:
        name = _set_name(d)
        meta = _read_meta(d)
        sets.append({
            "name": name,
            "path": _rel(d),
            "purpose": str(meta.get("purpose") or "").strip(),
            "default": bool(meta.get("default")),
            "includes": list(meta.get("includes") or []) if meta.get("includes") else [],
            "version": str(meta.get("version") or ""),
            "counts": meta.get("counts") or {},
        })
        for path in _files(d):
            for item in _parse_file(path, d):
                item["_from"] = name
                ident = item["id"]
                content = _content(item)
                if ident in seen:
                    old_content, old_item, old_name = seen[ident]
                    if old_content == content:
                        continue      # 完全一致：去重，留先出现的
                    raise RulesetConflict(
                        "同 id 内容不同，拒绝加载：%s（%s ↔ %s）\n"
                        "  %s → %s\n  %s → %s"
                        % (ident, old_name, name,
                           old_name, old_item.get("file"), name, item.get("file")))
                seen[ident] = (content, item, name)
                items.append(item)
    return items, {"spec": spec, "sets": sets, "total": len(items)}


# ---------------------------------------------------------------- default / list

def _default_dirs():
    """扫 rulesets/*/META.yaml，返回 default: true 的目录列表（按集名排序）。"""
    out = []
    if os.path.isdir(RULESETS_DIR):
        for e in sorted(os.listdir(RULESETS_DIR)):
            d = os.path.join(RULESETS_DIR, e)
            if not os.path.isdir(d) or e.startswith((".", "_")):
                continue
            if _read_meta(d).get("default") is True:
                out.append(os.path.abspath(d))
    return out


def default_set():
    """默认集目录绝对路径。多个 default: true → RulesetError；一个都没有 → 回退 v0.1。"""
    got = _default_dirs()
    if len(got) > 1:
        raise RulesetError(
            "多个规则集都标了 default: true：%s；只能留一个（其余改 false）"
            % "、".join(_set_name(d) for d in got))
    if got:
        return got[0]
    return os.path.abspath(os.path.join(ROOT, FALLBACK_DEFAULT))


def list_sets():
    """[ {name, total, default, purpose, includes} ]，按集名排序。

    total 用真实加载条数（判据以文件为准）；加载失败时退回 META.counts.total。
    """
    rows = []
    if not os.path.isdir(RULESETS_DIR):
        return rows
    for e in sorted(os.listdir(RULESETS_DIR)):
        d = os.path.join(RULESETS_DIR, e)
        if not os.path.isdir(d) or e.startswith((".", "_")):
            continue
        if not (os.path.isfile(os.path.join(d, "META.yaml")) or _files(d)):
            continue
        meta = _read_meta(d)
        try:
            total = len(load(d)[0])
        except RulesetError:
            counts = meta.get("counts") or {}
            total = counts.get("total", 0) if isinstance(counts, dict) else 0
        inc = meta.get("includes") or []
        rows.append({
            "name": e,
            "total": total,
            "default": meta.get("default") is True,
            "purpose": str(meta.get("purpose") or "").strip(),
            "includes": list(inc) if isinstance(inc, (list, tuple)) else [str(inc)],
        })
    return rows
