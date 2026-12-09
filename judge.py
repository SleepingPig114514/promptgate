#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""judge.py —— AI 判断层

用来查「正则查不了、只能靠理解」的规则：几何成不成立、动作像不像人、
台词贴不贴人物。规则在 rules/<层>.yaml，判据是从技能里提炼的快照，
跑的时候不加载任何 skill。

用法
----
    python judge.py run     --file 稿.md --layer acting [--pass 1] [--workers 8]
    python judge.py merge   --layer acting [--pass 1]
    python judge.py summary --layer acting [--pass 1]
    python judge.py verify  --layer acting [--pass 1]
    python judge.py list                      # 列出所有层与规则
    python judge.py show --layer acting       # 看某层的规则详情

通道
----
    hermes -z "<prompt>" --skills "" -t "" --ignore-rules --usage-file <json>

实测：输入约 2.3k tokens（几乎只有 prompt，无系统提示），输出约 0.9k tokens，44-56 秒。
金额不报：单价随渠道变，工具只记 token。

约束
----
  · 单条 prompt 超过 30000 字符直接报错，**绝不静默截断**
    （截断会让 judge 判一份残缺的稿还判通过，那是最坏的情况）
  · 一条规则一个独立进程，并发跑；不同规则之间互不可见，避免从众
  · 每条输出必须四项齐全：判定 / 证据 / 理由 / 缺失
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed

# 规则集的解析与「整份单元文件」的读法都只有一个实现：ruleset_loader.py。
# 本文件不再自己 glob rulesets/、不再自己 open yaml（单元名→文件的映射仍按文件名/unit 字段）。
import ruleset_loader as rl

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_DIR = os.path.join(HERE, "rules")        # 老版：单规则/层，老命令 run/merge/verify 用
OUT_DIR = os.path.join(HERE, "out")
REPORTS_DIR = os.path.join(HERE, "reports")

# ── 规则集（判定单元所在目录）：CLI --ruleset > 环境变量 PROMPTGATE_RULESET > 默认集 ──
# 解析、glob、读文件都在 ruleset_loader：名/相对路径/绝对路径/`A+B` 叠加、includes、default 标记
# 一个入口管到底。本文件只负责「按 spec 拿目录 → 按目录列单元 → 按名取一份单元」。
FALLBACK_RULESET = None   # 不兜底旧集：读不到 META 的 default 就报错，见 ruleset_loader.default_set()
RULESETS_DIR = os.path.join(HERE, "rulesets")


def _rs_dirs():
    """当前规则集目录列表（`A+B` 叠加时多于一个）。解析失败 → 【参数错】+ exit 2。"""
    try:
        return rl.set_dirs()
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        raise SystemExit(2)


def available_rulesets():
    """可用的规则集（相对 HERE 的路径，如 rulesets/<集名>），报错时列给人看。"""
    return [os.path.relpath(os.path.join(RULESETS_DIR, n), HERE).replace("\\", "/")
            for n in rl.available_sets()]


def resolve_ruleset(name=None):
    """规则集名/路径/`A+B` → 绝对路径（老入口，单集语义：叠加取第一个目录）。"""
    try:
        return rl.set_dirs(name)[0]
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        raise SystemExit(2)


def units_dirs():
    """当前规则集目录列表（`A+B` 时多于一个）。所有单元扫描都走它。"""
    return _rs_dirs()


def units_dir():
    """当前规则集目录（绝对路径）；单集调用方（自检、报告）按它取。"""
    return units_dirs()[0]

# 命名去重工具统一放 pipeline.py，两处共用（同秒重跑不再互相覆盖）
try:
    from pipeline import _unique_path
except Exception:  # 独立运行时兜底：与 pipeline._unique_path 行为一致
    def _unique_path(base, ext):
        path = base + ext
        if not os.path.exists(path):
            return path
        n = 2
        while True:
            cand = "%s_%02d%s" % (base, n, ext)
            if not os.path.exists(cand):
                return cand
            n += 1

MAX_PROMPT_CHARS = 30000      # 命令行上限 32k，留 2k 余量
DEFAULT_WORKERS = 8
JUDGE_TIMEOUT = 300
# 单遍「空判定」（没解析出 判定）超过这个比例 → 该遍不参与投票，先重试一次。
# 实测 2026-12-06：模型偶尔只回一句非编号文本，解析后 40 条全空，两遍空票却照常参与多数票。
EMPTY_RATE_MAX = 0.2

# 判断需要的外部前提。据 2026-12-05 实测：不写死这些，judge 会自己猜，
# 同一份稿跑两次得到相反结论。
def style_of(text):
    """从被判文本里判画风：不写死三渲二，避免把半写实 CG 片当成 toon 片判。"""
    if re.search(r"(?i)cel-shaded|celshading|toon-shad|real-time\s+3d|三渲二", text):
        return "三渲二（real-time 3D toon-shaded game render）"
    if re.search(r"(?i)semi-realistic|photoreal|physically based materials|3d cg|半写实", text):
        return "半写实 3D CG（photoreal-leaning cinematic CG；不是三渲二）"
    return "未声明（以正文写的画风为准，不要默认三渲二）"


PREMISES = """【本次判断的固定前提，不要再猜别的值】
· 画幅：16:9
· 焦段按全画幅等效
· 坐姿时头顶约 1.25 米，站立约 1.7 米，桌面高 0.75 米
· 本片画风：%s
"""


# ───────────────────────────── 读规则 ─────────────────────────────

def layer_files():
    return sorted(glob.glob(os.path.join(RULES_DIR, "*.yaml")))


def load_layer(layer):
    """按层名（文件名去 .yaml）或 layer 字段加载规则。"""
    for path in layer_files():
        base = os.path.splitext(os.path.basename(path))[0]
        if base == layer:
            return rl.read_doc(path), path
    # 退化：按 layer 字段找
    for path in layer_files():
        d = rl.read_doc(path)
        if d.get("layer") == layer:
            return d, path
    raise SystemExit("找不到层：%s（可用：%s）"
                     % (layer, ", ".join(os.path.splitext(os.path.basename(p))[0]
                                        for p in layer_files())))


def ai_rules(d):
    return [r for r in d.get("rules", []) if r.get("engine") == "ai"]


# ───────────────────────────── 切段 ─────────────────────────────

def get_blocks(raw):
    """取所有含 detailed_description 的 ```text 块（中文译文块不算：中文不投段、不参与判分）。"""
    blocks = [b for b in re.findall(r"```text\n(.*?)\n```", raw, re.S)
              if "detailed_description" in b]
    if not blocks:
        return blocks

    def _cn(b):
        cjk = len(re.findall(r"[\u4e00-\u9fff]", b))
        letters = len(re.findall(r"[A-Za-z]", b))
        return cjk > letters

    en = [b for b in blocks if not _cn(b)]
    return en if en else blocks


def extract_desc(blk):
    m = re.search(r"detailed_description:\s*(.+?)(?=\n(?:overall_soundscape|"
                  r"non_diegetic_music):|\Z)", blk, re.S)
    return m.group(1).strip() if m else ""


def segment_text(blk):
    """给 judge 看的段落文本：subject_definitions + detailed_description。

    带 subject_definitions 是因为判空间、持物、主体数都要用到它。
    """
    sd = re.search(r"subject_definitions:(.*?)(?=\n\s*(?:summary|retention_analysis|"
                   r"detailed_description):)", blk, re.S)
    parts = []
    if sd:
        parts.append("【主体定义】" + sd.group(1).strip())
    parts.append("【正文】" + extract_desc(blk))
    return "\n\n".join(parts)


# ───────────────────────────── 拼 prompt ─────────────────────────────

def build_prompt(rule, seg_text, seg_no, d):
    fmt = d.get("output_format", "").strip() or """判定：<通过/不通过/不适用>
证据：「<原文逐字引用>」
理由：<说清为什么判这个结果，需要多少写多少>
缺失：<不通过时具体缺什么；通过则写「无」>"""
    return """你是一个严格的影视提示词审查员。只做一件事：按下面这一条判据，判断给定文本是否合格。

【判据（%s）】
%s

%s

【待判文本：第 %d 段】
%s

【输出格式（严格照此输出，不要写任何别的话）】
%s

输出要求：
· 理由只说判据要点，不要复述证据原文（证据已经在上一条里写了）
· 判定一项就写一个词：通过 / 不通过 / 不适用
· 引不出原文就直接写「无证据」并按不通过处理
· 不许写「基本可以」「大致符合」这类模糊判断""" % (
        rule.get("name", rule.get("id")), rule.get("ask", "").strip(),
        PREMISES % style_of(seg_text), seg_no, seg_text, fmt)


# ───────────────────────────── 调 hermes ─────────────────────────────
# 为什么用本机 `hermes` CLI 而不是直连 API：
#   · 环境里已有登录态与计费，脚本不用管 key；换机器时把命令换成 curl/官方 SDK 即可。
# 限制（拿这份工具换环境时按自己情况改这几条）：
#   · 前置：本机必须装了 hermes 并已登录；没装则 AI 层跑不动（正则层 L0/L7 不受影响）。
#   · 输入长度：命令行一条最多约 32k 字符，代码留 2k 余量 → MAX_PROMPT_CHARS=30000；
#     超过它自动改走「写临时文件 + hermes chat --query-file」通道，文件通道上限
#     MAX_FILE_CHARS=200000；再长直接报错不出结果（不是静默截断）。
#   · 每次调用是一个独立进程（背人设/记忆），40–150 秒、按 token 计费；
#     推理档位按层查 PACK_REASONING（老七层 + 三包都有明确值，见 README §5.1），
#     表里没列的层兜底 DEFAULT_REASONING=none；环境变量 PROMPTGATE_REASONING 只在显式非空时全盘覆盖。
#   · 判定质量随档位与模型漂移；同一层两遍不一致会标「分歧」，不自动判必改。

# 整条判时 prompt 可能远超命令行上限，走文件通道。超这个数一律报错（防止失控）。
MAX_FILE_CHARS = 200000
# deepseek-flash 单价（USD / 百万 tokens），与 usage_pricing.py 一致
# ⚠ 仅内部记账用（写进 JSON 的 estimated_cost_usd）：单价随渠道（官方/中转/包月）不同，
#   终端与报告一律不报金额，只报 token。
PRICE_IN, PRICE_OUT = 0.15, 0.60
# token 明细的固定顺序：input / cache_read / output / reasoning / total
TK_KEYS = ("input_tokens", "cache_read_tokens", "output_tokens", "reasoning_tokens", "total_tokens")


def sum_tokens(usages):
    """把若干个 usage 相加，只留 token（金额不进这里）。"""
    out = dict.fromkeys(TK_KEYS, 0)
    for u in usages or []:
        for k in TK_KEYS:
            out[k] += int((u or {}).get(k) or 0)
    return out


def _fix_usage(u, calls=1, missing_usage_passes=None):
    """纠正 usage 的三个记账值：total_tokens / api_calls / missing_usage_passes。

    与老实现的区别（三处都在纠上游给的错数，不是补缺）：
      · total_tokens **无条件**重算 = input + cache_read + output。上游 result 事件的 total
        只算它自己那一次请求，重试累加后与分量对不上（实测 out/units_20261206_225532.json：
        上游 32250，input 95452 + output 3080 = 98532），一律不信。
      · api_calls **一律**用调用方传入的 calls 覆盖（= 实际发起的遍数 Σ(1+retries)）。
        上游回的 api_calls 也不可信（同一份 json 上写 2，实际发了 6 次）。
      · missing_usage_passes：只有调用方确认「哪几遍没回 usage」时才写（缺省不写该键）。
        它只记数，不改 token —— 没回 usage 的遍 token 按 0 算，绝不编数。
    """
    if not u:
        return u
    u["total_tokens"] = (int(u.get("input_tokens") or 0)
                         + int(u.get("cache_read_tokens") or 0)
                         + int(u.get("output_tokens") or 0))
    u["api_calls"] = int(calls or 0)
    if missing_usage_passes is not None:
        u["missing_usage_passes"] = int(missing_usage_passes or 0)
    return u


def tokens_text(t):
    """一行 token 文案（顺序 input / cache_read / output / reasoning / total）。合计缺项时用加法补齐。"""
    t = t or {}
    tot = int(t.get("total_tokens") or 0) or sum(int(t.get(k) or 0) for k in TK_KEYS if k != "total_tokens")
    return ("token 入 %d ／ 缓存 %d ／ 出 %d ／ 推理 %d ／ 合计 %d"
            % (int(t.get("input_tokens") or 0), int(t.get("cache_read_tokens") or 0),
               int(t.get("output_tokens") or 0), int(t.get("reasoning_tokens") or 0), tot))


def aggregate_usage(usages):
    """把一个单元各遍的 usage 汇成一份记账，返回 (usage, calls, missing)。

    calls：实际发起次数 = Σ(1 + 该遍重试次数)。上游 usage.api_calls 只算它自己那一次，
           重试/多遍汇总后会严重偏小（实测 6 次记成 2 次），一律不采信。
    missing：没回 usage（缺失或全 0）的遍数。这些遍的 token 按 0 计，只记数不编数。
    合计三值自洽：total_tokens = input + cache_read + output（由 _fix_usage 无条件重算）。
    """
    usages = [u or {} for u in (usages or [])]
    tok = {k: sum(int(u.get(k) or 0) for u in usages)
           for k in ("input_tokens", "output_tokens", "cache_read_tokens",
                     "cache_write_tokens", "reasoning_tokens", "total_tokens", "api_calls")}
    calls = sum(1 + int(u.get("retries") or 0) for u in usages)
    missing = sum(1 for u in usages
                  if not (int(u.get("input_tokens") or 0)
                          + int(u.get("cache_read_tokens") or 0)
                          + int(u.get("output_tokens") or 0)))
    cost = sum(float(u.get("estimated_cost_usd") or 0) for u in usages)
    usage = {**tok, "estimated_cost_usd": cost}   # 成本是 float，与 token 整数混在一份里
    if usages:
        _fix_usage(usage, calls=calls, missing_usage_passes=missing)
    return usage, calls, missing


def unit_tally(merged):
    """一个单元的两种口径，返回 (verdict_majority, any_fail_count)。

    verdict_majority：合并后 verdict 的计数（常态 通过/不通过/不适用，另含非零的 未判/未解析/…）。
    any_fail_count：只要有一遍判「不通过」就算（与报告「AI 建议」清单同口径）。
    分开报，是因为「多数判定 0 条不通过 + 清单 5 条」不是矛盾，是两个口径。
    """
    merged = merged or {}
    vm, any_fail = {}, 0
    for v in merged.values():
        vd = (v.get("verdict") or "未解析")
        vm[vd] = vm.get(vd, 0) + 1
        if vd != "未判" and int(v.get("fix_votes") or 0) >= 1:
            any_fail += 1
    return vm, any_fail


def unit_line(done, n_tasks, flag, fname, seg, elapsed_s, vm, any_fail, item_total,
              noparse=0, nund=0):
    """单元结果行。外部脚本复算同一行也调它——口径只有这一处，不各写各的。"""
    return ("  [%d/%d] %-3s %-18s 段%d %5.1fs  多数判定 通过%d/不通过%d/不适用%d"
            " ｜ 任一遍不通过 %d/%d%s%s"
            % (done, n_tasks, flag, fname, seg, elapsed_s,
               (vm or {}).get("通过", 0), (vm or {}).get("不通过", 0),
               (vm or {}).get("不适用", 0), any_fail, item_total,
               ("  未解析%d" % noparse) if noparse else "",
               ("  未判%d" % nund) if nund else ""))
