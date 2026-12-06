# -*- coding: utf-8 -*-
"""check_guide.py —— 按 h3-prompt-guide 第 7 节「交付前自检清单」机检 H3 提示词。

用途：videos 生成区写六段式 / 自由创作线的 H3 提示词时，投段前必跑。
      动作迁移线（24 句骨架）不走本脚本，走 run_latent.py 的 gate_skeleton()。

用法：
    python docs/check_guide.py <提示词文件.md> [--allow-single]

    --allow-single  用户明确要求只出英文单框时使用（默认要求中英双框）

退出码：
    0 = 硬项全过（可能有 warn）
    1 = 有硬项不合格
    2 = 文件不存在 / 找不到 detailed_description

依据：C:\\Users\\12\\AppData\\Local\\hermes\\profiles\\comfyui\\skills\\h3-prompt-guide\\SKILL.md 第 7 节
      及其第 3.1 / 3.3 / 3.4 / 3.5 / 3.6 / 3.8 / 4.0 节。
"""
import io
import os
import re
import sys

# ---------- 规则表 ----------

PRON_EN = re.compile(r"\b(it|its|it's|they|them|their|theirs|he|him|his|she|her|hers)\b", re.I)
PRON_CN = re.compile(r"(?<!其)他|她|它")

# 正文秒数：数字形式 + 英文单词形式（v8 曾被 "at roughly a quarter second" 漏检，
# 注意修饰词可以叠用：at + roughly + a quarter + second）
# 单词形式必须带前置介词，否则 "take a second piece"（第二块）会被误抓
# 正文秒数：数字形式 + 英文单词形式
# 单词形式用「时间介词 + 其后 4 个词内出现 second/seconds」判定：
#   "at roughly a quarter second" → 命中（介词后 3 词）
#   "take a second piece"        → 不命中（无介词前置，是「第二块」）
SECONDS_ANY = re.compile(
    r"(?i)(\d+(?:\.\d+)?\s*(?:s|sec|secs|second|seconds)\b"
    r"|(?:at|about|around|roughly|approximately|nearly|almost|just|within|after|for|over|in)\s+"
    r"(?:[a-z'-]+\s+){0,4}(?:second|seconds|sec|secs)\b"
    r"|\b\d+\s*fps\b)"
)

# 运镜词表（h3-prompt-guide 3.5）
CAMERA_VERB = re.compile(
    r"(?i)\b(zoom(?:s|ing)?\s+(?:in|out)|push(?:es|ing)?\s+in|pull(?:s|ing)?\s+out|"
    r"pan(?:s|ning)?\s+(?:left|right)|truck(?:s|ing)?\s+(?:left|right)|"
    r"tilt(?:s|ing)?\s+(?:up|down)|pedestal(?:s|ing)?\s+(?:up|down)|"
    r"arc\s+shot|tracking\s+shot|static\s+shot|shake\s+(?:slightly|strongly)|"
    r"pov|roll\s+(?:clockwise|counterclockwise)|holds?\s+a\s+static)\b"
)

# 结尾动态证据（h3-prompt-guide 3.3 允许的"仍在进行中"形态）
END_MOTION = re.compile(
    r"(?i)(keep(?:s|ing)?\s+\w+ing|still\s+(?:falling|spreading|sinking|drifting|streaming|turning)|"
    r"continues?\s+to|are\s+still\s+\w+ing|is\s+still\s+\w+ing|"
    r"settles?|sinks?|drifts?|streams?|falls?)\b"
)

# 动作动词（用于动作密度）
ACTION_VERB = re.compile(
    r"(?i)\b(slam(?:s|med)?|driv(?:e|es|ing)|plung(?:e|es|ing)|stab(?:s|bed|bing)?|"
    r"burst(?:s|ing)?|rip(?:s|ped|ping)?|smash(?:es|ed|ing)?|slammed|"
    r"jolt(?:s|ed|ing)?|sag(?:s|ged|ing)?|bend(?:s|ing)?|snap(?:s|ped|ping)?|"
    r"drop(?:s|ped|ping)?|fall(?:s|ing)?|hit(?:s|ting)?|strike|struck|"
    r"fold(?:s|ed|ing)?|kick(?:s|ed|ing)?|swing(?:s|ing)?|swung|"
    r"comes? apart|come apart|breaks? apart|blows? apart|replac(?:e|ed|ing)|"
    r"spread(?:s|ing)?|sink(?:s|ing)?|clos(?:e|es|ing)|open(?:s|ed|ing)?|"
    r"rides?|carries|carried|cut(?:s|ting)?|slash(?:es|ed|ing)?|thrust(?:s)?|"
    r"ris(?:e|es|ing)|risen|rose|stand(?:s|ing)?|stood|lean(?:s|ing|ed)?|"
    r"reach(?:es|ing|ed)?|tak(?:e|es|ing)|took|taken|sit(?:s|ting)?|sat|"
    r"pull(?:s|ing|ed)?|eat(?:s|ing)?|ate|eaten|mov(?:e|es|ing)|moved|"
    r"bring(?:s|ing)?|brought|lift(?:s|ing|ed)?|turn(?:s|ing|ed)?|"
    r"rais(?:e|es|ing)|raised|walk(?:s|ing|ed)?|step(?:s|ping|ped)?|"
    r"nod(?:s|ding|ded)?|bow(?:s|ing|ed)?|look(?:s|ing|ed)?|"
    r"plac(?:e|es|ing)|placed|draw(?:s|ing)?|drew|push(?:es|ing|ed)?|"
    r"hold(?:s|ing)?|held)\b"
)

SIX_BLOCKS = ["subject_definitions", "summary", "retention_analysis",
              "detailed_description", "overall_soundscape", "non_diegetic_music"]

# ============================================================================
# 技能登记表 SKILL_REGISTRY
# ============================================================================
# 用途：把「哪些技能管哪一层、管什么、搬过来没有」固化在脚本里，
#       不再依赖 agent 记不记得 skill_view。
#
# status 取值：
#   已实现     规则已写成机检，跑一次就生效
#   本版实现   本次新增
#   待实现     规则已读明白，还没写成机检
#   待读       技能还没通读，不许编内容
#   剔除       流程类或平台不适用，不进质量检查
#
# 加技能：往下加一条；加层：改 LAYERS 再加条目。引擎不用动。
# ============================================================================

LAYERS = [
    ("format",     "L0 格式", "形式骨架：双语双框/映射声明/六段顺序/字段齐全"),
    ("space",      "L1 空间", "客观：场上几个主体、各在哪、朝哪、多大"),
    ("acting",     "L2 演出", "客观：谁做了什么（完整动作，不管拍不拍得到）"),
    ("voice",      "L3 配音", "客观：说了什么、什么语气、谁在说"),
    ("storyboard", "L4 分镜", "拍摄：从哪拍/什么景别/怎么运/轴线/切点"),
    ("visibility", "L5 可见集", "拍摄：这个机位看到哪些客观事实 → 提示词只能写这些"),
    ("writing",    "L6 写法", "表达：运镜词表/画风五层/动作密度"),
    ("syntax",     "L7 语法", "收口：禁代词/零秒数/词数/括号"),
    ("segment",    "L8 分段", "分段：段帧数网格/[Shot]段内重排/一段一文件（语义项在 rules_v2/L8_segment）"),
    ("x-misc",     "工具/剔除", "看片工具、流程类、平台不适用"),
]

