# -*- coding: utf-8 -*-
"""check_prompt_universal.py —— 跨片通用的 H3 提示词机检（无场次配置）。

用途：独立片段（不属于某部在建作品）没有对应的 RULES_0N，而项目机检按场号硬编码，
拿别的稿去跑会满屏假红。本脚本只查与场次无关的结构项，改片不用改常量。

用法：
    python check_prompt_universal.py <提示词文件.md>
退出码：
    0 = 全部通过
    1 = 有违规
    2 = 文件不存在 / 切不出段

前提：文件用 `## ...段 00N` 二级标题分段，每段含 ```text``` 提示词块——
英文单块或中英双框都支持（单块只跑本语言那套规则，双框额外查对称），
且 detailed_description 整段在同一行。
"""
import io
import os
import re
import sys

PRON_CN = re.compile(r"(?<!其)他|她|它|自己")
PRON_EN = re.compile(r"\b(it|its|it's|they|them|their|theirs|he|him|his|she|her|hers)\b", re.I)
FULL_BRACKET = re.compile(r"（[^）]{1,40}）")
# 允许「切在段内第 X 秒」这种结构声明；只拦「约 X 秒」「X 秒处」
SECONDS_CN = re.compile(r"(在约|约)\s*[\d.]+\s*秒|[\d.]+\s*秒处")
SECONDS_EN = re.compile(r"(at about|at)\s*[\d.]+\s*seconds(?!\s+into)", re.I)
WHITELIST_CN = re.compile(r"画面里只有|画框里只有")
WHITELIST_EN = re.compile(r"only (two|three|four|five|one)[^.]*in frame|only these[^.]*in frame", re.I)
NEG_CAMERA = [
    r"不是\s*\d+\s*度", r"不是正后方", r"不是正前方", r"不是\s*3/4",
    r"不是固定机位", r"不是跟拍",
    r"(?i)not\s+\d+\s*degrees?", r"(?i)not\s+dead[- ]behind", r"(?i)not\s+three[- ]quarter",
]


def split_segments(text):
    segs, cur, buf = {}, None, []
    for line in text.split("\n"):
        m = re.match(r"^##\s*.*段\s*(\d{3})", line)
        if m:
            if cur:
                segs[cur] = "\n".join(buf)
            cur, buf = m.group(1), []
        elif cur:
            buf.append(line)
    if cur:
        segs[cur] = "\n".join(buf)
    return segs


def desc_blocks(body):
    return [l for l in body.split("\n") if l.startswith("detailed_description")]


def cjk_ratio(s):
    if not s:
        return 0.0
    head = s[:400]
    return sum(1 for ch in head if "\u4e00" <= ch <= "\u9fff") / max(len(head), 1)