# 判据推理档位（none/minimal/low/medium/high/xhigh/max/ultra）。
# 按包生效：PACK_REASONING（与 PACK_PASSES 同源，依据见 README §5.1）；
# 表里没列的层用 DEFAULT_REASONING。环境变量 PROMPTGATE_REASONING 只在**显式设置且非空**时
# 全盘覆盖三包。这是脚本自己起的 hermes 请求，与子代理会话档位无关。
VALID_REASONING = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
DEFAULT_REASONING = "none"         # 兜底：表里没列的层（L0/L7/未列层名）一律 none，不再留 low


def _norm_reasoning(value, fallback=DEFAULT_REASONING):
    v = (value or "").strip().lower()
    return v if v in VALID_REASONING else fallback


def parse_reasoning_map(raw):
    """'B=high,C=medium' → {'B': 'high', 'C': 'medium'}。键转大写，值不在 VALID_REASONING 里的丢掉。"""
    out = {}
    for part in (raw or "").split(","):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip().upper()
        v = (v or "").strip().lower()
        if not k or v not in VALID_REASONING:
            continue
        out[k] = v
    return out


def reasoning_map():
    """逐包覆盖表：读 env PROMPTGATE_REASONING_MAP（step_run 透传 / --reasoning 都写这里）。"""
    return parse_reasoning_map(os.environ.get("PROMPTGATE_REASONING_MAP"))


def set_reasoning_map(raw, replace=False):
    """把一段 'B=high,...' 并进 env PROMPTGATE_REASONING_MAP，供子进程继承。

    返回实际生效的表（非法值会被丢掉）。replace=True 时不与旧值合并。
    """
    m = {} if replace else reasoning_map()
    m.update(parse_reasoning_map(raw))
    os.environ["PROMPTGATE_REASONING_MAP"] = ",".join("%s=%s" % (k, v) for k, v in sorted(m.items()))
    return m


# 实测（README §5.1）：A 是二值核对，high 不提高准确率只烧钱（净输出同为 ~900 token，
# 成本 9.7 倍）；B 跨镜连推要靠 high，none 系统性看不到、多遍补不了；C 是形式项，稳定。
#
# B 默认 medium（不是 high）：部分渠道（如百炼）只认 low/medium/xhigh，写 high 直接报错，
# 换个模型就崩。要按本机 deepseek 实测拉满，跑的时候点名：--reasoning B=high。
#
# 全表（老七层 + 三包，一行一个值）。判据是「废片代价」——与 README §5.1 排序第二维同一套：
#   · L3/L4/L5 判错＝废片/穿帮/换脸 → high（错一次就得重出片，省不得）
#   · L1/L2/L6/L8 判歪可改 → none（改一句话的事，不值得为它多烧 token）
#   · A 包用 none 是因为它跑 5 遍多数票：单遍噪声靠投票压，不是靠单遍想得更深
PACK_REASONING = {
    "A": "none",
    "B": "medium",
    "C": "none",
    "L1": "none",
    "L2": "none",
    "L3": "high",
    "L4": "high",
    "L5": "high",
    "L6": "none",
    "L8": "none",
}


def reasoning_of(layer_key):
    """本层实际档位：env 全盘覆盖 > --reasoning/PROMPTGATE_REASONING_MAP 逐包覆盖 > PACK_REASONING > 兜底。

    层 key 取 layer 字段的第一个词（'A 事实' → 'A'，'L4 分镜' → 'L4'）。
    """
    override = (os.environ.get("PROMPTGATE_REASONING") or "").strip()
    if override:
        return _norm_reasoning(override)
    key = (str(layer_key or "").split() or [""])[0].upper()
    m = reasoning_map()
    if key in m:
        return m[key]
    return _norm_reasoning(PACK_REASONING.get(key, DEFAULT_REASONING))


# 兜底常量：调用方没传 reasoning 时用它（保持老行为）。
REASONING = _norm_reasoning(os.environ.get("PROMPTGATE_REASONING"), DEFAULT_REASONING)


def _dump_raw(tag, text):
    """把 AI 原始回复落盘 out/raw_<tag>.txt。

    空串也写（空文件）：留着才能分清「模型真回了空」与「这一步根本没调用」。
    写失败不影响判定流程（只是少了追因材料）。
    """
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        io.open(os.path.join(OUT_DIR, "raw_%s.txt" % tag), "w",
                encoding="utf-8").write(text or "")
    except Exception:
        pass


# ═══════════ 换环境只改这一处：AI 调用的接口契约（详见 docs/接入其他agent.md）═══════════
# 入：一个完整 prompt（纯文本，判据+稿子+输出格式已拼好）——调用方只给这一样东西。
# 出：(正文文本, usage dict 或 None, 用时秒数, 错误或 None)。三条硬约束：
#   ① 进程在**临时空目录**里起（否则对方 CLI 会自动读 AGENTS.md/CLAUDE.md 污染判据）；
#   ② 只取纯文本正文（工具调用/思考过程不算回答）；
#   ③ 拿不到 usage 就传 None —— 下游 _fix_usage 会按 0 记，绝不编数。
# 换厂商只替换这里的两条命令与解析，判据/档位/票数/闸门一律不动。
def _call_judge_file(prompt, tag, reasoning=None, extra_flags=None):
    """走 --query-file 通道，无长度限制。

    用 `hermes chat --query-file --format stream-json`：
      · 命令行不再承载 prompt，避开 CreateProcess 的 32767 字符上限
      · stream-json 的 result 事件自带 tokens，用来自己算成本
    extra_flags：追加到命令末尾的额外开关（如 ["--safe-mode"]）。缺省 None
    ＝与改动前逐字同形，老调用点不受影响。
    返回格式与 call_judge 一致：(text, usage_dict, elapsed, error)
    """
    if len(prompt) > MAX_FILE_CHARS:
        return ("", None, 0.0,
                "prompt 过长：%d 字符（文件通道上限 %d）。请拆段后再跑。"
                % (len(prompt), MAX_FILE_CHARS))
    os.makedirs(OUT_DIR, exist_ok=True)
    qpath = os.path.join(OUT_DIR, "prompt_%s.txt" % tag)  # 过程件：喂给 AI 的原文，留底不删
    io.open(qpath, "w", encoding="utf-8").write(prompt)
    cmd = ["hermes", "chat", "--query-file", qpath, "--oneshot", "-Q",
           "--format", "stream-json", "--reasoning", reasoning or REASONING,
           "--skills", "", "-t", "", "--ignore-rules"]
    cmd.extend(extra_flags or [])
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=JUDGE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "", None, time.time() - t0, "超时（%ds）" % JUDGE_TIMEOUT
    except Exception as e:
        return "", None, time.time() - t0, "%s: %s" % (type(e).__name__, e)
    elapsed = time.time() - t0
    pass  # 不删：保留 prompt 副本供审计

    # 从 JSONL 里找 text 与 result 事件
    text, usage = "", None
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") == "text":
            text += ev.get("text", "")
        elif ev.get("type") == "result":
            tk = ev.get("tokens") or {}
            pin = tk.get("input", 0) or 0
            pout = tk.get("output", 0) or 0
            usage = {
                "input_tokens": pin,
                "output_tokens": pout,
                "estimated_cost_usd": round(pin * PRICE_IN / 1e6 + pout * PRICE_OUT / 1e6, 6),
                "model": "deepseek-flash",
                "channel": "query-file",
            }
            if ev.get("text"):
                text = ev["text"]
    if r.returncode != 0:
        return text, usage, elapsed, "exit=%d %s" % (
            r.returncode, (r.stderr or "")[:200])
    return text.strip(), usage, elapsed, None


def call_judge_file(prompt, tag, reasoning=None):
    """文件通道 + 原始回复落盘（每次调用都写 out/raw_<tag>.txt）。"""
    res = _call_judge_file(prompt, tag, reasoning)
    _dump_raw(tag, res[0] if res else "")
    return res


def _call_judge(prompt, tag, reasoning=None):
    """跑一次 hermes 判据。短 prompt 走 -z，超长自动转文件通道。

    返回 (text, usage_dict, elapsed, error)。
    """
    if len(prompt) > MAX_PROMPT_CHARS:
        return _call_judge_file(prompt, tag, reasoning)
    usage_path = os.path.join(OUT_DIR, "_usage_%s.json" % tag)
    os.makedirs(OUT_DIR, exist_ok=True)
    io.open(os.path.join(OUT_DIR, "prompt_%s.txt" % tag), "w", encoding="utf-8").write(prompt)
    cmd = ["hermes", "-z", prompt, "--reasoning", reasoning or REASONING,
           "--skills", "", "-t", "", "--ignore-rules",
           "--usage-file", usage_path]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=JUDGE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "", None, time.time() - t0, "超时（%ds）" % JUDGE_TIMEOUT
    except Exception as e:
        return "", None, time.time() - t0, "%s: %s" % (type(e).__name__, e)
    elapsed = time.time() - t0
    usage = None
    if os.path.exists(usage_path):
        try:
            usage = json.load(io.open(usage_path, encoding="utf-8"))
        except Exception:
            usage = None
        try:
            os.remove(usage_path)
        except OSError:
            pass
    if r.returncode != 0:
        return (r.stdout or ""), usage, elapsed, "exit=%d %s" % (
            r.returncode, (r.stderr or "")[:200])
    return (r.stdout or "").strip(), usage, elapsed, None


def call_judge(prompt, tag, reasoning=None):
    """命令行通道 + 原始回复落盘（每次调用都写 out/raw_<tag>.txt，空串写空文件）。"""
    res = _call_judge(prompt, tag, reasoning)
    _dump_raw(tag, res[0] if res else "")
    return res


# ───────────────────────────── 解析输出 ─────────────────────────────

FIELD_PAT = {
    "verdict": re.compile(r"判定[:：]\s*(通过|不通过|不适用)"),
    "evidence": re.compile(r"证据[:：]\s*[「\"']?(.+?)[」\"']?\s*(?=\n|$)", re.S),
    "reason": re.compile(r"理由[:：]\s*(.+?)(?=\n缺失[:：]|\Z)", re.S),
    "missing": re.compile(r"缺失[:：]\s*(.+?)(?=\n|\Z)", re.S),
}


def parse_output(text):
    out = {}
    for k, pat in FIELD_PAT.items():
        m = pat.search(text)
        out[k] = m.group(1).strip() if m else ""
    if not out["verdict"]:
        # 没解析出判定时，把整段当理由保留，判为解析失败
        out["verdict"] = ""
        out["reason"] = text[:600]
        out["parse_error"] = "未找到「判定：」行"
    return out


# ───────────────────────────── run ─────────────────────────────

def _layer_arg_strict(layer, units):
    """`run --layer` 认的形状：精确层名/单元名，或 `L4`/`L4_分镜`/`A`（字母+可选数字+分隔符）。

    英文旧层名（acting / script …）不在其中——那是已封的单规则通道，不许悄悄接到别的包上。
    """
    s = (layer or "").strip()
    if not s:
        return False
    if any(u.get("layer") == s or u.get("_file") == s for u in units):
        return True
    return bool(re.match(r"^[A-Za-z]\d*([ _-].*)?$", s))


def unit_for_layer(layer, units=None):
    """`--layer` → 该层的单元（精确层名/文件名优先，其次按 layer key：`L4_分镜`/`L4` 都认）。

    取不到 / 同 key 命中多个 → 打印候选清单，返回 None（调用方 exit 2），不猜。
    """
    units = all_units() if units is None else units
    layer = (layer or "").strip()
    cands = [u for u in units if u.get("layer") == layer or u.get("_file") == layer]
    if not cands:
        key = rl.layer_key(layer)
        cands = [u for u in units if key and rl.layer_key(u.get("layer")) == key]
    if len(cands) == 1:
        return cands[0]
    if not cands:
        print("【参数错】找不到层 %s 对应的单元。可用的层：" % layer)
    else:
        print("【参数错】层 %s 命中 %d 个单元，请用 unit --unit 指定：" % (layer, len(cands)))
    for u in (cands or units):
        print("  %-22s %s" % (u.get("_file"), u.get("layer") or ""))
    return None


def cmd_run(args):
    """`run --layer X` 走单元通道：等价 `unit --unit <该层单元>`，参数（含 --tags/--ruleset）都接。

    旧单规则通道已封：它直接吃静态 output_format，判定按编号对齐会串位。
    --tags/--ruleset 的解析与打印与 `unit` 共用 start_tags()（只一份实现）；
    不传 --tags → 按稿自动推断；all → exit 2。`--pass` 传 0 ＝ 只打印将跑条数、不发请求。
    """
    units = all_units()
    if not _layer_arg_strict(args.layer, units):
        # 旧单规则通道已封（原文案照旧）：它直接吃静态 output_format，判定按编号对齐会串位。
        # 旧英文层名（acting/script…）也没有对应单元，按同一句拒用，不去猜别的包。
        print("【拒用】旧单规则通道已停用（判定按编号对齐会串位）。请用 step_run.py，或 judge.py unit --unit。")
        return 2
    d = unit_for_layer(args.layer, units)
    if d is None:
        return 2
    print("【单元通道】层 %s → 单元 %s（旧单规则通道已封）"
          % (args.layer, d.get("_file") or d.get("unit")))
    ns = argparse.Namespace(**vars(args))
    ns.all = False
    ns.unit = d.get("_file") or d.get("unit")
    ns.pass_map = "%s:%d" % ((d.get("layer") or "").split()[0] or args.layer,
                             max(int(getattr(args, "pass_no", 1) or 0), 0))
    return cmd_run_unit(ns)


# ───────────────────────────── merge ─────────────────────────────

def load_run(layer, pass_no):
    p = os.path.join(OUT_DIR, "judge_%s_pass%d.json" % (layer, pass_no))
    if not os.path.exists(p):
        return None
    return json.load(io.open(p, encoding="utf-8"))


def cmd_merge(args):
    # 旧单规则通道已封：直接吃静态 output_format，跨段按编号对齐会串位。
    print("【拒用】旧单规则通道已停用（判定按编号对齐会串位）。请用 step_run.py，或 judge.py run-unit / units。")
    raise SystemExit(2)

    cur = load_run(args.layer, args.pass_no)
    if not cur:
        print("找不到结果文件（先跑 run）：judge_%s_pass%d.json"
              % (args.layer, args.pass_no))
        return 2
    prev = load_run(args.layer, args.pass_no - 1) if args.pass_no > 1 else None

    by_key = {}
    for r in cur["results"]:
        by_key.setdefault((r["rule_id"], r["seg"]), []).append(r)

    print("========== merge：%s 第 %d 遍 ==========" % (
        cur.get("layer_name") or args.layer, args.pass_no))
    print("%-26s %-4s %-8s %s" % ("规则", "段", "判定", "缺失/理由摘要"))
    print("-" * 92)
    fails, warns, na = [], [], []
    for (rid, seg), rs in sorted(by_key.items()):
        r = rs[0]
        v = r["verdict"] or "（未解析）"
        summary = (r["missing"] or r["reason"] or r["error"] or "")[:52].replace("\n", " ")
        print("%-26s %-4d %-8s %s" % (rid, seg, v, summary))
        if v == "不通过":
            (fails if r.get("hard") else warns).append(r)
        elif v == "不适用":
            na.append(r)

    # 跨遍比一致性
    if prev:
        prev_map = {(r["rule_id"], r["seg"]): r["verdict"] for r in prev["results"]}
        print("\n---- 与第 %d 遍的一致性 ----" % (args.pass_no - 1))
        stable, diverge = [], []
        for (rid, seg), rs in sorted(by_key.items()):
            a, b = prev_map.get((rid, seg)), rs[0]["verdict"]
            (stable if a == b else diverge).append((rid, seg, a, b))
        print("一致 %d 项，分歧 %d 项" % (len(stable), len(diverge)))
        if diverge:
            print("\n**分歧项（进存疑清单，交用户定，agent 不许自己拍板）**：")
            for rid, seg, a, b in diverge:
                print("  · %-26s 段%d：第%d遍=%s → 第%d遍=%s"
                      % (rid, seg, args.pass_no - 1, a, args.pass_no, b))

    print("\n---- 小结 ----")
    print("硬项不通过 %d 项 / 提示项 %d 项 / 不适用 %d 项"
          % (len(fails), len(warns), len(na)))
    if fails:
        print("\n**必须改（硬项）**：")
        for r in fails:
            print("  - %s 段%d：%s" % (r["rule_name"] or r["rule_id"], r["seg"],
                                       r["missing"] or r["reason"][:80]))
    return 0


