# -*- coding: utf-8 -*-
"""生成三个包：A 事实(L1+L2) / B 拍摄(L4+L3+L5) / C 语法(L6+L8)。

源：<规则集>/L*/*.yaml（保留，作为人改的母体）；产物：<规则集>/packs/{A,B,C}.yaml。
规则集解析与文件读取都走 ruleset_loader（唯一实现，与 judge/pipeline/check_sources 同一套）；
默认集取 META 里 default: true 的集，可换：--ruleset <名或路径> / PROMPTGATE_RULESET=<名或路径>。
叠加（`A+B`）不支持生成：三包要落到某一个集目录里，叠加出来的包没有归属（分别生成即可）。

漂移由 selfcheck 断言（packs 必须等于源重新生成的结果）。
"""
import argparse
import io
import os
import glob
import sys
import yaml

import ruleset_loader as rl

ROOT = os.path.dirname(os.path.abspath(__file__))  # 不再硬编码：母版/试验目录各自指向自己
PACKS = [
    ("A", "A 事实", "事实（空间＋演出）", ["L1", "L2"]),
    ("B", "B 拍摄", "拍摄（分镜＋配音＋可见集）", ["L4", "L3", "L5"]),
    ("C", "C 语法", "语法（写法＋分段）", ["L6", "L8"]),
]
# ── 规则集解析：与 judge.py / pipeline.py 同一套（CLI > env > 默认集）──
FALLBACK_RULESET = "rulesets/v0.1_antidestroy"   # 仅读不到 META 时兜底；真正默认集由 META 的 default: true 决定
RULESETS_DIR = os.path.join(ROOT, "rulesets")

LAST_COUNTS = {}        # 上一次 build() 每包生成条数（--dry-run 打印用，不回读 yaml）


def available_rulesets():
    """可用的规则集（相对 ROOT 的路径，如 rulesets/v0.1_antidestroy），报错时列给人看。"""
    return [os.path.relpath(os.path.join(RULESETS_DIR, n), ROOT).replace("\\", "/")
            for n in rl.available_sets()]


def resolve_ruleset(name=None):
    """规则集名/路径 → 绝对路径（单集）。名字错、多 default 或写成 `A+B` → exit 2。"""
    try:
        spec = (name or "").strip() or rl.spec_text()
        dirs = rl.set_dirs(spec)
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        raise SystemExit(2)
    if len(dirs) > 1:
        print("【参数错】build_packs 只生成单集的三包：%s 是叠加写法，三包没有归属目录；"
              "请对每一集分别跑一次。" % "+".join(os.path.basename(d) for d in dirs))
        raise SystemExit(2)
    return dirs[0]


def layer_docs(key, ruleset=None):
    """该层（L1…L8）下的单元文件 [(doc, path)]；没有 → []。跳过备份目录与 sub/。"""
    root = resolve_ruleset(ruleset)
    out = []
    for f in sorted(glob.glob(os.path.join(root, "%s_*" % key, "**", "*.yaml"), recursive=True)):
        segs = os.path.relpath(f, root).replace("\\", "/").split("/")[:-1]
        if any(s.startswith(("_", ".")) or s in ("packs", "sub") for s in segs):
            continue
        out.append((rl.read_doc(f), f))
    return out


def load_layer(key, ruleset=None):
    """该层第一个单元文件 → (doc, path)；没有 → (None, None)。（老签名，保留）"""
    got = layer_docs(key, ruleset)
    return got[0] if got else (None, None)


def cond_items(root, tags):
    """`--tags` 选中的条件条（[item]）。tags 空 → []（默认不加载）。"""
    if not tags:
        return []
    out = []
    try:
        units = rl.cond_units(root, tags)
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        raise SystemExit(2)
    for cu in units:
        out.extend(cu["items"])
    return out


def build(dry=False, ruleset=None, tags=None):
    """dry=True 只返回 {包: 生成文本}，不写盘（供 selfcheck 做逐字节比对）。

    tags 选中后，条件条按**条目自己的 layer** 归包（不是按文件顶层 layer）：
    `_cond/` 的文件层统一是「条件」，条目自带「L2 演出」这类层号才说明它属于哪个包。
    """
    root = resolve_ruleset(ruleset)
    outdir = os.path.join(root, "packs")
    if not dry:
        os.makedirs(outdir, exist_ok=True)
    cond = cond_items(root, tags)
    made = {}
    for pid, layer, desc, members in PACKS:
        items = []
        seen = set()
        for L in members:
            docs = layer_docs(L, ruleset)
            if not docs:
                raise SystemExit("缺层文件：%s（规则集 %s）" % (L, root))
            for d, _f in docs:
                for it in (d.get("items") or []):
                    it2 = dict(it)
                    it2["_layer"] = L
                    items.append(it2)
                    seen.add(str(it.get("id")))
            # 条件条：条目自己的 layer 落本层才收，紧跟该层母体条目（layer 序 + 文件内序）
            for it in cond:
                if rl.layer_key(it.get("layer")) != L:
                    continue
                if str(it.get("id")) in seen:
                    continue    # 同 id 已在母体里：不重复计入
                # 去掉只说明来源的 file/_file（_file 是绝对路径，写进包会跨机器失真）
                it2 = {k: v for k, v in it.items() if k not in ("file", "_file")}
                it2["_layer"] = L
                items.append(it2)
                seen.add(str(it.get("id")))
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
        LAST_COUNTS[pid] = len(items)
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
                    help="规则集名/路径（如 rulesets/v0.2_promptwriting、v0.2_promptwriting 或绝对路径；默认取 META 里 default: true 的集，也可用 PROMPTGATE_RULESET）")
    ap.add_argument("--dry-run", dest="dry_run", action="store_true", help="只算不写盘")
    ap.add_argument("--tags", default="", help="并入 _cond/ 条件条：逗号分隔标签名，或 all（缺省不加载）")
    _a = ap.parse_args()
    print("规则集：%s" % resolve_ruleset(_a.ruleset))   # 名字错在这里就 exit 2
    if _a.tags:
        print("条件标签：%s" % _a.tags)
    if _a.dry_run:
        build(dry=True, ruleset=_a.ruleset, tags=_a.tags)
        print(dict(LAST_COUNTS))
        sys.exit(0)
    print(build(ruleset=_a.ruleset, tags=_a.tags))
