# -*- coding: utf-8 -*-
"""skill_intake.py —— 新技能准入判断：该不该嵌进检查工具、嵌到哪一层。

为什么要有这个：
    往工具里加规则，一直是靠人读技能、靠印象判"这属于演出还是分镜"、
    "这跟已有的重不重合"。这种判断不可复现，换一次会话结论可能不同。
    本脚本把这一步做成可复跑的判断，输出四块结论。

它做不到什么（必须说清）：
    它只做**粗筛**——按关键词、硬规则密度、词集重合算分。
    语义级的判断（这条规则到底是演出还是分镜、有没有和已有规则互斥）
    仍然要人看过原文才能定。脚本给的是"该不该花时间读它"。

用法：
    python skill_intake.py <技能目录>
    python skill_intake.py "C:/Users/12/AppData/Local/hermes/profiles/comfyui/skills/fight-video-create"
    python skill_intake.py <技能目录> --json      # 机器可读
"""
import argparse
import json
import os
import re
import sys

# 复用自己的登记表：层定义与已有条目都在 check_guide.py 里，不另造一份
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import importlib.util
    _spec = importlib.util.spec_from_file_location(
        "check_guide", os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_guide.py"))
    _cg = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_cg)
    LAYERS = _cg.LAYERS
    SKILL_REGISTRY = _cg.SKILL_REGISTRY
except Exception as e:                                    # pragma: no cover
    print("[skill_intake] 无法加载 check_guide.py 的登记表：%s" % e)
    LAYERS = [("syntax", "L0 语法", ""), ("acting", "L1 演出", ""), ("voice", "L2 配音", ""),
              ("storyboard", "L3 分镜", ""), ("shot", "L4 镜头", ""), ("cut", "L5 切点", ""),
              ("writing", "L6 写法", "")]
    SKILL_REGISTRY = []

# 各层的判别词：只放「这层专属」的词，通用词（字段/顺序/台词/停顿）一律不放——
# 它们在长文档里高频出现，会把层归属拉偏（第一版实测：fight-video-create 被误判成语法层）。
LAYER_KEYWORDS = {
    "syntax": ["双语双框", "六段", "代词", "秒数", "括号", "映射声明", "non_diegetic",
               "台词标记"],
    "acting": ["反应", "表情", "眼神", "eye life", "打断", "表演", "status", "重心",
               "呼吸", "肌肉", "身体", "演技", "情绪链", "倾听"],
    "voice": ["音色", "语气", "气口", "口型", "配音", "重音", "语速",
              "声音档", "对白三拍"],
    "storyboard": ["分镜", "调度", "轴线", "空间演算", "走位", "灯位", "俯视", "九宫格",
                   "场面", "机位图"],
    "shot": ["景别", "机位", "构图", "焦段", "角度", "前景", "负空间", "三分", "跨档"],
    "cut": ["切点", "剪辑", "转场", "硬切", "动作接力", "段边界", "J-Cut"],
    "writing": ["写法", "运镜", "画风", "质感", "提示词", "渲染", "着色", "光影",
                "速度", "受击", "落地"],
}

# 硬规则标记：技能正文里"必须/禁止"这类是可机检规则的原料
HARD_RULE = re.compile(r"(必须|禁止|不许|严禁|一律|不得|只能|绝对禁区|禁写|禁[^止]|"
                       r"\bmust\b|\bnever\b|\bdo not\b|\bforbidden\b)", re.I)
# 可能写成正则的线索：句子里带数字、带引号写法、带明确字段名
REGEX_HINT = re.compile(r"(\d+\s*(?:度|米|秒|帧|mm|°)|"
                        r"「[^」]{2,}」|`[^`]{2,}`|\"[^\"]{2,}\"|"
                        r"(?:falls?|lifts?|stops?|stays?)[^.]{0,40}end)", re.I)
# 平台方言：出现这些基本可判"这是别的平台的语法，不能整包搬"
PLATFORM_MARK = re.compile(r"(Seedance|即梦|Kling|可灵|Veo|Sora|Runway|Pika|"
                           r"四通道|【】)", re.I)

# 工具类判据：这类技能的正文在讲「什么时候干什么」（检索/拼接/看片/生产），
# 不是在讲「提示词该检查什么」。对它们套层归属没有意义——第一版实测：
# omni-video-ask 被硬套成「L5 切点」，songwriting-and-ai-music 被套成「L0 语法」。
TOOL_MARK = re.compile(r"(检索|拼接|看片|生产|提交|跑图|跑视频|授权码|资料库|"
                       r"导出|上传|工作流|BGM|配乐|剪辑成片|TTS|配音生成|"
                       r"配置|安装|调用|接口|API)", re.I)

# 工具类技能 → 触发条件（什么时候必须用它）
TOOL_TRIGGER = {
    "h3-continuation-chain": "段数 ≥2 且要拼成片时（22 帧重叠、接缝验收、换人换景）",
    "omni-video-ask": "有视频要分析（节奏/内容/字幕）或跑完片要看时",
    "songwriting-and-ai-music": "要求 BGM／配乐／主题曲时（当前默认全片 No music）",
    "comfyui-api-graphs": "要手写 API 图投递任务时",
    "short-drama-produce": "要批量生成图片/视频/配音时",
    "video-pipeline": "新开一个片子、要判形态与分工时",
}


