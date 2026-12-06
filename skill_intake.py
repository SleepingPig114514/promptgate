# -*- coding: utf-8 -*-
"""skill_intake.py —— 技能纳入的机械部分：切节、摘录、产候选、算率、查格式。

它做什么（都是可复算的）：
    survey   按 `## ` / `### ` 切节，给每节标操作信号词与规约词计数，产「节清单＋需求单」
    extract  把选中节的完整原文（带真实行号）抄进抽取需求单
    dups     同层内用字段法打分，只产候选对，写成待裁决表
    rate     解析裁决表，算同判法率、查异常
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
             超时/空回答/error 非空 → exit 11，答案不写（另存 `.err.txt` 留证据）
             ——它只负责「送单＋落盘」，不判对错，也不入库
    status   六阶段进度表（S1 节清单／S2 节分类／S3 抽取单／S4 条款清单／S5 裁决／S6 过闸）：
             逐技能判产物落没落盘、下一步该跑哪条命令。纯读文件——不跑 AI、不写盘（含 out/）；
             S6 只在 `<技能>_条款.yaml` 存在时对默认集跑一次 lint 的四道门槛。
             0 全部技能全过 ／ 3 有技能未完成 ／ 2 参数错

它刻意不做什么（语义判定一律留给 AI，脚本越界就会不可复核）：
    · 不判「这一节是写法还是操作」，只把信号词计数摆出来；
    · 不判「这条有用／没用」，粗筛只做减法，只有整节命中操作信号词且无任何规约词时，
      才给一条「建议排除（供参考）」——它仍不是结论；
    · 不判「这两条是不是同判法」，字段分只用来决定先读哪一对。

用法：
    python skill_intake.py survey  skills/h3-prompt-writing
    python skill_intake.py extract skills/h3-prompt-writing [--sections 1,3,5]
    python skill_intake.py dups    docs/条款清单_h3-prompt-writing.md [--ruleset rulesets/v0.1_antidestroy]
    python skill_intake.py rate    out/requests/_03_裁决.md [--total 87]
    python skill_intake.py lint    --list docs/条款清单_h3-prompt-writing.md [--skill-dir skills/h3-prompt-writing]
    python skill_intake.py lint    --ruleset rulesets/v0.1_antidestroy
    python skill_intake.py apply   out/requests/_apply_样例.yaml --ruleset rulesets/v0.1_antidestroy --dry-run
    python skill_intake.py ai      out/requests/h3-prompt-writing_02_抽取.md --dry-run
    python skill_intake.py ai      out/requests/h3-prompt-writing_02_抽取.md --reasoning medium
    python skill_intake.py status                    # ＝ status --all（遍历 skills/）
    python skill_intake.py status skills/h3-prompt-writing

路径一律以脚本所在目录（promptgate 根）为基准，可从任意 cwd 运行。
"""
import argparse
import contextlib
import glob
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import time

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, "out", "requests")
TPL_DIR = os.path.join(ROOT, "prompts", "intake")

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


# ---------------------------------------------------------------- survey

def cmd_survey(a):
    src = a.skill_dir
    if not os.path.exists(src):
        die_not_found("目录或文件不存在：%s" % src)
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
    src = a.skill_dir
    if not os.path.exists(src):
        die_not_found("目录或文件不存在：%s" % src)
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


# ---------------------------------------------------------------- ruleset

def unquote(raw):
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        s = s[1:-1]
        if s and raw.strip()[0] == "'":
            s = s.replace("''", "'")
    return s


def load_ruleset(rs_dir):
    """只用标准库读 L*/*.yaml 的 items（id/name/ask/layer）。"""
    if not os.path.isdir(rs_dir):
        die_not_found("规则集目录不存在：%s" % rs_dir)
    files = sorted(glob.glob(os.path.join(rs_dir, "L*", "*.yaml")))
    if not files:
        die_not_found("规则集里没有 L*/*.yaml：%s" % rs_dir)

    items = []
    for path in files:
        lines = read_lines(path)
        file_layer = ""
        for ln in lines:
            if ln.startswith("layer:"):
                file_layer = ln.split(":", 1)[1].strip()
                break
        # 顶格 `retired:` 之后是退役条，不计入活判据：starts 只取该行之前的 `- id:`
        cut = len(lines)
        for i, ln in enumerate(lines):
            if ln.startswith("retired:"):
                cut = i
                break
        starts = [i for i, ln in enumerate(lines[:cut]) if re.match(r"^- id:\s*\S", ln)]
        for k, i in enumerate(starts):
            end = starts[k + 1] if k + 1 < len(starts) else len(lines)
            block = lines[i:end]
            item = {"id": block[0].split(":", 1)[1].strip(), "layer": file_layer, "file": rel(path)}
            j = 1
            while j < len(block):
                m = re.match(r"^  ([a-z_]+):(.*)$", block[j])
                if not m:
                    j += 1
                    continue
                key, val = m.group(1), m.group(2)
                if key in ("name", "ask", "source", "fail_hint", "spec"):
                    buf = [val]
                    j += 1
                    while j < len(block) and not re.match(r"^  [a-z_]+:", block[j]):
                        buf.append(block[j])
                        j += 1
                    item[key] = unquote("\n".join(buf))
                else:
                    j += 1
            items.append(item)
    return items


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
    return [c.strip() for c in s.split("|")]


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


