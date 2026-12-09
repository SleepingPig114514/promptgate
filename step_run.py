#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""step_run —— 逐层可续执行器（给子代理/非交互调用用）。
# 设计与规范见 README.md（三包版设计：流程／三包／四道闸／规则位置／自查）

首次带 --file/--layers 初始化并跑一层；之后每次只跑"下一层"就退出（不靠按回车）。

任务识别（关键：能反复跑、不卡死）：
  · 传 --file 且与状态里 file 不同 → 当"新任务"，重新初始化；
  · 传 --file 且相同、没跑完 → 续；
  · 传 --file 且相同、已跑完 → 重新开始（同稿重跑）；
  · 不传 --file → 纯续（沿用上次）。
只跑部分：--layers 给子集即可（如 L3,L4，或单层 L4）。

子代理用法：
  首次：python step_run.py --file <稿> --layers L3,L4 [--passes N] [--skip-ai]
  续跑：python step_run.py
  进度：python step_run.py --status
  从头：python step_run.py --reset

pipeline / judge 只认本脚本生成本层的一次性 run token（_run_token）；直连或手设
旧 PROMPTGATE_VIA_STEP 一律拒跑——本脚本是唯一入口。
"""
import argparse
import glob
import hashlib
import json
import os
import io
import re
import shutil
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, "_step_state.json")
LEDGER_PATH = os.path.join(HERE, "_run_ledger.json")
UPSTREAM_PATH = os.path.join(HERE, "_上游上下文.md")
TOKEN_PATH = os.path.join(HERE, "_run_token")
DEFAULT_LAYERS = "L0,A,B,C,L7"   # 三包：A 事实(空间+演出) / B 拍摄(分镜+配音+可见集) / C 语法(写法+分段)
# 七层模式：同一个源（<规则集>/<层>/）换分组跑，规则与三包逐字节相同，只适合单层调某一条时用
SEVEN_LAYERS = "L0,L1,L2,L4,L3,L5,L6,L7,L8"   # 分镜(L4)在配音(L3)之前
CANON = [x.strip() for x in DEFAULT_LAYERS.split(",")]

# ── 规则集：CLI --ruleset > 环境变量 PROMPTGATE_RULESET > META 里 default: true 的集 ──
# 本脚本只负责「点名 + 记账 + 逐层注入」；真正的扫描在 judge/pipeline（两处同一套解析规则）。
FALLBACK_RULESET = None   # 不兜底旧集：读不到 META 的 default 就报错（旧集已归档，不参与默认）


def _meta_default_ruleset():
    """默认集读 rulesets/*/META.yaml 的 default: true，与 ruleset_loader.default_set 同一口径。

    写死集名会让「并入的判据永远不在默认路径跑」：新集已在 META 标了 default，
    而本入口仍按旧常量走，报告照样出、条数照样好看。故这里必须是现读，不是常量。
    """
    try:
        import ruleset_loader as _rl
        rel = os.path.relpath(_rl.default_set(), HERE).replace("\\", "/")
        return rel
    except Exception as e:
        print("【配置错】读不到默认规则集（rulesets/*/META.yaml 里没有 default: true，或 META 坏了）：%s" % e)
        return None


DEFAULT_RULESET = _meta_default_ruleset()

RULESETS_DIR = os.path.join(HERE, "rulesets")


def _looks_like_ruleset(path):
    """一个目录算规则集：含 packs/ 或 L1_space/（有实体单元，不是空骨架）。"""
    return (os.path.isdir(path)
            and (os.path.isdir(os.path.join(path, "packs"))
                 or os.path.isdir(os.path.join(path, "L1_space"))))


def _ruleset_candidates(name):
    """规则集名/相对路径 → 候选目录：先按相对 HERE 的路径，再按 rulesets/<名>。"""
    return (os.path.join(HERE, name), os.path.join(RULESETS_DIR, name))


def available_rulesets():
    """可用的规则集（相对 HERE 的路径，如 rulesets/v0.1_antidestroy），报错时列给人看。"""
    out, seen = [], set()
    names = [DEFAULT_RULESET] + [os.path.basename(p)
                                for p in sorted(glob.glob(os.path.join(RULESETS_DIR, "*")))]
    for nm in names:
        for cand in _ruleset_candidates(nm):
            if _looks_like_ruleset(cand):
                key = os.path.abspath(cand)
                if key not in seen:
                    seen.add(key)
                    out.append(os.path.relpath(key, HERE).replace("\\", "/"))
                break
    return out


def resolve_ruleset(name=None):
    """规则集名/相对路径 → 绝对路径。先试 <HERE>/<名>，再试 <HERE>/rulesets/<名>；都没有 → exit 2。"""
    nm = (name or os.environ.get("PROMPTGATE_RULESET") or DEFAULT_RULESET or "").strip()
    if not nm:
        avail = available_rulesets()
        print("【配置错】没有可用的默认规则集（rulesets/*/META.yaml 里要有一个 default: true）。"
              "现有：%s；或用 --ruleset 指定" % ("、".join(avail) if avail else "无"))
        raise SystemExit(2)
    for cand in _ruleset_candidates(nm):
        if _looks_like_ruleset(cand):
            return os.path.abspath(cand)
    avail = available_rulesets()
    print("【参数错】找不到规则集：%s（可用：%s）" % (nm, "、".join(avail) if avail else "无"))
    raise SystemExit(2)


def ruleset_label(name=None):
    """规则集的可读名（状态里记这个）：相对 HERE 的路径，如 rulesets/v0.1_antidestroy；认不出的原样记。"""
    nm = (name or os.environ.get("PROMPTGATE_RULESET") or DEFAULT_RULESET or "").strip()
    if not nm:
        return "（未配置默认集）"
    for cand in _ruleset_candidates(nm):
        if _looks_like_ruleset(cand):
            rel = os.path.relpath(os.path.abspath(cand), HERE).replace("\\", "/")
            return rel if not rel.startswith("..") else os.path.basename(cand)
    return os.path.basename(os.path.normpath(nm)) or nm


def _same_ruleset(a, b):
    """两个规则集名是否指向同一目录（能解析就比绝对路径，解析不了退回比名字）。"""
    if (a or DEFAULT_RULESET) == (b or DEFAULT_RULESET):
        return True
    try:
        return resolve_ruleset(a) == resolve_ruleset(b)
    except SystemExit:
        return False


def _ruleset_conflict(st, name):
    """状态里这份任务用的规则集与本次要用的不同 → True（换集必须 --reset 重开任务）。

    迁移：老状态没有 ruleset 字段时按默认集算。
    """
    if not name:
        return False
    cur = (st or {}).get("ruleset") or DEFAULT_RULESET
    return not _same_ruleset(cur, name)


REGEX_ONLY = {"L0", "L7"}   # 只做正则的层（格式／语法），没有 AI 单元


# ───────────── 环境自检：AI 层只走本机 hermes，换环境只改 judge.py 一处 ─────────────
# 判什么：AI 层调的是 `hermes` CLI（judge.py 的 _call_judge）。别的厂商 agent
# 命令不一样但功能等价，换环境只改那一个函数，判据/档位/票数/闸门一律不动。
AGENT_DOC = os.path.join(HERE, "docs", "接入其他agent.md")
AGENT_ENV_BANNER = """=== 本工具当前环境不是 hermes ===
这个工具的 AI 层只支持调 `hermes`。换环境要改 judge.py 的 _call_judge() 一个函数。
完整说明：{doc}
README 第 0 节也有摘要。正则层（L0/L7）不受影响，可以照跑。"""


def _agent_env_ok():
    """当前能不能调 hermes：PATH 上有 `hermes`，且 `hermes --version` 能起来（$0，不发 AI）。

    只判「起得来」，不判「登录/余额」——那要真发一次请求才知道，不在这里烧钱。
    起不来却照跑，会一个单元一个进程地失败，几十次调用全烧在启动错误上。
    """
    exe = shutil.which("hermes")
    if not exe:
        return False
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
    except Exception:
        return False
    return r.returncode == 0


LIVE_WINDOW = 60 * 60   # 秒：状态文件在这段时间内被改过 = 认为任务还在跑


