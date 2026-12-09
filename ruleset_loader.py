# -*- coding: utf-8 -*-
"""ruleset_loader.py —— 规则集的唯一加载处（判据条目的读法只在这里定义）。

以前 judge.py / pipeline.py / build_packs.py / skill_intake.py 各自内联读 L*/，
要支持「通用集 + 风格集叠加」就得改四处。现在收拢到这里：

    find_ruleset(name_or_path)  名/相对路径/绝对路径 → 规则集目录绝对路径
    parse_spec(spec)            'A+B' / 'A + B' → 有序目录列表（每集先展开 META.includes）
    spec_text(spec)             参数/环境变量/默认集 → 一个 spec 串（缺省走 META 的 default: true；
                                 一个 default 都没有才回退 v0.1 并告警）
    set_dirs(spec)              spec 串 → 目录列表（含 env 与默认集解析）
    load(spec, tags=None)       → (items, meta)：按序读 L*/**/*.yaml 的活 items，每条加 _from/_file；
                                  tags 选中 _cond/ 下的条件条时才把它们并进来（默认不加载）
    tag_index(rs_dir)           → _cond/ 固定编号清单（编号表 COND_AXIS_ORDER/COND_ORDER 的唯一出处）
    resolve_tags(spec, rs_dir)  → **唯一标签解析器**：none/编号/轴值/简名/all → [unit]；
                                  未知名/越界编号 → RulesetSpecError（带可用清单）
    cond_units(rs_dir, tags)    → _cond/** 条件单元（unit/axis/条件/layer/items），tags 走 resolve_tags
    cond_axes(rs_dir)           → 按轴分组的条件单元，供 `judge tags` 打印
    default_set()               → META 里 default: true 的那一个（多于一个报错；没有回退 v0.1）
    list_sets()                 → 每集 {name, total, default, purpose, includes}

整份单元文件（unit/layer/items/output_format 那种 packs/A.yaml）也只在这里读：
    read_doc(path)              yaml.safe_load 的唯一封装（调用方不再各自 open）
    unit_files(dirs)            活单元文件 [(集目录, 路径)]：跳过 `_`/`.` 段、根上散放 yaml、sub/
    sub_files(dirs)             sub/*.yaml 标签库 [(集目录, 路径)]
    item_layer_map(dirs)        item id → 层号（L1…L8；小层取 owner）

口径：
  · 只读 L*/ 下的 yaml；`_` 开头的备份目录与 packs/sub 跳过；
  · 读法与 read_doc 同一套（yaml.safe_load）：活条目 = 顶层 `items`，
    顶层 `retired` 不计入；文件里没有 `items`（只放 output_format 等）→ 空列表，不是错误；
  · 条目字段只取 id/layer/file + name/ask/source/fail_hint/spec（verify 等其余字段不搬）。

叠加语义：`A+B` 先 A 后 B；includes 先基集后本集（父先子后）。同一 id 再出现时——
内容（除 file/_from 外的字段）完全相同 → 去重、保留先出现的；不同 → 直接报错，
把 id 与两个集名都列出来。**不做静默覆盖**：判据冲突必须由人裁决，不许加载器替人挑。

只依赖标准库 + PyYAML。本模块不 exit、不打印错误——调用方决定怎么报错；
唯一的输出是 spec_text 在「没有任何 default: true」回退 v0.1 时向 stderr 打一行警告。
"""
import functools
import glob
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
RULESETS_DIR = os.path.join(ROOT, "rulesets")
# 不设兜底集：读不到 default 就报错。兜底到某个具名集会变成「第二真相源」——
# 旧集归档后兜底只会指向不存在的目录，META 写坏时还会悄悄跑旧判据（2026-12-09 起如此）。
FALLBACK_DEFAULT = None

# 条目里会被搬进 dict 的字段。
# `applies_if` 必须在这里：它决定条目在什么条件下才判，loader 若吞掉它，下游
# should_run 只能看到 None、一律当 always 跑——条件条会静默全跑（这就是「吞字段」）。
ITEM_KEYS = ("name", "ask", "source", "fail_hint", "spec", "applies_if", "tag")
# 判「同 id 是否同内容」时不参与比较的字段：它们只说明条目从哪来
NON_CONTENT_KEYS = ("file", "_file", "_from")