# ───────────────────────────── summary（N+1）─────────────────────────────

SUMMARY_INSTR = """你是影视提示词审查的汇总员。下面是同一个层里多条规则的判断结果。
请按下面的规则整理出一份【修改单】。

整理规则：
1. 多条规则指向同一处问题 → 最优先采纳（交叉印证）
2. 只有一条规则提到、且不跟任何其他结论矛盾 → 采纳，并标注来源规则
3. 一条规则提到、但与其他多条结论矛盾 → 降到最低，放进「存疑」区，不要写进修改项
4. 判定「不适用」的忽略

修改单格式（逐条）：
【修改项 N】
位置: <精确到段/镜/句>
原文: "<逐字引用>"
改法: <具体改成什么／删什么／加什么>
依据: <哪条规则、判定什么>
影响: <会不会撞其他规则；无影响写「无」>
"""


def _row_fix(v, pass_results, iid):
    """一条判定的改法原文：先取合并结果，再退回各遍（merge_passes 不保留 fix 字段）。"""
    for key in ("fix", "fix_hint"):
        if (v or {}).get(key):
            return str(v[key])
    for p in (pass_results or []):
        rec = (p or {}).get(iid) or {}
        if rec.get("fix"):
            return str(rec["fix"])
    return ""


def _summary_rows(cur, layer=""):
    """结果文件 → 待改行（每条带 源于）。两种格式都认：

    · units_*.json（单元结果）：results[].items 摊平，逐条判据一行；
    · 旧 judge_*_pass*.json（单规则通道）：results 一条判据一行。
    只收「不通过 / 未解析」的行——通过/不适用不进修改单。
    """
    rows = []
    for r in (cur.get("results") or []):
        if not isinstance(r, dict):
            continue
        if layer and r.get("layer") and not str(r.get("layer")).startswith(layer):
            continue
        items = r.get("items")
        if isinstance(items, dict):
            prs = r.get("pass_results") or []
            for iid, v in items.items():
                v = v or {}
                if (v.get("verdict") or "") not in ("不通过", ""):
                    continue
                rows.append({
                    "id": str(iid), "unit": r.get("file") or "",
                    "seg": r.get("seg", 0), "name": "",
                    "verdict": v.get("verdict") or "",
                    "missing": v.get("missing") or "",
                    "fix": _row_fix(v, prs, iid),
                    "reason": v.get("reason") or "",
                    "源于": v.get("源于") or source_of(iid),
                })
            continue
        if (r.get("verdict") or "") not in ("不通过", ""):
            continue
        iid = str(r.get("rule_id") or r.get("id") or "")
        rows.append({
            "id": iid, "unit": r.get("unit") or "",
            "seg": r.get("seg", 0), "name": r.get("rule_name") or "",
            "verdict": r.get("verdict") or "",
            "missing": r.get("missing") or "",
            "fix": _row_fix(r, [], iid),
            "reason": r.get("reason") or "",
            "源于": r.get("源于") or source_of(iid),
        })
    return rows


def _row_line(row, mark=""):
    """修改单一行：`- [id] 段N ｜源于：<来源> ｜判定 ｜缺失/改法`。"""
    bits = ["- [%s] 段%s ｜源于：%s" % (row.get("id"), row.get("seg"), row.get("源于"))]
    if row.get("unit"):
        bits.append("单元=%s" % row["unit"])
    bits.append("判定=%s" % (row.get("verdict") or "未解析"))
    if row.get("missing"):
        bits.append("缺失：%s" % _flat(row["missing"])[:120])
    if row.get("fix"):
        bits.append("改法：%s" % _flat(row["fix"])[:160])
    if mark:
        bits.append(mark)
    return " ｜ ".join(bits)


