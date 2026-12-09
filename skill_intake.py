# -*- coding: utf-8 -*-
"""skill_intake.py —— 技能纳入的机械部分：切节、摘录、产候选、算率、查格式。

它做什么（都是可复算的）：
    survey   按 `## ` / `### ` 切节，给每节标操作信号词与规约词计数，产「节清单＋节正文内联＋需求单」
             （正文直接给足，模型不必再去读文件；单节 >3000 字截断，总量 >300 KB 按节序截断）
    extract  把选中节的完整原文（带真实行号）抄进抽取需求单
    dups     字段法打分产候选对（层不作为去重单元），每条新条款取 top-N，写成待裁决表。
             --tag-plan <t05产物> 时**先分套再查重**：always 只比主库 L*/、同 轴/值 只比
             `_cond/<轴>/<值>.yaml` 组内条、新标签跳过；缺省/--all-pairs 保持全库比对。
             分组模式 top-N 按落位分档：always 5 / 已有标签 3 / 新标签 0；--top 显式传入覆盖分档。
             每对候选标 `同套/跨套`，跨套不比（省 token、防跨套误删）。
    rate     解析裁决表，算同判法率、查异常（四档：同判法／包含／重叠但独立／不同判法；
             同一旧条被 ≥3 条新条判「包含」且未完成接手也计异常）。分母只算同组对；
             跨套对单列计数（`跨套对 N（不计入率）`），不计入率。
    replace  按「判定=包含 且方向=旧⊃新」把被含旧条退役：拆旧条 ask 逐项找接手新条，
             有一项无人接手就阻塞、不退役；全部接手才把旧条整段移入 retired: 块
             （加 reason／replaced_by）；--dry-run 只打印补丁与阻塞清单；实写备份+失败回滚
    lint     两个模式（二选一）：
             --list <清单>    查条款清单的出处行号、出处引文漂移、层名、id、表列数
             --ruleset <集>   对规则集每条跑 §9.2 的四道机器门槛（1 出处／3 非操作约束／
                             4 可判可归层／5 有改法），出逐条表 + 统计 + 需补清单
    apply    把 t02 产出的 yaml 片段校验后插入规则集（必填/层/出处引文/ask 问句/fail_hint
             五道机器门槛；撞名加后缀；插在 items 末尾＝retired 之前）；--dry-run 只打印；
             实写先备份，再跑 build_packs + selfcheck，任一失败回滚（exit 10）
    ai       把需求单原样交给模型（复用 judge._call_judge_file 的文件通道），答案落盘
             `--out`（缺省＝需求单同目录 `<名>_结果.md`），文件头记来源/时间/tokens、
             文件尾带「需人审、再交 apply」；--dry-run 只打印字符数、档位与命令形状，不调 AI；
             超时/空回答/error 非空 → exit 11，答案不写（另存 `.err.txt` 留证据）；
             形态闸（工具调用标记／去空白 <50 字／要求 yaml 却无 id:／要求节分类却无写法也无操作）
             命中任一同样 exit 11、答案不写、只写 `<out>.err.txt`——不让「模型没给答案」冒充成功
             ——它只负责「送单＋落盘」，不判对错，也不入库
    status   六阶段进度表（S1 节清单／S2 节分类／S3 抽取单／S4 条款清单／S5 裁决／S6 过闸）：
             逐技能判产物落没落盘、下一步该跑哪条命令。纯读文件——不跑 AI、不写盘（含 out/）；
             条款文件（S4/S5/S6）统一走 clause_files()：按 out/requests/<名>_02_条款.yaml →
             <名>_条款.yaml → docs/条款清单_<名>.md 取实际存在者；S6 取其中的 yaml 对默认集
             跑一次 lint 的四道门槛，无 yaml 才回退 md（md 无法机跑，标待产 yaml）。
             0 全部技能全过 ／ 3 有技能未完成 ／ 2 参数错

它刻意不做什么（语义判定一律留给 AI，脚本越界就会不可复核）：
    · 不判「这一节是写法还是操作」，只把信号词计数摆出来；
    · 不判「这条有用／没用」，粗筛只做减法，只有整节命中操作信号词且无任何规约词时，
      才给一条「建议排除（供参考）」——它仍不是结论；
    · 不判「这两条是不是同判法」，字段分只用来决定先读哪一对。
    · replace 不判「哪条新条接哪一项」——接手关系只认裁决理由里点名的项与文本比对，
      脚本只做拆项、核对与写补丁，语义结论仍由人或 AI 在裁决表里给出。

用法：
    python skill_intake.py add     /path/to/skill.zip [--force]      # 收包：落到 skills/<名>/
    python skill_intake.py survey  skills/h3-prompt-writing          # 也可裸名：survey h3-prompt-writing
    python skill_intake.py extract skills/h3-prompt-writing [--sections 1,3,5]
    python skill_intake.py dups    docs/条款清单_h3-prompt-writing.md [--ruleset rulesets/v0.2_promptwriting]
    python skill_intake.py dups    out/requests/x_02_条款.yaml --tag-plan out/requests/x_t05_结果.md --ruleset rulesets/v0.2_promptwriting
    python skill_intake.py rate    out/requests/_03_裁决.md [--total 87]
    python skill_intake.py replace out/requests/_03_裁决结果.md --ruleset rulesets/v0.2_promptwriting --dry-run
    python skill_intake.py lint    --list docs/条款清单_h3-prompt-writing.md [--skill-dir skills/h3-prompt-writing]
    python skill_intake.py lint    --ruleset rulesets/v0.2_promptwriting
    python skill_intake.py apply   out/requests/_apply_样例.yaml --ruleset rulesets/v0.2_promptwriting --dry-run
    python skill_intake.py apply   out/requests/x_02_条款.yaml --ruleset v0.2_promptwriting --verdict x_t04_结果.md --tag-plan x_t05_结果.md --t03 x_t03_需求单.md x_t03_结果.md --dry-run
    python skill_intake.py t04plan out/requests/x_02_条款.yaml --out out/requests/x_04_复核_需求单
    python skill_intake.py tagplan out/requests/x_02_条款.yaml --out out/requests/x_t05需求单.md
    python skill_intake.py tagplan out/requests/x_02_条款.yaml --tag-plan out/requests/x_t05_结果.md --verify-out out/requests/x_t06需求单.md
    python skill_intake.py ai      out/requests/h3-prompt-writing_02_抽取.md --dry-run
    python skill_intake.py ai      out/requests/h3-prompt-writing_02_抽取.md --reasoning medium
    python skill_intake.py status                    # ＝ status --all（遍历 skills/）
    python skill_intake.py status skills/h3-prompt-writing
    python skill_intake.py rulesets                  # 列规则集：集名/条数/默认/includes/purpose

路径一律以脚本所在目录（promptgate 根）为基准，可从任意 cwd 运行。
"""
import argparse
import contextlib
import difflib
import glob
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import uuid
import zipfile

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "out", "requests")
TPL_DIR = os.path.join(ROOT, "prompts", "intake")

# 规则集读取的唯一实现（ruleset_loader.py）。skill_intake 既当脚本跑、也被别处
# 用 importlib 从外目录加载，所以先确保本目录在 sys.path 上。
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from ruleset_loader import (  # noqa: E402 —— 必须在 ROOT 定义之后
    APPLIES_VALUES,
    COND_ORDER,
    RulesetError,
    RulesetNotFound,
    cond_files as ruleset_cond_files,
    cond_units as ruleset_cond_units,
    default_set as ruleset_default_set,
    list_sets as ruleset_list_sets,
    load as load_ruleset_items,
    read_doc as ruleset_read_doc,
    tag_index as ruleset_tag_index,
)

# 操作信号词：只提示「这节可能在讲人怎么动手」，不构成结论
OPS_WORDS = ["提卡", "检索", "安装", "授权", "排障", "提交",
             "备份", "上传", "下载", "重新登录", "开新会话"]
# 规约词：只计数，不作结论（很多真判据不带这些词）
RULE_WORDS = ["必须", "不得", "禁止", "不要", "一律", "只能", "不许", "改"]

# 路由提示：只标「这节可能在分派到另一套规则」，不作结论
# (显示标签, 正则)；语序固定，取前 3 个
ROUTE_HINT_PATTERNS = [
    ("详见", re.compile(r"详见")),
    ("参见", re.compile(r"参见")),
    ("参照", re.compile(r"参照(?!物)")),
    ("见…", re.compile(r"(?<![详参可预所意看能听遇碰])见\s*"
                        r"(?:`|\[|「|下|上|表|附录|§|第[^\s，。；]{1,8}节|[\w\-./]+\.(?:md|yaml))")),
    ("按…分", re.compile(r"按[^，。；：\n]{0,12}分"
                          r"(?:类|开|派|支|组|成|两|三|四|几|(?=[，。；\s]|$))")),
    ("如为…用", re.compile(r"如为[^。\n]{0,20}用")),
    ("如果…就", re.compile(r"如果[^。\n]{0,30}就")),
    (".md", re.compile(r"[\w\-./]+\.md(?![A-Za-z0-9_])")),
    (".yaml", re.compile(r"[\w\-./]+\.yaml(?![A-Za-z0-9_])")),
]
ROUTE_HINT_MAX = 3

EXCERPT_LIMIT = 400 * 1024          # 抽取需求单单文件上限

# 节正文内联（survey 产物）：模型只吃这一份单，不该再去读文件
BODY_SECTION_CHAR_LIMIT = 3000      # 单节正文超过此字符数 → 截断并标注本节总字数
BODY_TOTAL_BYTE_LIMIT = 300 * 1024  # 全部节正文累计上限；超了按节序截断并在文件头注明

# 层名合法集：层号 + 允许的中文名（规则集与清单里的写法并存，按别名收）
LAYER_ALIASES = {
    "L1": {"空间", "空间与调度"},
    "L2": {"演出", "表演"},
    "L3": {"声音", "配音", "配音与声音"},
    "L4": {"拍摄", "分镜", "分镜与拍摄"},
    "L5": {"可见", "可见集", "可见性"},
    "L6": {"写法"},
    "L7": {"正则", "正则层", "语法"},
    "L8": {"分段", "分段与承接"},
}


# ---------------------------------------------------------------- 基础工具

def out(msg=""):
    print(msg)


def die_not_found(msg):
    print("【文件缺失】%s" % msg)
    sys.exit(2)


def die_bad_arg(msg):
    print("【参数错】%s" % msg)
    sys.exit(2)


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def read_text_raw(path):
    """保留原换行（CRLF 不转 LF）——apply 改完要写回，换行别被顺手改掉。"""
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        return f.read()


def read_lines(path):
    return read_text(path).splitlines()


def write_text(path, text):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return len(text.encode("utf-8"))


def byte_len(text):
    return len(text.encode("utf-8"))


def rel(path):
    """相对 promptgate 根的显示路径（带正斜杠）。"""
    try:
        r = os.path.relpath(path, ROOT)
    except ValueError:
        r = path
    return r.replace("\\", "/")


def render(tpl_name, vars_):
    """读模板并替换 {{变量}}；模板缺失直接报文件缺失。"""
    p = os.path.join(TPL_DIR, tpl_name)
    if not os.path.isfile(p):
        die_not_found("模板不存在：%s" % rel(p))
    text = read_text(p)
    for k, v in vars_.items():
        text = text.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[^}]+\}\}", text)
    if left:
        out("【警告】模板 %s 仍有未替换变量：%s" % (tpl_name, "、".join(sorted(set(left)))))
    return text


# ---------------------------------------------------------------- 切节

def scan_headings(lines):
    """返回 [(层级, 标题, 行号)]；跳过围栏代码块里的伪标题。"""
    heads = []
    in_fence = False
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = re.match(r"^(#{2,3})\s+(\S.*?)\s*$", ln)
        if m:
            heads.append((len(m.group(1)), m.group(2), i))
    return heads


def build_sections(heads, total_lines):
    """H2 一节到下一个 H2 之前（含其下 H3）；H3 到下一个任意标题之前。"""
    secs = []
    for idx, (lvl, title, start) in enumerate(heads):
        end = total_lines
        for lvl2, _t2, start2 in heads[idx + 1:]:
            if lvl == 2 and lvl2 == 2:
                end = start2 - 1
                break
            if lvl == 3:
                end = start2 - 1
                break
        if end < start:
            end = start
        secs.append({
            "no": idx + 1,
            "level": "H2" if lvl == 2 else "H3",
            "title": title,
            "start": start,
            "end": end,
        })
    return secs


def section_text(lines, sec):
    return "\n".join(lines[sec["start"] - 1:sec["end"]])


def count_marks(text):
    ops = [w for w in OPS_WORDS if w in text]
    rules = {w: text.count(w) for w in RULE_WORDS if text.count(w)}
    return ops, rules, sum(rules.values())


def advise(ops, rule_total):
    """粗筛只做减法：整节命中操作信号词、且一个规约词都没有，才给「建议排除」。"""
    if ops and rule_total == 0:
        return "建议排除（供参考）"
    return "—"


def route_hints(text):
    """节内出现的路由句式／文件引用：只列命中词，不判这是不是路由节。"""
    hits = [label for label, pat in ROUTE_HINT_PATTERNS if pat.search(text)]
    return hits[:ROUTE_HINT_MAX]