# should_run 认得的 applies_if 值（唯一出处）。不在集合里的值不再静默当 always：
# should_run 返回「按 always 处理」但带 why，skill_intake.lint 计不合格并打印。
# 完整集合 = 下列基础 7 个 ＋ `_cond/` 里声明的全部「条件」（模块末尾派生，见
# applies_values()：条件标签一旦定义就是合法的 applies_if，不该两处各写一份）。
BASE_APPLIES_VALUES = ("always", "fight_only", "toon_style", "speed_check",
                       "has_dialogue", "has_cut", "has_multi_shot")
# 条件判据目录（六轴标签树）：默认不加载，--tags 选中才并入库
COND_DIR = "_cond"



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
    """有活判据（L*/ 下的 yaml）或有生成好的包（packs/*.yaml）就算一套集。

    packs-only 的集（自检临时集、只交付三包的风格包）也算：plan / judge 的单元本来就是
    「整份单元文件」这一级，缺 L* 源文件不该判它不存在。
    """
    if not os.path.isdir(rs_dir):
        return False
    return bool(_files(rs_dir)) or bool(glob.glob(os.path.join(rs_dir, "packs", "*.yaml")))


# ---------------------------------------------------------------- find_ruleset

def find_ruleset(name_or_path):
    """`<集名>` / `rulesets/<集名>` / 绝对路径 → 目录绝对路径。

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
                "规则集目录里既没有 L*/ 下的 yaml，也没有 packs/*.yaml：%s"
                % _rel(os.path.abspath(c)))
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

def _parse_file(path, rs_dir):
    """一个 L*/*.yaml → 活条目 dict 列表。

    读法与 read_doc 同一个（yaml.safe_load）：之前手搓逐行的实现会把多行标量与
    文件原文差尾部空行与缩进（`ask` 结尾多出 `\\n\\n    `），同一文件两套读法、
    一套对一套错。活条目只取顶层 `items`；顶层 `retired` 不参与；
    顶层没有 `items`（只放 output_format 等）→ 空列表，不是错误。

    layer 取文件顶层 `layer`；缺失时回退到目录名推导（`L4_storyboard` → `L4`）。
    条目自带 `layer:` 时以条目为准——条件条搬进 `_cond/`（文件层是「条件」）后，
    仍要靠自己的 `layer` 归到原来的 L 层与三包，不能被文件层覆盖。
    """
    doc = read_doc(path)
    file_layer = doc.get("layer")
    if isinstance(file_layer, str) and file_layer.strip():
        file_layer = file_layer.strip()
    else:
        m = re.match(r"\s*([A-Za-z]\d*)", os.path.basename(os.path.dirname(path)))
        file_layer = m.group(1) if m else ""
    items = []
    for it in (doc.get("items") or []):
        if not isinstance(it, dict) or not it.get("id"):
            continue
        own_layer = it.get("layer")
        if isinstance(own_layer, str) and own_layer.strip():
            item_layer = own_layer.strip()
        else:
            item_layer = file_layer
        item = {"id": str(it["id"]).strip(),
                "layer": item_layer,
                "file": _rel(path),
                "_file": os.path.abspath(path)}
        for key in ITEM_KEYS:
            if key not in it or it[key] is None:
                continue
            item[key] = it[key] if isinstance(it[key], str) else str(it[key])
        items.append(item)
    return items


def _content(item):
    """判同 id 是否同内容：去掉 file/_file/_from 后的可比较视图。"""
    return {k: v for k, v in item.items() if k not in NON_CONTENT_KEYS}


# ---------------------------------------------------------------- 整份单元文件

def layer_key(text):
    """`L4 分镜` / `A 事实` / `SUB 武戏` → `L4` / `A` / `SUB`（与 pipeline._lkey 同一正则）。"""
    m = re.match(r"\s*([A-Za-z]\d*)", str(text or ""))
    return m.group(1).upper() if m else ""


def spec_text(spec=None):
    """参数 > 环境变量 PROMPTGATE_RULESET > META 的 default: true → spec 串。

    参数/环境变量原样返回（`A+B` 不改写，含空格也照抄）。两者都空时调
    default_set() 取默认集，返回相对工具根的串（如 `rulesets/v0.2_promptwriting`），
    下游 parse_spec 直接能解析。

    · 多个 default: true → RulesetError 原样上抛（调用方打可用集并 exit 2）；
    · 一个 default 都没有 → default_set() 回退 v0.1，这里向 stderr 告警一行。
    环境变量每次现读，不缓存；只缓存 default_set() 的扫描结果。
    """
    nm = "" if spec is None else str(spec).strip()
    if nm:
        return nm
    env = (os.environ.get("PROMPTGATE_RULESET") or "").strip()
    if env:
        return env
    d = default_set()                 # 多个 default → RulesetError，原样上抛
    if _default_dirs():
        return _rel(d)
    raise RulesetError(
        "没有任何规则集标 default: true——去当前集目录的 META.yaml 补一行 default: true\n"
        "（可用集见 rulesets/README.md；旧版本集已归档到 archive/rulesets/）")


_warned_no_default = False


def _warn_no_default_once():
    """已弃用：不再回退到具体旧集（兜底＝第二真相源）。保留函数名只为兼容旧调用。"""
    global _warned_no_default
    if not _warned_no_default:
        print("[警告] 没有任何规则集标 default: true，已回退 v0.1_antidestroy",
              file=sys.stderr)
        _warned_no_default = True


def set_dirs(spec=None):
    """spec 串（含 env / 默认集）→ 目录列表（绝对路径，含 includes 展开）。失败抛 RulesetError。"""
    return parse_spec(spec_text(spec))


def read_doc(path):
    """一次 yaml.safe_load（整份单元文件）。坏文件 → {}（调用方自己判空并报错）。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            d = yaml.safe_load(f)
    except Exception:  # noqa: BLE001 —— 坏 yaml 由调用方按「读不到」处理
        return {}
    return d if isinstance(d, dict) else {}


def is_live_unit(path, rs_dir):
    """活单元判据（judge.all_unit_files / pipeline.load_unit_meta 共用，改前两处各写一份）：

    · 任何一段路径以 `_` 或 `.` 开头（`_bak_…/`、`_已合并/`、`.git/`）→ 备份，不是活规则；
    · 规则集根上散放的 `*.yaml`（`META.yaml` 等）是集元信息，不是单元；
    · `sub/` 是标签库，按标签并入 A/B/C，不是独立单元；
    · `packs/` 保留：三包就是主线要跑的那 3 个单元。
    """
    segs = os.path.relpath(path, rs_dir).replace("\\", "/").split("/")
    if any(s.startswith(("_", ".")) for s in segs):
        return False
    if len(segs) < 2 or segs[0] == "sub":
        return False
    return True


def unit_files(dirs):
    """活单元 yaml：[(集目录, 绝对路径)]，按集序、集内路径排序。dirs 可以是目录或目录列表。"""
    if isinstance(dirs, str):
        dirs = [dirs]
    out = []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "**", "*.yaml"), recursive=True)):
            if is_live_unit(p, d):
                out.append((d, p))
    return out


def sub_files(dirs):
    """`sub/*.yaml` 标签库：[(集目录, 绝对路径)]，按集序、集内路径排序。"""
    if isinstance(dirs, str):
        dirs = [dirs]
    out = []
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "sub", "*.yaml"))):
            if os.path.basename(p).startswith(("_", ".")):
                continue
            out.append((d, p))
    return out


def item_layer_map(dirs):
    """item id → 层号（L1…L8）。以 L*/ 母规则为准，小层（sub/）取 `owner`。

    包跑时结果的 layer 是「B 拍摄」，分不出层；报告按层统计就靠这张映射。
    """
    if isinstance(dirs, str):
        dirs = [dirs]
    m = {}
    for d in dirs:
        for p in sorted(glob.glob(os.path.join(d, "L*", "**", "*.yaml"), recursive=True)):
            inner = os.path.relpath(p, d).replace("\\", "/").split("/")[:-1]
            if any(s.startswith(("_", ".")) or s in ("packs", "sub") for s in inner):
                continue
            doc = read_doc(p)
            lk = layer_key(doc.get("layer"))
            for it in (doc.get("items") or []):
                if isinstance(it, dict) and it.get("id"):
                    m[it["id"]] = layer_key(it.get("owner")) or lk
        for _root, p in sub_files([d]):
            for it in (read_doc(p).get("items") or []):
                if isinstance(it, dict) and it.get("id"):
                    m[it["id"]] = layer_key(it.get("owner")) or m.get(it["id"], "")
    return m


# ---------------------------------------------------------------- 条件轴树（_cond/）

def cond_files(rs_dir):
    """`_cond/**/*.yaml` 条件单元文件（按路径排序；跳过 `.` 开头的目录段与 `_`/`.` 开头的文件名）。

    文件名以 `_` 开头的是 `_cond/` 里的**元数据**（如 `_来源归属.yaml` 技能→默认标签表），
    不进标签库、不占编号、不当条件单元读——它与 `_cond/` 目录本身以 `_` 开头不是一回事。
    """
    out = []
    for f in sorted(glob.glob(os.path.join(rs_dir, COND_DIR, "**", "*.yaml"), recursive=True)):
        segs = os.path.relpath(f, rs_dir).replace("\\", "/").split("/")
        if any(s.startswith(".") for s in segs[:-1]):
            continue
        if segs[-1].startswith((".", "_")):
            continue
        out.append(f)
    return out


# 固定编号表（唯一出处）：轴序与轴内序都写死，编号才换一天还一样。
# 以前只在 judge.py 里有这份表，结果是「judge 命令行认编号、库内调用与 build_packs 不认」。
# 轴内顺序不按文件名 ASCII 排（toon_shaded 会排到第 5），也不按条目数排（今天 0 条、
# 明天 3 条就换号，回填的编号立刻指错）；表里没有的新标签排到该轴末尾（按文件名）。
COND_AXIS_ORDER = ("画风域", "内容", "结构", "平台", "题材", "阶段")
COND_ORDER = {
    "画风域": ("toon_shaded", "cel_2d", "cg_3dcg", "ink", "realistic"),
    "内容": ("has_dialogue", "fight_only", "speed_check", "has_prop", "has_sfx"),
    "结构": ("single_shot", "has_cut", "continuation", "stitch"),
    "平台": ("h3",),
    "题材": ("wuxia", "daily", "horror"),
    "阶段": ("first_frame", "delivery"),
}


def _tag_rank(axis, unit):
    """(是否在册, 轴内名次, 名字)：在册的按 COND_ORDER，其余排末尾按文件名。"""
    seq = COND_ORDER.get(axis) or ()
    if unit in seq:
        return (0, seq.index(unit), unit)
    return (1, 0, unit)


def _tag_tokens(spec):
    """tags 写法 → 有序去重的 token 列表。

    接受 None / ""（→ []）、"1,7" / "a，b" / "a、b" / "a b" 这类字符串、["1","7"] 这类
    list/tuple。分隔符与 judge CLI 同一套（逗号全半角、顿号、分号、空白），所以库内调用与
    命令行认的写法不会有第二套。以前直接 str(tags)：传 list 会变成 "['toon_shaded']"，
    既报未知标签、提示里又列着同名，自相矛盾。
    """
    if spec is None:
        return []
    if isinstance(spec, str):
        parts = [spec]
    elif isinstance(spec, (list, tuple)):
        parts = list(spec)
    else:
        parts = [spec]          # 单个数字当一项，不 str() 成 "[…]"
    out = []
    for p in parts:
        if p is None:
            continue
        for q in re.split(r"[,，、;；\s]+", str(p).strip()):
            if q and q not in out:
                out.append(q)
    return out


def _cond_rows(rs_dir):
    """`_cond/**` 全部条件单元（不解析标签）：[{unit, axis, 条件, layer, path}]。"""
    rows = []
    for p in cond_files(rs_dir):
        doc = read_doc(p)
        if not doc:
            continue
        rows.append({
            "unit": str(doc.get("unit") or os.path.splitext(os.path.basename(p))[0]).strip(),
            "axis": str(doc.get("axis") or "").strip(),
            "条件": str(doc.get("条件") or "").strip(),
            "layer": str(doc.get("layer") or "条件").strip(),
            "path": p,
        })
    return rows


def tag_index(target):
    """`_cond/` 的固定编号清单：[{n, unit, stem, axis, cond, count, path}]。

    target：规则集目录 / 目录列表（多集时同名标签只留先出现的，与 load 同口径）。
    编号按 COND_AXIS_ORDER + COND_ORDER 固定，空标签照样占号——不按「当前命中」跳号，
    人回填 --tags 才不会勾错。
    """
    dirs = [target] if isinstance(target, str) else list(target)
    rows, seen = [], set()
    for d in dirs:
        for r in _cond_rows(d):
            stem = os.path.splitext(os.path.basename(r["path"]))[0]
            name = r["unit"] or stem
            if not name or name in seen:
                continue
            seen.add(name)
            rows.append({"unit": name, "stem": stem or name,
                         "axis": r["axis"] or "（未标轴）",
                         "cond": r["条件"],
                         "count": len(_parse_file(r["path"], d)),
                         "path": r["path"]})

    def _key(r):
        ax = r["axis"]
        return (COND_AXIS_ORDER.index(ax) if ax in COND_AXIS_ORDER
                else len(COND_AXIS_ORDER), ax, _tag_rank(ax, r["unit"]))

    rows.sort(key=_key)
    for i, r in enumerate(rows, 1):
        r["n"] = i
    return rows


def _available(rows):
    """报错用的可用清单（编号 + 轴/值），让人不用自己数。"""
    return "、".join("%d:%s/%s" % (r["n"], r["axis"], r["unit"]) for r in rows) or "无"


def resolve_tags(spec, rs_dir):
    """--tags 写法 → 有序去重的 [unit]（**唯一解析器**：judge CLI / load / cond_units 共用）。

    · none / "" / None → []（只要 always 主库）；none 与具体标签混写时忽略 none；
    · 编号（"1" / "1,6"）→ 按固定编号表（COND_AXIS_ORDER + COND_ORDER）映射；
    · 轴名+值（"画风域/toon_shaded"）/ 简名（"toon_shaded"）→ 直接点名；
    · all → 全部标签（**载荷层保留**：build_packs / selfcheck 内部要全量；judge CLI 自己拒）；
    · 未知名 / 越界编号 → RulesetSpecError，消息里带可用清单。

    rs_dir：规则集目录（或目录列表），也可直接传 tag_index() 的结果（避免重复扫盘）。
    """
    parts = _tag_tokens(spec)
    if not parts:
        return []
    rows = rs_dir if (isinstance(rs_dir, (list, tuple)) and rs_dir
                      and isinstance(rs_dir[0], dict)) else tag_index(rs_dir)
    if len(parts) == 1 and parts[0].lower() == "all":
        return [r["unit"] for r in rows]
    by_n = {str(r["n"]): r["unit"] for r in rows}
    by_full = {(r["axis"] + "/" + r["unit"]).lower(): r["unit"] for r in rows}
    by_name = {r["unit"].lower(): r["unit"] for r in rows}
    out = []
    for q in parts:
        if q.lower() == "none":
            continue
        if re.fullmatch(r"\d+", q):
            name = by_n.get(q)
            if name is None:
                raise RulesetSpecError(
                    "编号 %s 越界（只有 1–%d；可用：%s）" % (q, len(rows), _available(rows)))
        else:
            name = by_full.get(q.lower()) or by_name.get(q.lower())
            if name is None:
                raise RulesetSpecError(
                    "未知条件标签：%s（收到的值：%r；可用：%s）"
                    % (q, spec, _available(rows)))
        if name not in out:
            out.append(name)
    return out


def cond_units(rs_dir, tags=None):
    """条件单元列表：[{unit, axis, 条件, layer, path, items}]。

    tags 一律经 resolve_tags 解析（唯一解析器）：缺省/空 → []；`all` → 全部；
    编号 / 轴名+值 / 简名 都认，可混写。未知 tag → RulesetSpecError（含可用清单），不静默忽略。
    条目 `layer` 以条目自带的为准（见 _parse_file），文件层只是「条件」。
    """
    want = resolve_tags(tags, rs_dir)
    if not want:
        return []
    rows = _cond_rows(rs_dir)
    known = {r["unit"]: r for r in rows}
    bad = [t for t in want if t not in known]
    if bad:
        raise RulesetSpecError("未知条件标签：%s（收到的值：%r；可用：%s）"
                               % ("、".join(bad), tags, _available(tag_index(rs_dir))))
    for t in want:
        known[t]["items"] = _parse_file(known[t]["path"], rs_dir)
    return [known[t] for t in want]


def cond_axes(rs_dir):
    """按轴分组：[{axis, units:[{unit, 条件, count}]}]，供 `judge tags` 打印。"""
    groups = {}
    for p in cond_files(rs_dir):
        doc = read_doc(p)
        if not doc:
            continue
        axis = str(doc.get("axis") or "（未标轴）").strip()
        unit = str(doc.get("unit") or os.path.splitext(os.path.basename(p))[0]).strip()
        groups.setdefault(axis, []).append({
            "unit": unit,
            "条件": str(doc.get("条件") or "").strip(),
            "count": len(_parse_file(p, rs_dir)),
        })
    return [{"axis": a, "units": groups[a]} for a in groups]


# ---------------------------------------------------------------- load

def load(spec, tags=None):
    """按序加载 → (items, meta)。

    items: 每条 dict 带 `_from: <集名>`；同 id 同内容去重（留先出现），同 id 不同内容报错。
    meta:  {spec, sets:[{name, path, purpose, default, includes, version, counts}], total}
    """
    dirs = parse_spec(spec)
    items = []
    seen = {}          # id -> (content, item, set_name)
    sets = []

    def _add(item, set_name):
        ident = item["id"]
        content = _content(item)
        if ident in seen:
            old_content, old_item, old_name = seen[ident]
            if old_content == content:
                return        # 完全一致：去重，留先出现的
            raise RulesetConflict(
                "同 id 内容不同，拒绝加载：%s（%s ↔ %s）\n"
                "  %s → %s\n  %s → %s"
                % (ident, old_name, set_name,
                   old_name, old_item.get("file"), set_name, item.get("file")))
        seen[ident] = (content, item, set_name)
        items.append(item)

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
                _add(item, name)
        # 条件条：默认不加载，--tags 选中才并进来（同一套去重/冲突口径）
        for cu in cond_units(d, tags):
            for item in cu["items"]:
                item["_from"] = name
                _add(item, name)
    return items, {"spec": spec, "tags": tags, "sets": sets, "total": len(items)}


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


@functools.lru_cache(maxsize=1)
def default_set():
    """默认集目录绝对路径。多个 default: true 或一个都没有 → RulesetError。

    lru_cache 只省 META 的重复扫描：结果是磁盘状态，进程内不变；
    环境变量不经过这里（见 spec_text，每次现读 PROMPTGATE_RULESET）。
    """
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


# ---------------------------------------------------------------- applies_if 合法值
def applies_values(dirs=None):
    """合法 applies_if = 基础 7 个 ＋ `_cond/**/条件` 里出现的全部取值（有序去重）。

    dirs 缺省 = 默认集一个（多集叠加时按「多集取默认集」）。扫描任何异常都回落基础值：
    这个集合是 lint/should_run 的判据表，读不到磁盘不该把整个工具拖死。
    """
    vals = [str(v) for v in BASE_APPLIES_VALUES]
    try:
        scan = list(dirs) if dirs is not None else [default_set()]
        for d in scan:
            for p in cond_files(d):
                v = str((read_doc(p) or {}).get("条件") or "").strip()
                if v and v not in vals:
                    vals.append(v)
    except Exception:
        return tuple(BASE_APPLIES_VALUES)
    return tuple(vals)


# 放在模块末尾派生：cond_files/read_doc/default_set 都在上面定义好了。
APPLIES_VALUES = applies_values()