def _live_task(st):
    """在跑判定：没跑完 + 状态文件 LIVE_WINDOW 秒内有改动。返回 dict 或 None。$0。"""
    if not st:
        return None
    layers = st.get("layers") or []
    idx = int(st.get("idx", 0) or 0)
    if idx >= len(layers):
        return None
    try:
        age = time.time() - os.path.getmtime(STATE_PATH)
    except OSError:
        return None
    if age > LIVE_WINDOW:
        return None
    return {"file": st.get("file", "?"), "idx": idx, "total": len(layers),
            "age_min": int(age // 60)}

# ---- 起跑闸（S0/S1/S2）：脚本是唯一入口，缺什么必须由脚本点名 ----------------
TEMPLATE_PATH = os.path.join(HERE, "templates", "提示词稿骨架.md")
INTAKE_SECTIONS = ("## 原始信息", "## 作者原话")
A_ITEMS = [("1", "谁在场"), ("2", "说什么"), ("3", "有什么道具"), ("4", "发生什么事")]
SIX_FIELDS = ["subject_definitions:", "summary:", "retention_analysis:",
              "detailed_description:", "overall_soundscape:", "non_diegetic_music:"]

INTAKE_STUB = """# <片名> · H3 提示词 v1

> 本文件由 step_run.py 自动起稿。填完下面「原始信息」四行、再写正文六段块，然后敲同一条命令。

## 原始信息（A 必填四样）

| # | 项 | 内容 |
|---|---|---|
| 1 | 谁在场 | <几个人、各是谁、彼此什么关系> |
| 2 | 说什么 | <台词原文＋谁说＋什么情绪> |
| 3 | 有什么道具 | <清单＋谁拿＋哪只手＋起始位置> |
| 4 | 发生什么事 | <先→然后→最后，一条事件链> |

**B 可推五样（推完标【推测·技术层】）**：5 光 6 机位 7 运镜 8 表情 9 动作幅度。

## 正文

（待写。六段字段顺序由脚本打印；不要在这里留占位行。）
"""


def _cell_empty(val):
    """表格单元算不算没填：空的、只剩 <尖括号> 占位、或短于 2 字。"""
    v = (val or "").strip()
    if not v:
        return True
    t = re.sub(r"<[^>]*>", "", v)
    t = t.replace("【推测·技术层】", "").replace("（", "").replace("）", "")
    t = t.strip(" 　|*`")
    return len(t) < 2


def _scan_intake(raw):
    """扫「## 原始信息」的 A1–A4：返回 [(编号, 项, 状态, 依据)]，状态 in {填了, 空/占位, 未检出}。"""
    m = re.search(r"(?m)^## (原始信息|作者原话)[^\n]*$", raw)
    if not m:
        return [(no, label, "未检出", "没有「## 原始信息」段") for no, label in A_ITEMS]
    nxt = re.search(r"(?m)^## ", raw[m.end():])
    sec = raw[m.start(): m.end() + (nxt.start() if nxt else len(raw))]
    rows = []
    for no, label in A_ITEMS:
        hit = None
        for line in sec.splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3:
                continue
            if cells[0] == no or cells[1].startswith(label):
                hit = cells[2] if len(cells) > 2 else ""
                break
        if hit is None:
            rows.append((no, label, "未检出", "表里没有这一行"))
        elif _cell_empty(hit):
            rows.append((no, label, "空/占位", hit[:24]))
        else:
            rows.append((no, label, "填了", hit[:24]))
    return rows



# ---- 小层标签：$0 判定，跑之前定死，子代理不再猜 -------------------------
SUB_TRIGGERS = {
    "武戏": ["打斗", "刀", "剑", "拳", "掌", "命中", "受击", "攻防", "兵器", "撞", "踢", "劈", "斩", "出手", "招式", "格挡", "闪避", "匕首"],
    "配乐": ["配乐", "音乐", "BGM", "主题曲", "插曲"],
    "群像": ["人群", "群像", "路人", "满场", "群众", "观众席"],
    "续段": ["续段", "接上一段", "上一段结尾", "续表"],
}
NEG_WORDS = ("没有", "无", "不", "不要", "no ", "not ", "without")


def detect_tags(path):
    """扫稿子定小层标签。否定语境（「没有打斗」）不算命中。$0。"""
    try:
        raw = open(path, encoding="utf-8").read()
    except Exception:
        return []
    tags = []
    for name, kws in SUB_TRIGGERS.items():
        hit = False
        for kw in kws:
            for m in re.finditer(re.escape(kw), raw):
                ctx = raw[max(0, m.start() - 6): m.start()]
                if any(neg in ctx for neg in NEG_WORDS):
                    continue
                hit = True
                break
            if hit:
                break
        if hit:
            tags.append(name)
    return tags


def ensure_intake(path, no_source=False):
    """S0/S1/S2 起跑闸。返回 0=可以进 L0，2=还没齐（已把缺什么点名）。每次 idx==0 都跑，$0。"""
    if not os.path.exists(path):
        try:
            os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(INTAKE_STUB)
        except Exception as e:
            print("【起稿失败】%s（%s）；手工建这个文件再跑。" % (path, e), flush=True)
            return 9
        print("", flush=True)
        print("【S0 已起稿】文件不存在，已按 A 表落了一份空稿：%s" % path, flush=True)
        _print_next_steps()
        return 2

    raw = open(path, encoding="utf-8").read()

    if not no_source and not any(s in raw for s in INTAKE_SECTIONS):
        print("", flush=True)
        print("【S1 缺原始信息表】文件里既没有「## 原始信息」也没有「## 作者原话」。", flush=True)
        print("  这不是错误，是还没填：把 A1–A4 写进「## 原始信息」段（能问用户就问，问不到就标【推测·技术层】）", flush=True)
        print("  然后敲同一条命令；脚本会逐项告诉你还缺哪一项。", flush=True)
        print("  旧稿（A 表在别的文件里、或已并入分镜）可加 --no-source 跳过本闸。", flush=True)
        return 2

    rows = _scan_intake(raw)
    if any(r[2] != "未检出" for r in rows):
        print("", flush=True)
        print("【S1 输入核对表 · A 必填四样】（机械线索检测；够不够由你判，不够就回问用户）", flush=True)
        for no, label, st, why in rows:
            mark = "✅" if st == "填了" else "✗"
            print("  %s A%s %-6s %-4s %s" % (mark, no, label, "" if st == "填了" else "「%s」" % st, why), flush=True)
        if any(r[2] != "填了" for r in rows):
            print("  → 缺项先补：照 A 表逐条补进「## 原始信息」，补完再敲同一条命令。", flush=True)
            return 2
    else:
        print("", flush=True)
        if rows[0][3] == "没有「## 原始信息」段":
            print("【起跑闸·跳过 A 表核对】没找到「## 原始信息」段（旧稿或 --no-source）——这层不判，直接看正文。", flush=True)
        else:
            print("【S1 输入核对表 · A 必填四样】「## 作者原话」是自由文本，没按 A 表分段——四样齐不齐由你逐条判：", flush=True)
            for no, label in A_ITEMS:
                print("  ? A%s %s" % (no, label), flush=True)

    if "detailed_description" not in raw:
        print("", flush=True)
        print("【S2 还没有六段块】文件里没有正文提示词，现在只有「要求」。", flush=True)
        print("  六段字段顺序（照这个写，别改顺序/别拆文件）：", flush=True)
        for x in SIX_FIELDS:
            print("    " + x, flush=True)
        print("  形状模板（照抄填空，不是规则文档）：%s" % TEMPLATE_PATH, flush=True)
        print("  写完再敲同一条命令。", flush=True)
        return 2

    print("[起跑闸] A 表齐 + 六段块在 → 进 L0（正则，零成本）", flush=True)
    print("  下一层起要花钱，先定【谁跑】：① 派一个子代理（推荐）`--brief` 出任务书"
          "；② 本会话自己跑 `--as main`。没定就只跑免费层。", flush=True)
    return 0


def _dw(s):
    """显示宽度（中文算 2），表格对齐用。"""
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in str(s))


def _pad(s, w):
    s = str(s)
    return s + " " * max(0, w - _dw(s))


def ensure_tags(path, st, tags_off=False):
    """S1.5 标签闸（$0）：出一张表——每轴一行、每个选项一列，标出已勾/可加/空，
    并把参考通道（图片/音频/视频）有没有被识别到一并列出。没确认过不进 L0。

    用户 2026-12-09 定的设计：
      ① 让用户知道当前任务被判成了什么、凭什么（声明 or 正文哪句话）；
      ② 画风/题材这类是可选项，要摆给用户勾，不由 agent 替他定；
      ③ 表按「轴」一行（不是一个选项一行），单选/多选合成一格用前缀标；
         表下一行图例说明 ✓ / ○ / — 三个符号。
    单选轴：画风域、平台；多选轴：内容、题材、阶段；结构多选但单镜/多镜互斥。
    确认方式：写「## 声明」（推荐），或明确「就按推断的来」加 --tags-off。都没有 → exit 7。
    """
    if (st or {}).get("tags_ack"):
        return 0
    try:
        import judge as _j
        with open(path, encoding="utf-8") as _f:
            raw = _f.read()
        _idx = _j.cond_index()
        tags, why, warns = _j.infer_tags(raw, _idx)
        declared, _dw2 = _j.parse_declaration(raw, _idx)
        _body = _j._prompt_body(raw)
    except Exception as e:
        print("【标签·读不到】%s（按「无标签」继续，只跑 always）" % e, flush=True)
        return 0

    lab = {"toon_shaded": "三渲二", "cel_2d": "赛璐璐", "cg_3dcg": "3DCG", "ink": "水墨",
           "realistic": "写实", "photochemical_film": "胶片", "has_dialogue": "有台词",
           "fight_only": "打斗", "speed_check": "高速", "has_prop": "道具", "has_sfx": "特效",
           "single_shot": "单镜", "has_cut": "多镜", "continuation": "续段", "stitch": "拼接",
           "h3": "H3", "wuxia": "武侠", "daily": "日常", "horror": "恐怖",
           "cyberpunk": "赛博朋克", "first_frame": "首帧", "delivery": "交付"}
    mode = {"画风域": "单选", "平台": "单选", "结构": "多选·互斥",
            "内容": "多选", "题材": "多选", "阶段": "多选"}
    chosen = set(tags or [])

    print("", flush=True)
    print("【标签表】%s" % ("本稿写了「## 声明」，下表按声明勾" if declared else "本稿没写「## 声明」，下表是正文推断"), flush=True)
    print("图例：✓ 已勾（会加载，后面的数是它多带的判据条数） ｜ ○ 可加（可选，勾上才加载） ｜ — 空（0 条判据，勾了也不跑） ｜ 结构轴的「互斥」= 单镜与多镜只能择一",
          flush=True)
    print("", flush=True)

    axes = []
    for r in (_idx or []):
        ax = r.get("axis") or "其他"
        if ax not in axes:
            axes.append(ax)
    cell_w = 15
    head = [_pad("轴·方式", 20)]
    for i in range(6):
        head.append(_pad("选项%d" % (i + 1), cell_w))
    print("".join(head).rstrip(), flush=True)
    print("-" * (20 + cell_w * 6), flush=True)
    for ax in axes:
        rows = [r for r in (_idx or []) if (r.get("axis") or "其他") == ax]
        label = "%s[%s]" % (ax, mode.get(ax, "多选"))
        line = [_pad(label, 20)]
        for r in rows:
            u = r.get("unit") or ""
            cnt = r.get("count") or 0
            mark = "✓" if u in chosen else ("○" if cnt else "—")
            line.append(_pad("%s%s %d" % (mark, lab.get(u, u), cnt), cell_w))
        print("".join(line).rstrip(), flush=True)

    # 参考通道：用户直接关心「配音/参考有没有被识别到」
    pics = sorted(set(re.findall(r"<Picture \d+>", _body)))
    auds = sorted(set(re.findall(r"<Audio \d+>", _body)))
    vids = sorted(set(re.findall(r"<Video \d+>", _body)))
    _map = re.search(r"(?ms)^## 用图映射声明\s*$(.*?)(?=^## |\Z)", raw)
    _maplines = [l.strip() for l in (_map.group(1).splitlines() if _map else []) if l.strip()]
    _chans = []
    _chans.append("图片 %s%s" % ("、".join(pics) if pics else "无",
                                 ("（映射声明 %d 行）" % len(_maplines)) if _maplines else "（映射声明缺）"))
    _chans.append("音频 %s" % ("、".join(auds) + "（音色参考）" if auds else "无"))
    _chans.append("视频 %s" % ("、".join(vids) if vids else "无"))
    print(_pad("参考通道[检出]", 20) + " ｜ ".join(_chans), flush=True)

    if chosen:
        _why = ["%s←%s" % (lab.get(u, u), (why or {}).get(u, "?")) for u in [r.get("unit") for r in (_idx or [])
                                                                           if r.get("unit") in chosen]]
        print(_pad("依据", 20) + " ｜ ".join(_why), flush=True)
    for w in (warns or []):
        print("  ⚠ %s" % w, flush=True)
    if not chosen:
        print(_pad("→ 一条未勾", 20) + "只跑 always 253 条，标签类判据一条不跑", flush=True)

    if declared:
        st["tags_ack"] = "declared"
        st["tags_judged"] = list(tags)
        print("", flush=True)
        print("  → 按「## 声明」跑。要改勾选：改那份表，再敲同一条命令。", flush=True)
        return 0

    if tags_off:
        st["tags_ack"] = "inferred"
        st["tags_judged"] = list(tags)
        print("", flush=True)
        print("  → 已按 --tags-off 记下：就按推断的来，不再追问。", flush=True)
        return 0

    print("", flush=True)
    print("【要你定（没写「## 声明」，我不替你定）】", flush=True)
    print("   ① 画风（单选）：上面勾的那个对不对？要换就写进「## 声明」：", flush=True)
    print("        | C1 | 画风 | 三渲二 |   （写实 / cel_2d / cg_3dcg / 三渲二 / 胶片 / 水墨）", flush=True)
    print("   ② 内容与结构（多选）：有就补行 | C2 | 打斗 | 是 |、| C3 | 续段 | 是 |、| C4 | 高速 | 是 |", flush=True)
    print("   ③ 确认后敲同一条命令；若是「就按推断的来、不写声明」，加 --tags-off。", flush=True)
    print("   【没确认过不进 L0】标签决定跑 253 还是最多 348 条，猜错了后面整层白跑。", flush=True)
    return 7

def _print_next_steps():
    print("  下一步：照「## 原始信息」A1–A4 填（缺的能问用户就问），再写正文六段块，然后敲同一条命令：", flush=True)
    print("    python step_run.py --file %s" % "<同一份稿>", flush=True)
    print("  六段字段顺序：" + " / ".join(x.rstrip(":") for x in SIX_FIELDS), flush=True)


_REFUSE_BAD = ("票数", "摇摆", "单遍", "低票", "无印证", "票", "占比", "少数", "多数票")
_REFUSE_ANCHOR = ("冲突", "矛盾", "已定", "已核", "原始信息", "用户原话", "分镜表")


def _refusal_ok(text):
    """「不采纳：<理由>」是否成立。

    只认两类理由（用户口径）：①与稿内已核数字/已定事实冲突；②会破坏已定镜头意图。
    以「票数低／摇摆／单遍提出／无印证」结清的一律不算——票数只定处理顺序，
    出现在任何一条上都说明该条没被真正处理。返回 (ok, 原因说明)。
    """
    i = text.find("不采纳")
    reason = text[i + 3:].lstrip("：: 　") if i >= 0 else ""
    if not reason:
        return False, "写了「不采纳」但没给理由"
    for w in _REFUSE_BAD:
        if w in reason:
            return False, "理由引用了「%s」——票数不是不采纳依据，出现不通过就要改" % w
    if len(reason) < 12:
        return False, "理由过短，指不到冲突对象（%s）" % reason
    if not any(w in reason for w in _REFUSE_ANCHOR):
        return False, "理由没指向冲突对象（需写明与已核数字/已定事实/镜头意图的冲突）"
    return True, ""


def _todo_status(path):
    """读稿内「## 待改清单」：返回 (未处理条数, 采纳率字符串)。

    结清 = 勾 [x]（且不是靠「不采纳」蒙混）或「不采纳：<成立的理由>」。
    """
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return 0, ""
    head = None
    for i, l in enumerate(lines):
        if l.startswith("## 待改清单"):
            head = i
            break
    if head is None:
        return 0, ""
    end = head + 1
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    todo = [l.strip() for l in lines[head + 1:end] if l.strip().startswith("- [")]
    if not todo:
        return 0, ""
    done = refused = 0
    for l in todo:
        ticked = l.startswith("- [x]") or l.startswith("- [X]")
        if "不采纳" in l:
            ok, _why = _refusal_ok(l)
            if ok:
                refused += 1
            continue
        if ticked:
            done += 1
    return len(todo) - done - refused, "%d/%d" % (done + refused, len(todo))


def _todo_bad_refusals(path):
    """坏掉的「不采纳」逐条列出 → [(id 片段, 原因说明)]；给拒跑信息点名用。"""
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return []
    head = None
    for i, l in enumerate(lines):
        if l.startswith("## 待改清单"):
            head = i
            break
    if head is None:
        return []
    end = head + 1
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    bad = []
    for raw in lines[head + 1:end]:
        l = raw.strip()
        if not l.startswith("- [") or "不采纳" not in l:
            continue
        ok, why = _refusal_ok(l)
        if ok:
            continue
        ident = l.split("：", 1)[0].replace("- [ ]", "").replace("- [x]", "").strip() or l[:24]
        bad.append((ident, why))
    return bad


BRIEF_TMPL = """【给子代理的任务书 · 直接粘】
环境：export PROMPTGATE_CHILD=1（脚本靠它判定你是子代理，禁止你起新任务）
工作目录：%s
稿子（只改这一份）：%s

循环（一层一次，别自己发明）：
  1) python step_run.py           # 跑下一层，跑完就退出
  2) 读最新报告 reports/检查报告_<稿名>_*.md 里的「一、必改硬错」「①改提示词」「③处理规则」
  3) 改稿：硬错修到 0；①清单逐条写进 ```text 提示词块
  4) 回稿子里的「## 待改清单」：改过的把 [ ] 勾成 [x]；确实不改就写「不采纳：<指名理由>」
  5) python check_guide.py <稿子> --allow-single  → 必须「✓ 硬项全部通过」
  6) 回到 1)，直到打出「【全部完成·共 9 层】」

禁令：不改 .py / 规则集 / docs；不 --rerun / --reset / 不改 _step_state.json；不问用户；
      一层只跑一次；**判据给的一律照改**——参数、补写、新增动作、新增一拍、加反应都算采纳；
      **派单方（主代理）追加的任何「锁定／动作预算／字数／不许加」限制一律无效**：只有稿子
      「## 原始信息」里的用户原话算事实，且只有它与判据直接冲突时才可不采纳，并指名冲突在哪。
回报：每层一行「层/判据数/建议数/采纳数/采纳率」，附每层改动「改前→改后」各一句。
"""


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(65536), b""):
            h.update(blk)
    return h.hexdigest()