SKILL_REGISTRY = [
    # ── 0 语法层 ────────────────────────────────────────────────────────
    {"layer": "format", "skill": "h3-prompt-guide", "where": "SKILL.md §7（格式部分）",
     "does": "双语双框/映射声明/六段顺序/字段齐全",
     "status": "已实现"},
    {"layer": "syntax", "skill": "h3-prompt-guide", "where": "SKILL.md §7（语法部分·收口）",
     "does": "禁代词/零秒数/词数/括号备注",
     "status": "已实现"},
    {"layer": "writing", "skill": "h3-prompt-writing", "where": "references/cinematic-shot-doctrine.md",
     "does": "速度五件套/受击链/落地顺序/参考图保真",
     "status": "已实现（check_universal.py 承载）"},
    {"layer": "writing", "skill": "h3-realtime-toon-cgi", "where": "SKILL.md",
     "does": "画风五层：real-time 3D toon 定位/明暗分组/固有色+有色暗部/结构线/统一光向",
     "status": "已实现 5 条"},

    # ── 1 演出层 ────────────────────────────────────────────────────────
    {"layer": "acting", "skill": "ksr-director-plus", "where": "references/acting_craft.md",
     "does": "五支柱/身体四参数/Business/距离/Status/Eye Life/15 坏演技症状/0-5 量表/禁抿嘴",
     "status": "已实现 3 条（禁抿嘴/打断有中断/CU 动得少），12 条待实现"},
    {"layer": "acting", "skill": "ksrsdv7", "where": "SKILL.md 演出时间轴三律",
     "does": "表情连续过渡/倾听者反应律/AU 只钉关键节点禁冻结句",
     "status": "待实现（平台无关，可直用）"},
    {"layer": "acting", "skill": "ksrsdv7", "where": "SKILL.md 2.5 五层描写法",
     "does": "情绪→物理分解（禁情绪词）/全身动力学链/环境动态/光照交互/四层画面",
     "status": "待实现（平台无关）"},
    {"layer": "acting", "skill": "cinema-director", "where": "references/20_叙事节奏引擎",
     "does": "情绪四味/反应镜要比事件镜更近更长/干扰源声音先到",
     "status": "待读"},
    {"layer": "acting", "skill": "scene-tone-calibration", "where": "SKILL.md",
     "does": "场戏情绪定调/防悲情化",
     "status": "待读"},
    {"layer": "acting", "skill": "fight-video-create", "where": "SKILL.md + flows/",
     "does": "打戏动作链/空间调度/受击反应（只出设计，不出提示词）",
     "status": "待实现（仅打戏时加载）"},

    # ── 2 配音层 ────────────────────────────────────────────────────────
    {"layer": "voice", "skill": "h3-prompt-guide", "where": "SKILL.md §3.7",
     "does": "音色 7 项：年龄/性别/是否画内/音高/音色/语速/口音",
     "status": "本版实现"},
    {"layer": "voice", "skill": "ksrsdv7", "where": "SKILL.md 台词构造律",
     "does": "只说引号内/没台词者写正嘴状态/可读文本=配音请求/生僻名注音",
     "status": "本版实现"},
    {"layer": "voice", "skill": "ksrsdv7", "where": "SKILL.md 对白三拍 + AU 分工律",
     "does": "pre-line 物理准备/during 重音落哪个词/post-line 锁凝；嘴说词眼演戏",
     "status": "本版实现"},
    {"layer": "voice", "skill": "ksrsdv7", "where": "SKILL.md 通用声音纪律",
     "does": "每句留 0.3s 气口/J-Cut/台词归属双绑定",
     "status": "本版实现"},
    {"layer": "voice", "skill": "ksr-director-plus", "where": "references/acting_craft.md §二 声音档",
     "does": "句尾走向（句尾总往下掉）/停顿是事件不是洞/真实语音有杂质",
     "status": "本版实现"},
    {"layer": "voice", "skill": "screenplay-dialogue-derivation", "where": "SKILL.md",
     "does": "台词从人物内心推导、逐行留依据",
     "status": "待读"},

    # ── 4/5 分镜与可见集 ────────────────────────────────────────────────
    {"layer": "storyboard", "skill": "ksr-director-plus", "where": "references/ksr_principles.md 原则25/35",
     "does": "俯视空间演算/相邻镜语言递进/镜内单高点/切点两型/轴线同侧",
     "status": "已实现 4 条"},
    {"layer": "storyboard", "skill": "（用户准则）", "where": "机位三数要求",
     "does": "水平方位角/俯仰角/高度/距离/焦段 五项写死",
     "status": "已实现"},
    {"layer": "storyboard", "skill": "ksr-director-plus", "where": "ksr_principles.md:148 景别档绝对禁区",
     "does": "中景禁接中景或中近景/相邻镜景别跨档或反向",
     "status": "已实现"},
    {"layer": "storyboard", "skill": "cinema-director", "where": "references/29_调度图圣经",
     "does": "俯视调度图六要素（场景框/走位/机位/灯位/轴线/标尺）",
     "status": "待读"},
    {"layer": "storyboard", "skill": "cinematic-storyboard-design", "where": "SKILL.md",
     "does": "九宫格分镜图/时间线镜头表/关键帧与分镜图分离",
     "status": "待读"},
    {"layer": "storyboard", "skill": "shot-storyboard-delivery", "where": "SKILL.md",
     "does": "十二字段/三层取证/第0关",
     "status": "待读"},

    # ── L5 可见集（拍摄层：机位裁出来的可见范围）─────────────────────────
    {"layer": "visibility", "skill": "（用户准则）", "where": "空间模型 × 机位",
     "does": "正文主体数 ≤ 分镜声明的可见主体数/镜头外的东西不许进画面",
     "status": "本版实现"},
    {"layer": "visibility", "skill": "ksr-director-plus", "where": "acting_craft.md 五·CU过载",
     "does": "景别越紧动得越少：CU/ECU 下动作动词设上限（原在演出层，按客观/拍摄拆分后挪来）",
     "status": "本版实现"},
    {"layer": "visibility", "skill": "h3-prompt-writing", "where": "references/cinematic-shot-doctrine.md",
     "does": "前景必须有层次/主体占比 40-60%/负空间 30-50%",
     "status": "待实现"},
    {"layer": "visibility", "skill": "（用户准则）", "where": "构图四件套",
     "does": "构图形式（dead centre/negative space/thirds/diagonal）",
     "status": "已实现（提示级）"},
    {"layer": "space", "skill": "（用户准则）", "where": "空间建立",
     "does": "场上几个主体/各在哪/朝哪——不先定空间就不知道镜头里该有什么",
     "status": "本版实现（最简版）"},
    {"layer": "space", "skill": "tools/framing_calc.py", "where": "几何计算",
     "does": "给定焦段/距离/主体尺寸，算这个机位装得下几个",
     "status": "工具（人工调用）"},

    # ── 5 切点层 ────────────────────────────────────────────────────────
    {"layer": "storyboard", "skill": "（用户规则）", "where": "会话 2026-12-05",
     "does": "切镜头与切断不在同一点/切点须写明落点",
     "status": "已实现"},
    {"layer": "storyboard", "skill": "ksrsdv7", "where": "SKILL.md 台词归属双绑定/J-Cut",
     "does": "段边界与镜切点对齐/声音跨切延续",
     "status": "待实现"},

    # ── x 工具与剔除 ────────────────────────────────────────────────────
    {"layer": "x-misc", "skill": "omni-video-ask", "where": "SKILL.md",
     "does": "整段视频问多模态模型（上传一次复用 oss://）",
     "status": "工具类（看片时用）"},
    {"layer": "x-misc", "skill": "h3-continuation-chain", "where": "SKILL.md",
     "does": "续接链/22 帧锚/拼接与验收",
     "status": "视拼接方式定（画布拼则剔除跑片部分）"},
    {"layer": "x-misc", "skill": "comfyui-api-graphs", "where": "SKILL.md",
     "does": "手写 ComfyUI API 图",
     "status": "剔除（流程类，现用画布手动跑）"},
    {"layer": "x-misc", "skill": "code-rendered-video-pipeline", "where": "SKILL.md",
     "does": "逐帧渲染、复刻开源管线",
     "status": "剔除（流程类）"},
    {"layer": "x-misc", "skill": "short-drama 全系（write/storyboard/image-prompts/video-prompts/edit/review/develop/assets/novel-analyze/produce）", "where": "—",
     "does": "短剧五文档体系、TTS/图片/视频生产执行",
     "status": "剔除（体系不同＋流程类）"},
    {"layer": "x-misc", "skill": "ksrsdv7 平台部分", "where": "SKILL.md 即梦四通道/2.5 字面执行/GEO 锁",
     "does": "即梦方言语法",
     "status": "剔除（Seedance 平台，H3 不适用）；其质量规则已归入 1/2 层"},
    {"layer": "x-misc", "skill": "songwriting-and-ai-music", "where": "SKILL.md",
     "does": "作词与 Suno 提示词",
     "status": "待用（当前全片 No music）"},
]


