# -*- coding: utf-8 -*-
"""check_zero.py —— 零成本硬闸（纯正则/算术，无 AI）。

设计原则：每条规则必须能抓到「造出来的违规样本」，抓不到就是没装上。
用法：python check_zero.py <稿.md>   → 退出码 0 全过 / 1 有硬错 / 2 文件问题
"""
import io
import re
import sys

TEXT_BLOCK = re.compile(r"```text\n(.*?)```", re.S)

# (id, 说明, 判定函数(blocks)->[问题], 出处)
RULES = []
_FILE_TEXT = ""  # 整份文件原文（段长等元信息常在 text 块外）


def rule(rid, desc, src):
    def deco(fn):
        RULES.append((rid, desc, fn, src))
        return fn
    return deco


def _blocks(raw):
    return TEXT_BLOCK.findall(raw)


@rule("Z01", "两框 <d> 台词必须逐字相同", "h3-prompt-guide:34")
def _z01(blocks):
    bad = []
    if len(blocks) < 2:
        return bad
    d0 = re.findall(r"<d>(.*?)</d>", blocks[0], re.S)
    d1 = re.findall(r"<d>(.*?)</d>", blocks[1], re.S)
    if len(d0) != len(d1):
        bad.append("两框 <d> 数量不同（%d vs %d）" % (len(d0), len(d1)))
    for i, (a, b) in enumerate(zip(d0, d1), 1):
        if a.strip() != b.strip():
            bad.append("第 %d 句台词两框不一致：「%s」vs「%s」" % (i, a.strip()[:20], b.strip()[:20]))
    return bad


@rule("Z02", "非配乐稿 non_diegetic_music 必须 N/A", "h3-prompt-guide:60")
def _z02(blocks):
    bad = []
    for b in blocks:
        m = re.search(r"(?im)^non_diegetic_music:\s*(.+)$", b)
        if not m:
            bad.append("缺 non_diegetic_music 字段")
        elif m.group(1).strip().upper() not in ("N/A", "NA", "NONE"):
            bad.append("non_diegetic_music 写了「%s」，非配乐稿必须是 N/A" % m.group(1).strip()[:30])
    return bad


