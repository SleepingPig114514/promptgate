# -*- coding: utf-8 -*-
"""check_guide.py —— 按 h3-prompt-guide 第 7 节自检清单机检 H3 提示词。

用途：六段式 / 自由创作线的提示词，投段前必跑。动作迁移线（24 句骨架）不走本脚本，
      走 run_latent.py 的 gate_skeleton()。

用法：python check_guide.py <提示词文件.md> [--allow-single]
      --allow-single  用户明令只出英文单框时用（默认要求中英双框）

多段：文件里有多个 ```text 块时**全部**逐段检查——第 1、2 项是文件级，第 3–12 项每段各跑一次。
      只取最后一块会把前面所有段漏掉，而稿面看不出漏检（多段文件的段 001 常常最脏）。

退出码：0 = 硬项全过（可能有 warn）／1 = 有硬项不合格／2 = 文件或 detailed_description 缺失

移植到新项目时不需要改任何常量。
"""
import io
import os
import re
import sys

PRON_EN = re.compile(r"\b(it|its|it's|they|them|their|theirs|he|him|his|she|her|hers)\b", re.I)

# 正文秒数：数字形式 + 英文单词形式。
# 单词形式用「时间介词 + 其后 4 个词内出现 second」判定：
#   "at roughly a quarter second" -> 命中（修饰词可叠用）
#   "take a second piece"        -> 不命中（无介词前置，是「第二块」）
# 介词白名单里不能放 take/last，否则会把「第二块」重新请回来。
SECONDS_ANY = re.compile(
    r"(?i)(\d+(?:\.\d+)?\s*(?:s|sec|secs|second|seconds)\b"
    r"|(?:at|about|around|roughly|approximately|nearly|almost|just|within|after|for|over|in)\s+"
    r"(?:[a-z'-]+\s+){0,4}(?:second|seconds|sec|secs)\b"
    r"|\b\d+\s*fps\b)"
)

# 运镜词表（guide 3.5）
CAMERA_VERB = re.compile(
    r"(?i)\b(zoom(?:s|ing)?\s+(?:in|out)|push(?:es|ing)?\s+in|pull(?:s|ing)?\s+out|"
    r"pan(?:s|ning)?\s+(?:left|right)|truck(?:s|ing)?\s+(?:left|right)|"
    r"tilt(?:s|ing)?\s+(?:up|down)|pedestal(?:s|ing)?\s+(?:up|down)|"
    r"arc\s+shot|tracking\s+shot|static\s+shot|shake\s+(?:slightly|strongly)|"
    r"pov|roll\s+(?:clockwise|counterclockwise)|holds?\s+a\s+static)\b"
)

# 结尾动态证据（guide 3.3）
END_MOTION = re.compile(
    r"(?i)(keep(?:s|ing)?\s+\w+ing|still\s+(?:falling|spreading|sinking|drifting|streaming|turning)|"
    r"continues?\s+to|are\s+still\s+\w+ing|is\s+still\s+\w+ing|"
    r"settles?|sinks?|drifts?|streams?|falls?)\b"
)

ACTION_VERB = re.compile(
    r"(?i)\b(slam(?:s|med)?|driv(?:e|es|ing)|plung(?:e|es|ing)|stab(?:s|bed|bing)?|"
    r"burst(?:s|ing)?|rip(?:s|ped|ping)?|smash(?:es|ed|ing)?|"
    r"jolt(?:s|ed|ing)?|sag(?:s|ged|ing)?|bend(?:s|ing)?|snap(?:s|ped|ping)?|"
    r"drop(?:s|ped|ping)?|fall(?:s|ing)?|hit(?:s|ting)?|strike|struck|"
    r"fold(?:s|ed|ing)?|kick(?:s|ed|ing)?|swing(?:s|ing)?|swung|"
    r"comes? apart|come apart|breaks? apart|blows? apart|replac(?:e|ed|ing)|"
    r"spread(?:s|ing)?|sink(?:s|ing)?|clos(?:e|es|ing)|open(?:s|ed|ing)?|"
    r"rides?|carries|carried|cut(?:s|ting)?|slash(?:es|ed|ing)?|thrust(?:s)?)\b"
)

SIX_BLOCKS = ["subject_definitions", "summary", "retention_analysis",
              "detailed_description", "overall_soundscape", "non_diegetic_music"]

# guide 0.3 明文允许的说话人标记 (S1)/(S2)/(S1,S2)，不算「括号备注」
SPEAKER_ID = re.compile(r"^\(\s*S\d+\s*(?:,\s*S\d+\s*)*\)$")


# ---------------------------------------------------------------- 工具

def word_count(s):
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*", s))


def split_sentences(s):
    return [x for x in re.split(r"(?<=[.!?])\s+", s) if x.strip()]


def get_all_blocks(text):
    """所有含 detailed_description 的 ```text 块，按出现顺序。"""
    return [b for b in re.findall(r"```text\n(.*?)\n```", text, re.S)
            if "detailed_description:" in b]


def extract_desc(blk):
    """取 detailed_description 正文；字段可能折行，收到下一个字段或块末为止。

    先判 re.search 是否为 None 再取 group —— 直接 .group(1) 会在字段被改写时崩掉，
    检查脚本自己崩掉和没写检查是同一种结果。
    """
    m = re.search(r"detailed_description:\s*(.+?)(?=\n(?:overall_soundscape|non_diegetic_music):|\Z)",
                  blk, re.S)
    if m is None:
        return ""
    return m.group(1).strip()


# ---------------------------------------------------------------- 检查

