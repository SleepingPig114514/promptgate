# -*- coding: utf-8 -*-
"""生成三个包：A 事实(L1+L2) / B 拍摄(L4+L3+L5) / C 语法(L6+L8)。
源：rules_v2/L*/*.yaml（保留，作为人改的母体）；产物：rules_v2/packs/{A,B,C}.yaml。
漂移由 selfcheck 断言（packs 必须等于源重新生成的结果）。
"""
import io
import os
import glob
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))  # 不再硬编码：母版/试验目录各自指向自己
PACKS = [
    ("A", "A 事实", "事实（空间＋演出）", ["L1", "L2"]),
    ("B", "B 拍摄", "拍摄（分镜＋配音＋可见集）", ["L4", "L3", "L5"]),
    ("C", "C 语法", "语法（写法＋分段）", ["L6", "L8"]),
]
SKIP = ("_bak", "_已合并", "_旧版")


def load_layer(key):
    for f in sorted(glob.glob(os.path.join(ROOT, "rules_v2", "%s_*/*.yaml" % key))):
        if any(x in f for x in SKIP):
            continue
        return yaml.safe_load(io.open(f, encoding="utf-8")), f
    return None, None


def build(dry=False):
    """dry=True 只返回 {包: 生成文本}，不写盘（供 selfcheck 做逐字节比对）。"""
    outdir = os.path.join(ROOT, "rules_v2", "packs")
    os.makedirs(outdir, exist_ok=True)
    made = {}
    for pid, layer, desc, members in PACKS:
        items = []
        for L in members:
            d, f = load_layer(L)
            if not d:
                raise SystemExit("缺层文件：%s" % L)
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
        print("%s → %d 条（%s）" % (p.split("rules_v2/")[-1], len(items), "+".join(members)))
    return made


if __name__ == "__main__":
    print(build())
