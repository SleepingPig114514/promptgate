# -*- coding: utf-8 -*-
"""机位几何核查（$0）：从稿子里把每个 [Shot] 的机位五数抠出来，用 calc_fov 真算，
输出「画框覆盖哪一段高度、哪个高度出画」。算好的数字直接喂给 AI 判据，不让它心算。

用法：python geo_check.py <提示词文件>
退出码：0 = 五数齐且关键高度都在画内；1 = 有五数缺失或关键高度出画；2 = 文件读不了
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from calc_fov import coverage, band, vfov  # noqa: E402

# 站立/坐姿/桌面的标准高度（技能原文给的判断前提：坐姿头顶 1.25、站立 1.7、桌面 0.75）
STD = {"头顶(坐)": 1.25, "头顶(站)": 1.70, "桌面/碗沿": 0.75, "腰": 1.00, "脚/地面": 0.0}


def shots(text):
    """只认真正的镜次抬头：后面紧跟机位描述；同一镜号出现多次时取最长那一段。"""
    marks = [(m.start(), m.group(1))
             for m in re.finditer(r"\[Shot\s+(\d+)\]", text)]
    best = {}
    for i, (pos, no) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        blk = text[pos:end]
        if not re.search(r"(?i)(the camera|a hard cut|camera holds|camera stays)", blk[:260]):
            continue
        if len(blk) < 60:   # 只要够放一句机位描述就算；太短的（正文提及）跳过
            continue
        if no not in best or len(blk) > len(best[no]):
            best[no] = blk
    return sorted(best.items(), key=lambda kv: int(kv[0]))


def parse(block):
    out = {}
    m = re.search(r"(\d+(?:\.\d+)?)\s*metres?\s+(?:in front of|out from|from the face of|beyond)", block)
    if m:
        out["d"] = float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*metres?\s+(?:high|above the floor)", block)
    if m:
        out["h"] = float(m.group(1))
    m = re.search(r"(\d+)\s*mm\s+lens", block)
    if m:
        out["f"] = float(m.group(1))
    m = re.search(r"tilted\s+(\d+(?:\.\d+)?)\s*degrees?\s+(up|down)", block, re.I)
    if m:
        out["tilt"] = float(m.group(1)) * (-1 if m.group(2).lower() == "up" else 1)
    elif re.search(r"eye level|level with no tilt|tilted\s+0\s+degrees", block, re.I):
        out["tilt"] = 0.0
    m = re.search(r"(\d+(?:\.\d+)?)\s*degrees?\s+(?:to the left of|to the right of|off the long edge|off the)", block)
    if m:
        out["azi"] = float(m.group(1))
    return out


def main():
    if len(sys.argv) < 2:
        print("用法：python geo_check.py <提示词文件>")
        return 2
    t = io.open(sys.argv[1], encoding="utf-8").read()
    m = re.search(r"```text\n(.*?)```", t, re.S)
    if not m:
        print("稿里找不到 ```text 块")
        return 2
    body = m.group(1)
    bad = 0
    print("========== 机位几何（脚本实算，以下数字直接采用）==========")
    for no, blk in shots(body):
        p = parse(blk)
        miss = [k for k in ("azi", "d", "h", "f") if k not in p]
        if miss:
            print("[Shot %s] 五数缺失：%s" % (no, "、".join(miss)))
            bad += 1
            if not all(k in p for k in ("d", "h", "f")):
                continue
        d, h, f = p["d"], p["h"], p.get("f", 50)
        tilt = p.get("tilt", 0.0)
        if abs(tilt) >= 89:   # 近垂直俯拍/仰拍＝平面图视角，高度带模型不适用
            H, W = coverage(d, f)
            print("[Shot %s] 距 %.2fm｜%dmm｜高 %.2fm｜俯仰 %+.1f°｜方位 %.0f°（平面图视角）"
                  % (no, d, f, h, tilt, p.get("azi", 0)))
            print("   覆盖 %.2f × %.2f m｜垂直视角下不判竖向高度带" % (H, W))
            continue
        H, W = coverage(d, f)
        lo, hi = band(d, f, h, tilt)
        print("[Shot %s] 距 %.2fm｜%dmm｜高 %.2fm｜俯仰 %+.1f°｜方位 %.0f°" %
              (no, d, f, h, tilt, p.get("azi", 0)))
        print("   竖向视场 %.1f°｜画框覆盖 %.3f m｜横向 %.3f m｜高度区间 %.3f–%.3f m" %
              (vfov(f), H, W, lo, hi))
        # 物理合理性：画框不能穿到地面以下，也不能整幅高过 3 米（室内戏）
        if lo < 0:
            print("   ✗ 画框下沿 %.2f m 穿到地面以下 → 机位/焦段/俯仰不合理" % lo)
            bad += 1
        if hi > 3.0:
            print("   ✗ 画框上沿 %.2f m 超过室内高度 → 一定拍进了天花板外" % hi)
            bad += 1
        for name, hv in STD.items():
            inside = lo <= hv <= hi
            if not inside:
                print("   · %s %.2fm 出画（%s）" % (name, hv, "高于上沿" if hv > hi else "低于下沿"))
        # 与正文矛盾检查：正文说碗沿当前景、但碗不在画内
        if re.search(r"(?i)rim of the bowl", blk) and not (lo <= 0.75 <= hi):
            print("   ✗ 正文把「碗沿」写成画面元素，但 0.75m 在画框外 → 机位或景别要改")
            bad += 1
        if re.search(r"(?i)table runs across|table edge|foreground", blk) and not (lo <= 0.75 <= hi):
            print("   ✗ 正文用桌面/桌沿当前景或构图线，但桌面高度不在画内")
            bad += 1
    print("\n结论：%s" % ("通过" if bad == 0 else "有 %d 处问题" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