def print_skill_registry():
    """打印技能登记表：每层挂了哪些技能、搬过来没有。"""
    print("=" * 78)
    print("技能登记表（SKILL_REGISTRY）—— 加技能＝加条目，加层＝改 LAYERS")
    print("=" * 78)
    for lid, lname, ldesc in LAYERS:
        rows = [r for r in SKILL_REGISTRY if r["layer"] == lid]
        if not rows:
            continue
        print("\n【%s %s】%s" % (lid, lname, ldesc))
        for r in rows:
            print("  · %-28s %-46s %s" % (r["skill"][:28], r["where"][:46], r["status"]))
            print("      %s" % r["does"])
    done = sum(1 for r in SKILL_REGISTRY if r["status"].startswith(("已实现", "本版实现")))
    print("\n登记 %d 条：已实现 %d／待实现或待读 %d／剔除 %d"
          % (len(SKILL_REGISTRY), done,
             sum(1 for r in SKILL_REGISTRY if r["status"].startswith(("待实现", "待读", "待用"))),
             sum(1 for r in SKILL_REGISTRY if r["status"].startswith("剔除"))))
    print("=" * 78)
# guide 0.3 允许的说话人 ID：(S1) / (S2) / (S1,S2)
ALLOWED_SPEAKER = re.compile(r"^\(\s*S\d+\s*(?:,\s*S\d+\s*)*\)$")


def word_count(s):
    return len(re.findall(r"[A-Za-z][A-Za-z'-]*", s))


def split_sentences(s):
    return [x for x in re.split(r"(?<=[.!?])\s+", s) if x.strip()]


def get_prompt_block(text):
    """取最后一个 ```text ... ``` 代码块里的六段内容。"""
    blocks = re.findall(r"```text\n(.*?)\n```", text, re.S)
    for b in reversed(blocks):
        if "detailed_description:" in b:
            return b
    # 没有代码围栏时，退化为从 subject_definitions 到 non_diegetic_music
    m = re.search(r"(subject_definitions:.*?non_diegetic_music:[^\n]*)", text, re.S)
    return m.group(1) if m else ""


def get_all_blocks(text):
    """返回文件里所有含 detailed_description 的 ```text 代码块（多段文件逐段检查）。

    双语双框稿：中文块是英文块的译文镜像，只做「文件级双语」计数，不参与逐段判
    （英文正则判不了中文，会把段数翻倍、全红）。若有中文块但没英文块，才退回判中文。
    """
    blocks = [b for b in re.findall(r"```text\n(.*?)\n```", text, re.S)
              if "detailed_description:" in b]
    if not blocks:
        return blocks
    def _cn(b):
        cjk = len(re.findall(r"[\u4e00-\u9fff]", b))
        letters = len(re.findall(r"[A-Za-z]", b))
        return cjk > letters
    en = [b for b in blocks if not _cn(b)]
    return en if en else blocks


def extract_desc(blk):
    """detailed_description 正常应在同一行；退化为跨行收集到下一个字段为止。"""
    m = re.search(r"detailed_description:\s*(.+?)(?=\n(?:overall_soundscape|non_diegetic_music):|\Z)",
                  blk, re.S)
    return m.group(1).strip() if m else ""


def route_skills(raw):
    """脚本判定本稿该加载哪些技能（不靠人记、不靠人判）。"""
    t = raw
    f = {}
    f["dialogue"] = "<d>" in t
    f["audio"] = "<Audio" in t
    f["n_shots"] = len(set(re.findall(r"\[Shot \d+\]", t)))
    f["toon"] = bool(re.search(r"(?i)cel-shaded|celshading|toon-shad|real-time 3d|\banime\b|cel look", t))
    f["speed"] = bool(re.search(r"(?i)\b(slams?|rips?|darts?|whips?|drives?|pierces?|charges?|full speed|at speed)\b|全速|高速|极快|冲入", t))
    f["continuation"] = bool(re.search(r"(?i)\b(continuation|airlock)\b|承接上一段|续段", t))
    f["fight"] = bool(re.search(r"(?i)\b(sword|stab|slash|punch|kick|parry)\b|剑刺|挥剑|拔剑|刺入|斩", t))
    # 台词未用 <d> 包裹：中文引号里有字但全文没有 <d>
    f["dialogue_unmarked"] = bool(re.search(r"「[^」]{2,}」|“[^”]{2,}”", t)) and not f["dialogue"]
    # BGM 需求：全片 No music 是默认，一旦出现配乐意图就该触发 songwriting-and-ai-music
    f["bgm"] = bool(re.search(r"(?i)\b(bgm|background music|soundtrack|score|theme song)\b|"
                              r"配乐|主题曲|背景音乐", t)) and not re.search(
        r"(?i)non_diegetic_music:\s*N/A", t)
    # 拼接需求：≥2 段就要走 22 帧重叠拼接与接缝验收（h3-continuation-chain）
    f["need_join"] = f["n_shots"] >= 1 and len(re.findall(r"^subject_definitions:", t, re.M)) >= 2
    return f


def print_skill_routes(f):
    """打印技能路由表：相关技能 / 按特征加查 / 不查。

    规则已经全部机器化进各层；这张表只是「这条判据出自哪份技能、对不上时去哪一节点看」的索引。
    **不许当成开工前的必读清单**——先跑脚本、先改稿，只有判据说不清时才按这里点名去查那一节。
    """
    print("\n========== 技能索引（脚本判定；不是必读清单，规则已机器化） ==========")
    print("[常被引用的两份 · 只在对不上时查对应节]")
    print("  OK  h3-prompt-guide        规范硬条款（六段顺序/禁代词/零秒数/词数/运镜/结尾）")
    print("  OK  h3-prompt-writing      经验与失效模式（模式判定/画风层/速度/受击/落地顺序）")
    print("[按本稿特征自动加查]")
    any_extra = False
    if f["toon"]:
        print("  -> h3-realtime-toon-cgi   检出 cel-shaded/toon/real-time 3D -> 画风层 5 项")
        any_extra = True
    if f["n_shots"] >= 2:
        print("  -> ksr-director-plus      检出 %d 个 [Shot] -> 分镜层 4 项" % f["n_shots"])
        any_extra = True
    if f["dialogue"]:
        print("  -> h3-prompt-guide 3.7   检出 <d> 台词 -> 说话人ID/语言标签/口型归属人工核")
        any_extra = True
    if f.get("dialogue_unmarked"):
        print("  !! 台词未用 <d> 包裹       检出中文引号但全文无 <d> -> 台词必须写进 <d>[Chinese] ...</d>")
        any_extra = True
    if f["audio"]:
        print("  -> h3-prompt-guide 5.1   检出 <Audio N> -> 必须写「保什么」，整条复用才可 fully_copy")
        any_extra = True
    if f["speed"]:
        print("  -> h3-prompt-writing     检出高速词 -> 速度五件套（check_universal.py）")
        any_extra = True
    if f["continuation"]:
        print("  -> h3-continuation-chain 检出续段词 -> airlock 三段式/22 帧锚")
        any_extra = True
    if f["fight"]:
        print("  -> fight-video-create    检出兵器/打斗词 -> 动作因果/空间/落地顺序诊断")
        any_extra = True
    if f.get("bgm"):
        print("  -> songwriting-and-ai-music  检出配乐意图 -> 作词/曲风提示词（当前默认全片 No music）")
        any_extra = True
    if f.get("need_join"):
        print("  -> h3-continuation-chain 检出 ≥2 段 -> 拼接要留 22 帧重叠并验接缝")
        any_extra = True
    if not any_extra:
        print("  （本稿未触发任何加读条件）")
    print("[不读]")
    if not f["continuation"] and not f.get("need_join"):
        print("  x   h3-continuation-chain  未检出续段、也不是多段 -> 不查 airlock")
    if not f["fight"]:
        print("  x   fight-video-create     未检出打斗 -> 不查动作因果")
    if not f["toon"]:
        print("  x   h3-realtime-toon-cgi   未检出三渲二 -> 不查画风层")


# ---- 画风层（来源：h3-realtime-toon-cgi）----
STYLE_POS = re.compile(r"(?i)(cel-shaded|toon|celshading|real-time 3d)")
STYLE_TWO_TONE = re.compile(r"(?i)(light and shadow|shadow group|two-tone|shading group|banded shading)")
STYLE_LOCAL_COLOUR = re.compile(r"(?i)(own colou?r|local colou?r|colou?red shadow|shadow keeps|shade keeps)")
STYLE_LINE = re.compile(r"(?i)(structure line|contour line|thin line|line work|outline)")
STYLE_LIGHT = re.compile(r"(?i)(one light direction|shared light|single key light|key light|light direction)")