def cmd_summary(args):
    if getattr(args, "infile", ""):
        try:
            cur = json.load(io.open(args.infile, encoding="utf-8"))
        except Exception as e:
            print("读不了结果文件：%s（%s）" % (args.infile, e))
            return 2
    else:
        cur = load_run(args.layer, args.pass_no)
    if not cur:
        print("找不到结果文件，先跑 run")
        return 2
    rows = _summary_rows(cur, args.layer)
    if not rows:
        print("没有需要汇总的问题项（全部通过或全部不适用）")
        return 0

    # 来源与冲突：同一 id 两边都有且建议不同 → 标签判据为主，通用那条标「被覆盖」但不删。
    primary, covered = resolve_source_conflicts(rows)
    print("========== summary：%s 第 %d 遍 ==========" % (
        cur.get("layer_name") or args.layer, args.pass_no))
    print("同处识别：只按同一个 id 认同一处（同镜号+同问题点不可靠 → 未识别同处，仅标注来源）")
    print("待改清单（脚本维护 · 每条自报来源）：")
    for row in primary:
        print(_row_line(row))
    if covered:
        print("被标签判据覆盖 %d 条（通用那条不删，原样附在下面，供对照）：" % len(covered))
        for row in covered:
            print(_row_line(row, COVERED_MARK))
    else:
        print("被标签判据覆盖 0 条")

    # 报告太长就分批，绝不截断（喂给汇总模型的文本同样带 源于，AI 的清单也能自己标来源）
    batches, buf, size = [], [], 0
    for r in primary:
        chunk = "【%s 段%d】%s\n源于：%s\n判定：%s\n证据：%s\n理由：%s\n缺失：%s\n\n" % (
            r.get("name") or r["id"], r["seg"], r["unit"], r.get("源于"),
            r["verdict"] or "未解析", r.get("evidence") or "", r.get("reason") or "",
            r.get("missing") or "")
        if size + len(chunk) > 24000 and buf:
            batches.append("".join(buf))
            buf, size = [], 0
        buf.append(chunk)
        size += len(chunk)
    if buf:
        batches.append("".join(buf))

    print("\n问题项 %d 条，分 %d 批汇总（主建议 %d ｜ 被标签判据覆盖 %d）"
          % (len(rows), len(batches), len(primary), len(covered)))
    if getattr(args, "dry_run", False):
        print("（--dry-run：只出脚本维护的待改清单与来源/冲突计数，不调模型）")
        return 0
    if not batches:
        print("（没有可汇总的主建议：问题项全被标签判据覆盖，清单见上）")
        return 0

    os.makedirs(REPORTS_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    usages = []
    parts = []
    for i, batch in enumerate(batches, 1):
        prompt = SUMMARY_INSTR + "\n以上是规则判断结果，下面是全部判断（每条都标了源于）：\n\n" + batch
        if len(prompt) > MAX_PROMPT_CHARS:
            print("!! 第 %d 批 prompt 仍超长（%d 字符），请缩小批大小"
                  % (i, len(prompt)))
            return 2
        print("  第 %d/%d 批…（%d 字符）" % (i, len(batches), len(prompt)))
        text, usage, elapsed, err = call_judge(prompt, "summary%d" % i,
                                               reasoning_of(args.layer))
        if usage:
            usages.append(usage)
        if err:
            print("  !! 失败：%s" % err)
            continue
        parts.append(text)

    out_md = os.path.join(REPORTS_DIR, "修改单_%s_pass%d.md"
                          % (args.layer, args.pass_no))
    # 修改单 md 头部先落「脚本维护」的清单（带来源与覆盖计数），AI 正文接在后面：
    # 来源是算出来的，不许交给模型转述——模型那份只作建议。
    _script = ["## 待改清单（脚本维护 · 每条自报来源）", ""]
    _script += [_row_line(row) for row in primary]
    if covered:
        _script += ["", "### 被标签判据覆盖 %d 条（不删，原样附上）" % len(covered), ""]
        _script += [_row_line(row, COVERED_MARK) for row in covered]
    _script += ["", "> 同处识别：只按同一个 id 认同一处；同镜号+同问题点未识别同处，仅标注来源。", ""]
    body = "\n\n---\n\n".join(parts) if len(parts) > 1 else (parts[0] if parts else "")
    _tk = sum_tokens(usages)
    header = ("# 修改单 · %s · 第 %d 遍\n\n> 来源：%s\n> 生成：%s\n> 问题项：%d 条"
              "（主建议 %d ｜ 被标签判据覆盖 %d）\n> token：%s\n\n---\n\n"
              % (cur.get("layer_name") or args.layer, args.pass_no,
                 cur.get("file", ""), time.strftime("%Y-%m-%d %H:%M"),
                 len(rows), len(primary), len(covered), tokens_text(_tk)))
    io.open(out_md, "w", encoding="utf-8").write(
        header + "\n".join(_script) + "\n---\n\n" + body)
    print("\n" + tokens_text(_tk))
    print("修改单：%s" % out_md)
    return 0


# ───────────────────────────── verify ─────────────────────────────

def verify_map(layer):
    """取该层每条的验伪规则：{rule_id: verify_dict}"""
    try:
        d, _ = load_layer(layer)
    except SystemExit:
        return {}
    return {r.get("id"): r.get("verify") for r in d.get("rules", []) if r.get("verify")}


def check_evidence(v, verdict, evidence):
    """验证据句是否真的满足规则。返回 (ok, 说明)。

    · 判「通过」：证据句必须含 require_all 的每一项、且至少含 require_any 一项
    · 判「不通过」：证据句必须真的含 fail_evidence_any 里的问题词
    """
    if not v:
        return True, ""
    ev = (evidence or "").strip()
    if not ev or ev in ("无", "无证据", "—", "-"):
        return False, "证据句为空"

    if verdict == "通过":
        for item in v.get("require_all", []):
            if not re.search(item["pattern"], ev):
                return False, "证据句缺「%s」——判通过但证据不满足" % item["name"]
        any_items = v.get("require_any", [])
        if any_items and not any(re.search(i["pattern"], ev) for i in any_items):
            return False, "证据句不含「%s」任一项——判通过但证据不满足" % (
                "/".join(i["name"] for i in any_items))
        return True, ""

    if verdict == "不通过":
        pat = v.get("fail_evidence_any")
        if pat and not re.search(pat, ev):
            return False, "判不通过，但证据句里找不到问题词——疑似误判"
        return True, ""
    return True, ""


def cmd_verify(args):
    """验证据：AI 说「过」时必须给出能验的原文。

    这一层不依赖 AI——用规则里写死的关键词去验 AI 给的证据句，
    验不过就改判「假通过」。防的是「看着像过了」。
    """
    cur = load_run(args.layer, args.pass_no)
    if not cur:
        print("找不到结果文件")
        return 2
    vmap = verify_map(args.layer)
    print("========== verify：%s 第 %d 遍 ==========" % (
        cur.get("layer_name") or args.layer, args.pass_no))
    print("验伪规则：%d 条 / 总条数 %d" % (len(vmap), len(cur["results"])))

    structural, fake_pass, fake_fail = [], [], []
    checked = 0
    for r in cur["results"]:
        v = r["verdict"]
        ev = (r["evidence"] or "").strip()
        # ① 结构问题
        if v in ("通过",) and (not ev or ev in ("无", "无证据", "—", "-")):
            structural.append((r, "判通过但没给出证据句"))
            continue
        if v == "" or r.get("parse_error"):
            structural.append((r, "输出没解析出判定（%s）" % (r.get("parse_error") or "格式不符")))
            continue
        if v == "不通过" and not (r["missing"] or "").strip():
            structural.append((r, "判不通过但没说缺什么"))
            continue
        # ② 证据是否真满足规则
        vd = vmap.get(r["rule_id"])
        if vd:
            checked += 1
            ok, why = check_evidence(vd, v, ev)
            if not ok:
                (fake_pass if v == "通过" else fake_fail).append((r, why))

    print("深度验证据：%d 条（有验伪规则的）" % checked)
    if not (structural or fake_pass or fake_fail):
        print("OK 全部通过：结构完整 %d 条，证据成立 %d 条"
              % (len(cur["results"]), checked))
        return 0

    if structural:
        print("\n!! 结构问题 %d 条：" % len(structural))
        for r, why in structural:
            print("  - %-26s 段%d：%s" % (r["rule_id"], r["seg"], why))
    if fake_pass:
        print("\n!! 假通过 %d 条（AI 说过了，但证据句验不过）：" % len(fake_pass))
        for r, why in fake_pass:
            print("  - %-26s 段%d：%s" % (r["rule_id"], r["seg"], why))
            print("      证据：%s" % (r["evidence"] or "")[:120])
    if fake_fail:
        print("\n!! 疑似误判 %d 条（说不过，但证据句里没有问题词）：" % len(fake_fail))
        for r, why in fake_fail:
            print("  - %-26s 段%d：%s" % (r["rule_id"], r["seg"], why))
            print("      证据：%s" % (r["evidence"] or "")[:120])
    print("\n这些条目要么重跑，要么人工看过再采纳——不许直接当结论用。")
    return 1


# ───────────────────────────── 单元模式 ─────────────────────────────

def _rel_segs(path):
    """path 相对当前规则集目录的路径段（备份/合并目录靠它判）。"""
    return os.path.relpath(path, units_dir()).split(os.sep)


def _merge_unit_items(base, extra):
    """叠加集里同名单元出现两次：条目按 id 合并（先出现的留着，不静默改内容）。"""
    have = {it.get("id") for it in (base.get("items") or []) if isinstance(it, dict)}
    for it in (extra.get("items") or []):
        if isinstance(it, dict) and it.get("id") and it["id"] in have:
            continue
        base.setdefault("items", []).append(it)


def all_units():
    """当前规则集下所有活单元（整份单元文件）；`A+B` 叠加时同名单元合并条目。

    跳过哪些文件由 ruleset_loader.is_live_unit 一处判定（`_bak_…/`、`_已合并/`、`sub/`、
    根上散放的 META.yaml 都不算单元；`packs/` 的 A/B/C 算主线要跑的 3 个单元）。
    每份带 `_path`（绝对路径）与 `_file`（文件名去扩展名）。
    """
    out, seen = [], {}
    for _root, path in rl.unit_files(units_dirs()):
        name = os.path.splitext(os.path.basename(path))[0]
        d = rl.read_doc(path)
        if not d:
            continue
        if name in seen:
            _merge_unit_items(seen[name], d)
            continue
        d["_path"] = path
        d["_file"] = name
        seen[name] = d
        out.append(d)
    return out


def all_unit_files():
    """新版单元只扫当前规则集目录（units_dirs()），不碰老的 RULES_DIR。"""
    return [d["_path"] for d in all_units()]


def all_rule_files():
    """load_unit 能按名加载的全部规则文件 = 单元（老层 + 三包）+ 小层标签库。"""
    return sorted(all_unit_files() + [p for _r, p in rl.sub_files(units_dirs())])


def load_unit(name):
    """按文件名或 unit 字段加载一个判定单元（含 sub/ 下的标签库）。

    单元名→文件的映射不变：先按文件名（去扩展名）比，再按 `unit:` 字段比；
    叠加集里同名单元已在 all_units() 合并过条目，这里取到的就是合并后的那一份。
    """
    for d in all_units():
        if d.get("_file") == name:
            return d
    for _root, path in rl.sub_files(units_dirs()):
        if os.path.splitext(os.path.basename(path))[0] == name:
            d = rl.read_doc(path)
            if d:
                d["_path"] = path
                d["_file"] = name
                return d
    for d in all_units():
        if d.get("unit") == name:
            return d
    for _root, path in rl.sub_files(units_dirs()):
        d = rl.read_doc(path)
        if d and d.get("unit") == name:
            d["_path"] = path
            d["_file"] = os.path.splitext(os.path.basename(path))[0]
            return d
    raise SystemExit("找不到单元：%s\n可用：%s" % (
        name, ", ".join(os.path.splitext(os.path.basename(p))[0] for p in all_rule_files())))


_SUB_CACHE = {}


PACK_MEMBERS = {"A": ["L1", "L2"], "B": ["L4", "L3", "L5"], "C": ["L6", "L8"]}


def sub_items_for(layer_key):
    """命中标签的小层条目中，归属本包（或本层）的那些。env: PROMPTGATE_SUB_TAGS=武戏,配乐。$0"""
    raw = os.environ.get("PROMPTGATE_SUB_TAGS") or ""
    tags = [t.strip() for t in raw.split(",") if t.strip()]
    members = PACK_MEMBERS.get(layer_key) or ([layer_key] if layer_key.startswith("L") else [])
    if not tags or not members:
        return []
    hit = []
    for t in tags:
        if t not in _SUB_CACHE:
            try:
                _SUB_CACHE[t] = load_unit(t)
            except Exception:
                _SUB_CACHE[t] = {}
        for it in (_SUB_CACHE[t].get("items") or []):
            if it.get("owner") in members:
                it2 = dict(it)
                it2["_from"] = t
                hit.append(it2)
    return hit


def _cmp_item(it):
    """并入比对时忽略来源字段（文件/集/标签只说明它从哪来）。"""
    return {k: v for k, v in it.items()
            if k not in ("file", "_file", "_path", "_from")}


def merge_cond_tags(units, tags):
    """把 `_cond/` 里选中标签的条件条**同时**并进层单元与 A/B/C 包单元（原地改 units）。

    归属：条目自带 `layer`（如「L2 演出」）。
      · 包单元：按条目自己的层归包（A=L1+L2，B=L4+L3+L5，C=L6+L8）；
      · 层单元：同层的 L* 单元。
    两处都要并：真跑判定走三包，`judge units`/核对按层看，少并入哪一边都会让
    「勾了标签条数不对」。以前只并包、不并层，勾选后层侧一条不长。
    同 id 同内容去重（留先出现），同 id 不同内容直接报错——与 ruleset_loader.load
    同一口径，不静默覆盖。tags 空 → 原样返回（默认不加载）。
    """
    if not tags:
        return units
    packs = [u for u in units if rl.layer_key(u.get("layer")) in ("A", "B", "C")]
    by_layer = {}
    for u in units:
        lk = rl.layer_key(u.get("layer"))
        if lk.startswith("L"):
            by_layer.setdefault(lk, u)

    def _merge_into(tgt, it):
        have = {x.get("id"): x for x in (tgt.get("items") or []) if isinstance(x, dict)}
        old = have.get(it["id"])
        if old is not None:
            if _cmp_item(old) == _cmp_item(it):
                return
            raise SystemExit(
                "同 id 内容不同，拒绝并入：%s（%s ↔ %s）"
                % (it["id"], old.get("_file") or old.get("file"), it.get("file")))
        it2 = dict(it)
        it2["_from"] = "cond:" + cu["unit"]
        tgt.setdefault("items", []).append(it2)

    for d in units_dirs():
        try:
            conds = rl.cond_units(d, tags)
        except rl.RulesetError as e:
            print("【参数错】%s" % e)
            raise SystemExit(2)
        for cu in conds:
            for it in cu["items"]:
                lk = rl.layer_key(it.get("layer"))
                targets = [u for u in packs
                           if lk in PACK_MEMBERS.get(rl.layer_key(u.get("layer")), [])]
                if lk in by_layer:
                    targets.append(by_layer[lk])
                if not targets:
                    print("  ! 条件条 %s（层 %s）没有归属单元，未并入" % (it.get("id"), lk))
                    continue
                for tgt in targets:
                    _merge_into(tgt, it)
    return units


def _unit_by_name(units, name):
    """在已并入条件条的单元列表里按文件名/unit 名取一个；取不到退回 load_unit。"""
    for d in units:
        if d.get("_file") == name or d.get("unit") == name:
            return d
    return load_unit(name)


def unit_items(d):
    base = d.get("items") or d.get("rules") or []
    key = (d.get("layer") or "").split()[0]
    extra = sub_items_for(key)
    return base + extra if extra else base


def _prompt_body(raw):
    """只取第一个 ```text 投段块（判据上下文/待改清单也算正文会污染检出）。找不到退回全文。"""
    m = re.search(r"```text[ \t]*\r?\n(.*?)```", raw or "", re.S)
    return m.group(1) if m else (raw or "")


def detect_features(raw):
    """给 applies_if 用的特征。只在投段块里捡，脚本自己写进稿子的内容不算。"""
    raw = _prompt_body(raw)
    return {
        "dialogue": "<d>" in raw,
        "n_shots": len(set(re.findall(r"\[Shot \d+\]", raw))),
        "toon": bool(re.search(r"(?i)cel-shaded|celshading|toon-shad|real-time 3d|三渲二", raw)),
        "speed": bool(re.search(r"(?i)\b(slams?|rips?|darts?|whips?|drives?|pierces?|charges?|full speed|at speed)\b|全速|高速|极快|冲入", raw)),
        "fight": bool(re.search(r"(?i)\b(sword|stab|slash|punch|kick|parry|blade)\b|剑刺|挥剑|拔剑|刺入|斩", raw)),
    }


def should_run(d, feats):
    """applies_if → (是否跑, 跳过原因)。合法值见 ruleset_loader.APPLIES_VALUES。

    未知值不再静默当 always：照跑（保守，不因写错字段漏判），但把 why 带出去，
    调用方会打印；skill_intake.lint 另把这种条目计为不合格（写错的字段要当场暴露）。
    """
    cond = (d.get("applies_if") or "always").strip()
    if cond == "always":
        return True, ""
    if cond == "fight_only":
        return feats.get("fight", False), "未检出打斗"
    if cond == "toon_style":
        return feats.get("toon", False), "未检出三渲二"
    if cond == "speed_check":
        return feats.get("speed", False), "未检出高速动作"
    if cond == "has_dialogue":
        return feats.get("dialogue", False), "本段无台词"
    if cond in ("has_cut", "has_multi_shot"):
        return feats.get("n_shots", 0) >= 2, "单镜"
    return True, "未知 applies_if 值：%s（已按 always 处理）" % cond


def active_items(d, feats):
    """按条目级 applies_if 过滤 unit_items(d)。返回 (kept, skipped)，便于打印跳过项。

    单元级 applies_if 由 should_run(d, feats) 判（--all 时）；条目级用同一套条件，
    只把 {'applies_if': cond} 喂进去，不走单元级分支。
    """
    kept, skipped = [], []
    for it in unit_items(d):
        ok, _why = should_run({"applies_if": it.get("applies_if")}, feats)
        (kept if ok else skipped).append(it)
    return kept, skipped


# ────────────────── 判据来源：每条判据自报身份（通用 / 标签）──────────────────
# 库里有两类规则：主库 `L*/`（always，通用判据）与 `_cond/<轴>/<值>.yaml`（标签判据，
# 条目可以带 `tag: 轴/值`）。判定结果要把「这条判据从哪来」一起带出去，别让人回头看库。
# 来源是**入口属性**，不是从内容推的：认条目的 `tag`，没 tag 就认文件路径（`_cond/` 下
# 的上一级目录＝轴、文件名＝值）。不看关键词——同一句话在主库和标签库含义可以不同。

SRC_MAIN = "通用判据"
SRC_TAG = "标签判据"
COVERED_MARK = "（被标签判据覆盖）"

_SRC_CACHE = {}


def _cond_pos(segs):
    """路径段里 `_cond` 的位置（精确段名比较；整个工作区路径就叫 …_workspace，不许误判）。"""
    return segs.index(rl.COND_DIR) if rl.COND_DIR in segs else -1


def _tag_label(axis, value):
    if axis and value:
        return "%s：%s/%s" % (SRC_TAG, axis, value)
    if value:
        return "%s：%s" % (SRC_TAG, value)
    return SRC_TAG


def item_source(it, path=""):
    """一条判据的「源于」：`通用判据` 或 `标签判据：<轴>/<值>`。

    path：条目自己没带 file/_file 时，代指它所在文件（主库条目由单元文件兜底）。
    判标签库只看两处证据：条目自带 `tag`，或文件路径落在 `_cond/<轴>/<值>.yaml` 上；
    `_from: cond:<unit>` 是合并时打的记号，也能认出它是条件条（轴从编号表补）。
    """
    it = it if isinstance(it, dict) else {}
    p = str(it.get("_file") or it.get("file") or path or "").replace("\\", "/")
    segs = [s for s in p.split("/") if s and s not in (".", "..")]
    at = _cond_pos(segs)
    axis = segs[at + 1] if (at >= 0 and len(segs) > at + 1) else ""
    value = (os.path.splitext(segs[at + 2])[0]
             if (at >= 0 and len(segs) > at + 2) else "")
    tag = str(it.get("tag") or "").strip()
    is_cond = at >= 0 or str(it.get("_from") or "").startswith("cond:")
    if not is_cond and not tag:
        return SRC_MAIN
    if tag:
        if "/" in tag:
            a, v = tag.split("/", 1)
            return _tag_label(a.strip(), v.strip())
        return _tag_label(axis, tag)
    if at >= 0:
        return _tag_label(axis, value)
    # 只剩 `_from: cond:<unit>`：轴从编号表（唯一出处 rl.tag_index）补
    unit = str(it.get("_from") or "").split(":", 1)[-1].strip()
    try:
        for r in cond_index():
            if r.get("unit") == unit:
                return _tag_label(r.get("axis") or "", unit)
    except Exception:
        pass
    return _tag_label("", unit)


def source_map(dirs=None):
    """id → 源于（全库扫一遍，按规则集目录缓存）。同 id 两边都有时以标签库为准。

    只为**没有自带 源于 的老结果**兜底：结果行里已经写了 源于 的，以行为准——
    那份结果是按当时加载的集算的，不拿现在的库去追认。
    """
    key = tuple(dirs) if dirs is not None else ("*",)
    if key in _SRC_CACHE:
        return _SRC_CACHE[key]
    ds = list(dirs) if dirs is not None else list(units_dirs())
    out = {}
    try:
        for d in all_units():
            for it in (d.get("items") or []):
                if isinstance(it, dict) and it.get("id"):
                    out.setdefault(str(it["id"]),
                                   item_source(it, d.get("_path") or ""))
    except Exception:
        pass
    for d in ds:
        try:
            paths = rl.cond_files(d)
        except Exception:
            continue
        for p in paths:
            try:
                doc = rl.read_doc(p) or {}
            except Exception:
                continue
            ax = str(doc.get("axis") or "").strip()
            vl = str(doc.get("unit")
                     or os.path.splitext(os.path.basename(p))[0]).strip()
            for it in (doc.get("items") or []):
                if isinstance(it, dict) and it.get("id"):
                    out[str(it["id"])] = item_source(dict(it, _file=p),
                                                     path=p) or _tag_label(ax, vl)
    _SRC_CACHE[key] = out
    return out


def source_of(iid, fallback=SRC_MAIN, dirs=None):
    """某个判据 id 的源于（老结果兜底用）。查不到按通用判据算——不许凭空编标签。"""
    return source_map(dirs).get(str(iid)) or fallback


def _src_kind(src):
    return "tag" if str(src or "").startswith(SRC_TAG) else "main"


def _flat(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _suggestion(row):
    """一条判定的「建议」指纹：判定 ＋ 改法 ＋ 缺失，逐字比较用。

    只比原文，不做语义判断——两条改法用词不同就是不同建议，不许猜它们是不是一个意思。
    """
    return "%s|%s|%s" % (row.get("verdict") or "",
                         _flat(row.get("fix") or ""),
                         _flat(row.get("missing") or ""))


def source_conflicts(rows):
    """同一处出现两边相反的判定 → {id: 被覆盖的通用条数}。

    「同一处」只认**同一个 id**（id 就是判据身份，可靠）。同镜号＋同问题点没有可靠识别，
    一律不在这里合并——不许拿关键词猜冲突。建议逐字相同（两边说的一样）不算冲突。
    """
    grp = {}
    for r in (rows or []):
        if isinstance(r, dict) and r.get("id"):
            grp.setdefault(str(r["id"]), []).append(r)
    out = {}
    for iid, rs in grp.items():
        tags = [r for r in rs if _src_kind(r.get("源于")) == "tag"]
        mains = [r for r in rs if _src_kind(r.get("源于")) != "tag"]
        if not tags or not mains:
            continue
        if set(_suggestion(r) for r in tags) == set(_suggestion(r) for r in mains):
            continue          # 两边说法一样：同 id 重复而已，不是冲突
        out[iid] = len(mains)
    return out


def resolve_source_conflicts(rows):
    """按「标签判据优先」把行分成 (主建议, 被覆盖)，并给每条打 源于。

    覆盖规则（只对同一个 id 生效）：标签判据那条当主建议；通用那条**不删**，
    标 `（被标签判据覆盖）` 交给汇总单列计数。说法一样的直接去重留一条（不标覆盖）。
    返回 (primary, covered)；两边都没有 rows 时原样返回。
    """
    rows = list(rows or [])
    conf = source_conflicts(rows)
    if not conf:
        return rows, []
    primary, covered = [], []
    for r in rows:
        iid = str(r.get("id") or "")
        if iid not in conf:
            primary.append(r)
            continue
        if _src_kind(r.get("源于")) == "tag":
            r = dict(r, 主建议=True)
            primary.append(r)
        else:
            covered.append(dict(r, 覆盖=COVERED_MARK))
    return primary, covered


def _file_section(raw, head_prefix):
    """取稿子里某个 ## 段落（判据上下文 / 作者原话）——不另开文件，全部写在稿子里。"""
    NL = chr(10)
    out, on = [], False
    for l in raw.splitlines():
        if l.startswith("## "):
            on = l.strip().startswith(head_prefix)
            continue
        if on:
            out.append(l)
    return NL.join(out).strip()


# ───────────────────── 条件标签：固定编号 / 三种写法 / 默认推断 ─────────────────────
# 语义（用户定，改之前先问）：
#   · always 主库恒跑，标签只做追加；
#   · 不传 --tags → always ＋ 按稿子自动推断的标签；
#   · --tags none → 只要 always；--tags <选择> → 编号 / 轴-值 / 简名 三种写法都认；
#   · all 拒绝（exit 2）——全选必须逐项写出来，让人看清自己勾了什么。
# 编号表与解析器只在 ruleset_loader 里有一份（COND_AXIS_ORDER / COND_ORDER / resolve_tags）；
# 这里只留别名与 CLI 语义（all 拒、错误消息带编号清单），不再自己解析。
COND_AXIS_ORDER = rl.COND_AXIS_ORDER
COND_ORDER = rl.COND_ORDER


class TagError(Exception):
    """--tags 写法不合法（调用方打【参数错】+ 编号清单，exit 2）。"""


def _dw(s):
    """显示宽度（中日韩全角算 2）。列对齐用 len() 会被中文挤歪。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in str(s))


def _ljust_dw(s, w):
    return str(s) + " " * max(0, w - _dw(s))


def cond_index(dirs=None):
    """`_cond/` 的固定编号清单：[{n, unit, axis, cond, count, path}]（实现见 rl.tag_index）。"""
    return rl.tag_index(list(dirs) if dirs is not None else units_dirs())


def tag_index_text(idx):
    """编号清单原文：报错时给人照抄，不让人自己数。"""
    out = ["全部编号（共 %d 个标签）：" % len(idx)]
    for r in idx:
        out.append(" %2d  %s %3d 条" % (r["n"], _ljust_dw(r["axis"] + "/" + r["unit"], 26),
                                        r["count"]))
    return out


def parse_tags(raw, idx):
    """--tags 的值 → 有序去重的 [unit]；None/空 → None（= 未指定，交给调用方推断）。

    解析本身在 rl.resolve_tags（唯一解析器，与 load / build_packs 共用）：
    `none` → []（只要主库）；编号（1,6）/ 轴-值（画风域/toon_shaded）/ 简名（toon_shaded）
    三种写法都认，可以混写；`none` 与具体标签混写时直接忽略 none（always 本来就恒跑）。
    `all`（不分大小写）在命令行仍一律拒绝：报错里列出全部编号，逼人逐项写清。
    认不出 / 越界 → TagError（调用方打编号清单，exit 2）。
    """
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    parts = rl._tag_tokens(s)
    if not parts:
        return None
    if any(p.lower() == "all" for p in parts):
        raise TagError("不支持 all；要全选请逐个指定：--tags %s"
                       % ",".join(str(r["n"]) for r in idx))
    try:
        return rl.resolve_tags(parts, idx)
    except rl.RulesetSpecError as e:
        raise TagError(str(e))


def base_count():
    """always 主库条数（不并条件条）。规则集解析失败 → 0，由调用方另行报错。"""
    try:
        return len(rl.load(rl.spec_text(None))[0])
    except rl.RulesetError:
        return 0


def count_with(tags):
    """always ＋ tags 选中条件条后的真实条数（去重后，以 loader 为准）。"""
    try:
        return len(rl.load(rl.spec_text(None), tags=list(tags or []))[0])
    except rl.RulesetError:
        return 0


def print_checklist(idx, chosen, inferred=None, base=None, total=None):
    """打印【启用条件·勾选清单】。inferred=None → 标题按「--tags 指定」写。"""
    chosen = list(chosen or [])
    if base is None:
        base = base_count()
    if total is None:
        total = count_with(chosen)
    if inferred is None:
        print("【启用条件·勾选清单】← 为 --tags 指定；也可改稿内「## 声明」表，或回填编号")
    else:
        print("【启用条件·勾选清单】← 为本次自动推断；把编号回填 --tags，或改稿内「## 声明」表")
    for r in idx:
        mark = ""
        if inferred is not None and r["unit"] in inferred:
            reason = inferred[r["unit"]]
            mark = "  ← " + (reason if reason.startswith("声明 ") else "命中 " + reason)
        elif inferred is None and r["unit"] in chosen:
            mark = "  ← 已选"
        print("%2d  %s %3d 条%s" % (r["n"], _ljust_dw("%s/%s" % (r["axis"], r["unit"]), 26),
                                    r["count"], mark))
    print("─" * 32)
    print("always 主库恒跑 %d 条（不参与勾选）" % base)
    nums = [str(r["n"]) for r in idx if r["unit"] in chosen]
    label = "推断结果" if inferred is not None else "已选"
    print("%s：%s → 合计 %d 条" % (label, " + ".join(nums) if nums else "无", total))
    return total


def start_tags(raw, tags_raw="", idx=None):
    """`--tags` 的唯一启动解析（run 与 unit 共用：解析 + 【启用条件】打印只此一份）。

    tags_raw 空 → 按稿自动推断（raw 也空才退回只主库）；`none` → 只主库；
    编号 `1,6` / 轴-值 `画风域/toon_shaded` / 简名 `toon_shaded` → 追加；`all` → 拒绝。
    返回 (chosen, inferred, rc)；rc=2 表示参数错（已打印【参数错】+ 编号清单）。
    """
    idx = cond_index() if idx is None else idx
    try:
        chosen = parse_tags(tags_raw, idx)
    except TagError as e:
        print("【参数错】%s" % e)
        for line in tag_index_text(idx):
            print(line)
        return None, None, 2
    inferred = None
    if chosen is None:
        if raw:
            chosen, why, warns = infer_tags(raw, idx)
            inferred = why
            for w in warns:
                print(w, file=sys.stderr)
        else:
            chosen = []
    print_checklist(idx, chosen, inferred=inferred, total=count_with(chosen))
    return chosen, inferred, 0


# ---- 稿内「## 声明」表 → 标签（声明优先，缺失/留空回落正则）----
_DECL_BOOLS = (
    ("has_dialogue", ("有台词", "台词", "对白", "dialogue")),
    ("fight_only", ("打斗", "武戏", "打戏", "fight")),
    ("speed_check", ("高速", "速度", "speed")),
    ("has_cut", ("多镜", "切镜", "镜头数", "cut")),
    ("continuation", ("续段", "续接", "continuation")),
)
_DECL_STYLE_KEYS = ("画风", "风格", "style")
_STYLE_LETTER = {"a": "realistic", "b": "cel_2d", "c": "cg_3dcg"}
_STYLE_WORDS = (("三渲二", "toon_shaded"), ("toon", "toon_shaded"),
                ("cel-shad", "toon_shaded"), ("cel shading", "toon_shaded"),
                ("二维", "cel_2d"), ("cel_2d", "cel_2d"), ("cel2d", "cel_2d"),
                ("水墨", "ink"), ("ink", "ink"),
                ("3dcg", "cg_3dcg"), ("3d cg", "cg_3dcg"), ("三维", "cg_3dcg"),
                ("cg", "cg_3dcg"),
                ("写实", "realistic"), ("实拍", "realistic"), ("real", "realistic"))


def _truth(v):
    """是/否 一类值 → True/False/None（None=没写，回落正则）。"""
    s = (v or "").strip().lower()
    if not s:
        return None
    if s in ("是", "有", "yes", "y", "true", "1", "✓", "√", "on"):
        return True
    if s in ("否", "无", "没有", "no", "n", "false", "0", "×", "x", "off"):
        return False
    return None


def _style_of_value(v, idx):
    """声明里的画风值 → 标签名。字母（C1=A/B/C）与词（三渲二 / 3D CG / 写实）都认。"""
    s = (v or "").strip()
    low = s.lower()
    if not low:
        return None
    for w, unit in _STYLE_WORDS:
        if w in low:
            return unit
    m = re.match(r"^([a-z])[\s、.．)）\-—:：]?$", low)
    if m:
        return _STYLE_LETTER.get(m.group(1))
    for r in (idx or []):
        if low in (r["unit"].lower(), (r["axis"] + "/" + r["unit"]).lower()):
            return r["unit"]
    return None


def parse_declaration(raw, idx=None):
    """稿内「## 声明」表 → ({tag|'style': 值}, {key: 依据原文})。

    认 `| C1 | 画风 | B |`、`| C3 | 有台词 | 是 |` 这种三列；值留空 = 没声明（回落正则）。
    另认行内 `C1=B`（表被改坏时的兜底）。读不到 → ({}, {})，绝不抛异常。
    """
    got, why = {}, {}
    try:
        sec = _file_section(raw, "## 声明")
    except Exception:
        return got, why
    if not sec:
        return got, why
    for line in sec.splitlines():
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) < 2:
                continue
            if all(not c or set(c) <= set("-: ") for c in cells):
                continue                      # |---|---| 分隔行
            head = " ".join(cells[:-1]).lower()
            val = cells[-1]
            code = cells[0]
            key = None
            if any(k in head for k in _DECL_STYLE_KEYS):
                key = "style"
            else:
                for tag, kws in _DECL_BOOLS:
                    if any(k in head for k in kws):
                        key = tag
                        break
            if key is None:
                continue                      # 表头 / 无关行
            if key == "style":
                unit = _style_of_value(val, idx)
                if unit:
                    got["style"] = unit
                    why["style"] = "%s=%s" % (code, val)
            else:
                b = _truth(val)
                if b is not None:
                    got[key] = b
                    why[key] = "%s=%s" % (code, val)
            continue
        for m in re.finditer(r"\b(C\d)\s*[=:：]\s*([A-Za-z\u4e00-\u9fff][^\s,，、|]*)", s):
            code, val = m.group(1), m.group(2)
            if code.upper() != "C1":
                continue          # 其它编号不带项名，认不出是哪一项，不猜
            unit = _style_of_value(val, idx)
            if unit:
                got["style"] = unit
                why["style"] = "%s=%s" % (code, val)
    return got, why


def regex_tags(raw):
    """正文正则推断 → ({unit: 依据}, {tag: 命中的原文})。只在 ```text 投段块里捡。"""
    body = _prompt_body(raw or "")
    got, hits = {}, {}

    def _hit(pat, label=None):
        m = re.search(pat, body, re.I)
        if not m:
            return ""
        hits[label or m.group(0)] = m.group(0)
        return m.group(0)

    # 画风是单选：按正文里先出现的那个画风词落一个标签（2026-12-09 扩词：原来只认
    # cel-shaded / 三渲二，实测 "Real-time 3D toon-shaded game render" 一条都认不出，
    # 于是三渲二稿只有加「## 声明」才命中 37 条条件判据）
    _style_words = (
        ("toon_shaded", r"cel-shaded|toon[- ]?shaded|re-?altime 3d toon|三渲二|卡通渲染"),
        ("cel_2d", r"cel[- ]?2d|2d cel|赛璐璐|二维动画|flat 2d|2d anime"),
        ("cg_3dcg", r"3d ?cg|full 3d|cgi|三维动画|影视级三维"),
        ("realistic", r"photoreal|live[- ]action|realistic|实拍|写实"),
        ("photochemical_film", r"film grain|35 ?mm film|photochemical|胶片质感"),
        ("ink", r"ink wash|水墨|线稿风"),
    )
    _first = None
    for _tag, _pat in _style_words:
        m = re.search(_pat, body, re.I)
        if m and (_first is None or m.start() < _first[1]):
            _first = (_tag, m.start(), m.group(0))
    if _first:
        got[_first[0]] = _first[2]
        hits[_first[2]] = _first[2]
    if re.search(r"<d>", body):
        hits["<d>"] = "<d>"
        got["has_dialogue"] = "<d>"
    f = _hit(r"sword|剑刺")
    if f:
        got["fight_only"] = f
    s = _hit(r"slams?|full speed")
    if s:
        got["speed_check"] = s
    shots = sorted(set(re.findall(r"\[Shot \d+\]", body)))
    if len(shots) >= 2:
        hits["shots"] = shots
        got["has_cut"] = "%d 个 %s" % (len(shots), "/".join(shots[:2]))
    c = _hit(r"continuation|airlock|续段")
    if c:
        got["continuation"] = c
    return got, hits


_DECL_LABEL = {"has_dialogue": "有台词", "fight_only": "打斗", "speed_check": "高速",
               "has_cut": "多镜", "continuation": "续段", "style": "画风"}


def infer_tags(raw, idx=None):
    """稿子 → (标签名单, {unit: 依据}, 警告)。声明优先；声明与正文不一致 → 告警并以声明为准。"""
    decl, decl_why = parse_declaration(raw, idx)
    reg, _hits = regex_tags(raw)
    # 画风只认一个（单选）：正文检出哪个画风就取哪个，不再硬写 toon_shaded
    _styles = ("toon_shaded", "cel_2d", "cg_3dcg", "realistic", "photochemical_film", "ink")
    reg_style = next(((k, reg[k]) for k in _styles if reg.get(k)), None)
    final, warns = {}, []

    def _code(k):
        return decl_why.get(k, "").split("=")[0]

    # 画风：声明给了就只认声明（一个标签），否则用正则检出的三渲二
    if decl.get("style"):
        final[decl["style"]] = "声明 " + decl_why.get("style", "")
        if reg_style and decl["style"] != reg_style[0]:
            warns.append("[声明不一致] 画风：声明=%s（%s），正文检出 %s→%s（以声明为准）"
                         % (decl["style"], decl_why.get("style", ""), reg_style[1], reg_style[0]))
    elif reg_style:
        final[reg_style[0]] = reg_style[1]

    for tag, _kws in _DECL_BOOLS:
        r_hit = reg.get(tag)
        if tag in decl:
            if decl[tag]:
                final[tag] = "声明 " + decl_why.get(tag, "")
            if decl[tag] and not r_hit:
                warns.append("[声明不一致] %s：声明=是（%s），正文未检出（以声明为准）"
                             % (_DECL_LABEL.get(tag, tag), _code(tag)))
            elif (not decl[tag]) and r_hit:
                warns.append("[声明不一致] %s：声明=否（%s），正文检出 %s（以声明为准）"
                             % (_DECL_LABEL.get(tag, tag), _code(tag), r_hit))
        elif r_hit:
            final[tag] = r_hit

    order = {r["unit"]: r["n"] for r in (idx or cond_index())}
    tags = sorted(final, key=lambda t: order.get(t, 999))
    return tags, final, warns


SPECS_DIR = os.path.join(HERE, "specs")


def spec_block(items):
    """本单元用到哪些生成规格；只注入「最小字段」及其后的两节（控制体积）。"""
    names = []
    for it in items:
        sp = (it.get("spec") or "").strip()
        if sp and sp not in names:
            names.append(sp)
    if not names:
        return ""
    out = []
    for nm in names:
        p = os.path.join(SPECS_DIR, nm + ".md")
        if not os.path.exists(p):
            out.append("【生成规格·%s】缺失：specs/%s.md 不存在——改法按判据里的示例给" % (nm, nm))
            continue
        txt = io.open(p, encoding="utf-8").read()
        i = txt.find("<!-- inject:start -->")
        if i >= 0:
            body = txt[i + len("<!-- inject:start -->"):]
        else:
            k = txt.find("## 四、")
            body = txt[k:] if k >= 0 else txt
        out.append("【生成规格·%s】摘自 specs/%s.md —— 改法必须按这里的字段与句式写，不许自造：\n%s"
                   % (nm, nm, body[:2200]))
    return "\n\n".join(out)


def build_unit_prompt(d, seg_text, seg_no, upstream="", source="", items=None):
    items = items if items is not None else unit_items(d)
    lines = []
    for i, it in enumerate(items, 1):
        _sc = it.get("scope")
        _head = "%d. 【%s】" % (i, it.get("name", it.get("id")))
        if _sc:
            _head += "（范围：%s）" % _sc
        lines.append(_head + "\n" + it.get("ask", "").strip())
    # 输出模板的编号行必须按「本次实际要判的条目」动态生成：
    # yaml 的 output_format 里写死的行数是全量条目数；条目级 applies_if 过滤后
    # （如 C 的 style_five_layers 被跳过）写死行会多一行，模型照它答就会从第 6 条起串位。
    # 做法：从 output_format 剔除所有 `N. 【…】<通过` 行，在原位填入按 items 生成的行。
    _extras = [it for it in items if it.get("_from")]
    _nbase = len(items) - len(_extras)
    _num_re = re.compile(r"^\s*\d+\.\s*【.*】\s*<通过")

    def _fmt_row(_i, _it, with_fix=True):
        _nm = (_it.get("name") or _it.get("id") or "").strip()
        _tail = "<通过/不通过/不适用> ｜ 缺失：<≤15 字>"
        if with_fix:
            _tail += " ｜ 改法：<仅不通过时写>"
        return "  %d. 【%s】%s" % (_i, _nm, _tail)

    _rows = [_fmt_row(_i, _it) for _i, _it in enumerate(items[:_nbase], 1)]
    # 命中标签后并入的小层条目：编号接着基础条目往下排，照旧排在最后
    _fmt_extra = "\n".join(
        _fmt_row(_i, _it, with_fix=False)
        for _i, _it in enumerate(_extras, _nbase + 1))
    _kept, _placed = [], False
    for _ln in (d.get("output_format", "") or "").splitlines():
        if _num_re.match(_ln):
            if not _placed:
                _kept.append("\n".join(_rows))
                _placed = True
            continue
        _kept.append(_ln)
    if not _placed:
        _kept.append("\n".join(_rows))
    fmt = "\n".join(_kept).strip()
    if _fmt_extra:
        fmt = (fmt + "\n" + _fmt_extra) if fmt else _fmt_extra
    where = ("全篇（%d 段已拼成一条，段与段之间用【段 N】标记）" % seg_text.count("【段 ")
             if seg_no == 0 else "第 %d 段" % seg_no)
    up_block = ("【上游层已定（辅助判断·供你判得一致，不必照抄）】\n%s\n\n"
                % upstream.strip()) if (upstream or "").strip() else ""
    src_block = ("【作者原话／原始信息（这是素材真值，用来核稿子有没有跑偏；它本身不是被检查的稿子，"
                 "不要对它的措辞挑错）】\n%s\n\n"
                 % source.strip()) if (source or "").strip() else ""
    _out = """你是一个严格的影视提示词审查员。下面是一个审查单元，里面有几件事要逐项判。

【本单元：%s】
%s

%s
%s
【要判的 %d 件事（逐项判，一项都不能省）】
%s

%s【待判文本：%s】
%s

【输出格式（严格照此输出）】
%s

输出要求：
· 逐项一行，按编号 1~%d 对齐，不许合并成一段
· 理由只说判据要点，不要复述证据原文
· 判定只写三个词之一：通过 / 不通过 / 不适用
· 引不出原文的直接写「无证据」并按不通过处理
· **判「不通过」的每一项必须同时给「改法：」一句可直接粘进提示词的英文**（指名写哪个主体、什么数值、放在哪一镜）；只写缺失不写改法＝这一项没判完
· 改法里凡从人物／情绪／上下文**推出来的**值，后面标【推论】；实在推不出、只能占位的，标【占位·待补】并给中性值——不许空着说「请作者补充」
· **改法里不许用代词**（he/she/his/her/they/them）：一律写 `<Subject N>`。照抄带代词的改法会撞 $0 硬闸 Z19。
· 不许写「基本可以」「大致符合」这类模糊判断""" % (
        d.get("unit", d.get("_file")),
        d.get("layer_desc", "") + ((chr(10) + d["premise"].strip()) if d.get("premise") else ""),
        PREMISES % style_of(seg_text),
        src_block, len(items), "\n".join(lines), up_block, where, seg_text, fmt, len(items))
    _sb = spec_block(items)
    if _sb:
        _out = _out.replace("【待判文本", _sb + "\n\n【待判文本", 1)
    return _out


_TOOLCALL_MARKS = ("<｜｜DSML｜｜", "<||DSML||>", "queue-done", "record.py")


def _looks_like_toolcall(text):
    """模型把工具调用当答案吐回来了（不是判定）。

    实测 2026-12-09：B 层一次重试返回 353 字节的 `record.py queue-done q…`，
    解析按「没找到判定」处理，看不出根因；这条让它显式报出来并可重试。
    """
    t = text or ""
    return any(m in t for m in _TOOLCALL_MARKS) and "判定" not in t


def _iter_blocks(text):
    """按顶层编号切块 → [(num, body)]；没有编号就返回空。"""
    out = []
    marks = [(int(m.group(1)), m.start()) for m in re.finditer(r"^\s*(\d+)[\.、\)]", text or "", re.M)]
    for k, (num, pos) in enumerate(marks):
        end = marks[k + 1][1] if k + 1 < len(marks) else len(text)
        out.append((num, text[pos:end]))
    return out


def _align_by_name(text, items):
    """按【条目名】把回复对齐到条目：模型块数对不上时用它，不整遍作废。

    实测 2026-12-09：B 层 155 条、模型回 157 块（把 output_format 里的示例行也编了号），
    旧逻辑 `块数 != 条目 → 整遍作废`，157 条全变「未判」，整层 rc=7 重跑，白烧 12.7 万 token。
    条目名在 prompt 与回复里都是逐字的 `【名称】`，按它定位比按编号可靠。
    """
    hits = {}
    for i, it in enumerate(items, 1):
        nm = (it.get("name") or it.get("id") or "").strip()
        if not nm:
            continue
        pos = [m.start() for m in re.finditer(re.escape("【%s】" % nm), text or "")]
        if pos:
            hits[i] = pos[0]
    if not hits:
        return {}
    order = sorted(hits.items(), key=lambda kv: kv[1])
    spans = {}
    for k, (i, p) in enumerate(order):
        end = order[k + 1][1] if k + 1 < len(order) else len(text)
        spans[i] = text[p:end]
    return spans


def parse_unit_output(text, items):
    out = {}
    if _looks_like_toolcall(text):
        for it in items:
            out[it.get("id")] = {"verdict": "", "evidence": "", "reason": "", "missing": "",
                                 "fix": "", "raw": "", "parse_error": "模型返回的是工具调用残片，不是判定"}
        return out

    def _pick(seg):
        vm = re.search(r"(通过|不通过|不适用)", seg)
        em = re.search(r"证据[:：]\s*[「\"']?(.+?)[」\"']?\s*(?=[|｜]|缺失[:：]|\n|$)", seg, re.S)
        mm = re.search(r"缺失[:：]\s*(.+?)(?=[|｜]|\n|$)", seg, re.S)
        fm = re.search(r"改法[:：]\s*[「\"']?(.+?)[」\"']?\s*(?=[|｜]|\n|$)", seg, re.S)
        return {
            "verdict": vm.group(1) if vm else "",
            "evidence": (em.group(1).strip() if em else ""),
            "reason": seg[:1500],
            "missing": (mm.group(1).strip() if mm else ""),
            "fix": (fm.group(1).strip() if fm else ""),
            "raw": seg,
            "parse_error": "" if vm else "未解析出判定",
        }

    # 先数块数：模型多看/少看一项时逐条按序匹配会串位，改按条目名对齐（对不上才按序）
    blocks = _iter_blocks(text)
    counted = len(blocks)
    if counted != len(items):
        spans = _align_by_name(text, items)
        for i, it in enumerate(items, 1):
            seg = spans.get(i)
            if seg is None:
                seg = next((b for n, b in blocks if n == i), "")
            if not seg.strip():
                out[it.get("id")] = {"verdict": "", "evidence": "", "reason": "", "missing": "",
                                     "fix": "", "raw": "", "parse_error":
                                     "块数 %d != 条目 %d，且按名称也定位不到本条" % (counted, len(items))}
                continue
            rec = _pick(seg.strip())
            if rec["verdict"]:
                rec["parse_error"] = ""       # 名称对上了就是有效判定，块数偏差只作提示
            out[it.get("id")] = rec
        return out

    for i, it in enumerate(items, 1):
        seg = next((b for n, b in blocks if n == i), "")
        if not seg.strip():
            out[it.get("id")] = {"verdict": "", "evidence": "", "reason": "", "missing": "",
                                 "fix": "", "raw": "", "parse_error": "未找到第 %d 项" % i}
            continue
        out[it.get("id")] = _pick(seg.strip())
    return out


def cmd_units(args):
    print("========== 判定单元 ==========")
    idx = cond_index()
    try:
        chosen = parse_tags(getattr(args, "tags", ""), idx)
    except TagError as e:
        print("【参数错】%s" % e)
        for line in tag_index_text(idx):
            print(line)
        return 2
    if chosen is None:
        # 本入口不读稿子：没有正文可推断，就只列 always 主库（不是「没跑」，是「无从推断」）
        print("本入口无稿子，未做标签匹配")
        chosen = []
    print_checklist(idx, chosen)
    print("%-22s %-10s %-5s %-14s %s" % ("单元文件", "层", "条目", "applies_if", "说明"))
    print("-" * 100)
    total = 0
    n_units = 0
    units = merge_cond_tags(all_units(), chosen)
    for d in units:
        if d.get("layer") in ("format", "syntax"):
            continue
        items = unit_items(d)
        total += len(items)
        n_units += 1
        print("%-22s %-10s %-5d %-14s %s" % (
            d.get("_file"), (d.get("layer") or "")[:10],
            len(items), d.get("applies_if", ""),
            (d.get("applies_hint") or d.get("layer_desc") or "")[:36]))
    print("-" * 100)
    print("共 %d 个 AI 单元，%d 个判据" % (n_units, total))
    return 0


def cmd_tags(args):
    """`judge tags`：编号清单（固定编号）+ 主库数 + 全选合计。"""
    try:
        dirs = units_dirs()
    except SystemExit:
        return 2
    idx = cond_index(dirs)
    print("========== 条件标签（_cond/）==========")
    for r in idx:
        print("%2d  %s 条件 %-12s %3d 条"
              % (r["n"], _ljust_dw(r["axis"] + "/" + r["unit"], 26), r["cond"] or "—", r["count"]))
    n_base = base_count()
    n_all = count_with([r["unit"] for r in idx])
    n_cond = sum(r["count"] for r in idx)
    print("-" * 60)
    print("主库（always，恒跑）%d 条" % n_base)
    print("条件条合计 %d 条（默认不加载）" % n_cond)
    print("全选（--tags %s）%d 条" % (",".join(str(r["n"]) for r in idx), n_all))
    return 0


def cmd_plan(args):
    """`judge plan`：按稿子推断标签，打印勾选清单与条数；不调模型、不写结果。

    与真跑同一套解析（parse_tags → infer_tags → checklist），所以这里看到 164 条，
    `judge unit --all` 就并 164 条。用来在花钱之前把勾选核对一遍。
    """
    if not os.path.exists(args.file):
        print("找不到文件：%s" % args.file)
        return 2
    raw = io.open(args.file, encoding="utf-8").read()
    idx = cond_index()
    try:
        chosen = parse_tags(getattr(args, "tags", ""), idx)
    except TagError as e:
        print("【参数错】%s" % e)
        for line in tag_index_text(idx):
            print(line)
        return 2

    declared = []
    inferred = None
    if chosen is None:
        chosen, why, warns = infer_tags(raw, idx)
        inferred = why
        decl, decl_why = parse_declaration(raw, idx)
        declared = [decl_why[k] for k in sorted(decl_why)]
        for w in warns:
            print(w, file=sys.stderr)
        if declared:
            print("稿内声明：%s（声明优先于正文正则）" % "、".join(declared))
    total = print_checklist(idx, chosen, inferred=inferred, total=count_with(chosen))

    items, _meta = rl.load(rl.spec_text(None), tags=list(chosen))
    ids = sorted(i["id"] for i in items)
    sha = hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()
    print("判据 id 集合：%d 条  SHA256 %s" % (len(ids), sha))
    print("（本命令不调模型；要真跑：judge unit --file %s --all）" % os.path.basename(args.file))
    return 0 if total else 2


def parse_pass_map(s):
    """解析 "L3:2,L4:2,L5:2" → {'L3':2,'L4':2,'L5':2}。空串 → {}。"""
    m = {}
    for part in (s or "").split(","):
        if ":" in part:
            k, v = part.split(":", 1)
            try:
                m[k.strip()] = int(v)
            except ValueError:
                pass
    return m


def pass_zero(args):
    """本次调用是否「一遍都不跑」：不发请求、只打印将跑（据此免 run token）。

    run：--pass 0。unit：--pass-map 的值全为 0（单写 "0" 视为全局 0）。
    不传 / 含正数 → 会发请求，必须带 token。
    """
    if getattr(args, "cmd", "") == "run":
        return int(getattr(args, "pass_no", 1) or 0) <= 0
    s = (getattr(args, "pass_map", "") or "").strip()
    if s == "0":
        return True
    pm = parse_pass_map(s)
    return bool(pm) and all(int(v) <= 0 for v in pm.values())


def _empty_count(parsed, items):
    """这一遍解析结果里「判定为空」的条数（parse_unit_output 对每条都有键）。"""
    n = 0
    for it in items:
        if not ((parsed or {}).get(it.get("id")) or {}).get("verdict"):
            n += 1
    return n


def _sum_usage(a, b):
    """两次调用的 usage 相加（重试用）：token/成本累计，模型与渠道取有值的那个。"""
    a = dict(a or {})
    b = b or {}
    if not b:
        return _fix_usage(a, calls=1)
    if not a:
        return _fix_usage(dict(b), calls=1)
    out = dict(a)
    for k in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens",
              "reasoning_tokens", "total_tokens", "api_calls"):
        if k in a or k in b:
            out[k] = int(a.get(k) or 0) + int(b.get(k) or 0)
    out["estimated_cost_usd"] = round(
        float(a.get("estimated_cost_usd") or 0) + float(b.get("estimated_cost_usd") or 0), 6)
    out["model"] = a.get("model") or b.get("model")
    out["channel"] = a.get("channel") or b.get("channel")
    return _fix_usage(out, calls=2)


def merge_passes(items, parsed_list, pass_valid=None):
    """把同一单元 N 遍的解析结果合成一份（多数票，只数有效票）。

    pass_valid：每遍是否有效（空判定率未超阈）；缺省或长度不足按有效处理。
    v = 有效票数；agree = k/v；fix_votes 只数有效票。
    规则：v < ceil(N/2) → verdict="未判"（不放行、不进待改清单/待核区）；
          否则最高票 k*2 > v → 取该判定；否则 verdict="摇摆"（不进待改清单）。
    pass_verdicts 保留每遍原判定；evidence/reason/missing/raw/parse_error 取第一个有效遍那份。
    """
    out = {}
    n = len(parsed_list or [])
    if not pass_valid:
        pass_valid = [True] * n
    valid_idx = [i for i in range(n) if i < len(pass_valid) and pass_valid[i]]
    v = len(valid_idx)
    need = (n + 1) // 2          # ceil(N/2)
    for it in items:
        iid = it.get("id")
        base_pi = valid_idx[0] if valid_idx else 0
        base = dict(parsed_list[base_pi].get(iid, {})) if parsed_list else {}
        vs = [p.get(iid, {}).get("verdict", "") for p in parsed_list]
        rec = {
            "verdict": "",
            "evidence": base.get("evidence", ""),
            "reason": base.get("reason", ""),
            "missing": base.get("missing", ""),
            "raw": base.get("raw", ""),
            "parse_error": base.get("parse_error", ""),
            "pass_verdicts": vs,
            "pass_valid": [bool(x) for x in pass_valid],
            "valid_votes": v,
        }
        tally = {}
        for i in valid_idx:
            if vs[i]:
                tally[vs[i]] = tally.get(vs[i], 0) + 1
        k = max(tally.values()) if tally else 0
        rec["agree"] = "%d/%d" % (k, v)
        rec["fix_votes"] = tally.get("不通过", 0)
        if v < need:
            rec["verdict"] = "未判"     # 有效票不够半数：不放行、不进待改清单
        elif not tally:
            rec["verdict"] = ""        # 有效遍也都没解析出来：留空，按未解析上报
        elif k * 2 > v:
            rec["verdict"] = max(tally.items(), key=lambda kv: kv[1])[0]
        else:
            rec["verdict"] = "摇摆"
        out[iid] = rec
    return out


def cmd_run_unit(args):
    raw0 = io.open(args.file, encoding="utf-8").read()
    feats = detect_features(raw0)
    # 条件标签：--tags 显式 → 三种写法解析；不传 → 按稿子自动推断（always 恒跑，标签只追加）。
    # 解析与打印只走 start_tags()（`judge run --layer` 也调它，两边不许各写一份）。
    idx = cond_index()
    chosen, inferred, _rc = start_tags(raw0, getattr(args, "tags", ""), idx)
    if _rc:
        return _rc
    base_units = all_units()                 # 未并条件条的干净副本（all_units 每次重读文件）
    _units = merge_cond_tags(all_units(), chosen)
    if args.all:
        units = _units
        targets = []
        _has_packs = any(rl.layer_key(u.get("layer")) in ("A", "B", "C") for u in units)
        for d in units:
            if d.get("layer") in ("format", "syntax"):
                continue
            if (d.get("layer") or "").startswith("SUB"):
                continue
            _lk = (d.get("layer") or "").split()[0]
            if _has_packs and _lk in ("L1", "L2", "L3", "L4", "L5", "L6", "L8"):
                continue   # 切到三包后，成员层不再单独跑（避免与 A/B/C 重复）   # 小层包只由 step_run --sub 在标签命中时跑，--all 不许带跑
            ok, why = should_run(d, feats)
            if ok:
                targets.append(d)
            else:
                print("  跳过 %-18s（%s）" % (d["_file"], why))
    else:
        targets = [_unit_by_name(_units, args.unit)]

    _pm_raw = (getattr(args, "pass_map", "") or "").strip()
    pmap = parse_pass_map(_pm_raw)

    def passes_of(d):
        key = (d.get("layer") or "").split()[0] if d.get("layer") else ""
        if _pm_raw == "0":
            return 0
        return pmap.get(key, 1)

    # 启动即报将跑条数（在取段之前打：稿里没有 detailed_description 也能先看到勾选效果）。
    # 判据数 = applies_if 过滤后的条目数；基线 = 同一单元未并条件条时的条数。
    # 勾了标签但这里没涨，就是标签没并进这个单元（run/unit 两个入口共用本行，口径必须一致）。
    n_items = sum(len(active_items(d, feats)[0]) for d in targets)
    n_base = 0
    for _d in targets:
        _b = _unit_by_name(base_units, _d.get("_file"))
        n_base += len(active_items(_b if _b else _d, feats)[0])
    print("【将跑】判据 %d 条（always 基线 %d ＋ 条件 %d）｜单元 %d 个"
          % (n_items, n_base, n_items - n_base, len(targets)))

    # 一遍都不跑（run --pass 0 / unit --pass-map 0）：只到这一行，不取段、不发请求。
    if sum(passes_of(d) for d in targets) <= 0:
        print("【仅预览】本次 0 遍：不发请求、不落结果（--pass 0 / --pass-map ...:0）")
        return 0

    raw = raw0
    blocks = get_blocks(raw)
    if not blocks:
        print("找不到 detailed_description 块")
        return 2
    segs = [(i, segment_text(b)) for i, b in enumerate(blocks, 1)]
    if getattr(args, "seg", None):
        segs = [s for s in segs if s[0] == args.seg]
        if not segs:
            print("找不到第 %d 段（稿里只有 %d 段）" % (args.seg, len(blocks)))
            return 2

    global_whole = getattr(args, "whole", False)
    joined = "\n\n".join("【段 %d】\n%s" % (i, seg) for i, seg in segs)
    up_ctx = ""
    _upf = getattr(args, "upstream_file", "") or ""
    if _upf and os.path.exists(_upf):
        up_ctx = io.open(_upf, encoding="utf-8").read().strip()
        if up_ctx:
            print("  注入上游上下文：%s（%d 字）"
                  % (os.path.basename(_upf), len(up_ctx)))
    # 判据上下文 / 作者原话：优先从稿子自己的段落里取（一份文件就够）
    src_ctx = _file_section(raw, "## 作者原话") or _file_section(raw, "## 原始信息")
    _srcf = getattr(args, "source_file", "") or ""
    if _srcf and os.path.exists(_srcf):
        src_ctx = io.open(_srcf, encoding="utf-8").read().strip() or src_ctx
    if src_ctx:
        print("  注入作者原话：%d 字" % len(src_ctx))
    _upf = getattr(args, "upstream_file", "") or ""
    if not (_upf and os.path.exists(_upf)):
        _sec = _file_section(raw, "## 判据上下文")
        if _sec:
            print("  注入判据上下文（稿内段落）：%d 字" % len(_sec))
            up_ctx = _sec
    tasks = []
    whole_units = []
    # 所有单元一律整段判：把输入（无论 5s/60s/1h）当完整一件，不拆段。
    # 切分只在最后的「分段」环节做，这里不切。
    for d in targets:
        _key = ((d.get("layer") or "").split() or [""])[0]
        _items, _skipped = active_items(d, feats)
        if _skipped:
            print("  跳过 %d 条（applies_if 不满足）：%s"
                  % (len(_skipped),
                     ", ".join(str(x.get("id") or x.get("name") or "?") for x in _skipped)))
        tasks.append((d, 0, build_unit_prompt(d, joined, 0, up_ctx, src_ctx, _items),
                      passes_of(d), reasoning_of(_key), _items))
        whole_units.append(d.get("_file"))

    n_calls = sum(t[3] for t in tasks)
    print("\n========== judge unit run ==========")
    print("文件：%s" % os.path.basename(args.file))
    print("模式：整段整体判（%d 段拼 1 条，不拆段）｜单元 %d 个｜共 %d 次调用（含遍数）"
          % (len(segs), len(targets), n_calls))
    # 每层一行实际档位：env 覆盖 / 包默认，看日志就知道这一层烧的是哪档
    _seen_keys = set()
    for _t in tasks:
        _d, _sn, _p, _ps, _rsn = _t[:5]
        _key = ((_d.get("layer") or "").split() or [""])[0]
        if _key in _seen_keys:
            continue
        _seen_keys.add(_key)
        print("[档位] 本层 %s ｜ %s ｜ %d 遍" % (_key, _rsn, _ps), flush=True)
    over = [t for t in tasks if len(t[2]) > MAX_FILE_CHARS]
    if over:
        print("!! %d 条 prompt 超过 %d 字符（连文件通道都装不下），报错不出结果：" % (len(over), MAX_FILE_CHARS))
        for d, sn, p in (t[:3] for t in over[:3]):
            print("   %s 段%d：%d 字符" % (d["_file"], sn, len(p)))
        return 2
    file_mode = [t for t in tasks if len(t[2]) > MAX_PROMPT_CHARS]
    if file_mode:
        print("   %d 条超过 %d 字符，自动走文件通道（--query-file）"
              % (len(file_mode), MAX_PROMPT_CHARS))

    os.makedirs(OUT_DIR, exist_ok=True)
    results, total_cost, done = [], 0.0, 0
    total_calls, total_missing = 0, 0     # 实发调用次数（含重试）／没回 usage 的遍数
    t_start = time.time()

    n_pass = max([t[3] for t in tasks] or [1])
    if n_pass > 1:
        print("  热遍 1/%d，其余 %d 遍并行" % (n_pass, n_pass - 1), flush=True)

    items_of = {i: t[5] for i, t in enumerate(tasks)}
    # 每单元一个槽：parsed[pi] 按遍号回填（不靠完成顺序），最后按 pass0,pass1,… 交给 merge_passes
    slots = {i: {"parsed": [None] * max(t[3], 1), "usages": [], "elapsed": 0.0,
                 "errs": [], "left": t[3], "fin": False, "t0": None,
                 "usages_pi": [None] * max(t[3], 1),
                 "valid": [True] * max(t[3], 1),      # 该遍是否作废（空判定过多）
                 "empty": [""] * max(t[3], 1)}         # 该遍空判定的 "n/总"
             for i, t in enumerate(tasks)}

    def finish(i):
        """该单元全部遍都回来 → 聚合、落一条结果行。"""
        nonlocal done, total_cost, total_calls, total_missing
        d, sn, _prompt, passes, rsn, _items = tasks[i]
        s = slots[i]
        s["fin"] = True
        items = list(_items)
        parsed_list = [p if p is not None else {} for p in s["parsed"]]
        pass_valid = [bool(x) for x in s["valid"]]
        merged = merge_passes(items, parsed_list, pass_valid)
        # 每条判据自报身份：主库 → 通用判据；_cond/ → 标签判据：<轴>/<值>。
        # 认条目的 tag，没 tag 认文件路径；主库条目拿单元文件兜底（条目本身不带 file）。
        _srcs = {}
        for _it in items:
            if isinstance(_it, dict) and _it.get("id"):
                _srcs[str(_it["id"])] = item_source(_it, d.get("_path") or "")
        for _iid, _rec in merged.items():
            if isinstance(_rec, dict):
                _rec["源于"] = _srcs.get(str(_iid)) or source_of(_iid)
        usages = s["usages"]
        # 记账三值只在 aggregate_usage 一处算：合计无条件重算、次数按实发遍数、没回 usage 的遍只记数
        _usage, _calls, _missing = aggregate_usage(usages)
        cost = float((_usage or {}).get("estimated_cost_usd") or 0) if usages else 0.0
        # 两个汇总口径（单元行 / 报告同时报）：多数判定怎么分 + 任一遍判不通过的条数
        _vm, _any_fail = unit_tally(merged)
        total_calls += _calls
        total_missing += _missing
        _wall = time.time() - (s["t0"] if s["t0"] is not None else t_start)
        r = {"unit": d.get("unit"), "file": d.get("_file"), "layer": d.get("layer"),
             "seg": sn, "elapsed_s": round(s["elapsed"], 1),
             "wall_s": round(_wall, 1), "reasoning": rsn,
             "error": "; ".join(s["errs"]) if s["errs"] else None, "raw": "",
             "items": merged, "item_total": len(items), "passes": passes,
             "pass_results": parsed_list,
             "pass_usages": [u or {} for u in s["usages_pi"]],
             "pass_valid": pass_valid,          # 报告/流水线据此判「本轮是否作废」
             "pass_empty": [str(x or "") for x in s["empty"]],
             "valid_passes": sum(1 for x in pass_valid if x),
             "verdict_majority": _vm,           # 多数判定计数（通过/不通过/不适用 + 其他非零键）
             "any_fail_count": _any_fail,       # 任一遍判「不通过」的条数（与报告清单同口径）
             "usage": _usage if usages else None}
        results.append(r)
        total_cost += cost
        done += 1
        bad = sum(1 for v in merged.values() if v["verdict"] in ("不通过", "分歧", "摇摆"))
        noparse = sum(1 for v in merged.values() if not v["verdict"])
        nund = sum(1 for v in merged.values() if v["verdict"] == "未判")
        flag = "!" if (r["error"] or noparse or nund) else ("x" if bad else "OK")
        print(unit_line(done, len(tasks), flag, r["file"], r["seg"], r["elapsed_s"],
                        _vm, _any_fail, r["item_total"], noparse, nund), flush=True)
        if r["valid_passes"] < passes:
            print("      !! 有效遍 %d/%d（空判定过多已重试仍作废：%s）"
                  % (r["valid_passes"], passes,
                     "、".join("p%d" % (pi + 1) for pi, ok in enumerate(pass_valid) if not ok)),
                  flush=True)
        return r

    def run_pass(i, pi):
        """跑一个单元的第 pi 遍（0 起）；超长 prompt 的文件通道在 call_judge 里判。

        空判定（没解析出「判定」）超过 EMPTY_RATE_MAX → 同 prompt 重试 1 次（tag 加 _retry）；
        重试后仍超 → 本遍作废（valid=False），不进投票，但仍留在 pass_results/pass_usages 里。
        """
        d, sn, prompt, _passes, rsn = tasks[i][:5]
        if slots[i]["t0"] is None:
            slots[i]["t0"] = time.time()
        items = items_of[i]
        total = len(items)
        tag = "%s_s%d_p%d" % (d["_file"], sn, pi + 1)
        text, usage, elapsed, err = call_judge(prompt, tag, rsn)
        parsed = parse_unit_output(text, items) if text else {}
        n_empty = _empty_count(parsed, items)
        usage = dict(usage or {})
        usage["retries"] = 0
        if total and n_empty / float(total) > EMPTY_RATE_MAX:
            # 首遍空判定过多：同一 prompt 重试一次，两次的 token/成本一起记账
            n1 = n_empty
            text2, usage2, elapsed2, err2 = call_judge(prompt, tag + "_retry", rsn)
            parsed2 = parse_unit_output(text2, items) if text2 else {}
            n2 = _empty_count(parsed2, items)
            usage = _sum_usage(usage, usage2)
            usage["retries"] = 1
            usage["retry_empty"] = "%d/%d" % (n2, total)
            usage["first_empty"] = "%d/%d" % (n1, total)
            elapsed += elapsed2
            if err2:
                err = "; ".join(x for x in (err, "重试失败：%s" % err2) if x)
            print("      [p%d] %s 空判定 %d/%d 超 %.0f%% → 同 prompt 重试一次 → %d/%d"
                  % (pi + 1, d["_file"], n1, total, EMPTY_RATE_MAX * 100, n2, total),
                  flush=True)
            parsed, n_empty = parsed2, n2
        usage["empty"] = "%d/%d" % (n_empty, total)
        valid = (not total) or (n_empty / float(total) <= EMPTY_RATE_MAX)
        if not valid:
            err = "; ".join(x for x in (err, "p%d 未解析 %d/%d" % (pi + 1, n_empty, total)) if x)
        return parsed, usage, elapsed, err, {"valid": valid, "n_empty": n_empty, "total": total}

    def land(i, pi, fut):
        parsed, usage, elapsed, err, meta = fut.result()
        s = slots[i]
        s["parsed"][pi] = parsed
        s["usages"].append(usage)
        s["usages_pi"][pi] = usage
        s["elapsed"] += elapsed
        s["valid"][pi] = bool(meta.get("valid", True))
        s["empty"][pi] = "%d/%d" % (meta.get("n_empty", 0), meta.get("total", 0))
        if err:
            s["errs"].append(err)
        s["left"] -= 1
        if s["left"] <= 0 and not s["fin"]:
            finish(i)

    # 阶段 1：每单元只跑第 1 遍（缓存预热），单元之间仍按现有线程池并行
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        warm = {ex.submit(run_pass, i, 0): i for i, t in enumerate(tasks) if t[3] > 0}
        for fut in as_completed(warm):
            land(warm[fut], 0, fut)

    # 阶段 2：剩余各遍各自成独立任务，统一提交并发（不再在单元内部串行）
    rest = [(i, pi) for i, t in enumerate(tasks) for pi in range(1, t[3])]
    if rest:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_pass, i, pi): (i, pi) for i, pi in rest}
            for fut in as_completed(futs):
                i, pi = futs[fut]
                land(i, pi, fut)

    # 0 遍的单元（档位配 0）没有请求可发：直接落一份空记录，避免整单元缺失
    for i in range(len(tasks)):
        if not slots[i]["fin"]:
            finish(i)

    _grand = {k: sum(int((r.get("usage") or {}).get(k) or 0) for r in results)
              for k in ("input_tokens", "output_tokens", "cache_read_tokens",
                        "cache_write_tokens", "reasoning_tokens", "total_tokens", "api_calls")}
    if results:
        # 总数同样按实发遍数记（total_calls 在 finish 里逐单元累加），不拿上游 api_calls 相加
        _fix_usage(_grand, calls=total_calls, missing_usage_passes=total_missing)
    out_path = _unique_path(
        os.path.join(OUT_DIR, "units_%s" % time.strftime("%Y%m%d_%H%M%S")), ".json")
    io.open(out_path, "w", encoding="utf-8").write(json.dumps({
        "file": os.path.abspath(args.file), "ran_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_elapsed_s": round(time.time() - t_start, 1),
        "estimated_cost_usd": round(total_cost, 6),
        "tokens": _grand, "results": results,
    }, ensure_ascii=False, indent=2))
    print("\n耗时 %.1f 秒  %s  调用 %d 次  判据 %d 条%s"
          % (time.time() - t_start, tokens_text(_grand), total_calls,
             sum(r["item_total"] for r in results),
             ("  未回 usage %d 遍" % total_missing) if total_missing else ""))
    print("结果：%s" % out_path)
    return 0


def build_summary_prompt(results, layer):
    """整合（N+1）请求：读一层里各单元×段×遍的判定，出一份修改单。"""
    lines = []
    for r in results:
        lines.append("【%s · 段%s】" % (r.get("file"), r.get("seg")))
        merged = r.get("items") or {}
        for iid, v in merged.items():
            pv = v.get("pass_verdicts") or []
            bits = ["判定=%s" % v.get("verdict", ""), "各遍=%s" % "/".join(pv)]
            if v.get("missing"):
                bits.append("缺失=" + v["missing"][:120])
            if v.get("evidence"):
                bits.append("证据=" + v["evidence"][:100])
            lines.append("  - %s：%s" % (iid, "；".join(bits)))
    body = "\n".join(lines)
    return """你是一个严格的影视提示词审查汇总员。下面是「%s」这一层各单元在每一段、每一遍的判定记录。

%s

请基于这些判定，出一份【修改单】，按三类分开、逐条写：
1. 高优先（该改）：被多遍或多单元交叉指出的问题；每条写 问题／证据／建议怎么改。
2. 冲突（你来判）：两个单元或两遍给出互相矛盾的建议——写清冲突双方，并给出你倾向改哪个、为什么。
3. 无冲突、可选：只有一处提、没有冲突的；标出来由人定。

判据：多遍/多单元都指向同一处＝高优先；互相矛盾＝冲突（你自己判）；只一处且不冲突＝可选。
只写有内容的类别，别硬凑。中文、编号清楚。""" % (layer, body)


def cmd_summary_unit(args):
    d = json.load(io.open(args.infile, encoding="utf-8"))
    results = [r for r in d.get("results", [])
               if (r.get("layer") or "").startswith(args.layer)]
    if not results:
        print("（%s 层无可整合结果）" % args.layer)
        return 0
    prompt = build_summary_prompt(results, args.layer)
    text, usage, elapsed, err = call_judge(prompt, "summary_%s" % args.layer,
                                           reasoning_of(args.layer))
    print(text or ("（整合失败：%s）" % err))
    return 0 if not err else 1


def cmd_merge_unit(args):
    if getattr(args, "infile", None):
        p = args.infile
    else:
        cands = sorted(glob.glob(os.path.join(OUT_DIR, "units_*.json")))
        if not cands:
            print("找不到单元结果（先跑 unit --all）")
            return 2
        p = cands[-1]
    d = json.load(io.open(p, encoding="utf-8"))
    print("========== 单元结果汇总 ==========")
    print("来源：%s   稿子：%s" % (os.path.basename(p), os.path.basename(d.get("file", ""))))
    print("%s  耗时 %.1fs\n" % (tokens_text(d.get("tokens")), d.get("total_elapsed_s", 0)))
    fails, nas = [], []
    for r in sorted(d["results"], key=lambda x: (str(x["layer"]), str(x["file"]), x["seg"])):
        for iid, v in r["items"].items():
            _src = v.get("源于") or source_of(iid)
            tag = "[%s] %-18s 段%d %-22s ｜源于：%s" % (
                str(r["layer"])[:6], r["file"], r["seg"], iid, _src)
            if v["verdict"] == "不通过":
                fails.append((tag, v))
            elif not v["verdict"]:
                fails.append((tag + " 未解析", v))
            else:
                nas.append(tag)
    print("不通过 %d 项：" % len(fails))
    for tag, v in fails:
        print("  %s" % tag)
        msg = v["missing"] or v["reason"] or ""
        if msg:
            print("      %s" % msg[:110].replace("\n", " "))
    print("\n通过/不适用 %d 项" % len(nas))
    return 0


# ───────────────────────────── list / show ─────────────────────────────

def cmd_list(_args):
    print("========== 规则库 ==========")
    tr = ta = 0
    for path in layer_files():
        d = rl.read_doc(path)
        rules = d.get("rules", [])
        r = sum(1 for x in rules if x.get("engine") == "regex")
        a = sum(1 for x in rules if x.get("engine") == "ai")
        tr += r
        ta += a
        print("%-18s %-14s regex%-3d ai%-3d 共 %d 条"
              % (os.path.splitext(os.path.basename(path))[0],
                 d.get("layer_name", ""), r, a, len(rules)))
    print("-" * 60)
    print("%-18s %-14s regex%-3d ai%-3d 共 %d 条" % ("总计", "", tr, ta, tr + ta))
    return 0


def cmd_show(args):
    d, path = load_layer(args.layer)
    print("层：%s（%s）" % (args.layer, d.get("layer_name", "")))
    print("说明：%s\n" % d.get("layer_desc", ""))
    for r in d.get("rules", []):
        eng = r.get("engine")
        mark = "AI  " if eng == "ai" else "正则"
        print("[%s] %-28s %s" % (mark, r.get("id"), r.get("name", "")))
        print("       依据：%s" % r.get("source", ""))
        if eng == "ai":
            print("       为何交 AI：%s" % r.get("why_ai", "")[:100])
        else:
            print("       为何能正则：%s" % (r.get("why_closed")
                                          or d.get("all_closed_note", ""))[:100])
        print()
    return 0


# ───────────────────────────── main ─────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="AI 判断层：按规则逐条判提示词")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("run", help="并发跑一层规则（走单元通道；--tags/--ruleset 与 unit 同口径）")
    p.add_argument("--file", required=True)
    p.add_argument("--layer", required=True,
                   help="层名/层 key（L4_分镜 / L4 都行），映射到该层的判定单元")
    p.add_argument("--pass", dest="pass_no", type=int, default=1,
                   help="这一层跑几遍（0＝只打印将跑条数，不发请求）")
    p.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    p.add_argument("--tags", default="",
                   help="条件标签：编号 1,6 / 轴-值 / 简名，可混写；none=只要主库；不传=按稿子自动推断；all 被拒")
    p.add_argument("--ruleset", default=None,
                   help="规则集名/路径（如 rulesets/v0.2_promptwriting、v0.2_promptwriting 或绝对路径；默认取 META 里 default: true 的集，也可用 PROMPTGATE_RULESET）")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("merge", help="统计结果与跨遍一致性")
    p.add_argument("--layer", required=True)
    p.add_argument("--pass", dest="pass_no", type=int, default=1)
    p.set_defaults(func=cmd_merge)

    p = sub.add_parser("summary", help="N+1 汇总出修改单")
    p.add_argument("--layer", required=True)
    p.add_argument("--pass", dest="pass_no", type=int, default=1)
    p.add_argument("--infile", default="",
                   help="指定结果 JSON（units_*.json 或 judge_*_pass*.json；默认取 out/judge_<层>_pass<N>.json）")
    p.add_argument("--dry-run", dest="dry_run", action="store_true",
                   help="只出脚本维护的待改清单（每条带源于）与冲突计数，不调模型")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("verify", help="验证据结构，抓假通过")
    p.add_argument("--layer", required=True)
    p.add_argument("--pass", dest="pass_no", type=int, default=1)
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("list", help="列出所有层")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("show", help="看某层规则详情")
    p.add_argument("--layer", required=True)
    p.set_defaults(func=cmd_show)

    # ── 单元模式（推荐）──────────────────────────────────────────
    p = sub.add_parser("units", help="列出所有判定单元（层/方向/条目数/适用条件）")
    p.add_argument("--reasoning", default="", help="按包覆盖推理档位，如 B=high,C=medium")
    p.add_argument("--tags", default="",
                   help="条件标签：编号 1,6 / 轴-值 画风域/toon_shaded / 简名 toon_shaded；none=只要主库。本入口不读稿，不传=只列主库；all 被拒")
    p.add_argument("--ruleset", default=None,
                   help="规则集名/路径（如 rulesets/v0.2_promptwriting、v0.2_promptwriting 或绝对路径；默认取 META 里 default: true 的集，也可用 PROMPTGATE_RULESET）")
    p.set_defaults(func=cmd_units)

    p = sub.add_parser("tags", help="列出 _cond/ 条件标签（固定编号/条数/主库数/全选合计）")
    p.add_argument("--ruleset", default=None,
                   help="规则集名/路径（默认取 META 里 default: true 的集，也可用 PROMPTGATE_RULESET）")
    p.set_defaults(func=cmd_tags)

    p = sub.add_parser("plan", help="试算：按稿子推断条件标签，打印勾选清单与条数（不调模型）")
    p.add_argument("--file", required=True)
    p.add_argument("--tags", default="",
                   help="条件标签：编号 1,6 / 轴-值 / 简名，可混写；none=只要主库；不传=按稿子自动推断；all 被拒")
    p.add_argument("--ruleset", default=None,
                   help="规则集名/路径（默认走 META 的 default 集，也可用 PROMPTGATE_RULESET）")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("unit", help="跑一个判定单元，或 --all 跑全部适用单元")
    p.add_argument("--file", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--all", action="store_true", help="跑所有 applies_if 匹配的单元")
    g.add_argument("--unit", help="只跑指定单元（文件名或 unit 名）")
    p.add_argument("--seg", type=int, help="只跑第 N 段（1 起）")
    p.add_argument("--whole", action="store_true",
                   help="整条判：把所有段拼成一条，每个单元只发 1 次（不再每段各判一次）")
    p.add_argument("--pass-map", default="",
                   help="按层跑几遍，如 L3:2,L4:2,L5:2（不传=每单元 1 遍）")
    p.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    p.add_argument("--upstream-file", default="", help="上游层已定上下文文件（辅助判断，可选）")
    p.add_argument("--source-file", default="", help="作者原话/原始信息文件（素材真值，只作判据参考）")
    p.add_argument("--reasoning", default="", help="按包覆盖推理档位，如 B=high,C=medium")
    p.add_argument("--tags", default="",
                   help="条件标签：编号 1,6 / 轴-值 / 简名，可混写；none=只要主库；不传=按稿子自动推断；all 被拒")
    p.add_argument("--ruleset", default=None,
                   help="规则集名/路径（如 rulesets/v0.2_promptwriting、v0.2_promptwriting 或绝对路径；默认取 META 里 default: true 的集，也可用 PROMPTGATE_RULESET）")
    p.set_defaults(func=cmd_run_unit)

    p = sub.add_parser("merge-unit", help="汇总单元结果，列出不通过项")
    p.add_argument("--infile", help="指定结果 JSON（默认取最新）")
    p.set_defaults(func=cmd_merge_unit)

    p = sub.add_parser("summary-unit", help="整合（N+1）：读一层多遍结果，出修改单")
    p.add_argument("--infile", required=True, help="units_*.json 路径")
    p.add_argument("--layer", required=True, help="层 key，如 L4")
    p.set_defaults(func=cmd_summary_unit)

    args = ap.parse_args()

    # 按包覆盖推理档位（--reasoning B=high,C=medium）：并进 env，本进程与子进程同一套解析
    if getattr(args, "reasoning", ""):
        if not set_reasoning_map(args.reasoning):
            print("【参数错】--reasoning 应写成 B=high,C=medium（可用档位：%s）"
                  % "/".join(VALID_REASONING))
            return 2

    # 规则集解析（--ruleset > PROMPTGATE_RULESET > 默认集）：写进 env（`A+B` 原样），
    # 后面所有 units_dirs()/load_unit() 与子进程都按同一个 spec 串解析
    if getattr(args, "ruleset", None):
        try:
            rl.set_dirs(args.ruleset)      # 名字/路径错在这里就报，不等到跑单元
        except rl.RulesetError as e:
            print("【参数错】%s" % e)
            return 2
        os.environ["PROMPTGATE_RULESET"] = args.ruleset.strip()

    # 旧单规则通道已封：merge 直接进 cmd_merge 打【拒用】并 exit 2。
    # 放在 token 闸之前，让拒用信息不被「缺 token」覆盖；token 闸只管 run/unit。
    if args.cmd == "merge":
        return args.func(args)

    # 铁律：judge 只许被 step_run→pipeline 调用；直连 run/unit（含 --all）一律拒跑。
    # 例外 1：旧单规则通道（层名对不上单元，如 acting）由 cmd_run 自己打【拒用】并 exit 2，
    #         不发请求，不占 token 闸，也不能被「缺 token」抢走拒用信息。
    # 例外 2：一遍都不跑（run --pass 0 / unit --pass-map 全 0）不发请求、只打印将跑，免 token。
    if args.cmd == "unit" or (args.cmd == "run"
                              and _layer_arg_strict(getattr(args, "layer", ""), all_units())):
        if not pass_zero(args):
            _tok = os.environ.get("PROMPTGATE_RUN_TOKEN", "")
            _tf = os.path.join(HERE, "_run_token")
            _ok = False
            if _tok and os.path.exists(_tf):
                try:
                    _ok = io.open(_tf, encoding="utf-8").read().strip() == _tok
                except Exception:
                    _ok = False
            if not _ok:
                print("【铁律·拒跑】judge 只能由 step_run→pipeline 调用（缺有效 run token）。直连 `judge unit --all` 一律拒绝。")
                return 2

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
