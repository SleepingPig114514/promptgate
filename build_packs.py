# -*- coding: utf-8 -*-
"""生成三个包：A 事实(L1+L2) / B 拍摄(L4+L3+L5) / C 语法(L6+L8)。

源：<规则集>/L*/*.yaml（保留，作为人改的母体）；产物：<规则集>/packs/{A,B,C}.yaml。
规则集默认 rules_v2，可换：--ruleset <名> / PROMPTGATE_RULESET=<名> / --ruleset <绝对路径>。
漂移由 selfcheck 断言（packs 必须等于源重新生成的结果）。
"""
import argparse
import io
import os
import glob
import sys
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))  # 不再硬编码：母版/试验目录各自指向自己
PACKS = [
    ("A", "A 事实", "事实（空间＋演出）", ["L1", "L2"]),
    ("B", "B 拍摄", "拍摄（分镜＋配音＋可见集）", ["L4", "L3", "L5"]),
    ("C", "C 语法", "语法（写法＋分段）", ["L6", "L8"]),
]
SKIP = ("_bak", "_已合并", "_旧版")

# ── 规则集解析：与 judge.py / pipeline.py 同一套（CLI > env > rules_v2）──
DEFAULT_RULESET = "rules_v2"
RULESETS_DIR = os.path.join(ROOT, "rulesets")


def _looks_like_ruleset(path):
    return (os.path.isdir(path)
            and (os.path.isdir(os.path.join(path, "packs"))
                 or os.path.isdir(os.path.join(path, "L1_space"))))


def available_rulesets():
    out = []
    if _looks_like_ruleset(os.path.join(ROOT, DEFAULT_RULESET)):
        out.append(DEFAULT_RULESET)
    for p in sorted(glob.glob(os.path.join(RULESETS_DIR, "*"))):
        if _looks_like_ruleset(p):
            out.append(os.path.basename(p))
    return out


def resolve_ruleset(name=None):
    """规则集名 → 绝对路径；找不到打印【参数错】并 SystemExit(2)。"""
    nm = (name or os.environ.get("PROMPTGATE_RULESET") or DEFAULT_RULESET).strip() or DEFAULT_RULESET
    for cand in (os.path.join(ROOT, nm), os.path.join(RULESETS_DIR, nm)):
        if _looks_like_ruleset(cand):
            return os.path.abspath(cand)
    avail = available_rulesets()
    print("【参数错】找不到规则集：%s（可用：%s）" % (nm, "、".join(avail) if avail else "无"))
    raise SystemExit(2)


def load_layer(key, ruleset=None):
    root = resolve_ruleset(ruleset)
    for f in sorted(glob.glob(os.path.join(root, "%s_*/*.yaml" % key))):
        if any(x in f for x in SKIP):
            continue
        return yaml.safe_load(io.open(f, encoding="utf-8")), f
    return None, None


def build(dry=False, ruleset=None):
    """dry=True 只返回 {包: 生成文本}，不写盘（供 selfcheck 做逐字节比对）。"""
    root = resolve_ruleset(ruleset)
    outdir = os.path.join(root, "packs")
    if not dry:
        os.makedirs(outdir, exist_ok=True)
    made = {}
    for pid, layer, desc, members in PACKS:
        items = []
        for L in members:
            d, f = load_layer(L, ruleset)
            if not d:
                raise SystemExit("缺层文件：%s（规则集 %s）" % (L, root))
            for it in (d.get("items") or []):
                it2 = dict(it)
                it2["_layer"] = L
                items.append(it2)
        fmt = ["  逐项一行，按编号对齐，不许合并成一段；判定只写 通过/不通过/不适用 三个词之一；",
               "  **不要引用证据原文**。通过/不适用只写判定；不通过必须给两个字段：",
               "    ｜ 缺失：<缺什么，≤15 字> ｜ 改法：「<能直接粘进提示词的一句英文；指名写哪个主体/哪个数值>」",
               "  引不出原文写「无证据」并按不通过处理；改法不许写「补充细节」「写清楚些」这类空话。"]
        for i, it in enumerate(items, 1):
            fmt.append("  %d. 【%s】<通过/不通过/不适用> ｜ 缺失：<≤15 字> ｜ 改法：<仅不通过时写>"
                       % (i, (it.get("name") or it.get("id") or "").strip()))
        doc = {
            "unit": "%s %s" % (pid, desc),
            "layer": layer,
            "layer_desc": desc,
            "members": members,
            "applies_if": "always",
            "items": items,
            "output_format": "\n".join(fmt) + "\n",
        }
        text = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=200)
        p = os.path.join(outdir, "%s.yaml" % pid)
        if dry:
            made[pid] = text
            continue
        io.open(p, "w", encoding="utf-8").write(text)
        made[pid] = len(items)
        print("%s → %d 条（%s）" % (os.path.relpath(p, ROOT), len(items), "+".join(members)))
    return made


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="按规则集重建三包（A/B/C）")
    ap.add_argument("--ruleset", default=None,
                    help="规则集名（rulesets/<名> 或 <名>/；默认 rules_v2，也可用 PROMPTGATE_RULESET）")
    ap.add_argument("--dry-run", dest="dry_run", action="store_true", help="只算不写盘")
    _a = ap.parse_args()
    print("规则集：%s" % resolve_ruleset(_a.ruleset))   # 名字错在这里就 exit 2
    if _a.dry_run:
        _m = build(dry=True, ruleset=_a.ruleset)
        print({k: len(yaml.safe_load(v)["items"]) for k, v in _m.items()})
        sys.exit(0)
    print(build(ruleset=_a.ruleset))