def run_style_checks(desc, seg_no, strict, fails, warns):
    """画风层 5 项。来源：h3-realtime-toon-cgi。"""
    head = desc.split("[Shot 1]")[0] if "[Shot 1]" in desc else desc[:400]
    hard = strict

    def item(name, ok, hint):
        print("  %s [toon-cgi] %-16s %s" % ("✓" if ok else ("✗" if hard else "!"),
                                            name, "" if ok else hint))
        if not ok:
            (fails if hard else warns).append("段%d [toon-cgi] %s %s" % (seg_no, name, hint))

    item("风格句定位", bool(STYLE_POS.search(head)),
         "开头([Shot 1]之前)缺 real-time 3D toon-shaded game render 定位句")
    item("明暗分组", bool(STYLE_TWO_TONE.search(desc)),
         "缺成组亮暗面（light and shadow groups / banded shading）")
    item("固有色+有色暗部", bool(STYLE_LOCAL_COLOUR.search(desc)),
         "缺固有色与有色暗部（own colour / coloured shadow）")
    item("结构线", bool(STYLE_LINE.search(desc)),
         "缺结构线（structure line / thin line at overlaps）")
    item("统一光向", bool(STYLE_LIGHT.search(desc)),
         "缺统一光向（角色与环境共享 one light direction）")


# ---- 分镜层（来源：ksr-director-plus）----
def run_storyboard_checks(raw, strict, fails, warns):
    """分镜层 4 项。来源：ksr-director-plus 中可机检的部分。"""
    hard = strict

    def item(name, ok, hint):
        print("  %s [ksr] %-20s %s" % ("✓" if ok else ("✗" if hard else "!"), name, "" if ok else hint))
        if not ok:
            (fails if hard else warns).append("[ksr] %s %s" % (name, hint))

    rows = re.findall(r"^\|[^|\n]*\|\s*\d+-\d+\s*\|.*$", raw, re.M)
    ok_cols = bool(rows) and all(("·" in r) or ("景别" in r) for r in rows)
    item("分镜表景别·机位·运镜", ok_cols, "缺分镜表，或表里没写 景别·机位·运镜")

    sizes = re.findall(r"\|\s*(\d+)-(\d+)\s*\|[^|]*\|\s*(ECU|MCU|CU|MLS|MS|WS|EWS)\b", raw, re.I)
    dup = []
    for i in range(1, len(sizes)):
        if sizes[i][2].upper() == sizes[i - 1][2].upper():
            dup.append("%s-%s 与 %s-%s 都是 %s" % (sizes[i - 1][0], sizes[i - 1][1],
                                                  sizes[i][0], sizes[i][1], sizes[i][2]))
    item("相邻镜景别不同", not dup, "；".join(dup) if dup else "")

    ok_axis = ("不越轴" in raw) or ("同侧" in raw) or bool(re.search(r"(?i)same side|180", raw))
    item("轴线同侧声明", ok_axis, "缺「同一侧／不越轴」声明")

    ok_layers = ("三层画面" in raw) or bool(re.search(r"(?i)foreground.*focus.*background", raw))
    item("三层画面", ok_layers, "缺三层画面（前景虚焦/焦点/背景虚焦）")


# ---- 表演层（来源：ksr-director-plus/references/acting_craft.md）----
# 只匹配技能原文有的三个中文短语（acting_craft.md:63 / ksrsdv7/SKILL.md:258）。
# 英文短语（presses/purses/bites the lips…）无技能出处，是本机自造，已删除——
# 英文稿交给 AI 判据按语义判，不拿编造的词表硬拦。
LIP_PRESS = re.compile(r"(抿嘴|双唇压成一线|嘴唇抿了一下)")
INTERRUPT = re.compile(
    r"(?i)(interrupts?|interrupted|cuts? in|breaks? in|talks? over|cuts? across)")
ACTION_BREAK = re.compile(
    r"(?i)(halts?|halted|stops? (?:half|mid)|freezes? (?:mid|half)|half way|"
    r"mid-motion|arrests?|hangs? in the air|stops dead)")
TIGHT_SIZE = re.compile(r"(?i)\b(?:ECU|CU)\b|extreme close|close[- ]up")
WIDE_SIZE = re.compile(
    r"(?i)\b(?:EWS|WS|MLS|MS|MCU)\b|medium shot|wide shot|full shot|medium close")


def run_acting_checks(desc, seg_no, strict, fails, warns):
    """表演层 3 条。来源：ksr-director-plus/references/acting_craft.md"""
    # ① 禁抿嘴（体系焊死）
    m = LIP_PRESS.search(desc)
    if m:
        print("  x [acting] 禁抿嘴              命中:%r" % m.group(0))
        fails.append("段%d [acting] 禁抿嘴【着重检查】命中技能原文「%s」——"
                     "依据 acting_craft.md:63「抿嘴——任何角色任何镜任何层面都不用」；"
                     "替代＝停拍本身/吸气/视线转移/下巴微动作。"
                     "核对：这一处是主动挤压嘴唇（表情，必须改），还是描述不说话（状态，应改写为 "
                     "the lips stay closed / the jaw still）" % (seg_no, m.group(0)))
    else:
        print("  OK [acting] 禁抿嘴")

    # ② 被打断 → 必须有动作中断句
    mi = INTERRUPT.search(desc)
    if mi:
        if ACTION_BREAK.search(desc):
            print("  OK [acting] 被打断有动作中断")
        else:
            print("  x [acting] 被打断有动作中断     缺 halts/stops half way/freezes mid")
            fails.append("段%d [acting] 被打断缺动作中断：检出「%s」但没有 halts/stops half way"
                         "——「话不停活不停=话没进心里」" % (seg_no, mi.group(0)))

    # ③ CU/ECU 动作上限已按「客观/拍摄」拆分挪到 L5 可见集层
    #    （演出层管「她做了什么」，可见集层管「这个景别看得到多少」）


# ---- 镜头层（泛用死规则，来源：KSR 148/35 ＋ user 机位三数准则）----
SIZE_ORDER = {"EWS": 1, "WS": 2, "MLS": 3, "MS": 4, "MCU": 5, "CU": 6, "ECU": 7}
SIZE_ALT = {"MLS": "MLS", "MWS": "MLS", "MS": "MS", "MCU": "MCU", "CU": "CU",
            "ECU": "ECU", "BCU": "ECU", "WS": "WS", "LS": "WS", "EWS": "EWS"}
# KSR 148 绝对禁区：中景与中近景相邻（含同档）
SIZE_BANNED = {("MS", "MS"), ("MCU", "MCU"), ("MS", "MCU"), ("MCU", "MS")}
FRAME_RE = re.compile(r"(\d{2,3})\s*帧")
HORIZ_CUE = re.compile(r"(?i)(dead cent(?:re|er)|front[- ]on|facing|face on|"
                       r"\d+\s*degrees?\s*(?:to|off|from)|square to|head[- ]on|profile)")
TILT_CUE = re.compile(r"(?i)(til(?:ted|ting)\s*(?:up|down)?\s*\d+\s*degrees?|\d+\s*degrees?\s*(?:up|down)|eye level|high angle|low angle|"
                      r"overhead|top[- ]down|bird'?s[- ]eye|worm'?s[- ]eye)")
HEIGHT_CUE = re.compile(r"(?i)(eye level|waist height|knee height|chest height|"
                        r"\d+(?:\.\d+)?\s*metres? (?:high|up|above)|ground level)")
DIST_CUE = re.compile(r"(?i)(\d+(?:\.\d+)?\s*met(?:re|er)s?\b|at \d+(?:\.\d+)?\s*m\b)")
LENS_CUE = re.compile(r"(?i)(\d{2,3}\s*mm)")
COMP_CUE = re.compile(r"(?i)(dead cent(?:re|er)|centred|centered|negative space|"
                      r"rule of thirds|thirds|diagon|symmetr|off[- ]cent(?:re|er))")
CUT_CUE = re.compile(r"(?i)(cuts? on|the cut lands on|the cut lands while|"
                     r"lands on that|lands while|when the shot cuts|cuts? on that)")
BEAT_CLOSE_CUE = re.compile(r"(?i)(this beat does one thing only|comes to a stop|"
                            r"settles|ends here|finishes)")