def classify_kind(text):
    """规则类 = 提供「该检查什么」；工具类 = 提供「什么时候干什么」。"""
    hits = len(TOOL_MARK.findall(text))
    kb = max(len(text.encode("utf-8", errors="ignore")) / 1024.0, 1.0)
    density = hits / kb
    return ("工具类" if density >= 0.8 else "规则类"), hits, round(density, 2)


def read_skill_md(skill_dir):
    """读技能目录下所有 .md，返回 (合并文本, 文件数, 字节数)。"""
    texts, n, size = [], 0, 0
    for root, _, files in os.walk(skill_dir):
        for fn in files:
            if not fn.lower().endswith(".md"):
                continue
            p = os.path.join(root, fn)
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    t = f.read()
            except Exception:
                continue
            texts.append(t)
            n += 1
            size += len(t.encode("utf-8", errors="ignore"))
    return "\n".join(texts), n, size


def score_layers(text):
    """按「标题加权 + 密度」给每层打分，返回 [(层ID, 层名, 得分)] 降序。

    为什么这样算（第一版实测的教训）：
      · 绝对次数会被长文档碾压——fight-video-create 227 KB，通用词命中几百次，
        把真正的定位词压下去，误判成语法层。
      · 只看正文不看标题也不行——「## 情绪链三律」这种标题才是这一节到底在讲什么。
    所以：标题行命中 ×3、正文 ×1，再除以文档 KB 数（密度），长文不再吃香。
    """
    low = text.lower()
    kb = max(len(text.encode("utf-8", errors="ignore")) / 1024.0, 1.0)
    heads = "\n".join(l.lower() for l in text.splitlines() if l.lstrip().startswith("#"))
    rows = []
    for lid, lname, _desc in LAYERS:
        if lid == "x-misc":
            continue
        kws = LAYER_KEYWORDS.get(lid, [])
        body_hits = sum(low.count(k.lower()) for k in kws)
        head_hits = sum(heads.count(k.lower()) for k in kws)
        score = (body_hits + head_hits * 3) / kb
        rows.append((lid, lname, round(score, 2), body_hits, head_hits))
    rows.sort(key=lambda r: -r[2])
    return rows


def count_hard_rules(text):
    """硬规则句数 + 可能写成正则的条数。"""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    hard = [l for l in lines if HARD_RULE.search(l)]
    regexable = [l for l in hard if REGEX_HINT.search(l)]
    return len(hard), len(regexable)


def overlap_with_registry(text, layer_id):
    """与该层已有条目的 does 字段做词集重合，返回 [(技能名, 重合占比, 共有词)]。"""
    rows = [r for r in SKILL_REGISTRY if r["layer"] == layer_id]
    if not rows:
        return []
    low = text.lower()
    out = []
    for r in rows:
        # 已有条目"管什么"拆成区间词（用 / 分隔的中文短语）
        parts = [p.strip().lower() for p in re.split(r"[/、，,]", r["does"]) if len(p.strip()) >= 2]
        if not parts:
            continue
        hit = [p for p in parts if p in low]
        ratio = len(hit) / len(parts)
        out.append((r["skill"], ratio, hit))
    out.sort(key=lambda x: -x[1])
    return out


def verdict(top_layer, hard_n, regex_n, overlaps, platform_hits):
    """给结论：值得嵌入 / 只做人检 / 已被覆盖 / 平台不适用。"""
    if platform_hits >= 3 and regex_n < 5:
        return "平台不适用", "命中平台方言 %d 处，可机检量仅 %d 条——整包不搬，只挑平台无关的质量规则" % (platform_hits, regex_n)
    best = overlaps[0] if overlaps else None
    if best and best[1] >= 0.7 and regex_n < 8:
        return "已被覆盖", "与 %s 重合 %.0f%%，可机检 %d 条——优先复用已有规则，不重复搬" % (
            best[0], best[1] * 100, regex_n)
    if regex_n >= 8:
        return "值得嵌入", "可写成正则的硬规则约 %d 条，建议归 %s" % (regex_n, top_layer[1])
    if hard_n >= 10:
        return "只做人检", "硬规则 %d 条但可机检仅 %d 条——多数要语义判断，进人工审查清单，不进脚本" % (hard_n, regex_n)
    return "价值有限", "硬规则 %d 条、可机检 %d 条，量不足单独立层" % (hard_n, regex_n)