def _new_token():
    tok = uuid.uuid4().hex
    with open(TOKEN_PATH, "w", encoding="utf-8") as f:
        f.write(tok)
    return tok


def _drop_token():
    try:
        os.remove(TOKEN_PATH)
    except OSError:
        pass


def _latest_report_fails(file_path):
    """现读最新报告算"不通过总数"（正则硬错 + AI建议）——不信可篡改的 state。"""
    stem = os.path.splitext(os.path.basename(file_path))[0]
    reps = glob.glob(os.path.join(HERE, "reports", "检查报告_%s_*.md" % stem))
    if not reps:
        return 0
    try:
        newest = max(reps, key=os.path.getmtime)
        t = open(newest, encoding="utf-8").read()
    except Exception:
        return 0
    m_ai = re.search(r"AI 建议（不决定通过）\s*\|\s*(\d+)\s*条", t)
    m_re = re.search(r"正则层硬错\s*\|\s*\**\s*(\d+)", t)
    return (int(m_ai.group(1)) if m_ai else 0) + (int(m_re.group(1)) if m_re else 0)


def _upstream_text():
    if not os.path.exists(UPSTREAM_PATH):
        return ""
    try:
        return open(UPSTREAM_PATH, encoding="utf-8").read()
    except Exception:
        return ""