def run_file_checks(raw, blocks, allow_single):
    """文件级：1 双语双框、2 框外映射声明。返回 (fails, warns)。"""
    fails, warns = [], []

    def item(no, name, ok, detail="", hard=True):
        print("  %s %-2s %-18s %s" % ("✓" if ok else ("✗" if hard else "!"), no, name, detail))
        if not ok:
            (fails if hard else warns).append("%s %s %s" % (no, name, detail))

    cn_blocks = [b for b in blocks if re.search(r"[\u4e00-\u9fff]", b)]
    if allow_single:
        item("1", "双语双框", True, "单框英文（--allow-single，用户明令）", hard=False)
    else:
        item("1", "双语双框", bool(cn_blocks), "缺中文框" if not cn_blocks else "")

    outside = re.sub(r"```text\n.*?\n```", "", raw, flags=re.S)
    has_map = ("映射声明" in outside) or ("用图映射" in outside)
    item("2", "框外映射声明", has_map, "" if has_map else "缺【本段工作流用图映射声明】")
    return fails, warns


def run_segment_checks(blk, desc, tag):
    """段级 3–12 项。tag 形如「[段1]」，多段时用来区分是哪一个块不合格。"""
    fails, warns = [], []

    def item(no, name, ok, detail="", hard=True):
        print("  %s %s%-2s %-18s %s" % ("✓" if ok else ("✗" if hard else "!"),
                                        tag, no, name, detail))
        if not ok:
            (fails if hard else warns).append("%s %s %s %s" % (tag, no, name, detail))

    has_d = "<d>" in blk
    item("3", "台词<d>", True, "有台词，需人工核语言标签" if has_d else "N/A 无台词", hard=False)

    brackets = [b for b in re.findall(r"[（(][^)）]{1,40}[)）]", desc) if not SPEAKER_ID.match(b)]
    item("4", "无括号备注", not brackets, "命中:%s" % brackets[:3] if brackets else "")

    nd = re.search(r"non_diegetic_music:\s*(.+)", blk)
    ok5 = bool(nd) and nd.group(1).strip().upper().startswith("N/A")
    item("5", "non_diegetic", ok5, "" if ok5 else "应为 N/A（未要求 BGM 时）")

    secs = [s.group(0) for s in SECONDS_ANY.finditer(desc)]
    item("6", "正文零秒数", not secs, "命中:%s" % secs[:3] if secs else "")

    pron = sorted(set(p.lower() for p in PRON_EN.findall(desc)))
    item("7", "全文无代词", not pron, "命中:%s" % pron if pron else "")

    wc = word_count(desc)
    item("8", "篇幅<=500词", wc <= 500, "%d 词" % wc)
    if wc < 350:
        warns.append("%s 8 篇幅 %d 词，低于动作类经验下限 350"
                     "（纯对话／文戏段 180–200 词属正常，人工确认即可）" % (tag, wc))

    order = [b for b in SIX_BLOCKS if re.search(r"^%s:" % b, blk, re.M)]
    item("9", "六段顺序", order == SIX_BLOCKS, "" if order == SIX_BLOCKS else "实际:%s" % "→".join(order))

    cams = sorted(set(x.lower() for x in CAMERA_VERB.findall(desc)))
    item("10", "运镜用词表", bool(cams),
         "命中:%s" % cams if cams else "只写了 no pan/no dolly 这类否定清单，缺 guide 3.5 的自然句")

    tail = desc[-300:]
    ok11 = bool(END_MOTION.search(tail))
    item("11", "结尾仍在进行", ok11,
         "" if ok11 else "最后 300 字符无运动证据（guide 3.3 禁静态摆拍收尾）", hard=False)

    sents = split_sentences(desc)
    if len(sents) >= 5:
        tail_sents = sents[int(len(sents) * 0.7):]
        n_act = sum(1 for s in tail_sents if ACTION_VERB.search(s))
        ratio = n_act / max(len(tail_sents), 1)
        item("12", "段尾动作密度", ratio >= 0.34,
             "段尾 %d 句里 %d 句有动作（%.0f%%）" % (len(tail_sents), n_act, ratio * 100), hard=False)
    return fails, warns


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    allow_single = "--allow-single" in sys.argv
    if not args:
        print("用法: python check_guide.py <提示词文件.md> [--allow-single]")
        return 2
    path = args[0]
    if not os.path.exists(path):
        print("[check_guide] 找不到文件：%s" % path)
        return 2

    raw = io.open(path, encoding="utf-8").read()
    blocks = get_all_blocks(raw)
    if not blocks:
        print("[check_guide] 找不到含 detailed_description 的 ```text 块，无法检查")
        return 2

    print("========== h3-prompt-guide 第7节自检 ==========")
    print("  文件: %s（%d 段）" % (os.path.basename(path), len(blocks)))

    fails, warns = run_file_checks(raw, blocks, allow_single)
    for i, blk in enumerate(blocks, 1):
        desc = extract_desc(blk)
        if not desc:
            print("  ✗ [段%d] detailed_description 解析失败或为空" % i)
            fails.append("[段%d] detailed_description 缺失" % i)
            continue
        f, w = run_segment_checks(blk, desc, "[段%d]" % i)
        fails += f
        warns += w

    print("\n================ 结论 ================")
    if warns:
        print("⚠ 提示（不阻断，需人工确认）：")
        for w in warns:
            print("   · " + w)
    if fails:
        print("✗ 不合格 %d 项：" % len(fails))
        for f in fails:
            print("   - " + f)
        return 1
    print("✓ 硬项全部通过（%d 段逐段验过）" % len(blocks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
