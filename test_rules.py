# -*- coding: utf-8 -*-
"""$0 规则的 正/反样本测试（$0）。反样本必须被抓，否则视为规则失效。
用法：python test_rules.py   退出码 0 = 全过
"""
import io
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "check_zero.py")

# 每条规则：一个正样本（应放行）+ 一个反样本（应被抓）
CASES = [
    ("Z19 禁代词", "Z19",
     "the jaw of <Subject 1> stops mid chew and the laugh comes.",
     "the jaw stops mid chew and it lifts toward the bowl."),
    ("Z20 scenetrans", "Z20",
     "[Shot 1] the camera holds a frame, the line runs, <scenetrans> "
     "[Shot 2] the camera holds another frame, <scenetrans> the line continues.",
     # 反样本必须含 <d> 台词：Z20 只对「台词跨切」要求 <scenetrans>，无台词段本来就豁免。
     "[Shot 1] the camera holds a frame. (S1) says: <d>a line that starts here "
     "[Shot 2] the camera holds another frame. and ends here</d>"),
    ("Z21 一个 <d> 块", "Z21",
     "<Subject 2> (S2) says: <d>你吃饭怎么这么客气啊，别客气，赶紧吃</d>",
     "<Subject 2> (S2) says: <d>你吃饭怎么这么客气啊</d> then keeps going <d>别客气，赶紧吃</d>"),
    ("W25 禁抿嘴（提示级）", "W25",
     "the lips of <Subject 1> stay closed while the line runs, the jaw still.",
     "双唇压成一线，不说话。"),
    ("Z27 资产集合", "Z27",
     "<Picture 1> shows the figure; <Subject 1> sits.",
     "<Picture 2> shows the second figure; <Subject 1> sits.",
     "subject_definitions:\n<Subject 1> shown in <Picture 1>\n<Subject 2> y\nsummary: x\ndetailed_description: "),
    ("Z24 机位五数", "Z24",
     "[Shot 1] the camera holds a static medium shot, 18 degrees to the left of the line, "
     "1.2 metres in front of the face of <Subject 1>, 1.00 metres high, tilted 0 degrees, on a 40 mm lens.",
     "[Shot 1] the camera holds a static medium shot, 18 degrees to the left of the line, "
     "1.2 metres in front of the face of <Subject 1>, 1.00 metres high, tilted 0 degrees."),
    ("Z23 帧数网格", "Z23",
     "段 1＝192 帧 <Subject 1> sits.",
     "段 1＝200 帧 <Subject 1> sits."),
    ("Z22 两个声音字段", "Z22",
     "overall_soundscape: a low room hum.\nnon_diegetic_music: N/A",
     "overall_soundscape: a low room hum."),
]

HEAD = "subject_definitions:\n<Subject 1> x\n<Subject 2> y\nsummary: x\ndetailed_description: "
TAIL = "\nretention_analysis: x\n"


def run(text, head=None):
    fd, path = tempfile.mkstemp(suffix=".md", text=True)
    os.close(fd)
    io.open(path, "w", encoding="utf-8").write(
        "# t\n\n```text\n" + (head or HEAD) + text + TAIL + "```\n")
    r = subprocess.run([sys.executable, CHECK, path], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    os.unlink(path)
    return r.stdout or ""


def main():
    bad = 0
    for case in CASES:
        name, rid, pos, neg = case[:4]
        head = case[4] if len(case) > 4 else None
        out_pos = run(pos, head)
        # 硬规则（Z）要求以 ✗ 出现；提示规则（W）出现即算命中，但不许拦退出码
        tag = ("%s" % rid) if rid.startswith("W") else ("✗ %s" % rid)
        ok_pos = tag not in out_pos
        out_neg = run(neg, head)
        ok_neg = tag in out_neg
        flag = "✓" if (ok_pos and ok_neg) else "✗"
        bad += 0 if (ok_pos and ok_neg) else 1
        print("%s %-16s 正样本放行=%s 反样本被抓=%s" %
              (flag, name, "是" if ok_pos else "**否**", "是" if ok_neg else "**否**"))
        if not ok_pos:
            print("    正样本被误杀：", [l.strip() for l in out_pos.splitlines() if l.strip().startswith("✗")])
        if not ok_neg:
            print("    反样本漏过，脚本输出尾部：", out_neg.strip().splitlines()[-1])
    print("\n结论：%s（失败 %d 项）" % ("全部通过" if bad == 0 else "有失败", bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
