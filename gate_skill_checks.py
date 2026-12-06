# -*- coding: utf-8 -*-
"""技能自带检查脚本的转接闸（$0）：只调用**同目录**的 check_guide.py。

为什么只认同目录：旧版按 ~/AppData/Local/hermes/profiles/... 探外部技能目录，
在别的机器上找不到时 check_guide exit=2，却被判成「通过」放行——假闸。
现在固定 HERE/check_guide.py，无回退、不探任何外部路径；
文件不存在直接 exit 9，绝不静默放行。

用法：python gate_skill_checks.py <提示词文件> [--allow-single]
退出码：0 = 脚本全过；1 = 有硬项不合格；9 = 同目录缺 check_guide.py
"""
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_GUIDE = os.path.join(HERE, "check_guide.py")
UNIVERSAL = os.path.join(HERE, "check_prompt_universal.py")


def run(path, args):
    r = subprocess.run([sys.executable, path] + args, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def main():
    if len(sys.argv) < 2:
        print("用法：python gate_skill_checks.py <提示词文件> [--allow-single]")
        return 2
    f = sys.argv[1]
    if not os.path.exists(CHECK_GUIDE):
        print("  ！ 同目录缺 check_guide.py：%s" % CHECK_GUIDE)
        print("     本闸不做回退、不探外部路径——把检查脚本跟本工具一起打包再跑。")
        return 9
    allow = ["--allow-single"] if "--allow-single" in sys.argv else []
    single = allow or "--allow-single" in io.open(f, encoding="utf-8").read()
    bad = 0
    print("【技能闸】只跑同目录脚本：%s" % CHECK_GUIDE)
    rc, out = run(CHECK_GUIDE, [f] + (allow if allow else []))
    # 篇幅只作提示（导演 2026-12-05 定：900 词不重要），其余硬项照拦
    fails = [l.strip() for l in out.splitlines()
             if l.strip().startswith("✗") and "篇幅" not in l and "不合格" not in l]
    warns = [l.strip() for l in out.splitlines() if "篇幅" in l and l.strip().startswith("✗")]
    print("  check_guide.py  exit=%d  %s" % (rc, "不合格 %d 项" % len(fails) if rc == 1 else "通过"))
    for l in fails:
        print("     %s" % l)
    for l in warns:
        print("     （提示·不拦）%s" % l)
    abnormal = rc not in (0, 1)
    rc = 1 if (fails or abnormal) else 0
    if abnormal:
        print("     ！ check_guide.py 异常退出，按不合格处理；末尾输出：")
        for l in out.strip().splitlines()[-5:]:
            print("       %s" % l)
    if rc == 1:
        bad += 1
    # universal 脚本只在稿子有「## …段 00N」结构时才有意义
    body = io.open(f, encoding="utf-8").read()
    if re.search(r"(?m)^## .*段\s*00\d", body):
        if not os.path.exists(UNIVERSAL):
            print("  check_prompt_universal.py 跳过（同目录无此脚本：%s）" % UNIVERSAL)
        else:
            rc2, out2 = run(UNIVERSAL, [f])
            print("  check_prompt_universal.py  exit=%d" % rc2)
            if rc2 != 0:
                bad += 1
                for l in out2.splitlines():
                    if l.strip().startswith(("✗", "[X]", "违规")):
                        print("     %s" % l.strip())
    else:
        print("  check_prompt_universal.py 跳过（稿子没有「## …段 00N」结构）")
    print("  结论：%s" % ("技能脚本全部通过" if bad == 0 else "技能脚本判不合格 %d 个" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