def cmd_dups(a):
    cl_path = a.clause_list
    if not os.path.isfile(cl_path):
        die_not_found("条款清单不存在：%s" % cl_path)
    rs_dir = a.ruleset
    if not os.path.isabs(rs_dir):
        rs_dir = os.path.join(ROOT, rs_dir)
    rules = load_ruleset(rs_dir)

    lines = read_lines(cl_path)
    t = find_table(parse_tables(lines), ["建议 id", "归层"])
    if not t:
        die_bad_arg("%s 里找不到含「建议 id」「归层」的表" % rel(cl_path))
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

    pairs = []
    for lk in sorted(by_layer):
        pool = [r for r in rules if layer_key(r["layer"]) == lk]
        scored = []
        for n in by_layer[lk]:
            nb = bigrams(n["brief"])
            nid = id_roots(n["id"])
            for r in pool:
                s_cjk = jaccard(nb, bigrams((r.get("name", "") + " " + r.get("ask", ""))))
                s_id = jaccard(nid, id_roots(r["id"]))
                score = 0.6 * s_cjk + 0.4 * s_id
                if score <= 0:
                    continue
                scored.append((score, s_cjk, s_id, n, r))
        scored.sort(key=lambda x: -x[0])
        pairs.extend(scored[:5])

    pairs.sort(key=lambda x: (layer_key(x[3]["layer"]), -x[0]))

    label = label_from_md(cl_path)
    if not label:
        out("【提示】未能从清单文件名取到技能名（约定 `<技能>_0N_...`），产物落 `out/requests/_03_裁决.md`。")
    out_path = os.path.join(OUT_DIR, "%s_03_裁决.md" % label)

    body = ["# 同判法裁决表 · %s" % (label or re.sub(r"^条款清单_", "",
                                                    os.path.splitext(os.path.basename(cl_path))[0])), ""]
    body.append("> **以下仅为字段法候选，非结论；必须逐对读 ask 全文做语义裁决。**")
    body.append(">")
    body.append("> 候选由字段法生成：中文字符 bigram Jaccard（判据 vs 旧条 name+ask）× 0.6 ＋ id 词根 Jaccard × 0.4，"
                "只在同层内比对、每层取 top-5。分数只用来决定先读哪一对，不作判定依据。")
    body.append("")
    body.append("| 项 | 值 |")
    body.append("|---|---|")
    body.append("| 新条款清单 | `%s` |" % rel(os.path.abspath(cl_path)))
    body.append("| 新条款 | %d 条（同层可比 %d 条） |" % (len(news), sum(len(v) for v in by_layer.values())))
    body.append("| 现有判据 | %d 条（`%s`） |" % (len(rules), rel(rs_dir)))
    body.append("| 候选对 | %d 对（每层 top-5，仅候选） |" % len(pairs))
    body.append("")
    body.append("## 候选对（待裁决）")
    body.append("")
    body.append("| # | 新条款 id | 旧判据 id | 判定 | 理由 | 处置 |")
    body.append("|---|---|---|---|---|---|")
    for i, (score, _sc, _si, n, r) in enumerate(pairs, 1):
        body.append("| %d | %s | %s |  |  |  |" % (i, n["id"], r["id"]))
    body.append("")
    body.append("## 字段分明细（仅供排序，不作为结论）")
    body.append("")
    body.append("| # | 新条款 id | 旧判据 id | 同层 | 字段分 | bigram | id 词根 | 新条判据（截断） | 旧条 name |")
    body.append("|---|---|---|---|---|---|---|---|---|")
    for i, (score, sc, si, n, r) in enumerate(pairs, 1):
        body.append("| %d | %s | %s | %s | %.3f | %.3f | %.3f | %s | %s |" % (
            i, n["id"], r["id"], n["layer"] or "—", score, sc, si,
            n["brief"][:34].replace("|", "\\|"), r.get("name", "").replace("|", "\\|")))
    body.append("")
    body.append("## 需求单（t03 · 同判法裁决）")
    body.append("")
    body.append(render("t03_同判法裁决.md", {
        "清单路径": rel(os.path.abspath(cl_path)),
        "现有条数": str(len(rules)),
        "规则集": rel(rs_dir),
        "候选表": ("| # | 新条款 id | 旧判据 id |\n|---|---|---|\n" +
                   "\n".join("| %d | %s | %s |" % (i, n["id"], r["id"])
                             for i, (_s, _a, _b, n, r) in enumerate(pairs, 1))),
    }))
    body.append("")

    size = write_text(out_path, "\n".join(body))
    out("新条款：%d 条；现有判据：%d 条（%s）" % (len(news), len(rules), rel(rs_dir)))
    out("同层分布：%s" % "、".join("%s %d 条" % (k or "未标层", len(v)) for k, v in sorted(by_layer.items())))
    out("候选对：%d 对（每层 top-5，仅候选，非结论）" % len(pairs))
    out("已写：%s（%d 字节）" % (rel(out_path), size))
    return 0