def main():
    ap = argparse.ArgumentParser(description="新技能准入判断")
    ap.add_argument("skill", nargs="?", help="技能名（在自己的 skills/ 下）或任意目录路径；省略则扫 skills/ 全部")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--brief", action="store_true", help="只输出结论一行")
    a = ap.parse_args()

    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")

    # 没给参数 → 扫自己 skills/ 下全部，每技能一行结论
    if not a.skill:
        if not os.path.isdir(base):
            print("[skill_intake] 没有 skills/ 目录：%s" % base)
            return 2
        print("%-34s %-10s %-8s %s" % ("技能", "类型", "可机检", "结论"))
        print("-" * 78)
        for name in sorted(os.listdir(base)):
            d = os.path.join(base, name)
            if not os.path.isdir(d):
                continue
            text, _n, _b = read_skill_md(d)
            if not text.strip():
                continue
            kind, _hits, _dens = classify_kind(text)
            _hard, regex_n = count_hard_rules(text)
            if kind == "工具类":
                print("%-34s %-10s %-8s %s" % (name[:34], "工具类", "—",
                                               TOOL_TRIGGER.get(name, "工具类：不进检查层，按任务触发")))
                continue
            layers = score_layers(text)
            ov = overlap_with_registry(text, layers[0][0])
            ph = len(PLATFORM_MARK.findall(text))
            v, _r = verdict(layers[0], _hard, regex_n, ov, ph)
            print("%-34s %-10s %-8d %s" % (name[:34], layers[0][1], regex_n, v))
        print("-" * 78)
        print("细看某个：python skill_intake.py <技能名>")
        return 0

    target = a.skill
    if not os.path.isabs(target) and not os.path.isdir(target):
        cand = os.path.join(base, target)
        if os.path.isdir(cand):
            target = cand

    if not os.path.isdir(target):
        print("[skill_intake] 不是目录：%s" % target)
        print("        （无参数运行可列出自己 skills/ 下的全部技能）")
        return 2

    text, n_files, n_bytes = read_skill_md(target)
    if not text.strip():
        print("[skill_intake] 目录下没有 .md 内容：%s" % target)
        return 2

    name = os.path.basename(os.path.normpath(target))
    layers = score_layers(text)
    top = layers[0]
    hard_n, regex_n = count_hard_rules(text)
    overlaps = overlap_with_registry(text, top[0])
    platform_hits = len(PLATFORM_MARK.findall(text))
    v, reason = verdict(top, hard_n, regex_n, overlaps, platform_hits)

    if a.json:
        print(json.dumps({
            "skill": name, "path": target, "md_files": n_files, "bytes": n_bytes,
            "layers": [{"id": l[0], "name": l[1], "hits": l[2]} for l in layers],
            "hard_rules": hard_n, "regexable": regex_n,
            "overlaps": [{"skill": o[0], "ratio": round(o[1], 3), "shared": o[2]} for o in overlaps],
            "platform_hits": platform_hits, "verdict": v, "reason": reason,
        }, ensure_ascii=False, indent=2))
        return 0

    print("=" * 74)
    print("技能准入判断：%s" % name)
    print("=" * 74)
    print("目录：%s" % target)
    print("体量：%d 个 .md，%.1f KB" % (n_files, n_bytes / 1024.0))

    print("\n[① 层归属]（标题加权×3 ÷ KB 密度）")
    for row in layers:
        lid, lname, score, body_hits, head_hits = row
        mark = "  ← 建议" if row is top else ""
        print("  %-12s %-10s 得分 %-6s（正文 %-4d 标题 %-3d）%s"
              % (lid, lname, score, body_hits, head_hits, mark))
    if top[2] == 0:
        print("  ⚠ 全部为 0——关键词表没覆盖这个题材，层归属需人工定")
    else:
        gap = top[2] - (layers[1][2] if len(layers) > 1 else 0)
        if gap < top[2] * 0.25:
            print("  ⚠ 前两名差距小（%.2f vs %.2f）——层归属不明确，需人工定" % (top[2], layers[1][2]))

    print("\n[② 可机检量]")
    print("  硬规则句        %d 条（必须/禁止/不许/一律/不得/只能）" % hard_n)
    print("  可写成正则      %d 条（带数字/引号/固定写法）" % regex_n)
    if regex_n:
        print("  判据：≥8 条才值得单独进脚本；<5 条只进人工清单")

    print("\n[③ 与已有规则的重合]（层：%s）" % top[1])
    if overlaps:
        for sk, ratio, hit in overlaps:
            flag = "重合高" if ratio >= 0.7 else ("部分重合" if ratio >= 0.35 else "基本不重合")
            print("  %-28s %.0f%%  %s" % (sk[:28], ratio * 100, flag))
            if hit:
                print("      共有：%s" % "、".join(hit[:6]))
    else:
        print("  该层暂无已登记条目，无重合可比")

    if platform_hits:
        print("\n[平台方言] 命中 %d 处（Seedance/即梦/四通道等）→ 平台语法不搬，只挑平台无关的质量规则"
              % platform_hits)

    print("\n[④ 结论] %s" % v)
    print("  理由：%s" % reason)
    print("\n提醒：本脚本只做粗筛。语义级判断（这条规则到底属哪层、会不会和已有规则互斥）")
    print("      仍要读原文才能定；它回答的是「值不值得花时间读它」。")
    print("=" * 74)
    return 0


if __name__ == "__main__":
    sys.exit(main())
