# -*- coding: utf-8 -*-
"""提示词硬约束机检器（模板）——投段跑片之前跑一次，退出码 0 才准投。

为什么要它：规则写进文档、正文也写了，同类错照样复发
（多台动作同步、车队排成横队、某主体在段内消失又凭空出现）。
根因不是漏写，是没有任何东西在投段前检查；同一条约束散在三段里，人工通读必漏一段。

用法：
    python check_prompt_constraints.py 提示词/第01幕/场01_xxx.md [更多文件…]
    python check_prompt_constraints.py            # 不传参则递归扫本目录下的 md

改项目时只动 CONFIG 与 SHOT_SUBJECTS：段号、行名、关键词、每拍该有谁。
英文关键词一律带 (?i)——'Only these two' 与 'only these two' 差一个首字母就漏检。

边界：只用与用词无关的机械项（表行齐不齐、每拍有无角度数值、主体点名、切回锚点、旁白）。
不要加「禁词表」——同一个词在不同镜头可以一错一对（「四辆」在侧拍段是错的、在正后方那拍是对的），
按踩过的坑硬编码词表会误杀正确内容；「画框里该出现什么」是判断，靠写前反问，不进脚本。
"""
import io
import os
import re
import sys

# ---------------------------------------------------------------- CONFIG
# 下面是某一版的实例配置，不用能直接跑。口径一变就要同步改：
# 否则会出现「正文按新口径写了、机检却要求旧词」的假报错（例：机位已经改成
# 「朝画右」＋「夹角 70/80 度」，机检还卡着「画左向画右」「单列纵队」这类旧词）。
DEFAULT_ROWS = ["数量", "位置", "方向", "运动", "步态", "落地"]

CONFIG = {
    "001": {
        "rows": DEFAULT_ROWS,
        "must": {
            "方向·中": "画左向画右",
            "方向·英": "(?i)frame left toward frame right",
            "跟移·中": "不是固定机位",
            "跟移·英": "(?i)locked-off",
            "不同步·中": "各不相同",
            "不同步·英": "(?i)out of step|never synchroni",
            "纵队·中": "单列纵队",
            "纵队·英": "(?i)single[- ]file",
            "纵深·中": "纵深线",
            "纵深·英": "(?i)nose to tail",
            "四角·中": "四角",
            "四角·英": "(?i)four corners",
        },
    },
    "002": {
        "rows": DEFAULT_ROWS,
        "must": {
            "方向·中": "画左向画右",
            "方向·英": "(?i)frame left toward frame right",
            "跟移·中": "不是固定机位",
            "跟移·英": "(?i)locked-off",
            "不同步·中": "各不相同",
            "不同步·英": "(?i)out of step|never synchroni",
            "纵队·中": "单列纵队",
            "纵队·英": "(?i)single[- ]file",
            "纵深·中": "纵深线",
            "纵深·英": "(?i)nose to tail",
            "四角·中": "四角",
            "四角·英": "(?i)four corners",
        },
    },
    "003": {
        "rows": ["数量", "位置", "方向", "运动", "步态", "转场"],
        "must": {
            "数量·中": "两台",
            "数量·英": "(?i)only these two",
            "点火·中": "推进器点火",
            "点火·英": "(?i)thrusters on their backs ignite",
            "转场·中": "沙带从画面左侧压进来",
            "转场·英": "(?i)pushes in from the left edge",
            "遮满·中": "遮满",
            "遮满·英": "(?i)filled with muddy ochre",
        },
    },
}

# 每一拍（[Shot N]）必须在场的 <Subject N>。
# 漏点名 = 该主体在这一拍被模型删掉，下一拍又凭空出现。
# 只列「这一拍真的在画面里」的；巨物被队首挡住的那一拍就别列。
SHOT_SUBJECTS = {
    "001": {"[Shot 1]": [], "[Shot 2]": ["<Subject 1>", "<Subject 3>"]},
    "002": {"[Shot 1]": ["<Subject 1>", "<Subject 3>"],
            "[Shot 2]": ["<Subject 1>", "<Subject 3>", "<Subject 4>"],
            "[Shot 3]": ["<Subject 1>", "<Subject 3>"]},
    "003": {"[Shot 1]": ["<Subject 1>"], "[Shot 2]": ["<Subject 1>", "<Subject 3>"]},
}

TABLE_MARK = "六项硬约束"
VOICEOVER_BAN = True   # 旁白不许进提示词正文（应在旁白表里，后期贴）

# ------------------------------------------------------------------ logic


def split_sections(text):
    """按 '## ' 二级标题切段，返回 [(标题, 正文)]。"""
    out, title, buf = [], None, []
    for line in text.split("\n"):
        if line.startswith("## "):
            if title is not None:
                out.append((title, "\n".join(buf)))
            title, buf = line[3:].strip(), []
        elif title is not None:
            buf.append(line)
    if title is not None:
        out.append((title, "\n".join(buf)))
    return out