# ---------------------------------------------------------------- rate

def norm_verdict(v):
    s = (v or "").strip()
    if not s:
        return "未判"
    if s.startswith("不同"):
        return "不同判法"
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


def cmd_rate(a):
    path = a.table
    if not os.path.isfile(path):
        die_not_found("裁决表不存在：%s" % path)
    lines = read_lines(path)
    t = find_table(parse_tables(lines), ["新条款 id", "旧判据 id"])
    if not t:
        die_bad_arg("%s 里找不到含「新条款 id」「旧判据 id」的表" % rel(path))
    cn, co, cv = col(t, "新条款 id"), col(t, "旧判据 id"), col(t, "判定")
    ca = col(t, "处置")
    if cv < 0:
        die_bad_arg("裁决表缺「判定」列：%s" % rel(path))

    rows = []
    for lineno, cells in t["rows"]:
        if len(cells) <= max(cn, co):
            continue
        nid = cells[cn].strip()
        oid = cells[co].strip()
        if not nid or not oid:
            continue
        rows.append({
            "new": nid,
            "old": oid,
            "verdict": norm_verdict(cells[cv] if cv < len(cells) else ""),
            "action": norm_action(cells[ca] if 0 <= ca < len(cells) else ""),
            "line": lineno,
        })
    if not rows:
        die_bad_arg("裁决表里没有数据行：%s" % rel(path))

    same = [r for r in rows if r["verdict"] == "同判法"]
    diff = [r for r in rows if r["verdict"] == "不同判法"]
    und = [r for r in rows if r["verdict"] == "未判"]

    new_ids = {r["new"] for r in rows}
    same_ids = {r["new"] for r in same}
    total = a.total if a.total is not None else len(new_ids)
    if total <= 0:
        die_bad_arg("--total 必须 ≥1（或表内涉及新条款数为 0）")
    rate = len(same_ids) / float(total)

    old_hits = {}
    for r in same:
        old_hits.setdefault(r["old"], []).append(r)
    anomalies = {k: v for k, v in old_hits.items() if len(v) >= 3}
    unmarked = {k: v for k, v in anomalies.items() if not any(x["action"] for x in v)}

    out("裁决表：%s" % rel(path))
    out("表内对：%d（同判法 %d ／ 不同判法 %d ／ 未判 %d）" % (len(rows), len(same), len(diff), len(und)))
    out("涉及新条款：%d 条；新增总数（%s）：%d" % (
        len(new_ids), "--total" if a.total is not None else "缺省=表内去重数", total))
    out("同判法率：%d / %d = %.1f%%（门槛 ≤ 15%%）" % (len(same_ids), total, rate * 100))
    if anomalies:
        out("异常：旧判据被 ≥3 条新条款判为同判法 %d 条" % len(anomalies))
        for k, v in sorted(anomalies.items()):
            mark = "未标记处置" if k in unmarked else "已标记处置"
            out("  %s ← %s（%d 条，%s）" % (k, "、".join(x["new"] for x in v), len(v), mark))
    else:
        out("异常（旧判据 ≥3 条同判法）：无")
    if und:
        out("未判明细（仍待语义裁决，脚本不代判）：")
        for r in und[:20]:
            out("  第 %d 行  %s ↔ %s" % (r["line"], r["new"], r["old"]))
        if len(und) > 20:
            out("  …… 另有 %d 对未列" % (len(und) - 20))

    if rate > 0.15:
        out("结论：同判法率超门槛（>15%），判 3 —— 抽取过粗，回 C 档重抽。")
        return 3
    if unmarked:
        out("结论：存在 ≥3 条同判法命中且未标记处置，判 4。")
        return 4
    if und:
        out("结论：未判 %d 对，裁决未完成，判 5（本脚本对「未判」的专用码；"
            "3 号留给超门槛、4 号留给异常未处置、0 只在全部判完且合格时给）。" % len(und))
        return 5
    out("结论：全部判完且合格，判 0。")
    return 0


