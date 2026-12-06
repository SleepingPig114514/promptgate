# -*- coding: utf-8 -*-
"""机位几何计算（$0，可验证）。回答三个问题：这个机位竖向覆盖多少米、拍得到哪些高度、主体占画面几成。

公式（全画幅传感器 36×24 mm，16:9 裁切 → 36×20.25 mm）：
  竖向覆盖 H = d × 20.25 / f           （d = 机位到主体距离，f = 焦段 mm）
  横向覆盖 W = d × 36 / f
  竖向视场角 = 2·atan(20.25 / (2f))
  画框上下沿 = 机位高度的水平视线 ± H/2（按俯仰角修正：仰/俯 θ 时中心高 = h ± d·tanθ）

用法：
  python calc_fov.py --selftest                 # 用技能原文给的黄金值自验，必须全过
  python calc_fov.py --shot 1.2 40 1.18 -3      # 距离 d(m) 焦段 f(mm) 机位高 h(m) 俯仰角(度，负=俯)
  python calc_fov.py --shot 1.2 40 1.18 -3 --need 1.25 0.75
                                                # --need：必须入画的绝对高度（m），逐条判在不在画内
退出码：0 正常／1 自验失败／2 参数错
"""
import math
import sys

SENSOR_H = 20.25   # mm，全画幅 16:9
SENSOR_W = 36.0


def coverage(d, f):
    # d 用米、SENSOR 与 f 用毫米 → 比值无量纲，结果已是米，不要再除 1000
    return (d * SENSOR_H / f, d * SENSOR_W / f)


def vfov(f):
    return 2 * math.degrees(math.atan(SENSOR_H / (2.0 * f)))


def band(d, f, h, tilt_deg):
    """返回 (下沿高, 上沿高) 米。tilt 负=俯，正=仰。"""
    H, _ = coverage(d, f)
    center = h + d * math.tan(math.radians(-tilt_deg)) * -1 if False else h - d * math.tan(math.radians(tilt_deg)) * -1
    # 俯角 tilt>0 表示向下看：视线中心落在 h - d·tanθ
    center = h - d * math.tan(math.radians(tilt_deg))
    return center - H / 2.0, center + H / 2.0


def selftest():
    """黄金值来自技能原文 h3-prompt-guide / h3-prompt-writing:50mm／1.2 米 → 竖向约 0.49 米."""
    cases = [
        # (d, f, 期望竖向覆盖 m, 容差)
        (1.2, 50, 0.486, 0.01),
        (1.2, 40, 0.6075, 0.01),
        (3.4, 35, 1.967, 0.02),
        (3.0, 25, 2.430, 0.02),
    ]
    ok = True
    for d, f, want, tol in cases:
        got, _ = coverage(d, f)
        good = abs(got - want) <= tol
        ok &= good
        print("  %s %2dmm @ %.1fm → 竖向 %.3f m（期望 %.3f±%.2f）" %
              ("✓" if good else "✗", f, d, got, want, tol))
    # 技能原文：50mm／1.2m、坐姿眼高 1.2m → 画框覆盖约 0.95–1.45 m
    lo, hi = band(1.2, 50, 1.2, 0.0)
    good = abs(lo - 0.957) < 0.02 and abs(hi - 1.443) < 0.02
    ok &= good
    print("  %s 50mm@1.2m 眼平 1.20m → 画框 %.3f ~ %.3f m（技能原文 0.95–1.45）" %
          ("✓" if good else "✗", lo, hi))
    print("自验：%s" % ("全部通过" if ok else "有失败"))
    return 0 if ok else 1


def show(d, f, h, tilt, need):
    H, W = coverage(d, f)
    lo, hi = band(d, f, h, tilt)
    print("机位：距 %.2f m｜%d mm｜高 %.2f m｜俯仰 %+.1f°" % (d, f, h, tilt))
    print("  竖向视场 %5.1f°｜竖向覆盖 %.3f m｜横向覆盖 %.3f m" % (vfov(f), H, W))
    print("  画框高度范围：%.3f m 下沿 ～ %.3f m 上沿" % (lo, hi))
    bad = 0
    for n in need:
        inside = lo <= n <= hi
        bad += 0 if inside else 1
        print("  %s %.2f m %s画" % ("✓ 在" if inside else "✗ 出", n, "内" if inside else ""))
    return 0 if bad == 0 else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if "--shot" in sys.argv:
        i = sys.argv.index("--shot")
        try:
            d, f, h, tilt = map(float, sys.argv[i + 1:i + 5])
        except Exception:
            print("--shot 需要四个数：距离(m) 焦段(mm) 机位高(m) 俯仰角(度)")
            return 2
        need = []
        if "--need" in sys.argv:
            j = sys.argv.index("--need")
            need = [float(x) for x in sys.argv[j + 1:] if not x.startswith("-")]
        return show(d, f, h, tilt, need)
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