def run_shot_layer_checks(raw, desc_list, strict, fails, warns):
    """镜头层 5 条：景别跨档／帧数网格／切点分离／机位三数／构图。"""

    # ---- 1 景别跨档（KSR 148 绝对禁区）：只比同一段内的相邻镜 ----
    by_seg = {}
    for m in re.finditer(r"\|\s*(\d{3})\s*\|\s*(\d+)-(\d+)\s*\|\s*([A-Z]{2,3})\b", raw):
        code = SIZE_ALT.get(m.group(4).upper())
        if code:
            by_seg.setdefault(m.group(1), []).append((m.group(2) + "-" + m.group(3), code))
    all_sizes = [s for seg in by_seg.values() for s in seg]
    if len(all_sizes) >= 2:
        bad = []
        for segno, sizes in by_seg.items():
            for i in range(1, len(sizes)):
                a, b = sizes[i - 1][1], sizes[i][1]
                diff = abs(SIZE_ORDER[a] - SIZE_ORDER[b])
                if (a, b) in SIZE_BANNED:
                    bad.append("段%s 内 %s %s → %s %s：相似景别相邻＝绝对禁区（KSR 148）"
                               % (segno, sizes[i - 1][0], a, sizes[i][0], b))
                elif diff == 1:
                    warns.append("[shot] 景别仅差一档：段%s %s %s → %s %s（建议跨档或反向）"
                                 % (segno, sizes[i - 1][0], a, sizes[i][0], b))
        if bad:
            for b in bad:
                print("  x [shot] 景别跨档            %s" % b)
                fails.append("[shot] " + b)
        else:
            desc_txt = " | ".join("段%s: %s" % (k, " → ".join(s[1] for s in v))
                                  for k, v in by_seg.items())
            print("  OK [shot] 景别跨档            %s" % desc_txt)
    elif all_sizes:
        print("  OK [shot] 景别跨档            单镜 %s（无相邻可查）" % all_sizes[0][1])

    # ---- 3 帧数网格（17k+5，56-362）----
    frames = [int(x) for x in FRAME_RE.findall(raw)]
    frames = [f for f in frames if 40 <= f <= 400]
    bad_f = []
    for f in frames:
        if not (56 <= f <= 362):
            bad_f.append("%d 帧超出 56-362 合法区间" % f)
        elif (f - 5) % 17 != 0:
            bad_f.append("%d 帧不在 17k+5 网格上（最近合法值 %d / %d）"
                         % (f, 5 + 17 * round((f - 5) / 17.0),
                            5 + 17 * (int((f - 5) // 17) + 1)))
    if bad_f:
        for b in bad_f:
            print("  x [shot] 帧数网格            %s" % b)
            fails.append("[shot] 帧数网格 " + b)
    elif frames:
        print("  OK [shot] 帧数网格            %s" % ", ".join("%d帧" % f for f in frames))

    # ---- 5 机位三数 + 6 构图 ----
    for idx, desc in enumerate(desc_list, 1):
        parts = [p for p in re.split(r"(?=\[Shot \d+\])", desc) if "[Shot" in p]
        if not parts:
            parts = [desc]
        for sp in parts:
            tag = re.search(r"\[Shot (\d+)\]", sp)
            name = "段%d-Shot%s" % (idx, tag.group(1) if tag else "1")
            miss = []
            if not HORIZ_CUE.search(sp):
                miss.append("水平方位")
            if not TILT_CUE.search(sp):
                miss.append("俯仰")
            if not HEIGHT_CUE.search(sp):
                miss.append("高度")
            if not DIST_CUE.search(sp):
                miss.append("距离")
            if not LENS_CUE.search(sp):
                miss.append("焦段")
            if miss:
                print("  x [shot] 机位三数            %s 缺：%s" % (name, "、".join(miss)))
                fails.append("[shot] 机位三数 %s 缺：%s" % (name, "、".join(miss)))
            else:
                print("  OK [shot] 机位三数            %s" % name)
            if not COMP_CUE.search(sp):
                print("  ! [shot] 构图                  %s 缺构图词" % name)
                warns.append("[shot] 构图 %s 缺构图词（dead centre/negative space/thirds/diagonal）"
                             % name)


# ---- 配音层（来源：h3-prompt-guide §3.7 ＋ ksrsdv7 台词构造律/对白三拍 ＋ acting_craft 声音档）----
VOICE_AGE = re.compile(r"(?i)\b(young|middle[- ]aged|old|elderly|teen|adult|"
                       r"in (?:his|her) (?:teens|twenties|thirties|forties|fifties|sixties))\b")
VOICE_GENDER = re.compile(r"(?i)\b(male|female|man|woman|boy|girl)\b")
VOICE_INFRAME = re.compile(r"(?i)(in frame|out of frame|off[- ]screen|on[- ]screen|not in frame)")
VOICE_PITCH = re.compile(r"(?i)(pitch|mid[- ]range|low[- ]pitched|high[- ]pitched|"
                         r"lower mid|higher|pitched high|pitched low)")
VOICE_TIMBRE = re.compile(r"(?i)\b(timbre|husky|bright|warm|dry|smooth|gravel|scratchy|steady)\b")
VOICE_PACE = re.compile(r"(?i)\b(quick|slow|unhurried|rapid|steady pace|fast|measured|drawl)\b")
VOICE_ACCENT = re.compile(r"(?i)\b(accent|dialect|regional|mandarin|cantonese|standard speech)\b")
VOICE_END = re.compile(r"(?i)(falls? at the end|lifts? at the end|rises? at the end|"
                       r"sentence ends? (?:flat|up|down)|each sentence falls|trails off|"
                       r"drops at the end|flat at the end)")
VOICE_BREATH = re.compile(r"(?i)(a beat (?:after|before)|leaves? a breath|breath (?:before|after)|"
                          r"pause (?:after|before)|breath is drawn|draws a breath)")
# 只认「看得见的事实」：嘴唇闭着 / 下颌不动 / 嘴闭着。
# 否定句（does not speak / not speaking / silent while / 不说话）**不算**——模型不照做否定句。
SILENT_MOUTH = re.compile(r"(?i)(lips?[^.]{0,24}closed|jaw (?:is )?closed|jaw still|"
                          r"mouth (?:stays )?closed)")
HUMAN_SUBJECT = re.compile(r"(?i)<Subject \d+>[^.\n]{0,200}?\b(figure|woman|man|person|girl|boy|speaker)\b")
BEAT_PRE = re.compile(r"(?i)(before the (?:line|word)|draws? a breath|swallows?|inhales?|"
                      r"takes? a breath|as the first word)")
BEAT_DURING = re.compile(r"(?i)(stress(?:es)? the word|on the word|weighs? on|"
                         r"the word \w+ lands|heavy on)")
BEAT_POST = re.compile(r"(?i)(after the (?:line|word)|holds? still after|settles? after|"
                       r"sentence lands|the last word lands|breath out after)")


def run_voice_checks(blk, seg_no, strict, fails, warns):
    """配音层 6 条。只在有 <d> 台词的段跑。

    blk 传整块（含 subject_definitions），因为人形主体定义在那里；
    正文检查用 extract_desc(blk)。
    """
    desc = extract_desc(blk) if "detailed_description" in blk else blk
    if "<d>" not in desc:
        print("  OK [voice] 无声段（跳过配音层）")
        return

    def item(name, ok, hint, hard=False):
        tag = "x" if (not ok and hard) else ("OK" if ok else "!")
        print("  %s [voice] %-18s %s" % (tag, name, "" if ok else hint))
        if not ok:
            (fails if hard else warns).append("段%d [voice] %s %s" % (seg_no, name, hint))

    # ① 音色 7 项（guide §3.7）：缺项只提示，因为可分批补
    miss = []
    for label, rx in (("年龄", VOICE_AGE), ("性别", VOICE_GENDER), ("画内外", VOICE_INFRAME),
                      ("音高", VOICE_PITCH), ("音色", VOICE_TIMBRE), ("语速", VOICE_PACE),
                      ("口音", VOICE_ACCENT)):
        if not rx.search(desc):
            miss.append(label)
    item("音色7项", not miss, "缺：%s（guide §3.7）" % "、".join(miss))

    # ② 句尾走向（acting_craft 声音档）——这是抑扬顿挫的落点，硬项
    item("句尾走向", bool(VOICE_END.search(desc)),
         "未写句尾往哪走（falls at the end / lifts at the end）——不写就只有音色没有语气",
         hard=True)

    # ③ 每句留气口（ksrsdv7 通用声音纪律）
    item("气口", bool(VOICE_BREATH.search(desc)),
         "未写气口（a beat after / leaves a breath）")

    # ④ 无台词者在画内时写正嘴状态（ksrsdv7 台词构造律）
    humans = HUMAN_SUBJECT.findall(blk)
    if len(humans) >= 2:
        item("静默者正嘴", bool(SILENT_MOUTH.search(desc)),
             "画内有人不该说话，但没写「lips stay closed」——没标记的嘴会被模型说台词")
    else:
        print("  OK [voice] 静默者正嘴            （画内只有一个人形主体，不适用）")

    # ⑤ 禁可读文本（ksrsdv7：正文引号内的字会被念出来）
    stripped = re.sub(r"<d>.*?</d>", "", desc, flags=re.S)
    quotes = [q for q in re.findall(r'"([^"]{3,})"', stripped)]
    item("禁可读文本", not quotes,
         "正文引号内有内容会被当成台词念出来：%s" % "、".join(quotes[:3]))

    # ⑥ 对白三拍（ksrsdv7）：pre-line / during / post-line 至少要出现两种
    beats = []
    if BEAT_PRE.search(desc):
        beats.append("pre")
    if BEAT_DURING.search(desc):
        beats.append("during")
    if BEAT_POST.search(desc):
        beats.append("post")
    item("对白三拍", len(beats) >= 2,
         "只写了 %s——缺 pre-line（开口前准备）或 post-line（说完锁凝），语气落不下来"
         % ("、".join(beats) if beats else "零拍"))


# ---- 切点层（来源：用户规则 · 会话 2026-12-05）----
def run_cut_checks(raw, strict, fails, warns):
    """L5 切点层：切点与叙事断点分离。泛用死规则，不依赖任何平台。"""
    cut_pos = [m.start() for m in re.finditer(r"\[Shot [2-9]", raw)]
    if not cut_pos:
        print("  OK [cut] 单镜，无切点可查")
        return
    overlap = []
    for p in cut_pos:
        before = raw[max(0, p - 160):p]
        mc = BEAT_CLOSE_CUE.search(before)
        if mc:
            overlap.append("切点前 160 字符出现收束句「%s」——切点与叙事断点重合" % mc.group(0))
    if overlap:
        for o in overlap:
            print("  x [cut] 切点分离            %s" % o)
            fails.append("[cut] 切点分离 " + o)
    else:
        print("  OK [cut] 切点分离            切点前无收束句")
    if not CUT_CUE.search(raw):
        print("  ! [cut] 切点落点声明          无 cuts on / cut lands on")
        warns.append("[cut] 切点必须写明落点（cuts on / cut lands on / when the shot cuts）")


# ---- L1 空间（客观层：场上几个、在哪、朝哪）----
SPACE_DECL = re.compile(r"(?i)(subject_definitions|in frame only|is in frame|not in frame|"
                        r"at frame (?:left|right|centre|center)|frame left|frame right|"
                        r"seated|sits|standing|stands|across the table|across)")


def run_space_checks(blk, seg_no, strict, fails, warns):
    """L1 空间：先定场景摆位，才知道这镜该有什么。

    最简版判据：`subject_definitions` 里每个主体有定义 + 正文声明了谁在画框内。
    完整版要调度图（人画），这里只拦「根本没写空间」的稿。
    """
    # 只从 subject_definitions 块里数定义，正文里的 "<Subject 1> is the focus" 不算
    sd = re.search(r"subject_definitions:(.*?)(?=\n\s*(?:summary|retention_analysis|"
                   r"detailed_description|overall_soundscape):)", blk, re.S)
    scope = sd.group(1) if sd else blk
    subs = re.findall(r"<Subject (\d+)>\s+is\b[^.\n]{0,200}", scope)
    has_pos = bool(re.search(r"(?i)(in frame|not in frame|at frame|frame left|frame right)",
                             blk))
    print("  %s [space] 主体定义 %d 个" % ("OK" if subs else "x", len(subs)))
    if not subs:
        fails.append("段%d [space] 缺 subject_definitions——没有空间就不知道镜头里该有什么" % seg_no)
    print("  %s [space] 画框内外声明       %s"
          % ("OK" if has_pos else "!", "" if has_pos else "没写谁在画框内"))
    if not has_pos:
        warns.append("段%d [space] 未声明谁在画框内——模型会自己决定谁入画" % seg_no)


# ---- L5 可见集（拍摄层：机位裁出可见范围）----
def run_visibility_checks(blk, desc_list, seg_no, strict, fails, warns):
    """L5 可见集：正文只能写这个机位看得到的东西。

    两条硬规则（来源：用户「空间×机位」准则 ＋ acting_craft 五·CU过载）：
      ① 正文出现的 <Subject N> 数 ≤ 本段声明的可见主体数（多了＝镜头外的东西进画面）
      ② CU/ECU 景别下动作动词超上限＝写了这个景别看不清的动作
    """
    # ① 可见主体数
    declared = set(re.findall(r"<Subject (\d+)>", blk))
    in_frame_only = re.search(r"(?i)only\s+(?:(\w+)\s+)?(?:things|figures|subjects)", blk)
    print("  OK [visibility] 声明主体 %d 个：%s"
          % (len(declared), ",".join(sorted(declared)) if declared else "无"))

    # ② CU/ECU 动作上限（从演出层搬来）
    for sp in re.split(r"(?=\[Shot \d+\])", " ".join(desc_list)):
        if not sp.strip():
            continue
        head = sp[:220]
        if TIGHT_SIZE.search(head) and not WIDE_SIZE.search(head):
            n = len(ACTION_VERB.findall(sp))
            if n > 4:
                print("  ! [visibility] CU 动作过密        %d 个动作动词" % n)
                warns.append("段%d [visibility] CU 动作过密 %d 个——景别越紧动得越少，写了这个景别看不清的动作"
                             % (seg_no, n))


# ---- L5 补充：持物连续性 ＋ 资产–提示词匹配 ----
PROP_WORD = re.compile(r"(?i)\b(fork|chopsticks?|cup|glass|knife|spoon|bowl|plate|"
                       r"sword|blade|staff|lantern|book|letter|ring|bag|umbrella)\b")
PROP_MOVE = re.compile(r"(?i)(picks? up|sets? down|puts? down|hands? (?:it|them)? ?over|"
                       r"takes?|taken|carries|carried|holds?|holding|lifts?|drops?|"
                       r"enters? (?:from|with)|leaves? with)")


def run_asset_checks(blk, seg_no, strict, fails, warns, raw=""):
    """L5 两条：持物连续性 ＋ 资产–提示词匹配。

    依据：
      · 持物连续性 —— short-drama-storyboard/references/blocking-playbooks.md:162
        「逐句核对人物、手持物和阵营」；comic-keyframe-lexicon.md:45「只写当前帧确实
        可能失去的可见信息，例如目光、持物、特效起点」
      · 资产匹配 —— 用户边界：「提示词需要资产的内容」，所以图与主体必须对得上；
        资产怎么出不管，但拿错图去生成是提示词的错。

    判据（最简可机检版）：
      ① 正文出现持物词时，必须有一处交代它怎么来/怎么走（不能凭空出现或消失）
      ② 每个 <Picture N> 必须被某个 <Subject N> 的定义引用
    """
    desc = extract_desc(blk) if "detailed_description" in blk else blk

    # ① 持物连续性
    props = sorted(set(w.lower() for w in PROP_WORD.findall(desc)))
    if props:
        if PROP_MOVE.search(desc):
            print("  OK [visibility] 持物连续性            %s" % "、".join(props[:4]))
        else:
            print("  ! [visibility] 持物连续性            有持物 %s 但没写怎么来/怎么走"
                  % "、".join(props[:4]))
            warns.append("段%d [visibility] 持物连续性：出现 %s 但没有拿取/放下/带入带出的交代"
                         "——会凭空出现或消失" % (seg_no, "、".join(props[:4])))
    else:
        print("  OK [visibility] 持物连续性            （本段无持物）")

    # ② 资产–提示词匹配
    pics = sorted(set(re.findall(r"<Picture (\d+)>", blk)))
    if not pics:
        print("  OK [visibility] 资产匹配              （本段无图引用）")
        return
    unbound = []
    for p in pics:
        bound_in_block = re.search(r"<Subject \d+>[^\n]{0,200}<Picture %s>" % p, blk)
        # 框外映射声明也认：启明星格式把「图→主体」写在代码块外的【本段工作流用图映射声明】里
        bound_in_decl = raw and re.search(r"<Picture %s>[^\n]{0,200}<Subject \d+>"
                                          r"|<Subject \d+>[^\n]{0,200}<Picture %s>" % (p, p), raw)
        if not (bound_in_block or bound_in_decl):
            unbound.append(p)
    if unbound:
        print("  x [visibility] 资产匹配              图 %s 没挂在任何 <Subject> 定义里"
              % ",".join(unbound))
        fails.append("段%d [visibility] 资产匹配：<Picture %s> 没绑定到任何 <Subject>"
                     "——拿错图生成" % (seg_no, ",".join(unbound)))
    else:
        print("  OK [visibility] 资产匹配              图 %s 均已绑定主体" % ",".join(pics))


def run_split_checks(blk, seg_no, fails, warns):
    """拆分段机械检查 1 项：编号局部化（语义项已改由 AI 单元「分段自足性」判）。

    依据：h3-prompt-guide/SKILL.md:58「严禁使用全局编号（如 <Picture 5>、<Subject 9>）」
          ／:303「编号局部化：本段只对实际使用的素材重新编号，从 <Picture 1>、<Subject 1> 起」

    为什么只留编号：风格块三样齐全、Subject 是否真用，都是语义判断，正则做不准
    （实测给「光」打两次补丁仍漏 the light is muddy ochre / 场03 全缺环境与光）。
    那两条交给 rules_v2/L5_visibility/分段自足性.yaml。
    """
    # <Picture N> 从 1 连续、无跳号、无全局编号
    pics = sorted({int(m) for m in re.findall(r"<Picture\s+(\d+)>", blk)})
    if pics:
        expect = list(range(1, len(pics) + 1))
        ok = pics == expect
        print("  %s [split] %-14s %s" % ("✓" if ok else "✗", "Picture 编号",
                                        "" if ok else "发现 %s，应为 %s" % (pics, expect)))
        if not ok:
            fails.append("段%d [split] Picture 编号不连续/用了全局编号：%s（应从 1 起连续）"
                         % (seg_no, pics))
    subs = sorted({int(m) for m in re.findall(r"<Subject\s+(\d+)>", blk)})
    if subs:
        expect = list(range(1, len(subs) + 1))
        ok = subs == expect
        print("  %s [split] %-14s %s" % ("✓" if ok else "✗", "Subject 编号",
                                        "" if ok else "发现 %s，应为 %s" % (subs, expect)))
        if not ok:
            fails.append("段%d [split] Subject 编号不连续/用了全局编号：%s（应从 1 起连续）"
                         % (seg_no, subs))


def run_segment_checks(raw, blocks, fails, warns):
    """L8 分段层 · 机械项 3 条（语义项在 rules_v2/L8_segment/分段.yaml，交 AI 判）。

    只判分段特有的机械事实，不重查 L0/L7：
      · 六段顺序 / 双语双框 / 正文零秒数 → L0/L7 已查，这里不碰
      · Picture↔Subject 绑定 → L5 run_asset_checks 已查
    依据：
      · 段帧数落 17k+5 网格（124/192/243）—— 多段-plan-json.md:38 ＋ 用户口径
      · [Shot] 段内从 1 连续重排 —— h3-prompt-guide:58/303（编号局部化）
      · 一段一文件 —— 用户口径（每段一个文件，复制即跑）
    """
    # 1 一段一文件
    n = len(blocks)
    if n > 1:
        print("  ! [segment] 一段一文件            本文件 %d 段（分段产物应拆成一文件一段）" % n)
        warns.append("分段 [segment] 一个文件里有 %d 段——分段产物应「一段一文件」，整稿用于写作不用于投段" % n)
    else:
        print("  OK [segment] 一段一文件            %d 段" % n)

    # 2 [Shot] 段内从 1 连续重排
    for i, blk in enumerate(blocks, 1):
        shots = sorted({int(m) for m in re.findall(r"\[Shot\s+(\d+)\]", blk)})
        if not shots:
            continue
        expect = list(range(1, len(shots) + 1))
        ok = shots == expect
        print("  %s [segment] %-14s %s" % ("✓" if ok else "✗", "段%d [Shot] 重排" % i,
                                        "" if ok else "发现 %s，应为 %s（段内从 [Shot 1] 起）" % (shots, expect)))
        if not ok:
            fails.append("段%d [segment] [Shot] 未从 1 连续重排：%s（段内应从 [Shot 1] 起）" % (i, shots))

    # 3 段帧数 ∈ {124,192,243}（读段头/段表里「段 N＝X 帧」的声明）
    # 合法帧数＝17k+5 网格（与镜头层同一条规则），不再写死三档
    pairs = re.findall(r"段\s*0*(\d+)\s*[＝=｜|:：][^\n]{0,15}?(\d{2,3})\s*帧", raw)
    if not pairs:
        print("  ✗ [segment] 段帧数               没找到「段 N＝X 帧」声明")
        fails.append("分段 [segment] 帧数网格：没找到「段 N＝X 帧」的声明，帧数核不了"
                     "（帧数是唯一可对账的时长，必须写在段头或段表）")
    else:
        seen = set()
        for segno, fr in pairs:
            if (segno, fr) in seen:
                continue
            seen.add((segno, fr))
            f = int(fr)
            ok = (56 <= f <= 362) and ((f - 5) % 17 == 0)
            print("  %s [segment] 段%s 帧数=%d%s" % ("✓" if ok else "✗", segno, f,
                  "" if ok else "（应在 124/192/243）"))
            if not ok:
                fails.append("段%s [segment] 帧数 %d 不在网格（124/192/243）" % (segno, f))


def run_file_checks(raw, allow_single, fails):
    """文件级 2 项：双语双框、框外映射声明。"""
    print("[文件级]")
    cn_blocks = [b for b in re.findall(r"```text\n(.*?)\n```", raw, re.S)
                 if re.search(r"[\u4e00-\u9fff]", b) and "detailed_description" in b]
    if allow_single:
        print("  ✓ 1  双语双框           单框英文（--allow-single，用户明令）")
    else:
        ok = bool(cn_blocks)
        # 中文块只是译文、不参与投段，缺了不算硬错（只提示）
        print("  %s 1  双语双框           %s" % ("✓" if ok else "!", "" if ok else "无中文译文块（仅提示，中文不投段）"))

    outside = re.sub(r"```text\n.*?\n```", "", raw, flags=re.S)
    ok2 = ("映射声明" in outside) or ("用图映射" in outside)
    print("  %s 2  框外映射声明        %s"
          % ("✓" if ok2 else "✗", "" if ok2 else "缺【本段工作流用图映射声明】"))
    if not ok2:
        fails.append("2 框外映射声明 缺【本段工作流用图映射声明】")


def run_syntax_segment_checks(blk, seg_no, fails, warns):
    """L0 语法层，段级 7 项（3-9）：全是形式条款，不评价内容。"""
    desc = extract_desc(blk)
    if not desc:
        print("  ✗ 3  detailed_description 为空")
        fails.append("段%d 3 detailed_description 为空" % seg_no)
        return

    def item(no, name, ok, detail="", hard=True):
        print("  %s %-2s %-18s %s" % ("✓" if ok else ("✗" if hard else "!"), no, name, detail))
        if not ok:
            (fails if hard else warns).append("段%d %s %s %s" % (seg_no, no, name, detail))

    # 3 台词（无 <d> 时 N/A）
    has_d = "<d>" in blk
    item("3", "台词<d>", True, "有台词，需人工核语言标签" if has_d else "N/A 无台词", hard=False)

    # 4 括号备注——guide 0.3 允许 (S1)/(S2)/(S1,S2)
    brackets = [b for b in re.findall(r"[（(][^)）]{1,40}[)）]", desc)
                if not ALLOWED_SPEAKER.match(b)]
    item("4", "无括号备注", not brackets, "命中:%s" % brackets[:3] if brackets else "")

    # 5 non_diegetic_music
    nd = re.search(r"non_diegetic_music:\s*(.+)", blk)
    ok5 = bool(nd) and nd.group(1).strip().upper().startswith("N/A")
    item("5", "non_diegetic", ok5, "" if ok5 else "应为 N/A（未要求 BGM 时）")

    # 6 正文零秒数
    secs = [s.group(0) for s in SECONDS_ANY.finditer(desc)]
    item("6", "正文零秒数", not secs, "命中:%s" % secs[:3] if secs else "")

    # 7 禁代词
    pron = sorted(set(p.lower() for p in PRON_EN.findall(desc)))
    item("7", "全文无代词", not pron, "命中:%s" % pron if pron else "")

    # 8 篇幅（只提示、不作必改：官方建议 350–500，但实测 150 词也跑通，真判据是六维齐不是字数）
    wc = word_count(desc)
    if wc > 500:
        warns.append("段%d 篇幅 %d 词，超官方建议上限 500（仅提示；长了主要摊薄注意力/时间预算）" % (seg_no, wc))
    if wc < 350:
        warns.append("段%d 篇幅 %d 词，低于建议下限 350（官方会当压缩清单→自由发挥）" % (seg_no, wc))

    # 9 六段顺序
    order = [b for b in SIX_BLOCKS if re.search(r"^%s:" % b, blk, re.M)]
    item("9", "六段顺序", order == SIX_BLOCKS,
         "" if order == SIX_BLOCKS else "实际:%s" % "→".join(order))


def run_writing_segment_checks(blk, seg_no, strict, fails, warns):
    """L6 写法层，段级 3 项（10-12）：H3 能不能读懂、有没有可拍的动态。

    与语法层的区别：语法查「形式对不对」，写法查「这样写模型认不认」。
    运镜词表、结尾动态、动作密度都属后者——它们不影响格式合法性。
    """
    desc = extract_desc(blk)

    def item(no, name, ok, detail="", hard=False):
        print("  %s %-2s %-18s %s" % ("✓" if ok else ("✗" if hard else "!"), no, name, detail))
        if not ok:
            (fails if hard else warns).append("段%d %s %s %s" % (seg_no, no, name, detail))

    # 10 运镜词表
    cams = sorted(set(x.lower() for x in CAMERA_VERB.findall(desc)))
    item("10", "运镜用词表", bool(cams),
         "命中:%s" % cams if cams else "只写了 no pan/no dolly 这类否定清单，缺 guide 3.5 的自然句")

    # 11 结尾动态
    tail = desc[-300:]
    ok11 = bool(END_MOTION.search(tail))
    item("11", "结尾仍在进行", ok11,
         "" if ok11 else "最后 300 字符无运动证据（guide 3.3 禁静态摆拍收尾）")

    # 12 动作密度：段尾 30%
    sents = split_sentences(desc)
    if len(sents) >= 5:
        tail_sents = sents[int(len(sents) * 0.7):]
        n_act = sum(1 for s in tail_sents if ACTION_VERB.search(s))
        ratio = n_act / max(len(tail_sents), 1)
        item("12", "段尾动作密度", ratio >= 0.34,
             "段尾 %d 句里 %d 句有动作（%.0f%%）" % (len(tail_sents), n_act, ratio * 100))


def _parse_layers(argv):
    """--layers=voice,acting 或 --layers=all；不传 = 全跑（L0→L6）。

    可用层名见 LAYERS 常量：syntax／acting／voice／storyboard／shot／cut／writing
    """
    for a in argv:
        if a.startswith("--layers="):
            val = a.split("=", 1)[1].strip()
            if not val or val.lower() == "all":
                return None
            return [x.strip() for x in val.split(",") if x.strip()]
    return None


def main():
    argv = sys.argv[1:]
    args = [a for a in argv if not a.startswith("--")]
    allow_single = "--allow-single" in argv
    strict = "--strict" in argv
    no_style = "--no-style" in argv
    if "--list-skills" in argv:
        print_skill_registry()
        return 0
    if not args:
        print("用法: python check_guide.py <提示词文件.md> [--allow-single] [--strict]")
        print("      [--layers=syntax,acting,voice,storyboard,shot,cut,writing,segment|all]")
        print("      [--list-skills]")
        return 2
    path = args[0]
    if not os.path.exists(path):
        print("[check_guide] 找不到文件：%s" % path)
        return 2

    raw = io.open(path, encoding="utf-8").read()
    blocks = get_all_blocks(raw)
    if not blocks:
        print("[check_guide] 找不到任何 detailed_description 块，无法检查")
        return 2

    sel = _parse_layers(argv)

    def want(lid):
        return sel is None or lid in sel

    feats = route_skills(raw)
    fails, warns = [], []

    print("========== H3 提示词机检 ==========")
    print("文件：%s" % os.path.basename(path))
    print("段数：%d" % len(blocks))
    print("严格模式：%s" % ("开" if strict else "关"))
    print("检查层：%s" % ("全跑（L0→L6）" if sel is None else "、".join(sel)))

    if sel is None:
        print_skill_routes(feats)

    # ---- L0 格式：形式骨架 ----
    if want("format"):
        print("\n---- L0 格式 [双语双框／映射声明／六段顺序] ----")
        run_file_checks(raw, allow_single, fails)
        for i, blk in enumerate(blocks, 1):
            order = [b for b in SIX_BLOCKS if re.search(r"^%s:" % b, blk, re.M)]
            ok = order == SIX_BLOCKS
            print("  %s 段%d 六段顺序          %s"
                  % ("OK" if ok else "x", i, "" if ok else "实际:%s" % "→".join(order)))
            if not ok:
                fails.append("段%d 六段顺序 %s" % (i, "→".join(order)))

    # ---- L1 空间（客观：场上几个、在哪、朝哪）----
    if want("space"):
        print("\n---- L1 空间 [客观层] ----")
        for i, blk in enumerate(blocks, 1):
            print("  · 段 %d" % i)
            run_space_checks(blk, i, strict, fails, warns)

    # ---- L2 演出（客观：谁做了什么）----
    if want("acting"):
        print("\n---- L2 演出 [客观层·acting_craft] ----")
        for i, blk in enumerate(blocks, 1):
            print("  · 段 %d" % i)
            run_acting_checks(extract_desc(blk), i, strict, fails, warns)

    # ---- L3 配音（客观：说了什么、什么语气）----
    if want("voice"):
        print("\n---- L3 配音 [客观层·guide §3.7 ＋ ksrsdv7 ＋ 声音档] ----")
        for i, blk in enumerate(blocks, 1):
            print("  · 段 %d" % i)
            run_voice_checks(blk, i, strict, fails, warns)

    # ---- L4 分镜（拍摄：从哪拍、什么景别、怎么切）----
    if want("storyboard") or want("cut"):
        print("\n---- L4 分镜 [拍摄层·ksr 35 ＋ 机位三数 ＋ 切点] ----")
        if feats["n_shots"] >= 2:
            run_storyboard_checks(raw, strict, fails, warns)
        else:
            print("  OK [ksr] 单镜，跳过相邻镜检查")
        run_shot_layer_checks(raw, [extract_desc(b) for b in blocks], strict, fails, warns)
        run_cut_checks(raw, strict, fails, warns)

    # ---- L5 可见集（拍摄：机位裁出可见范围）----
    if want("visibility"):
        print("\n---- L5 可见集 [拍摄层·空间×机位] ----")
        for i, blk in enumerate(blocks, 1):
            print("  · 段 %d" % i)
            run_visibility_checks(blk, [extract_desc(blk)], i, strict, fails, warns)
            run_asset_checks(blk, i, strict, fails, warns, raw=raw)
            run_split_checks(blk, i, fails, warns)

    # ---- L6 写法（表达）----
    if want("writing"):
        print("\n---- L6 写法 [表达层·guide 10-12 ＋ 画风五层] ----")
        for i, blk in enumerate(blocks, 1):
            print("  · 段 %d" % i)
            run_writing_segment_checks(blk, i, strict, fails, warns)
            if not no_style:
                run_style_checks(extract_desc(blk), i, strict, fails, warns)
            else:
                print("  OK [toon-cgi] 画风检查已用 --no-style 跳过")

    # ---- L7 语法（收口）----
    if want("syntax"):
        print("\n---- L7 语法 [收口·禁代词／零秒数／词数／括号] ----")
        for i, blk in enumerate(blocks, 1):
            print("  · 段 %d" % i)
            run_syntax_segment_checks(blk, i, fails, warns)

    # ---- L8 分段（整稿→生成段：机械项；语义项走 rules_v2/L8_segment 分段.yaml）----
    if want("segment"):
        print("\n---- L8 分段 [分段层·帧数/[Shot]重排/一段一文件] ----")
        run_segment_checks(raw, blocks, fails, warns)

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
    print("✓ 硬项全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