# ---------------------------------------------------------------- lint

# 清单模式查 id 撞名用的默认规则集（--ruleset 已归规则集模式，换集用 PROMPTGATE_RULESET）
DEDUPE_RULESET = os.path.join("rulesets", "v0.1_antidestroy")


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


def cmd_lint(a):
    """lint：`--list <清单>` 查条款清单，`--ruleset <名/路径>` 查规则集四门槛（二选一）。"""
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
                    "\n        例：lint --list docs/条款清单_x.md ／ lint --ruleset rulesets/v0.1_antidestroy")
    if cl_path:
        return lint_list(a, cl_path)
    # 规则集名/路径的解析直接用 check_sources 的实现（找不到时它自己报【参数错】退 2）
    return lint_ruleset(check_sources_mod().resolve_ruleset(a.ruleset))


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


def lint_ruleset(rs_dir):
    """lint --ruleset：86 条逐条跑门槛 1/3/4/5，出表 + 统计 + 需补清单。"""
    items = load_ruleset(rs_dir)
    if not items:
        die_bad_arg("规则集里没有活判据：%s" % rel(rs_dir))

    rows, n_drift_cite, drift_items = [], 0, 0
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
        d = len([c for c in cites if c["status"] == "drift"])
        n_drift_cite += d
        if d:
            drift_items += 1
        issues = [x for x in (why1, why3, why4, why5) if x]
        rows.append({
            "item": it, "id": it["id"], "layer": it.get("layer", ""),
            "name": it.get("name", ""), "cites": cites, "d": d,
            "g1": g1, "g3": g3, "g4": g4, "g5": g5, "g5kind": g5kind,
            "g4kind": g4kind, "issues": issues,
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
    out("| id | 层 | 门槛1 | 门槛3 | 门槛4 | 门槛5 | 来源定位 | 原文摘录 | 问题 |")
    out("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        loc = cite_loc(r["cites"])
        exc, _c = cite_excerpt(r["cites"])
        out("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], cell(r["layer"], 10), mark(r["g1"]), mark(r["g3"]), mark(r["g4"]),
            mark(r["g5"]), cell(loc, 90), cell(exc, 40),
            cell("；".join(r["issues"]) or "—", 60)))
    out("")

    # ── 需补清单（只列没过的，按门槛分组，直接可照着补）
    fails = [r for r in rows if not (r["g1"] and r["g3"] and r["g4"] and r["g5"])]
    g1f = [r for r in rows if not r["g1"]]
    g3f = [r for r in rows if not r["g3"]]
    g4f = [r for r in rows if not r["g4"]]
    g5f = [r for r in rows if not r["g5"]]
    miss_hint = [r for r in g5f if r["g5kind"] == "漏填"]
    empty_hint = [r for r in g5f if r["g5kind"] == "空话"]

    out("## 需补清单")
    out("")
    if not fails:
        out("（无：四道机器门槛全过，剩下只有门槛2「删了会变差」需人判）")
        out("")
    if g1f:
        out("**门槛1 出处（%d 条）** —— 改行号对齐引文，或删掉对不上的引文；"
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
                    out("  %-22s %s → 漂移；%s" % (r["id"], tgt, tail))
                elif c["status"] == "missing":
                    out("  %-22s %s → 未备份（skills/ 下找不到，出处无法核对）" % (r["id"], tgt))
                else:
                    out("  %-22s %s → 不可解析（没有 `文件:行号`，无法核对）"
                        % (r["id"], (c["path"] or "（空）")[:40]))
        out("")
    if g3f:
        out("**门槛3 非操作约束（%d 条）** —— 判据若在讲人怎么动手，整条剔除（§9.2 第 3 条）" % len(g3f))
        for r in g3f:
            hit = [i for i in r["issues"] if "操作词" in i]
            out("  %-22s %s" % (r["id"], hit[0] if hit else ""))
        out("")
    if g4f:
        out("**门槛4 可判可归层（%d 条）** —— 层名须 L1–L8；ask 要有「有/无」可判的问法，"
            "陈述式清单补一个「有没有／是否」即可，或人工确认清单式可判后放行" % len(g4f))
        for r in g4f:
            hit = [i for i in r["issues"] if "层名" in i or "判定词" in i]
            out("  %-22s %s" % (r["id"], hit[0] if hit else ""))
        out("")
    if g5f:
        out("**门槛5 有改法（%d 条：漏填 %d ／ 空话 %d）** —— fail_hint 必须写得出「把 X 改成 Y」"
            % (len(g5f), len(miss_hint), len(empty_hint)))
        for r in miss_hint:
            out("  %-22s 漏填 → 补一行 fail_hint：「<现在写成什么> → 改成 <该写成什么>」" % r["id"])
        for r in empty_hint:
            out("  %-22s 空话 → 换成可执行改法（现在：%s）"
                % (r["id"], cell([i for i in r["issues"] if "空话" in i][:1], 30)))
        out("")

    # ── 统计
    out("总 %d 条：门槛1 不过 %d 条 · 门槛3 不过 %d 条 · 门槛4 不过 %d 条 · 门槛5 不过 %d 条"
        % (len(rows), len(g1f), len(g3f), len(g4f), len(g5f)))
    comp = []
    for k in ("drift", "unparsable", "missing"):
        n = sum(1 for r in rows if any(c["status"] == k for c in r["cites"]))
        if n:
            comp.append("%s %d 条" % (CITE_STATUS_ZH[k], n))
    out("其中：缺 fail_hint %d 条 / 空话 fail_hint %d 条 / 漂移 %d 处（涉及 %d 条）"
        % (len(miss_hint), len(empty_hint), n_drift_cite, drift_items))
    n_weak = len([r for r in rows if r["g4kind"].startswith("弱")])
    n_hard = len([r for r in rows if r["g4kind"] == "硬"])
    out("      门槛4 判定词：硬判定词 %d 条 · 仅靠问句语气（吗／？／几个）通过 %d 条"
        % (n_hard, n_weak))
    if comp:
        out("      门槛1 不过的构成：%s" % " · ".join(comp))
    out("      （口径：漂移／不可解析／未备份任何一处都判门槛1 不过；"
        "若只认漂移+不可解析，则 %d 条）"
        % len([r for r in rows if any(c["status"] in ("drift", "unparsable") for c in r["cites"])]))
    ok_n = len(rows) - len(fails)
    if not fails:
        out("结论：可入库（仅人工门槛2待判）")
        return 0
    out("结论：不可入库（共 %d 条未过；机器门槛已过 %d 条，待补后重跑）" % (len(fails), ok_n))
    return 7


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
APPLY_KEEP = ("id", "scope", "name", "source", "ask", "fail_hint", "verify", "spec")
APPLY_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_]*$")
APPLY_ASK_MIN = 15
APPLY_ASK_MARK = re.compile(r"[？?]|是否|有没有|能不能|多少|几")
APPLY_SKIP_DIRS = ("packs", "sub")


def resolve_ruleset_dir(name):
    """规则集名/路径 → 绝对目录；不存在 → 【参数错】+ cp 提示，exit 2。"""
    nm = (name or "").strip()
    cands = [nm] if os.path.isabs(nm) else [os.path.join(ROOT, nm),
                                            os.path.join(ROOT, "rulesets", nm)]
    for c in cands:
        if os.path.isdir(c) and layer_files_dict(os.path.abspath(c)):
            return os.path.abspath(c)
    print("【参数错】找不到规则集：%s" % nm)
    print("  先复制一份再改：cp -r rulesets/v0.1_antidestroy rulesets/<新名>")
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


def load_fragment(path):
    """读片段 → (条目列表, 备注)。列表或含 items: 的映射都认。"""
    if not os.path.isfile(path):
        die_bad_arg("片段文件不存在：%s" % path)
    try:
        doc = yaml.safe_load(read_text(path))
    except Exception as e:
        print("【片段格式错】%s 不是合法 yaml：%s" % (rel(path), e))
        sys.exit(9)
    note = ""
    if isinstance(doc, dict) and isinstance(doc.get("items"), list):
        return doc["items"], "片段是含 items: 的映射，只取 items 列表"
    if isinstance(doc, list):
        return doc, note
    print("【片段格式错】%s 顶层必须是 yaml 列表（或含 items: 的映射），实际是 %s"
          % (rel(path), type(doc).__name__))
    sys.exit(9)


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


def cmd_apply(a):
    frag, _note = load_fragment(a.fragment)
    rs_dir = resolve_ruleset_dir(a.ruleset)
    layer_files = layer_files_dict(rs_dir)
    live_ids, retired_ids = collect_ids(rs_dir)
    used = set(live_ids) | set(retired_ids)

    if not frag:
        print("【片段为空】%s 里没有条目" % rel(a.fragment))
        return 9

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

    # 按层分组，保持片段内顺序
    groups = {}
    for _n, item in clean:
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

    verb = "干跑（不落盘）" if a.dry_run else "实写"
    print("\n== apply %s ==" % verb)
    for lk, path, block, _text, lineno, where, total in plans:
        print("\n--- %s  %s · %s，第 %d 行；插入后 items %d 条 ---" %
              (lk, rel(path), where, lineno, total))
        print(block.rstrip("\n"))

    if a.dry_run:
        print("\n[干跑] 未修改任何文件；确认无误后去掉 --dry-run 落盘。")
        return 0

    # 实写：备份 → 插入 → build_packs → selfcheck；任一失败回滚
    ts = time.strftime("%Y%m%d_%H%M%S")
    backups = []
    for lk, path, _block, text, _ln, _w, _t in plans:
        suffix = "" if len(plans) == 1 else "_%s" % lk
        bak = os.path.join(OUT_DIR, "_apply_bak_%s%s.yaml" % (ts, suffix))
        os.makedirs(OUT_DIR, exist_ok=True)
        shutil.copyfile(path, bak)
        backups.append((path, bak))
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    print("\n备份：%s" % "、".join(rel(b) for _p, b in backups))

    def rollback(reason, code):
        for path, bak in backups:
            shutil.copyfile(bak, path)
        print("\n【失败】%s —— 已从备份回滚 %d 个层文件" % (reason, len(backups)))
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
    print("\n== 完成 ==")
    print("写入 %d 条：%s" % (len(clean),
                             " / ".join("%s %d 条" % (k, per_layer[k])
                                        for k in APPLY_LAYERS if k in per_layer)))
    print("新总数：%d 条（原 %d）" % (count_live(rs_dir), len(live_ids)))
    print("build_packs exit=%d，selfcheck exit=%d" % (bp.returncode, sc.returncode))
    return 0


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


def ai_tag(req_path):
    """调用 tag：文件名去扩展名 + 时间（judge 用它命名 out/requests/prompt_<tag>.txt）。"""
    stem = os.path.splitext(os.path.basename(req_path))[0]
    return "%s_%s" % (stem, time.strftime("%Y%m%d_%H%M%S"))


def ai_out_path(a):
    """输出路径：--out 优先；缺省＝需求单同目录 `<名>_结果.md`。"""
    if a.out:
        return os.path.abspath(a.out)
    return os.path.splitext(os.path.abspath(a.request))[0] + "_结果.md"


def ai_prompt_file(tag):
    """judge 文件通道的留底路径（过程件，写到允许的 out/requests/ 里）。"""
    return os.path.join(OUT_DIR, "prompt_%s.txt" % tag)


def ai_cmd_shape(qpath, reasoning):
    """与 judge._call_judge_file 的实际命令行逐字同形（dry-run 用它给人看，不执行）。"""
    return ("hermes chat --query-file %s --oneshot -Q --format stream-json "
            "--reasoning %s --skills \"\" -t \"\" --ignore-rules" % (rel(qpath), reasoning))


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
        print("留底：%s（喂给模型的原文，过程件）" % rel(ai_prompt_file(tag)))
        print("将执行（本次不执行）：")
        print("  " + ai_cmd_shape(ai_prompt_file(tag), reasoning))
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
    judge.OUT_DIR = OUT_DIR               # 过程件落 out/requests/（允许写的目录），别撒到 out/ 根

    answer, usage, elapsed, err = judge._call_judge_file(text, tag, reasoning)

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

    header = [
        "<!-- 来源需求单：%s -->" % rel(os.path.abspath(req)),
        "<!-- 时间：%s -->" % time.strftime("%Y-%m-%d %H:%M:%S"),
        "<!-- tokens：in %d / out %d / total %d（reasoning %s） -->" % (pin, pout, tot, reasoning),
    ]
    body = "\n".join(header) + "\n\n" + answer.strip() + "\n\n" + AI_NEXT_STEP + "\n"
    n_out = write_text(out_path, body)

    print("\n== 完成 ==")
    print("耗时：%.1f s" % elapsed)
    print("tokens：in %d / out %d / total %d" % (pin, pout, tot))
    print("输出：%s（%d B）" % (rel(out_path), n_out))
    print("留底：%s（喂给模型的原文）" % rel(ai_prompt_file(tag)))
    print(AI_NEXT_STEP)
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


def resolve_skill_dir(raw):
    """技能目录参数 → 绝对路径；不存在 / 不是技能目录 → 【参数错】退 2。"""
    p = raw
    if not os.path.isabs(p) and not os.path.isdir(p):
        p = os.path.join(ROOT, raw)
    if not os.path.isdir(p):
        die_bad_arg("技能目录不存在：%s（相对路径按当前目录找，找不到再按 promptgate 根找）" % raw)
    if not os.path.isfile(os.path.join(p, "SKILL.md")):
        die_bad_arg("不是技能目录（没有 SKILL.md）：%s" % rel(p))
    return os.path.abspath(p)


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


def verdict_fill(path):
    """裁决表「判定」列已填行数 / 数据行数（只认含「新条款 id」「判定」的候选对表）。"""
    t = find_table(parse_tables(read_lines(path)), ["新条款 id", "判定"])
    if not t:
        return 0, 0
    cn, cv = col(t, "新条款 id"), col(t, "判定")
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


def s5_file(label):
    """裁决表：优先 `<技能>_03_裁决.md`；无前缀的 `_03_裁决.md` 须表头点名本技能才认。

    无前缀那个是 dups 在清单名不合 `<名>_0N_...` 约定时落的，可能是别的技能的产物，
    照文件名认会把别人的表算到这家头上。
    """
    own = os.path.join(OUT_DIR, "%s_03_裁决.md" % label)
    if os.path.isfile(own):
        return own
    bare = os.path.join(OUT_DIR, "_03_裁决.md")
    if os.path.isfile(bare):
        head = "\n".join(read_lines(bare)[:3])
        m = re.search(r"·\s*([A-Za-z0-9_.\-]+)\s*$", head, re.M)
        if not m or m.group(1) == label:
            return bare
    return None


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


def stage_status(label):
    """六阶段判定（纯读文件，不跑 AI、不写盘）→ 每阶段一条 dict。

    字段：no/name/state(done|na|todo)/file(绝对或 None)/size/detail/action
    state：done 已完成 · na 不适用（S6 无 yaml 可过闸）· todo 未完成
    """
    f1 = os.path.join(OUT_DIR, "%s_01_节清单.md" % label)
    f3 = os.path.join(OUT_DIR, "%s_02_抽取.md" % label)
    f4a = os.path.join(ROOT, "docs", "条款清单_%s.md" % label)
    f4b = os.path.join(OUT_DIR, "%s_条款.yaml" % label)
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

    # ── S2 节分类：S1 里已有 写法／操作 标注（口径见 S2_SECTION_RE 注释）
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

    # ── S4 条款清单（md 清单 或 条款 yaml 片段，任一即算）
    s4 = {"no": "S4", "name": "条款清单", "state": "todo", "file": None, "size": "—",
          "detail": "两处都没有：docs/条款清单_%s.md ／ out/requests/%s_条款.yaml" % (label, label),
          "action": "待人工/AI：按 %s_02_抽取.md 写出 docs/条款清单_%s.md"
                    "（表头含 建议 id／归层／出处），再跑 lint --list 自检" % (label, label)}
    f4 = f4a if os.path.isfile(f4a) else (f4b if os.path.isfile(f4b) else None)
    if f4:
        lines = read_lines(f4)
        s4.update(state="done", file=f4,
                  size="%d B / %d 行" % (os.path.getsize(f4), len(lines)),
                  detail="条款清单 %s" % ("md" if f4 == f4a else "yaml"))
    res.append(s4)

    # ── S5 裁决：表在，且含「同判法」或「不同判法」
    s5 = {"no": "S5", "name": "裁决", "state": "todo", "file": None, "size": "—",
          "detail": "无裁决表（out/requests/_03_裁决.md 也没有点名本技能的）",
          "action": "python skill_intake.py dups docs/条款清单_%s.md  →  再交 AI/人填「判定」列" % label}
    f5 = s5_file(label)
    if f5:
        lines = read_lines(f5)
        text = "\n".join(lines)
        has_kw = ("同判法" in text) or ("不同判法" in text)
        filled, total = verdict_fill(f5)
        s5.update(file=f5, size="%d B / %d 行" % (os.path.getsize(f5), len(lines)),
                  fill=(filled, total))
        if has_kw:
            s5.update(state="done",
                      detail="含「同判法/不同判法」字样；判定列已填 %d/%d 行" % (filled, total))
        else:
            s5["detail"] = "表在但无「同判法/不同判法」字样（判定列 %d/%d）" % (filled, total)
    else:
        s5["fill"] = (0, 0)
    res.append(s5)

    # ── S6 过闸：有条款 yaml 才对默认集跑一次 lint（四门槛），没有就标 —
    s6 = {"no": "S6", "name": "过闸", "state": "na", "file": None, "size": "—",
          "detail": "无 out/requests/%s_条款.yaml，无对象可过闸（不适用）" % label,
          "action": "—"}
    if os.path.isfile(f4b):
        g = gate_yaml(f4b)
        s6.update(file=f4b,
                  size="%d B / %d 行" % (os.path.getsize(f4b), len(read_lines(f4b))))
        if g["error"]:
            s6.update(state="todo", detail=g["error"],
                      action="待人工：修 %s 的 yaml 格式后再查 status" % rel(f4b))
        elif g["ok"]:
            s6.update(state="done",
                      detail="四门槛 %d/%d 条过（默认集 %s）" % (
                          g["npass"], g["total"], g["ruleset"]))
        else:
            s6.update(state="todo",
                      detail="四门槛 %d/%d 条过、%d 条不过（默认集 %s）：%s" % (
                          g["npass"], g["total"], len(g["fails"]), g["ruleset"],
                          "；".join(g["fails"][:3])))
            s6["action"] = "待人工：按 lint 结果改 %s（出处漂移／id 撞集／缺改法）" % rel(f4b)
    res.append(s6)
    return res


def status_all():
    names = discover_skills()
    if not names:
        die_not_found("skills/ 下没有含 SKILL.md 的技能目录：%s" % rel(skills_root()))
    width = max(len(n) for n in names)
    out("[status] 技能进度：%d 个技能（S6 的 — ＝ 无 out/requests/<技能>_条款.yaml 可过闸，不是漏项）"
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
    p = resolve_skill_dir(raw)
    label = skill_label_from_dir(p)
    md = os.path.join(p, "SKILL.md")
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
        out("注意：S5 只按「表里有同判法／不同判法字样」判已完成；判定列实际只填了 %d/%d 行，"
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

    p = sub.add_parser("dups", help="同层字段法候选对 + 出 t03 需求单（仅候选）")
    p.add_argument("clause_list", help="条款清单 md")
    p.add_argument("--ruleset", default=os.path.join("rulesets", "v0.1_antidestroy"),
                   help="规则集目录（相对 promptgate 根或绝对路径）")
    p.set_defaults(fn=cmd_dups)

    p = sub.add_parser("rate", help="解析裁决表：同判法率与异常；0 合格 / 3 超门槛 / 4 异常未处置 / 5 未判完")
    p.add_argument("table", help="裁决表 md")
    p.add_argument("--total", type=int, default=None, help="新增条款总数（缺省=表内涉及的新条款去重数）")
    p.set_defaults(fn=cmd_rate)

    p = sub.add_parser("lint", help="查条款清单(--list) 或 规则集四门槛(--ruleset)；二选一")
    p.add_argument("clause_list", nargs="?", default=None,
                   help="条款清单 md（等同 --list，兼容旧写法；与 --ruleset 二选一）")
    p.add_argument("--list", dest="list_path", default=None, metavar="清单md",
                   help="清单模式：查出处行号/引文漂移/层名/id/表列数；有问题退 2")
    p.add_argument("--skill-dir", default="", help="技能目录（出处相对的兜底解析路径）")
    p.add_argument("--ruleset", default=None, metavar="名或路径",
                   help="规则集模式：86 条逐条跑门槛1/3/4/5，出表+统计；有不过退 7。"
                        "规则集名/路径同 check_sources（默认集 rulesets/v0.1_antidestroy）")
    p.set_defaults(fn=cmd_lint)

    p = sub.add_parser("apply", help="校验 yaml 片段并插入规则集（插在 items 末尾／retired: 之前）；失败不写或回滚")
    p.add_argument("fragment", help="yaml 片段（顶层列表，或含 items: 的映射）")
    p.add_argument("--ruleset", default=os.path.join("rulesets", "v0.1_antidestroy"),
                   metavar="名或路径", help="目标规则集（缺省 rulesets/v0.1_antidestroy）")
    p.add_argument("--dry-run", dest="dry_run", action="store_true",
                   help="只打印将插入的 yaml 文本与位置，不落盘")
    p.add_argument("--suffix", default="_h3",
                   help="id 与现有条目/片内重复时自动加的后缀（缺省 _h3）")
    p.set_defaults(fn=cmd_apply)

    p = sub.add_parser(
        "ai",
        help="把需求单交给模型并把答案落盘（复用 judge 文件通道）；不判对错、不入库",
        description="ai —— 只负责把需求单交给模型、把答案落盘，不判断对错，也不入库。\n"
                    "超时/空回答/error → exit 11（答案不写，另存 <out>.err.txt）；"
                    "超长或空壳需求单 → exit 2；--dry-run 不调 AI。",
        epilog="例：python skill_intake.py ai out/requests/h3-prompt-writing_02_抽取.md --dry-run\n"
               "     python skill_intake.py ai out/requests/h3-prompt-writing_02_抽取.md "
               "--reasoning medium\n"
               "上限按字符计（缺省 400000，可用 --max-chars 改）；需求单必须含「## 输出格式」"
               "或「yaml 片段」。结果文件头记来源/时间/tokens，末尾标「需人审→apply」。",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("request", help="需求单 md（survey/extract 出的成品单）")
    p.add_argument("--out", default=None,
                   help="结果文件路径；缺省＝需求单同目录 `<名>_结果.md`")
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
                    "S6 只在 out/requests/<技能>_条款.yaml 存在时，对默认集跑一次 lint\n"
                    "的四道门槛（现场调函数，不起子进程）；没有该文件标 —（不适用）。",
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

    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