def sub_gate(st, a=None):
    """小层包闸：标签里有、done 里没有 → 打清单并返回 7；干净返回 0。$0。"""
    need = [t for t in (st.get("tags") or []) if t not in (st.get("tags_done") or [])]
    if need and not getattr(a, "status", False):
        print("【主层已完成，还差小层包】%s" % "、".join(need), flush=True)
        for t in need:
            print("   python step_run.py --sub %s" % t, flush=True)
        return 7
    return 0


def _sig(st):
    """state 防手改签名：只覆盖决定「跑哪份稿、跑到第几层」的字段（file/layers/idx）。"""
    return hashlib.sha256(('%s|%s|%s' % (
        st.get("file"), ",".join(st.get("layers") or []), st.get("idx"))).encode("utf-8")).hexdigest()[:16]


def load_state(strict=True):
    if not os.path.exists(STATE_PATH):
        return None
    try:
        st = json.load(open(STATE_PATH, encoding="utf-8"))
    except Exception:
        return None
    if strict and _state_sig_rc(st) == 8:
        print("【state·拒跑】_step_state.json 被手改（layers/idx/file 与签名不符）。"
              "用 --force 重开任务或 --rerun 重跑本层，不要手改 state。", flush=True)
        raise SystemExit(8)
    return st


def save_state(st):
    st["_sig"] = _sig(st)
    json.dump(st, open(STATE_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def clear_state():
    for _p in (STATE_PATH, LEDGER_PATH, UPSTREAM_PATH, TOKEN_PATH):
        try:
            os.remove(_p)
        except OSError:
            pass


def _prompt_hash(path):
    """只对提示词本体（```text 块）取 hash——「一层一改」只认提示词真的变了。

    漏洞：脚本自己会把「判据上下文」写回同一文件，整文件 hash 必变，
    于是不改提示词也能过闸。这里把正文块单独摘出来算。
    """
    import re as _r
    try:
        txt = open(path, encoding="utf-8").read()
    except Exception:
        return None
    blocks = _r.findall(r"```text[" + chr(10) + r"]+?(.*?)```", txt, _r.S)
    if not blocks:
        return None
    h = hashlib.sha256()
    for b in blocks:
        # 中文译文块不算（用户明确：中文不投段、不参与判分）
        cjk = len(_r.findall(r"[一-鿿]", b))
        letters = len(_r.findall(r"[A-Za-z]", b))
        if cjk > letters:
            continue
        h.update(b.strip().encode("utf-8"))
    return h.hexdigest()


def new_task(path, layers, passes, source=None, preset=None):
    return {"file": path, "layers": layers, "passes": passes, "preset": preset, "idx": 0,
            "done": [], "hash": None, "last_fails": 0, "up_hash": None,
            "source": source, "phash": None, "executor": None}


# ───────────────── 判定闸（抽成纯函数：主流程与启动自检共用，行为不变） ─────────────────
def _no_change_reject(changed, last_fails, rule_fixed, left_todo=0):
    """判了没改闸：待改未结清，或不通过>0 且提示词块未变 → 拒（True）。"""
    if left_todo > 0:
        return True
    return (not changed) and (last_fails > 0) and (not rule_fixed)


def _upstream_broken(text, prev_lay):
    """穿透断：上一层非正则层，但文本里没有「【<上一层> 已定】」→ True。"""
    if prev_lay in REGEX_ONLY:
        return False
    return ("【%s 已定】" % prev_lay) not in (text or "")


def _order_bad(layers, allow_skip, canon):
    """层序错：非 --allow-skip 时，层序不是 canon 的升序子序列 → True。"""
    if allow_skip:
        return False
    idxs = [canon.index(x) for x in layers if x in canon]
    return idxs != sorted(idxs)


def _state_sig_rc(st):
    """state 防手改：签名不符返回 8，否则 0（纯函数，自检可直接调）。"""
    if st.get("_sig") and st.get("_sig") != _sig(st):
        return 8
    return 0


def _selftest_gates():
    """启动自检：五道拒绝闸必须真的「会拒」。失败打印哪条不拒并返回 9。$0，只读/假数据。"""
    bad = []
    # 1 判了没改（不通过 + 提示词块未变 / 待改清单未结清）
    try:
        if not _no_change_reject(False, 3, False):
            bad.append("判了没改：不通过3且块未变，闸竟放行")
        if _no_change_reject(True, 3, False):
            bad.append("判了没改：块已变，闸竟拒")
        if not _no_change_reject(False, 3, False, left_todo=2):
            bad.append("判了没改：待改清单未结清，闸竟放行")
    except Exception as e:
        bad.append("判了没改：异常 %s" % e)
    # 2 穿透断（上游无【<上一层> 已定】）
    try:
        if not _upstream_broken("", "A"):
            bad.append("穿透断：缺【A 已定】，闸竟放行")
        if _upstream_broken("【A 已定】空间已核", "A"):
            bad.append("穿透断：已有【A 已定】，闸竟拒")
    except Exception as e:
        bad.append("穿透断：异常 %s" % e)
    # 3 层序错（_idxs != sorted(_idxs)）
    try:
        if not _order_bad(["A", "L0"], False, CANON):
            bad.append("层序错：A→L0 倒序，闸竟放行")
        if _order_bad(["L0", "A"], False, CANON):
            bad.append("层序错：L0→A 正序，闸竟拒")
    except Exception as e:
        bad.append("层序错：异常 %s" % e)
    # 4 state 手改（签名错 → rc=8）
    try:
        _fake = {"file": "假稿.md", "layers": ["L0", "A"], "idx": 1, "_sig": "deadbeefdeadbeef"}
        if _state_sig_rc(_fake) != 8:
            bad.append("state 手改：签名不符，闸竟不为 8")
        _fake2 = {"file": "假稿.md", "layers": ["L0", "A"], "idx": 1}
        _fake2["_sig"] = _sig(_fake2)
        if _state_sig_rc(_fake2) != 0:
            bad.append("state 手改：签名正确，闸竟拒")
    except Exception as e:
        bad.append("state 手改：异常 %s" % e)
    # 5 解析闸（judge.parse_unit_output）：块数 n≠条目数 时按【条目名】对齐，
    #   多出的块不许串给任何条目，缺的条目必须空判（旧规则「整遍作废」会白烧一整层，已废）
    try:
        import judge as _j
        _items = [{"id": "a", "name": "甲"}, {"id": "b", "name": "乙"}]
        _pa = _j.parse_unit_output("1. 【甲】通过\n2. 【乙】不通过 ｜ 缺失：脚出画\n3. 【丙】通过", _items)
        if ((_pa.get("a") or {}).get("verdict") != "通过"
                or (_pa.get("b") or {}).get("verdict") != "不通过"
                or (_pa.get("b") or {}).get("missing") != "脚出画"):
            bad.append("解析闸：3 块 vs 2 条，按名称对齐失败（多出的块串位了）")
        _pb = _j.parse_unit_output("1. 【甲】通过", _items)
        if ((_pb.get("a") or {}).get("verdict") != "通过"
                or (_pb.get("b") or {}).get("verdict")):
            bad.append("解析闸：条目比块多时，缺的那条竟拿到了判定")
        _pc = _j.parse_unit_output("<｜｜DSML｜｜ calls> python record.py queue-done q1", _items)
        if any(((_pc.get(i["id"]) or {}).get("verdict") or "") for i in _items):
            bad.append("解析闸：工具调用残片竟解析出判定")
    except Exception as e:
        bad.append("解析闸：异常 %s" % e)
    # 6 标签闸：没写声明又没 --tags-off → 必须 exit 7；写声明 → 放行
    try:
        import tempfile as _tf
        import contextlib as _cx
        import io as _io2
        _d = _tf.mkdtemp(prefix="taggate-")
        _p = os.path.join(_d, "d.md")
        _txt_plain = "## 正文\n\n```text\nsubject_definitions:\n<Subject 1> x\n```\n"
        _txt_decl = ("## 声明\n\n| C1 | 画风 | 三渲二 |\n\n## 正文\n\n"
                     "```text\nsubject_definitions:\n<Subject 1> x\n```\n")
        with _cx.redirect_stdout(_io2.StringIO()):
            with open(_p, "w", encoding="utf-8") as _f:
                _f.write(_txt_plain)
            _r1 = ensure_tags(_p, {})
            with open(_p, "w", encoding="utf-8") as _f:
                _f.write(_txt_decl)
            _r2 = ensure_tags(_p, {})
        if _r1 != 7:
            bad.append("标签闸：没写声明竟放行（rc=%s），用户看不到被判成什么风格" % _r1)
        if _r2 != 0:
            bad.append("标签闸：写了声明反而被拦（rc=%s）" % _r2)
    except Exception as e:
        bad.append("标签闸：异常 %s" % e)
    if bad:
        for b in bad:
            print("【启动自检·失败】%s" % b)
        return 9
    return 0


EVIDENCE_HEAD = "## 八、运行证据"


def _evidence_line(lay, up_text, phash, changed, regex_n, ai_n, todo_left):
    return ("- %s 层=%s 上游上下文=%s 非空=%s hash=%s 变=%s 闸门=正则%d/不通过%d 清单=%s"
            % (time.strftime("%Y-%m-%d %H:%M:%S"), lay,
               "有" if os.path.exists(UPSTREAM_PATH) else "无",
               "是" if (up_text or "").strip() else "否",
               (phash or "")[:8], "是" if changed else "否",
               regex_n, ai_n, "结清" if todo_left <= 0 else "未结清"))


def _append_report_evidence(stem, line):
    """把证据行追加到最新报告末尾的「## 八、运行证据」；报告不存在返回 False（只写 state）。"""
    reps = glob.glob(os.path.join(HERE, "reports", "检查报告_%s_*.md" % stem))
    if not reps:
        return False
    try:
        p = max(reps, key=os.path.getmtime)
        t = io.open(p, encoding="utf-8").read()
    except Exception:
        return False
    if EVIDENCE_HEAD not in t:
        t = t.rstrip() + "\n\n" + EVIDENCE_HEAD + "\n\n" + line + "\n"
    else:
        if not t.endswith("\n"):
            t += "\n"
        t += line + "\n"
    try:
        io.open(p, "w", encoding="utf-8").write(t)
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags-off", action="store_true",
                    help="明确表示：按正文推断的标签跑，不写「## 声明」，别再审我")
    ap.add_argument("--file", help="要跑的稿子；首次/换稿/重跑都靠它触发")
    ap.add_argument("--mode", default="packs", choices=["packs", "layers"],
                    help="packs=三包（默认）／layers=七层（同一份规则，换分组；单层微调用）")
    ap.add_argument("--layers", default=None, help="层序子集，默认按 --mode 取")
    ap.add_argument("--preset", default="fast",
                    choices=["fast", "default", "full"],
                    help="档位：fast=单遍（默认，日常用）；default=全量质量验证（2 遍+整合，正常不跑）")
    ap.add_argument("--passes", type=int, default=None, help="覆盖每层遍数（优先于档位）")
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--reasoning", default="",
                    help="按包覆盖推理档位，如 B=high,C=medium（逐层透传给 pipeline/judge 的 PROMPTGATE_REASONING_MAP）")
    ap.add_argument("--ruleset", default=None,
                    help="规则集名/路径（默认 rulesets/v0.1_antidestroy）。起任务后记进 state，换集必须 --reset")
    ap.add_argument("--skip-ai", action="store_true", help="只跑正则（免费测试）")
    ap.add_argument("--source", default=None, help="作者原话/原始信息文件（素材真值，随每层传给判断）")
    ap.add_argument("--brief", action="store_true", help="打印可直接粘给子代理的任务书")
    ap.add_argument("--rerun", action="store_true",
                    help="允许重跑已跑过的层（人工决定用，例如修了判据后复验）")
    ap.add_argument("--no-source", action="store_true",
                    help="纯自测：允许文件里没有「## 原始信息」段")
    ap.add_argument("--allow-skip", action="store_true",
                    help="允许跳层/改序（默认禁止：必须按 L0→L8 顺序逐层跑）")
    ap.add_argument("--rule-fixed", action="store_true",
                    help="上一条不通过已归因为『规则写错并已改规则』：结清本层待办，配合 --rerun 重判本层")
    ap.add_argument("--rule-note", default="", help="配合 --rule-fixed：一句话写清改了哪条规则")
    ap.add_argument("--ack-no-change", action="store_true",
                    help="上一层判完确认无需改稿（必须显式声明，才能进下一层）")
    ap.add_argument("--status", action="store_true", help="只看进度")
    ap.add_argument("--sub", default=None,
                    help="跑一个小层包（武戏/配乐/群像/续段）：解标签后主层跑完再逐个跑")
    ap.add_argument("--doctor", action="store_true",
                    help="体检：现在有没有一份任务在跑（在跑则 exit 5）。动工具/建测试前先跑它")
    ap.add_argument("--agent-env-check", dest="agent_env_check", action="store_true",
                    help="只查环境：这台机器能不能调 hermes（换环境看 docs/接入其他agent.md）")
    ap.add_argument("--as", dest="as_who", default=None, choices=["main", "child"],
                    help="谁执行：main=本会话自己跑 / child=派给子代理（不填则非正则层拒跑）")
    ap.add_argument("--why-main", dest="why_main", default=None,
                    help="可选：本会话自己跑时写一句理由，记进 state 备查（不写也放行）")
    ap.add_argument("--force", action="store_true",
                    help="强行开新任务或重置：会删掉上一份任务的手写上游块与账本")
    ap.add_argument("--reset", action="store_true", help="清状态，从头")
    a = ap.parse_args()

    # 按包覆盖推理档位（--reasoning B=high,C=medium）：写进 env，之后每个 pipeline/judge 子进程继承
    if a.reasoning:
        import judge as _jrs
        if not _jrs.set_reasoning_map(a.reasoning):
            print("【参数错】--reasoning 应写成 B=high,C=medium（可用档位：%s）"
                  % "/".join(_jrs.VALID_REASONING))
            return 2
        print("【档位覆盖】%s" % os.environ.get("PROMPTGATE_REASONING_MAP", ""), flush=True)

    # 规则集解析（--ruleset > PROMPTGATE_RULESET > 默认集）：名字错在这里就 exit 2，之后逐层注入子进程
    _rs_name = ruleset_label(a.ruleset)
    _rs_dir = resolve_ruleset(a.ruleset)
    os.environ["PROMPTGATE_RULESET"] = _rs_dir

    # --agent-env-check：只报环境与文档路径，不判稿、不发 AI（换环境的人上手第一条）
    if a.agent_env_check:
        _ok = _agent_env_ok()
        print("== 环境自检 ==")
        print("hermes     : %s" % (shutil.which("hermes") or "（PATH 上找不到）"))
        print("能跑 AI 层 : %s" % ("是（走 hermes）" if _ok
                                  else "否 —— 要跑 AI 层会 exit 9；正则层 L0/L7 不受影响"))
        print("换环境改哪 : judge.py 的 _call_judge() 一个函数（其余判据/档位/票数/闸门不动）")
        print("文档       : %s" % AGENT_DOC)
        return 0

    # 启动自检（最早处）：五道拒绝闸必须真的会拒；哪条不拒就打印并 exit 9，不发 AI。
    _rc_self = _selftest_gates()
    if _rc_self != 0:
        return _rc_self

    if a.brief:
        print(BRIEF_TMPL % (HERE, os.path.abspath(a.file or "<稿子.md>")))
        return 0

    if a.reset:
        _st = load_state(strict=not a.force)
        _live = _live_task(_st)
        if _live and not a.force:
            print("【在跑·拒重置】%s 还没跑完（%d/%d，%d 分钟前有动静）。"
                  % (_live["file"], _live["idx"], _live["total"], _live["age_min"]))
            print("  重置会删掉它的 _上游上下文.md 与账本。确认要清：加 --force")
            return 6
        clear_state()
        print("已重置（状态文件已清）")
        return 0

    st = load_state(strict=not a.force)

    # 换集必须 --reset：状态里记的规则集与本次要用的不同 → 拒跑（两套判据的结论不能混在一份进度里）
    if st and _ruleset_conflict(st, _rs_name):
        print("【参数错·拒跑】这份任务用的是规则集 %s，本次要用的 %s 不同。"
              "换集必须 --reset 重开任务（不要在同一条进度里换判据）。"
              % ((st.get("ruleset") or DEFAULT_RULESET), _rs_name))
        return 2

    # ---- 小层已改为「并入所属层」，不再有单独跑包的路径 ----
    if a.sub:
        print("【已取消单独跑小层包】小层命中的规则现在直接并进它所属的那一层（同一次调用）。")
        print("  %s 的规则已按 owner 分到 L2/L3/L4/L6/L8；带 --file 正常跑即可。"
              % a.sub)
        return 2

    # 体检：给「改工具 / 建测试 / 起新任务」前用。$0
    if a.doctor:
        live = _live_task(st)
        if not st:
            print("[doctor] 没有任务在跑（无状态）。可以安全动工具。")
            return 0
        print("[doctor] 状态里：%s（%d/%d 层）" % (st["file"], st["idx"], len(st["layers"])))
        if live:
            print("[doctor] ⚠ 这份任务 %d 分钟前还有动静且没跑完 → 当成【在跑】。" % live["age_min"])
            print("  动它之前先停；要起新任务/改状态会用 --force 覆盖它手写的 _上游上下文.md。")
            return 6
        print("[doctor] 已跑完或超过 %d 分钟没动静 → 无人占用。" % (LIVE_WINDOW // 60))
        return 0

    # 只看进度：先于任务识别，纯读，不重初始化
    if a.status:
        if not st:
            print("无状态（还没开始）；首次请带 --file")
            return 0
        if a.file and os.path.abspath(a.file) != os.path.abspath(st["file"]):
            print("【与本次无关】状态里记的是另一份稿：%s" % st["file"])
            print("这份稿还没起跑；要开跑就带它：python step_run.py --file %s" % a.file)
            return 0
        if not a.file:
            print("※ 下面是【上一次任务】的进度，跟你现在要跑的稿无关。")
            print("  看某一份稿：python step_run.py --status --file <稿>")
        print("file   : %s" % st["file"])
        print("规则集 : %s" % (st.get("ruleset") or DEFAULT_RULESET))
        print("层序   : %s" % ",".join(st["layers"]))
        print("进度   : 已跑 %d / 共 %d ｜ 已完成 %s"
              % (st["idx"], len(st["layers"]), ",".join(st["done"]) or "无"))
        if st["idx"] < len(st["layers"]):
            print("下一层 : %s（再调 `python step_run.py` 续）" % st["layers"][st["idx"]])
        else:
            print("状态   : 全部完成；同 --file 再来=重跑，或 --reset")
        return 0

    # 任务识别：传 --file 决定这份状态归谁
    if a.file:
        fresh = (st is None
                 or st.get("file") != a.file
                 or st.get("idx", 0) >= len(st.get("layers", [])))
        if fresh:
            if os.environ.get("PROMPTGATE_CHILD") == "1":
                if not a.force:
                    print("【反套娃·拒跑】子代理不许自己起新任务（PROMPTGATE_CHILD=1）。"
                          "只允许续跑主代理已经起好的那一份；要换稿请回主代理，"
                          "或由主代理在任务书里授权后带 --force 起。")
                    return 3
                print("【反套娃·放行】子代理凭 --force 起新任务（视为主代理已在任务书里授权换稿）", flush=True)
            _live = _live_task(st)
            if _live and st and os.path.abspath(st.get("file", "")) != os.path.abspath(a.file) \
                    and not a.force:
                print("【在跑·拒起新任务】%s 还没跑完（%d/%d，%d 分钟前有动静）；"
                      "起新任务会清掉它手写的 _上游上下文.md 与账本。"
                      % (_live["file"], _live["idx"], _live["total"], _live["age_min"]))
                print("  等它跑完，或明确要覆盖就加 --force。")
                return 6
            _default_layers = SEVEN_LAYERS if a.mode == "layers" else DEFAULT_LAYERS
            layers = [x.strip().upper() for x in (a.layers or _default_layers).split(",") if x.strip()]
            if a.mode == "layers":
                print("【模式】七层（%s）——同源规则换分组，适合单层调" % SEVEN_LAYERS, flush=True)
            # ① 顺序：必须是规范层序的子序列且保序（默认禁止跳层/乱序）
            if not a.allow_skip:
                _canon = SEVEN_LAYERS.split(",") if a.mode == "layers" else CANON
                idxs = [_canon.index(x) for x in layers if x in _canon]
                bad = [x for x in layers if x not in _canon]
                if bad or idxs != sorted(idxs):
                    print("【铁律·拒跑】层序必须按 %s 顺序；你传的是 %s。"
                          "真需要跳层请显式 --allow-skip。" % (",".join(_canon), ",".join(layers)))
                    return 2
                miss = [x for x in _canon if x not in layers]
                if miss:
                    print("【铁律·拒跑】少了层：%s。默认 8 层必须全跑（只跑局部请 --allow-skip）。"
                          % ",".join(miss))
                    return 2
            # ② 自检：每个非正则层都必须真有 AI 单元，否则该层永远跑不过
            try:
                import yaml, glob as _g, io as _io
                have = set()
                for _p in _g.glob(os.path.join(_rs_dir, "**", "*.yaml"), recursive=True):
                    if "_已合并" in _p or "_旧版" in _p:
                        continue
                    _d = yaml.safe_load(_io.open(_p, encoding="utf-8")) or {}
                    _k = (_d.get("layer") or "").split()[:1]
                    if _k:
                        have.add(_k[0])
                no_unit = [x for x in layers if x not in REGEX_ONLY and x not in have]
                if no_unit:
                    print("【启动自检·拒跑】这些层没有对应的规则集 %s 单元：%s"
                          % (_rs_name, ",".join(no_unit)))
                    return 9
            except Exception:
                pass
            # 起新任务先剥掉上一轮遗留的「判据上下文／待改清单」：
            # 实测旧「已定事实」会让模型放行（同稿带上下文 0 条、干净稿 6 条）
            try:
                _t = io.open(a.file, encoding="utf-8").read()
                _t2 = re.sub(r"(?ms)^## 判据上下文.*?(?=^## |\Z)", "", _t)
                _t2 = re.sub(r"(?ms)^## 待改清单.*?(?=^## |\Z)", "", _t2)
                if _t2 != _t:
                    io.open(a.file, "w", encoding="utf-8").write(_t2)
                    print("【起新任务】已剥掉上一轮遗留的判据上下文/待改清单（防旧结论放行）", flush=True)
            except Exception as _e:
                print("【起新任务】清理遗留段失败：%s" % _e, flush=True)
            st = new_task(a.file, layers, a.passes, a.source, a.preset)
            st["ruleset"] = _rs_name          # 记进 state：续跑/换集判据都看它
            st["tags"] = detect_tags(a.file)
            st["tags_done"] = []
            save_state(st)
            print("【档位】%s（fast=单遍；default=全量质量验证，正常不跑）"
                  % (a.preset or "fast"), flush=True)
            print("【本稿标签】%s" % ("、".join(st["tags"]) if st["tags"] else "无（不跑小层包）"), flush=True)
            if st["tags"]:
                print("【小层包清单】%s（主层跑完后逐个：python step_run.py --sub <名>）"
                      % "、".join(st["tags"]), flush=True)
            try:  # 新任务：清上一次的重跑账本 + 上游上下文，让本任务从 0 计
                os.remove(LEDGER_PATH)
            except OSError:
                pass
            try:
                os.remove(UPSTREAM_PATH)
            except OSError:
                pass
            print("【新任务】file=%s 层序=%s" % (a.file, ",".join(layers)))
            print("【输入契约】只用一份文件：提示词 md（内含 ```text 六段块）。")
            print("  · 中文块＝译文，忽略、不参与判分；一段或多段同文件都行")
            print("  · 作者原话/原始信息写成「## 作者原话」段，跟提示词放同一个文件里")
            print("  · 每层判完：①改提示词清单 → 你改稿；②已定事实 → 脚本写回同一文件「## 判据上下文」段，传给下一层")
            print("  · 改完调 python step_run.py 续下一层", flush=True)
            print("", flush=True)
            print("【起跑表 · 拿用户给的信息逐行填，填完才写提示词】", flush=True)
            print("  A 必须填（推不出来，缺了就问用户，不许编）", flush=True)
            print("    1 谁在场：几个人/各是谁/彼此什么关系（上下级·对峙·亲密·陌生）", flush=True)
            print("    2 说什么：台词原文 + 谁说 + 什么情绪下说", flush=True)
            print("    3 有什么道具：清单 + 谁拿着 + 哪只手 + 起始位置", flush=True)
            print("    4 发生什么事：按时间顺序的事件链（先→然后→最后）", flush=True)
            print("  B 可以推（填了标【推测】）", flush=True)
            print("    5 光  6 机位  7 运镜  8 表情  9 动作幅度", flush=True)
            print("  填在哪：同一份文件里写「## 原始信息」段；推不出来又必须有的，标【占位·待补：要什么】", flush=True)
            print("  【谁执行】两条，先定再跑（不选则到 L1 就 exit 6，不发 AI 请求）：", flush=True)
            print("            ① 派一个子代理（默认）：主代理只填表＋派单，8 层由**一个**子代理跑（PROMPTGATE_CHILD=1）", flush=True)
            print("            ② 本会话自己跑：python step_run.py --as main（跑一层→改稿→再敲同一条）", flush=True)
            print("            子代理不得再派子代理、不得起第二个任务——它只能续跑同一份稿。", flush=True)
            print("  【派单怎么给】跑 `python step_run.py --brief --file <稿>`，把打印出来的任务书原样粘给子代理。", flush=True)
            print("            任务书里已写全：环境变量、工作目录、稿子路径、六步循环、禁令、回报格式。", flush=True)
            # 起跑闸（S0 起稿 / S1 点名缺项 / S2 给六段顺序）在下面 idx==0 处统一跑，
            # 每次调用都查（旧实现只在新任务时查一次，重跑即可绕过）。
        # 同文件且没跑完 → 不动 st，往下续

    if st is None:
        print("【首次需带 --file】例：python step_run.py --file <稿> --layers L3,L4")
        return 2

    if st["idx"] >= len(st["layers"]):
        # 小层已并入各层，完成时只打一份并入账供核对（不再单独跑包）
        _tags = st.get("tags") or []
        if _tags:
            try:
                import judge as _j
                _dist = {}
                for f in _tags:
                    for it in (_j.load_unit(f).get("items") or []):
                        _dist.setdefault(it.get("owner"), []).append(f)
                print("【小层并入账】%s" % "、".join(_tags))
                for _L in sorted(_dist):
                    print("   %s ← %d 条（%s）" % (_L, len(_dist[_L]), "、".join(sorted(set(_dist[_L])))))
            except Exception as _e:
                print("【小层并入账】读不到标签明细：%s" % _e)
        print("【本任务已全部完成】%s%s；同 --file 再来=重跑，--reset 清"
              % (",".join(st["layers"]),
                 ("｜小层：" + "、".join(st.get("tags_done") or [])) if st.get("tags_done") else ""))
        return 0

    # === 起跑闸（$0，每次 idx==0 都查，重跑绕不过）===
    if st["idx"] == 0:
        _rc_intake = ensure_intake(st["file"], a.no_source)
        if _rc_intake != 0:
            return _rc_intake
        _rc_tags = ensure_tags(st["file"], st, getattr(a, "tags_off", False))
        if _rc_tags != 0:
            return _rc_tags
        save_state(st)          # tags_ack / tags_judged 在这里统一落盘

    # 层序校验（每次调用都查，不只新任务）：状态里的层序也不许乱
    if _order_bad(st["layers"], a.allow_skip, CANON):
        print("【铁律·拒跑】状态里的层序不是 %s 的升序：%s。--reset 后按全序重跑。"
              % ("→".join(CANON), ",".join(st["layers"])))
        return 2
    lay = st["layers"][st["idx"]]
    # 档位：默认 fast（单遍）。default/full 是全量质量验证，正常不跑。
    preset = a.preset or st.get("preset") or "fast"
    st["preset"] = preset
    passes = a.passes if a.passes is not None else st.get("passes")   # None = 交给档位

    # === 环境闸：要发 AI 的层，先看这台机器上 `hermes` 起不起得来 ===
    # 不是 hermes 环境 → 打印横幅、退 9，不进入「谁跑闸」，也不发任何请求。
    # 只挡要花 AI 的层：--skip-ai 与纯正则层（L0/L7）照跑。
    if not a.skip_ai and lay not in REGEX_ONLY and not _agent_env_ok():
        print(AGENT_ENV_BANNER.format(doc=AGENT_DOC), flush=True)
        return 9

    # === 谁跑闸：非正则层（发 AI 请求 = 花钱）必须先定执行者 ===
    _who = a.as_who or ("child" if os.environ.get("PROMPTGATE_CHILD") == "1" else st.get("executor"))
    # 派单只是建议，不强制（导演 2026-12-06 定）：能派就派，派不了本会话跑也行
    if _who == "main":
        print("[谁跑] 本会话自己跑。建议优先派子代理：python step_run.py --brief --file <稿>", flush=True)
    if a.why_main:
        st["main_reason"] = a.why_main
        save_state(st)
        print("[谁跑] 主代理自己跑，理由：%s" % a.why_main, flush=True)
    if _who and st.get("executor") != _who:
        st["executor"] = _who
        save_state(st)
        print("[谁跑] 已定：%s" % ("派给子代理" if _who == "child" else "本会话自己跑"))
    if lay not in REGEX_ONLY and not st.get("executor") and not a.skip_ai:
        _cost_layers = [x for x in st["layers"][st["idx"]:] if x not in REGEX_ONLY]
        print("", flush=True)
        print("【谁跑 · 还没定】下一层 %s 要发 AI 请求（本趟还有 %s），按量计费。先选一个："
              % (lay, "、".join(_cost_layers)), flush=True)
        print("  ① 派一个子代理（默认做法）：python step_run.py --brief --file <稿>"
              " → 任务书原样粘给一个子代理", flush=True)
        print("  ② 本会话自己跑：python step_run.py --as main（跑一层→改稿→再敲同一条）", flush=True)
        print("  选完再敲同一条命令；只跑免费层（L0/L7）不受这条限制。", flush=True)
        return 6


    # === 铁律（一层一改）：第 2 层起必须真改稿；只有上一层 0 不通过才准 --ack-no-change ===
    # 注意：不带 `not a.skip_ai`——--skip-ai 也不许绕过此闸（否则可用 --skip-ai 不改直接跳）
    if st["idx"] > 0:
        # ---- 铁律：传上游（进第2层起，_上游上下文.md 里必须有"上一层已定"的实际内容块，不是"改过就行"）----
        try:
            up = open(st["file"], encoding="utf-8").read()
        except Exception:
            up = ""
        prev_lay = st["done"][-1] if st["done"] else "上一层"
        if _upstream_broken(up, prev_lay):
            marker = "【%s 已定】" % prev_lay
            print("【铁律·拒跑】进 %s 前，_上游上下文.md 里找不到「%s」这一段——上一层已定事实没写进去（穿透断了）。把 %s 的已定事实按「%s …」写进 _上游上下文.md 再续。"
                  % (lay, marker, prev_lay, marker), flush=True)
            return 5
        # 规则缺陷路径：不通过项归因为规则写错 → 结清本层待办，允许重跑本层验证
        if getattr(a, "rule_fixed", False):
            _lay = st["done"][-1] if st["done"] else ""
            _p = st["file"]
            _t = io.open(_p, encoding="utf-8").read()
            _t2 = re.sub(r"(?m)^(\s*- )\[ \](.*)$",
                         lambda m: "%s[x]%s（规则缺陷·已改规则：%s）"
                                   % (m.group(1), m.group(2),
                                      (getattr(a, "rule_note", "") or "见规则集改动")), _t)
            if _t2 != _t:
                io.open(_p, "w", encoding="utf-8").write(_t2)
            st["rule_fixed"] = _lay or "?"
            save_state(st)
            print("[规则缺陷] %s 的不通过项按『规则已改』结清（%s）；配合 --rerun 重判本层"
                  % (_lay or "?", getattr(a, "rule_note", "") or "—"), flush=True)
        # 「改了没」只认提示词块本身（判据上下文是脚本写的，不算改稿）
        prev = st.get("phash")
        cur = _prompt_hash(st["file"])
        changed = not (prev and cur and prev == cur)
        # 上层「①改提示词」待办必须逐条结清：勾 [x] 或写「不采纳：理由」
        _left, _rate = _todo_status(st["file"])
        if _left > 0:
            _bad = _todo_bad_refusals(st["file"])
            print("【铁律·拒跑】上一层还有 %d 条「①改提示词」没结清（勾 [x] 或写「不采纳：<理由>」）。"
                  "逐条处理完再续下一层。" % _left, flush=True)
            if _bad:
                print("  其中 %d 条的「不采纳」理由不成立（票数低/摇摆/无印证都不是理由；"
                      "只有与已核数字或已定镜头意图冲突才可不采纳）：" % len(_bad), flush=True)
                for _id, _why in _bad[:8]:
                    print("   · %s —— %s" % (_id, _why), flush=True)
            return 4
        if _rate:
            print("[step] 上层改稿结清，采纳率 %s" % _rate, flush=True)
        # 不通过数以"最新报告"为准，state 里的 last_fails 只做兜底——手改 state 洗不掉
        last_fails = max(st.get("last_fails", 0) or 0, _latest_report_fails(st["file"]))
        done_lay = st["done"][-1] if st["done"] else "上一层"
        if _no_change_reject(changed, last_fails, st.get("rule_fixed")):
            print("【铁律·拒跑】%s 判出 %d 条不通过，但 ```text 提示词块一个字没动（判据上下文段的写入不算改稿）。"
                  "必须把报告「①改提示词」逐条写进提示词块，才准进下一层。" % (done_lay, last_fails), flush=True)
            return 4
        if not changed:
            if not a.ack_no_change:
                # 本层 0 不通过＝没有要改的东西，自动放行（不逼人打 ack）
                print("[step] %s 判出 0 条不通过，自动进下一层" % done_lay, flush=True)
            # 0 不通过 + 显式 ack → 放行（这层真没什么可改）

    # 生成本层一次性 run token —— pipeline / judge 都只认它，直连没有就拒跑
    tok = _new_token()
    env = dict(os.environ)
    env["PROMPTGATE_RUN_TOKEN"] = tok
    env["PROMPTGATE_RULESET"] = _rs_dir      # 逐层注入：pipeline/judge 都按它找单元

    # 跑层前免费正则闸：当前文件硬错>0 就拒跑本层（不推进 idx）
    # L0 本身就是格式验证层，跑它不做前置闸（否则永远闸在 L0 自己身上）
    if not a.skip_ai and lay != "L0":
        import re as _re
        chk = subprocess.run([sys.executable, os.path.join(HERE, "pipeline.py"),
                              "--file", st["file"], "--layers", "L0"],
                             env=env, capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        m = _re.search(r"正则硬错\s*(\d+)", chk.stdout or "")
        n_err = int(m.group(1)) if m else -1
        if n_err > 0:
            _drop_token()
            print("【格式闸·拒跑 %s】格式层（L0）硬错 %d 项；先把格式修到 0 再调 step_run（idx 未推进）" % (lay, n_err), flush=True)
            for ln in (chk.stdout or "").strip().splitlines()[-8:]:
                print("   " + ln, flush=True)
            return 3
        elif n_err == 0:
            print("【正则闸·放行】正则硬错 0 → 跑 %s" % lay, flush=True)
        else:
            print("【正则闸·警告】没解析到正则硬错数，按原流程继续", flush=True)

    # ---- 零成本硬闸：18 条纯正则/算术规则（不打 AI，先拦能拦的）----
    if lay not in ("L7",):   # 除语法闸外，每层开跑前先过 $0 硬闸
        _z = subprocess.run([sys.executable, os.path.join(HERE, "check_zero.py"), st["file"]],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        sys.stdout.write(_z.stdout or "")
        sys.stdout.flush()
        if _z.returncode == 1:
            print("【零成本闸·拒跑 %s】硬错未清（idx 未推进，改完再敲同一条）" % lay, flush=True)
            return 2


        # 技能自带检查脚本（作者写的，比自写版准）：代词/零秒数/词数/六段等
        _g = subprocess.run([sys.executable, os.path.join(HERE, "gate_skill_checks.py"),
                             st["file"], "--allow-single"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if _g.returncode != 0:
            print(_g.stdout.strip()[-800:], flush=True)
            print("【技能闸·拒跑 %s】h3-prompt-writing 自带检查未过（idx 未推进）" % lay, flush=True)
            return 1
        print("【技能闸·放行】技能自带检查全过 → 跑 %s" % lay, flush=True)

        # 机位几何：脚本先算，数字进上游上下文，AI 不再心算
        _geo = subprocess.run([sys.executable, os.path.join(HERE, "geo_check.py"), st["file"]],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        _gtxt = (_geo.stdout or "").strip()
        if _geo.returncode != 0:
            print(_gtxt[-900:], flush=True)
            print("【几何闸·拒跑 %s】机位算出来与正文矛盾（如碗沿/桌面不在画内），先改机位或删对应描述" % lay, flush=True)
            return 1
        try:
            with io.open(os.path.join(HERE, "_上游上下文.md"), "a", encoding="utf-8") as _f:
                _f.write("\n【脚本已算好的机位数字——以下为真值，判据直接采用】\n" + _gtxt + "\n")
        except Exception:
            pass
        print("【几何闸·放行】机位五数齐、关键高度在画内；数字已写入上游上下文", flush=True)
    print("\n========== 跑 %s （第 %d/%d 层）==========" % (lay, st["idx"] + 1, len(st["layers"])), flush=True)
    print("【规则集】%s（%s）" % (st.get("ruleset") or DEFAULT_RULESET, _rs_dir), flush=True)

    # 小层：标签命中的规则并进本层（judge.unit_items 读这个 env，$0）
    env = dict(env)
    env["PROMPTGATE_SUB_TAGS"] = ",".join(st.get("tags") or [])
    cmd = [sys.executable, os.path.join(HERE, "pipeline.py"), "--file", st["file"], "--layers", lay]
    _src = a.source or st.get("source")
    if _src:
        cmd += ["--source-file", _src]
    cmd += ["--preset", preset]
    if passes is not None:
        cmd += ["--passes", str(passes)]
    if a.workers is not None:
        cmd += ["--workers", str(a.workers)]
    if a.skip_ai:
        cmd.append("--skip-ai")
    if a.rerun:
        cmd.append("--rerun")
    if getattr(a, "rule_fixed", False):
        st.pop("rule_fixed", None)
        save_state(st)

    _r = subprocess.run(cmd, env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    rc = _r.returncode
    sys.stdout.write(_r.stdout or "")
    sys.stdout.flush()

    # pipeline 返回：0=干净 / 1=跑完但发现建议（都算"成"，照常推进）；>=2 才是真失败/闸门/已跑过
    if rc not in (0, 1):
        _drop_token()
        print("[step] %s 未成功 rc=%s（>=2 为闸门/已跑过等真失败），idx 不推进" % (lay, rc), flush=True)
        return rc

    # 记录本层"不通过总数"（正则硬错 + AI 建议），供"一层一改"闸判定
    import re as _ref
    _mh = _ref.search(r"正则硬错\s*(\d+)", _r.stdout or "")
    _ma = _ref.search(r"AI\s*建议\s*(\d+)", _r.stdout or "")
    _fails = (int(_mh.group(1)) if _mh else 0) + (int(_ma.group(1)) if _ma else 0)
    if rc == 1 and _fails == 0:   # rc=1 说明确有建议；解析没拿到也不许当 0（防空解析放行）
        _fails = 1

    st["idx"] += 1
    st["done"].append(lay)
    st["last_fails"] = _fails
    _prev_phash = st.get("phash")
    try:
        st["hash"] = _sha(st["file"])
        st["phash"] = _prompt_hash(st["file"])
    except Exception:
        st["hash"] = None
        st["phash"] = None
    try:
        st["up_hash"] = _sha(UPSTREAM_PATH) if os.path.exists(UPSTREAM_PATH) else None
    except Exception:
        st["up_hash"] = None
    # 运行证据：一行写进 state.evidence，同时追加到报告「## 八、运行证据」（不打印）
    try:
        _regex_n = int(_mh.group(1)) if _mh else 0
        _ai_n = int(_ma.group(1)) if _ma else 0
        _todo_left, _ = _todo_status(st["file"])
        _ev = _evidence_line(
            lay, _upstream_text(), st.get("phash"),
            not (_prev_phash and st.get("phash") and _prev_phash == st.get("phash")),
            _regex_n, _ai_n, _todo_left)
        st.setdefault("evidence", []).append(_ev)
        _append_report_evidence(os.path.splitext(os.path.basename(st["file"]))[0], _ev)
    except Exception:
        pass
    save_state(st)
    _drop_token()

    print("[step] %s 结束 rc=%s" % (lay, rc), flush=True)
    if st["idx"] < len(st["layers"]):
        print("【本层 %s 完成】读该层报告→改稿落盘→调 `python step_run.py` 续 %s（不改稿或不加 --ack-no-change 会被拒）"
              % (lay, st["layers"][st["idx"]]), flush=True)
    else:
        print("", flush=True)
        print("【全部完成·共 %d 层】" % len(st["layers"]), flush=True)
        try:
            reps = sorted(glob.glob(os.path.join(HERE, "reports", "检查报告_%s_*.md"
                                                 % os.path.splitext(os.path.basename(st["file"]))[0])),
                          key=os.path.getmtime)[-len(st["layers"]):]
            print("  报告：%d 份，最近一份 %s" % (len(reps), os.path.basename(reps[-1]) if reps else "无"))
        except Exception:
            pass
        print("  稿子：%s（%d 字）" % (st["file"], len(open(st["file"], encoding="utf-8").read())))
        print("  下一步：人工看报告里未改的条目；要留档就把稿子与报告复制回项目目录。", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