@rule("Z03", "正文禁夹带文件路径/版本号/hash", "writing/提示词交付前自检:49")
def _z03(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(\.md\b|\.png\b|\.jpg\b|\.mp4\b|\.\./|sha256[:=]|\bhash\b|_v\d+\.)", b):
            bad.append("正文出现内部引用「%s」" % m.group(0))
            break
    return bad


@rule("Z04", "机位数值禁英文数词", "h3-prompt-writing:898")
def _z04(blocks):
    bad = []
    words = r"(ninety|eighty|seventy|sixty|forty|thirty|twenty|fifteen|forty-five|degrees?)"
    for b in blocks:
        for m in re.finditer(r"(?i)\b(one|two|three|four|five|six|seven|eight|nine|ten|"
                            r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)\b[ -]?(degrees?|metres?|meters?)\b", b):
            bad.append("机位数值用英文数词：「%s」" % m.group(0))
            break
    return bad


@rule("Z05", "summary 前缀必须取自固定任务类型词表", "h3-prompt-guide:263")
def _z05(blocks):
    ok = {"keyframe completion", "reference generation", "video editing",
          "video continuation", "audio reuse", "audio reference"}
    bad = []
    for b in blocks:
        m = re.search(r"(?im)^summary:\s*\[([^\]]+)\]", b)
        if not m:
            bad.append("summary 缺 [任务类型] 前缀")
            continue
        tags = [t.strip().lower() for t in m.group(1).split("+")]
        for t in tags:
            if t not in ok:
                bad.append("summary 前缀「%s」不在词表内" % t)
    return bad


@rule("Z06", "retention 保真标记必须取自固定词表", "h3-prompt-guide:275")
def _z06(blocks):
    ok = {"fully_preserved", "partially_preserved", "attribute_transfer", "weak_reference",
          "fully_copy", "partially_copy", "reference"}
    bad = []
    for b in blocks:
        sec = re.search(r"(?ms)^retention_analysis:(.*?)(?=^\w+:|\Z)", b)
        if not sec:
            bad.append("缺 retention_analysis 段")
            continue
        for m in re.finditer(r"(?i)\b(fully_preserved|partially_preserved|attribute_transfer|weak_reference|"
                             r"fully_copy|partially_copy|reference|preserved|copy)\b", sec.group(1)):
            if m.group(0).lower() not in ok:
                bad.append("retention 标记「%s」不在词表内" % m.group(0))
    return bad


@rule("W07", "正文防御词（warn：H3 无 NEGATIVE 字段，not/no 属正常写法，只报 never/avoid）", "ksrsdv7:93（Seedance 口径，H3 降级）")
def _z07(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)\b(never|avoid)\b", b):
            bad.append("正文出现防御词「%s」（H3 可改写成正面陈述）" % m.group(0))
            break
    return bad


@rule("Z08", "年龄词禁令（boy/girl/child/teen/kid）", "ksrsdv7:99")
def _z08(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)\b(boy|girl|child|children|teen|teenager|kid)\b", b):
            bad.append("出现年龄词「%s」（会触发平台收紧）" % m.group(0))
            break
    return bad


@rule("Z09", "禁比喻（like a / as if / 仿佛）", "ksrsdv7:151")
def _z09(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)\b(as if|like a |like an |as though)\b", b):
            bad.append("出现比喻「%s」" % m.group(0))
            break
    return bad


@rule("Z10", "禁眼色描写（pupil/iris colour）", "ksrsdv7:153")
def _z10(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)\b(pupils?|iris(es)?)\b[^.]{0,30}\b(colou?r|red|blue|green|violet|gold)\b", b):
            bad.append("出现眼色描写「%s」" % m.group(0)[:30])
            break
    return bad


@rule("Z11", "正文禁祈使/引导句开头（Keep/Preserve/Do not/Only）", "h3-continuation-chain:724")
def _z11(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?m)(?:^|[.!?]\s+)(Keep|Preserve|Do not|Don't|Only)\b", b):
            bad.append("出现祈使句「%s…」" % m.group(1))
            break
    return bad


@rule("Z12", "禁闭环词（loop/begins again/back to the start）", "h3-continuation-chain:1016")
def _z12(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)\b(loop|loops|begins again|back to the start|returns to the start)\b", b):
            bad.append("出现闭环词「%s」" % m.group(0))
            break
    return bad


@rule("Z13", "固定与移动指令不得同段生效", "short-drama-video-prompts/camera-audio-continuity:66")
def _z13(blocks):
    bad = []
    for b in blocks:
        locked = re.search(r"(?i)\b(locked[- ]off|static shot|the camera holds still|camera is fixed)\b", b)
        moving = re.search(r"(?i)\b(pan(s|ning)?|dolly|tracking|truck|crane|handheld)\b", b)
        if locked and moving:
            bad.append("同时写了固定（%s）与运动（%s）" % (locked.group(0), moving.group(0)))
    return bad


@rule("Z14", "机位/角度否定句硬拦（不是N度 / not N degrees / right-front）", "h3-prompt-writing:941")
def _z14(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)(not\s+\d+\s*degrees|不是\s*\d+\s*度|not locked off)", b):
            bad.append("出现机位否定/模糊表述「%s」" % m.group(0))
            break
    return bad


@rule("Z15", "正文禁 toward the lens / 朝镜头", "shot-storyboard-delivery:259")
def _z15(blocks):
    bad = []
    for b in blocks:
        for m in re.finditer(r"(?i)(toward[s]? the lens|to the camera|at the camera|朝镜头)", b):
            bad.append("出现「%s」（会锁回正面）" % m.group(0))
            break
    return bad


@rule("Z16", "多镜段必须写「本段有 N 个镜头」＋「换机位换景别换方向」", "h3-prompt-writing:690")
def _z16(blocks):
    bad = []
    for b in blocks:
        n = len(re.findall(r"\[Shot \d+\]", b))
        if n < 2:
            continue
        if not re.search(r"(?i)(this segment has \w+ shots|two shots|本段有.{0,4}个镜头)", b):
            bad.append("段内有 %d 个 [Shot] 但没写「本段有 N 个镜头」" % n)
        if not re.search(r"(?i)(different camera position|different shot size|换机位|换景别)", b):
            bad.append("段内多镜但没写「换机位/换景别/换方向」")
    return bad


@rule("Z17", "台词容量：字数/4.1 不得超过段秒数", "short-drama-video-prompts/performance-action-timing:161")
def _z17(blocks):
    bad = []
    for b in blocks:
        has_line = bool(re.search(r"<d>", b))
        frames = re.search(r"段\s*\d*\s*[＝=]\s*(\d+)\s*帧", b) or \
                 re.search(r"段\s*\d*\s*[＝=]\s*(\d+)\s*帧", _FILE_TEXT) or \
                 re.search(r"(\d+)\s*帧", _FILE_TEXT)
        if not frames:
            if has_line:
                bad.append("无法核算：稿里没写段长（帧数），台词容量判不了——段长是模板必填项")
            continue
        secs = int(frames.group(1)) / 24.0
        for m in re.finditer(r"<d>(.*?)</d>", b, re.S):
            zh = len(re.findall(r"[\u4e00-\u9fff]", m.group(1)))
            need = zh / 4.1
            if need > secs:
                bad.append("台词 %d 字需 %.1fs，段长只有 %.2fs（差 %.1fs）" % (zh, need, secs, need - secs))
    return bad


@rule("Z18", "画外音必须写画内那张嘴保持闭合", "h3-prompt-guide:200")
def _z18(blocks):
    bad = []
    for b in blocks:
        if not re.search(r"(?i)(off[- ]screen|out of frame).{0,60}<d>|<d>.{0,60}(off[- ]screen|out of frame)", b, re.S):
            continue
        if not re.search(r"(?i)(lips? of <Subject \d+>[^.]{0,80}closed|mouth[^.]{0,40}closed|jaw still)", b):
            bad.append("有画外音，但没写画内那人嘴唇闭合（否定句不算）")
    return bad


def _set_file_text(t):
    global _FILE_TEXT
    _FILE_TEXT = t


def main(path):
    raw = io.open(path, encoding="utf-8").read()
    _set_file_text(io.open(path, encoding="utf-8").read())
    blocks = _blocks(raw)
    if not blocks:
        print("找不到 ```text 块：%s" % path)
        return 2
    fails = []
    warns = []
    for rid, desc, fn, src in RULES:
        try:
            probs = fn(blocks) or []
        except Exception as e:
            probs = ["规则异常：%s" % e]
        if probs:
            for p in probs:
                (warns if rid.startswith("W") else fails).append((rid, desc, p, src))
    print("========== $0 硬闸（%d 条规则，无 AI）==========" % len(RULES))
    for rid, desc, p, src in fails:
        print("  ✗ %-4s %-26s %s   ← %s" % (rid, desc, p, src))
    for rid, desc, p, src in warns:
        print("  ! %-4s %-26s %s   ← %s（不阻断）" % (rid, desc, p, src))
    if not fails:
        print("  ✓ 全部通过")
    print("\n结论：硬错 %d 处 ｜ 提示 %d 处" % (len(fails), len(warns)))
    return 1 if fails else 0



@rule("Z19", "正文禁代词（归属 L6 写法，执行前置到 L0）",
      "h3-prompt-writing/scripts/check_guide.py:22")
def z19_pronoun(blocks):
    """代词指代不清会让模型把动作派错人。词表照抄技能脚本 check_guide.py:22。"""
    PRON = re.compile(r"\b(it|its|it's|they|them|their|theirs|he|him|his|she|her|hers)\b", re.I)
    bad = []
    for b in blocks:
        hits = sorted(set(m.lower() for m in PRON.findall(b)))
        if hits:
            bad.append("代词命中：%s（换成 <Subject N> 或具体名词）" % ", ".join(hits))
            break
    return bad



@rule("Z20", "台词跨切必须两侧都有 <scenetrans>", "h3-prompt-guide:206")
def z20_scenetrans(blocks):
    bad = []
    for b in blocks:
        # 只数真正的镜次抬头（后面紧跟机位/硬切描述），正文里提到的 [Shot N] 不算切口
        cuts = 0
        for m in re.finditer(r"\[Shot\s+([2-9]|\d{2,})\]", b):
            tail = b[m.end():m.end() + 140]
            if re.search(r"(?i)(the camera|a hard cut|camera holds|camera stays)", tail):
                cuts += 1
        n_tag = len(re.findall(r"<scenetrans>", b))
        # 规则管的是「台词跨切」（h3-prompt-guide:197）：段内没有 <d> 台词时不存在跨切续接，
        # 切多少刀都不该要求 <scenetrans>。
        if cuts and not re.search(r"<d>", b):
            continue
        if cuts and n_tag < 2:
            bad.append("段内有 %d 个切口，但 <scenetrans> 只有 %d 个（切口两侧都要有）" % (cuts, n_tag))
    return bad


@rule("Z21", "一句台词只能一个 <d> 块", "ownership-and-dialogue.md:23")
def z21_one_d_block(blocks):
    bad = []
    for b in blocks:
        ds = [m.span() for m in re.finditer(r"<d>.*?</d>", b, re.S)]
        for (_, e1), (s2, _) in zip(ds, ds[1:]):
            between = b[e1:s2]
            if not re.search(r"\(S\d(?:,\s*S\d)*\)|\bspeaks\b|\bsays\b", between, re.I):
                bad.append("相邻两个 <d> 之间没有换说话人（中间 %d 字符）→ 像一句台词被拆成两块" % len(between))
                break
    return bad


@rule("Z22", "两个声音字段必须都在（overall_soundscape / non_diegetic_music）", "h3-prompt-guide:207")
def z22_sound_fields(blocks):
    bad = []
    for b in blocks:
        miss = [f for f in ("overall_soundscape:", "non_diegetic_music:") if f not in b]
        if miss:
            bad.append("缺字段：%s" % "、".join(miss))
    return bad



@rule("Z23", "帧数必须落在 17k+5 网格（124/192/243…）", "h3-prompt-guide:帧数网格")
def z23_frame_grid(blocks):
    """H3 可生成帧数 = 17k+5。算得出、结论唯一，属真机械项。"""
    bad = []
    src = " ".join(blocks) + " " + _FILE_TEXT
    for m in re.finditer(r"段\s*\d*\s*[＝=]\s*(\d+)\s*帧|(\d{3,4})\s*帧", src):
        n = int(m.group(1) or m.group(2))
        if n < 100:
            continue
        if (n - 5) % 17 != 0:
            near = [x for x in range(n - 20, n + 21) if x >= 100 and (x - 5) % 17 == 0]
            bad.append("帧数 %d 不在 17k+5 网格上，最近可用：%s" % (n, "、".join(map(str, near))))
            break
    return bad



@rule("Z24", "每个 [Shot] 机位五数齐备（方位角/俯仰/高度/距离/焦段）", "h3-prompt-writing:941")
def z24_camera_five(blocks):
    """复用 geo_check 的解析，避免两套正则分叉。判的是「写没写」，不是「写得对不对」——
    对不对由 geo_check 用光学公式实算。"""
    import importlib
    try:
        g = importlib.import_module("geo_check")
    except Exception as e:
        return ["无法核算：geo_check 导入失败（%s）" % e]
    bad = []
    for b in blocks:
        ss = g.shots(b)
        if not ss:
            continue
        for no, blk in ss:
            p = g.parse(blk)
            miss = []
            if "azi" not in p:
                miss.append("水平方位角")
            if "tilt" not in p:
                miss.append("俯仰角/eye level")
            if "h" not in p:
                miss.append("机位高度")
            if "d" not in p:
                miss.append("距离")
            if "f" not in p:
                miss.append("焦段 mm")
            if miss:
                bad.append("[Shot %s] 缺：%s" % (no, "、".join(miss)))
    return bad



@rule("W25", "禁抿嘴预筛（中文词表，只作提示；真假由 AI 判据 act_no_lip_press 定）", "ksr acting_craft 禁抿嘴")
def w25_lip_press(blocks):
    """词表来自技能原文：抿嘴|双唇压成一线|嘴唇抿了一下。
    **lips stay closed / mouth closed / jaw still 是状态句，必须放行**——那是画外音闭嘴规则要求的写法。"""
    bad = []
    for b in blocks:
        low = b.lower()
        for kw in ("抿嘴", "双唇压成一线", "嘴唇抿了一下"):
            if kw in b:
                bad.append("出现「%s」——禁止主动挤压，改成停拍/吸气/视线转移/下巴微动作" % kw)
                break
        else:
            if re.search(r"(?i)\b(purses? the lips|presses? the lips|tightens? the lips)\b", low):
                bad.append("出现 purses/presses the lips（主动挤压），改成状态句或停拍")
    return bad


@rule("Z27", "段资产一致：用到必须声明；Audio 必须绑到说话人；Picture 绑的主体必须在场", "h3-prompt-guide:260")
def z27_asset_set(blocks):
    """三个方向都是机械可判的：
    ① 正文用了 <Picture N>/<Audio N> 却没声明 → 生成器拿不到图；
    ② 声明了 <Audio N> 但没写它绑哪个说话人 → 声线会串（实测就是这个坑）；
    ③ 声明了某主体的 <Picture N>，正文里这个主体完全不出现 → 段资产与实际不符。
    「声明了 Audio 但正文没再提」不算错——声明本身就是绑定。"""
    bad = []
    for b in blocks:
        m = re.search(r"subject_definitions:(.*?)(?=\nsummary:|\nretention_analysis:|\ndetailed_description:)", b, re.S)
        if not m:
            continue
        decl = m.group(1)
        body = b.replace(decl, "", 1)
        used_pic = set(re.findall(r"<Picture\s*(\d+)>", body))
        used_aud = set(re.findall(r"<Audio\s*(\d+)>", body))
        decl_pic = set(re.findall(r"<Picture\s*(\d+)>", decl))
        decl_aud = set(re.findall(r"<Audio\s*(\d+)>", decl))
        for n in sorted(used_pic - decl_pic):
            bad.append("正文用了 <Picture %s> 但没声明" % n)
        for n in sorted(used_aud - decl_aud):
            bad.append("正文用了 <Audio %s> 但没声明绑定" % n)
        # ② 每个 Audio 声明行必须带 reference for <Subject N>
        for line in decl.splitlines():
            for n in re.findall(r"<Audio\s*(\d+)>", line):
                if not re.search(r"(?i)(voice[- ]timbre reference|reference)\s*(for|of)\s*<Subject\s*\d+>", line):
                    bad.append("<Audio %s> 没绑到具体说话人（要写 `<Audio %s> is the voice-timbre reference for <Subject N>`）" % (n, n))
        # ③ Picture 绑的主体必须在正文出现
        for line in decl.splitlines():
            mm = re.search(r"<Subject\s*(\d+)>[^\n]*<Picture\s*(\d+)>", line) or \
                 re.search(r"<Picture\s*(\d+)>[^\n]*<Subject\s*(\d+)>", line)
            if not mm:
                continue
            subj = mm.group(1) if "<Subject" in line.split("<Picture")[0] else mm.group(2)
            if "<Subject %s>" % subj not in body:
                bad.append("<Picture %s> 声明给 <Subject %s>，但正文里该主体没出现" % (mm.group(2) if subj == mm.group(1) else mm.group(1), subj))
    return bad





if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