def main():
    if len(sys.argv) < 2:
        print("用法: python check_prompt_universal.py <提示词文件.md>")
        return 2
    path = sys.argv[1]
    if not os.path.exists(path):
        print("[check] 找不到文件：%s" % path)
        return 2

    text = io.open(path, encoding="utf-8").read()
    fails, warns = [], []
    segs = split_segments(text)
    if not segs:
        print("[check] 没找到「## …段 00N」标题，无法切段")
        return 1

    for sid, body in sorted(segs.items()):
        print("\n—— 段 %s" % sid)

        rows = ["数量", "位置", "方向", "运动", "动作", "转场"]
        if "六项硬约束" not in body:
            fails.append("段 %s：没有【六项硬约束】表" % sid)
        for row in rows:
            ok = bool(re.search(r"^\|\s*\**%s\**\s*\|" % re.escape(row), body, re.M))
            print("   %s 约束表·%s" % ("✓" if ok else "✗", row))
            if not ok:
                fails.append("段 %s：约束表缺「%s」行" % (sid, row))

        blocks = desc_blocks(body)
        if not blocks:
            fails.append("段 %s：没有 detailed_description 块" % sid)
            continue
        if len(blocks) == 1:
            cn_b = blocks[0] if cjk_ratio(blocks[0]) > 0.15 else ""
            en_b = "" if cn_b else blocks[0]
        else:
            cn_b = max(blocks, key=cjk_ratio)
            en_b = min(blocks, key=cjk_ratio)
        pairs = [(t, b) for t, b in (("中", cn_b), ("英", en_b)) if b]
        print("   ✓ 提示词块（%d 块，%s）" % (len(blocks), "单框" if len(blocks) == 1 else "双框"))

        for tag, blk in pairs:
            marks = re.findall(r"\[Shot (\d+)\]", blk)
            want = [str(i) for i in range(1, len(marks) + 1)]
            ok = marks == want
            print("   %s 拍标记连续·%s %s" % ("✓" if ok else "✗", tag, marks))
            if not ok:
                fails.append("段 %s %s：拍标记必须从 [Shot 1] 连续递增，实际 %s"
                             "（内联引用写「第一拍」，不要写 [Shot N]）" % (sid, tag, marks))

        if len(blocks) >= 2:
            cn_shots = sorted(set(re.findall(r"\[Shot \d+\]", cn_b)))
            en_shots = sorted(set(re.findall(r"\[Shot \d+\]", en_b)))
            cn_d, en_d = cn_b.count("<d>"), en_b.count("<d>")
            ok = (cn_shots == en_shots) and (cn_d == en_d)
            print("   %s 双语对称（中 %d 拍/%d 句，英 %d 拍/%d 句）"
                  % ("✓" if ok else "✗", len(cn_shots), cn_d, len(en_shots), en_d))
            if not ok:
                fails.append("段 %s：中英不对称——中文 %s／英文 %s；台词 %d／%d"
                             % (sid, cn_shots, en_shots, cn_d, en_d))

        for tag, blk in pairs:
            pat = PRON_CN if tag == "中" else PRON_EN
            hits = sorted(set(m if isinstance(m, str) else m[0] for m in pat.findall(blk)))
            print("   %s 禁代词·%s %s" % ("✓" if not hits else "✗", tag, "/".join(hits)))
            if hits:
                fails.append("段 %s %s：出现代词 %s——改写成 <Subject N> 或名词短语" % (sid, tag, "/".join(hits)))

        for tag, blk in pairs:
            hits = FULL_BRACKET.findall(blk)
            print("   %s 禁括号·%s %s" % ("✓" if not hits else "✗", tag, hits[:3]))
            if hits:
                fails.append("段 %s %s：出现全角括号备注 %s" % (sid, tag, hits[:3]))

        for tag, blk in pairs:
            hits = (SECONDS_CN.findall(blk) if tag == "中" else SECONDS_EN.findall(blk))
            print("   %s 禁秒数·%s %s" % ("✓" if not hits else "✗", tag, hits[:3]))
            if hits:
                fails.append("段 %s %s：正文出现秒数 %s（「段内第 X 秒」除外）" % (sid, tag, hits[:3]))

        for tag, blk in pairs:
            parts = re.split(r"\[Shot \d+\]", blk)
            for i, part in enumerate(parts[1:], 1):
                has = ("度" in part) or re.search(r"\bdegrees?\b", part, re.I)
                print("   %s 角度数值·%s Shot %d" % ("✓" if has else "✗", tag, i))
                if not has:
                    fails.append("段 %s %s Shot %d：没有角度数值（「一点点」「略」不构成约束）" % (sid, tag, i))

        for tag, blk in pairs:
            wl = WHITELIST_CN if tag == "中" else WHITELIST_EN
            ok = bool(wl.search(blk))
            print("   %s 白名单·%s" % ("✓" if ok else "✗", tag))
            if not ok:
                fails.append("段 %s %s：缺白名单句「画面里只有 X 样东西」/「Only ... in frame」" % (sid, tag))

        for pat in NEG_CAMERA:
            for m in re.finditer(pat, cn_b + "\n" + en_b):
                print("   ✗ 否定机位「%s」" % m.group(0))
                fails.append("段 %s：机位/角度用了否定式「%s」——改成正数＋可见面锁定" % (sid, m.group(0)))

        if not re.search(r"这一拍只做一件事|the only thing this shot does|does one thing only", cn_b + en_b, re.I):
            warns.append("段 %s：缺「这一拍只做一件事」句" % sid)
        nshots = len(set(re.findall(r"\[Shot \d+\]", blocks[0])))
        if nshots >= 2 and not re.search(r"本段有两个镜头|本段有 \d+ 个镜头|has two shots", body, re.I):
            fails.append("段 %s：段内有多镜，但段头没写「本段有 N 个镜头」" % sid)

    print("\n================ 结论 ================")
    if warns:
        print("⚠ 提示（不阻断）：")
        for w in warns:
            print("   · " + w)
    if fails:
        print("✗ 不合格 %d 项：" % len(fails))
        for f in fails:
            print("   - " + f)
        return 1
    print("✓ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