def shot_slices(desc):
    """把 detailed_description 按 [Shot N] 切成 {标签: 该拍文本}。

    两个必须踩住的坑：
    1) 只认「句首」标记。正文里会引用「切回本段 [Shot 1] 的同一个机位」，
       那个 [Shot 1] 不是切拍点；按它切会把后一拍的内容错配到前一拍。
       判据：标记前的最后一个非空字符是 。 . 或换行，才算切拍点。
    2) 只喂 detailed_description 行。retention_analysis 里也写着
       「<Subject 1> (appears in [Shot 1], [Shot 3])」，混进来切片立刻错位。
    """
    marks = []
    for m in re.finditer(r"\[Shot \d+\]", desc):
        i = m.start()
        prev = desc[:i].rstrip()
        if not prev or prev[-1] in "。.\n":
            marks.append((i, m.group(0)))
    out = {}
    for k, (pos, tag) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else len(desc)
        out[tag] = out.get(tag, "") + desc[pos:end]
    return out


def check_file(path):
    text = io.open(path, encoding="utf-8").read()
    sections = split_sections(text)
    fails = []

    for seg_id, rule in CONFIG.items():
        seg = next((s for s in sections if ("段 " + seg_id) in s[0]), None)
        if seg is None:
            continue
        title, body = seg
        print("\n—— 段 %s（%s）" % (seg_id, title[:34]))

        if TABLE_MARK not in body:
            fails.append("段 %s：没有【六项硬约束】表" % seg_id)
        for row in rule["rows"]:
            ok = bool(re.search(r"^\|\s*\**%s\**\s*\|" % re.escape(row), body, re.M))
            print("   %s 约束表·%s" % ("OK " if ok else "MISS", row))
            if not ok:
                fails.append("段 %s：约束表缺「%s」行" % (seg_id, row))

        for label, pat in rule["must"].items():
            ok = bool(re.search(pat, body))
            print("   %s 正文·%s" % ("OK " if ok else "MISS", label))
            if not ok:
                fails.append("段 %s：正文缺「%s」" % (seg_id, label))

        desc = "\n".join(l for l in body.split("\n") if l.startswith("detailed_description:"))
        slices = shot_slices(desc)

        # 逐拍点名主体
        for tag, need in SHOT_SUBJECTS.get(seg_id, {}).items():
            seg_text = slices.get(tag, "")
            if not seg_text:
                fails.append("段 %s：找不到 %s" % (seg_id, tag))
                print("   MISS %s 不存在" % tag)
                continue
            missing = [s for s in need if s not in seg_text]
            print("   %s %s 点名主体%s" % ("OK " if not missing else "MISS", tag,
                                          "" if not missing else "（缺 %s）" % "、".join(missing)))
            if missing:
                fails.append("段 %s %s：漏点名 %s（会消失或凭空出现）"
                             % (seg_id, tag, "、".join(missing)))

        # 每拍必须有角度数值（水平方位角／俯仰角，中英各一）
        # 缺一个轴，那个轴就归模型自由发挥；「一点点」「略」「稍」不算约束。
        for tag, seg_text in slices.items():
            has_num = ("度" in seg_text) or re.search(r"\bdegrees?\b", seg_text, re.I)
            print("   %s %s 角度数值" % ("OK " if has_num else "MISS", tag))
            if not has_num:
                fails.append("段 %s %s：没给角度数值——「一点点」「略」不构成约束" % (seg_id, tag))

        # 切回旧机位必须有锚点
        for tag, seg_text in slices.items():
            if ("切回" in seg_text) or re.search(r"cut back", seg_text, re.I):
                has_anchor = ("本段 [Shot" in seg_text) or ("this segment's [Shot" in seg_text)
                has_height = ("高度" in seg_text) or re.search(r"height", seg_text, re.I)
                ok = has_anchor and has_height
                print("   %s %s 切回锚点" % ("OK " if ok else "MISS", tag))
                if not ok:
                    fails.append("段 %s %s：写了切回旧机位，但缺「本段 [Shot N] 同一机位」＋高度"
                                 % (seg_id, tag))

        if VOICEOVER_BAN:
            for m in re.finditer(r"[^\n]{0,40}旁白[^\n]{0,40}", body):
                if "<d>" in m.group(0):
                    fails.append("段 %s：正文带了旁白台词，应移入旁白表（后期贴）" % seg_id)
                    break

    return fails


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    if len(argv) > 1:
        files = argv[1:]
    else:
        files = []
        for d, _, fs in os.walk(here):
            files += [os.path.join(d, f) for f in fs if f.endswith(".md")]
    if not files:
        print("没找到提示词文件")
        return 2

    all_fails = []
    for f in files:
        print("\n==== %s ====" % os.path.basename(f))
        all_fails += [os.path.basename(f) + "：" + x for x in check_file(f)]

    print("\n================ 结论 ================")
    if all_fails:
        print("不合格 %d 项——不许投段，先补：" % len(all_fails))
        for x in all_fails:
            print("  MISS", x)
        return 1
    print("全部通过，可以投段。")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