def section_bodies(secs, lines):
    """把每节正文原样内联进节清单，供 t01/t02 直接判，不必再去读文件。

    单节 > BODY_SECTION_CHAR_LIMIT 字符 → 截断并写「…（本节共 N 字，已截断）」；
    累计超过 BODY_TOTAL_BYTE_LIMIT → 按节序不再内联，留占位并在文件头注明。
    返回 (blocks, dropped_nos, total_bytes, hit_cap)。
    """
    blocks, dropped = [], []
    total, hit_cap = 0, False
    for s in secs:
        head = "### S%d · %s（行 %d–%d）" % (s["no"], s["title"], s["start"], s["end"])
        if hit_cap:
            dropped.append(s["no"])
            blocks.append("%s\n\n（本节正文未内联：节正文总量已过 %d KB 上限，"
                          "需单独 `extract --sections %d` 取）\n" % (head, BODY_TOTAL_BYTE_LIMIT // 1024, s["no"]))
            continue
        raw = section_text(lines, s).strip("\n")
        n_char = len(raw)
        if n_char > BODY_SECTION_CHAR_LIMIT:
            raw = raw[:BODY_SECTION_CHAR_LIMIT].rstrip() + "\n\n…（本节共 %d 字，已截断）" % n_char
        block = "%s\n\n%s\n" % (head, raw)
        n_bytes = byte_len(block)
        if total + n_bytes > BODY_TOTAL_BYTE_LIMIT:
            hit_cap = True
            dropped.append(s["no"])
            blocks.append("%s\n\n（本节正文未内联：节正文总量已过 %d KB 上限，"
                          "需单独 `extract --sections %d` 取）\n" % (head, BODY_TOTAL_BYTE_LIMIT // 1024, s["no"]))
            continue
        blocks.append(block)
        total += n_bytes
    return blocks, dropped, total, hit_cap


def section_table(secs, lines):
    rows = ["| 序号 | 层级 | 标题 | 起止行 | 行数 | ops_hits | rule_hits | 处置建议 | route_hint |",
            "|---|---|---|---|---|---|---|---|---|"]
    detail = []
    for s in secs:
        text = section_text(lines, s)
        ops, rules, total = count_marks(text)
        s["ops"], s["rules"], s["rule_total"] = ops, rules, total
        s["advice"] = advise(ops, total)
        s["route_hint"] = route_hints(text)
        rows.append("| %d | %s | %s | %d-%d | %d | %s | %d | %s | %s |" % (
            s["no"], s["level"], s["title"].replace("|", "\\|"),
            s["start"], s["end"], s["end"] - s["start"] + 1,
            "、".join(ops) if ops else "—", total, s["advice"],
            ",".join(s["route_hint"]) if s["route_hint"] else "—"))
        detail.append(s)
    return "\n".join(rows), detail


def skill_label_from_dir(path):
    p = os.path.abspath(path).rstrip("\\/")
    return os.path.basename(p)


def label_from_md(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    m = re.match(r"^(.*?)_0[123]_.*$", stem)
    return m.group(1) if m else ""


def skill_md(skill_dir):
    if os.path.isfile(skill_dir):
        return os.path.abspath(skill_dir)
    p = os.path.join(os.path.abspath(skill_dir), "SKILL.md")
    if os.path.isfile(p):
        return p
    cands = sorted(glob.glob(os.path.join(os.path.abspath(skill_dir), "*.md")))
    if len(cands) == 1:
        return cands[0]
    return None


def available_skill_names():
    """skills/ 下含 SKILL.md 的子目录名（即可用技能全集，survey 的 label 同口径）。"""
    base = os.path.join(ROOT, "skills")
    if not os.path.isdir(base):
        return []
    return [d for d in sorted(os.listdir(base))
            if os.path.isfile(os.path.join(base, d, "SKILL.md"))]


def resolve_skill_arg(raw):
    """survey/extract 位置参数解析：裸名 → skills/<名>；都不存在 → 列全部可用技能名，退 2。

    顺序：原始路径（存在就用）→ 不以 `skills/` 开头且原目录不存在 → 试 `skills/<名>`。
    这样既保留 `survey skills/x` 与 `survey 绝对/相对路径`，又让 `survey x` 直接可用。
    """
    if os.path.exists(raw):
        return raw
    norm = (raw or "").strip().replace("\\", "/")
    if norm and not norm.startswith("skills/"):
        cand = os.path.join(ROOT, "skills", norm)
        if os.path.exists(cand):
            return cand
    print("【参数错】找不到技能：%s" % raw)
    names = available_skill_names()
    print("可用技能（skills/ 下含 SKILL.md 的子目录，共 %d 个）：" % len(names))
    for n in names:
        print("  - %s" % n)
    sys.exit(2)


# ---------------------------------------------------------------- survey

def cmd_survey(a):
    src = resolve_skill_arg(a.skill_dir)
    md = skill_md(src)
    if not md:
        die_not_found("%s 下没有 SKILL.md（也找不到唯一 .md）" % src)

    lines = read_lines(md)
    heads = scan_headings(lines)
    if not heads:
        die_bad_arg("%s 里没有 `## ` / `### ` 标题，无可切节" % rel(md))
    secs = build_sections(heads, len(lines))
    table, secs = section_table(secs, lines)

    label = skill_label_from_dir(src) if os.path.isdir(src) else os.path.splitext(os.path.basename(md))[0]
    n_h2 = sum(1 for s in secs if s["level"] == "H2")
    n_h3 = len(secs) - n_h2
    excl = [s for s in secs if s["advice"] != "—"]

    out_fmt = ("在 `out/requests/%s_01_节清单.md` 末尾追加一节，标题写 `## 分类结果（AI 填）`；"
               "表头逐字复制下面这行（5 列，不增删、不改序）：\n\n"
               "| 序号 | 层级 | 标题 | 分类 | 理由 |\n|---|---|---|---|---|" % label)

    body = []
    body.append("# 节清单 · %s" % label)
    body.append("")
    body.append("| 项 | 值 |")
    body.append("|---|---|")
    body.append("| 技能路径 | `%s` |" % rel(os.path.abspath(src)))
    body.append("| 切节文件 | `%s`（%d 行） |" % (rel(md), len(lines)))
    body.append("| 节数 | %d（H2 %d ／ H3 %d） |" % (len(secs), n_h2, n_h3))
    body.append("| 操作信号词 | %s |" % "、".join(OPS_WORDS))
    body.append("| 规约词（仅计数） | %s |" % "、".join(RULE_WORDS))
    body.append("| 处置建议口径 | 整节命中操作信号词且无任何规约词 → 建议排除（供参考，不是结论） |")
    body.append("| 建议排除节数 | %d（仅供人／AI 复核，不作结论） |" % len(excl))
    body.append("")
    body.append("> H2 的行数**含其下 H3 子节**（整节口径）；H3 只算自己那段。")
    body.append("> `ops_hits`／`rule_hits` 是机械计数：非空不代表是操作节，为 0 也不代表没有写法。")
    body.append("")
    body.append("## 节表")
    body.append("")
    body.append(table)
    body.append("")
    blocks, dropped, body_bytes, hit_cap = section_bodies(secs, lines)
    body.append("## 节正文（供分类与抽取使用，不需再读文件）")
    body.append("")
    if hit_cap:
        body.append("> 注：节正文总量超过 %d KB 上限，已按节序截断；未内联的节：%s（需对它们单独 "
                    "`extract --sections` 取）。" % (BODY_TOTAL_BYTE_LIMIT // 1024,
                                                   "、".join("S%d" % n for n in dropped)))
        body.append("")
    body.append("\n".join(blocks))
    body.append("")
    body.append("## 需求单（t01 · 逐节判性质）")
    body.append("")
    body.append(render("t01_节分类.md", {
        "技能路径": rel(os.path.abspath(src)),
        "技能名": label,
        "总节数": "%d（H2 %d ／ H3 %d）" % (len(secs), n_h2, n_h3),
        "节表": table,
        "输出格式要求": out_fmt,
    }))
    body.append("")

    path = os.path.join(OUT_DIR, "%s_01_节清单.md" % label)
    size = write_text(path, "\n".join(body))

    out("技能：%s" % label)
    out("文件：%s（%d 行）" % (rel(md), len(lines)))
    out("节数：%d （H2 %d ／ H3 %d，表内共 %d 行）" % (len(secs), n_h2, n_h3, len(secs)))
    out("建议排除（供参考，非结论）：%d 节" % len(excl))
    out("route_hint 命中节数：%d/%d" % (sum(1 for s in secs if s["route_hint"]), len(secs)))
    out("节正文内联：%d/%d 节，%d 字节（单节上限 %d 字／总量上限 %d KB）"
        % (len(secs) - len(dropped), len(secs), body_bytes,
           BODY_SECTION_CHAR_LIMIT, BODY_TOTAL_BYTE_LIMIT // 1024))
    out("前 5 节：")
    for s in secs[:5]:
        out("  %2d  %s  %-40s %d-%d  %d 行  ops=%s  rule=%d  %s" % (
            s["no"], s["level"], s["title"][:38], s["start"], s["end"],
            s["end"] - s["start"] + 1,
            "、".join(s["ops"]) if s["ops"] else "—", s["rule_total"], s["advice"]))
    out("已写：%s（%d 字节）" % (rel(path), size))
    return 0


# ---------------------------------------------------------------- extract

def marked_white_list(md_path):
    """从 _01 节清单里读被标为「写法」的节号；没有标记返回 []。"""
    if not os.path.isfile(md_path):
        return []
    nos = []
    for ln in read_lines(md_path):
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if not any(c == "写法" for c in cells):
            continue
        for c in cells:
            if re.fullmatch(r"\d+", c):
                nos.append(int(c))
                break
    return nos


def cmd_extract(a):
    src = resolve_skill_arg(a.skill_dir)
    md = skill_md(src)
    if not md:
        die_not_found("%s 下没有 SKILL.md（也找不到唯一 .md）" % src)

    lines = read_lines(md)
    secs = build_sections(scan_headings(lines), len(lines))
    by_no = {s["no"]: s for s in secs}
    label = skill_label_from_dir(src) if os.path.isdir(src) else os.path.splitext(os.path.basename(md))[0]

    picked, how = [], ""
    if a.sections:
        try:
            nos = [int(x) for x in re.split(r"[,\s，、]+", a.sections.strip()) if x]
        except ValueError:
            die_bad_arg("--sections 只能给逗号分隔的节序号：%s" % a.sections)
        bad = [n for n in nos if n not in by_no]
        if bad:
            die_bad_arg("节序号不存在：%s（本文共 %d 节）" % (",".join(map(str, bad)), len(secs)))
        picked = [by_no[n] for n in sorted(set(nos))]
        how = "--sections"
    else:
        req = os.path.join(OUT_DIR, "%s_01_节清单.md" % label)
        nos = marked_white_list(req)
        if nos:
            picked = [by_no[n] for n in sorted(set(nos)) if n in by_no]
            how = "沿用 %s 的「写法」标记（%d 节）" % (rel(req), len(picked))
        else:
            if os.path.isfile(req):
                out("【警告】%s 里没有任何一节被标为「写法」，退回全部 H2 节。" % rel(req))
            else:
                out("【警告】%s 不存在，无法读「写法」标记，退回全部 H2 节。" % rel(req))
            picked = [s for s in secs if s["level"] == "H2"]
            how = "全部 H2 节（%d 节）" % len(picked)

    # 被选节若整体落在另一被选节里，去掉内层，避免同一段抄两遍
    def inside(x, y):
        return (x is not y) and y["start"] <= x["start"] and x["end"] <= y["end"]

    picked = [s for s in picked if not any(inside(s, o) for o in picked if o is not s)]

    parts, used, skipped, size = [], [], [], 0
    for s in picked:
        block = ["### 节 %d（%s）%s · 原文件 %d-%d 行" % (s["no"], s["level"], s["title"], s["start"], s["end"]), ""]
        for i in range(s["start"], s["end"] + 1):
            block.append("%5d | %s" % (i, lines[i - 1]))
        block.append("")
        chunk = "\n".join(block)
        n = byte_len(chunk)
        if size + n > EXCERPT_LIMIT:
            skipped.append(s)
            continue
        parts.append(chunk)
        used.append(s)
        size += n

    if not used:
        die_bad_arg("单节已超过 %d 字节上限，无法摘录；请用 --sections 指定更小的节"
                    % (EXCERPT_LIMIT // 1024))

    excerpt = "\n".join(parts)
    body = ["# 抽取需求单 · %s" % label, ""]
    body.append("| 项 | 值 |")
    body.append("|---|---|")
    body.append("| 技能路径 | `%s` |" % rel(os.path.abspath(src)))
    body.append("| 切节文件 | `%s`（%d 行） |" % (rel(md), len(lines)))
    body.append("| 选取方式 | %s |" % how)
    body.append("| 选中节数 | %d |" % len(used))
    body.append("| 摘录字节 | %d / %d |" % (size, EXCERPT_LIMIT))
    if skipped:
        body.append("| 超限未摘 | %s |" % "、".join("#%d" % s["no"] for s in skipped))
    body.append("")
    body.append("## 原文摘录")
    body.append("")
    body.append(excerpt)
    body.append("")
    body.append("## 需求单（t02 · 逐条抽条款）")
    body.append("")
    body.append(render("t02_条款抽取.md", {
        "技能路径": rel(os.path.abspath(src)),
        "节数": str(len(used)),
        "摘录": "（见本文「## 原文摘录」，格式 `行号 | 原文`，行号为原文件真实行号；"
                "共 %d 节、%d 字节）" % (len(used), size),
    }))
    body.append("")

    text = "\n".join(body)
    path = os.path.join(OUT_DIR, "%s_02_抽取.md" % label)
    total = write_text(path, text)
    if total > EXCERPT_LIMIT:
        out("【警告】成品 %d 字节，已超过单文件上限 %d——请用 --sections 缩小范围。"
            % (total, EXCERPT_LIMIT))

    out("技能：%s" % label)
    out("选取：%s" % how)
    out("选中节：%s" % "、".join("#%d" % s["no"] for s in used))
    out("摘录字节：%d（上限 %d）" % (size, EXCERPT_LIMIT))
    if skipped:
        out("【截断】超上限未摘 %d 节：%s" % (len(skipped), "、".join("#%d" % s["no"] for s in skipped)))
    out("已写：%s（%d 字节）" % (rel(path), total))
    return 0


# ---------------------------------------------------------------- add
#
# 收包入口：把一个技能目录或 .zip 落到 skills/<名>/，校 SKILL.md、拒同名覆盖（除非 --force）、
# 登记来源清单。校验在 staging 里做，通过才 commit——失败时目标目录不受影响（不是「删半截」）。

SOURCE_LIST = os.path.join(ROOT, "skills", "来源清单.md")
SOURCE_HEADER = ["名", "来源", "日期", "哈希"]


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_tree(root):
    """目录内容哈希：按相对路径排序后逐个喂「路径 + 文件字节」，确定性可复算。"""
    h = hashlib.sha256()
    for base, dirs, files in os.walk(root):
        dirs.sort()
        for fn in sorted(files):
            fp = os.path.join(base, fn)
            relp = os.path.relpath(fp, root).replace("\\", "/")
            h.update(relp.encode("utf-8"))
            try:
                with open(fp, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        h.update(chunk)
            except OSError:
                h.update(b"<unreadable>")
    return h.hexdigest()


def _resolve_add_source(src):
    """→ (名, 要拷的目录, 来源显示串, 哈希12, 临时目录列表)。

    zip：解压到临时目录；最外层只有单一目录 → 用那个目录名，否则用 zip 文件名去扩展名。
    目录：直接用目录名（去尾斜杠）。
    """
    tmps = []
    if os.path.isdir(src):
        clean = os.path.abspath(src).rstrip("\\/")
        name = os.path.basename(clean)
        return name, clean, rel(clean), _sha256_tree(clean)[:12], tmps
    if os.path.isfile(src) and (src.lower().endswith(".zip") or zipfile.is_zipfile(src)):
        tmp = tempfile.mkdtemp(prefix="skill_add_")
        tmps.append(tmp)
        with zipfile.ZipFile(src) as zf:
            zf.extractall(tmp)
        entries = [e for e in os.listdir(tmp)
                   if e not in ("__MACOSX", ".DS_Store") and not e.startswith("._")]
        if len(entries) == 1 and os.path.isdir(os.path.join(tmp, entries[0])):
            name = entries[0]
            srcdir = os.path.join(tmp, entries[0])
        else:
            name = os.path.splitext(os.path.basename(src))[0]
            srcdir = tmp
        return name, srcdir, rel(os.path.abspath(src)), _sha256_file(src)[:12], tmps
    die_bad_arg("add 只接受技能目录或 .zip：%s" % src)
    raise SystemExit(2)


def _append_source_row(name, source, date, hash12):
    """在 来源清单.md 追加一行：表头（名/来源/日期/哈希）不存在则先建。"""
    row_cells = [name, source, date, hash12]
    lines = read_lines(SOURCE_LIST) if os.path.isfile(SOURCE_LIST) else []
    hdr_idx = -1
    for i, ln in enumerate(lines):
        if not ln.strip().startswith("|"):
            continue
        cells = split_row(ln)
        if [c.strip() for c in cells] == SOURCE_HEADER:
            hdr_idx = i
            break
    row = "| " + " | ".join(c.replace("|", "/") for c in row_cells) + " |"
    if hdr_idx < 0:
        # 建新段 + 表头 + 行
        block = ["", "## add 登记（skill_intake.py add 自动追加）", "",
                 "| " + " | ".join(SOURCE_HEADER) + " |",
                 "|" + "---|" * len(SOURCE_HEADER), row]
        text = "\n".join(lines + block).rstrip("\n") + "\n"
        write_text(SOURCE_LIST, text)
        return
    # 找到该表最后一行（其后连续 | 行）的插入点
    end = hdr_idx + 1
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    lines.insert(end, row)
    write_text(SOURCE_LIST, "\n".join(lines).rstrip("\n") + "\n")


def cmd_add(a):
    src = a.source
    if not os.path.exists(src):
        die_not_found("来源不存在：%s" % src)

    name, srcdir, source_label, hash12, tmps = _resolve_add_source(src)
    if not name or name in (".", ".."):
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)
        die_bad_arg("无法从来源推出技能名：%s" % src)

    target = os.path.join(ROOT, "skills", name)
    if os.path.isdir(target) and not a.force:
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)
        out("【已存在】skills/%s；如需覆盖加 --force" % name)
        return 2

    # 先在 staging 校验，通过才落位（失败＝目标不动，不是删半截）
    staging = tempfile.mkdtemp(prefix="skill_stage_")
    tmps.append(staging)
    staged = os.path.join(staging, "skill")
    try:
        shutil.copytree(srcdir, staged)
    except Exception as e:  # noqa: BLE001
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)
        out("【复制失败】%s（%s）；未写入 skills/" % (name, e))
        return 2

    md = skill_md(staged)
    if not md:
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)
        out("【回滚】%s 下没有 SKILL.md（也找不到唯一 .md），未写入 skills/%s" % (name, name))
        return 2

    # commit：同名存在则先挪到备份，落位失败再还原
    backup = None
    try:
        if os.path.isdir(target):
            backup = target + ".bak_add"
            if os.path.exists(backup):
                shutil.rmtree(backup)
            shutil.move(target, backup)
        shutil.move(staged, target)
    except Exception as e:  # noqa: BLE001
        if backup and os.path.isdir(backup) and not os.path.isdir(target):
            shutil.move(backup, target)
        for t in tmps:
            shutil.rmtree(t, ignore_errors=True)
        out("【落位失败】%s（%s）；已还原原目录" % (name, e))
        return 2
    if backup and os.path.isdir(backup):
        shutil.rmtree(backup, ignore_errors=True)
    for t in tmps:
        shutil.rmtree(t, ignore_errors=True)

    # 统计（复用 survey 的切节与路由判定）
    md2 = skill_md(target)
    lines = read_lines(md2)
    secs = build_sections(scan_headings(lines), len(lines))
    n_route = sum(1 for s in secs if route_hints(section_text(lines, s)))
    n_files = 0
    total_bytes = 0
    for base, _dirs, files in os.walk(target):
        for fn in files:
            n_files += 1
            try:
                total_bytes += os.path.getsize(os.path.join(base, fn))
            except OSError:
                pass

    date = time.strftime("%Y-%m-%d")
    _append_source_row(name, source_label, date, hash12)

    out("已收：skills/%s/" % name)
    out("  来源：%s（哈希 %s）" % (source_label, hash12))
    out("  切节文件：%s（%d 行）" % (rel(md2), len(lines)))
    out("  节数：%d（H2 %d ／ H3 %d）" % (
        len(secs), sum(1 for s in secs if s["level"] == "H2"),
        sum(1 for s in secs if s["level"] == "H3")))
    out("  路由型：%s（route_hint 命中 %d/%d 节）" % (
        "是" if n_route else "否", n_route, len(secs)))
    out("  文件数：%d，总字节：%d" % (n_files, total_bytes))
    out("  已登记：%s" % rel(SOURCE_LIST))
    return 0


# ---------------------------------------------------------------- ruleset

def load_ruleset(rs_dir):
    """旧签名的薄包装：规则集名/路径/`A+B` → 活判据条目列表（不带 _from）。

    读法本身在 ruleset_loader.py（唯一实现）；这里只负责把加载器的异常
    翻成原来的 exit 2 口径，并剥掉叠加用的 `_from`，调用方拿到的 dict 与改前一致。
    """
    try:
        items, _meta = load_ruleset_items(rs_dir)
    except RulesetNotFound as e:
        return die_not_found(str(e))
    except RulesetError as e:
        return die_bad_arg(str(e))
    return [{k: v for k, v in it.items() if k != "_from"} for it in items]


def layer_key(s):
    m = re.match(r"^\s*(L[1-8])", s or "")
    return m.group(1) if m else ""


# ---------------------------------------------------------------- dups

def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip().replace(r"\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def is_sep(cells):
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c.strip()) for c in cells)


def parse_tables(lines):
    """返回 [{header:[...], rows:[(lineno, [cells])]}]，按表切开。"""
    tables, cur = [], None
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if not s.startswith("|"):
            cur = None
            continue
        cells = split_row(s)
        if cur is None:
            cur = {"header": cells, "rows": []}
            tables.append(cur)
            continue
        if is_sep(cells):
            continue
        cur["rows"].append((i, cells))
    return tables


def find_table(tables, must):
    for t in tables:
        if all(any(h == m for h in t["header"]) for m in must):
            return t
    return None


def col(table, name):
    for i, h in enumerate(table["header"]):
        if h == name:
            return i
    return -1


def cjk(text):
    return "".join(ch for ch in text if "\u4e00" <= ch <= "\u9fff")


def bigrams(text):
    t = cjk(text)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def id_roots(ident):
    return {p for p in re.split(r"[_\-]", ident.lower()) if p}


def cross_layer(new_layer, old_layer):
    """两层都标了且不同 → 跨层。只标了一边（空）不算跨层——无从比。"""
    nl, ol = layer_key(new_layer or ""), layer_key(old_layer or "")
    return bool(nl and ol and nl != ol)


def cross_cell(new_layer, old_layer):
    if cross_layer(new_layer, old_layer):
        return "旧 %s / 新 %s" % (layer_key(old_layer), layer_key(new_layer))
    return "—"


# t03 模板已改四档（2026-12-07：同判法／包含／重叠但独立／不同判法），
# 模板自带「跨层」列（层不作为去重单元）。这里只渲染，不再做生成期替换。
def render_t03(vars_):
    return render("t03_同判法裁决.md", vars_)


def _cond_id_tag_map(rs_dir):
    """旧条 id → `轴/值`（只扫 `_cond/**` 条件条）。分组标注「同套/跨套」用。"""
    m = {}
    for p in ruleset_cond_files(rs_dir):
        doc = ruleset_read_doc(p)
        if not doc:
            continue
        axis = str(doc.get("axis") or "").strip()
        unit = str(doc.get("unit") or os.path.splitext(os.path.basename(p))[0]).strip()
        tag = "%s/%s" % (axis, unit) if axis else ""
        for it in (doc.get("items") or []):
            if isinstance(it, dict) and it.get("id"):
                m[str(it["id"]).strip()] = tag
    return m


def _load_cond_items(rs_dir, axis, value):
    """读 `_cond/<轴>/<值>.yaml` 的活条目；文件不存在 / 0 条 → []（新标签，跳过）。"""
    path = os.path.join(rs_dir, "_cond", axis, value + ".yaml")
    if not os.path.isfile(path):
        return []
    try:
        units = ruleset_cond_units(rs_dir, [value])
    except RulesetError:
        return []
    for u in units:
        if u.get("unit") == value and u.get("axis") == axis:
            return u.get("items") or []
    return []


def _score_new(n, refs, top_n):
    """一条新条款对一组现有判据打分取 top-N（含兜底）。

    打分口径（2026-12-07）：单向覆盖度（新条 bigram 落进旧条 name+ask 的比例）× 0.6
    ＋ 中文 bigram Jaccard × 0.25 ＋ id 词根 Jaccard × 0.15。覆盖度那一项给
    「新条短句 vs 旧条长段」用——只用 Jaccard 会把真对子稀释掉。
    """
    nb = bigrams(n["brief"])
    nid = id_roots(n["id"])
    scored = []
    for r in refs:
        if r["id"] == n["id"]:
            continue
        ob = bigrams((r.get("name", "") + " " + r.get("ask", "")))
        s_cov = (len(nb & ob) / float(len(nb))) if nb else 0.0
        s_cjk = jaccard(nb, ob)
        s_id = jaccard(nid, id_roots(r["id"]))
        score = 0.6 * s_cov + 0.25 * s_cjk + 0.15 * s_id
        if score <= 0:
            continue
        scored.append({"score": score, "s_cov": s_cov, "s_cjk": s_cjk, "s_id": s_id,
                       "ratio": 0.0, "n": n, "r": r, "fallback": False})
    scored.sort(key=lambda x: (-x["score"], x["r"]["id"]))
    if top_n > 0:
        scored = scored[:top_n]
    if not scored:
        # 兜底：字段分全 0 也保一条最近候选（字符级相似度），保证每条新条款都有候选。
        # 标「兜底」而不是「无候选」——这类对是低信号，仍需读 ask 裁定，不能当「没重复」。
        cand = []
        for r in refs:
            if r["id"] == n["id"]:
                continue
            ratio = difflib.SequenceMatcher(
                None, n["brief"], (r.get("name", "") + " " + r.get("ask", ""))).ratio()
            cand.append((ratio, r))
        cand.sort(key=lambda x: (-x[0], x[1]["id"]))
        keep = cand[:max(1, top_n)] if top_n > 0 else cand[:1]
        for ratio, r in keep:
            scored.append({"score": 0.0, "s_cov": 0.0, "s_cjk": 0.0, "s_id": 0.0,
                           "ratio": ratio, "n": n, "r": r, "fallback": True})
    return scored


def cmd_dups(a, *, capture=False):
    cl_path = a.clause_list
    if not os.path.isfile(cl_path):
        die_not_found("条款清单不存在：%s" % cl_path)
    rs_dir = a.ruleset
    if not os.path.isabs(rs_dir):
        rs_dir = os.path.join(ROOT, rs_dir)
    rules = load_ruleset(rs_dir)

    if cl_path.lower().endswith((".yaml", ".yml")):
        # yaml 清单（t02 直产）：复用 load_fragment 剥注释头/附录节，直接按条目取 id/layer/name+ask
        frag, _note = load_fragment(cl_path)
        news = []
        for k, it in enumerate(frag, 1):
            if not isinstance(it, dict):
                continue
            ident = str(it.get("id") or "").strip()
            if not ident:
                continue
            brief = ("%s %s" % (it.get("name") or "", it.get("ask") or "")).strip()
            news.append({
                "id": ident,
                "layer": layer_key(str(it.get("layer") or "")),
                "brief": brief,
                "line": k,
            })
        if not news:
            die_bad_arg("%s 里没有带 id 的 yaml 条款" % rel(cl_path))
    else:
        lines = read_lines(cl_path)
        t = find_table(parse_tables(lines), ["建议 id", "归层"])
        if not t:
            die_bad_arg("%s 里找不到含「建议 id」「归层」的表" % rel(cl_path))
        assert t is not None
        ci, cl, cc = col(t, "建议 id"), col(t, "归层"), col(t, "一句话判据")
        if cc < 0:
            cc = 2   # 表头写法可能不同，退到第 3 列

        news = []
        for lineno, cells in t["rows"]:
            if len(cells) <= max(ci, cl):
                continue
            ident = cells[ci].strip()
            if not ident:
                continue
            news.append({
                "id": ident,
                "layer": layer_key(cells[cl]),
                "brief": cells[cc].strip(),
                "line": lineno,
            })
        if not news:
            die_bad_arg("%s 的主表里没有可解析的新条款" % rel(cl_path))

    by_layer = {}
    for n in news:
        by_layer.setdefault(n["layer"], []).append(n)

    # top-N 分档：同套组的目标集小（`_cond/<轴>/<值>` 常见 20–40 条），top-5 过宽。
    # 分组模式缺省按落位取：always 5 / 已有标签 3 / 新标签 0（新标签不进 groups）；
    # 显式 `--top N` 一律覆盖分档（含 0 = 全量）。全库模式不分档，仍 5。
    top_arg = getattr(a, "top", None)
    top_explicit = top_arg is not None
    top_n = max(0, int(top_arg if top_explicit else 5))
    TOP_BY_KIND = {"always": 5, "cond": 3}

    def _top_for(g):
        return top_n if top_explicit else TOP_BY_KIND.get(g["kind"], 5)

    top_desc = (str(top_n) if top_n else "全量") if top_explicit else "5"

    # 先分套再查重（默认）：--tag-plan 给 t05 落位 → 按套分组比对；
    # 缺省或 --all-pairs 时保持全库比对（向后兼容）。
    #   always 组 → 只与主库 L*/（rules）比；
    #   同 轴/值 组 → 只与 `_cond/<轴>/<值>.yaml` 现有条比；
    #   新标签（文件不存在或 0 条）→ 不产生候选对，直接跳过。
    tag_plan = None
    grouped = bool(getattr(a, "tag_plan", None)) and not getattr(a, "all_pairs", False)
    if top_explicit:
        top_rule = "统一 top-%s（--top 显式覆盖分档）" % (top_n or "全量")
    elif grouped:
        top_rule = "always 组 top-5、已有标签组 top-3、新标签 0"
    else:
        top_rule = "每条新条款 top-%s" % (top_n or "全量")
    k_grp = x_grp = y_grp = 0
    skipped = []
    if grouped:
        tag_plan = load_tag_plan(a.tag_plan)

    main_ids = {r["id"] for r in rules}
    cond_tag_map = _cond_id_tag_map(rs_dir) if tag_plan is not None else {}

    def _plan_tag(ident):
        if tag_plan is None:
            return ""
        return (tag_plan.get(ident) or {}).get("tag", "")

    def _pair_group(n, r):
        """候选对的分组标注：同套／跨套／—（未分组）。"""
        if tag_plan is None:
            return "—"
        nt = _plan_tag(n["id"])
        if r["id"] in main_ids:
            ot = ""
        else:
            ot = cond_tag_map.get(r["id"])
            if ot is None:
                return "—"
        return "同套" if nt == ot else "跨套"

    if grouped:
        missing = [n["id"] for n in news if n["id"] not in tag_plan]
        if missing:
            # 不许静默按 always 处理：t05 漏一条，本批就会把该条错分到 always 组，
            # 后面 apply 再以「落位不符」拒写，白烧 t03+t04。与 t04plan 同口径：直接拒。
            die_bad_arg("t05 产物缺这些 ID 的落位，不许按 always 猜：%s"
                        % "、".join(missing[:20]))
        always_news = [n for n in news if not _plan_tag(n["id"])]
        tag_buckets, tag_order = {}, []
        for n in news:
            t = _plan_tag(n["id"])
            if not t:
                continue
            if t not in tag_buckets:
                tag_order.append(t)
                tag_buckets[t] = []
            tag_buckets[t].append(n)
        groups, skipped = [], []
        for t in tag_order:
            axis, value = [p.strip() for p in t.split("/", 1)] if "/" in t else ("", "")
            refs = _load_cond_items(rs_dir, axis, value) if (axis and value) else []
            if not refs:
                skipped.append(t)                 # 新标签：不产生候选对
                continue
            groups.append({"kind": "cond", "label": t,
                           "news": tag_buckets[t], "refs": refs})
        if always_news:
            groups.insert(0, {"kind": "always", "label": "always",
                              "news": always_news, "refs": rules})
        k_grp = len([g for g in groups if g["kind"] == "cond"])
        x_grp = sum(len(g["news"]) for g in groups if g["kind"] == "cond")
        y_grp = sum(len(g["refs"]) for g in groups if g["kind"] == "cond")
        out("分组模式：always %d 条 vs 主库 %d 条；%d 个标签组共 %d 条 vs 组内 %d 条；"
            "新标签 %d 个跳过（0 候选）"
            % (len(always_news), len(rules), k_grp, x_grp, y_grp, len(skipped)))
        if skipped:
            out("  跳过（文件不存在或 0 条）：%s" % "、".join(skipped))
    else:
        groups = [{"kind": "all", "label": "全库", "news": news, "refs": rules}]

    total_possible = sum(len(g["news"]) * len(g["refs"]) for g in groups)
    n_compared = sum(len(g["news"]) for g in groups)

    if grouped:
        if top_explicit:
            out("每组 top-N：%s（--top %s 显式指定，覆盖分档）" % (top_desc, top_arg))
        else:
            out("每组 top-N：always 5 / 已有标签 3 / 新标签 0（--top 未指定）")

    scored_by_new = []
    for g in groups:
        for n in g["news"]:
            scored = _score_new(n, g["refs"], _top_for(g))
            for p in scored:
                p["group"] = _pair_group(p["n"], p["r"])
            scored_by_new.append((n, scored))

    pairs = [p for _n, lst in scored_by_new for p in lst]
    covered = sum(1 for _n, lst in scored_by_new if lst)
    cross_pairs = [p for p in pairs if cross_layer(p["n"]["layer"], p["r"]["layer"])]
    cross_pairs_group = [p for p in pairs if p["group"] == "跨套"]

    label = label_from_md(cl_path)
    if not label:
        out("【提示】未能从清单文件名取到技能名（约定 `<技能>_0N_...`），产物落 `out/requests/_03_裁决.md`。")
    stem = "%s_03_裁决" % label
    title_name = label or re.sub(r"^条款清单_", "",
                                 os.path.splitext(os.path.basename(cl_path))[0])

    # 对数过大时分批：每份需求单 ≤ BATCH_MAX 对，AI 单次作答才不会截断/漏行。
    BATCH_MAX = 120
    batches = [pairs[i:i + BATCH_MAX] for i in range(0, len(pairs), BATCH_MAX)] or [[]]
    requests = []
    round_id = uuid.uuid4().hex if grouped and not capture else None

    written = []
    for bi, batch in enumerate(batches, 1):
        suffix = "" if len(batches) == 1 else "_%02d" % bi
        out_path = os.path.join(getattr(a, "out_dir", None) or OUT_DIR, "%s%s.md" % (stem, suffix))
        batch_cross = [p for p in batch if cross_layer(p["n"]["layer"], p["r"]["layer"])]
        fallback_n = sum(1 for p in batch if p["fallback"])

        body = []
        head = "# 同判法裁决表 · %s" % title_name
        if len(batches) > 1:
            head += "（第 %d/%d 批）" % (bi, len(batches))
        body.append(head)
        body.append("")
        body.append("**覆盖 %d/%d 条新条款（%d/%d 对候选）**" % (
            covered, n_compared, len(pairs), total_possible))
        if grouped:
            body.append("**先分套再查重**：always %d 条 → 主库 %d 条；%d 个标签组 %d 条 → 组内 %d 条；"
                        "新标签 %d 个跳过（0 候选）。跨套不比，同套才判同判法/包含。"
                        % (sum(len(g["news"]) for g in groups if g["kind"] == "always"),
                           len(rules), k_grp, x_grp, y_grp, len(skipped)))
        if len(batches) > 1:
            body.append("（本份第 %d/%d 批，%d 对；每份上限 %d 对）"
                        % (bi, len(batches), len(batch), BATCH_MAX))
        body.append("")
        body.append("> **以下仅为字段法候选，非结论；必须逐对读 ask 全文做语义裁决。**")
        body.append(">")
        body.append("> 候选由字段法生成：**单向覆盖度**（新条 bigram 落进旧条 name+ask 的比例）× 0.6 ＋ "
                    "中文字符 bigram Jaccard × 0.25 ＋ id 词根 Jaccard × 0.15。")
        body.append("> 覆盖度那一项是给「新条短句 vs 旧条长段」用的：只用 Jaccard 会把真对子稀释掉。")
        if grouped:
            body.append("> **分组比对**（先分套再查重）：always 只比主库 `L*/`；`轴/值` 只比 "
                        "`_cond/<轴>/<值>.yaml` 组内条；跨套不比、新标签跳过。候选数：%s。" % top_rule)
        else:
            body.append("> **全层比对**——层不作为去重单元：每条新条款对全部现有判据打分，"
                        "各取 top-%s%s。" % (top_n or "全量", "" if top_n else "（`--top 0`）"))
        body.append("> `同套/跨套` 列：`同套`／`跨套`／`—`（全库模式未分组）。`疑似专属` 只对 always 组的新条填"
                    "（留空=确实泛用，`轴/值`=其实专属某套，须在理由写依据）。`跨层` 命中（见字段分明细）"
                    "一律当异常处理，并同时提示「归层可能不一致」。")
        body.append("> 分数只用来决定先读哪一对，不作判定依据。")
        body.append("")
        body.append("| 项 | 值 |")
        body.append("|---|---|")
        body.append("| 新条款清单 | `%s` |" % rel(os.path.abspath(cl_path)))
        body.append("| 新条款 | %d 条（%s） |" % (
            len(news), "先分套再查重" if grouped else "全层比对，不再限同层"))
        body.append("| 现有判据 | %d 条（`%s`） |" % (len(rules), rel(rs_dir)))
        body.append("| 候选对 | %d 对（%s） |"
                    % (len(pairs), (top_rule if grouped
                                    else "每条新条款 top-%s" % (top_n or "全量"))))
        body.append("| 跨层对 | %d 对 |" % len(cross_pairs))
        body.append("| 跨套对 | %d 对（%s） |" % (
            len(cross_pairs_group), "分组模式恒 0：跨套不比" if grouped else "全库模式未分组"))
        body.append("| 字段分为 0 的兜底对 | %d 对（本批 %d 对） |" % (
            sum(1 for p in pairs if p["fallback"]), fallback_n))
        body.append("")
        body.append("## 候选对（待裁决）")
        body.append("")
        body.append("| # | 新条 id | 旧条 id | 同套/跨套 | 判定 | 疑似专属 | 理由 |")
        body.append("|---|---|---|---|---|---|---|")
        for i, p in enumerate(batch, 1):
            body.append("| %d | %s | %s | %s |  |  |  |" % (
                i, p["n"]["id"], p["r"]["id"], p["group"]))
        body.append("")
        if batch_cross:
            body.append("## 跨层候选（%d 对，一律当异常处理）" % len(batch_cross))
            body.append("")
            body.append("跨层命中＝同一内容被分到两层：裁决里除「同/不同判法」外，"
                        "还要提示「归层可能不一致」。")
            body.append("")
            body.append("| 新条款 id | 旧判据 id | 跨层 |")
            body.append("|---|---|---|")
            for p in batch_cross:
                body.append("| %s | %s | %s |" % (
                    p["n"]["id"], p["r"]["id"],
                    cross_cell(p["n"]["layer"], p["r"]["layer"])))
            body.append("")
        body.append("## 字段分明细（仅供排序，不作为结论）")
        body.append("")
        body.append("| # | 新条 id | 旧条 id | 同套/跨套 | 跨层 | 兜底 | 字段分 | 覆盖 | bigram | id 词根 | "
                    "新条判据（截断） | 旧条 name |")
        body.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for i, p in enumerate(batch, 1):
            n, r = p["n"], p["r"]
            body.append("| %d | %s | %s | %s | %s | %s | %s | %.3f | %.3f | %.3f | %s | %s |" % (
                i, n["id"], r["id"], p["group"],
                cross_cell(n["layer"], r["layer"]),
                ("兜底 %.3f" % p["ratio"]) if p["fallback"] else "—",
                "0.000" if p["fallback"] else "%.3f" % p["score"],
                p["s_cov"], p["s_cjk"], p["s_id"],
                n["brief"][:34].replace("|", "\\|"),
                r.get("name", "").replace("|", "\\|")))
        body.append("")
        # t03 请求必须自带两边 ask 全文：模板要求「必须读两条 ask 全文再判」，只给 id，
        # 模型就会去 terminal 读文件（实测形态闸命中「<｜｜DSML｜｜ invoke name="terminal"」）。
        # 这里把本批涉及的新条款/旧判据正文全部内联进 {{候选表}}，让需求单自足。
        new_meta = {n["id"]: n for n in news}
        old_meta = {r["id"]: r for g in groups for r in g["refs"]}
        seen_new, seen_old = [], []
        for p in batch:
            if p["n"]["id"] not in seen_new:
                seen_new.append(p["n"]["id"])
            if p["r"]["id"] not in seen_old:
                seen_old.append(p["r"]["id"])
        new_lines = ["- `%s`｜%s（落位：%s）" % (
            i, new_meta[i]["brief"].replace("\n", " ").strip(),
            ((_plan_tag(i) or "always") if tag_plan is not None else "未分组"))
                     for i in seen_new]
        old_lines = ["- `%s`｜%s｜%s" % (i,
                                        (old_meta[i].get("name") or "").replace("\n", " ").strip(),
                                        (old_meta[i].get("ask") or "").replace("\n", " ").strip())
                     for i in seen_old]
        cand = ("| # | 新条 id | 旧条 id | 同套/跨套 | 判定 | 疑似专属 | 理由 |\n"
                "|---|---|---|---|---|---|---|\n" +
                "\n".join("| %d | %s | %s | %s |  |  |  |" % (
                    i, p["n"]["id"], p["r"]["id"], p["group"])
                    for i, p in enumerate(batch, 1)) +
                "\n\n**新条款判据正文（id｜判据｜落位）**\n" + "\n".join(new_lines) +
                "\n\n**旧判据正文（id｜name｜ask）**\n" + "\n".join(old_lines))
        body.append("## 需求单（t03 · 同判法裁决）")
        body.append("")
        body.append(render_t03({
            "清单路径": rel(os.path.abspath(cl_path)),
            "现有条数": str(len(rules)),
            "规则集": rel(rs_dir),
            "候选表": cand,
        }))
        body.append("")

        text = "\n".join(body)
        if capture:
            requests.append((text, batch))
            continue
        if round_id:
            text = "<!-- t03-round: %s %d/%d -->\n" % (round_id, bi, len(batches)) + text
        size = write_text(out_path, text)
        written.append((out_path, size, len(batch)))

    if capture:
        return requests
    out("新条款：%d 条；现有判据：%d 条（%s）" % (len(news), len(rules), rel(rs_dir)))
    out("覆盖 %d/%d 条新条款（%d/%d 对候选）" % (covered, n_compared, len(pairs), total_possible))
    if grouped:
        out("每条新条款保留候选：%s" % top_rule)
    else:
        out("每条新条款保留 top-%s 候选" % (top_n or "全量"))
    if covered < n_compared:
        miss = [n["id"] for n, lst in scored_by_new if not lst]
        out("【警告】仍有无候选的新条款（%d 条）：%s" % (len(miss), "、".join(miss[:10])))
    out("跨层对：%d 对（层不作为去重单元）" % len(cross_pairs))
    n0_space = len(news) * len(rules)
    if grouped:
        out("跨套对：%d 对（分组模式恒 0：跨套不比）" % len(cross_pairs_group))
        out("比对空间：%d → %d（批×全库 %d×%d → 批×同组，下降 %.1f%%）"
            % (n0_space, total_possible, len(news), len(rules),
               (1 - total_possible / float(n0_space)) * 100 if n0_space else 0.0))
        out("同层分布：%s" % "、".join("%s %d 条" % (k or "未标层", len(v))
                                       for k, v in sorted(by_layer.items())))
    else:
        out("比对空间：批×全库 %d×%d = %d" % (len(news), len(rules), n0_space))
        out("同层分布：%s" % "、".join("%s %d 条" % (k or "未标层", len(v))
                                       for k, v in sorted(by_layer.items())))
    out("候选对：%d 对（仅候选，非结论）；分 %d 份需求单（每份 ≤%d 对）"
        % (len(pairs), len(written), BATCH_MAX))
    for out_path, size, nb in written:
        out("已写：%s（%d 对，%d 字节）" % (rel(out_path), nb, size))
    return 0


# ---------------------------------------------------------------- rate

VERDICT_VALUES = ("同判法", "包含", "重叠但独立", "不同判法")


def norm_verdict(v):
    s = (v or "").strip().strip("`").strip()
    if not s:
        return "未判"
    if s in VERDICT_VALUES:
        return s
    if s.startswith("跨套"):
        return "跨套·各自保留"
    if s.startswith("不同") or s.startswith("不"):
        return "不同判法"
    if s.startswith("包含") or s.startswith("含"):
        return "包含"
    if s.startswith("重叠") or s.startswith("独立"):
        return "重叠但独立"
    if s.startswith("同"):
        return "同判法"
    return "未判"


def norm_action(v):
    s = (v or "").strip()
    if not s or s in ("—", "-", "无", "空"):
        return ""
    if s.startswith("待") or s.startswith("未") or s.startswith("?"):
        return ""
    return s


def _retire_marked(action):
    """处置是否已明确「退役/替换」（含阻塞、待退役、保留字样的都不算完成）。"""
    s = action or ""
    if not s:
        return False
    if any(w in s for w in ("阻塞", "缺项", "待退役", "不许", "不可退役",
                            "暂不", "保留", "含而不接手")):
        return False
    return ("退役" in s) or ("替换" in s)


def read_rate_rows(path, *, strict=False):
    if not os.path.isfile(path):
        die_not_found("裁决表不存在：%s" % path)
    lines = read_lines(path)
    tables = parse_tables(lines)
    matches = [t for t in tables if (
        {"新条款 id", "旧判据 id", "判定"} <= set(t["header"]) or
        {"新条 id", "旧条 id", "判定"} <= set(t["header"]))]
    t = matches[0] if matches else None
    if not t:
        die_bad_arg("%s 里找不到含「新条款 id/新条 id」「旧判据 id/旧条 id」的表" % rel(path))
    assert t is not None
    if strict and (len(matches) != 1 or len(set(t["header"])) != len(t["header"])):
        raise ValueError("t03 裁决主表或列重复：%s" % rel(path))
    cn = col(t, "新条款 id")
    if cn < 0:
        cn = col(t, "新条 id")
    co = col(t, "旧判据 id")
    if co < 0:
        co = col(t, "旧条 id")
    cv = col(t, "判定")
    ca = col(t, "处置")
    cr = col(t, "理由")
    cg = col(t, "分组")
    if cg < 0:
        cg = col(t, "同套/跨套")
    cse = col(t, "疑似专属")
    if cv < 0:
        die_bad_arg("裁决表缺「判定」列：%s" % rel(path))

    rows = []
    for lineno, cells in t["rows"]:
        if strict and (len(cells) != len(t["header"]) or min(cg, cr, cse) < 0):
            raise ValueError("t03 裁决表第 %d 行缺列/多列：%s" % (lineno, rel(path)))
        if len(cells) <= max(cn, co):
            continue
        nid = cells[cn].strip()
        oid = cells[co].strip()
        if not nid or not oid:
            if strict:
                raise ValueError("t03 裁决表第 %d 行缺 ID：%s" % (lineno, rel(path)))
            continue
        raw_verdict = (cells[cv] if cv < len(cells) else "").strip("`").strip()
        verdict = norm_verdict(raw_verdict)
        if strict and raw_verdict not in VERDICT_VALUES:
            verdict = "未判"
        group = cells[cg].strip() if 0 <= cg < len(cells) else ""
        suspected = cells[cse].strip() if 0 <= cse < len(cells) else ""
        if suspected in ("—", "-", "无", "（空）", "空"):
            suspected = ""
        # 跨套：显式「同套/跨套=跨套」或判定写「跨套·各自保留」都算；不计入率。
        is_cross = ("跨套" in group) or (verdict == "跨套·各自保留")
        rows.append({
            "new": nid,
            "old": oid,
            "verdict": verdict,
            "action": norm_action(cells[ca] if 0 <= ca < len(cells) else ""),
            "group": group,
            "suspected": suspected,
            "reason": cells[cr].strip() if 0 <= cr < len(cells) else "",
            "cross": is_cross,
            "line": lineno,
        })
    if not rows:
        die_bad_arg("裁决表里没有数据行：%s" % rel(path))
    return rows


SAME_RATE_LIMIT = 0.15


def same_rate(rows, total=None):
    """同判法以新 ID 去重，排除仅有跨套对的 ID。"""
    covered = {r["new"] for r in rows if not r["cross"]}
    repeats = {r["new"] for r in rows if not r["cross"] and r["verdict"] == "同判法"}
    only_cross = {r["new"] for r in rows if r["cross"]} - covered
    denominator = len(covered) if total is None else total - len(only_cross)
    return repeats, denominator, len(repeats) / denominator if denominator > 0 else 0.0


def cmd_rate(a):
    path = a.table
    rows = read_rate_rows(path)

    cross_rows = [r for r in rows if r["cross"]]
    work = [r for r in rows if not r["cross"]]

    if not work:
        out("裁决表：%s" % rel(path))
        out("表内对：%d；跨套对 %d（不计入率）" % (len(rows), len(cross_rows)))
        out("结论：无同组对，同判法率不适用，判 0。")
        return 0

    tiers = {v: [r for r in work if r["verdict"] == v] for v in VERDICT_VALUES}
    same, contains = tiers["同判法"], tiers["包含"]
    overlap, diff, und = tiers["重叠但独立"], tiers["不同判法"], [
        r for r in work if r["verdict"] == "未判"]

    new_ids = {r["new"] for r in work}
    same_ids, total, rate = same_rate(rows, a.total)
    if total <= 0:
        die_bad_arg("--total 必须 ≥1（或表内涉及同组新条款数为 0）")

    old_hits = {}
    for r in same:
        old_hits.setdefault(r["old"], []).append(r)
    anomalies = {k: v for k, v in old_hits.items() if len(v) >= 3}
    unmarked = {k: v for k, v in anomalies.items() if not any(x["action"] for x in v)}

    # 包含：同一旧条被 ≥3 条新条命中、且旧条未完成接手（处置未标退役/替换）→ 异常。
    cont_hits = {}
    for r in contains:
        cont_hits.setdefault(r["old"], []).append(r)
    cont_anomalies = {k: v for k, v in cont_hits.items()
                      if len(v) >= 3 and not any(_retire_marked(x["action"]) for x in v)}

    out("裁决表：%s" % rel(path))
    out("表内对：%d（同判法 %d ／ 包含 %d ／ 重叠但独立 %d ／ 不同判法 %d ／ 未判 %d；均只计同组对）"
        % (len(work), len(same), len(contains), len(overlap), len(diff), len(und)))
    out("跨套对 %d（不计入率）" % len(cross_rows))
    susp = [r for r in rows if r["suspected"]]
    out("疑似专属（always 组，建议改归）：%d 条" % len(susp))
    for r in susp:
        out("  - %s → %s ｜依据：%s"
            % (r["new"], r["suspected"], (r["reason"] or "（未写依据）").replace("\n", " ").strip()))
    out("涉及新条款：%d 条；新增总数（%s）：%d" % (
        len(new_ids), "--total" if a.total is not None else "缺省=表内同组去重数", total))
    out("同判法率：%d / %d = %.1f%%（门槛 ≤ 15%%）" % (len(same_ids), total, rate * 100))
    if anomalies:
        out("异常：旧判据被 ≥3 条新条款判为同判法 %d 条" % len(anomalies))
        for k, v in sorted(anomalies.items()):
            mark = "未标记处置" if k in unmarked else "已标记处置"
            out("  %s ← %s（%d 条，%s）" % (k, "、".join(x["new"] for x in v), len(v), mark))
    else:
        out("异常（旧判据 ≥3 条同判法）：无")
    if contains:
        out("包含：%d 对，涉及旧判据 %d 条（可退役 %d ／ 阻塞或其他 %d）" % (
            len(contains), len(cont_hits),
            sum(1 for k, v in cont_hits.items() if all(_retire_marked(x["action"]) for x in v)),
            sum(1 for k, v in cont_hits.items() if not all(_retire_marked(x["action"]) for x in v))))
    if cont_anomalies:
        out("异常：旧判据被 ≥3 条新条款判为「包含」且未完成接手 %d 条" % len(cont_anomalies))
        for k, v in sorted(cont_anomalies.items()):
            out("  %s ← %s（%d 条，未标记退役/替换）"
                % (k, "、".join(x["new"] for x in v), len(v)))
    else:
        out("异常（包含 ≥3 命中且未完成接手）：无")
    if und:
        out("未判明细（仍待语义裁决，脚本不代判）：")
        for r in und[:20]:
            out("  第 %d 行  %s ↔ %s" % (r["line"], r["new"], r["old"]))
        if len(und) > 20:
            out("  …… 另有 %d 对未列" % (len(und) - 20))

    if rate > SAME_RATE_LIMIT:
        out("结论：同判法率超门槛（>15%），判 3 —— 抽取过粗，回 C 档重抽。")
        return 3
    if unmarked or cont_anomalies:
        out("结论：存在 ≥3 条命中且未标记处置/未完成接手，判 4。")
        return 4
    if und:
        out("结论：未判 %d 对，裁决未完成，判 5（本脚本对「未判」的专用码；"
            "3 号留给超门槛、4 号留给异常未处置、0 只在全部判完且合格时给）。" % len(und))
        return 5
    out("结论：全部判完且合格，判 0。")
    return 0


# ---------------------------------------------------------------- lint

# 清单模式查 id 撞名用的默认规则集（--ruleset 已归规则集模式，换集用 PROMPTGATE_RULESET）
def _default_rs_rel():
    """默认集（相对 ROOT 的路径）：现读 META 的 default: true，不写死集名。"""
    try:
        import ruleset_loader as _rl
        return os.path.relpath(_rl.default_set(), ROOT).replace("\\", "/")
    except Exception as _e:
        print("【配置错】读不到默认规则集：%s（rulesets/README.md 看集列表）" % _e)
        sys.exit(2)


DEDUPE_RULESET = _default_rs_rel()


def resolve_source(path_part, skill_dir):
    cands = [os.path.join(ROOT, path_part)]
    cands.append(os.path.join(ROOT, "skills", path_part))
    if skill_dir:
        cands.append(os.path.join(skill_dir, os.path.basename(path_part)))
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def parse_source(cell):
    """`a/SKILL.md:616-618、636` → [(path, [nums...])]。

    出处里 `、` 既可能分隔文件，也可能续写同一文件的行号：
    `h3-prompt-writing/SKILL.md:616-618、636` 的 636 属于前一个文件。
    纯数字片段归给上一个出现的路径；开头的裸数字无法归因，算解析失败。
    """
    items, bad = [], []
    last_path = None
    for tok in re.split(r"[、,，]", cell):
        tok = tok.strip()
        if not tok:
            continue
        m = re.match(r"^([^:：]+)[:：]\s*(.+)$", tok)
        if m:
            last_path = m.group(1).strip()
            nums = m.group(2)
        elif last_path is None:
            bad.append(tok)
            continue
        else:
            nums = tok
        got = []
        ok = True
        for piece in re.split(r"[、,，\s]+", nums):
            piece = piece.strip()
            if not piece:
                continue
            mr = re.fullmatch(r"(\d+)\s*-\s*(\d+)", piece)
            if mr:
                a, b = int(mr.group(1)), int(mr.group(2))
                if a > b:
                    a, b = b, a
                got.extend(range(a, b + 1))
                continue
            if re.fullmatch(r"\d+", piece):
                got.append(int(piece))
                continue
            ok = False
        if not ok or not got:
            bad.append(tok)
            continue
        items.append((last_path, got))
    return items, bad


def parse_only_ids(spec):
    """--only：一行一个 id 的文本文件，或 yaml 片段（列表/含 items: 的映射）→ id 集合。

    用于 lint --ruleset 的分段体检：把给定 id 当作「本次待写入」，其余算「历史欠账」。
    yaml 走 load_fragment（同一套剥注释/截断 markdown 附加节的逻辑），坏格式 → 参数错 exit 2。
    """
    if not spec:
        return None
    p = spec
    if not os.path.isabs(p) and not os.path.isfile(p):
        p = os.path.join(ROOT, spec)
    if not os.path.isfile(p):
        die_bad_arg("--only 文件不存在：%s" % spec)
    ids = set()
    if p.lower().endswith((".yaml", ".yml")):
        buf = io.StringIO()
        frag = []
        try:
            with contextlib.redirect_stdout(buf):     # load_fragment 格式错时自己会 print
                frag, _note = load_fragment(p)
        except SystemExit:
            die_bad_arg("--only 的 yaml 解析失败：%s（%s）"
                        % (spec, buf.getvalue().strip() or "格式不合"))
        for it in frag:
            if isinstance(it, dict):
                ident = str(it.get("id") or "").strip()
                if ident:
                    ids.add(ident)
    else:
        for ln in read_lines(p):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            m = re.match(r"[a-z0-9_]+", s)          # 允许 `id` 或 `id · …` / `id, …`
            if m:
                ids.add(m.group(0))
    if not ids:
        die_bad_arg("--only 里没有解析到任何 id：%s" % spec)
    return ids


def cmd_lint(a):
    """lint：`--list <清单>` 查条款清单，`--ruleset <名/路径>` 查规则集四门槛（二选一）。

    `--ruleset` 可配 `--only <ids 文件或 yaml>` 做分段体检（本次待写入／历史欠账不阻写入）。
    """
    lst, pos = a.list_path, a.clause_list
    if lst and pos:
        p1 = os.path.abspath(os.path.join(ROOT, pos))
        p2 = os.path.abspath(os.path.join(ROOT, lst))
        if p1 != p2:
            die_bad_arg("清单给了两次且不是同一文件：位置参数 %s ／ --list %s" % (pos, lst))
    cl_path = lst or pos
    if cl_path and a.ruleset:
        die_bad_arg("--list（清单）与 --ruleset（规则集）二选一，不能同时给：%s ／ %s"
                    % (cl_path, a.ruleset))
    if not cl_path and not a.ruleset:
        die_bad_arg("lint 需要 --list <清单 md> 或 --ruleset <规则集名/路径>；两者都没给，判不了。"
                    "\n        例：lint --list docs/条款清单_x.md ／ lint --ruleset rulesets/v0.2_promptwriting")
    if cl_path:
        if getattr(a, "only", None):
            die_bad_arg("--only 只用于 --ruleset 分段体检，不能与清单模式（--list）同用")
        return lint_list(a, cl_path)
    # 规则集名/路径的解析直接用 check_sources 的实现（找不到时它自己报【参数错】退 2）
    only = parse_only_ids(getattr(a, "only", None))
    return lint_ruleset(check_sources_mod().resolve_ruleset(a.ruleset), only)


def lint_list(a, cl_path):
    """lint --list：查条款清单（出处行号 + 引文漂移 / 层名 / id / 表列数），有问题退 2。"""
    if not os.path.isfile(cl_path):
        die_not_found("条款清单不存在：%s" % cl_path)
    skill_dir = a.skill_dir
    if skill_dir and not os.path.isabs(skill_dir):
        skill_dir = os.path.join(ROOT, skill_dir)
    if skill_dir and not os.path.isdir(skill_dir):
        die_not_found("--skill-dir 不存在：%s" % a.skill_dir)

    # 查 id 撞名用的规则集：--ruleset 已让给规则集模式，这里改用环境变量换集
    rs_dir = os.environ.get("PROMPTGATE_RULESET") or DEDUPE_RULESET
    if not os.path.isabs(rs_dir):
        rs_dir = os.path.join(ROOT, rs_dir)
    if not os.path.isdir(rs_dir):
        die_not_found("规则集目录不存在：%s" % rs_dir)
    existing = {r["id"] for r in load_ruleset(rs_dir)}
    meta_note = ""
    meta = os.path.join(rs_dir, "META.yaml")
    if os.path.isfile(meta):
        m = re.search(r"^\s*total:\s*(\d+)", read_text(meta), re.M)
        if m and int(m.group(1)) != len(existing):
            meta_note = ("【提示】META.yaml 声明 total: %s，L*/*.yaml 实际 %d 条（差 %+d）——"
                         "撞名按实际条目查。" % (m.group(1), len(existing),
                                             len(existing) - int(m.group(1))))

    lines = read_lines(cl_path)
    t = find_table(parse_tables(lines), ["建议 id", "归层", "出处"])
    if not t:
        die_bad_arg("%s 里找不到含「建议 id」「归层」「出处」的表" % rel(cl_path))
    hdr = t["header"]
    ci, cl, cs = col(t, "建议 id"), col(t, "归层"), col(t, "出处")
    cn = col(t, "#")

    issues = []      # (类别, 行号, 说明)

    def add(cat, lineno, msg):
        issues.append((cat, lineno, msg))

    seen = {}
    file_cache = {}
    n_rows = 0
    n_cite_ok = n_cite_drift = n_cite_skip = 0
    for lineno, cells in t["rows"]:
        n_rows += 1
        if len(cells) != len(hdr):
            add("表列数", lineno, "该行 %d 列，表头 %d 列" % (len(cells), len(hdr)))
            continue
        ident = cells[ci].strip()
        layer = cells[cl].strip()
        src = cells[cs].strip()

        if not ident:
            add("id", lineno, "id 为空")
        elif not re.fullmatch(r"[a-z0-9_]+", ident):
            add("id", lineno, "id 含非法字符：%s（只允许 a-z0-9_）" % ident)
        if ident:
            if ident in existing:
                add("id撞现有", lineno, "id 与现有判据重名：%s" % ident)
            if ident in seen:
                add("id重复", lineno, "id 与第 %d 行重复：%s" % (seen[ident], ident))
            else:
                seen[ident] = lineno

        m = re.match(r"^(L[1-8])\s*(.*)$", layer)
        if not m:
            add("层名", lineno, "层名不合规：%r（须 L1…L8 + 中文名）" % layer)
        else:
            lk, zh = m.group(1), m.group(2).strip()
            if zh and zh not in LAYER_ALIASES[lk]:
                add("层名", lineno, "层名与层号不符：%s（%s 允许：%s）" % (
                    layer, lk, "／".join(sorted(LAYER_ALIASES[lk]))))

        items, bad = parse_source(src)
        for b in bad:
            add("出处", lineno, "出处片段无法解析：%s" % b)
        if not items:
            add("出处", lineno, "出处为空或全不可解析：%s" % src)
        # 门槛1 的引文部分：与 --ruleset 共用 scan_source（同一套 resolve/quote_verdict）
        for c in scan_source(src)[0]:
            if c["status"] == "ok":
                n_cite_ok += 1
            elif c["status"] == "drift":
                n_cite_drift += 1
                tgt = "%s:%s" % (rel(c["file"]) if c["file"] else c["path"], c["lines"] or "?")
                actual = (c["actual"] or "").strip() or "（空行）"
                add("引文漂移", lineno, "%s 该行已无此句（实际：%s）" % (tgt, actual[:28]))
            elif c["status"] == "missing":
                pass                    # 文件不存在已由下面 resolve_source 计入「出处」
            else:
                n_cite_skip += 1

        for path_part, nums in items:
            fp = resolve_source(path_part, skill_dir)
            if not fp:
                add("出处", lineno, "文件不存在：%s" % path_part)
                continue
            if fp not in file_cache:
                file_cache[fp] = len(read_lines(fp))
            n = file_cache[fp]
            over = [x for x in nums if x < 1 or x > n]
            if over:
                add("出处", lineno, "行号越界：%s:%s（该文件 %d 行）" % (
                    path_part, "、".join(map(str, sorted(set(over)))), n))

    groups = {}
    for cat, lineno, msg in issues:
        groups.setdefault(cat, []).append((lineno, msg))

    out("清单：%s" % rel(os.path.abspath(cl_path)))
    out("现有判据：%d 条（%s）" % (len(existing), rel(rs_dir)))
    if meta_note:
        out(meta_note)
    if skill_dir:
        out("技能目录：%s" % rel(os.path.abspath(skill_dir)))
    out("表行数：%d ／ 表头列数：%d（%s）" % (n_rows, len(hdr), " | ".join(hdr)))
    out("出处引文：相符 %d 处 ／ 漂移 %d 处 ／ 无法比对 %d 处（与 check_sources 同一判定）"
        % (n_cite_ok, n_cite_drift, n_cite_skip))
    if n_cite_ok + n_cite_drift == 0:
        out("【提示】本清单的出处只写了 `文件:行号`、不带「…」引文，无可比对——"
            "行号对但内容被改写的失效这类清单查不出来；入库时出处带上原文即可核（见 lint --ruleset）。")
    out("—" * 60)
    if not issues:
        out("检查项：出处行号 / 出处引文漂移 / 层名 / id 字符集 / id 重复 / id 撞现有 / 表列数 —— 全部通过。")
        return 0

    order = ["表列数", "id", "id重复", "id撞现有", "层名", "出处", "引文漂移"]
    out("问题合计：%d 条" % len(issues))
    for cat in order:
        if cat not in groups:
            continue
        out("  %-8s %d 条" % (cat, len(groups[cat])))
    for cat in order:
        if cat not in groups:
            continue
        out("")
        out("## %s（%d 条）" % (cat, len(groups[cat])))
        for lineno, msg in groups[cat][:20]:
            out("  第 %d 行  %s" % (lineno, msg))
        if len(groups[cat]) > 20:
            out("  …… 另有 %d 条未列" % (len(groups[cat]) - 20))
    out("")
    out("结论：有 %d 条问题，判 2（清单未改，交由人修）。" % len(issues))
    return 2


# ---------------------------------------------------------------- lint --ruleset

# 四道机器门槛（§9.2 的第 1/3/4/5 条；第 2 条「删了会变差」只能人判，脚本不碰）
#   1 出处：指得出「文件:行号」且引文对得上（漂移/未备份/不可解析都算不过）
#   3 非操作约束：name+ask 讲到「人怎么动手」就不过（只提示命中词，不改判据）
#   4 可判可归层：layer 合法（L1–L8）且 ask 里带判定词
#   5 有改法：fail_hint 非空、且不是空话
GATE3_OPS = ["提卡", "检索", "安装", "授权", "提交", "上传", "下载", "登录",
             "开新会话", "备份"]
GATE4_JUDGE = re.compile(r"是否|有没有|能不能|有无|错了没有|≥|≤|[0-9０-９]")
# 弱判定词：疑问语气（「…变过吗？」「数一下几个主体」）同样能判有/无，但不算硬判定词，
# 单列出来便于审计——不合格的 ask 是「只写要求、不带问句」那种（如「逐镜列出五项」）。
GATE4_WEAK = re.compile(r"[？?]|[吗嘛]|几[个项条处]|哪[一里项些]|多少")
GATE5_EMPTY = ["补充细节", "写清楚", "更自然", "注意一下", "加点细节", "完善"]
GATE1_FAIL = ("drift", "unparsable", "missing")

# check_sources.main 里内联的「裸技能名」过滤（只留形如 h3-prompt-guide 的名字）：
# 那段是 main() 里的局部逻辑、不是可 import 的函数，这里是唯一一处等价复写
_BARE_UNIT = re.compile(r"^[a-z0-9][a-z0-9-]{2,}$")

CITE_STATUS_ZH = {"ok": "相符", "drift": "漂移", "missing": "未备份",
                  "unparsable": "不可解析", "skip": "无法比对"}

_CS = None


def check_sources_mod():
    """加载 check_sources.py（来源解析与引文漂移的唯一实现，这里只 import 不复制）。"""
    global _CS
    if _CS is None:
        p = os.path.join(ROOT, "check_sources.py")
        if not os.path.isfile(p):
            die_not_found("缺少 check_sources.py（出处核对依赖它）：%s" % rel(p))
        spec = importlib.util.spec_from_file_location("promptgate_check_sources", p)
        if spec is None or spec.loader is None:
            die_not_found("check_sources.py 无法作为模块加载：%s" % rel(p))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _CS = mod
    return _CS


def scan_source(src_text):
    """把一条 source 拆成逐处引用并判定 → (引用列表, 备注)。

    切引用用 check_sources 的 CITE_RE／BARE_RE，找备份用它的 resolve()，
    取引文用 quote_at()，判相符/漂移用 quote_verdict()——本函数只负责按 source
    的书写顺序走一遍、把结果归类，不另写一套比对逻辑（两处口径必须一致）。

    每项：{path, lines, quote, status, file, lineno, actual, where, why}
      status：ok 相符 ／ drift 漂移 ／ missing 未备份 ／ unparsable 不可解析 ／ skip 无法比对
    """
    cs = check_sources_mod()
    events = [(m.start(), "cite", m) for m in cs.CITE_RE.finditer(src_text)]
    events += [(m.start(), "bare", m) for m in cs.BARE_RE.finditer(src_text)]
    events.sort(key=lambda t: t[0])

    rows, last = [], None
    for _pos, kind, m in events:
        if kind == "cite":
            p = m.group("path")
            if ":" in p or "：" in p:                 # 中文串里的冒号（「轴线：180°」）不是路径
                continue
            if "/" not in p and "." not in p and not _BARE_UNIT.match(p):
                continue
            expr = m.group("lines")
            fp = cs.resolve(p, src_text)
            last = (p, fp)
        else:
            if not last:                              # 裸行号前面没有文件名，无法归因
                continue
            p, fp = last
            expr = m.group(1)

        q, _end = cs.quote_at(src_text, m.end())
        verdict, info = cs.quote_verdict(q, fp, expr)
        spans = cs.parse_spans(expr)
        total = len(cs.file_lines(fp)) if fp else 0
        over = bool(spans) and total and all(hi > total for _lo, hi in spans)

        if verdict == "ok":
            status = "ok"
        elif verdict == "drift":
            status = "drift"
        elif not fp:
            status = "missing"
        else:
            status = "skip"

        line_no = spans[0][0] if spans else 0
        actual = ""
        if fp and 1 <= line_no <= total:
            actual = cs.file_lines(fp)[line_no - 1]
        if status == "drift" and (info.get("actual") or "").strip():
            actual = info["actual"]
        if over:
            status = "drift"                          # 行号已不存在，等同漂移
            actual = "（行号超界：%s 仅 %d 行）" % (rel(fp), total)

        rows.append({
            "path": p, "lines": expr, "quote": q, "status": status,
            "file": fp, "lineno": line_no, "actual": actual,
            "where": info.get("where", 0), "why": info.get("why", ""),
            "over": over,
        })

    if not rows:
        return [{"path": src_text.strip()[:40], "lines": "", "quote": None,
                 "status": "unparsable", "file": None, "lineno": 0,
                 "actual": "", "where": 0, "why": "无 `文件:行号` 形式引用",
                 "over": False}], "无 `文件:行号` 形式引用"
    return rows, ""


def gate1(cites):
    """门槛1：任一处漂移／不可解析／未备份 → 不过。"""
    bad = [c for c in cites if c["status"] in GATE1_FAIL and not c["over"]]
    over = [c for c in cites if c["over"]]
    if not bad and not over:
        return True, ""
    kinds = []
    for k in ("drift", "unparsable", "missing"):
        n = len([c for c in cites if c["status"] == k]) + \
            (len(over) if k == "drift" else 0)
        if n:
            kinds.append("%s %d 处" % (CITE_STATUS_ZH[k], n))
    return False, "／".join(kinds)


def gate3(item):
    """门槛3：命中操作词表 → 不过（只提示命中词，不替人删条）。"""
    text = (item.get("name") or "") + "\n" + (item.get("ask") or "")
    if not text.strip():
        return None, ""
    hits = [w for w in GATE3_OPS if w in text]
    return (not hits), ("命中操作词：%s" % "、".join(hits)) if hits else ""


def gate4(item):
    """门槛4：layer 合法（L1–L8）且 ask 带判定词。返回 (结果, 原因, 判定词类型)。"""
    layer = item.get("layer") or item.get("_layer") or ""
    lk = layer_key(layer)
    ask = item.get("ask") or ""
    if not lk:
        return False, "层名不合法：%r（须 L1…L8）" % layer, ""
    m = GATE4_JUDGE.search(ask)
    if m:
        return True, "", "硬"
    m = GATE4_WEAK.search(ask)
    if m:
        return True, "", "弱（%s）" % m.group(0)
    return False, "ask 无判定词（是否/有没有/能不能/有无/≥/≤/数字，也无问句）", ""


def gate5(item):
    """门槛5：fail_hint 空 → 漏填；命中空话词表 → 空话。两者都不过。"""
    hint = (item.get("fail_hint") or "").strip()
    if not hint:
        return False, "漏填", "漏填"
    hits = [w for w in GATE5_EMPTY if w in hint]
    if hits:
        return False, "空话：%s" % "、".join(hits), "空话"
    return True, "", ""


def cite_loc(cites, limit=3):
    """来源定位：`skills/...:行号`，最多 3 处。"""
    parts = []
    for c in cites[:limit]:
        if c["file"]:
            parts.append("%s:%s" % (rel(c["file"]), c["lines"] or "?"))
        elif c["path"]:
            label = "不可解析" if c["status"] == "unparsable" else "未备份"
            head = cell(c["path"], 24)
            parts.append("%s:%s" % (label, head))
    return "，".join(parts) if parts else "—"


def cite_excerpt(cites):
    """原文摘录：漂移取「实际」行，否则取第一处引用的目标行；各取前 40 字。"""
    drifts = [c for c in cites if c["status"] == "drift"]
    for c in drifts:
        if (c["actual"] or "").strip():
            return c["actual"].strip()[:40], c
    if drifts:
        return "（空行）", drifts[0]
    for c in cites:
        s = (c["actual"] or "").strip()
        if s:
            return s[:40], c
    return "—", None


def cell(s, width=None):
    """单元格文本：换行压成空格、竖线换成「／」（避免撑破表格列数）。"""
    t = ("" if s is None else str(s)).replace("\n", " ").replace("|", "／").strip()
    return t[:width] if width else t


def mark(ok):
    if ok is None:
        return "—"
    return "✓" if ok else "✗"


def lint_ruleset(rs_dir, only=None):
    """lint --ruleset：逐条跑门槛 1/3/4/5 ＋ 条件字段，出表 + 统计 + 需补清单。

    only（id 集合，来自 --only）：给了就分两段——`## 本次待写入`（id∈only）与
    `## 历史欠账（不阻写入）`（其余）；本次段有不过 → 7，仅历史段有不过 → 0。
    不给 only：保持旧口径（有不过即 7）。
    """
    items = load_ruleset(rs_dir)
    if not items:
        die_bad_arg("规则集里没有活判据：%s" % rel(rs_dir))

    rows, n_drift_cite, drift_items = [], 0, 0
    _cond_axes = cond_axis_dirs(rs_dir)
    _new_tags = []
    for it in items:
        src = (it.get("source") or "").strip()
        cites, _note = scan_source(src) if src else ([], "")
        if not src:
            cites = [{"path": "", "lines": "", "quote": None, "status": "unparsable",
                      "file": None, "lineno": 0, "actual": "", "where": 0,
                      "why": "source 为空", "over": False}]
        g1, why1 = gate1(cites)
        g3, why3 = gate3(it)
        g4, why4, g4kind = gate4(it)
        g5, why5, g5kind = gate5(it)
        # 条件字段：写错的 applies_if 会被 loader 原样带出来，下游只会当 always 跑。
        # 这里当场计不合格，不让拼错的条件静默失效。
        _cond = str(it.get("applies_if") or "").strip()
        g6 = (not _cond) or _cond in APPLIES_VALUES
        why6 = "" if g6 else ("applies_if 不在合法集合：%s（可用：%s）"
                              % (_cond, "/".join(APPLIES_VALUES)))
        # 标签（tag）：非空时校验「轴目录存在 + 值文件存在」；命中历史标签表（COND_ORDER）
        # 之外的新建值给提示行。tag 是条目字段，与 applies_if 同属“条件”维度。
        _tag = str(it.get("tag") or "").strip()
        g7, why7, _new_tag = True, "", ""
        if _tag:
            if "/" not in _tag:
                g7, why7 = False, "tag 写法不合：%r（须 `轴/值`）" % _tag
            else:
                _ax, _val = [p.strip() for p in _tag.split("/", 1)]
                if not _ax or not _val:
                    g7, why7 = False, "tag 写法不合：%r（须 `轴/值`）" % _tag
                elif _ax not in _cond_axes:
                    g7, why7 = False, ("tag 轴不存在：%s（可用轴：%s；轴只能人工建目录新增）"
                                       % (_ax, "／".join(_cond_axes) or "无"))
                elif not os.path.isfile(os.path.join(rs_dir, "_cond", _ax, _val + ".yaml")):
                    g7, why7 = False, "tag 值文件不存在：_cond/%s/%s.yaml" % (_ax, _val)
                elif _val not in (COND_ORDER.get(_ax) or ()):
                    _new_tag = "%s/%s" % (_ax, _val)
                    if _new_tag not in _new_tags:
                        _new_tags.append(_new_tag)
        d = len([c for c in cites if c["status"] == "drift"])
        n_drift_cite += d
        if d:
            drift_items += 1
        issues = [x for x in (why1, why3, why4, why5, why6, why7) if x]
        rows.append({
            "item": it, "id": it["id"], "layer": it.get("layer", ""),
            "name": it.get("name", ""), "cites": cites, "d": d,
            "g1": g1, "g3": g3, "g4": g4, "g5": g5, "g6": g6, "g7": g7,
            "g5kind": g5kind, "g4kind": g4kind, "issues": issues,
            "new_tag": _new_tag,
            "reasons": {"门槛1": why1, "门槛3": why3, "门槛4": why4, "门槛5": why5,
                        "条件": why6, "标签": why7},
        })

    def layer_of(r):
        return layer_key(r["layer"]) or "—"

    rows.sort(key=lambda r: (layer_of(r), r["id"]))

    out("[lint --ruleset] 规则集：%s" % rel(rs_dir))
    out("活判据 %d 条（已排除 retired: 块）；门槛1 出处／门槛3 非操作约束／"
        "门槛4 可判可归层／门槛5 有改法。" % len(rows))
    out("门槛2「删掉它模型会变差」机器判不了，须人判并在报告里写明结论。")
    out("出处核对走 check_sources：切引用／找备份／取引文／判漂移全部复用它的函数，"
        "本脚本只扫整块 source（含续行；check_sources 只看 source 首行，故处数可能略多）。")
    out("")
    out("| id | 层 | 门槛1 | 门槛3 | 门槛4 | 门槛5 | 条件 | 来源定位 | 原文摘录 | 问题 |")
    out("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        loc = cite_loc(r["cites"])
        exc, _c = cite_excerpt(r["cites"])
        out("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], cell(r["layer"], 10), mark(r["g1"]), mark(r["g3"]), mark(r["g4"]),
            mark(r["g5"]), mark(r["g6"]), cell(loc, 90), cell(exc, 40),
            cell("；".join(r["issues"]) or "—", 60)))
    out("")

    # ── 分两段：本次待写入（--only 指定）／历史欠账（不阻写入）
    def _is_fail(r):
        return not (r["g1"] and r["g3"] and r["g4"] and r["g5"] and r["g6"] and r["g7"])

    def _dump_fail_lines(rws):
        fs = [r for r in rws if _is_fail(r)]
        if not fs:
            out("  （全过）")
            return
        for r in fs:
            for label in ("门槛1", "门槛3", "门槛4", "门槛5", "条件", "标签"):
                why = (r.get("reasons") or {}).get(label) or ""
                if why:
                    out("  %s · %s · %s" % (r["id"], label, why))

    if only:
        scope_rows = [r for r in rows if r["id"] in only]
        found = {r["id"] for r in scope_rows}
        missing = [i for i in only if i not in found]
        hist_rows = [r for r in rows if r["id"] not in only]
        scope_fails = [r for r in scope_rows if _is_fail(r)]
        out("## 本次待写入（%d 条）" % len(scope_rows))
        out("")
        if not scope_rows:
            out("  （--only 的 %d 个 id 均不在本集活条目里；可能尚未 apply）" % len(only))
        _dump_fail_lines(scope_rows)
        if missing:
            out("  注：--only 中 %d 个 id 不在本集：%s"
                % (len(missing), "、".join(missing[:10])))
        out("")
    else:
        scope_rows, scope_fails, missing = [], [], []
        hist_rows = rows

    hist_fails = [r for r in hist_rows if _is_fail(r)]
    out("## 历史欠账（不阻写入）（%d 条）" % len(hist_rows))
    out("")
    if only:
        out("  历史欠账 %d 条，不阻写入。" % len(hist_fails))
    g1f = [r for r in hist_rows if not r["g1"]]
    g3f = [r for r in hist_rows if not r["g3"]]
    g4f = [r for r in hist_rows if not r["g4"]]
    g5f = [r for r in hist_rows if not r["g5"]]
    g6f = [r for r in hist_rows if not r["g6"]]
    g7f = [r for r in hist_rows if not r["g7"]]
    miss_hint = [r for r in g5f if r["g5kind"] == "漏填"]
    empty_hint = [r for r in g5f if r["g5kind"] == "空话"]
    out("  历史 %d 条：门槛1 不过 %d 条 · 门槛3 不过 %d 条 · 门槛4 不过 %d 条 · 门槛5 不过 %d 条 · 条件 不过 %d 条 · 标签 不过 %d 条"
        % (len(hist_rows), len(g1f), len(g3f), len(g4f), len(g5f), len(g6f), len(g7f)))
    out("")

    if not hist_fails:
        out("  （无：历史条目四道机器门槛全过，剩下只有门槛2「删了会变差」需人判）")
        out("")
    if g1f:
        out("  门槛1 出处（%d 条）—— 改行号对齐引文，或删掉对不上的引文；"
            "未备份的补 skills/ 备份或改指已备份文件" % len(g1f))
        for r in g1f:
            bad = [c for c in r["cites"] if c["status"] in GATE1_FAIL or c["over"]]
            for c in bad[:3]:
                tgt = "%s:%s" % (rel(c["file"]) if c["file"] else "未备份:" + (c["path"] or ""),
                                 c["lines"] or "?")
                if c["status"] == "drift":
                    seen = (c["actual"] or "").strip()[:30] or "（空行）"
                    tail = ("实际在第 %d 行：%s" % (c["where"], seen) if c["where"]
                            else "该行已无此句：%s" % seen)
                    out("    %-22s %s → 漂移；%s" % (r["id"], tgt, tail))
                elif c["status"] == "missing":
                    out("    %-22s %s → 未备份（skills/ 下找不到，出处无法核对）" % (r["id"], tgt))
                else:
                    out("    %-22s %s → 不可解析（没有 `文件:行号`，无法核对）"
                        % (r["id"], (c["path"] or "（空）")[:40]))
        out("")
    if g3f:
        out("  门槛3 非操作约束（%d 条）—— 判据若在讲人怎么动手，整条剔除（§9.2 第 3 条）" % len(g3f))
        for r in g3f:
            hit = [i for i in r["issues"] if "操作词" in i]
            out("    %-22s %s" % (r["id"], hit[0] if hit else ""))
        out("")
    if g4f:
        out("  门槛4 可判可归层（%d 条）—— 层名须 L1–L8；ask 要有「有/无」可判的问法，"
            "陈述式清单补一个「有没有／是否」即可，或人工确认清单式可判后放行" % len(g4f))
        for r in g4f:
            hit = [i for i in r["issues"] if "层名" in i or "判定词" in i]
            out("    %-22s %s" % (r["id"], hit[0] if hit else ""))
        out("")
    if g5f:
        out("  门槛5 有改法（%d 条：漏填 %d ／ 空话 %d）—— fail_hint 必须写得出「把 X 改成 Y」"
            % (len(g5f), len(miss_hint), len(empty_hint)))
        for r in miss_hint:
            out("    %-22s 漏填 → 补一行 fail_hint：「<现在写成什么> → 改成 <该写成什么>」" % r["id"])
        for r in empty_hint:
            out("    %-22s 空话 → 换成可执行改法（现在：%s）"
                % (r["id"], cell([i for i in r["issues"] if "空话" in i][:1], 30)))
        out("")

    if g6f:
        out("  条件 applies_if 不合法（%d 条）—— 只用 %s；写错的值会被当 always 跑"
            % (len(g6f), "/".join(APPLIES_VALUES)))
        for r in g6f:
            out("    %-22s %s" % (r["id"], (r.get("reasons") or {}).get("条件", "")))
        out("")

    if g7f:
        out("  标签 tag 不合格（%d 条）—— tag 须为「轴/值」，轴限 _cond/ 下现存的轴，值须有对应 yaml 文件"
            % len(g7f))
        for r in g7f:
            out("    %-22s %s" % (r["id"], (r.get("reasons") or {}).get("标签", "")))
        out("")

    if _new_tags:
        out("  新建标签（无历史条数）：%s —— 值不在历史标签表（COND_ORDER），属新建；"
            "apply 新建须带 tag_reason（写明这是哪一套），单条也可成标签、不设数量上限"
            % "、".join(_new_tags))
        out("")

    # ── 统计（全集）
    out("总 %d 条：门槛1 不过 %d 条 · 门槛3 不过 %d 条 · 门槛4 不过 %d 条 · 门槛5 不过 %d 条 · 条件 不过 %d 条 · 标签 不过 %d 条"
        % (len(rows),
           len([r for r in rows if not r["g1"]]), len([r for r in rows if not r["g3"]]),
           len([r for r in rows if not r["g4"]]), len([r for r in rows if not r["g5"]]),
           len([r for r in rows if not r["g6"]]), len([r for r in rows if not r["g7"]])))
    ok_n = len(rows) - len([r for r in rows if _is_fail(r)])
    if only:
        if scope_fails:
            out("结论：本次待写入 %d 条中 %d 条未过门槛，不可入库（exit 7）；历史欠账不阻。"
                % (len(scope_rows), len(scope_fails)))
            return 7
        out("结论：本次待写入 %d 条全过门槛，可入库（另需人判门槛2）；历史欠账不阻写入。"
            % len(scope_rows))
        return 0
    if hist_fails:
        out("结论：不可入库（共 %d 条未过；机器门槛已过 %d 条，待补后重跑）"
            % (len(hist_fails), ok_n))
        return 7
    out("结论：可入库（仅人工门槛2待判）")
    return 0


# ---------------------------------------------------------------- apply
#
# 把「yaml 片段」校验后插入规则集的 L*/*.yaml。
#
# 三条静默失效，代码里各有一处守卫：
#   ① 插入位置：条目必须落在 `items:` 列表里。该列表在第一个顶格 `output_format:`
#      处结束；`retired:` 在它之后。把 `- id:` 直接插到 `retired:` 之前（= output_format
#      之后）会让 YAML 变成「映射后面跟块序列」——yaml.safe_load 直接抛 ParserError，
#      build_packs 读不到这批条目；若解析器更宽松，load_ruleset 又会把它们当活条目，
#      两边口径不一致。所以锚点取 `output_format:` 与 `retired:` 中更早的那个：
#      有 output_format 就插它前面（这仍在 retired 之前），没有才退回 retired / 文件末尾。
#   ② 退役区：顶格 `retired:` 之后的 `- id:` 是退役条，judge 不判、包不重建。锚点
#      永远不会落到 retired: 之后，并在输出里把「第 N 行 / 在谁之前」打出来。
#   ③ 写法：条目里的 `layer` 只用于路由到层文件，**不写进 yaml**——86 条现有条目
#      都没有 item 级 layer，层由所在文件与 build_packs 注入的 `_layer` 决定。
#
# 校验口径只用现成实现：出处/漂移用 check_sources（resolve / quote_at / quote_verdict，
# 经 scan_source），空话词表用 gate5，层名用 layer_key。不另写一套比对。

APPLY_LAYERS = ["L1", "L2", "L3", "L4", "L5", "L6", "L8"]
APPLY_REQUIRED = ("id", "name", "layer", "source", "ask", "fail_hint")
APPLY_KEEP = ("id", "scope", "name", "source", "ask", "fail_hint", "verify", "spec",
              "applies_if", "tag")
APPLY_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_]*$")
APPLY_ASK_MIN = 15
APPLY_ASK_MARK = re.compile(r"[？?]|是否|有没有|能不能|多少|几")
APPLY_SKIP_DIRS = ("packs", "sub")


def resolve_ruleset_dir(name):
    """规则集名/路径 → 绝对目录；不存在 → 【参数错】+ cp 提示，exit 2。"""
    nm = (name or "").strip() or _default_rs_rel()   # 不给 → 现读默认集，不写死集名
    cands = [nm] if os.path.isabs(nm) else [os.path.join(ROOT, nm),
                                            os.path.join(ROOT, "rulesets", nm)]
    for c in cands:
        if os.path.isdir(c) and layer_files_dict(os.path.abspath(c)):
            return os.path.abspath(c)
    print("【参数错】找不到规则集：%s" % nm)
    print("  先复制一份再改：cp -r rulesets/v0.2_promptwriting rulesets/<新名>")
    print("  然后：python skill_intake.py apply <片段.yaml> --ruleset rulesets/<新名>")
    sys.exit(2)


def layer_files_dict(rs_dir):
    """{L1: 文件绝对路径, …}；跳过 packs/sub 与 _ 开头的备份目录。"""
    found = {}
    for key in APPLY_LAYERS:
        for f in sorted(glob.glob(os.path.join(rs_dir, "%s_*" % key, "*.yaml"))):
            segs = os.path.relpath(f, rs_dir).replace("\\", "/").split("/")
            if any(s.startswith("_") or s in APPLY_SKIP_DIRS for s in segs):
                continue
            found[key] = f
            break
    return found


def collect_ids(rs_dir):
    """→ (活条目 id 列表, 退役 id 列表)。退役 = 顶格 `retired:` 之后的 `- id:`。"""
    live, retired = [], []
    for f in layer_files_dict(rs_dir).values():
        cut = len(read_lines(f))
        for i, ln in enumerate(read_lines(f)):
            if ln.startswith("retired:"):
                cut = i
                break
        for i, ln in enumerate(read_lines(f)):
            m = re.match(r"^- id:\s*(\S+)", ln)
            if not m:
                continue
            (live if i < cut else retired).append(m.group(1))
    return live, retired


FRAG_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
FRAG_FENCE_RE = re.compile(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```[ \t]*$", re.S | re.M)


def unwrap_fragment(text):
    """删 HTML 注释块 + 处理 markdown 围栏。

    返回 (正文, 备注)。三种情形：
      · 无围栏 → 原样返回（只删了注释）；
      · 全文被单个围栏包住 → 剥围栏，只留内部；
      · 夹多段围栏（栏外有别的文字）→ 各段内部全部抽出，返回列表，由调用方逐段解析后拼成一个 list。
    """
    notes = []
    body = FRAG_COMMENT_RE.sub("", text or "")
    if "```" not in body:
        return body, notes
    chunks = FRAG_FENCE_RE.findall(body)
    outside = FRAG_FENCE_RE.sub("", body).strip()
    if not chunks:
        notes.append("有未闭合的 ``` 围栏（没找到配对闭栏），按原文试解析")
        return body, notes
    if len(chunks) == 1 and not outside:
        notes.append("已剥外层 markdown 围栏")
        return chunks[0], notes
    notes.append("夹 %d 段围栏（栏外 %d 字文字已忽略），逐段解析后拼成一个列表"
                 % (len(chunks), len(outside)))
    return chunks, notes


def load_fragment(path):
    """读片段 → (条目列表, 备注)。

    先剥包裹（注释／单围栏／多段围栏），再 yaml.safe_load；列表或含 items: 的映射都认。
    """
    if not os.path.isfile(path):
        die_bad_arg("片段文件不存在：%s" % path)
    body, notes = unwrap_fragment(read_text(path))
    chunks = body if isinstance(body, list) else [body]

    docs = []
    for i, chunk in enumerate(chunks, 1):
        where = "" if len(chunks) == 1 else "第 %d 段围栏 " % i
        try:
            docs.append(yaml.safe_load(chunk))
            continue
        except Exception as e:
            first_err = e
        # 回退：t02 要求 yaml 清单之后再追加 `## 未过门槛的候选` 等 markdown 节，
        # 整份交给 yaml 必然解析失败（`##` 被当注释，后面的表格行就炸）。按第一个
        # markdown 标题截断只解析 YAML 段；仍失败才报错。
        m = re.search(r"^#{2,4}[ \t]+\S.*$", chunk, re.M)
        if m and m.start() > 0:
            head = chunk[:m.start()]
            try:
                doc = yaml.safe_load(head)
            except Exception:
                doc = None
            else:
                docs.append(doc)
                notes.append("已截断 YAML 之后的 markdown 附加节（原第 %d 行起）"
                             % (head.count("\n") + 1))
                continue
        print("【片段格式错】%s %s不是合法 yaml：%s" % (rel(path), where, first_err))
        sys.exit(9)

    frag = []
    for doc in docs:
        if doc is None:
            continue
        if isinstance(doc, dict) and isinstance(doc.get("items"), list):
            frag.extend(doc["items"])
            notes.append("片段是含 items: 的映射，只取 items 列表")
            continue
        if isinstance(doc, list):
            frag.extend(doc)
            continue
        print("【片段格式错】%s 顶层必须是 yaml 列表（或含 items: 的映射），实际是 %s"
              % (rel(path), type(doc).__name__))
        sys.exit(9)
    return frag, "；".join(notes)


def validate_item(it, layer_files):
    """逐条校验 → (规整后的条目或 None, 问题列表)。"""
    if not isinstance(it, dict):
        return None, ["不是键值条（实际是 %s）" % type(it).__name__]
    probs = []
    for k in APPLY_REQUIRED:
        v = it.get(k)
        if v is None or (isinstance(v, str) and not v.strip()):
            probs.append("缺 %s" % k)

    ident = str(it.get("id") or "").strip()
    if ident and not APPLY_ID_RE.match(ident):
        probs.append("id 不合法：%r（只允许 [a-z0-9_]，小写开头）" % ident)

    raw_layer = str(it.get("layer") or "").strip()
    lk = layer_key(raw_layer)
    if not lk or lk not in APPLY_LAYERS:
        probs.append("layer 不合法：%r（须 L1…L8）" % raw_layer)
    elif lk not in layer_files:
        probs.append("layer %s 在目标规则集里没有对应文件（%s_*/）" % (lk, lk))

    src = str(it.get("source") or "").strip()
    if src:
        if "「" not in src or "」" not in src:
            probs.append("source 缺「」引文（必须是 路径:行号「逐字原文」）")
        rows, note = scan_source(src)
        if note:
            probs.append("source 无法解析：%s" % note)
        ok_cite = 0
        for c in rows:
            if not c.get("quote"):
                probs.append("source 的引用缺引文：%s:%s 后面没有「…」" %
                             (c.get("path") or "?", c.get("lines") or "?"))
                continue
            if c.get("status") == "ok":
                ok_cite += 1
                continue
            if c.get("over"):
                probs.append("行号超界：%s:%s（不是漂移就是编行号）" %
                             (rel(c["file"]) if c.get("file") else c.get("path"),
                              c.get("lines")))
            elif c.get("status") == "drift":
                actual = (c.get("actual") or "").strip().replace("\r", "")[:40]
                probs.append("引文对不上：%s:%s 该行已不是这句（现为「%s」）" %
                             (rel(c["file"]) if c.get("file") else c.get("path"),
                              c.get("lines"), actual))
            elif c.get("status") == "missing":
                probs.append("出处文件找不到：%s" % (c.get("path") or "?"))
            else:
                probs.append("引文无法比对：%s:%s（%s）" %
                             (c.get("path") or "?", c.get("lines") or "?",
                              c.get("why") or c.get("status")))
        if not ok_cite and not probs:
            probs.append("source 没有一处通过核对的引用")

    ask = str(it.get("ask") or "").strip()
    if ask:
        if len(ask) < APPLY_ASK_MIN:
            probs.append("ask 过短：%d 字（< %d，像摘要不像问句）" % (len(ask), APPLY_ASK_MIN))
        elif not APPLY_ASK_MARK.search(ask):
            probs.append("ask 不是问句：无 ？/是否/有没有/能不能/多少/几")

    hint = str(it.get("fail_hint") or "").strip()
    if hint:
        ok, why, _kind = gate5(it)
        if not ok:
            probs.append("fail_hint %s" % why)

    if probs:
        return None, probs
    clean = {}
    for k in APPLY_KEEP:
        if k in it and it[k] is not None:
            clean[k] = it[k]
    clean["layer"] = lk                      # 仅路由用，dump 时剥掉
    clean["id"] = ident
    return clean, []


def dump_item(item):
    """一条 → yaml 块（顶层 `- `，可直接拼进 items 列表）。layer 不写入。"""
    d = {}
    for k in APPLY_KEEP:
        if k in item and item[k] is not None and item[k] != "":
            d[k] = item[k]
    return yaml.safe_dump([d], allow_unicode=True, sort_keys=False,
                          width=100, default_flow_style=False)


def apply_anchor(lines):
    """→ (插在第几行之前, 锚点名, 文件有无 retired)。见本节顶部守卫 ①。"""
    has_retired = any(ln.startswith("retired:") for ln in lines)
    for i, ln in enumerate(lines):
        if ln.startswith("output_format:"):
            return i, "output_format:", has_retired
    for i, ln in enumerate(lines):
        if ln.startswith("retired:"):
            return i, "retired:", has_retired
    return len(lines), "文件末尾", has_retired


def compose(original, block):
    """把 block 插到锚点之前；沿用原文件的换行（CRLF 不降级成 LF）。"""
    nl = "\r\n" if "\r\n" in original else "\n"
    lines = original.splitlines()
    idx, _anchor, _hr = apply_anchor(lines)
    blk = block.replace("\r\n", "\n").splitlines()
    text = nl.join(lines[:idx] + blk + lines[idx:])
    return text + (nl if original.endswith("\n") or original.endswith("\r") else ""), idx


def count_live(rs_dir):
    live, _retired = collect_ids(rs_dir)
    return len(live)


def cond_axis_dirs(rs_dir):
    """`_cond/` 下现存的轴目录名（轴只能由人工建目录新增，脚本不建轴）。"""
    base = os.path.join(rs_dir, "_cond")
    if not os.path.isdir(base):
        return []
    return sorted(d for d in os.listdir(base)
                  if os.path.isdir(os.path.join(base, d)) and not d.startswith("."))


def collect_cond_ids(rs_dir):
    """`_cond/**` 现有条目 id 集合（撞名校验用，与 L* 分开统计）。"""
    ids = set()
    for f in ruleset_cond_files(rs_dir):
        for it in (ruleset_read_doc(f).get("items") or []):
            if isinstance(it, dict) and it.get("id"):
                ids.add(str(it["id"]).strip())
    return ids


def dump_cond_item(item, layer_text):
    """条件条 → yaml 块：保留条目自己的 layer（_cond 文件层是「条件」，归包靠条目自带 layer）。"""
    d = {"id": item["id"]}
    if layer_text:
        d["layer"] = layer_text
    for k in APPLY_KEEP:
        if k == "id":
            continue
        if k in item and item[k] is not None and item[k] != "":
            d[k] = item[k]
    return yaml.safe_dump([d], allow_unicode=True, sort_keys=False,
                          width=100, default_flow_style=False)


def append_cond_block(original, block):
    """把 block 追加到 `_cond/<轴>/<值>.yaml` 的 items 末尾（沿用原换行）。

    `items: []` 是行内空序列，后面接 `- id:` 会变成非法 yaml（flow 后接块序列）——
    先把 `items: []` 改成 `items:`，再在文件末尾追加条目块。
    """
    nl = "\r\n" if "\r\n" in original else "\n"
    lines = original.splitlines()
    for i, ln in enumerate(lines):
        if re.fullmatch(r"\s*items:\s*\[\]\s*", ln):
            lines[i] = re.sub(r"\[\]\s*$", "", ln).rstrip()
            break
    blk = block.replace("\r\n", "\n").splitlines()
    return nl.join(lines + blk) + nl


VERDICT_ACCEPT = "收"


def keyed_table(lines, columns, path, strict):
    tables = parse_tables(lines)
    if not strict:
        return find_table(tables, columns)
    matches = [t for t in tables if set(columns) <= set(t["header"])]
    if len(matches) != 1:
        raise ValueError("%s 必须有且只有一张 %s 表" % (rel(path), "/".join(columns)))
    t = matches[0]
    if len(set(t["header"])) != len(t["header"]):
        raise ValueError("%s 表头有重列" % rel(path))
    seen = set()
    for ln, cells in t["rows"]:
        if len(cells) != len(t["header"]):
            raise ValueError("%s:%d 行列数不符" % (rel(path), ln))
        ident = cells[col(t, columns[0])].strip("`").strip()
        if not ident or ident == columns[0] or ident in seen:
            raise ValueError("%s:%d 缺失或重复 %s：%s" % (rel(path), ln, columns[0], ident))
        seen.add(ident)
    return t


def load_verdict(path, *, strict=False):
    """解析 t04 复核表（`| # | id | … | 结论 | 理由 |`）→ ({id: {verdict, accept, reason}}, [id 顺序])。

    只认「结论」列：值恰为 `收` 才算收，其余（`不收`／空）一律不收。
    找不到含「id」「结论」的表 → 参数错 exit 2（表格式不符，不能默默当 0 条收）。
    """
    if not os.path.isfile(path):
        die_bad_arg("复核表不存在：%s" % path)
    lines = read_lines(path)
    t = keyed_table(lines, ["id", "结论"], path, strict)
    if not t:
        die_bad_arg("%s 里找不到含「id」「结论」的表（t04 复核表格式）" % rel(path))
    assert t is not None
    ci, cv, cr = col(t, "id"), col(t, "结论"), col(t, "理由")
    out_map, order = {}, []
    for _ln, cells in t["rows"]:
        if len(cells) <= max(ci, cv):
            continue
        ident = cells[ci].strip().strip("`").strip()
        if not ident or ident == "id":
            continue
        verdict = cells[cv].strip() if cv < len(cells) else ""
        reason = cells[cr].strip() if 0 <= cr < len(cells) else ""
        if ident not in out_map:
            order.append(ident)
        out_map[ident] = {"verdict": verdict, "accept": verdict == VERDICT_ACCEPT,
                          "reason": reason}
        if strict:
            out_map[ident].update(fields=dict(zip(t["header"], cells)), origin="%s:%d" % (rel(path), _ln))
    if not out_map:
        die_bad_arg("%s 的复核表没有数据行" % rel(path))

    # 页脚汇总校验（不阻断）：文件里若写 `收 X ／ 不收 Y`，与表格行数比对，不符打印提示、以表格为准
    n_acc = sum(1 for v in out_map.values() if v["accept"])
    n_rej = sum(1 for v in out_map.values() if v["verdict"] == "不收")
    for ln in lines:
        fm = re.search(r"收\s*(\d+)\s*[／/]\s*不收\s*(\d+)", ln)
        if not fm:
            continue
        fx, fy = int(fm.group(1)), int(fm.group(2))
        if (fx, fy) != (n_acc, n_rej):
            print("【页脚不符】页脚 %d/%d，表格 %d/%d；以表格为准" % (fx, fy, n_acc, n_rej))
        break
    return out_map, order


def valid_tag_path(place):
    parts = place.split("/")
    return len(parts) == 2 and all(re.fullmatch(r"[^\s/\\.:<>|?*\"\x00-\x1f]+", p) for p in parts)


def load_tag_plan(path, *, strict=False):
    """读 t05 产物表（`| # | id | 来源技能 | 落位 | tag_reason | reason |`）→ {id: {tag, tag_reason}}。

    落位 = `always` → tag ''（进 L*）；其余按 `轴/值` 取。每条必须有一个落位，
    表缺 `id`/`落位` 列或无数据行 → 参数错 exit 2。apply 只认这份落位，不读条目自带 tag。
    """
    if not os.path.isfile(path):
        die_bad_arg("t05 产物不存在：%s（apply --tag-plan 需要它）" % path)
    lines = read_lines(path)
    t = keyed_table(lines, ["id", "落位"], path, strict)
    if not t:
        die_bad_arg("%s 里找不到含「id」「落位」的表（t05 产物格式）" % rel(path))
    assert t is not None
    ci, cp, cr = col(t, "id"), col(t, "落位"), col(t, "tag_reason")
    cre = col(t, "reason")
    plan, order = {}, []
    for _ln, cells in t["rows"]:
        if len(cells) <= max(ci, cp):
            continue
        ident = cells[ci].strip().strip("`").strip()
        if not ident or ident == "id":
            continue
        place = cells[cp].strip().strip("`").strip()
        if strict and not (place == "always" or valid_tag_path(place)):
            raise ValueError("t05 未明确落位：%s (%s:%d)" % (ident, rel(path), _ln))
        reason = cells[cr].strip() if 0 <= cr < len(cells) else ""
        full = cells[cre].strip() if 0 <= cre < len(cells) else ""
        if reason in ("—", "-", "— ", "无", "（空）", "空"):
            reason = ""                # 表里的占位符不是 reason
        if full in ("—", "-", "— ", "无", "（空）", "空"):
            full = ""
        tag = "" if place.lower() in ("always", "", "—", "-", "（空）", "无") else place
        if ident not in plan:
            order.append(ident)
        # `reason` 是 t05 表的整列说明（always 条常写在这里）；tag_reason 只对新建值必填。
        plan[ident] = {"tag": tag, "tag_reason": reason, "reason": full}
    if not plan:
        die_bad_arg("%s 的 t05 表没有数据行" % rel(path))
    return plan


# ── ask 数字源校验（t02 落盘前 / t04plan 入口，零成本机械闸）──────────────
# 背景（2026-12-08 camera 10 条实测）：收窄时把原文行里没有的数字写进 ask
# （146–160、第 30 行、15s/30s），apply 的「原文证据缺 ask 数值」要到 t04 之后才拦，
# 白烧 t03+t04。这里在更早的入口按 source 引用的**真实原文行**逐字核对数字 token。
# 口径：
#   · 只核「可落到原文承诺」的数量：裸数字、数字区间、秒数、`第 N 行`。
#   · 区间必须整段命中（`146–160` 不能靠 `146` 命中）。
#   · 量纲数字（85-100mm、45°、3m）与字母编号（F2.8、AU25）、【镜头2】不当数量承诺。
#   · fail_hint 的「把 X 改成 Y」示例常自带示意数字；默认只核它复述了 ask 数量的部分
#     （strict 模式才逐 token 核 fail_hint，用于新稿落盘）。存量 38 条实测：strict 会误伤
#     10 条合法条款（seg_max_30s 的「38s/19s」等），故 t04plan 用 restate、t02 落盘用 strict。
_NUM_DASHES = ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2015",
               "\u2212", "\uff0d", "\u301c", "\uff5e")
_NUM_TOKEN_RE = re.compile(r"第\d+行|\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?(?:s|秒)?")
_NUM_UNIT_RE = re.compile(r"^(?:mm|cm|km|ms|fps|°|度|m(?![a-zA-Z0-9]))")
_NUM_IDENT_BRACKETS_RE = re.compile(r"【[^】]*】|〔[^〕]*〕")


def _num_norm(text):
    """全角/半角、各种破折号、空白归一——只用于比对，不改原文。"""
    s = unicodedata.normalize("NFKC", text or "")
    for d in _NUM_DASHES:
        s = s.replace(d, "-")
    return re.sub(r"\s+", "", s)


def number_tokens(text):
    """抽数字 token → [归一后的 token]；量纲/字母编号/【…】里的编号不算。"""
    raw = _NUM_IDENT_BRACKETS_RE.sub("", _num_norm(text))
    toks = []
    for m in _NUM_TOKEN_RE.finditer(raw):
        pre = raw[m.start() - 1] if m.start() > 0 else ""
        post = raw[m.end()] if m.end() < len(raw) else ""
        if re.fullmatch(r"[A-Za-z]", pre):
            continue                    # F2.8 / AU25 / h264
        if re.search(r"[A-Za-z]-\s*$", raw[max(0, m.start() - 3):m.start()]):
            continue                    # C-1 / A-2 / L-3：字母连字号后的数字是代号，不是数值要求
        if _NUM_UNIT_RE.match(post):
            continue                    # 85-100mm / 45° / 3m
        toks.append(m.group(0))
    return toks


def _number_source_spans(item):
    """该条 source 引到的真实原文行 → [(path, lo, hi, raw)]（与 t04_sources 同口径）。"""
    cs = check_sources_mod()
    spans = []
    for cite in scan_source(str(item.get("source") or ""))[0]:
        if not cite["file"]:
            continue
        lines = cs.file_lines(cite["file"])
        for lo, hi in cs.parse_spans(cite["lines"]):
            if 1 <= lo <= hi <= len(lines):
                spans.append((cite["path"], lo, hi, "\n".join(lines[lo - 1:hi])))
    return spans


def _num_hit(tok, raw):
    """token 在归一文本里按数字边界命中（`15` 不能命中 `115`，`146-160` 不能拆开命中）。"""
    return bool(re.search(r"(?<![\d.])" + re.escape(tok) + r"(?![\d.])", raw))


def ask_number_violations(items, *, fail_hint_mode="restate"):
    """逐条核 ask/fail_hint 的数字是否逐字出现在 source 行 → [{id,field,token,source}]。

    fail_hint_mode：
      restate —— 只核 fail_hint 里复述 ask 数量的 token（存量复检口径）；
      strict  —— fail_hint 全部 token 都核（新稿落盘口径）。
    """
    hits = []
    for ident, it in items.items():
        if not isinstance(it, dict):
            continue
        spans = _number_source_spans(it)
        raw = _num_norm(" ".join(s[3] for s in spans))
        where = "、".join("%s:%d-%d" % (p, lo, hi) if hi != lo else "%s:%d" % (p, lo)
                         for p, lo, hi, _raw in spans) or "（source 无法定位原文行）"
        ask_tokens = set(number_tokens(it.get("ask")))
        for field in ("ask", "fail_hint"):
            for tok in number_tokens(it.get(field)):
                if _num_hit(tok, raw):
                    continue
                core = re.match(r"[\d.\-]+", tok)
                if core and _num_hit(core.group(0), raw):
                    continue            # 3.5-8s 的数值部分命中（单位不参与比对）
                if field == "fail_hint":
                    if fail_hint_mode != "strict" and tok not in ask_tokens:
                        continue        # 改法示例里的示意数字不是出处承诺
                hits.append({"id": ident, "field": field, "token": tok, "source": where})
    return hits


def print_number_violations(hits, title):
    print("【%s】%d 处数字在所引 source 行里找不到：" % (title, len(hits)))
    for h in hits:
        print("  %s · %s · 缺「%s」 · source %s"
              % (h["id"], h["field"], h["token"], h["source"]))


def yaml_items_from_text(text):
    """AI 答案里若是条款 yaml 片段 → 条目列表；否则 []（复用 load_fragment 的剥围栏/截断口径）。"""
    try:
        body, _notes = unwrap_fragment(text or "")
    except Exception:
        return []
    chunks = body if isinstance(body, list) else [body]
    docs = []
    for chunk in chunks:
        try:
            docs.append(yaml.safe_load(chunk))
            continue
        except Exception:
            m = re.search(r"^#{2,4}[ \t]+\S.*$", chunk, re.M)
            if not m or m.start() == 0:
                return []
            try:
                docs.append(yaml.safe_load(chunk[:m.start()]))
            except Exception:
                return []
    items = []
    for doc in docs:
        if isinstance(doc, dict) and isinstance(doc.get("items"), list):
            items.extend(doc["items"])
        elif isinstance(doc, list):
            items.extend(doc)
    return [it for it in items if isinstance(it, dict) and it.get("id")
            and (it.get("ask") or it.get("fail_hint"))]


# ── t04 需求单内联 t05 落位 ────────────────────────────────────────────────
# 背景（2026-12-08 camera 10 条实测）：t04 看不到 t05 落位，按内容判「标签」而 t05 给
# always，apply 以「落位不符」拒写。t04 必须看见 t05 的落位与理由；支持不了就显式写
# 「与 t05 落位不符：…」，不得默默改成另一个落位。t05 门槛与 apply 校验一律不动。
def t05_inline_text(plan, ident):
    """→ `always（理由：…）` 或 `轴/值（理由：…）`。"""
    d = plan[ident]
    place = d.get("tag") or "always"
    why = " ".join((d.get("tag_reason") or d.get("reason") or "").split())
    if len(why) > 80:
        why = why[:80] + "…"
    return "%s（理由：%s）" % (place, why or "t05 原表未写")


def resolve_t05_for_t04(clause_path, explicit=None):
    """t04plan 取 t05 落位产物：--tag-plan 优先，否则按命名在同目录找（逐级放宽）。"""
    if explicit:
        return explicit if os.path.isfile(explicit) else None
    d = os.path.dirname(os.path.abspath(clause_path))
    base = os.path.basename(clause_path)
    prefix = base.split("_02")[0] if "_02" in base else ""
    groups = []
    if prefix:
        groups.append(["%s_05_*.md" % prefix, "%s_t05*.md" % prefix])
    groups += [["*05*标签*.md"], ["*.md"]]

    def rank(p):
        b = os.path.basename(p)
        if "需求单" in b:
            return 9
        if "结果" in b:
            return 0
        if "落位" in b:
            return 1
        return 2
    for pats in groups:
        cands, seen = [], set()
        for pat in pats:
            for p in sorted(glob.glob(os.path.join(d, pat))):
                if p not in seen:
                    seen.add(p)
                    cands.append(p)
        usable = [p for p in cands if _looks_like_t05(p)]
        if not usable:
            continue
        usable.sort(key=lambda p: (rank(p), p))
        if len(usable) > 1 and rank(usable[0]) == rank(usable[1]):
            return None                 # 同档多份说明分不清，交给 --tag-plan 点名
        return usable[0]
    return None


# 新建标签的 tag_reason 门槛：必填、≥8 字、不得只写「都不合适」这类空话。
# 8 字与示例「这是水墨写意那一套」（9 字）对齐：写清「这是哪一套」即够，不凑字数。
TAG_REASON_MIN = 8
TAG_REASON_LAZY = ("都不合适", "都不适合", "不适合", "不合适", "没有合适",
                   "无合适", "都不行", "没有标签", "其他")


def check_tag_reason(reason):
    """→ (是否合格, 说明)。新建值必须有实质理由：写明「这是哪一套」。"""
    s = (reason or "").strip()
    if not s:
        return False, "新建标签必须给 tag_reason：要写明这是哪一套（不能留空）"
    core = re.sub(r"[\s。，、；;,.!！?？:：\"'“”‘’（）()]", "", s)
    if any(w in core for w in TAG_REASON_LAZY) and len(core) <= 12:
        return False, "tag_reason 是空话（命中「%s」）：要写明这是哪一套" \
            % "、".join(w for w in TAG_REASON_LAZY if w in core)
    if len(s) < TAG_REASON_MIN:
        return False, "tag_reason 太短（%d 字，须 ≥%d 字）：要写明这是哪一套（现：%s）" \
            % (len(s), TAG_REASON_MIN, s)
    return True, ""


def load_tag_verify(path, *, strict=False):
    """解析 t06 复核表（`| # | 轴/值 | 判定 | 理由 |`）→ ({轴/值: {verdict, reject, reason}}, [顺序])。

    只认 `驳回` 为驳回；`通过` 及空值不拦。缺 `轴/值`/`判定` 列或无数据行 → 参数错 exit 2。
    """
    if not os.path.isfile(path):
        die_bad_arg("t06 复核产物不存在：%s（apply --tag-verify 需要它）" % path)
    lines = read_lines(path)
    t = keyed_table(lines, ["轴/值", "判定"], path, strict)
    if not t:
        die_bad_arg("%s 里找不到含「轴/值」「判定」的表（t06 产物格式）" % rel(path))
    assert t is not None
    ct, cv, cr = col(t, "轴/值"), col(t, "判定"), col(t, "理由")
    out_map, order = {}, []
    for _ln, cells in t["rows"]:
        if len(cells) <= max(ct, cv):
            continue
        tag = cells[ct].strip().strip("`").strip()
        if not tag or tag in ("轴/值",):
            continue
        verdict = cells[cv].strip().strip("`").strip()
        reason = cells[cr].strip() if 0 <= cr < len(cells) else ""
        if tag not in out_map:
            order.append(tag)
        out_map[tag] = {"verdict": verdict, "reject": verdict == "驳回",
                        "reason": reason}
    if not out_map:
        die_bad_arg("%s 的 t06 表没有数据行" % rel(path))
    return out_map, order


def _tagplan_ruleset(a):
    """tagplan 扫 `_cond/` 用的规则集：--ruleset 优先，否则默认集。"""
    if getattr(a, "ruleset", None):
        return resolve_ruleset_dir(a.ruleset)
    try:
        return ruleset_default_set()
    except RulesetError as e:
        die_bad_arg(str(e))


def _tag_table(rs_dir):
    """现扫 `_cond/` → (markdown 表, rows)。列：编号/轴/值/现有条数/条件。"""
    rows = ruleset_tag_index(rs_dir)
    tbl = ["| 编号 | 轴 | 值 | 现有条数 | 条件 |", "|---|---|---|---|---|"]
    for r in rows:
        tbl.append("| %d | %s | %s | %d | %s |"
                   % (r["n"], r["axis"], r["unit"], r["count"], r["cond"] or "—"))
    return "\n".join(tbl), rows


def _source_affinity_text(rs_dir):
    p = os.path.join(rs_dir, "_cond", "_来源归属.yaml")
    if not os.path.isfile(p):
        return "（未找到 `_cond/_来源归属.yaml`：本次无来源默认，全部按内容判）"
    return "```yaml\n%s\n```" % read_text(p).strip()


def _load_clauses_for_tagplan(path):
    """读条款 yaml → (条目列表, 备注)；格式错 / 不存在统一 exit 2（tagplan 的口径）。"""
    if not os.path.isfile(path):
        die_bad_arg("条款 yaml 不存在：%s" % path)
    buf = io.StringIO()
    frag, note = [], ""
    try:
        with contextlib.redirect_stdout(buf):
            frag, note = load_fragment(path)
    except SystemExit:
        msg = buf.getvalue().strip()
        die_bad_arg("条款 yaml 解析失败：%s%s" % (rel(path), ("（%s）" % msg) if msg else ""))
    return [it for it in frag if isinstance(it, dict)], note


# ── AI 页脚清洗（t05/t04 内联条款时用）────────────────────────────────────────
# 实测（2026-12-07 端到端）：t02 条款 yaml 尾部的 AI 自述（`【下一步】…yaml 片段交 apply`）
# 被原样抄进需求单，模型照着「写一个片段交 apply」而不是判表，形态闸 exit 11 两次。
# 内联前一律剥掉：`【下一步】` 起整段 ＋ 尾部含「yaml 片段／交 apply」的行 ＋ HTML 注释行。
AI_FOOTER_START = "【下一步】"
AI_FOOTER_HINTS = ("yaml 片段", "交 apply")
HTML_COMMENT_ONE = re.compile(r"^\s*<!--.*?-->\s*$")
HTML_COMMENT_OPEN = re.compile(r"^\s*<!--")


def strip_ai_footer(text):
    """剥掉 AI 页脚 → (清洗后文本, 剥掉的行数)。

    三条一起做：① 行首 `【下一步】` 起直到末尾整段；② 尾部含「yaml 片段」「交 apply」
    的行（连带其后的空行）；③ `<!-- … -->` 注释行（含多行注释块）。
    尾部的纯空行只删不计（不是页脚）。
    """
    lines = (text or "").splitlines()
    kept, removed, cut, in_comment = [], 0, False, False
    for ln in lines:
        s = ln.strip()
        if in_comment:
            removed += 1
            if "-->" in s:
                in_comment = False
            continue
        if HTML_COMMENT_ONE.match(ln):
            removed += 1
            continue
        if HTML_COMMENT_OPEN.match(ln):
            removed += 1
            if "-->" not in s:
                in_comment = True
            continue
        if cut or s.startswith(AI_FOOTER_START):
            cut = True
            removed += 1
            continue
        kept.append(ln)
    while kept and not kept[-1].strip():
        kept.pop()
    while kept and any(h in kept[-1] for h in AI_FOOTER_HINTS):
        removed += 1
        kept.pop()
        while kept and not kept[-1].strip():
            kept.pop()
    return "\n".join(kept), removed


def _looks_like_t05(path):
    """位置参数是不是 t05 产物（含 id/落位 表）——verify 模式用它自动认输入。"""
    if not os.path.isfile(path):
        return False
    return find_table(parse_tables(read_lines(path)), ["id", "落位"]) is not None


def _new_tag_block(decisions, by_id, rs_dir):
    """从 t05 落位里挑出「新建值」（值文件不存在）→ (顺序, tag→reason, tag→[(id, item)])。"""
    order, reasons, members = [], {}, {}
    for ident, d in decisions.items():
        tag = d["tag"]
        if not tag or "/" not in tag:
            continue
        axis, value = [p.strip() for p in tag.split("/", 1)]
        if not axis or not value:
            continue
        if os.path.isfile(os.path.join(rs_dir, "_cond", axis, value + ".yaml")):
            continue
        if tag not in reasons:
            order.append(tag)
            reasons[tag] = d["tag_reason"]
        members.setdefault(tag, []).append((ident, by_id.get(ident)))
    return order, reasons, members


def _render_new_tag_inputs(order, reasons, members):
    if not order:
        return "（本批没有新建标签）"
    blocks = []
    for tag in order:
        axis, value = [p.strip() for p in tag.split("/", 1)]
        lines = ["### `%s`（条件 %s）" % (tag, value),
                 "- tag_reason：%s" % (reasons.get(tag) or "—"), ""]
        for ident, it in members.get(tag, []):
            if not it:
                lines.append("- **`%s`**｜（条款 yaml 里找不到该 id）" % ident)
                continue
            lines.append("- **`%s`**｜%s" % (ident, (it.get("name") or "").strip()))
            lines.append("  - ask：%s" % (it.get("ask") or "").strip().replace("\n", " "))
            lines.append("  - source：%s" % (it.get("source") or "").strip().replace("\n", " "))
            lines.append("  - fail_hint：%s" % (it.get("fail_hint") or "").strip().replace("\n", " "))
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _same_axis_table(rs_dir, order):
    axes = []
    for tag in order:
        axis = tag.split("/", 1)[0].strip()
        if axis and axis not in axes:
            axes.append(axis)
    rows = ruleset_tag_index(rs_dir)
    tbl = ["| 轴 | 现有值 | 条数 | 条件 |", "|---|---|---|---|"]
    for r in rows:
        if r["axis"] in axes:
            tbl.append("| %s | %s | %d | %s |"
                       % (r["axis"], r["unit"], r["count"], r["cond"] or "—"))
    if len(tbl) == 2:
        return "（同轴暂无现有标签）"
    return "\n".join(tbl)


def cmd_tagplan(a):
    """t05 需求单（整批条款 → 落位）／t06 复核需求单（只含新建标签及其条款）。"""
    rs_dir = _tagplan_ruleset(a)
    pos_is_t05 = _looks_like_t05(a.clause_yaml)

    if getattr(a, "verify_out", None):
        if pos_is_t05:
            decisions_path, clauses_path = a.clause_yaml, a.clauses
        else:
            decisions_path, clauses_path = a.tag_plan, a.clause_yaml
        if not decisions_path:
            die_bad_arg("--verify-out 需要 t05 产物：给 --tag-plan <t05产物 md>，"
                        "或把 t05 产物作为位置参数并加 --clauses")
        if not clauses_path:
            die_bad_arg("--verify-out 需要条款 yaml 取条款全文：位置参数给条款 yaml，"
                        "或用 --clauses <条款yaml>")
        decisions = load_tag_plan(decisions_path)
        clauses, _note = _load_clauses_for_tagplan(clauses_path)
        if not clauses:
            die_bad_arg("条款 yaml 为空：%s（无法给 t06 内联条款全文）" % rel(clauses_path))
        by_id = {}
        for it in clauses:
            ident = str(it.get("id") or "").strip()
            if ident:
                by_id[ident] = it
        order, reasons, members = _new_tag_block(decisions, by_id, rs_dir)
        if not order:
            die_bad_arg("本批没有新建标签（t05 落位全是现有值或 always），无需 t06 复核")
        text = render("t06_标签落位复核.md", {
            "新建数": str(len(order)),
            "新建标签与条款": _render_new_tag_inputs(order, reasons, members),
            "同轴标签表": _same_axis_table(rs_dir, order),
        })
        size = write_text(a.verify_out, text)
        out("t06 需求单：%s" % rel(os.path.abspath(a.verify_out)))
        out("规则集：%s" % rel(rs_dir))
        out("新建标签 %d 个：%s" % (len(order), "、".join(order)))
        out("t05 产物：%s ／ 条款 yaml：%s"
            % (rel(os.path.abspath(decisions_path)), rel(os.path.abspath(clauses_path))))
        out("已写：%s（%d 字节）" % (rel(os.path.abspath(a.verify_out)), size))
        return 0

    if pos_is_t05:
        die_bad_arg("tagplan 的 t05 模式要的是条款 yaml，不是 t05 产物；要出 t06 请加 --verify-out")
    if not getattr(a, "out", None):
        die_bad_arg("tagplan 需要 --out <需求单.md>（t05 需求单输出路径），或用 --verify-out 出 t06")
    clauses, _note = _load_clauses_for_tagplan(a.clause_yaml)
    if not clauses:
        die_bad_arg("条款 yaml 为空：%s（没有可判的条款）" % rel(a.clause_yaml))
    tag_tbl, tag_rows = _tag_table(rs_dir)
    clause_text, n_strip = strip_ai_footer(read_text(a.clause_yaml).strip())
    if n_strip:
        out("[清洗] 已剥掉 AI 页脚 %d 行" % n_strip)
    text = render("t05_标签判定.md", {
        "条数": str(len(clauses)),
        "条款yaml": "```yaml\n%s\n```" % clause_text,
        "标签表": tag_tbl,
        "来源归属": _source_affinity_text(rs_dir),
    })
    size = write_text(a.out, text)
    out("规则集：%s" % rel(rs_dir))
    out("条款：%d 条（%s）" % (len(clauses), rel(os.path.abspath(a.clause_yaml))))
    out("现扫标签：%d 个（%d 个轴）" % (len(tag_rows), len(set(r["axis"] for r in tag_rows))))
    out("已写：%s（%d 字节）" % (rel(os.path.abspath(a.out)), size))
    return 0


# ── t04plan：复核需求单，自动分批 ──────────────────────────────────────────────
# 实测（2026-12-07）：37 条单份 44k 字符（含 201 条现有判据）→ `ai` 300 s 超时。
# 分批口径：每份 ≤ T04_BATCH_MAX 条 且 条款块 ≤ T04_CHAR_MAX 字符。字符只算「本批条款」
# 这一块——现有判据清单（201 条 id/name/ask，约 35k）是每份共用的比对底，不算进本批预算。
T04_BATCH_MAX = 20
T04_CHAR_MAX = 35000
T04_KEYS = ("id", "scope", "name", "layer", "source", "ask", "fail_hint")


def text_sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def clause_index(items):
    result = {}
    for it in items:
        ident = it.get("id") if isinstance(it, dict) else None
        if not isinstance(ident, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", ident) or ident in result:
            raise ValueError("条款缺 ID、格式错或重复：%r" % ident)
        result[ident] = it
    return result


def t04_sources(item):
    """只给可定位的真实原文，按出处区间保留原行；不把抽取模型的 source 自述当凭证。"""
    cs = check_sources_mod()
    found = []
    for cite in scan_source(str(item.get("source") or ""))[0]:
        if not cite["file"]:
            continue
        lines = cs.file_lines(cite["file"])
        for lo, hi in cs.parse_spans(cite["lines"]):
            if 1 <= lo <= hi <= len(lines):
                found.append((cite["path"], lo, hi, "\n".join(lines[lo - 1:hi])))
    return found


def t04_fingerprints(items, existing_text):
    sources = {i: t04_sources(it) for i, it in items.items()}
    # 整篇与比对底变动即失效，补判则仍复用同一份原 t02 清单与库。
    scope_sha = text_sha(json.dumps([items, sources, existing_text], ensure_ascii=False, sort_keys=True))
    return {i: text_sha(scope_sha + ":" + i) for i in items}, sources


def _t04_item_text(it):
    """一条条款 → 需求单里的 yaml 文本（`- ` 开头，多行字段用 `|` 块）。"""
    parts = []
    for k in (*T04_KEYS, "_review_key"):
        v = it.get(k)
        if v is None or v == "":
            continue
        v = str(v).replace("\r", "").rstrip("\n")
        if "\n" in v or k in ("ask", "fail_hint"):
            parts.append("%s: |\n    %s" % (k, v.replace("\n", "\n    ")))
        else:
            parts.append("%s: %s" % (k, v))
    if it.get("_t05"):
        parts.append("# t05 落位：%s" % it["_t05"])
    return "- " + "\n  ".join(parts)


def _t04_batches(items):
    """按「≤T04_BATCH_MAX 条 且 条款块 ≤T04_CHAR_MAX 字符」贪心切批 → [(块文本, 条数, 字符数)]。

    单条本身就超字符上限时独自成一份（并打印警告），不把一条劈开。
    """
    batches, cur, cur_chars = [], [], 0
    for it in items:
        blk = _t04_item_text(it)
        n = len(blk) + 2                       # `\n\n` 分隔
        if cur and (len(cur) >= T04_BATCH_MAX or cur_chars + n > T04_CHAR_MAX):
            batches.append(cur)
            cur, cur_chars = [], 0
        if not cur and n - 2 > T04_CHAR_MAX:
            print("【警告】单条 %s 一条就 %d 字符，超过单份上限 %d，仍独自成一份"
                  % (it.get("id") or "?", n - 2, T04_CHAR_MAX))
        cur.append(blk)
        cur_chars += n
    if cur:
        batches.append(cur)
    return [("\n\n".join(b), len(b), sum(len(x) + 2 for x in b) - 2) for b in batches]


def _existing_rules_text(rs_dir):
    """现有判据清单（id/name/ask，主库＋条件全量）→ (文本, 条数)。

    同判法比对要看到全部现有条（含 `_cond/` 条件条），故 tags='all'。
    """
    try:
        live, _meta = load_ruleset_items(rs_dir, tags="all")
    except Exception as e:
        die_bad_arg("读现有判据失败（%s）：%s" % (rel(rs_dir), e))
        return "", 0
    lines = []
    for it in live:
        f = str(it.get("file", "")).replace("\\", "/")
        loc = "主库" if "/_cond/" not in "/" + f else "条件 " + f.split("/_cond/")[-1]
        lines.append("- id: `%s`（%s）" % (it["id"], loc))
        if it.get("name"):
            lines.append("  - name：%s" % str(it["name"]).strip())
        if it.get("ask"):
            lines.append("  - ask：%s" % " ".join(str(it["ask"]).split()))
    return "\n".join(lines), len(live)


def cmd_t04plan(a):
    """t04 复核需求单（逐条判可判性/防废性/改法可执行/同判法），按条数与字符自动分批。"""
    rs_dir = _tagplan_ruleset(a)
    clauses, _note = _load_clauses_for_tagplan(a.clause_yaml)
    if not clauses:
        die_bad_arg("条款 yaml 为空：%s（没有可复核的条款）" % rel(a.clause_yaml))
    if not getattr(a, "out", None):
        die_bad_arg("t04plan 需要 --out <前缀>（输出 <前缀>_01.md、_02.md…）")
    existing_text, n_existing = _existing_rules_text(rs_dir)
    try:
        items = clause_index(clauses)
        fingerprints, sources = t04_fingerprints(items, existing_text)
        selected = a.only or list(items)
        if len(set(selected)) != len(selected) or set(selected) - items.keys():
            raise ValueError("t04plan --only 含重复或意外 ID")
    except ValueError as exc:
        die_bad_arg(str(exc))
        return 2
    t05_path = resolve_t05_for_t04(a.clause_yaml, getattr(a, "tag_plan", None))
    if not t05_path:
        if getattr(a, "tag_plan", None):
            die_bad_arg("t05 产物不存在或不是 id/落位 表：%s" % a.tag_plan)
        else:
            die_bad_arg("t04plan 找不到 t05 落位产物（t05 未跑或文件名不在同目录）；"
                        "用 --tag-plan <t05产物.md> 指定。缺落位不许静默按 always 判。")
        return 2
    try:
        t05_plan = load_tag_plan(t05_path, strict=True)
    except ValueError as exc:
        die_bad_arg(str(exc))
        return 2
    missing = [i for i in selected if i not in t05_plan]
    if missing:
        die_bad_arg("t05 产物缺这些 ID 的落位：%s（%s）"
                    % ("、".join(missing), rel(os.path.abspath(t05_path))))
        return 2
    hits = ask_number_violations({i: items[i] for i in selected}, fail_hint_mode="restate")
    if hits:
        print_number_violations(hits, "t02 数字源校验未过")
        print("  未生成 t04 需求单；把 ask/fail_hint 里的数字改成 source 行原文里有的，"
              "或改引真正含该数字的行。")
        return 2
    clauses = [{**items[i], "_review_key": fingerprints[i],
                "_t05": t05_inline_text(t05_plan, i)} for i in selected]
    batches = _t04_batches(clauses)

    prefix = a.out[:-3] if a.out.lower().endswith(".md") else a.out
    written = []
    offset = 0
    for i, (block, n, chars) in enumerate(batches, 1):
        ids = selected[offset:offset + n]
        offset += n
        source_lines = ["- `%s` · %s:%d-%d\n%s" % (ident, path, lo, hi, raw)
                        for ident in ids for path, lo, hi, raw in sources[ident]]
        text = render("t04_条款复核.md", {
            "条数": str(n),
            "条款yaml": "```yaml\n%s\n```" % block,
            "现有条数": str(n_existing),
            "现有判据": existing_text,
            "出处原文": "\n\n".join(source_lines) or "（无可定位原文，本份不得判收）",
        })
        text = text.replace("<逐行列出 id>", "（本轮无 replace 名单）")
        # 每份开头标注本批口径，模型一眼知道自己在第几批、判多少条
        text = "（本批 %d 条 / 总 %d 条）\n\n%s" % (n, len(clauses), text)
        path = "%s_%02d.md" % (prefix, i)
        write_text(path, text)
        written.append((path, n, chars, len(text)))

    out("规则集：%s" % rel(rs_dir))
    out("条款：%d 条（%s）" % (len(clauses), rel(os.path.abspath(a.clause_yaml))))
    out("现有判据：%d 条（含条件，比对底每份共用，不计入本批字符上限）" % n_existing)
    out("t05 落位：%s（已内联到每条候选；缺行即拒，不按 always 猜）" % rel(os.path.abspath(t05_path)))
    out("共 %d 条 → 分 %d 份（每份 %s）"
        % (len(clauses), len(batches),
           "、".join("%d 条/%d 字符" % (n, c) for _p, n, c, _s in written)))
    for path, n, chars, total_chars in written:
        out("已写：%s（本批 %d 条 · 条款 %d 字符 · 全文 %d 字符，其中现有判据共用 %d）"
            % (rel(os.path.abspath(path)), n, chars, total_chars,
               len(existing_text)))
    return 0


def apply_write_gate(frag, live_ids):
    """apply 写前自检：对本次将写入的每一条跑门槛 1/3/4/5 + 目标集重复 id。

    复用 lint 的同一套判据（scan_source / gate1 / gate3 / gate4 / gate5），不另写一份。
    只看本次批次——集里的历史欠账不在此列（那是 §9.5 的「历史欠账不阻写入」）。
    → [(id, 标签, 原因)]；空列表＝全过。
    """
    fails = []
    live = set(live_ids or [])
    for n, it in enumerate(frag, 1):
        if not isinstance(it, dict):
            continue
        ident = str(it.get("id") or "").strip() or "#%d" % n
        src = str(it.get("source") or "").strip()
        cites = scan_source(src)[0] if src else [dict(CITE_EMPTY)]
        g1, why1 = gate1(cites)
        g3, why3 = gate3(it)
        g4, why4, _k4 = gate4(it)
        g5, why5, _k5 = gate5(it)
        if not g1:
            fails.append((ident, "门槛1", why1 or "出处不过"))
        if g3 is False:
            fails.append((ident, "门槛3", why3 or "命中操作词"))
        if not g4:
            fails.append((ident, "门槛4", why4 or "layer/ask 不可判"))
        if not g5:
            fails.append((ident, "门槛5", why5 or "fail_hint 不过"))
        if ident in live:
            fails.append((ident, "重复", "id 已存在于目标集活条目，拒绝重复写入"))
    return fails


# ── META counts 自动刷新 ──────────────────────────────────────────────────────
# 实测（2026-12-07）：apply 写库成功，META 的 counts 仍是旧值（实算 161/40/201，META 写 129/40）。
META_PACK_LAYERS = (("A", ("L1", "L2")), ("B", ("L3", "L4", "L5")), ("C", ("L6", "L8")))
META_COUNTS_ORDER = ("A", "B", "C", "total", "cond", "all_total")


def ruleset_counts_now(rs_dir):
    """现算条数 → {A,B,C,total,cond,all_total}。
    主库＝`L*/` 活条（按条目自带 layer 归三包），条件＝`_cond/` 全部条目；
    all_total＝主库＋条件。不读 META、不读 packs——实算是唯一口径。
    """
    try:
        items, _meta = load_ruleset_items(rs_dir, tags=None)
    except Exception:
        items = []
    packs = {"A": 0, "B": 0, "C": 0}
    for it in items:
        m = re.match(r"^\s*(L\d)", str(it.get("layer") or ""))
        L = m.group(1) if m else ""
        for pk, layers in META_PACK_LAYERS:
            if L in layers:
                packs[pk] += 1
                break
    live = len(items)
    cond = len(collect_cond_ids(rs_dir))
    return {"A": packs["A"], "B": packs["B"], "C": packs["C"],
            "total": live, "cond": cond, "all_total": live + cond}


META_AUTO_NOTE_RE = re.compile(r"（自动刷新：[^）]*）")


def refresh_meta_counts(rs_dir, quiet=False):
    """把现算条数写回 `<集>/META.yaml` 的 counts 块，并在 status: 行注明。

    只动 counts 块里的六个数字与 status: 末尾那一个括注，其他字段与注释原样保留。
    实算 161/40 时 META 还写着 129/40 —— 上一次 apply 写库成功但 counts 没跟着走。
    失败只警告、不阻写入（META 是文档，挡写入就更糟）。→ 是否写成功
    """
    c = ruleset_counts_now(rs_dir)
    note = "（自动刷新：主库 %d ＋ 条件 %d = %d）" % (c["total"], c["cond"], c["all_total"])
    path = os.path.join(rs_dir, "META.yaml")
    try:
        if not os.path.isfile(path):
            print("【警告】META.yaml 不存在，跳过 counts 刷新：%s" % rel(path))
            return False
        raw = read_text_raw(path)
        nl = "\r\n" if "\r\n" in raw else "\n"
        lines = raw.splitlines()
        start = None
        for i, ln in enumerate(lines):
            if re.match(r"^counts:\s*$", ln):
                start = i
                break
        if start is None:
            block = ["counts:"] + ["  %s: %d" % (k, c[k]) for k in META_COUNTS_ORDER]
            at = 0
            for i, ln in enumerate(lines):
                if re.match(r"^status:", ln):
                    at = i + 1
                    break
            lines[at:at] = block
        else:
            end = start + 1
            while end < len(lines) and lines[end].startswith((" ", "\t")) and lines[end].strip():
                end += 1
            seen, block = set(), []
            for ln in lines[start + 1:end]:
                m = re.match(r"^(\s+)([A-Za-z_][\w]*):\s*(\S*)\s*$", ln)
                if m and m.group(2) in c:
                    seen.add(m.group(2))
                    block.append("%s%s: %d" % (m.group(1), m.group(2), c[m.group(2)]))
                else:
                    block.append(ln)          # 注释行 / 非 counts 字段原样留
            for k in META_COUNTS_ORDER:
                if k not in seen:
                    block.append("  %s: %d" % (k, c[k]))
            lines[start + 1:end] = block
        # status: 行末尾注明（已是块标量 `|` / `>` 时另起一行，不破坏 yaml）
        si = None
        for i, ln in enumerate(lines):
            if re.match(r"^status:", ln):
                si = i
                break
        if si is not None and not re.match(r"^status:\s*[|>]", lines[si]):
            ln = META_AUTO_NOTE_RE.sub("", lines[si]).rstrip()
            lines[si] = ln + note
        else:
            at = len(lines)
            for i, ln in enumerate(lines):
                if re.match(r"^counts:\s*$", ln):
                    at = i + 1
                    while at < len(lines) and lines[at].startswith((" ", "\t")) and lines[at].strip():
                        at += 1
                    break
            lines.insert(at, "counts_note: %s" % note)
        text = nl.join(lines) + (nl if raw.endswith(("\n", "\r")) else "")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    except Exception as e:
        print("【警告】META counts 刷新失败（不影响写入）：%s" % e)
        return False
    if not quiet:
        print("META counts 已刷新：主库 %d ＋ 条件 %d = %d（%s）"
              % (c["total"], c["cond"], c["all_total"], rel(path)))
    return True


T03_ROUND = re.compile(r"<!-- t03-round: ([0-9a-f]{32}) (\d+)/(\d+) -->\n")


CAMERA_ARCHIVE_SET = "rulesets/v0.2_promptwriting"
# 本轮核对时锁定的原件磁盘摘要，不冒称当时的服务端签章，不回填旧答指纹。
CAMERA_ARCHIVE_SHA = "ca3416cd344fa92aacbd5579232eaadf8e66977c3d7cd35440ddcbe8437946cc"


def checked_camera_archive(a, rs_dir):
    """只认定点归档及其旧库原件；之后仍走完整 checked_t03 和普通补判闸。"""
    root = os.path.join(ROOT, "out", "requests")
    same = lambda x, y: os.path.normcase(os.path.realpath(x)) == os.path.normcase(os.path.realpath(y))
    path = lambda name: os.path.join(root, "camera_language_" + name)

    def digest(f):
        with open(f, "rb") as stream:
            return hashlib.sha256(stream.read()).hexdigest()

    if not same(rs_dir, os.path.join(ROOT, CAMERA_ARCHIVE_SET)):
        raise ValueError("镜头语言定点归档只适用于原 v0.2 目录")
    clauses, baseline = path("02_条款.yaml"), path("基线.json")
    t05_req, t05_res = path("05_标签_需求单.md"), path("05_标签_结果.md")
    t03 = [(path("03_裁决_%02d.md" % i), path("03_裁决结果_%02d.md" % i)) for i in (1, 2)]
    t04 = [(path("04_复核_需求单_%02d.md" % i), path("04_复核_结果_%02d.md" % i)) for i in (1, 2)]
    supplied = [a.fragment, a.tag_plan, *a.verdict, *(p for pair in a.t03 for p in pair)]
    expected = [clauses, t05_res, *(p[1] for p in t04), *(p for pair in t03 for p in pair)]
    if len(supplied) != len(expected) or not all(same(x, y) for x, y in zip(supplied, expected)):
        raise ValueError("镜头语言定点归档必须按序提供原 t02/t03/t04/t05；不接受替代文件")

    bindings = [
        (req, res, path("prompt_03_裁决_%02d_20261208_002551.txt" % i))
        for i, (req, res) in enumerate(t03, 1)
    ] + [
        (req, res, path("prompt_04_复核_需求单_%02d_20261208_002140.txt" % i))
        for i, (req, res) in enumerate(t04, 1)
    ] + [(t05_req, t05_res, path("prompt_05_标签_需求单_20261208_002424.txt"))]
    archive = sorted([clauses, baseline, *(p for triple in bindings for p in triple)], key=os.path.basename)
    manifest = "".join("%s\t%s\n" % (os.path.basename(f), digest(f)) for f in archive)
    if text_sha(manifest) != CAMERA_ARCHIVE_SHA:
        raise ValueError("镜头语言归档摘要不符（原件有变，拒绝复用）")
    for req, result, sent in bindings:
        # read_text 只归一化 Windows 行尾；不 strip、不重建、不跳过正文字符。
        if read_text(req) != read_text(sent):
            raise ValueError("镜头语言需求单与实际送模留底不符：%s" % rel(req))
        if not read_text(result).startswith("<!-- 来源需求单：%s -->\n" % rel(req)):
            raise ValueError("镜头语言旧答未绑定归档需求单：%s" % rel(result))

    hashes = json.loads(read_text(baseline))["files"]
    prefix = CAMERA_ARCHIVE_SET + "/"
    expected_set = {f for f in hashes if f.startswith(prefix)}
    actual_set = {rel(f) for f in glob.glob(os.path.join(rs_dir, "**", "*.yaml"), recursive=True)}
    if expected_set != actual_set:
        raise ValueError("镜头语言旧库快照文件集不再匹配")
    source = "skills/ksrsdv7/references/camera_language.md"
    for f in (source, *sorted(expected_set)):
        if digest(os.path.join(ROOT, f)) != hashes[f]:
            raise ValueError("镜头语言旧库/原文快照不再匹配：%s" % f)

    frag, _ = load_fragment(clauses)
    existing, count = _existing_rules_text(rs_dir)
    batches = _t04_batches(frag)
    if len(batches) != len(t04) or count != 284:
        raise ValueError("镜头语言 t04 原条款分批或比对底条数不符")
    for (req, _), (block, _, _) in zip(t04, batches):
        text = read_text(req)
        if text.count("```yaml\n%s\n```" % block) != 1 or text.count(existing) != 1:
            raise ValueError("镜头语言 t04 原条款或 284 条比对底不符：%s" % rel(req))
    body, _ = strip_ai_footer(read_text(clauses).strip())
    if read_text(t05_req).count("```yaml\n%s\n```" % body) != 1:
        raise ValueError("镜头语言 t05 的原条款正文不符")
    print("镜头语言定点归档：%d 个原件摘要、5 份实际送审、%d 个库文件与原文、t04/t05 条款正文均吻合。"
          % (len(archive), len(expected_set)))


def checked_t03(a, rs_dir, items, plan):
    """用正式 dups 的同一代码重建整篇送审单，不从给定裁决数量推测批次完整度。"""
    if set(plan) != set(items):
        raise ValueError("t05 必须覆盖原 t02 全篇：缺 %s；多 %s" % (
            sorted(items.keys() - plan.keys()), sorted(plan.keys() - items.keys())))
    axes = set(cond_axis_dirs(rs_dir))
    if any(v["tag"] and v["tag"].split("/")[0] not in axes for v in plan.values()):
        raise ValueError("t05 落位含不存在的轴")
    with contextlib.redirect_stdout(io.StringIO()):
        expected = cmd_dups(argparse.Namespace(clause_list=a.fragment, ruleset=rs_dir,
                            tag_plan=a.tag_plan), capture=True)
    if len(a.t03) != len(expected):
        raise ValueError("整篇 t03 需求单/裁决分片应有 %d 份，实际 %d 份" % (len(expected), len(a.t03)))
    rows, groups, seen, rounds, used_requests, used_results = [], [], set(), set(), set(), set()
    for i, ((request, result), (body, batch)) in enumerate(zip(a.t03, expected), 1):
        reqkey = os.path.normcase(os.path.realpath(request))
        reskey = os.path.normcase(os.path.realpath(result))
        if reqkey in used_requests or (result != "-" and reskey in used_results):
            raise ValueError("整篇 t03 重复分片文件：第 %d 份" % i)
        used_requests.add(reqkey)
        used_results.add(reskey)
        text = read_text(request)
        stamp = T03_ROUND.match(text)
        if stamp and (int(stamp[2]), int(stamp[3])) != (i, len(expected)):
            raise ValueError("t03 分片序号/总数不符：%s" % rel(request))
        rounds.add(stamp[1] if stamp else None)
        # read_text 已做 universal newline；只在对账时给重建正文同一口径。
        if text[stamp.end() if stamp else 0:] != body.replace("\r\n", "\n").replace("\r", "\n"):
            raise ValueError("t03 第 %d 份需求单与当前原条款/同组候选正文不符：%s" % (i, rel(request)))
        pairs = {(p["n"]["id"], p["r"]["id"], p["group"]) for p in batch}
        if len(pairs) != len(batch) or seen & pairs:
            raise ValueError("t03 送审对重复：第 %d 份" % i)
        seen.update(pairs)
        if not batch:
            if result != "-":
                raise ValueError("t03 合法 0 候选：该份裁决路径须给 '-'，不送 AI")
            groups.append(([], request, result))
            continue
        if result == "-":
            raise ValueError("整篇 t03 第 %d 份缺裁决（送审 %d 对）" % (i, len(pairs)))
        headers = read_text(result).split("\n\n", 1)[0].splitlines()
        if stamp:
            hashes = [h for h in headers if h.startswith("<!-- 送审 SHA256：")]
            if hashes != ["<!-- 送审 SHA256：%s -->" % text_sha(text)]:
                raise ValueError("t03 裁决未绑定本份送审内容（换批或正文变动）：%s" % rel(result))
        elif "<!-- 来源需求单：%s -->" % rel(os.path.abspath(request)) not in headers:
            raise ValueError("旧 t03 裁决未点名本份需求单：%s" % rel(result))
        got = read_rate_rows(result, strict=True)
        keys = {(r["new"], r["old"], r["group"]) for r in got}
        if keys != pairs or len(keys) != len(got):
            raise ValueError("t03 第 %d 份送审/裁决对不符：缺 %d、多 %d、重复 %d 对" % (
                i, len(pairs - keys), len(keys - pairs), len(got) - len(keys)))
        for row in got:
            if (row["cross"] or row["verdict"] == "未判" or not evidence_text(row["reason"]) or
                    (row["verdict"] == "包含" and not re.search("旧⊃新|新⊃旧", row["reason"]))):
                raise ValueError("t03 未判或裁决缺依据/包含方向：%s:%d %s ↔ %s" % (
                    rel(result), row["line"], row["new"], row["old"]))
            row["origin"] = "%s:%d" % (rel(result), row["line"])
        groups.append((got, request, result))
        rows.extend(got)
    if len(rounds) != 1:
        raise ValueError("t03 分片不属于同一轮")
    print("整篇 t03 对账：%d/%d 份，%d/%d 对，合法 0 候选 ID：%s" % (
        len(groups), len(expected), len(rows), len(seen),
        "、".join(sorted(items.keys() - {r["new"] for r in rows})) or "无"))
    for i, (got, request, result) in enumerate(groups, 1):
        hits, total, rate = same_rate(got)
        print("  分片 %d：%d 对，同判法 %d/%d%s（仅提示）｜%s → %s" % (
            i, len(got), len(hits), total, "，分片超线" if rate > SAME_RATE_LIMIT else "",
            rel(request), rel(result) if result != "-" else "无需裁决"))
    repeats, total, rate = same_rate(rows)
    print("整篇 t03 同判法率：%d/%d = %.2f%%%s（门槛 ≤15%%）" % (
        len(repeats), total, rate * 100, "，无同组对" if not total else ""))
    return rows, rate, None in rounds


T04_EVIDENCE = ("复核指纹", "原文片段", "ask 要求", "依据说明", "适用范围", "建议标签", "范围依据",
                "最近旧 id", "判法差异", "区分样本", "旧结论", "新结论")


def evidence_text(value):
    return bool(value and value not in ("—", "-", "无", "空", "待补", "未判", "不适用", "未定"))


# 字母连字号数字是代号（C-1 / A-2 / L-3），不是 ask 的数量承诺；
# 字母紧跟数字（M1 / A3 / C4 / A7 / A2 / L122 / F2.8 / h264）同属编号，也不是数量承诺。
# review_evidence 原先只剔「字母-连字号-数字」，对 M1/A3 这类无连字号编号仍当数量，
# 与入口数字闸 number_tokens 不同口径（实测 render27 的 A3/A7/A2/C4/M1、color01 的 L122
# 共六条合法条款被误判「缺 ask 数值」）。此处把无连字号编号一并剔除，但仍保留
# 景别焦段（50mm / 85-100mm）这类真数值要求——它们不带 ASCII 字母前缀，照旧参与核对。
_IDENT_CODE_RE = re.compile(
    r"[A-Za-z]+(?:[-\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d][0-9]+|[0-9]+)(?:[.\uff0e][0-9]+)?")


def ask_number_tokens(text):
    s = _IDENT_CODE_RE.sub(" ", str(text or "")).replace("\uff0e", ".")
    return set(re.findall(r"[0-9]+(?:\.[0-9]+)?", s))



def review_evidence(row, item, fingerprint, sources, old_ids, place):
    fields = row["fields"]
    field = lambda key: fields.get(key, "").strip().strip("`").strip()
    if not set(T04_EVIDENCE) <= fields.keys():
        return "旧式 t04 收，缺结构化证据"
    if field("复核指纹") != fingerprint:
        return "t04 指纹不符（原条款、原文或比对底已变）"
    if (not row["accept"] or not evidence_text(row["reason"]) or
            any(field(k) != "✓" for k in ("可判性", "防废性", "改法可执行")) or
            field("同判法") != "✓ —" or field("包含方向") != "—"):
        return "t04 未收、未判、矛盾或仍有同判/包含"
    quotes, ask = field("原文片段").split("〔另引〕"), field("ask 要求")
    normalize = lambda s: " ".join(s.split())
    if (any(not evidence_text(q.strip()) or not any(normalize(q) in normalize(raw) for _, _, _, raw in sources)
            for q in quotes) or
            not evidence_text(ask) or normalize(ask) not in normalize(str(item.get("ask") or "")) or
            not evidence_text(field("依据说明"))):
        return "缺可定位原文片段、ask 原句或具体依据说明"
    # 只比较可机械定位的阿拉伯数字；是否语义等价、是否借用语境、中文数字仍由复核判断。
    # 域代号（C-1/C-2）按入口数字闸同口径剔除，不算数量承诺。
    numbers = ask_number_tokens
    unsupported = numbers(str(item.get("ask") or "")) - numbers(" ".join(quotes))
    if unsupported:
        return "原文证据缺 ask 数值：%s" % "/".join(sorted(unsupported))
    scope, suggested = field("适用范围"), field("建议标签")
    if (not evidence_text(field("范围依据")) or
            not ((scope == "通用" and suggested == "—" and place == "") or
                 (scope == "标签" and valid_tag_path(suggested) and suggested == place))):
        return "t04 范围未定或与 t05 落位 %s 不符" % (place or "always")
    old = field("最近旧 id")
    if not evidence_text(field("判法差异")):
        return "未说明实际判法差异"
    if not old_ids and old == "—":
        return None
    if old not in old_ids:
        return "最近旧 id 未指向当前活判据"
    if (not evidence_text(field("区分样本")) or set((field("旧结论"), field("新结论"))) != {"通过", "不通过"}):
        return "缺能产生不同结论的稿面样本/双向判定"
    return None


def admission_filter(a, rs_dir, frag, plan, verify, rows, *, diagnostic_only=False):
    items = clause_index(frag)
    existing, _ = _existing_rules_text(rs_dir)
    fingerprints, sources = t04_fingerprints(items, existing)
    old_ids = set(re.findall(r"^- id: `([^`]+)`", existing, re.M))
    by_id = {}
    for row in rows:
        by_id.setdefault(row["new"], []).append(row)

    def classify(ident, row):
        hits = by_id.get(ident, [])
        for hit in hits:
            if hit["verdict"] == "同判法":
                return "明确排除", "t03 同判法：%s（%s）" % (hit["old"], hit["origin"])
        if (row and row["verdict"] == "不收" and evidence_text(row["reason"]) and
                ("复核指纹" not in row["fields"] or
                 row["fields"]["复核指纹"].strip("`").strip() == fingerprints[ident])):
            return "明确排除", "t04 不收：%s（%s）" % (row["reason"], row["origin"])
        for hit in hits:
            if hit["verdict"] == "包含":
                return "待补", "t03 包含须另行处置，不能自动新增：%s（%s）" % (hit["old"], hit["origin"])
            if hit["suspected"]:
                return "待补", "t03 疑似专属，不能按原落位新增：%s（%s）" % (hit["suspected"], hit["origin"])
        if not row:
            return "待补", "t04 未判：初始复核缺该 ID"
        tag = plan[ident]["tag"]
        why = review_evidence(row, items[ident], fingerprints[ident], sources[ident], old_ids, tag)
        if not why and tag and not os.path.isfile(os.path.join(rs_dir, "_cond", tag + ".yaml")):
            v = verify.get(tag, {})
            if v.get("verdict") != "通过":
                why = "t06 未通过新标签 %s，不转 always%s" % (tag, "：" + v["reason"] if v.get("reason") else "")
        return ("待补", "%s（%s）" % (why, row["origin"])) if why else ("可新增", "证据字段与落位对账通过（%s）" % row["origin"])

    merged = {}
    for path in a.verdict:
        shard, _ = load_verdict(path, strict=True)
        if merged.keys() & shard.keys() or shard.keys() - items.keys():
            raise ValueError("t04 初始分片有重复/意外 ID：%s" % sorted(
                (merged.keys() & shard.keys()) | (shard.keys() - items.keys())))
        merged.update(shard)
    if items.keys() - merged.keys():
        raise ValueError("t04 初始分片漏项（未定也须显式保留行）：%s" % sorted(items.keys() - merged.keys()))
    if sum(v["accept"] for v in merged.values()) == len(merged) > 20:
        print("【疑似盖章】初始 t04 全收；仍逐条核证据，不按收票放行。")
    for declared, path in a.supplement or []:
        ids = declared.split(",")
        shard, _ = load_verdict(path, strict=True)
        if len(set(ids)) != len(ids) or set(ids) != set(shard) or set(ids) - items.keys():
            raise ValueError("t04 补判须与声明 ID 精确一致（不可漏、重、多）：%s" % rel(path))
        for ident in ids:
            state, _ = classify(ident, merged.get(ident))
            row = shard[ident]
            if (state != "待补" or any(r["verdict"] == "包含" or r["suspected"] for r in by_id.get(ident, []))):
                raise ValueError("t04 补判不能覆盖已定 ID 或需重做 t03/t05 的 ID：%s" % ident)
            if row["fields"].get("复核指纹", "").strip("`") != fingerprints[ident]:
                raise ValueError("t04 补判指纹不符：%s（%s）" % (ident, row["origin"]))
        merged.update(shard)
        print("本轮仅更新待补 ID：%s（其他逐条沿用）" % "、".join(ids))
    verdicts = {ident: classify(ident, merged.get(ident)) for ident in items}
    if diagnostic_only:
        verdicts = {ident: ("待补", "旧 t03 缺可写的同轮/送审绑定；%s" % why) if state == "可新增" else (state, why)
                    for ident, (state, why) in verdicts.items()}
    for state in ("可新增", "明确排除", "待补"):
        hits = [(ident, why) for ident, (status, why) in verdicts.items() if status == state]
        print("%s：%d 条" % (state, len(hits)))
        for ident, why in hits:
            print("  [%s] %s · %s" % (state, ident, why))
    return [it for ident, it in items.items() if verdicts[ident][0] == "可新增"]


def cmd_apply(a):
    rs_dir = resolve_ruleset_dir(a.ruleset)
    archival = getattr(a, "camera_archive_replay", False)
    # 旧入口只给 0.1.0 那一版（按 META.version 认，不按路径）：0.1.0 已于 2026-12-09 归档到
    # archive/rulesets/，写死路径会让归档后的旧集一进来就变 strict、把「旧库不需要整篇 t03」判反。
    try:
        _rs_ver = str(yaml.safe_load(read_text(os.path.join(rs_dir, "META.yaml"))).get("version"))
    except (KeyError, TypeError, OSError, yaml.YAMLError, AttributeError):
        _rs_ver = ""
    legacy = _rs_ver == "0.1.0"
    strict = not legacy or bool(a.t03 or a.supplement or archival)
    reviews = a.verdict or []
    tag_plan, tag_verify = None, {}
    if not strict and not reviews:
        print("【未复核】本次未提供 --verdict，未经 AI 复核直接入库，不推荐。")

    if archival and not (a.t03 and a.tag_plan and reviews):
        print("【准入拒写】镜头语言定点归档必须提供原 t02/t03/t04/t05。")
        return 7
    if archival:
        try:
            checked_camera_archive(a, rs_dir)
        except (ValueError, OSError, SystemExit) as exc:
            print("【准入拒写】%s" % exc)
            return 7
    frag, _note = load_fragment(a.fragment)

    if strict:
        if not (a.t03 and a.tag_plan and reviews):
            print("【准入拒写】必须给原 t02 全篇、--verdict、--tag-plan 和整篇 t03（--t03 需求单 裁决表，逐份给齐）。")
            return 7
        try:
            items = clause_index(frag)
            tag_plan = load_tag_plan(a.tag_plan, strict=True)
            rows, rate, old_t03 = checked_t03(a, rs_dir, items, tag_plan)
            if rate > SAME_RATE_LIMIT:
                print("【整批拒写】整篇 t03 同判法率超过 15%，回 C 档重抽（exit 3）。")
                return 3
            if a.tag_verify:
                tag_verify, _ = load_tag_verify(a.tag_verify, strict=True)
            diagnostic = old_t03 and not archival
            frag = admission_filter(a, rs_dir, frag, tag_plan, tag_verify, rows, diagnostic_only=diagnostic)
            if diagnostic:
                print("【旧 t03 仅供离线复算】没有同轮/送审指纹，不授权任何写入。")
                return 9
        except (ValueError, OSError, SystemExit) as exc:
            print("【准入拒写】%s" % exc)
            return 7
    elif reviews:
        if len(reviews) != 1:
            die_bad_arg("旧集只支持一份 --verdict；多分片请用整篇 t03 准入路径")
        vmap, _vorder = load_verdict(reviews[0])
        total_reviewed = len(vmap)
        n_accept = sum(1 for v in vmap.values() if v["accept"])
        # 防盖章：全通过且量够大，只提示、不阻断
        if total_reviewed > 20 and n_accept == total_reviewed:
            print("【疑似盖章】复核 100%% 通过且共 %d 条，请人抽检 3 条；如确认真实可忽略。"
                  % total_reviewed)
        kept, dropped = [], []
        for it in frag:
            ident = str((it or {}).get("id") or "").strip() if isinstance(it, dict) else ""
            hit = vmap.get(ident)
            if hit and hit["accept"]:
                kept.append(it)
            else:
                reason = (hit or {}).get("reason", "") or ("复核表未列此 id" if not hit else "—")
                dropped.append((ident or "?", reason))
        print("== 复核（--verdict）==")
        print("复核表：%s（%d 条，收 %d ／ 不收 %d）"
              % (rel(reviews[0]), total_reviewed, n_accept, total_reviewed - n_accept))
        if dropped:
            print("不收（不写入）：%d 条" % len(dropped))
            for ident, reason in dropped:
                print("  %s · %s" % (ident, reason))
        frag = kept
        if not frag:
            print("【全部不收】复核表里没有一条 `收`，不写入任何文件（exit 9）。")
            return 9

    layer_files = layer_files_dict(rs_dir)
    live_ids, retired_ids = collect_ids(rs_dir)
    cond_axes = cond_axis_dirs(rs_dir)          # 轴＝_cond/ 下现存的目录；脚本不建轴
    cond_ids = collect_cond_ids(rs_dir)
    used = set(live_ids) | set(retired_ids) | cond_ids

    if not frag:
        print("【片段为空】%s 里没有条目" % rel(a.fragment))
        return 9

    # ── 写前自检（只卡本次将写入的条）：门槛1/3/4/5 + 目标集重复 id
    #    条件条与 always 条同过这道闸（L* 与 _cond 的 id 一起查撞库）。
    gate_fails = apply_write_gate(frag, list(live_ids) + sorted(cond_ids))
    if gate_fails:
        print("\n== 写前自检（本次 %d 条）==" % len(frag))
        print("【写前自检不过】%d 处，拒绝写入（exit 7）" % len(gate_fails))
        for ident, label, why in gate_fails:
            print("  %s · %s · %s" % (ident, label, why))
        return 7
    print("写前自检：本次 %d 条全过门槛1/3/4/5（L* 与 _cond 均无重名）。" % len(frag))

    # ── 标签落位（读 t05 产物，不读条目自带 tag）：always → L*；`轴/值` → _cond。
    #    轴必须是 _cond/ 下现存六个目录之一（脚本不得建轴）；新建值必须写明「这是哪一套」，
    #    单条也可成标签、不设数量上限；--tag-verify 可按 t06 把被驳回的新建值转 always。
    if not strict:
        if a.tag_plan:
            tag_plan = load_tag_plan(a.tag_plan)
        else:
            print("【未给 --tag-plan】本次全部按 always 落 L*（不读条目自带 tag）。")
        if a.tag_verify:
            tag_verify, _taorder = load_tag_verify(a.tag_verify)
    tag_info, new_tags, tag_probs, tag_transfers = {}, {}, [], []
    for n, it in enumerate(frag, 1):
        if not isinstance(it, dict):
            continue
        ident = str(it.get("id") or "").strip() or "#%d" % n
        clause_name = str(it.get("name") or "").strip()
        raw_layer = str(it.get("layer") or "").strip()
        if tag_plan is None:
            tag, reason = "", ""
        else:
            hit = tag_plan.get(ident)
            if hit is None:
                tag_probs.append((ident, "t05 产物未给该条落位（每条须一个落位：always 或 轴/值）"))
                continue
            tag, reason = hit["tag"], hit["tag_reason"]
        tag_info[n] = {"tag": tag, "reason": reason, "raw_layer": raw_layer}
        if not tag:
            continue
        if "/" not in tag:
            tag_probs.append((ident, "落位写法不合：%r（须 `always` 或 `轴/值`）" % tag))
            continue
        axis, value = [p.strip() for p in tag.split("/", 1)]
        if not axis or not value:
            tag_probs.append((ident, "落位写法不合：%r（须 `轴/值`）" % tag))
            continue
        if axis not in cond_axes:
            tag_probs.append((ident, "轴不存在：%s（可用轴：%s；轴只能人工建目录新增，"
                                     "脚本不得建轴）" % (axis, "／".join(cond_axes) or "无")))
            continue
        target = os.path.join(rs_dir, "_cond", axis, value + ".yaml")
        is_new = not os.path.isfile(target)
        if is_new and tag in tag_verify and tag_verify[tag]["reject"]:
            tag_info[n]["tag"] = ""                  # t06 驳回 → 该条落 always
            tag_transfers.append((ident, clause_name, tag, tag_verify[tag]["reason"]))
            continue
        if is_new:
            ok, why = check_tag_reason(reason)
            if not ok:
                tag_probs.append((ident, "%s（标签 %s）" % (why, tag)))
                continue
            new_tags.setdefault(tag, reason)
    if tag_probs:
        print("\n【标签落位不过】%d 处，拒绝写入（exit 7）" % len(tag_probs))
        for ident, why in tag_probs:
            print("  %s · %s" % (ident, why))
        return 7
    if tag_verify:
        n_rej = sum(1 for v in tag_verify.values() if v["reject"])
        print("标签复核（--tag-verify %s）：判定 %d 条，驳回 %d 个"
              % (rel(a.tag_verify), len(tag_verify), n_rej))
        if tag_transfers:
            print("驳回→转 always（%d 条）：" % len(tag_transfers))
            for ident, cname, tag, creason in tag_transfers:
                print("  %s%s · %s · 驳回→转 always · %s"
                      % (ident, ("（%s）" % cname) if cname else "", tag, creason or "—"))
        else:
            print("  无驳回命中本次写入的新建值。")
    n_tagged = sum(1 for v in tag_info.values() if v["tag"])
    print("标签落位：t05 %d 条（always %d ／ 条件 %d）；新建值 %d 个%s"
          % (len(tag_info), len(tag_info) - n_tagged, n_tagged, len(new_tags),
             ("（%s）" % "、".join(sorted(new_tags))) if new_tags else ""))

    # id 撞名：先按片段里出现的 id 排改名（与目标集现有含退役、片内重复都算），
    # 再逐条校验——这样即使某条还有别的错，改名前后也会照样列出来，不因报错被吞掉。
    rename_plan, renames = {}, []
    for n, it in enumerate(frag, 1):
        if not isinstance(it, dict):
            continue
        base = str(it.get("id") or "").strip()
        if not base:
            continue
        if base in used:
            k = 1
            cand = base + (a.suffix or "")
            while cand in used:
                k += 1
                cand = base + (a.suffix or "") + str(k)
            why = ("已在目标集" if base in live_ids else
                   ("已退役" if base in retired_ids else "片内重复"))
            rename_plan[n] = cand
            renames.append((n, base, cand, why))
            used.add(cand)
        else:
            used.add(base)

    clean, problems = [], []
    for n, it in enumerate(frag, 1):
        item, probs = validate_item(it, layer_files)
        label = str((it or {}).get("id") if isinstance(it, dict) else "") or "#%d" % n
        if probs:
            problems.append((n, label, probs))
        if item:
            if n in rename_plan:
                item["id"] = rename_plan[n]
            clean.append((n, item))

    print("规则集：%s" % rel(rs_dir))
    print("片段：%s（%d 条）  目标集现有活条目 %d 条" %
          (rel(a.fragment), len(frag), len(live_ids)))
    if _note:
        print("  注：%s" % _note)
    if renames:
        print("id 改名（撞名自动加后缀 %r）：" % a.suffix)
        for n, old, new, why in renames:
            print("  [#%d] %s → %s（%s）" % (n, old, new, why))
    else:
        print("id 改名：无")

    if problems:
        print("\n【不合格】%d 条，本次不写入任何文件（exit 9）" % len(problems))
        for n, label, probs in problems:
            print("  [#%d %s]" % (n, label))
            for p in probs:
                print("    ✗ %s" % p)
        return 9

    # 分两组，保持片段内顺序：tag 空 → L*/（原逻辑）；tag 非空 → _cond/轴/值.yaml
    groups, tag_groups = {}, {}
    for _n, item in clean:
        info = tag_info.get(_n, {})
        tag = info.get("tag", "")
        item.pop("tag", None)            # 不再信任条目自带 tag，落位只认 t05
        if tag:
            axis, value = [p.strip() for p in tag.split("/", 1)]
            item["tag"] = tag            # 落进 _cond 时带上，供 loader/lint 复核
            tag_groups.setdefault((axis, value), []).append((item, info.get("raw_layer", "")))
        else:
            groups.setdefault(item["layer"], []).append(item)

    plans = []
    for lk in APPLY_LAYERS:
        if lk not in groups:
            continue
        path = layer_files[lk]
        block = "".join(dump_item(it) for it in groups[lk])
        original = read_text_raw(path)
        text, idx = compose(original, block)
        lines = original.splitlines()
        _i, anchor, has_retired = apply_anchor(lines)
        if anchor == "output_format:":
            where = ("在 output_format: 之前（即 retired: 之前）" if has_retired
                     else "在 output_format: 之前（该文件无 retired: 块）")
        elif anchor == "retired:":
            where = "在 retired: 之前"
        else:
            where = "文件末尾"
        # round-trip：插完必须还能解析，且新 id 全在 items 里
        try:
            doc = yaml.safe_load(text) or {}
            got = [x.get("id") for x in (doc.get("items") or [])]
        except Exception as e:
            print("【内部错】%s 插入后 yaml 不能解析：%s" % (rel(path), e))
            return 9
        missing = [it["id"] for it in groups[lk] if it["id"] not in got]
        if missing:
            print("【内部错】%s 插入后 items 里找不到：%s" % (rel(path), "、".join(missing)))
            return 9
        plans.append((lk, path, block, text, idx + 1, where, len(got)))

    # 条件条：落到 _cond/<轴>/<值>.yaml；值不存在＝新建（头字段补齐），否则追加到 items 末尾
    cond_plans = []
    for (axis, value), pairs in tag_groups.items():
        path = os.path.join(rs_dir, "_cond", axis, value + ".yaml")
        is_new = not os.path.isfile(path)
        block = "".join(dump_cond_item(it, raw_layer) for it, raw_layer in pairs)
        if is_new:
            header = "unit: %s\naxis: %s\n条件: %s\nlayer: 条件\nitems:\n" % (value, axis, value)
            text = header + block
        else:
            text = append_cond_block(read_text_raw(path), block)
        try:
            got = [x.get("id") for x in ((yaml.safe_load(text) or {}).get("items") or [])]
        except Exception as e:
            print("【内部错】%s 插入后 yaml 不能解析：%s" % (rel(path), e))
            return 9
        missing = [it["id"] for it, _rl in pairs if it["id"] not in got]
        if missing:
            print("【内部错】%s 插入后 items 里找不到：%s" % (rel(path), "、".join(missing)))
            return 9
        cond_plans.append((axis, value, path, block, text, is_new, len(got)))

    verb = "干跑（不落盘）" if a.dry_run else "实写"
    print("\n== apply %s ==" % verb)
    for lk, path, block, _text, lineno, where, total in plans:
        print("\n--- %s  %s · %s，第 %d 行；插入后 items %d 条 ---" %
              (lk, rel(path), where, lineno, total))
        print(block.rstrip("\n"))

    for axis, value, path, block, _text, is_new, total in cond_plans:
        print("\n--- 条件 %s/%s%s  %s；插入后 items %d 条 ---" %
              (axis, value, "（新建）" if is_new else "", rel(path), total))
        print(block.rstrip("\n"))
    if new_tags:
        print()
        for tag in sorted(new_tags):
            axis, value = [p.strip() for p in tag.split("/", 1)]
            print("【新建标签】%s · 条件 %s · reason: %s" % (tag, value, new_tags[tag]))
        print("共新建 %d 个（请复核）" % len(new_tags))

    if a.dry_run:
        _c = ruleset_counts_now(rs_dir)
        print("\n[干跑] 未修改任何文件；确认无误后去掉 --dry-run 落盘。")
        print("[干跑] 落盘后 META counts 将刷新为：主库 %d ＋ 条件 %d = %d"
              % (_c["total"], _c["cond"], _c["all_total"]))
        return 0

    # 实写：备份 → 插入 → build_packs → selfcheck；任一失败回滚（新建文件在回滚时删除）
    ts = time.strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(ROOT, "out", "requests", "batch3_camera") if archival else OUT_DIR
    os.makedirs(backup_dir, exist_ok=True)
    backups, created = [], []
    all_plans = [(p, t) for (_lk, p, _b, t, _l, _w, _n) in plans]
    all_plans += [(p, t) for (_a, _v, p, _b, t, _isnew, _n) in cond_plans]
    for i, (path, text) in enumerate(all_plans, 1):
        if os.path.isfile(path):
            bak = os.path.join(backup_dir, "_apply_bak_%s_%02d_%s.yaml"
                               % (ts, i, os.path.splitext(os.path.basename(path))[0]))
            shutil.copyfile(path, bak)
            backups.append((path, bak))
        else:
            created.append(path)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    print("\n备份：%s" % ("、".join(rel(b) for _p, b in backups) or "（全部为新建文件，无旧备份）"))
    if created:
        print("新建文件：%s" % "、".join(rel(p) for p in created))

    def rollback(reason, code):
        for path, bak in backups:
            shutil.copyfile(bak, path)
        for path in created:
            if os.path.isfile(path):
                os.remove(path)
        print("\n【失败】%s —— 已回滚 %d 个文件、删除 %d 个新建文件"
              % (reason, len(backups), len(created)))
        rc = subprocess.run([sys.executable, "build_packs.py", "--ruleset", rs_dir],
                            cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        print("  回滚后重建 packs：exit %d（让 packs 与回滚后的源一致）" % rc.returncode)
        if rc.returncode != 0:
            print((rc.stdout or "") + (rc.stderr or ""))
        return code

    bp = subprocess.run([sys.executable, "build_packs.py", "--ruleset", rs_dir],
                        cwd=ROOT, capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    print("\nbuild_packs --ruleset %s → exit %d" % (rel(rs_dir), bp.returncode))
    if bp.returncode != 0:
        print((bp.stdout or "") + (bp.stderr or ""))
        return rollback("build_packs 失败", 10)

    sc = subprocess.run([sys.executable, "selfcheck.py"], cwd=ROOT,
                        capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    print("selfcheck.py → exit %d" % sc.returncode)
    if sc.returncode != 0:
        tail = "\n".join((sc.stdout or "").strip().splitlines()[-12:])
        print(tail)
        print("  注：selfcheck 断言的是**默认集**基线（A/B/C=32/43/11）。写默认集本身会顶到"
              "这条基线；正确用法是先 cp 一份新集再 apply。")
        return rollback("selfcheck 未通过", 10)

    per_layer = {lk: len(v) for lk, v in groups.items()}
    # META counts：写库成功后按实况刷新（失败只警告，不把已落盘的写入回滚掉）
    refresh_meta_counts(rs_dir)
    per_tag = {"%s/%s" % k: len(v) for k, v in tag_groups.items()}
    print("\n== 完成 ==")
    msg = " / ".join("%s %d 条" % (k, per_layer[k])
                     for k in APPLY_LAYERS if k in per_layer)
    if per_tag:
        msg += ("  ／  " if msg else "") + " / ".join(
            "%s %d 条" % (k, v) for k, v in per_tag.items())
    print("写入 %d 条（L* %d ／ _cond %d）：%s"
          % (len(clean), sum(per_layer.values()), sum(per_tag.values()), msg or "—"))
    if new_tags:
        print("新建标签 %d 个：%s" % (len(new_tags), "、".join(sorted(new_tags))))
    print("新总数：L* %d 条（原 %d）" % (count_live(rs_dir), len(live_ids)))
    print("build_packs exit=%d，selfcheck exit=%d" % (bp.returncode, sc.returncode))
    return 0


# ---------------------------------------------------------------- replace
# 覆盖即替换（2026-12-07 四档口径）：只处理「判定=包含 且 方向=旧⊃新」的对。
# 被含旧条退役的前提：它的每一个 ask 分项都找到接手新条；缺一项就阻塞、不退役。
# 脚本只做机械核验（拆项、按理由点名/文本比对接手、写退役补丁）；
# 「哪条新条接哪一项」的语义结论来自裁决理由，脚本不代判。

CIRC_NUMS = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
DIR_OLD_NEW = "旧⊃新"
DIR_NEW_OLD = "新⊃旧"
TAKEOVER_WORDS = ("接手", "接住", "承担", "覆盖")
NON_TAKEOVER_WORDS = ("未接手", "不接手", "没接手", "未覆盖", "无接手", "无人接手")
CHECK_WORDS = ("检查", "核对", "方向")
ITEM_TAKEOVER_MIN = 0.35


def detect_direction(reason):
    """从理由里认方向：`旧⊃新` / `新⊃旧` 优先；没有箭头才按「旧条包含…」句式认。"""
    s = reason or ""
    if DIR_OLD_NEW in s and DIR_NEW_OLD in s:
        return ("old_sup_new" if s.index(DIR_OLD_NEW) < s.index(DIR_NEW_OLD)
                else "new_sup_old")
    if DIR_OLD_NEW in s:
        return "old_sup_new"
    if DIR_NEW_OLD in s:
        return "new_sup_old"
    old_sup = bool(re.search(r"旧(?:条|判据)?[^。；\n]{0,30}(?:包含|含住|含|覆盖)", s))
    new_sup = bool(re.search(r"新(?:条|条款)?[^。；\n]{0,30}(?:包含|含住|含|覆盖)", s))
    if old_sup and not new_sup:
        return "old_sup_new"
    if new_sup and not old_sup:
        return "new_sup_old"
    return ""


def _split_ask_sentences(seg):
    return [p.strip() for p in re.split(r"[。；;\n]+", seg) if p.strip()]


def split_ask_items(ask):
    """把一条 ask 拆成分项 → [(label, text)]。

    优先 ①…②… 编号；没有编号再看 bullet（·／•／-／*）；再没有按分号/句号切。
    编号项里，分号句若只是过程说明（「逐层判有／无」）并入前项；
    带「检查／核对／方向」的附加句单列成项（例：style_five_layers 的「并检查方向有没有写反」）。
    """
    text = (ask or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return []
    m = re.match(r'^(["\'])(.*)\1$', text, re.S)
    if m:
        text = m.group(2).strip()
    pos = [(i, ch) for i, ch in enumerate(text) if ch in CIRC_NUMS]
    if pos:
        items = []
        for k, (i, ch) in enumerate(pos):
            end = pos[k + 1][0] if k + 1 < len(pos) else len(text)
            pieces = []
            for s in _split_ask_sentences(text[i + 1:end]):
                if not pieces:
                    pieces.append(s)
                elif s.startswith("（") or s.startswith("("):
                    pieces[-1] += " " + s
                elif any(w in s for w in CHECK_WORDS):
                    pieces.append(s)
                else:
                    pieces[-1] += "。" + s
            for n, p in enumerate(pieces):
                items.append((ch if n == 0 else "%s·%d" % (ch, n + 1), p))
        return items
    bullets = re.findall(r"(?:^|\n)\s*[·•\-\*]\s*([^\n]+)", text)
    if len(bullets) >= 2:
        return [("·%d" % (i + 1), b.strip()) for i, b in enumerate(bullets)]
    sents = _split_ask_sentences(text)
    if len(sents) >= 2:
        return [("句%d" % (i + 1), s) for i, s in enumerate(sents)]
    return [("全文", text)]


def _strip_non_takeover(reason):
    """去掉理由里「未接手／不接手…」的整句，避免把被拒的项误认成接手。"""
    return re.sub(r"[^。；\n]*?(?:未接手|不接手|没接手|未覆盖|无接手|无人接手)[^。；\n]*",
                  "", reason or "")


NEG_TAKEOVER_WORDS = ("未接手", "不接手", "没接手", "未覆盖", "无接手", "不计",
                      "不算", "相反", "含而不接手")


def _explicit_item_taken(label, body, row):
    ch = label[:1]
    if ch not in CIRC_NUMS:
        return False
    is_sub = "·" in label
    for seg in re.split(r"[。；\n]", _strip_non_takeover(row["reason"])):
        if ch in seg and any(w in seg for w in TAKEOVER_WORDS):
            if any(w in seg for w in NEG_TAKEOVER_WORDS):
                continue
            if not is_sub:
                return True
            probe = cjk(body)[:6]
            if probe and probe in seg:
                return True
    return False


def item_taken_by(item, rows, new_asks):
    """某一旧分项是否被某条新条接手 → row 或 None。理由点名优先，文本比对兜底。"""
    for row in rows:
        if _explicit_item_taken(item[0], item[1], row):
            return row
    for row in rows:
        reason = row["reason"] or ""
        if any(w in reason for w in TAKEOVER_WORDS + NON_TAKEOVER_WORDS):
            continue  # 理由已显式给了接手/未接手清单，不再用文本比对
        ask = new_asks.get(row["new"], "")
        if not ask:
            continue
        ib, nb = bigrams(item[1]), bigrams(ask)
        if ib and nb and len(ib & nb) / float(len(ib)) >= ITEM_TAKEOVER_MIN:
            return row
    return None


def find_item_block(rs_dir, old_id):
    """→ (path, lines, start, end)；end 指向下一个顶层条目/retired:/顶层键。"""
    pat = re.compile(r"^- id:\s*%s\s*$" % re.escape(old_id))
    for path in sorted(glob.glob(os.path.join(rs_dir, "L*", "*.yaml"))):
        lines = read_text_raw(path).splitlines()
        start = None
        for i, ln in enumerate(lines):
            if pat.match(ln):
                start = i
                break
        if start is None:
            continue
        end = len(lines)
        for j in range(start + 1, len(lines)):
            ln = lines[j]
            if ln.startswith("- id:") or ln.startswith("retired:") or re.match(r"^[a-z_]+:", ln):
                end = j
                break
        return path, lines, start, end
    return None


def _retired_end(lines):
    ridx = None
    for i, ln in enumerate(lines):
        if ln.startswith("retired:"):
            ridx = i
            break
    if ridx is None:
        return None
    end = ridx + 1
    i = ridx + 1
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("- id:") or ln[:1].isspace():
            end = i + 1
            i += 1
            continue
        break
    return end


def build_retire_patch(rs_dir, old_id, takers):
    """生成退役补丁 → (plan dict, err)。plan: path/text/block/start/end/takers。"""
    hit = find_item_block(rs_dir, old_id)
    if not hit:
        return None, "找不到旧条 %s 的 yaml 块" % old_id
    path, lines, start, end = hit
    block = list(lines[start:end]) + [
        "  reason: 被 %s 替换" % "、".join(takers),
        "  replaced_by: [%s]" % ", ".join(takers),
    ]
    new_lines = list(lines[:start]) + list(lines[end:])
    cleaned = []
    for ln in new_lines:   # 删除后可能留下连续空行，压成一空行
        if not ln.strip() and cleaned and not cleaned[-1].strip():
            continue
        cleaned.append(ln)
    new_lines = cleaned
    ins = _retired_end(new_lines)
    if ins is None:
        while new_lines and not new_lines[-1].strip():
            new_lines.pop()
        new_lines = new_lines + ["", "retired:"] + block
    else:
        new_lines = new_lines[:ins] + block + new_lines[ins:]
    nl = "\r\n" if "\r\n" in read_text_raw(path) else "\n"
    text = nl.join(new_lines)
    if text and not text.endswith(nl):
        text += nl
    return {"path": path, "text": text, "block": block,
            "start": start + 1, "end": end, "takers": takers}, ""


def validate_retire(text, old_id, takers):
    try:
        doc = yaml.safe_load(text) or {}
    except Exception as e:
        return "退役补丁写完后 yaml 不能解析：%s" % e
    live = [str(x.get("id")) for x in (doc.get("items") or [])]
    retired = [x for x in (doc.get("retired") or []) if str(x.get("id")) == old_id]
    if old_id in live:
        return "旧条仍在 items 里"
    if not retired:
        return "retired: 块里找不到 %s" % old_id
    got = retired[0].get("replaced_by") or []
    if list(got) != list(takers):
        return "replaced_by 与接手新条不一致：%s vs %s" % (got, takers)
    return ""


def cmd_replace(a):
    path = a.table
    if not os.path.isfile(path):
        die_not_found("裁决表不存在：%s" % path)
    tables = parse_tables(read_lines(path))
    t = find_table(tables, ["新条款 id", "旧判据 id", "判定"]) or find_table(
        tables, ["新条 id", "旧条 id", "判定"])
    if not t:
        die_bad_arg("%s 里找不到含「新条款 id/新条 id」「旧判据 id/旧条 id」的表" % rel(path))
    assert t is not None
    cn = col(t, "新条款 id")
    if cn < 0:
        cn = col(t, "新条 id")
    co = col(t, "旧判据 id")
    if co < 0:
        co = col(t, "旧条 id")
    cv = col(t, "判定")
    cr, ca, cd = col(t, "理由"), col(t, "处置"), col(t, "方向")
    if cv < 0:
        die_bad_arg("裁决表缺「判定」列：%s" % rel(path))
    if cr < 0:
        die_bad_arg("裁决表缺「理由」列（接手核验要读理由里点名的项）")

    rows = []
    for lineno, cells in t["rows"]:
        if len(cells) <= max(cn, co):
            continue
        nid, oid = cells[cn].strip(), cells[co].strip()
        if not nid or not oid:
            continue
        rows.append({
            "new": nid, "old": oid,
            "verdict": norm_verdict(cells[cv] if cv < len(cells) else ""),
            "reason": cells[cr].strip() if cr < len(cells) else "",
            "action": norm_action(cells[ca] if 0 <= ca < len(cells) else "") if ca >= 0 else "",
            "direction": cells[cd].strip() if 0 <= cd < len(cells) else "",
            "line": lineno,
        })

    rs_dir = resolve_ruleset_dir(a.ruleset)
    rules = load_ruleset(rs_dir)
    by_id = {r["id"]: r for r in rules}
    new_asks = {r["id"]: r.get("ask", "") for r in rules}

    pairs, skipped = [], []
    for r in rows:
        if r["verdict"] != "包含":
            continue
        d_raw = r["direction"]
        if d_raw:
            d = "old_sup_new" if DIR_OLD_NEW in d_raw else (
                "new_sup_old" if DIR_NEW_OLD in d_raw else "")
        else:
            d = detect_direction(r["reason"])
        if not d:
            skipped.append((r, "理由未写明谁含谁（需要 `旧⊃新`／`新⊃旧`）"))
            continue
        if d != "old_sup_new":
            skipped.append((r, "方向不是 旧⊃新（%s）" % (
                "新⊃旧" if d == "new_sup_old" else d)))
            continue
        pairs.append(r)

    out("规则集：%s" % rel(rs_dir))
    out("裁决表：%s（判定=包含：%d 行；其中 旧⊃新：%d 行）" % (
        rel(path), sum(1 for r in rows if r["verdict"] == "包含"), len(pairs)))
    for r, why in skipped:
        out("  【跳过】第 %d 行 %s ↔ %s：%s" % (r["line"], r["new"], r["old"], why))
    if not pairs:
        out("结论：没有「判定=包含 且 旧⊃新」的对，无需生成退役补丁。")
        return 0

    old_order, by_old = [], {}
    for r in pairs:
        if r["old"] not in by_old:
            old_order.append(r["old"])
            by_old[r["old"]] = []
        by_old[r["old"]].append(r)

    plans, blockers, errors = [], [], []
    for old in old_order:
        rows_for_old = by_old[old]
        new_ids = []
        for r in rows_for_old:
            if r["new"] not in new_ids:
                new_ids.append(r["new"])
        out("")
        out("== 旧条 %s ==" % old)
        item = by_id.get(old)
        if not item:
            out("  【跳过】旧条不在规则集 %s 里（已退役或 id 拼错）" % rel(rs_dir))
            errors.append((old, "旧条不在规则集里"))
            continue
        items = split_ask_items(item.get("ask", ""))
        out("  候选取手新条（%d 条）：%s" % (len(new_ids), "、".join(new_ids)))
        out("  拆项：%d 项" % len(items))
        takers, blocked = [], []
        for label, body in items:
            row = item_taken_by((label, body), rows_for_old, new_asks)
            short = body if len(body) <= 60 else body[:57] + "…"
            if row:
                if row["new"] not in takers:
                    takers.append(row["new"])
                out("    接手 %s「%s」 → %s（第 %d 行）"
                    % (label, short, row["new"], row["line"]))
            else:
                blocked.append((label, body))
                out("    ✗ 无接手 %s「%s」" % (label, short))
        out("  接手新条 %d 条：%s" % (len(takers), "、".join(takers) or "无"))
        plan, err = build_retire_patch(rs_dir, old, takers)
        if not plan:
            out("  【内部错】%s" % err)
            errors.append((old, err))
            continue
        if blocked:
            out("  【阻塞】缺 %d 项接手，本旧条不退役：" % len(blocked))
            for label, body in blocked:
                out("    - %s「%s」" % (label, body))
            blockers.append((old, blocked))
            plans.append((plan, True))     # 仅草案：给人看会怎么移，不落盘
            continue
        err = validate_retire(plan["text"], old, takers)
        if err:
            out("  【内部错】%s" % err)
            errors.append((old, err))
            continue
        out("  【可退役】全部 %d 项均有接手。" % len(items))
        plans.append((plan, False))

    if plans:
        verb = "干跑（不落盘）" if a.dry_run else "实写"
        out("")
        out("== 退役补丁（%s）==" % verb)
        for plan, draft in plans:
            tag = "草案·被阻塞（不落盘）" if draft else "补丁"
            out("")
            out("--- %s  [%s] 删除 items 第 %d–%d 行，追加到 retired: 末尾 ---"
                % (rel(plan["path"]), tag, plan["start"], plan["end"]))
            for ln in plan["block"]:
                out("  + %s" % ln)

    out("")
    if blockers:
        out("== 阻塞清单 ==")
        for old, blocked in blockers:
            out("  %s：缺 %d 项" % (old, len(blocked)))
            for label, body in blocked:
                out("    - %s「%s」" % (label, body))
    if errors:
        out("== 错误 ==")
        for old, err in errors:
            out("  %s：%s" % (old, err))

    if blockers:
        out("结论：不许退役（%d 条旧条有未被接手的项）；其余全部接手的旧条方可按补丁退役。"
            % len(blockers))
    elif errors:
        out("结论：有错误，未生成完整补丁；先修错误。")
    else:
        out("结论：全部接手，可退役 %d 条旧条。" % len(plans))

    if a.dry_run:
        out("[干跑] 未修改任何文件；确认无误后去掉 --dry-run 落盘。")
        return 4 if blockers else (9 if errors else 0)

    real = [(p, d) for p, d in plans if not d]
    if not real:
        out("没有可落盘的退役补丁（全部被阻塞）。")
        return 4 if blockers else 9

    ts = time.strftime("%Y%m%d_%H%M%S")
    backups = []
    os.makedirs(OUT_DIR, exist_ok=True)
    for plan, _d in real:
        bak = os.path.join(OUT_DIR, "_replace_bak_%s_%s"
                           % (ts, re.sub(r"[\\/]", "_", rel(plan["path"]))))
        shutil.copyfile(plan["path"], bak)
        backups.append((plan["path"], bak))
        with open(plan["path"], "w", encoding="utf-8", newline="") as f:
            f.write(plan["text"])
    out("")
    out("备份：%s" % "、".join(rel(b) for _p, b in backups))

    def rollback(reason, code):
        for path_, bak in backups:
            shutil.copyfile(bak, path_)
        print("\n【失败】%s —— 已从备份回滚 %d 个层文件" % (reason, len(backups)))
        rc = subprocess.run([sys.executable, "build_packs.py", "--ruleset", rs_dir],
                            cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        print("  回滚后重建 packs：exit %d" % rc.returncode)
        if rc.returncode != 0:
            print((rc.stdout or "") + (rc.stderr or ""))
        return code

    bp = subprocess.run([sys.executable, "build_packs.py", "--ruleset", rs_dir],
                        cwd=ROOT, capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    print("\nbuild_packs --ruleset %s → exit %d" % (rel(rs_dir), bp.returncode))
    if bp.returncode != 0:
        print((bp.stdout or "") + (bp.stderr or ""))
        return rollback("build_packs 失败", 10)

    sc = subprocess.run([sys.executable, "selfcheck.py"], cwd=ROOT,
                        capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    print("selfcheck.py → exit %d" % sc.returncode)
    if sc.returncode != 0:
        tail = "\n".join((sc.stdout or "").strip().splitlines()[-12:])
        print(tail)
        print("  注：selfcheck 断言的是**默认集**基线；写默认集本身会顶到这条基线，"
              "正确用法是先 cp 一份新集再 replace。")
        return rollback("selfcheck 未通过", 10)

    out("")
    out("== 完成 ==")
    out("退役 %d 条旧判据：" % len(real))
    for plan, _d in real:
        out("  %s → retired:（被 %s 替换）" % (rel(plan["path"]), "、".join(plan["takers"])))
    return 4 if blockers else 0


# ---------------------------------------------------------------- ai（需求单 → 模型 → 落盘）

# 单次交给模型的字符上限。judge.py 里 MAX_FILE_CHARS=200000 是判据包的硬上限，
# 需求单体量更大（h3-prompt-writing 的抽取单 112271 字符 / 255732 B），所以实跑时
# 只在本进程把 judge.MAX_FILE_CHARS 临时抬到这个数——不改 judge.py 一行。
AI_MAX_CHARS = 400000
AI_REASONINGS = ("high", "medium", "low")
AI_DEFAULT_REASONING = "medium"      # low 在判据包的实测里全面劣于 medium，这里只作应急
# 需求单必须自带的作答格式声明：没有它，模型只能自由发挥，落盘结果没法交 apply
AI_FORMAT_MARKS = ("## 输出格式", "yaml 片段")
AI_NEXT_STEP = "【下一步】结果需人审；确认后转成 yaml 片段交 apply（--dry-run 先看）。"

# 形态闸：模型返回「工具调用原文 / 空壳 / 与需求单要求的形态一个都不沾」时，答案不得落盘。
# 只拦「明显不是答案」的情形，不判内容对错（那是人审与 lint/apply 的事）。
AI_SHAPE_TOOL_MARKS = ("<｜｜DSML｜｜", "invoke name=", "<function_calls", "antml:invoke")
AI_SHAPE_MIN_CHARS = 50
AI_SHAPE_GATE_LINE = "【形态闸】模型返回了工具调用而非答案；需求单必须自带正文，模型不应去读文件。"


def ai_shape_fail(answer, req_text):
    """落盘前判形态：命中返回失败原因，否则返回 None。

    四条（按任务口径逐字实现）：
      1 含工具调用标记（DeepSeek DSML / invoke name= / function_calls / antml:invoke）
      2 去空白后不足 50 字
      3 需求单要 yaml（`yaml 片段` 或 `- id:`）但回答既无 `id:` 也无 `yaml`
      4 需求单要节分类（含 `写法` 与 `分类`）但回答既无 `写法` 也无 `操作`
    """
    ans = answer or ""
    for mk in AI_SHAPE_TOOL_MARKS:
        if mk in ans:
            return "含工具调用标记「%s」" % mk
    tight = len(re.sub(r"\s+", "", ans))
    if tight < AI_SHAPE_MIN_CHARS:
        return "去空白后仅 %d 字（下限 %d）" % (tight, AI_SHAPE_MIN_CHARS)
    asks_yaml = ("yaml 片段" in req_text) or ("严格按 yaml" in req_text)
    asks_table = ("严格按表" in req_text) or ("| 结论 |" in req_text) or ("| # | id |" in req_text)
    if asks_yaml or (("- id:" in req_text) and not asks_table):
        if "id:" not in ans and "yaml" not in ans:
            return "需求单要求 yaml 片段，回答里既无 `id:` 也无 `yaml`"
    if ("写法" in req_text and "分类" in req_text):
        if "写法" not in ans and "操作" not in ans:
            return "需求单要求逐节分类，回答里既无 `写法` 也无 `操作`"
    return None


def ai_tag(req_path):
    """调用 tag：文件名去扩展名 + 时间（judge 用它命名 out/requests/prompt_<tag>.txt）。"""
    stem = os.path.splitext(os.path.basename(req_path))[0]
    return "%s_%s" % (stem, time.strftime("%Y%m%d_%H%M%S"))


def ai_out_path(a):
    """输出路径：--out 优先；缺省＝需求单同目录 `<名>_结果.md`。"""
    if a.out:
        return os.path.abspath(a.out)
    return os.path.splitext(os.path.abspath(a.request))[0] + "_结果.md"


def ai_prompt_dir(a):
    """留底目录（送模原文 prompt_<tag>.txt 落哪）：跟本次批的 `--out` 走。

    `--out` 通常指到批次目录里的结果文件，留底就该和同批的需求单/结果/回执待在一起；
    没给 `--out` 时保持旧行为，仍落 OUT_DIR（out/requests/ 根），归档路径不变。
    """
    if a.out:
        return os.path.dirname(os.path.abspath(a.out))
    return OUT_DIR


def ai_prompt_file(tag, directory=None):
    """judge 文件通道的留底路径（过程件）。directory 缺省＝OUT_DIR。"""
    return os.path.join(directory or OUT_DIR, "prompt_%s.txt" % tag)


# ai 通道固定追加的开关：--safe-mode 禁插件（否则 judgment-nudge 在 pre_llm_call
# 把需求单正文当用户判断塞进下一轮上下文，模型会去调 terminal 处理积压，回答变工具调用）。
# 代价：--safe-mode 隐含 --ignore-user-config，profile 里的默认 model/provider 不再读，
# hermes 会报「read no profile default: pass --model explicitly」——必须显式点名渠道。
# 换渠道时用环境变量覆盖，不改代码。
AI_SAFE_PROVIDER = os.environ.get("PROMPTGATE_AI_PROVIDER") or "deepseek"
AI_SAFE_MODEL = os.environ.get("PROMPTGATE_AI_MODEL") or "deepseek-flash"
AI_EXTRA_FLAGS = ["--safe-mode", "--provider", AI_SAFE_PROVIDER, "-m", AI_SAFE_MODEL]


def ai_cmd_shape(qpath, reasoning, extra_flags=None):
    """与 judge._call_judge_file 的实际命令行逐字同形（dry-run 用它给人看，不执行）。"""
    flags = AI_EXTRA_FLAGS if extra_flags is None else extra_flags
    return ("hermes chat --query-file %s --oneshot -Q --format stream-json "
            "--reasoning %s --skills \"\" -t \"\" --ignore-rules%s"
            % (rel(qpath), reasoning,
               (" " + " ".join(flags)) if flags else ""))


def ai_write_err(out_path, reason, elapsed=0.0, usage=None, partial=""):
    """失败时把证据写 `<out>.err.txt`（答案文件本身不写，免得半截答案被当成品）。"""
    p = out_path + ".err.txt"
    lines = ["<!-- ai 调用失败，未产生答案文件 -->",
             "<!-- 时间：%s -->" % time.strftime("%Y-%m-%d %H:%M:%S"),
             "<!-- 原因：%s -->" % str(reason).replace("-->", "-- >"),
             "<!-- 耗时：%.1f s -->" % elapsed]
    if usage:
        pin = int(usage.get("input_tokens") or 0)
        pout = int(usage.get("output_tokens") or 0)
        lines.append("<!-- tokens：in %d / out %d / total %d -->" % (pin, pout, pin + pout))
    body = (partial or "").strip()
    if body:
        lines += ["", "--- 模型已返回的正文（未通过校验，仅供参考）---", body]
    write_text(p, "\n".join(lines) + "\n")
    return p


def _parse_exclude_ids(s):
    """`--exclude` 的逗号分隔 id → 去空列表（中英文逗号都认）。"""
    if not s:
        return []
    return [x.strip() for x in s.replace("，", ",").split(",") if x.strip()]


REPLACE_SECTION_HEAD = "## 本轮 replace 名单（若为空则忽略）"


def ai_apply_excludes(text, ids):
    """把需求单「现有判据」清单里 ids 剔除，并在清单后插入「本轮 replace 名单」段。

    只识别 `- 现有判据：N 条` 之后、下一个 `## ` 标题之前的编号条目 `N. `id`｜…`。
    → (new_text, removed_ids, missing_ids, old_n, new_n)。找不到清单块时原样返回并全标 missing。
    """
    ids = [x for x in ids if x]
    if not ids:
        return text, [], [], None, None
    lines = text.split("\n")
    count_re = re.compile(r"^(-\s*现有判据：)(\d+)(\s*条)")
    start = None
    m_start = None
    for i, ln in enumerate(lines):
        m = count_re.match(ln)
        if m:
            start = i
            m_start = m
            break
    if start is None or m_start is None:
        return text, [], list(ids), None, None
    old_n = int(m_start.group(2))
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith("## "):
            end = j
            break
    entry_re = re.compile(r"^(\s*)(\d+)\.\s+(.*)$")
    kept, removed, num = [], [], 0
    for ln in lines[start + 1:end]:
        m = entry_re.match(ln)
        if m:
            idm = re.match(r"`([^`]+)`", m.group(3))
            if idm:
                ident = idm.group(1)
                if ident in ids:
                    removed.append(ident)
                    continue
                num += 1
                ln = "%s%d. %s" % (m.group(1), num, m.group(3))
        kept.append(ln)
    missing = [x for x in ids if x not in removed]
    m = m_start
    new_count_line = "%s%d%s" % (m.group(1), num, m.group(3))
    section = [REPLACE_SECTION_HEAD, "",
               "下列旧判据本轮将被拆解退役，**不参与同判法比对**，也不得作为“不收”的理由：", ""]
    section += ["- %s" % x for x in ids]
    section += ["",
                "此时同判法列填 `—（名单内旧条不参与比对）`。覆盖核验由 replace 子命令完成（逐项核接手），不在本复核里判。",
                ""]
    new_lines = lines[:start] + [new_count_line] + kept + section + lines[end:]
    return "\n".join(new_lines), removed, missing, old_n, num


def cmd_ai(a):
    req = a.request
    if not os.path.isfile(req):
        die_not_found("需求单不存在：%s" % req)

    text = read_text(req)
    if not text.strip():
        print("【需求单为空】%s（0 个非空白字符）。" % rel(req))
        print("  先用 survey / extract 出一份需求单；ai 只送单，不会替你补内容。")
        return 2

    if not [m for m in AI_FORMAT_MARKS if m in text]:
        print("【不像需求单】%s 里既没有「## 输出格式」，也没有「yaml 片段」字样。" % rel(req))
        print("  判定依据：需求单必须自带作答格式声明，否则模型只能自由发挥，结果没法交 apply。")
        print("  改法：用 survey / extract 生成的成品需求单（prompts/intake/t01–t03）再来跑。")
        return 2

    is_t04 = bool(re.search(r"^  _review_key: [0-9a-f]{64}$", text, re.M))
    ex_ids = _parse_exclude_ids(getattr(a, "exclude", None))
    if ex_ids and is_t04:
        die_bad_arg("带指纹的 t04 准入复核不接受 --exclude；退役覆盖分析不能跳过当前活判据")
    if ex_ids:
        text, ex_removed, ex_missing, ex_old_n, ex_new_n = ai_apply_excludes(text, ex_ids)
        ex_path = os.path.splitext(os.path.abspath(req))[0] + "_exclude.md"
        print("本轮 replace 名单：排除 %s（现有判据 %s→%s 条）"
              % ("、".join(ex_removed) or "无", ex_old_n if ex_old_n is not None else "?",
                 ex_new_n if ex_new_n is not None else "?"))
        if ex_missing:
            print("  【警告】清单里找不到这些 id（未剔除）：%s" % "、".join(ex_missing))
        if a.dry_run:
            print("去名单需求单（干跑不写）：%s" % rel(ex_path))
        else:
            write_text(ex_path, text)
            print("去名单需求单：%s" % rel(ex_path))
        if not ex_removed:
            print("  【警告】没有一个 id 被剔除，送出的仍是原清单。")

    max_chars = a.max_chars if a.max_chars else AI_MAX_CHARS
    if max_chars < 1:
        die_bad_arg("--max-chars 必须是正整数（给的是 %d）" % max_chars)

    n_chars, n_bytes = len(text), byte_len(text)
    reasoning = a.reasoning or AI_DEFAULT_REASONING
    out_path = ai_out_path(a)
    if os.path.abspath(out_path) == os.path.abspath(req):
        die_bad_arg("--out 指到了需求单自己（%s），会覆盖输入；换一个输出路径" % rel(req))

    if n_chars > max_chars:
        print("【超长】需求单 %d 字符（%d B），上限 %d 字符 —— 超 %d 字符。"
              % (n_chars, n_bytes, max_chars, n_chars - max_chars))
        print("  建议：按节拆分需求单 —— `python skill_intake.py extract <技能目录> --sections 1,3,5` "
              "出小单后分别 ai，再把结果合起来；")
        print("        也可以把确属操作的节从白名单里去掉后重出（节清单见 out/requests/*_01_节清单.md）。")
        print("  注：上限按**字符**计（与 judge.MAX_FILE_CHARS 同口径），不是字节——中文 UTF-8 一字 3 字节。")
        return 2

    tag = ai_tag(req)

    if a.dry_run:
        print("需求单：%s" % rel(req))
        print("字符数：%d 字符（文件 %d B）；上限 %d 字符 —— 未超" % (n_chars, n_bytes, max_chars))
        print("模型档位：--reasoning %s（缺省 %s；可选 %s）"
              % (reasoning, AI_DEFAULT_REASONING, "/".join(AI_REASONINGS)))
        print("输出：%s" % rel(out_path))
        print("留底：%s（喂给模型的原文，过程件；%s）"
              % (rel(ai_prompt_file(tag, ai_prompt_dir(a))),
                 "跟随 --out 的批次目录" if a.out else "未给 --out，仍落 out/requests 根"))
        print("将执行（本次不执行）：")
        print("  " + ai_cmd_shape(ai_prompt_file(tag, ai_prompt_dir(a)), reasoning))
        print("  注：末尾 --safe-mode = 禁插件，防 judgment-nudge 把需求单正文当用户判断注入上下文。")
        print("[干跑] 未调用 AI、未写任何文件；确认后去掉 --dry-run 实跑。")
        return 0

    print("需求单：%s" % rel(req))
    print("字符 %d（%d B），上限 %d；档位 --reasoning %s" % (n_chars, n_bytes, max_chars, reasoning))
    print("输出：%s" % rel(out_path))
    print("调用中…（tag=%s；本进程把 judge.MAX_FILE_CHARS 临时抬到 %d 字符，只动上限、不改 judge.py）"
          % (tag, max_chars))

    try:
        import judge
    except Exception as e:
        reason = "import judge 失败：%s: %s" % (type(e).__name__, e)
        print("【%s】—— AI 通道不可用（先确认工具目录完整、pyyaml 已装）" % reason)
        print("证据：%s" % rel(ai_write_err(out_path, reason)))
        return 11

    judge.MAX_FILE_CHARS = max_chars      # 运行期覆盖：只影响本次进程
    # 过程件落哪：--out 给了就跟着那批的目录（需求单/结果/回执同处），否则仍落 out/requests/
    prompt_dir = ai_prompt_dir(a)
    judge.OUT_DIR = prompt_dir            # judge 用它拼 prompt_<tag>.txt；目录不存在会自建
    print("留底：%s" % rel(ai_prompt_file(tag, prompt_dir)))

    answer, usage, elapsed, err = judge._call_judge_file(text, tag, reasoning,
                                                         extra_flags=AI_EXTRA_FLAGS)

    pin = int((usage or {}).get("input_tokens") or 0)
    pout = int((usage or {}).get("output_tokens") or 0)
    tot = pin + pout

    if err:
        print("\n【AI 调用失败】%s" % err)
        print("耗时 %.1f s；tokens in %d / out %d / total %d（错误路径，usage 可能为 0）"
              % (elapsed, pin, pout, tot))
        print("答案文件未写；证据：%s" % rel(ai_write_err(out_path, err, elapsed, usage, answer)))
        return 11

    if not (answer or "").strip():
        reason = "空回答（模型返回 0 个非空白字符）"
        print("\n【%s】%s" % (reason, "耗时 %.1f s" % elapsed))
        print("答案文件未写；证据：%s" % rel(ai_write_err(out_path, reason, elapsed, usage)))
        return 11

    shape_bad = ai_shape_fail(answer, text)
    if shape_bad:
        print("\n" + AI_SHAPE_GATE_LINE)
        print("  命中：%s" % shape_bad)
        print("耗时 %.1f s；tokens：in %d / out %d / total %d" % (elapsed, pin, pout, tot))
        print("答案文件未写（不落半截/非答案）；证据：%s"
              % rel(ai_write_err(out_path, "形态闸：" + shape_bad, elapsed, usage, answer)))
        return 11

    # t02 落盘闸：答案是条款 yaml 片段时，先核 ask/fail_hint 的数字是否都在 source 行里。
    # 命中即拒写（不落盘）——不把缺出处的数字带进后续 t03/t04。
    clause_items = yaml_items_from_text(answer)
    if clause_items:
        hits = ask_number_violations({it["id"]: it for it in clause_items}, fail_hint_mode="strict")
        if hits:
            print("\n【t02 落盘闸·拒写】答案里的数字在所引 source 行找不到：")
            for h in hits:
                print("  %s · %s · 缺「%s」 · source %s"
                      % (h["id"], h["field"], h["token"], h["source"]))
            print("耗时 %.1f s；tokens：in %d / out %d / total %d" % (elapsed, pin, pout, tot))
            print("答案文件未写（%s）；修好 ask/fail_hint 的数字后重跑。" % rel(out_path))
            return 2

    header = [
        "<!-- 来源需求单：%s -->" % rel(os.path.abspath(req)),
        "<!-- 时间：%s -->" % time.strftime("%Y-%m-%d %H:%M:%S"),
        "<!-- tokens：in %d / out %d / total %d（reasoning %s） -->" % (pin, pout, tot, reasoning),
    ]
    is_t03 = bool(T03_ROUND.match(text))
    if is_t03:
        header.append("<!-- 送审 SHA256：%s -->" % text_sha(text))
    next_step = ("【下一步】保留本份结果，和同轮其他分片一起交 apply --dry-run 对账。"
                 if is_t03 or is_t04 else AI_NEXT_STEP)
    body = "\n".join(header) + "\n\n" + answer.strip() + "\n\n" + next_step + "\n"
    n_out = write_text(out_path, body)

    print("\n== 完成 ==")
    print("耗时：%.1f s" % elapsed)
    print("tokens：in %d / out %d / total %d" % (pin, pout, tot))
    print("输出：%s（%d B）" % (rel(out_path), n_out))
    print("留底：%s（喂给模型的原文）" % rel(ai_prompt_file(tag, prompt_dir)))
    print(next_step)
    return 0


# ---------------------------------------------------------------- status

# 六阶段固定顺序：--all 的列序、单技能的逐行输出、下一个动作都按这张表取
STATUS_STAGES = [("S1", "节清单"), ("S2", "节分类"), ("S3", "抽取单"),
                 ("S4", "条款清单"), ("S5", "裁决"), ("S6", "过闸")]
ST_OK, ST_NO = "✅", "—"

# S2「已标注」的证据口径：分类列填了 写法／操作／不确定，或出现「## 分类结果」节、
# `写法 N／操作 N` 汇总行。不按「文件里出现『写法』二字」判——survey 生成的需求单
# 正文里满是「写法」「操作」（t01 模板的判定口径就写在里面），照字面判会把每个
# 刚跑完 survey 的技能误报成已分类。
S2_SECTION_RE = re.compile(r"^#{2,4}\s*分类结果")
S2_SUM_RE = re.compile(r"写法\s*\d+\s*[／/].{0,12}操作\s*\d+")

# 只用来构造「source 为空」的引用占位（与 lint_ruleset 同形），不替代 check_sources
CITE_EMPTY = {"path": "", "lines": "", "quote": None, "status": "unparsable",
              "file": None, "lineno": 0, "actual": "", "where": 0,
              "why": "source 为空", "over": False}


def skills_root():
    return os.path.join(ROOT, "skills")


def discover_skills():
    """skills/ 下每个含 SKILL.md 的子目录＝一个技能，名称取目录名（＝ survey 的 label）。"""
    base = skills_root()
    if not os.path.isdir(base):
        die_not_found("技能根目录不存在：%s（技能 ＝ skills/ 下含 SKILL.md 的子目录）" % rel(base))
    return [d for d in sorted(os.listdir(base))
            if os.path.isfile(os.path.join(base, d, "SKILL.md"))]


def s2_marks(lines):
    """→ (分类列已标行数, 有「分类结果」节, 有汇总行)。"""
    n = 0
    for ln in lines:
        if not ln.strip().startswith("|"):
            continue
        cells = split_row(ln)
        if cells and re.fullmatch(r"\d+", cells[0]) and \
                any(c in ("写法", "操作", "不确定") for c in cells[1:]):
            n += 1
    return (n,
            any(S2_SECTION_RE.match(ln.strip()) for ln in lines),
            any(S2_SUM_RE.search(ln) for ln in lines))


def s2_wcoa(ln):
    """一行若是 `| 序号 | … | 写法/操作 | … |` 表行，→ ("写法"|"操作"|None)。"""
    if not ln.strip().startswith("|"):
        return None
    cells = split_row(ln)
    if not (cells and re.fullmatch(r"\d+", cells[0])):
        return None
    for c in cells[1:]:
        if c in ("写法", "操作"):
            return c
    return None


def s2_class_files(label):
    """独立分类结果文件：`<技能>_01_分类结果*.md`（AI 在单独文件里出的分类表）。

    → (路径, 写法行数, 操作行数)；无文件、或解析不出任何带 写法/操作 的序号行 → None。
    与 S1 内嵌「## 分类结果」节二选一即代表 S2 完成；口径同 s2_marks：只认
    「| 序号 | … | 写法/操作 |」这种表行，不照字面数正文里的「写法」二字。
    """
    if not os.path.isdir(OUT_DIR):
        return None
    pat = re.compile(r"^%s_01_分类结果.*\.md$" % re.escape(label))
    cands = [os.path.join(OUT_DIR, n) for n in sorted(os.listdir(OUT_DIR)) if pat.match(n)]
    if not cands:
        return None
    best = max(cands, key=os.path.getmtime)
    n_w = n_o = 0
    for ln in read_lines(best):
        cls = s2_wcoa(ln)
        if cls == "写法":
            n_w += 1
        elif cls == "操作":
            n_o += 1
    if not (n_w or n_o):
        return None
    return best, n_w, n_o


def verdict_fill(path):
    """裁决表「判定」列已填行数 / 数据行数（只认含「新条款 id/新条 id」「判定」的候选对表）。"""
    tables = parse_tables(read_lines(path))
    t = find_table(tables, ["新条款 id", "判定"]) or find_table(tables, ["新条 id", "判定"])
    if not t:
        return 0, 0
    cn = col(t, "新条款 id")
    if cn < 0:
        cn = col(t, "新条 id")
    cv = col(t, "判定")
    if cn < 0 or cv < 0:
        return 0, 0
    filled = total = 0
    for _lineno, cells in t["rows"]:
        if len(cells) <= max(cn, cv) or not cells[cn].strip():
            continue
        total += 1
        if norm_verdict(cells[cv]) != "未判":
            filled += 1
    return filled, total


def s5_result_files(label):
    """裁决结果（AI 已填好「判定」的答案表）：`<名>_03_裁决结果.md`、`_v2`/`_v3`、分批 `_v2_01`。

    同一版本若同时有合并版（无 `_NN` 批次号）与分批版，用合并版、不双算；不同版本按写入时间取最新。
    S5 的完成判定扩到认这类文件——它的「判定」列是真填好的，比空的请求表更能代表裁决进度。
    返回一个版本的文件列表（＝一组），无则 []。
    """
    if not os.path.isdir(OUT_DIR):
        return []
    pat = re.compile(r"^%s_03_裁决结果(?P<ver>_v\d+)?(?P<batch>_\d+)?\.md$" % re.escape(label))
    by_ver = {}   # ver -> {"full": path or None, "batch": [paths]}
    for n in sorted(os.listdir(OUT_DIR)):
        m = pat.match(n)
        if not m:
            continue
        ver = m.group("ver") or ""
        p = os.path.join(OUT_DIR, n)
        slot = by_ver.setdefault(ver, {"full": None, "batch": []})
        if m.group("batch"):
            slot["batch"].append(p)
        else:
            slot["full"] = p
    if not by_ver:
        return []
    versions = []
    for _ver, slot in by_ver.items():
        files = [slot["full"]] if slot["full"] else sorted(slot["batch"])
        files = [f for f in files if f]
        if files:
            versions.append(files)
    if not versions:
        return []
    return max(versions, key=lambda fs: max(os.path.getmtime(p) for p in fs))


def s5_files(label):
    """裁决表路径列表：dups 分批时是 `<技能>_03_裁决_01.md`、`_02.md`…，不分批是 `<技能>_03_裁决.md`。

    无前缀那个是 dups 在清单名不合 `<名>_0N_...` 约定时落的，可能是别的技能的产物，
    照文件名认会把别人的表算到这家头上——须表头点名本技能才认。

    三种候选同时存在时取**最新写入**的那一组：换了候选口径（例如从「同层 35 对」改成
    「全层分批」）会留下旧文件，按固定优先级读会把上一轮的表当成这一轮的进度。
    另加「裁决结果」一组（AI 填好的答案表，见 s5_result_files）：哪组最新就用哪组。
    """
    sets = []
    own = os.path.join(OUT_DIR, "%s_03_裁决.md" % label)
    if os.path.isfile(own):
        sets.append([own])
    if os.path.isdir(OUT_DIR):
        pat = re.compile(r"^%s_03_裁决_\d+\.md$" % re.escape(label))
        batch = [os.path.join(OUT_DIR, n) for n in sorted(os.listdir(OUT_DIR)) if pat.match(n)]
        if batch:
            sets.append(batch)
    bare = os.path.join(OUT_DIR, "_03_裁决.md")
    if os.path.isfile(bare):
        head = "\n".join(read_lines(bare)[:3])
        m = re.search(r"·\s*([A-Za-z0-9_.\-]+)\s*$", head, re.M)
        if not m or m.group(1) == label:
            sets.append([bare])
    result = s5_result_files(label)
    if result:
        sets.append(result)
    if not sets:
        return []
    return max(sets, key=lambda fs: max(os.path.getmtime(p) for p in fs))


def s5_file(label):
    files = s5_files(label)
    return files[0] if files else None


def gate_yaml(path):
    """对条款 yaml 片段逐条跑 lint 的四道门槛（gate1/3/4/5 ＋ id 撞默认集）。

    与 lint --ruleset 同一套函数（scan_source/gate1/gate3/gate4/gate5、load_ruleset），
    现场调用、不经 subprocess（status 不写盘，也不该起子进程）。返回 dict：
      {ok, total, npass, fails[], ruleset, error}
    """
    res = {"ok": False, "total": 0, "npass": 0, "fails": [], "ruleset": "", "error": ""}
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):     # load_fragment 格式错时自己会 print
            items, _note = load_fragment(path)
    except SystemExit:
        res["error"] = "yaml 解析失败（%s）" % (buf.getvalue().strip() or "格式不合")
        return res

    rs_name = os.environ.get("PROMPTGATE_RULESET") or DEDUPE_RULESET
    rs_dir = rs_name if os.path.isabs(rs_name) else os.path.join(ROOT, rs_name)
    res["ruleset"] = rel(rs_dir)
    existing = set()
    if os.path.isdir(rs_dir):
        existing = {r["id"] for r in load_ruleset(rs_dir)}
    else:
        res["fails"].append("默认规则集不存在：%s" % rel(rs_dir))

    for i, it in enumerate(items, 1):
        if not isinstance(it, dict):
            res["fails"].append("#%d 不是键值条（实际是 %s）" % (i, type(it).__name__))
            continue
        ident = str(it.get("id") or "").strip()
        src = str(it.get("source") or "").strip()
        cites = scan_source(src)[0] if src else [dict(CITE_EMPTY)]
        g1, why1 = gate1(cites)
        g3, why3 = gate3(it)
        g4, why4, _k4 = gate4(it)
        g5, why5, _k5 = gate5(it)
        probs = [x for x in (why1, why3, why4, why5) if x]
        if ident and ident in existing:
            probs.append("id 撞默认集：%s" % ident)
        if probs:
            res["fails"].append("%s：%s" % (ident or "#%d" % i, "；".join(probs)))
        else:
            res["npass"] += 1
    res["total"] = len(items)
    res["ok"] = bool(items) and not res["fails"]
    if not items and not res["fails"]:
        res["fails"].append("片段里没有条目")
    return res


def count_fragment(path):
    """数条款片段里的条目 → (条数, 错误串)。格式错不炸进程（status 只读，不该 exit 9）。"""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):     # load_fragment 格式错时自己会 print，然后 exit
            items, _note = load_fragment(path)
    except SystemExit:
        return 0, (buf.getvalue().strip() or "格式不合")
    return len(items), ""


def clause_files(label):
    """条款文件的唯一解析处：按优先级返回**实际存在**的条款文件（可能 0–3 个）。

    顺序：out/requests/<名>_02_条款.yaml（新命名）→ out/requests/<名>_条款.yaml（老命名）
          → docs/条款清单_<名>.md（md 清单，仅供人看）。
    S4 取首个可用项当「条款清单」；S5 的 dups 命令指向首项；S6 取其中 yaml 过闸。
    各阶段一律调本函数取路径，禁止再各自拼 `%s_条款.yaml` 之类的文件名——命名一改，
    拼错的地方就会静默当成「文件不存在」。
    """
    cands = [
        os.path.join(OUT_DIR, "%s_02_条款.yaml" % label),
        os.path.join(OUT_DIR, "%s_条款.yaml" % label),
        os.path.join(ROOT, "docs", "条款清单_%s.md" % label),
    ]
    return [p for p in cands if os.path.isfile(p)]


def clause_yaml(label):
    """clause_files 里第一个 yaml/.yml（优先级最高者），没有返回 None。"""
    for p in clause_files(label):
        if p.lower().endswith((".yaml", ".yml")):
            return p
    return None


def clause_md(label):
    """clause_files 里第一个 .md，没有返回 None。"""
    for p in clause_files(label):
        if p.lower().endswith(".md"):
            return p
    return None


def stage_status(label):
    """六阶段判定（纯读文件，不跑 AI、不写盘）→ 每阶段一条 dict。

    字段：no/name/state(done|na|todo)/file(绝对或 None)/size/detail/action
    state：done 已完成 · na 不适用（既无 yaml 也无 md 条款文件）· todo 未完成
    条款文件（S4/S5/S6）统一走 clause_files()，不在此处拼文件名。
    """
    f1 = os.path.join(OUT_DIR, "%s_01_节清单.md" % label)
    f3 = os.path.join(OUT_DIR, "%s_02_抽取.md" % label)
    cl_files = clause_files(label)          # 条款文件唯一来源：yaml 优先，md 兜底
    res = []

    # ── S1 节清单：文件在，且含 ≥3 行以 `| ` 开头的表行
    s1 = {"no": "S1", "name": "节清单", "state": "todo", "file": None, "size": "—",
          "detail": "文件不存在；survey 未跑",
          "action": "python skill_intake.py survey skills/%s" % label}
    if os.path.isfile(f1):
        lines = read_lines(f1)
        n = sum(1 for ln in lines if ln.startswith("| "))
        tsec = find_table(parse_tables(lines), ["序号", "层级"])
        n_sec = len(tsec["rows"]) if tsec else 0
        s1.update(file=f1, size="%d B / %d 行" % (os.path.getsize(f1), len(lines)))
        if n >= 3:
            s1.update(state="done",
                      detail="节表 %d 行（全文件表格行 %d 行）" % (n_sec, n))
        else:
            s1["detail"] = "表格行只有 %d 行（< 3）；需重跑 survey" % n
    res.append(s1)

    # ── S2 节分类：S1 内嵌「## 分类结果」节，或独立的 `<技能>_01_分类结果*.md`，两者都认
    s2 = {"no": "S2", "name": "节分类", "state": "todo", "file": None, "size": "—",
          "detail": "待 S1（节清单还没有）",
          "action": "待人工/AI：在 out/requests/%s_01_节清单.md 末尾追加「## 分类结果（AI 填）」表，"
                    "逐节标 写法／操作／不确定" % label}
    if os.path.isfile(f1):
        cells, has_sec, has_sum = s2_marks(read_lines(f1))
        if cells or has_sec or has_sum:
            s2.update(state="done", file=f1,
                      size="%d B / %d 行" % (os.path.getsize(f1), len(read_lines(f1))),
                      detail="分类列已标 %d 行%s%s" % (
                          cells, "；有「分类结果」节" if has_sec else "",
                          "；有汇总行" if has_sum else ""))
        else:
            s2["detail"] = "未见 写法/操作 标注（无「## 分类结果」表，分类列空）"
    # 独立分类文件通路：内嵌节没判到完成时，再看 out/requests/<技能>_01_分类结果*.md
    if s2["state"] != "done":
        hit = s2_class_files(label)
        if hit:
            p, n_w, n_o = hit
            s2.update(state="done", file=p,
                      size="%d B / %d 行" % (os.path.getsize(p), len(read_lines(p))),
                      detail="独立分类文件：%s（写法 %d／操作 %d）"
                             % (os.path.basename(p), n_w, n_o))
    res.append(s2)

    # ── S3 抽取单
    s3 = {"no": "S3", "name": "抽取单", "state": "todo", "file": None, "size": "—",
          "detail": "文件不存在；extract 未跑",
          "action": "python skill_intake.py extract skills/%s --sections 1,3,5 "
                    "（节号取 S2 里标为写法的节）" % label}
    if os.path.isfile(f3):
        n3 = len(read_lines(f3))
        s3.update(state="done", file=f3,
                  size="%d B / %d 行" % (os.path.getsize(f3), n3),
                  detail="抽取单 %.0f KB" % (os.path.getsize(f3) / 1024.0))
    res.append(s3)

    # ── S4 条款清单（条款 yaml 为主；md 清单可选，二者任一即算完成）
    s4 = {"no": "S4", "name": "条款清单", "state": "todo", "file": None, "size": "—",
          "detail": "两处都没有：out/requests/%s_02_条款.yaml ／ docs/条款清单_%s.md" % (label, label),
          "action": "待人工/AI：跑 t02 产 out/requests/%s_02_条款.yaml"
                    "（能解析出 ≥1 条即算完成；md 清单可选）" % label}
    n4_err = ""
    for cand in cl_files:                        # 按 clause_files 优先级：yaml 先，md 后
        if not cand.lower().endswith((".yaml", ".yml")):
            continue
        n4, n4_err = count_fragment(cand)
        if n4 >= 1:
            s4.update(state="done", file=cand,
                      size="%d B / %d 行" % (os.path.getsize(cand), len(read_lines(cand))),
                      detail="条款片段 %s（%d 条）" % (os.path.basename(cand), n4))
            break
        if not n4_err:
            n4_err = "%s 里 0 条" % os.path.basename(cand)
    if s4["state"] != "done":
        for cand in cl_files:
            if not cand.lower().endswith(".md"):
                continue
            # md 清单老通路：老技能只有这份也算完成，但已不作为新流程必需
            s4.update(state="done", file=cand,
                      size="%d B / %d 行" % (os.path.getsize(cand), len(read_lines(cand))),
                      detail="条款清单 md（仅供人看；入库以 yaml 为准）")
            break
    if s4["state"] != "done" and n4_err:
        s4["detail"] = "条款片段解析不出条目：%s" % n4_err
        s4["action"] = ("待人工：修 out/requests/%s_02_条款.yaml（顶层须是 yaml 列表、≥1 条）"
                        % label)
    res.append(s4)

    # ── S5 裁决：表在，且含「同判法」或「不同判法」
    s5_clause = cl_files[0] if cl_files else None
    s5_action = ("python skill_intake.py dups %s  →  再交 AI/人填「判定」列"
                 % rel(s5_clause)) if s5_clause else \
                "先完成 S4 产条款（out/requests/%s_02_条款.yaml），再 dups 出裁决表" % label
    s5 = {"no": "S5", "name": "裁决", "state": "todo", "file": None, "size": "—",
          "detail": "无裁决表（out/requests/_03_裁决.md 也没有点名本技能的）",
          "action": s5_action}
    f5s = s5_files(label)
    if f5s:
        text = "\n".join("\n".join(read_lines(p)) for p in f5s)
        has_kw = any(k in text for k in ("同判法", "包含", "重叠但独立", "不同判法"))
        filled = total = 0
        for p in f5s:
            f_, t_ = verdict_fill(p)
            filled += f_
            total += t_
        n_bytes = sum(os.path.getsize(p) for p in f5s)
        n_lines = sum(len(read_lines(p)) for p in f5s)
        s5.update(file=(f5s[0] if len(f5s) == 1 else
                        "%s_03_裁决_*.md（%d 批）" % (label, len(f5s))),
                  size="%d B / %d 行" % (n_bytes, n_lines),
                  fill=(filled, total))
        if has_kw:
            s5.update(state="done",
                      detail="含四档判定字样；判定列已填 %d/%d 行%s"
                             % (filled, total, "" if len(f5s) == 1 else "（%d 批合计）" % len(f5s)))
        else:
            s5["detail"] = "表在但无四档判定字样（判定列 %d/%d）" % (filled, total)
    else:
        s5["fill"] = (0, 0)
    res.append(s5)

    # ── S6 过闸：从 clause_files 取 yaml 对默认集跑一次 lint（四门槛）；无 yaml 才回退 md
    cl_yaml, cl_md = clause_yaml(label), clause_md(label)
    s6 = {"no": "S6", "name": "过闸", "state": "na", "file": None, "size": "—",
          "detail": "无条款文件（clause_files 既无 yaml 也无 md），无对象可过闸（不适用）",
          "action": "—"}
    if cl_yaml:
        g = gate_yaml(cl_yaml)
        s6.update(file=cl_yaml,
                  size="%d B / %d 行" % (os.path.getsize(cl_yaml), len(read_lines(cl_yaml))))
        if g["error"]:
            s6.update(state="todo", detail=g["error"],
                      action="待人工：修 %s 的 yaml 格式后再查 status" % rel(cl_yaml))
        elif g["ok"]:
            s6.update(state="done",
                      detail="四门槛 %d/%d 条过（默认集 %s）" % (
                          g["npass"], g["total"], g["ruleset"]))
        else:
            s6.update(state="todo",
                      detail="四门槛 %d/%d 条过、%d 条不过（默认集 %s）：%s" % (
                          g["npass"], g["total"], len(g["fails"]), g["ruleset"],
                          "；".join(g["fails"][:3])))
            s6["action"] = "待人工：按 lint 结果改 %s（出处漂移／id 撞集／缺改法）" % rel(cl_yaml)
    elif cl_md:
        # yaml 不存在才回退 md：四门槛（gate_yaml）只吃 yaml 片段，md 清单无法机跑 → 标 todo 指向产 yaml
        s6.update(state="todo", file=cl_md,
                  size="%d B / %d 行" % (os.path.getsize(cl_md), len(read_lines(cl_md))),
                  detail="只有 md 条款清单（%s），四门槛只能跑 yaml 片段；先产 "
                         "out/requests/%s_02_条款.yaml 再过闸" % (os.path.basename(cl_md), label))
        s6["action"] = ("先产 out/requests/%s_02_条款.yaml（t02）再过闸；"
                        "md 清单仅供人看，无法机跑四门槛" % label)
    res.append(s6)
    return res


def status_all():
    names = discover_skills()
    if not names:
        die_not_found("skills/ 下没有含 SKILL.md 的技能目录：%s" % rel(skills_root()))
    width = max(len(n) for n in names)
    out("[status] 技能进度：%d 个技能（S6 的 — ＝ 无条款 yaml 可过闸：既无 yaml 也无 md 时「不适用」，仅 md 时待产 yaml）"
        % len(names))
    out("")
    out("| 技能 | S1 | S2 | S3 | S4 | S5 | S6 | 下一步 |")
    out("|---|---|---|---|---|---|---|---|")
    n_done = n_wait = n_new = n_mech = 0
    warns = []
    for name in names:
        st = stage_status(name)
        marks = [ST_OK if s["state"] == "done" else ST_NO for s in st]
        todo = [s for s in st if s["state"] == "todo"]
        s5 = st[4]
        if s5["state"] == "done" and s5.get("fill", (0, 0))[1] > s5.get("fill", (0, 0))[0]:
            warns.append("%s：S5 判定列只填了 %d/%d 行（S5 按「含同判法字样」判完成，"
                         "不等于裁决做完；rate 会报未判）"
                         % (name, s5["fill"][0], s5["fill"][1]))
        if not todo:
            n_done += 1
            nxt = "—（六阶段全过，可走入库）"
        else:
            nxt = todo[0]["action"]
            first = todo[0]["no"]
            if first in ("S2", "S4", "S5"):
                n_wait += 1
            elif first == "S1":
                n_new += 1
            else:
                n_mech += 1
        out("| %s | %s | %s |" % (name.ljust(width), " | ".join(marks), cell(nxt, 120)))
    out("")
    if warns:
        out("【提示】%d 个技能 S5 只是「表里带同判法字样」，判定列没填完：" % len(warns))
        for w in warns:
            out("  " + w)
        out("")
    stats = "%d 个技能，%d 个已完成、%d 个待人工/AI、%d 个未开始" % (
        len(names), n_done, n_wait, n_new)
    if n_mech:
        stats += "（另有 %d 个只差机跑环节 S3/S6，命令见「下一步」）" % n_mech
    out("统计：" + stats)
    return 0 if n_done == len(names) else 3


def status_one(raw):
    # 裸名解析与 survey/extract 用同一个 resolve_skill_arg（skills/<名> 兜底），不另写解析
    p = os.path.abspath(resolve_skill_arg(raw))
    md = os.path.join(p, "SKILL.md")
    if not os.path.isfile(md):
        die_bad_arg("不是技能目录（没有 SKILL.md）：%s" % rel(p))
    label = skill_label_from_dir(p)
    st = stage_status(label)
    out("[status] 技能：%s" % label)
    out("技能目录：%s（SKILL.md %d 行）" % (rel(p), len(read_lines(md))))
    out("")
    out("| 阶段 | 状态 | 产物文件 | 大小/行数 | 缺失说明 |")
    out("|---|---|---|---|---|")
    for s in st:
        out("| %s %s | %s | %s | %s | %s |" % (
            s["no"], s["name"], ST_OK if s["state"] == "done" else ST_NO,
            cell(rel(s["file"]), 60) if s["file"] else "—",
            cell(s["size"], 24), cell(s["detail"], 90)))
    out("")
    todo = [s for s in st if s["state"] == "todo"]
    s5 = st[4]
    if s5["state"] == "done" and s5.get("fill", (0, 0))[1] > s5.get("fill", (0, 0))[0]:
        out("注意：S5 只按「表里有四档判定字样」判已完成；判定列实际只填了 %d/%d 行，"
            "裁决没做完（rate 会报未判）。" % s5["fill"])
    if todo:
        out("下一个动作：%s" % todo[0]["action"])
        return 3
    out("下一个动作：—（六阶段全过；入库按 apply 流程，fail_hint 写够改法）")
    return 0


def cmd_status(a):
    """status：六阶段进度表。纯读文件——不跑 AI、不写盘（连 .pyc 也不落）。"""
    sys.dont_write_bytecode = True
    if a.all_skills and a.skill_dir:
        die_bad_arg("--all（全部技能）与 <技能目录>（单个）二选一，不能同时给")
    if a.skill_dir:
        return status_one(a.skill_dir)
    return status_all()


# ---------------------------------------------------------------- rulesets

def _disp_width(s):
    """中文按 2 列算的显示宽度（只用于表格对齐）。"""
    import unicodedata
    w = 0
    for ch in s:
        w += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return w


def _pad(s, width):
    return s + " " * max(0, width - _disp_width(s))


def cmd_rulesets(a):
    """列出可用规则集：集名 / 条数 / 是否默认 / includes / purpose。

    默认集来自各集 META.yaml 的 `default: true`（数据驱动，不写死）。多于一个 → exit 2。
    """
    rows = ruleset_list_sets()
    if not rows:
        out("没有可用的规则集（rulesets/ 下没有 META.yaml 或 L*/ 下的 yaml）")
        return 0

    heads = ["集名", "条数", "默认", "includes", "purpose"]
    body = []
    for r in rows:
        body.append([r["name"], str(r["total"]), "是" if r["default"] else "否",
                     "＋".join(r["includes"]) or "—", r["purpose"] or "—"])
    widths = [max([_disp_width(h)] + [_disp_width(row[i]) for row in body])
              for i, h in enumerate(heads)]
    out("  ".join(_pad(h, widths[i]) for i, h in enumerate(heads)))
    out("  ".join("-" * w for w in widths))
    for row in body:
        out("  ".join(_pad(c, widths[i]) for i, c in enumerate(row)))

    ndef = [r["name"] for r in rows if r["default"]]
    out("")
    if len(ndef) > 1:
        out("【参数错】多个规则集都标了 default: true：%s；只能留一个（其余改 false）"
            % "、".join(ndef))
        return 2
    try:
        out("默认集：%s（runs 不点名 --ruleset 时用它）" % os.path.basename(ruleset_default_set()))
    except RulesetError as e:
        out("【参数错】%s" % e)
        return 2
    out("叠加：--ruleset <通用集>+<风格集>（也可在 META.yaml 写 includes: [..] 继承）")
    return 0


# ---------------------------------------------------------------- main

def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    ap = argparse.ArgumentParser(
        prog="skill_intake.py",
        description="技能纳入的机械部分：切节/摘录/产候选/算率/查格式（语义判定留给 AI）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("survey", help="切节 + 操作/规约信号词计数 + 出 t01 需求单")
    p.add_argument("skill_dir", help="技能目录（内含 SKILL.md）")
    p.set_defaults(fn=cmd_survey)

    p = sub.add_parser("extract", help="摘录选中节原文 + 出 t02 需求单")
    p.add_argument("skill_dir", help="技能目录（内含 SKILL.md）")
    p.add_argument("--sections", default="", help="节序号，逗号分隔；缺省用 _01 里标为「写法」的节")
    p.set_defaults(fn=cmd_extract)

    p = sub.add_parser(
        "add",
        help="收包：目录/zip → skills/<名>/（校 SKILL.md、拒同名覆盖、登记来源清单）",
        epilog="例：python skill_intake.py add /path/to/skill.zip\n"
               "     python skill_intake.py add skills/新技能 --force\n"
               "同名已存在且无 --force → exit 2；目标无 SKILL.md（或唯一 .md）→ 回滚、exit 2。",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source", help="来源：技能目录或 .zip 包")
    p.add_argument("--force", action="store_true", help="目标已存在时覆盖（旧目录先移到 .bak_add，失败还原）")
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser("dups", help="全层字段法候选对 + 出 t03 需求单（仅候选；吃条款清单 md 或 t02 的 yaml）")
    p.add_argument("clause_list", help="条款清单 md（建议 id/归层 表）或 t02 产出的条款 yaml")
    p.add_argument("--ruleset", default=None,
                   help="规则集目录（相对 promptgate 根或绝对路径）")
    p.add_argument("--top", type=int, default=None,
                   help="每条新条款保留的候选数（缺省按落位分档：分组模式 always 5 / 已有标签 3 / 新标签 0，"
                        "全库模式 5；显式传入则覆盖分档；0 = 全量候选）。对数 >120 时按批出多份需求单")
    p.add_argument("--tag-plan", dest="tag_plan", default=None, metavar="t05产物md",
                   help="t05 标签产物：先分套再查重——always 只比主库 L*/、同 轴/值 只比 "
                        "`_cond/<轴>/<值>.yaml`、新标签跳过；缺省保持全库比对（向后兼容）")
    p.add_argument("--all-pairs", dest="all_pairs", action="store_true",
                   help="强制全库比对（忽略 --tag-plan，保持旧行为）")
    p.add_argument("--out-dir", help="可选，另存本轮需求单，避免覆盖同名历史产物")
    p.set_defaults(fn=cmd_dups)

    p = sub.add_parser("rate", help="解析裁决表：同判法率与异常（四档）；0 合格 / 3 超门槛 / 4 异常未处置 / 5 未判完")
    p.add_argument("table", help="裁决表 md")
    p.add_argument("--total", type=int, default=None, help="新增条款总数（缺省=表内涉及的新条款去重数）")
    p.set_defaults(fn=cmd_rate)

    p = sub.add_parser(
        "replace",
        help="覆盖即替换：把「判定=包含 且 旧⊃新」的被含旧条退役（缺项阻塞、不许退役）",
        description="replace —— 只处理「判定=包含 且方向=旧⊃新」的对。\n"
                    "把旧条 ask 拆成分项（①…／bullet／分号句），逐项找接手新条\n"
                    "（按理由里点名的项 + 文本比对）；任一项无接手 → 列入阻塞、不退役。\n"
                    "全部接手才生成退役补丁：旧条原文整段移入同文件 retired: 块末尾，\n"
                    "加 reason／replaced_by；--dry-run 只打印补丁与阻塞清单，不落盘。\n"
                    "实写先备份，再跑 build_packs + selfcheck，任一失败回滚（exit 10）。\n"
                    "退出码：0 全部可退役/无此类对；4 有阻塞项（不许退役）；2 参数错；10 回滚",
        epilog="例：python skill_intake.py replace out/requests/x_03_裁决结果.md "
               "--ruleset rulesets/v0.2_promptwriting --dry-run",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("table", help="裁决表 md（需含 新条款 id / 旧判据 id / 判定 / 理由 列）")
    p.add_argument("--ruleset", default=None,
                   metavar="名或路径", help="目标规则集（缺省 rulesets/v0.2_promptwriting）")
    p.add_argument("--dry-run", dest="dry_run", action="store_true",
                   help="只打印退役补丁与阻塞清单，不落盘")
    p.set_defaults(fn=cmd_replace)

    p = sub.add_parser("lint", help="查条款清单(--list) 或 规则集四门槛(--ruleset)；二选一")
    p.add_argument("clause_list", nargs="?", default=None,
                   help="条款清单 md（等同 --list，兼容旧写法；与 --ruleset 二选一）")
    p.add_argument("--list", dest="list_path", default=None, metavar="清单md",
                   help="清单模式：查出处行号/引文漂移/层名/id/表列数；有问题退 2")
    p.add_argument("--skill-dir", default="", help="技能目录（出处相对的兜底解析路径）")
    p.add_argument("--ruleset", default=None, metavar="名或路径",
                   help="规则集模式：逐条跑门槛1/3/4/5，出表+统计；有不过退 7。"
                        "规则集名/路径同 check_sources（默认集 rulesets/v0.2_promptwriting）")
    p.add_argument("--only", default=None, metavar="ids或yaml",
                   help="分段体检（仅 --ruleset）：把给定 ids（一行一个 id 的文本，或 yaml 片段）"
                        "当作「本次待写入」，其余算「历史欠账、不阻写入」；本次段有不过 exit 7，"
                        "仅历史段有不过 exit 0。不给则保持旧口径（有不过即 7）")
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser(
        "t04plan",
        help="生成 t04 复核需求单（逐条判可判性/防废性/改法可执行/同判法），按条数与字符自动分批",
        description="t04plan —— 读 prompts/intake/t04_条款复核.md 模板，产复核需求单。\n"
                    "  · 自动分批：每份 ≤ 20 条 且 条款块 ≤ 35000 字符；超了切多份，\n"
                    "    文件名 <前缀>_01.md、_02.md…；每份开头标「（本批 N 条 / 总 M 条）」。\n"
                    "  · 现有判据清单（主库＋条件，id/name/ask）每份共用，不计入本批字符上限。\n"
                    "  · 条款为空 → exit 2。",
        epilog="例：python skill_intake.py t04plan out/requests/x_02_条款.yaml "
               "--out out/requests/x_04_复核_需求单 --tag-plan out/requests/x_05_标签_结果.md\n"
               "     → x_04_复核_需求单_01.md、x_04_复核_需求单_02.md…（每条内联 t05 落位）",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("clause_yaml", help="条款 yaml（t02 产物）")
    p.add_argument("--out", default=None, metavar="前缀",
                   help="输出前缀（出 <前缀>_01.md、_02.md…；以 .md 结尾时自动去掉后缀）")
    p.add_argument("--ruleset", default=None, metavar="名或路径",
                   help="取现有判据（同判法比对底）的规则集（缺省=默认集）")
    p.add_argument("--only", nargs="+", metavar="ID", help="仅出指定待补 ID；仍传原 t02 全篇以沿用指纹")
    p.add_argument("--tag-plan", dest="tag_plan", default=None, metavar="t05产物md",
                   help="t05 落位产物（缺省按同目录命名自动找唯一一份）；每条候选会把 "
                        "`t05 落位：always／轴/值` 与理由内联进需求单；缺行 exit 2")
    p.set_defaults(fn=cmd_t04plan)

    p = sub.add_parser(
        "tagplan",
        help="生成 t05 需求单（整批条款→落位）；--verify-out 生成 t06 复核需求单（只含新建标签）",
        description="tagplan —— 读 prompts/intake/t05_标签判定.md 模板，替换 {{条数}}/{{条款yaml}}/"
                    "{{标签表}}/{{来源归属}}，产 t05 需求单。\n"
                    "  · t05：tagplan <条款yaml> --out <t05需求单.md>\n"
                    "  · t06：tagplan <条款yaml> --tag-plan <t05产物.md> --verify-out <t06需求单.md>\n"
                    "         （或把 t05 产物作为位置参数并加 --clauses <条款yaml>）\n"
                    "缺模板或条款为空 → exit 2。",
        epilog="例：python skill_intake.py tagplan out/requests/x_02_条款.yaml --out out/requests/x_t05.md\n"
               "     python skill_intake.py tagplan out/requests/x_02_条款.yaml --tag-plan out/requests/x_t05_结果.md "
               "--verify-out out/requests/x_t06.md",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("clause_yaml", help="条款 yaml（t02 产物）；verify 模式也可直接给 t05 产物 md")
    p.add_argument("--out", default=None, metavar="需求单md", help="t05 需求单输出路径")
    p.add_argument("--verify-out", dest="verify_out", default=None, metavar="t06需求单md",
                   help="t06 复核需求单输出路径（只含新建标签及其条款）")
    p.add_argument("--tag-plan", dest="tag_plan", default=None, metavar="t05产物md",
                   help="verify 模式：t05 产物（落位 + tag_reason）")
    p.add_argument("--clauses", default=None, metavar="条款yaml",
                   help="verify 模式：位置参数是 t05 产物时，用它给条款全文")
    p.add_argument("--ruleset", default=None, metavar="名或路径",
                   help="扫 _cond/ 的规则集（缺省=默认集）")
    p.set_defaults(fn=cmd_tagplan)

    p = sub.add_parser("apply", help="校验 yaml 片段并插入规则集（插在 items 末尾／retired: 之前）；失败不写或回滚")
    p.add_argument("fragment", help="yaml 片段（顶层列表，或含 items: 的映射）")
    p.add_argument("--ruleset", default=None,
                   metavar="名或路径", help="目标规则集（缺省 rulesets/v0.2_promptwriting）")
    p.add_argument("--dry-run", dest="dry_run", action="store_true",
                   help="只打印将插入的 yaml 文本与位置，不落盘")
    p.add_argument("--suffix", default="_h3",
                   help="id 与现有条目/片内重复时自动加的后缀（缺省 _h3）")
    p.add_argument("--verdict", action="append", metavar="复核md",
                   help="t04 初始复核表，可重复传分片。v0.2 不凭「收」放行；无条可写 exit 9")
    p.add_argument("--t03", action="append", nargs=2, metavar=("需求单", "裁决表"),
                   help="v0.2 必须按序提供整篇每份 dups --tag-plan 的需求单和对应裁决；仅合法零对用 -")
    p.add_argument("--camera-archive-replay", action="store_true",
                   help="只核验 camera_language 定点归档和冻结比对底；仍须整篇 t03 与带指纹的逐 ID t04 补判")
    p.add_argument("--supplement", action="append", nargs=2, metavar=("ID1,ID2", "补判md"),
                   help="只追加指定待补 ID 的 t04 结果，可重复传；其余保留初始/前轮结论")
    p.set_defaults(fn=cmd_apply)
    p.add_argument("--tag-plan", dest="tag_plan", default=None, metavar="t05产物md",
                   help="t05 标签判定产物：按 id 读落位（always／轴/值）落 L*/ 或 _cond/；"
                        "v0.2 必给原 t02 全篇落位；仅冻结 v0.1 缺省＝always")
    p.add_argument("--tag-verify", dest="tag_verify", default=None, metavar="t06产物md",
                   help="t06 新建标签复核产物：v0.2 新标签未明确通过则留库外，不转 always；"
                        "冻结 v0.1 保持旧驳回回退行为")

    p = sub.add_parser(
        "ai",
        help="把需求单交给模型并把答案落盘（复用 judge 文件通道）；不判对错、不入库",
        description="ai —— 只负责把需求单交给模型、把答案落盘，不判断对错，也不入库。\n"
                    "超时/空回答/error → exit 11（答案不写，另存 <out>.err.txt）；"
                    "超长或空壳需求单 → exit 2；--dry-run 不调 AI。\n"
                    "调用命令固定末尾追加 --safe-mode（禁插件，防 judgment-nudge "
                    "把需求单正文当用户判断注入上下文）；safe-mode 会忽略用户配置里的"
                    "默认模型，故同时显式传 --provider/-m（可用环境变量 "
                    "PROMPTGATE_AI_PROVIDER / PROMPTGATE_AI_MODEL 覆盖）。",
        epilog="例：python skill_intake.py ai out/requests/h3-prompt-writing_02_抽取.md --dry-run\n"
               "     python skill_intake.py ai out/requests/h3-prompt-writing_02_抽取.md "
               "--reasoning medium\n"
               "上限按字符计（缺省 400000，可用 --max-chars 改）；需求单必须含「## 输出格式」"
               "或「yaml 片段」。结果文件头记来源/时间/tokens，末尾标「需人审→apply」。",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("request", help="需求单 md（survey/extract 出的成品单）")
    p.add_argument("--out", default=None,
                   help="结果文件路径；缺省＝需求单同目录 `<名>_结果.md`")
    p.add_argument("--exclude", default=None, metavar="IDS",
                   help="本轮 replace 名单：逗号分隔的旧条 id；生成需求单时从「现有判据」"
                        "清单剔除它们，并插入「本轮 replace 名单」段（不参与同判法比对）")
    p.add_argument("--reasoning", choices=AI_REASONINGS, default=None,
                   help="思考档（缺省 %s；low 仅作应急）" % AI_DEFAULT_REASONING)
    p.add_argument("--max-chars", dest="max_chars", type=int, default=None,
                   metavar="N", help="单次送出的字符上限（缺省 %d）" % AI_MAX_CHARS)
    p.add_argument("--dry-run", dest="dry_run", action="store_true",
                   help="只打印字符数/档位/输出路径/命令形状，不调用 AI、不写文件")
    p.set_defaults(fn=cmd_ai)

    p = sub.add_parser(
        "status",
        help="六阶段进度表（纯读文件）；0 全完成 / 3 有技能未完成 / 2 参数错",
        description="status —— 逐技能判 S1 节清单／S2 节分类／S3 抽取单／S4 条款清单／\n"
                    "S5 裁决／S6 过闸 是否已落盘。纯读：不跑 AI、不写盘（含 out/）。\n"
                    "S6 从 clause_files（_02_条款.yaml → _条款.yaml → 条款清单_<名>.md）取 yaml，\n"
                    "对默认集跑一次 lint 的四道门槛（现场调函数，不起子进程）；无 yaml 才回退 md\n"
                    "（md 无法机跑，标待产 yaml）；既无 yaml 也无 md 标 —（不适用）。",
        epilog="例：python skill_intake.py status            # ＝ --all\n"
               "     python skill_intake.py status --all\n"
               "     python skill_intake.py status skills/h3-prompt-writing\n"
               "退出码：0 全部技能六阶段全过 ／ 3 有技能未完成 ／ 2 参数错",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("skill_dir", nargs="?", default=None,
                   help="技能目录（含 SKILL.md）；缺省或 --all ＝ 遍历 skills/ 下全部技能")
    p.add_argument("--all", dest="all_skills", action="store_true",
                   help="逐个列出 skills/ 下全部技能（无参数时的缺省行为）")
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser(
        "rulesets",
        help="列出规则集：集名/条数/是否默认/includes/purpose（默认集读 META 的 default: true）",
        description="rulesets —— 纯读 rulesets/*/META.yaml 与 L*/ 下的 yaml，不跑 AI、不写盘。\n"
                    "条数是真实加载到的活判据条数（已跳过 retired: 块）。\n"
                    "多个集同时写 default: true → exit 2（默认集必须唯一）。",
        epilog="例：python skill_intake.py rulesets",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.set_defaults(fn=cmd_rulesets)

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
