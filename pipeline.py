#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""pipeline.py —— 全流程入口

一条命令跑完两层检查，出一份报告：

    正则层（check_guide.py）  → 查「有没有写」（17 条，秒级，免费）
    AI 层（judge.py unit）    → 查「写了之后成不成立」（16 单元，并发，按量计费）

用法
----
    python pipeline.py --file 稿.md                      # 全跑
    python pipeline.py --file 稿.md --skip-ai            # 只跑正则（免费）
    python pipeline.py --file 稿.md --unit 文戏 --skip-regex   # 只跑一个 AI 单元
    python pipeline.py --file 稿.md --units 文戏,几何组    # 只跑指定几个单元

输出
----
    reports/检查报告_<稿名>_<时间>.md
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time

# 规则集的解析与「整份单元文件」的读法只有一个实现：ruleset_loader.py。
import ruleset_loader as rl

HERE = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.join(HERE, "reports")
OUT_DIR = os.path.join(HERE, "out")
LEDGER_PATH = os.path.join(HERE, "_run_ledger.json")

# ── 规则集（判定单元目录）：CLI --ruleset > 环境变量 PROMPTGATE_RULESET > 默认集 ──
# 解析、glob、读文件都只有一个实现：ruleset_loader.py（与 judge.py 同一入口），
# 支持名/相对路径/绝对路径/`A+B` 叠加/includes。本文件只做「spec → 目录 → 单元元信息」。
FALLBACK_RULESET = "rulesets/v0.1_antidestroy"   # 仅读不到 META 时兜底；真正默认集由 META 的 default: true 决定
RULESETS_DIR = os.path.join(HERE, "rulesets")


def available_rulesets():
    """可用的规则集（相对 HERE 的路径，如 rulesets/v0.1_antidestroy），报错时列给人看。"""
    return [os.path.relpath(os.path.join(RULESETS_DIR, n), HERE).replace("\\", "/")
            for n in rl.available_sets()]


def resolve_ruleset(name=None):
    """规则集名/路径/`A+B` → 绝对路径（老入口，单集语义：叠加取第一个目录）。"""
    try:
        return rl.set_dirs(name)[0]
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        raise SystemExit(2)


def ruleset_spec():
    """当前规则集 spec 串（`A+B` 原样保留）：写进 env 给 judge 子进程，两边解析同一串目录。"""
    return rl.spec_text()


def rules_dirs():
    """当前规则集目录列表（`A+B` 时多于一个）。"""
    try:
        return rl.set_dirs()
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        raise SystemExit(2)


def rules_dir():
    """当前规则集目录（绝对路径）：单元（L*/）与三包（packs/）都在它下面。"""
    return rules_dirs()[0]


def ruleset_name():
    """当前规则集的显示名（报告/日志用）：单集是相对 HERE 的路径，叠加写成 `A+B`。"""
    dirs = rules_dirs()
    if len(dirs) > 1:
        return "+".join(os.path.basename(d) for d in dirs)
    rel = os.path.relpath(dirs[0], HERE).replace("\\", "/")
    return rel if not rel.startswith("..") else os.path.basename(dirs[0])


def _ledger_sig(d):
    """台账防手改签名：对除 _sig 外的全部键值 hash（键排序，保证稳定）。"""
    body = {k: v for k, v in (d or {}).items() if k != "_sig"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _load_ledger():
    try:
        d = json.load(open(LEDGER_PATH, encoding="utf-8"))
    except Exception:
        return {}
    if not isinstance(d, dict):
        return {}
    if d.get("_sig") and d.get("_sig") != _ledger_sig(d):
        print("【ledger·警告】_run_ledger.json 被手改（内容与签名不符），本次按空台账处理。",
              flush=True)
        return {}
    return d


def _save_ledger(d):
    try:
        d = dict(d or {})
        d.pop("_sig", None)
        d["_sig"] = _ledger_sig(d)
        json.dump(d, open(LEDGER_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
CHECK = os.path.join(HERE, "check_guide.py")
JUDGE = os.path.join(HERE, "judge.py")
UPSTREAM_PATH = os.path.join(HERE, "_上游上下文.md")   # 上游层已定，供下游层辅助判断


def _unique_path(base, ext):
    """目标文件已存在时自动加 `_02`、`_03`…，返回不冲突路径（base 不含扩展名）。

    judge.py 的 units_<时戳>.json 与 pipeline.py 的 检查报告_<稿>_<时戳>.md 共用，
    防同一秒内两次运行互相覆盖。
    """
    path = base + ext
    if not os.path.exists(path):
        return path
    n = 2
    while True:
        cand = "%s_%02d%s" % (base, n, ext)
        if not os.path.exists(cand):
            return cand
        n += 1


def run_regex(path, allow_single=True, layers=None):
    """跑正则层，返回 (硬错列表, 提示列表, 原文输出)。layers 给定时只跑该层（如 format）。"""
    cmd = [sys.executable, CHECK, path]
    if allow_single:
        cmd.append("--allow-single")
    if layers:
        cmd.append("--layers=%s" % layers)
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=180)
    out = r.stdout or ""
    fails, warns = [], []
    # 结论区解析
    in_warn = in_fail = False
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("⚠ 提示"):
            in_warn, in_fail = True, False
            continue
        if s.startswith("✗ 不合格"):
            in_warn, in_fail = False, True
            continue
        if s.startswith("✓ 硬项全部通过"):
            break
        if in_warn and s.startswith("·"):
            warns.append(s.lstrip("· ").strip())
        elif in_fail and s.startswith("-"):
            fails.append(s.lstrip("- ").strip())
    return fails, warns, out, r.returncode


def run_ai(path, units, workers, seg=None, whole=False, pass_map="", upstream_file="", source_file=""):
    """跑 AI 单元层，返回 (结果dict 或 None, 原文输出)。"""
    seg_arg = ["--seg", str(seg)] if seg else []
    whole_arg = ["--whole"] if whole else []
    pass_arg = ["--pass-map", pass_map] if pass_map else []
    up_arg = ["--upstream-file", upstream_file] if upstream_file else []
    src_arg = ["--source-file", source_file] if source_file else []
    if units:
        # 逐个单元跑，最后合并
        all_results, total_cost, total_t = [], 0.0, 0.0
        for u in units:
            cmd = [sys.executable, JUDGE, "unit", "--file", path,
                   "--unit", u, "--workers", str(workers)] + seg_arg + whole_arg + pass_arg + up_arg + src_arg
            r = subprocess.run(cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=1800)
            out = r.stdout or ""
            print(out)
            cands = sorted(glob.glob(os.path.join(OUT_DIR, "units_*.json")))
            if cands:
                d = json.load(io.open(cands[-1], encoding="utf-8"))
                all_results.extend(d.get("results", []))
                total_cost += d.get("estimated_cost_usd", 0)
                total_t += d.get("total_elapsed_s", 0)
        return {"results": all_results, "estimated_cost_usd": total_cost,
                "total_elapsed_s": total_t, "file": path}, ""

    cmd = [sys.executable, JUDGE, "unit", "--file", path, "--all",
           "--workers", str(workers)] + seg_arg + whole_arg + pass_arg + up_arg + src_arg
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=3600)
    out = r.stdout or ""
    print(out)
    cands = sorted(glob.glob(os.path.join(OUT_DIR, "units_*.json")))
    if not cands:
        return None, out
    return json.load(io.open(cands[-1], encoding="utf-8")), out


def _layer_established_facts(ai_data):
    """从 AI 返回结果取本层「已定」事实（通过项＋其引证原文）——这就是要穿透给下游的信息。"""
    facts = []
    for r in (ai_data.get("results") or []):
        unit = r.get("unit")
        for k, v in (r.get("items") or {}).items():
            if (v or {}).get("verdict") == "通过":
                ev = (v.get("evidence") or "").strip().replace("\n", " ")
                facts.append("[%s] %s：%s" % (unit, k, ev[:160] if ev else "（通过，无引证）"))
    return facts


CTX_HEAD = "## 判据上下文（脚本维护 · 投段时忽略）"


def _auto_write_upstream(layer_key, ai_data, path=""):
    """把本层「已定事实」写回同一份稿子的「判据上下文」段——不另开文件，下游读整份文件。"""
    if not layer_key or not ai_data or not path:
        return
    NL = chr(10)
    facts = _layer_established_facts(ai_data)
    blk = ["【%s 已定】" % layer_key]
    blk += ["- " + f for f in facts] if facts else ["- （本层无通过项，无已定事实）"]
    try:
        lines = io.open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return
    idx = None
    for i, l in enumerate(lines):
        if l.strip().startswith("## 判据上下文"):
            idx = i
            break
    if idx is None:
        lines += ["", CTX_HEAD] + blk
    else:
        end = idx + 1
        while end < len(lines) and not lines[end].startswith("## "):
            end += 1
        marker = "【%s 已定】" % layer_key
        kept, skipping = [], False
        for l in lines[idx + 1:end]:
            if l.startswith("【") and l.rstrip().endswith("已定】"):
                skipping = (l.strip() == marker)
                if not skipping:
                    kept.append(l)
                continue
            if not skipping:
                kept.append(l)
        lines[idx + 1:end] = kept + [""] + blk
    io.open(path, "w", encoding="utf-8").write(NL.join(lines) + NL)


TODO_HEAD = "## 待改清单（脚本维护 · 未勾完不许进下一层）"
PEND_HEAD = "## 待核（未过半，不改）"           # 旧格式：仅用于清理历史段

# 排序第二维＝废片代价（工具说明.md）：L3/L4/L5 判错＝废片/穿帮/换脸；L1/L2/L6/L8 判歪可改。
COST_RANK = {"L4": 1, "L5": 1, "L3": 2, "L8": 3, "L6": 4, "L2": 4, "L1": 4}

_ITEM_LAYER = None


def _lkey(text):
    """'L4 分镜' / 'B 拍摄' -> 'L4' / 'B'。"""
    m = re.match(r"\s*([A-Za-z]\d*)", str(text or ""))
    return m.group(1).upper() if m else ""


def _tier_of(layer_key):
    """本层实际推理档位（与 judge.PACK_REASONING 同源，env 覆盖规则也一致）。

    只读不调 AI：judge 模块导入本身无副作用。读不到就返回空串，报告里不写这一行。
    """
    try:
        import judge as _j
        return _j.reasoning_of(layer_key)
    except Exception:
        return ""


def _item_layer_map():
    """item id -> 层号（L1…L8）。包跑时结果 layer 是「B 拍摄」，分不出层，
    所以从当前规则集母规则现建映射；glob 与读法都在 ruleset_loader（小层取 owner）。"""
    global _ITEM_LAYER
    if _ITEM_LAYER is not None:
        return _ITEM_LAYER
    try:
        _ITEM_LAYER = rl.item_layer_map(rules_dirs())
    except Exception:
        _ITEM_LAYER = {}
    return _ITEM_LAYER


def _item_layer(iid, fallback=""):
    return _item_layer_map().get(iid) or _lkey(fallback)


def _src_of(iid):
    """判据来源（主库 → 通用判据；_cond/ → 标签判据：<轴>/<值>）。

    唯一实现在 judge.item_source/source_of：这里只兜底老结果——结果行里写了 源于 的
    以行为准（那份结果是按当时加载的集算的），没有才回库查。
    """
    try:
        import judge as _j
        return _j.source_of(iid)
    except Exception:
        return "通用判据"


def _is_tag_src(src):
    return str(src or "").startswith("标签判据")


def _flat(s):
    """压成一行：去换行与多余空白。"""
    return re.sub(r"\s+", " ", s or "").strip()


def _pass_detail(v, iid, pass_results=None, n_passes=0, layer=""):
    """一条判据的逐遍明细：票数、各遍判定，以及判「不通过」那几遍的 missing/fix 原文。

    只取 verdict=="不通过" 的遍；通过/不适用的遍不出改法。不去重、不合并。
    """
    v = v or {}
    prs = [p for p in (pass_results or []) if isinstance(p, dict)]
    pv = [str(x) for x in (v.get("pass_verdicts") or [])]
    n = max(len(prs), len(pv), int(n_passes or 0), 1)
    per_pass, miss_entries, fix_entries = [], [], []
    for pi in range(n):
        rec = (prs[pi].get(iid) or {}) if pi < len(prs) else {}
        ver = _flat(rec.get("verdict")) or (pv[pi] if pi < len(pv) else "")
        per_pass.append(ver)
        if ver != "不通过":
            continue
        miss = _flat(rec.get("missing"))
        fix = _flat(_fix_of(rec))
        if miss:
            miss_entries.append((pi + 1, miss))
        if fix:
            fix_entries.append((pi + 1, fix))
    if not miss_entries and not fix_entries and (v.get("verdict") or "") == "不通过":
        # 逐遍记录缺失（老数据）：退回合并结果一份
        miss = _flat(v.get("missing"))
        fix = _flat(_fix_of(v))
        if miss:
            miss_entries.append((1, miss))
        if fix:
            fix_entries.append((1, fix))
    fix_votes = int(v.get("fix_votes") or 0) if "fix_votes" in v else sum(
        1 for x in per_pass if x == "不通过")
    if (v.get("verdict") or "") == "不通过" and fix_votes < 1:
        fix_votes = 1
    return {"verdict": (v.get("verdict") or ""), "n": n, "pv": per_pass,
            "fix_votes": fix_votes, "miss": miss_entries, "fix": fix_entries,
            "源于": v.get("源于") or _src_of(iid),
            "layer": layer or _item_layer(iid)}


def _collect_todo(ai_data):
    """按 id 归并所有单元：返回 (待改, 待核)。

    新口径：票数只作优先级，不作采纳闸——只要有一遍判「不通过」，就进待改清单，
    逐条处理（改，或写「不采纳：理由」）。「未判」（有效票不足）不进：没结论的条目
    不许当改稿依据。待核保留返回位（新口径下恒空），仅为兼容旧调用。
    排序：先按镜号归并（同镜相邻、镜号升序，无镜号 9999 排最后），
    同镜内票数降序，再按废片代价 L4/L5 > L3 > L8 > L6/L2/L1，最后按 id。
    """
    agg, order = {}, []       # key → 明细（key 一般是 id；冲突时按来源拆成 (id, tag/main)）
    rows_by_id = {}           # id → 每次出现的明细：只用来认「同处冲突」
    for r in (ai_data or {}).get("results", []):
        for iid, v in (r.get("items") or {}).items():
            d = _pass_detail(v, iid, r.get("pass_results"), r.get("passes"),
                             layer=_item_layer(iid) or _lkey(r.get("layer")))
            if iid not in rows_by_id:
                rows_by_id[iid] = []
                order.append(iid)
            rows_by_id[iid].append(d)
    # 同处冲突：同一 id 在主库与标签库都判了、建议不同 → 标签判据为主，通用那条不删、
    # 标「被标签判据覆盖」（只按 id 认同一处；同镜号+同问题点没有可靠识别，不合并）。
    _conf = {}
    try:
        import judge as _j
        _rows = [{"id": str(i), "源于": d.get("源于"), "verdict": d.get("verdict"),
                  "fix": _flat(" ".join(t for _p, t in (d.get("fix") or []))),
                  "missing": _flat(" ".join(t for _p, t in (d.get("miss") or [])))}
                 for i, ds in rows_by_id.items() for d in ds]
        _conf = _j.source_conflicts(_rows)
    except Exception:
        _conf = {}

    def _merge(cur, d):
        # 同 id 落到多个单元（极少见）：票数取大，明细直并；「未判」不许覆盖已判出的结论
        if d["verdict"] == "未判" and cur["verdict"] != "未判":
            cur["miss"] += d["miss"]
            cur["fix"] += d["fix"]
            return
        if d["fix_votes"] > cur["fix_votes"]:
            cur["fix_votes"] = d["fix_votes"]
        if d["verdict"] == "不通过":
            cur["verdict"] = "不通过"
        elif d["verdict"] != "未判" and cur["verdict"] == "未判":
            cur["verdict"] = d["verdict"]
        if d["n"] > cur["n"]:
            cur["n"], cur["pv"] = d["n"], d["pv"]
        cur["miss"] += d["miss"]
        cur["fix"] += d["fix"]

    for iid in order:
        ds = rows_by_id[iid]
        _split = str(iid) in _conf
        for d in ds:
            d = dict(d, **{"id": iid})
            key = (str(iid), "tag" if _is_tag_src(d.get("源于")) else "main") \
                if _split else iid
            cur = agg.get(key)
            if cur is None:
                agg[key] = d
            else:
                _merge(cur, d)
    todo, pend = [], []
    for key, d in agg.items():
        if d["verdict"] == "未判":
            continue
        # 票数＝优先级，不是采纳闸：有一遍判不通过就进清单
        if d["verdict"] == "不通过" or d["fix_votes"] >= 1:
            d["shot"] = _shot_of(d)
            d["源于"] = d.get("源于") or "通用判据"
            # 冲突拆开后：标签那条是主建议；通用那条留着，标被覆盖（汇总里单列计数）
            d["覆盖"] = isinstance(key, tuple) and key[1] == "main"
            todo.append((d.get("id") or key, d))
    todo.sort(key=lambda x: (x[1]["shot"],
                             -x[1]["fix_votes"],
                             COST_RANK.get(x[1].get("layer"), 9),
                             x[0]))
    return todo, pend


# 镜号：原文里写的是「[Shot 3]」或「Shot 3」都认（大小写不敏感）
_SHOT_RE = re.compile(r"(?i)\[\s*shot\s*(\d+)\s*\]|shot\s*(\d+)")


def _shot_of(item):
    """这一条归到哪个镜：从该条各遍 pass_results 的 fix/missing 原文里取 Shot 号，返回最小镜号。

    取不到返回 9999（排到清单最后，不丢条）。也吃已摊平的 miss/fix 明细（[(遍号, 原文)]），
    两条路径都只读原文，不看结构化字段——判据里没写镜号就不猜。
    """
    it = item if isinstance(item, dict) else {}
    texts = []
    for k in ("miss", "fix"):
        v = it.get(k)
        if isinstance(v, str):
            texts.append(v)
        elif isinstance(v, (list, tuple)):
            for e in v:
                if isinstance(e, (list, tuple)):
                    texts += [str(x) for x in e[1:2]]
                elif isinstance(e, str):
                    texts.append(e)
    iid = str(it.get("id") or "")
    for p in (it.get("pass_results") or []):
        if not isinstance(p, dict):
            continue
        rec = p.get(iid) if iid else None
        if isinstance(rec, dict):
            texts.append(str(rec.get("missing") or ""))
            texts.append(str(_fix_of(rec) or ""))
    nums = [int(a or b) for a, b in _SHOT_RE.findall(" ".join(texts))]
    return min(nums) if nums else 9999


def _group_by_shot(pairs):
    """[(id, detail)] → [(镜号, [(id, detail)])]：镜号升序，无镜号（9999）排最后，组内保持入参顺序。"""
    groups = {}
    for iid, d in pairs:
        sh = d.get("shot")
        if not isinstance(sh, int):
            sh = _shot_of(d)
            d["shot"] = sh
        groups.setdefault(sh, []).append((iid, d))
    return sorted(groups.items(), key=lambda kv: kv[0])


def _shot_head(shot):
    return "  —— [Shot %s] ——" % shot if shot != 9999 else "  —— 无镜号 ——"


def _invalid_round(ai_data):
    """本轮有效遍不足半数的单元：[(单元, pass_valid, pass_empty, 遍数)]。

    判据：有效遍 < ceil(N/2)（等价 n_valid*2 < N）。坏跑不得落盘任何产物（rc=7）。
    老数据没有 pass_valid 时按「全有效」处理，不误伤。
    """
    bad = []
    for r in (ai_data or {}).get("results") or []:
        passes = int(r.get("passes") or 0)
        if passes <= 0:
            continue
        pv = [bool(x) for x in (r.get("pass_valid") or [True] * passes)]
        if len(pv) < passes:
            pv += [False] * (passes - len(pv))
        n_valid = sum(1 for x in pv if x)
        if n_valid * 2 < passes:
            bad.append((r.get("file") or r.get("unit") or "?",
                        pv, list(r.get("pass_empty") or []), passes))
    return bad


def _vote_line(prefix, d):
    return "%s（票数 %d/%d，各遍 %s）" % (
        prefix, d["fix_votes"], d["n"], ",".join(x or "?" for x in d["pv"]))


def _detail_lines(d):
    """缺/改法 行：逐遍原文并列，前缀 [pN]（判不通过的遍才出现）。"""
    out = []
    for j, (pno, txt) in enumerate(d["miss"]):
        head = "      缺：" if j == 0 else "            "
        out.append("%s[p%d] %s" % (head, pno, txt))
    for j, (pno, txt) in enumerate(d["fix"]):
        head = "      改法：" if j == 0 else "            "
        out.append("%s[p%d] %s" % (head, pno, txt))
    return out


def _strip_sections(lines, head):
    """删掉以 head 开头的整段（到下一个 ## 之前）；待核是快照，不堆历史。"""
    out, skipping = [], False
    for l in lines:
        if l.startswith("## "):
            skipping = l.startswith(head)
            if skipping:
                continue
        if not skipping:
            out.append(l)
    return out


def _write_todo(layer_key, ai_data, path=""):
    """把本层结果落成文件内待办：待改（过半不通过）＋待核（有票未过半），都带各遍原话。"""
    if not layer_key or not ai_data or not path:
        return
    todo, pend = _collect_todo(ai_data)
    if not todo and not pend:
        return
    NL = chr(10)
    try:
        lines = io.open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return
    # 旧清单标成已结算；旧的「待核」段整段删掉（快照式，只留最新一份）
    lines = [l.replace(TODO_HEAD, TODO_HEAD.replace("未勾完不许进下一层", "已结算")) for l in lines]
    lines = _strip_sections(lines, PEND_HEAD)
    idx = None
    for i, l in enumerate(lines):
        if l.startswith("## 判据上下文"):
            idx = i
            break
    if idx is None:
        lines += ["", "## 判据上下文（脚本维护 · 投段时忽略）"]
        idx = len(lines) - 1
    end = idx + 1
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    block = [""]
    _ncover = sum(1 for _iid, _d in todo if _d.get("覆盖"))
    if todo:
        block += ["%s ｜ %s" % (TODO_HEAD, layer_key),
                  "  （按镜号归并：同镜相邻、镜号升序，无镜号排最后；"
                  "同镜内票数降序、同票按废片代价 L4/L5 > L3 > L8 > L6/L2/L1。"
                  "采纳由上级决定；本清单只列判定与改法原文。每条末尾自报来源）"]
        for gi, (shot, grp) in enumerate(_group_by_shot(todo)):
            if gi:
                block.append("")
            block.append(_shot_head(shot))
            for iid, d in grp:
                block.append("  - [ ] %s：%s ｜ %s ｜源于：%s%s"
                             % (iid, _vote_line("不通过", d), d.get("layer") or "?",
                                d.get("源于") or "通用判据",
                                "（被标签判据覆盖）" if d.get("覆盖") else ""))
                block += _detail_lines(d)
        if _ncover:
            block += ["", "  被标签判据覆盖 %d 条（同一 id 两边都判了且建议不同：主建议取标签判据，"
                          "通用那条不删，标（被标签判据覆盖））" % _ncover]
    if pend:
        block += ([""] if todo else []) + [PEND_HEAD]
        for iid, d in pend:
            block.append("  - %s：fix %d/%d，各遍 %s"
                         % (iid, d["fix_votes"], d["n"], ",".join(x or "?" for x in d["pv"])))
            block += _detail_lines(d)
        block += ["  （未过半：只记录各遍原话，不改；过半后再进待改清单）"]
    lines[end:end] = block
    io.open(path, "w", encoding="utf-8").write(NL.join(lines) + NL)


def _check_todo(path):
    """续层前校验上一层的待改清单：每条要么 [x]，要么写了「不采纳：」。返回 (ok, 未处理条数, 采纳率str)。"""
    try:
        lines = io.open(path, encoding="utf-8").read().splitlines()
    except Exception:
        return True, 0, ""
    head = None
    for i, l in enumerate(lines):
        if l.startswith("## 待改清单") and "未勾完" in l:
            head = i
            break
    if head is None:
        return True, 0, ""
    end = head + 1
    while end < len(lines) and not lines[end].startswith("## "):
        end += 1
    todo = [l.strip() for l in lines[head + 1:end] if l.strip().startswith("- [")]
    if not todo:
        return True, 0, ""
    done = sum(1 for l in todo if l.startswith("- [x]") or l.startswith("- [X]"))
    refused = sum(1 for l in todo if "不采纳" in l and not (l.startswith("- [x]") or l.startswith("- [X]")))
    left = len(todo) - done - refused
    rate = "%d/%d" % (done, len(todo))
    return left == 0, left, rate


def _next_instructions_text(layer, ai_data, regex_fails):
    """本层返回给主代理的处理单：①判定清单（带印证标记）②穿透记录 ③清单解读。"""
    NL = chr(10)
    out = []
    if regex_fails:
        out.append("")
        out.append("================ 下一步·照做（先把正则硬错修到 0）================")
        out.extend("  - [硬错] " + f for f in regex_fails)
    if ai_data:
        bad = []
        ev_map = {}
        for r in (ai_data.get("results") or []):
            for k, v in (r.get("items") or {}).items():
                if (v or {}).get("verdict") != "不通过":
                    continue
                # 新版输出不再写证据原文：用「缺失」当撞库键，交叉印证照旧可判
                ev = ((v or {}).get("evidence") or "").strip()
                if not ev:
                    ev = ((v or {}).get("missing") or "").strip()
                _d = _pass_detail(v, k, r.get("pass_results"), r.get("passes"))
                _d["shot"] = _shot_of(_d)
                bad.append({"unit": r.get("unit"), "id": k,
                            "miss": ((v or {}).get("missing") or "").strip()[:200],
                            "ev": ev[:60], "d": _d, "shot": _d["shot"],
                            "votes": _d["fix_votes"],
                            "layer": _d.get("layer") or _lkey(r.get("layer"))})
                key = ev[:40]
                ev_map.setdefault(key, set()).add(k) if key else None
        if bad:
            out.append("")
            out.append("================ ①判定清单（每条附缺失与改法原文）================")
            bad.sort(key=lambda b: (str(b["unit"]), b["shot"], -b["votes"],
                                    COST_RANK.get(b["layer"], 9), str(b["id"])))
            _grp, _gorder = {}, []
            for b in bad:
                _g = (str(b["unit"]), b["shot"])
                if _g not in _grp:
                    _grp[_g] = []
                    _gorder.append(_g)
                _grp[_g].append(b)
            _unit_cur = None
            for _g in _gorder:
                if _g[0] != _unit_cur:
                    _unit_cur = _g[0]
                    out.append("  · %s" % _unit_cur)
                out.append("    %s" % _shot_head(_g[1]).strip())
                for b in _grp[_g]:
                    tag = ""
                    if b["ev"]:
                        same = [x for x in ev_map.get(b["ev"], set()) if x != b["id"]]
                        if same:
                            tag = " ［印证：与 %s 指向同一处］" % ",".join(sorted(same))
                    out.append("     - %s：%s%s" % (b["id"], b["miss"], tag))
                out.append("")
            out.append("================ ③清单解读（只列事实，不规定动作）================")
            out.append("  · 归并：按镜号（同镜相邻、镜号升序，无镜号排最后）；组内票数降序、")
            out.append("    同票按废片代价（L4/L5 > L3 > L8 > L6/L2/L1）")
            out.append("  · 每条列出：各遍判定序列、票数 k/N、判「不通过」各遍的缺失与改法原文")
            out.append("  · 票数只表示优先级；采纳由上级决定")
        facts = _layer_established_facts(ai_data)
        out.append("")
        out.append("================ ②信息穿透记录（写回同一文件「## 判据上下文」，传给下一层）================")
        out.extend(("  - " + f) for f in facts) if facts else out.append("  - （本层无通过项，无已定事实）")
        out.append("  改完运行：python step_run.py")
    else:
        out.append("")
        out.append("================ ③处理规则（本层只做正则）================")
        out.append("  · 硬错 = 0 → 直接 `python step_run.py` 进下一层")
        out.append("  · 硬错 > 0 → 逐条改到 0 再进；改动只落 ```text 提示词块")
        out.append("  · 本层没有 AI 建议，不存在印证裁决")
    return NL.join(out)


def _fix_of(v):
    """改法：优先用解析出的 fix；为空就从 raw 里再抠一次（「改法：「…」」）。"""
    f = (v.get("fix") or "").strip()
    if f:
        return f
    raw = v.get("raw") or ""
    m = re.search(r"改法[:：]\s*[「\"']?(.+?)[」\"']?\s*(?:$|\n)", raw, re.S)
    return m.group(1).strip() if m else ""

def _tok_total(t):
    """合计只认三值：input + cache_read + output。

    与 judge._fix_usage 同一口径；历史 json 里的 total_tokens 可能是上游假数
    （实测总量 32250 而分量之和 98532），显示时不采信，避免报告里三值自相矛盾。
    """
    t = t or {}
    return (int(t.get("input_tokens") or 0) + int(t.get("cache_read_tokens") or 0)
            + int(t.get("output_tokens") or 0))


def _verdict_tally(ai_data):
    """两个汇总口径一起算：多数判定怎么分 ／ 任一遍判「不通过」的条数。

    有这两个数，单元行与报告才不会再自相矛盾（旧输出：单元行写「不通过 0/40」，
    报告「二、AI 建议」却列了 5 条 —— 前者是多数判定，后者是任一遍）。
      · tally：按合并后的 verdict 计数（常态是 通过/不通过/不适用；
              另外 未判/未解析/分歧/摇摆 只在非零时出现）
      · any_fail：只要有一遍判「不通过」就算（票数只排优先级，不作采纳闸）
      · n：判据总条数（任一 count 的分母）
    """
    tally, any_fail, n = {}, 0, 0
    for r in (ai_data or {}).get("results", []):
        for iid, v in (r.get("items") or {}).items():
            n += 1
            vd = (v.get("verdict") or "未解析")
            tally[vd] = tally.get(vd, 0) + 1
            if vd == "未判":
                continue
            d = _pass_detail(v, iid, r.get("pass_results"), r.get("passes"),
                             layer=_item_layer(iid) or _lkey(r.get("layer")))
            if d["fix_votes"] >= 1:
                any_fail += 1
    return tally, any_fail, n


def _tally_text(tally, any_fail, n):
    """一行口径文案：多数判定 通过A/不通过B/不适用C ｜ 任一遍不通过 D/N。"""
    return ("多数判定 通过%d/不通过%d/不适用%d ｜ 任一遍不通过 %d/%d"
            % (tally.get("通过", 0), tally.get("不通过", 0), tally.get("不适用", 0),
               any_fail, n))


def build_report(path, regex_fails, regex_warns, regex_raw,
                 ai_data, elapsed, skipped, summaries=None):
    name = os.path.splitext(os.path.basename(path))[0]
    lines = []
    A = lines.append

    A("# 检查报告 · %s" % name)
    A("")
    A("> 稿子：`%s`" % os.path.abspath(path))
    A("> 生成：%s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    A("")

    # 总览
    n_items = sum(r.get("item_total", 0) for r in (ai_data or {}).get("results", []))
    ai_fails = []
    ai_na = []
    ai_bad = []
    ai_undecided = []
    ai_disagree = []
    ai_all = []
    _vt, _vf, _vn = _verdict_tally(ai_data)      # 多数判定 tally ／ 任一遍不通过 ／ 总条数
    bad_passes = _invalid_round(ai_data)
    for r in (ai_data or {}).get("results", []):
        for iid, v in r["items"].items():
            d0 = _pass_detail(v, iid, r.get("pass_results"), r.get("passes"),
                              layer=_item_layer(iid) or _lkey(r.get("layer")))
            rec = {"layer": r.get("layer"), "unit": r.get("file"),
                   "seg": r["seg"], "id": iid, "v": v,
                   "pass_results": r.get("pass_results") or [],
                   "passes": r.get("passes"), "layer_item": d0["layer"]}
            ai_all.append(rec)
            if v["verdict"] == "未判":
                ai_undecided.append(rec)
            elif d0["fix_votes"] >= 1:
                # 票数＝优先级，不是采纳闸：任一遍判不通过即列（报告与待改清单同口径）
                ai_fails.append(rec)
            elif v["verdict"] in ("分歧", "摇摆"):
                rec["disagree"] = v.get("pass_verdicts")
                ai_disagree.append(rec)
            elif not v["verdict"]:
                ai_bad.append(rec)
            else:
                ai_na.append(rec)

    # 被标签判据覆盖（同一 id 两边都判了且建议不同）：只按 id 认同一处，供总览单列计数
    _n_cover = 0
    try:
        import judge as _j
        _crows = [{"id": str(r["id"]),
                   "源于": r["v"].get("源于") or _src_of(r["id"]),
                   "verdict": r["v"].get("verdict"),
                   "fix": _flat(r["v"].get("fix") or ""),
                   "missing": _flat(r["v"].get("missing") or "")}
                  for r in ai_fails]
        _n_cover = sum(_j.source_conflicts(_crows).values())
    except Exception:
        _n_cover = 0

    A("## 总览")
    A("")
    A("| 项 | 数值 |")
    A("|---|---|")
    A("| 正则层硬错 | **%d 项** |" % len(regex_fails))
    A("| 正则层提示 | %d 项 |" % len(regex_warns))
    A("| AI 层判据 | %d 条 |" % n_items)
    _tier_rows, _seen_lk = [], set()
    for _r in (ai_data or {}).get("results", []):
        _lk = _lkey(_r.get("layer"))
        if not _lk or _lk in _seen_lk:
            continue
        _seen_lk.add(_lk)
        _tier_rows.append("%s：%s / %d 遍" % (
            _lk, _r.get("reasoning") or _tier_of(_lk) or "?",
            int(_r.get("passes") or 0)))
    if _tier_rows:
        A("| 档位 / 遍数 | %s |" % "；".join(_tier_rows))
    A("| AI 建议（不决定通过） | %d 条（%s） |"
      % (len(ai_fails), _tally_text(_vt, _vf, _vn)))
    A("| AI 建议 · 被标签判据覆盖 | %d 条（同一 id 两边相反时取标签判据） |" % _n_cover)
    A("| AI 层未解析 | %d 项 |" % len(ai_bad))
    A("| AI 层未判（有效票不足） | **%d 项** |" % len(ai_undecided))
    A("| AI 层有效遍不足的单元 | **%d 个** |" % len(bad_passes))
    A("| AI 层通过/不适用 | %d 项 |" % len(ai_na))
    A("| AI 层分歧(交整合) | %d 项 |" % len(ai_disagree))
    _tk = _tk_of(ai_data)
    # 只报 token（顺序 input / cache_read / output / reasoning / total）：单价随渠道变，报告不写金额
    if any(_tk.values()):
        A("| token 输入 | %d |" % _tk["input_tokens"])
        A("| token 缓存读（cache_read） | %d |" % _tk["cache_read_tokens"])
        A("| token 输出 | %d |" % _tk["output_tokens"])
        A("| token 推理 | %d |" % _tk["reasoning_tokens"])
        A("| token 合计 | **%d** |" % _tok_total(_tk))
        _lay_tk = {}
        for r in (ai_data or {}).get("results", []):
            _b = _lay_tk.setdefault(r.get("layer") or "?", dict.fromkeys(TK_KEYS, 0))
            _u = r.get("usage") or {}
            for _k in TK_KEYS:
                _b[_k] += int(_u.get(_k) or 0)
        for _lay, _b in _lay_tk.items():
            if any(_b.values()):
                A("| token · %s 小计 | 入 %d ／ 缓存 %d ／ 出 %d ／ 推理 %d ／ 合计 %d |"
                  % (_lay, _b["input_tokens"], _b["cache_read_tokens"], _b["output_tokens"],
                     _b["reasoning_tokens"], _tok_total(_b)))
    _res = (ai_data or {}).get("results", [])
    _wall = sum(float(r.get("wall_s") or 0) for r in _res)
    _acc = sum(float(r.get("elapsed_s") or 0) for r in _res)
    if _res and _wall > 0:
        A("| 耗时（墙钟） | %.1f 秒 |" % _wall)
        A("| 耗时（各遍累加） | %.1f 秒 |" % _acc)
    else:
        A("| 耗时 | %.1f 秒 |" % elapsed)
    try:
        _upn = (io.open(UPSTREAM_PATH, encoding="utf-8").read().strip()
                if os.path.exists(UPSTREAM_PATH) else "")
    except Exception:
        _upn = ""
    if _upn:
        A("| 上游上下文 | %d 字（已注入本层判据·辅助判断） |" % len(_upn))
    if skipped:
        A("| 跳过 | %s |" % "、".join(skipped))
    A("")

    # 有效遍不足（本轮作废：不写待改清单、不写已定、不改稿子）
    if bad_passes:
        A("## 〇、有效遍不足（本轮作废，产物未落盘）")
        A("")
        A("有效遍 < ceil(遍数/2) 的单元：这些遍的票已剔除，不参与多数票。")
        A("")
        for unit, pv, pe, npass in bad_passes:
            A("- %s：有效 %d/%d · pass_valid=%s · 空判定（每遍）= %s"
              % (unit, sum(1 for x in pv if x), npass,
                 "[" + ",".join("T" if x else "F" for x in pv) + "]",
                 "、".join("p%d=%s" % (i + 1, pe[i] if i < len(pe) else "?")
                          for i in range(npass))))
        A("")

    # 必改硬错（仅正则·决定能否通过）
    A("## 一、必改硬错（%d 项，仅正则·决定通过）" % len(regex_fails))
    A("")
    if regex_fails:
        for f in regex_fails:
            A("- %s" % f)
    else:
        A("无。")
    A("")

    # AI 建议（仅参考·不决定通过）：逐遍原话（只列判「不通过」的遍），按镜号归并
    if ai_fails:
        A("## 二、AI 建议（%d 条 ｜ %s，仅参考·不决定通过，改不改你定）"
          % (len(ai_fails), _tally_text(_vt, _vf, _vn)))
        A("")
        A("> 按镜号归并：同镜相邻、镜号升序，无镜号排最后；同镜内票数降序、同票按废片代价。")
        A("")
        _recs = []
        for rec in ai_fails:
            _d = _pass_detail(rec["v"], rec["id"], rec.get("pass_results"), rec.get("passes"))
            _d["shot"] = _shot_of(_d)
            _recs.append((rec, _d))
        _recs.sort(key=lambda x: (str(x[0]["layer"]), str(x[0]["unit"]), x[0]["seg"],
                                  x[1]["shot"], -x[1]["fix_votes"],
                                  COST_RANK.get(x[1].get("layer"), 9), str(x[0]["id"])))
        _blocks, _order = {}, []
        for _rec, _d in _recs:
            _key = "[%s] %s · 段%d" % (_rec["layer"], _rec["unit"], _rec["seg"])
            if _key not in _blocks:
                _blocks[_key] = []
                _order.append(_key)
            _blocks[_key].append((_rec, _d))
        for _key in _order:
            A("")
            A("**%s**" % _key)
            A("")
            _by_shot = {}
            for _rec, _d in _blocks[_key]:
                _by_shot.setdefault(_d["shot"], []).append((_rec, _d))
            for _shot in sorted(_by_shot):
                A("**%s**" % _shot_head(_shot).strip())
                A("")
                for rec, d in _by_shot[_shot]:
                    v = rec["v"]
                    A("- `%s`：%s ｜源于：%s"
                      % (rec["id"], _vote_line("不通过", d),
                         d.get("源于") or _src_of(rec["id"])))
                    if rec.get("disagree") is not None:
                        A("  - 两遍不一致：%s" % " / ".join(str(x) for x in rec["disagree"]))
                    for pno, txt in d["miss"]:
                        A("  - 缺[p%d]：%s" % (pno, txt))
                    for pno, txt in d["fix"]:
                        A("  - 改法[p%d]：%s" % (pno, txt))
                    if v["evidence"]:
                        A("  - 证据：「%s」" % v["evidence"][:200])
                A("")
        A("")

    # 分歧项（两遍不一致——正常，交整合判，不硬判必改）
    if ai_disagree:
        A("## 三、AI 分歧（%d 项，两遍不一致，交整合参考）" % len(ai_disagree))
        A("")
        for rec in sorted(ai_disagree, key=lambda x: (str(x["layer"]), str(x["unit"]), x["seg"])):
            A("- [%s] %s 段%d `%s`：各遍 %s"
              % (rec["layer"], rec["unit"], rec["seg"], rec["id"],
                 "/".join(str(x) for x in (rec["v"].get("pass_verdicts") or []))))
            if rec["v"].get("missing"):
                A("  - 缺失：%s" % rec["v"]["missing"])
                _fx2 = _fix_of(rec["v"])
                if _fx2:
                    A("  - 改法：%s" % _fx2)
        A("")

    # 整合修改单（N+1：读前几遍结果，出高优先/可选）
    if summaries:
        A("## 四、AI 整合建议（N+1，基于前几遍结果，仅供参考）")
        A("")
        for lk, txt in summaries.items():
            A("### %s" % lk)
            A("")
            A((txt or "（无输出）").strip())
            A("")

    # 提示项
    A("## 五、提示项（%d 项）" % len(regex_warns))
    A("")
    if regex_warns:
        for w in regex_warns:
            A("- %s" % w)
    else:
        A("无。")
    A("")

    # 未解析
    if ai_bad:
        A("## 六、未解析（%d 项，需人工看）" % len(ai_bad))
        A("")
        for rec in ai_bad:
            A("- [%s] %s 段%d `%s`：%s"
              % (rec["layer"], rec["unit"], rec["seg"], rec["id"],
                 rec["v"].get("parse_error") or "无判定"))
        A("")

    # 未判（有效票不足：不放行、不进待改清单/待核区）
    if ai_undecided:
        A("## 六·补、未判（%d 项，有效票不足，不进待改/待核）" % len(ai_undecided))
        A("")
        for rec in ai_undecided:
            A("- [%s] %s 段%d `%s`：有效票 %s，各遍 %s"
              % (rec["layer"], rec["unit"], rec["seg"], rec["id"],
                 rec["v"].get("agree") or "?",
                 "/".join(str(x) or "空" for x in (rec["v"].get("pass_verdicts") or []))))
        A("")

    # 不适用
    if ai_na:
        A("## 七、通过/不适用（%d 项）" % len(ai_na))
        A("")
        ok = [r for r in ai_na if r["v"]["verdict"] == "通过"]
        na = [r for r in ai_na if r["v"]["verdict"] == "不适用"]
        if ok:
            A("**通过 %d**：%s" % (len(ok), "、".join("%s(段%d)" % (r["id"], r["seg"]) for r in ok)))
            A("")
        if na:
            A("**不适用 %d**：%s" % (len(na), "、".join("%s(段%d)" % (r["id"], r["seg"]) for r in na)))
            A("")

    # 附：正则层原文
    A("---")
    A("")
    A("## 附：正则层原始输出")
    A("")
    A("```")
    A(regex_raw.strip()[:6000])
    A("```")
    return "\n".join(lines), {
        "regex_fails": len(regex_fails), "ai_fails": len(ai_fails),
        "ai_items": n_items, "tokens": _tk, "elapsed": elapsed,
        "wall_s": _wall, "acc_s": _acc,
        "tally": _vt, "any_fail": _vf, "ai_total": _vn,
    }


PRESETS = {
    # 层: 遍数；integrate: 两遍的层是否跑一次整合
    "default":  {"layers": {"L1": 1, "L2": 1, "L3": 2, "L4": 2, "L5": 2, "L6": 1, "L8": 1},
                 "integrate": True},
    "fast":     {"layers": {"L1": 1, "L2": 1, "L3": 1, "L4": 1, "L5": 1, "L6": 1, "L8": 1},
                 "integrate": False},
    "full":     {"layers": {"L1": 2, "L2": 2, "L3": 2, "L4": 2, "L5": 2, "L6": 2, "L8": 1},
                 "integrate": True},
    "critical": {"layers": {"L1": 0, "L2": 0, "L3": 0, "L4": 2, "L5": 2, "L6": 0, "L8": 1},
                 "integrate": True},
}
LAYER_KEYS = ["L0", "L1", "L2", "L3", "L4", "L5", "L6", "L8", "A", "B", "C"]
# 合法层名（--layers 的取值域）。L0/L7 是纯正则层，没有 AI 单元，但仍是合法层名。
LAYER_CHOICES = ["L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7", "L8", "A", "B", "C"]


def parse_layers_arg(raw):
    """解析 --layers 的值，返回层名列表；含未知层名就打印参数错并 SystemExit(2)。

    为什么必须校验：`--layers ABC` 以前被原样当成一个叫 "ABC" 的层，
    匹配不上任何单元 → 出空计划、exit 0（静默通过，最坏的一种失败）。
    规则照原实现：逗号分隔、去空白、转大写；**不做连写拆分**
    （`ABC` 是未知层名，不是 A/B/C 三个 —— 猜用户意图同样会静默跑错）。
    plan 与真跑共用这一个解析口。
    """
    names = [x.strip().upper() for x in (raw or "").split(",") if x.strip()]
    bad = [x for x in names if x not in LAYER_CHOICES]
    if bad:
        print("【参数错】未知层名：%s。可用：%s（逗号分隔）"
              % (",".join(bad), ",".join(LAYER_CHOICES)))
        raise SystemExit(2)
    return names


# 三包（A/B/C）每包遍数：
#   A/C 是二值核对类（判「有没有」），单遍有随机噪声，靠多遍压；
#   B 是跨镜推理类（判「连不连得起来」），差距是系统性的，靠换 high 档，多遍补不了。
# 与 PRESETS["fast"]["layers"] 分开放，是为了让 fast 档「每层单遍」的不变式保持不变。
PACK_PASSES = {"A": 5, "B": 1, "C": 5}
# 只报 token，不报钱：单价随渠道（官方 / 中转 / 包月）变，工具不内置单价、不算 $。
# 报告与终端只写 token 明细，顺序：input / cache_read / output / reasoning / total。
TK_KEYS = ("input_tokens", "cache_read_tokens", "output_tokens", "reasoning_tokens", "total_tokens")


def _tok(v):
    """token 展示：None → —（无历史），否则千分位整数。"""
    return "—" if v is None else "{:,}".format(int(v))


def _tk_of(ai_data):
    """把一批结果的 usage 加成一层 token 合计（只留 token，不带金额）。"""
    t = dict.fromkeys(TK_KEYS, 0)
    for r in (ai_data or {}).get("results", []):
        u = r.get("usage") or {}
        for k in TK_KEYS:
            t[k] += int(u.get(k) or 0)
    return t


def last_layer_tokens():
    """上次同层实测 token：扫 out/units_*.json（mtime 新→旧），按 results[].layer 取最近一条。

    返回 {layer: {in, out, passes, segs, src}}。in/out 是该次跑完的总数，
    passes = 该次跑的遍数、segs = 该次跑的段数 —— 估算时先折成「单段单遍」，再乘本遍数×本段数。
    """
    hist = {}
    try:
        cands = sorted(glob.glob(os.path.join(OUT_DIR, "units_*.json")),
                       key=os.path.getmtime, reverse=True)
    except Exception:
        return hist
    for p in cands:
        try:
            d = json.load(io.open(p, encoding="utf-8"))
        except Exception:
            continue
        for r in d.get("results") or []:
            lay = (r.get("layer") or "").strip()
            u = r.get("usage") or {}
            if not lay or lay in hist or not u:
                continue
            ti, to = int(u.get("input_tokens") or 0), int(u.get("output_tokens") or 0)
            if not (ti or to):
                continue
            hist[lay] = {"in": ti, "out": to,
                         "passes": int(r.get("passes") or 1),
                         "segs": len({x.get("seg") for x in d.get("results") or []
                                      if (x.get("layer") or "").strip() == lay}) or 1,
                         "src": os.path.basename(p)}
    return hist

# 跑前清单（--intake）：只列 写作产出规格.md §一 的四样（推不出来、必须给）；
# §二 的五样（光/机位/运镜/表情/幅度）后面检查层能推，不在这里要。范围最小。
INTAKE = """【整理原始信息 · 内容提示（给主代理；不是检查、不生成稿）】
依据 docs/写作产出规格.md §一，这四样推不出来，原始信息里要有：
  1. 谁在场：几个人、各是谁、彼此什么关系
  2. 说什么：台词原文 + 谁说 + 什么情绪
  3. 有什么道具：清单 + 谁拿着 + 哪只手 + 起始位置
  4. 发生什么事：按时间顺序的事件链
其余（光/机位/运镜/表情/幅度，§二）后面检查层能从这四样推，这里不给。
范围越小越好：只把这四样讲清，缺的具体项做最小补充，别为凑而多写。"""

# 条件单元：只有稿子满足条件才真跑，计划里标出来
CONDITIONAL = {
    "fight_only": "仅打斗",
    "toon_style": "仅三渲二",
    "speed_check": "仅高速段",
    "has_dialogue": "需有台词",
    "has_cut": "需有切点",
    "has_multi_shot": "需多镜",
}


def _is_live_unit(path):
    """当前规则集下的活单元：判据在 ruleset_loader.is_live_unit（备份目录、sub/、根上散放 yaml 都不算）。"""
    return rl.is_live_unit(path, rules_dir())


def load_unit_meta():
    """读出当前规则集下所有单元的元信息（含 packs/ 的 A/B/C）。

    判据数从 ruleset_loader 的去重条目算：`A+B` 叠加时同 id 同内容只算一次，
    所以两种口径（按层 L1–L8、按包 A/B/C）都等于同一批判据的总数。
    规则集里只有 packs/、没有 L*/ 源文件时（自检临时集、只交付三包的风格包），
    退回包内条目数 —— 否则会读成 0 条、计划看起来像没判据。
    """
    dirs = rules_dirs()
    try:
        items, _meta = rl.load(ruleset_spec())
    except rl.RulesetError as e:
        print("【参数错】%s" % e)
        return []
    per_layer = {}
    for it in items:
        _k = _lkey(it.get("layer"))
        per_layer[_k] = per_layer.get(_k, 0) + 1

    out, seen = [], set()
    for _root, path in rl.unit_files(dirs):
        d = rl.read_doc(path)
        if not d:
            continue
        layer = d.get("layer") or ""
        key = layer.split()[0] if layer else "?"
        members = d.get("members") or [key]
        n = sum(per_layer.get(m, 0) for m in members)
        if not n:
            n = len(d.get("items") or d.get("rules") or [])
        name = d.get("unit") or os.path.splitext(os.path.basename(path))[0]
        if (key, name) in seen:      # 叠加集里同名的同一单元：只留一行（条目已去重）
            continue
        seen.add((key, name))
        out.append({
            "key": key, "layer": layer, "name": name,
            "items": n,
            "applies_if": d.get("applies_if", "always"),
        })
    return out


def build_plan(meta, layers, passes_override, seg_count, integrate, preset, hist=None):
    """返回 (rows, total_calls)。rows 里带 est_in / est_out（上次同层实测折成本次遍数×段数）。"""
    rows, total = [], 0
    by_layer = {}
    for u in meta:
        if layers and u["key"] not in layers:
            continue
        by_layer.setdefault(u["key"], []).append(u)

    p = PRESETS.get(preset or "default", PRESETS["default"])
    base = dict(p["layers"])
    base.update(PACK_PASSES)   # 三包遍数：A=5，B=1，C=5
    do_integ = integrate if integrate else p["integrate"]
    for key in LAYER_KEYS:
        if key not in by_layer:
            continue
        us = by_layer[key]
        n = passes_override if passes_override else base.get(key, 1)
        if n == 0:
            continue
        fixed = [u for u in us if u["applies_if"] == "always"]
        cond = [u for u in us if u["applies_if"] != "always"]
        judge_fixed = len(fixed) * seg_count * n
        judge_cond = len(cond) * seg_count * n
        integ = 1 if (do_integ and n >= 2) else 0
        h = (hist or {}).get(us[0]["layer"])
        est_in = est_out = None
        if h:
            # 上次实测 ÷ 上次遍数 ÷ 上次段数 = 单段单遍基准；再乘本次遍数 × 本次段数
            per = max(int(h.get("passes") or 1), 1) * max(int(h.get("segs") or 1), 1)
            est_in = int(round(float(h["in"]) / per * n * seg_count))
            est_out = int(round(float(h["out"]) / per * n * seg_count))
        rows.append({"layer": us[0]["layer"], "units": [u["name"] for u in us],
                     "items": sum(u["items"] for u in us), "passes": n,
                     "judge": judge_fixed + judge_cond,
                     "judge_fixed": judge_fixed, "judge_cond": judge_cond,
                     "integrate": integ,
                     "est_in": est_in, "est_out": est_out,
                     "est_src": (h or {}).get("src", ""),
                     "cond_names": ["%s(%s)" % (u["name"], CONDITIONAL.get(u["applies_if"], ""))
                                    for u in cond]})
        total += judge_fixed + judge_cond   # 整合层（N+1）当前流程未接入，不计入调用数
    return rows, total


def print_plan(path, rows, total_calls, seg_count, workers, preset, layers_arg=None):
    print("========== 执行计划 ==========")
    print("稿子：%s（%d 段）   方案：%s   规则集：%s"
          % (os.path.basename(path), seg_count, preset or "default", ruleset_name()))
    print()
    print("%-11s %-7s %-24s %-5s %-4s %-5s %-5s %-5s %-9s %s" % (
        "层", "档位", "单元（同层并行）", "判据", "遍数", "必跑", "条件", "整合", "估入tok", "估出tok"))
    print("-" * 100)
    for r in rows:
        print("%-11s %-7s %-24s %-5d %-4d %-5d %-5d %-5s %-9s %s" % (
            r["layer"][:11], _tier_of(r["layer"]) or "?",
            " ∥ ".join(r["units"])[:24], r["items"], r["passes"],
            r["judge_fixed"], r["judge_cond"], ("1 次" if r["integrate"] else "—"),
            _tok(r.get("est_in")), _tok(r.get("est_out"))))
    cond_all = [c for r in rows for c in r["cond_names"]]
    if cond_all:
        print("\n条件单元（不满足条件时不跑，实际次数会更少）：")
        print("  " + "、".join(cond_all))
    print("-" * 100)
    # 合计分行：本次路线只跑 A/B/C（L0/L7 是 $0 正则层，不发 AI 请求）；
    # 老层 L1–L8 是三包的规则来源，路线里不单独跑 —— 混进一个总数会让人以为要跑 18 次。
    def _row_calls(r):
        return r["judge_fixed"] + r["judge_cond"]   # 整合层 N+1 不计入（未接入）
    _by_key = {}
    for r in rows:
        _k = r["layer"].split()[0]
        _by_key[_k] = _by_key.get(_k, 0) + _row_calls(r)
    _pack_calls = sum(_by_key.get(k, 0) for k in ("A", "B", "C"))
    _old_calls = sum(v for k, v in _by_key.items() if k.startswith("L"))
    print("A/B/C 合计：%d 次调用（A %d + B %d + C %d）"
          % (_pack_calls, _by_key.get("A", 0), _by_key.get("B", 0), _by_key.get("C", 0)))
    print("老层 L1–L8 合计：%d 次（%s）"
          % (_old_calls,
             ("本次路线 %s" % layers_arg.upper()) if layers_arg
             else "本次路线 L0,A,B,C,L7 不含"))
    print("（整合层 N+1 当前流程未接入，不计入）")
    _route_calls = total_calls if layers_arg else _pack_calls
    _has = [r for r in rows if r.get("est_in") is not None]
    _miss = [r["layer"].split()[0] for r in rows if r.get("est_in") is None]
    if _has:
        print("预计 token：输入 %s ／ 输出 %s%s"
              % (_tok(sum(r["est_in"] for r in _has)), _tok(sum(r["est_out"] for r in _has)),
                 "（缺历史：%s，记 —）" % "、".join(_miss) if _miss else ""))
    else:
        print("预计 token：输入 — ／ 输出 —（out/ 里没有同层历史，先跑一次才有基准）")
    print("并发 %d，约 %.0f 分钟" % (workers, max(1.0, _route_calls * 40.0 / max(workers, 1) / 60)))
    print()
    print("※ 预计 token = 上次同层实测（out/units_*.json 里最近一份）÷ 上次遍数 ÷ 上次段数"
          " × 本次遍数 × 本次段数。")
    print("※ token 数为实测基准估；单价按你自己的渠道换算。")
    print()
    print("※ 跑两遍时脚本只能对同一份稿跑两遍（看判定一致性）。")
    print("  真正的「问两次改两次」要分两次命令，中间你改稿。")


def cmd_plan(args):
    meta = load_unit_meta()
    if not meta:
        print("读不到规则集 %s 的单元，请检查目录（%s）" % (ruleset_name(), rules_dir()))
        return 2
    raw = io.open(args.file, encoding="utf-8").read()
    seg_count = max(len([b for b in re.findall(r"```text\n(.*?)\n```", raw, re.S)
                         if "detailed_description" in b]), 1)
    if getattr(args, "seg", None):
        seg_count = 1
    layers = parse_layers_arg(args.layers) if args.layers else None
    rows, calls = build_plan(meta, layers, args.passes, seg_count,
                             args.integrate, args.preset, hist=last_layer_tokens())
    print_plan(args.file, rows, calls, seg_count, args.workers, args.preset,
               layers_arg=args.layers)
    return 0


def main():
    ap = argparse.ArgumentParser(description="全流程检查入口：正则层 + AI 单元层")
    ap.add_argument("--file", help="提示词文件（--intake 时可为空）")
    ap.add_argument("--intake", action="store_true", help="打印跑前必要信息清单后退出")
    ap.add_argument("--skip-regex", action="store_true", help="跳过正则层")
    ap.add_argument("--skip-ai", action="store_true", help="跳过 AI 层（免费）")
    ap.add_argument("--unit", help="只跑一个 AI 单元")
    ap.add_argument("--units", help="跑指定几个单元，逗号分隔")
    ap.add_argument("--layers", help="只跑指定层，如 L3,L4,L5")
    ap.add_argument("--passes", type=int, help="跑几遍（覆盖 preset 的遍数）")
    ap.add_argument("--integrate", action="store_true", help="两遍的层跑一次整合出修改单")
    ap.add_argument("--preset", default="fast", choices=list(PRESETS.keys()),
                    help="内置方案：default/fast/full/critical")
    ap.add_argument("--plan", action="store_true", help="只打印计划，不执行")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--reasoning", default="",
                    help="按包覆盖推理档位，如 B=high,C=medium（低于 PROMPTGATE_REASONING，高于 PACK_REASONING）")
    ap.add_argument("--ruleset", default=None,
                    help="规则集名/路径（如 rulesets/v0.1_antidestroy、v0.1_antidestroy 或绝对路径；默认 rulesets/v0.1_antidestroy，也可用 PROMPTGATE_RULESET）")
    ap.add_argument("--source-file", default="", help="作者原话/原始信息文件（素材真值，只作判据参考，不当稿子检查）")
    ap.add_argument("--seg", type=int, help="只跑第 N 段（1 起）")
    ap.add_argument("--whole", action="store_true",
                    help="整条判：所有段拼成一条，每个单元只发 1 次")
    ap.add_argument("--no-default-unit", action="store_true",
                    help="正则层不要 --allow-single")
    ap.add_argument("--rerun", action="store_true",
                    help="允许重跑已跑过的层（人工决定用；逐层流程禁止子代理使用）")
    args = ap.parse_args()

    # 规则集解析（--ruleset > PROMPTGATE_RULESET > 默认集）：写进 env（`A+B` 原样保留），
    # 本进程与子进程（judge）按同一个 spec 串解析出同一串目录
    if getattr(args, "ruleset", None):
        try:
            rl.set_dirs(args.ruleset)      # 名字/路径错在这里就 exit 2，不等到跑
        except rl.RulesetError as e:
            print("【参数错】%s" % e)
            return 2
        os.environ["PROMPTGATE_RULESET"] = args.ruleset.strip()

    # 按包覆盖推理档位（--reasoning B=high,C=medium）：并进 env，本进程（_tier_of）与子进程 judge 同一套解析
    if getattr(args, "reasoning", ""):
        try:
            import judge as _jr
            if not _jr.set_reasoning_map(args.reasoning):
                print("【参数错】--reasoning 应写成 B=high,C=medium（可用档位：%s）"
                      % "/".join(_jr.VALID_REASONING))
                return 2
        except ImportError:
            print("【参数错】--reasoning 需要 judge.py 在同目录")
            return 2

    # 参数闸（先于所有闸门）：--layers 有未知层名直接 exit 2。
    # plan 与真跑都走这里，不再「匹配不上就出空计划 exit 0」。
    if args.layers:
        parse_layers_arg(args.layers)

    # 闸门：pipeline 禁止直接运行，只能由 step_run 带一次性 run token 调用（--plan / --intake 预览例外）
    if not (args.plan or getattr(args, "intake", False)):
        _tok = os.environ.get("PROMPTGATE_RUN_TOKEN", "")
        _tf = os.path.join(HERE, "_run_token")
        _ok = False
        if _tok and os.path.exists(_tf):
            try:
                _ok = io.open(_tf, encoding="utf-8").read().strip() == _tok
            except Exception:
                _ok = False
        if not _ok:
            print("【铁律·拒跑】pipeline 只能由 step_run 启动（缺有效 run token）。直连、手设 PROMPTGATE_VIA_STEP 一律拒绝。")
            print("        唯一入口：python step_run.py --file <稿> --layers L1[,...]")
            return 2

    if getattr(args, "intake", False):
        print(INTAKE)
        return 0
    if not args.file:
        print("用法: python pipeline.py --file <稿.md> [...]  或  --intake 看跑前清单")
        return 2
    if not os.path.exists(args.file):
        print("找不到文件：%s" % args.file)
        return 2

    if args.plan:
        return cmd_plan(args)

    t0 = time.time()
    os.makedirs(REPORTS_DIR, exist_ok=True)
    skipped = []
    summaries = {}
    regex_fails, regex_warns, regex_raw = [], [], ""

    print("【跑前提示】原始信息应含四样：谁在场/说什么/有什么道具/发生什么事；光/机位等后面层推（--intake 看详细）。")

    # ── 正则层 ──
    _lay = (args.layers or "").strip().upper()
    _REGEX_ONLY = {"L0": "format", "L7": "syntax"}   # 只做正则、没有 AI 单元的层
    _only_l0 = _lay in _REGEX_ONLY
    if args.skip_regex:
        skipped.append("正则层")
        print("[1/2] 跳过正则层")
    elif _only_l0:
        print("[%s 正则层] 只跑正则（不跑 AI）…" % _lay)
        regex_fails, regex_warns, regex_raw, rc = run_regex(
            args.file, allow_single=not args.no_default_unit, layers=_REGEX_ONLY[_lay])
        print("      硬错 %d 项，提示 %d 项" % (len(regex_fails), len(regex_warns)))
    else:
        print("[1/2] 跑正则层…")
        regex_fails, regex_warns, regex_raw, rc = run_regex(
            args.file, allow_single=not args.no_default_unit)
        print("      硬错 %d 项，提示 %d 项" % (len(regex_fails), len(regex_warns)))

    # ── AI 层 ──
    ai_data = None
    bad_passes = []      # 有效遍 < 半数 → rc=7，不落盘任何产物
    if _only_l0:
        skipped.append("AI 层（%s 只跑正则）" % _lay)
        print("[2/2] %s 只做正则验证，跳过 AI 层" % _lay)
    elif args.skip_ai:
        skipped.append("AI 层")
        print("[2/2] 跳过 AI 层")
    else:
        units = None
        if args.units:
            units = [u.strip() for u in args.units.split(",") if u.strip()]
        elif args.unit:
            units = [args.unit]
        elif args.layers:
            want = parse_layers_arg(args.layers)   # 已过参数闸；这里只取解析结果
            if len(want) > 1:
                print("【铁律·拒跑】pipeline 一次只准跑 1 层（防「判完没改就跑下一步」）——多层请走 step_run 逐层。你传了：%s" % args.layers)
                return 2
            meta = load_unit_meta()
            units = [u["name"] for u in meta if u["key"] in want]
            if not units:
                print("      !! 没匹配到层 %s 的单元" % args.layers)
                return 2
        else:
            print("【铁律·拒跑】必须指定单一层（--layers Lx）或 --unit；不许不传层一次全跑（走 step_run）。")
            return 2
        preset = PRESETS.get(args.preset or "fast", PRESETS["fast"])
        lp = dict(preset["layers"])
        lp.update(PACK_PASSES)   # 三包遍数：A=5，B=1，C=5（多遍只为票数排序，判不通过全进清单）
        if args.passes:
            lp = {k: args.passes for k in lp}
        pass_map = ",".join("%s:%d" % (k, v) for k, v in lp.items())
        print("[2/2] 跑 AI 单元层…%s" % ("（只跑 %s）" % ",".join(units) if units else ""))
        print("     遍数：%s" % pass_map)
        _tg = ["%s=%s(%d 遍)" % (k, _tier_of(k) or "?", v)
               for k, v in lp.items() if k in ("A", "B", "C")]
        if _tg:
            print("     档位：%s" % "  ".join(_tg))
        # 同层只跑一次：第二次默认拒（防子代理自发重跑）；重跑须显式 --rerun（人工决定）
        _lkey = os.path.abspath(args.file) + "|" + ((args.layers or "ALL").upper())
        _led = _load_ledger()
        if _led.get(_lkey, 0) >= 1 and not args.rerun:
            print("【拒跑·已跑过】%s 已跑过 %d 次；重跑须显式 --rerun（防自发重跑，重跑交人）"
                  % (args.layers or "全部层", _led[_lkey]))
            return 4
        _led[_lkey] = _led.get(_lkey, 0) + 1
        _save_ledger(_led)
        ai_data, _ = run_ai(args.file, units, args.workers, args.seg, args.whole,
                            pass_map=pass_map, upstream_file=UPSTREAM_PATH,
                            source_file=getattr(args, "source_file", "") or "")
        if ai_data:
            bad_passes = _invalid_round(ai_data)
            if bad_passes:
                # 坏跑：不整合、不写待改清单、不写【已定】、不改稿子；报告留着追因，rc=7
                print("")
                print("!! 【本轮作废】有效遍 < ceil(遍数/2)：不跑整合、不写待改清单、不写【已定】、不改稿子")
                for _u, _pv, _pe, _np in bad_passes:
                    print("   - %s：有效 %d/%d  pass_valid=%s  空判定=%s"
                          % (_u, sum(1 for x in _pv if x), _np,
                             "[" + ",".join("T" if x else "F" for x in _pv) + "]",
                             "、".join("p%d=%s" % (i + 1, _pe[i] if i < len(_pe) else "?")
                                      for i in range(_np))))
            else:
                # 整合（N+1）：对跑两遍的层，读前几遍结果发 1 次 AI 请求出修改单
                lay2 = [k for k, v in lp.items() if v >= 2]
                res0 = ai_data.get("results", [])
                if lay2 and res0:
                    os.makedirs(OUT_DIR, exist_ok=True)
                    comb = os.path.join(OUT_DIR, "_combined_%s.json" % time.strftime("%Y%m%d_%H%M%S"))
                    io.open(comb, "w", encoding="utf-8").write(
                        json.dumps({"results": res0}, ensure_ascii=False))
                    for lk in lay2:
                        if not any((r.get("layer") or "").startswith(lk) for r in res0):
                            continue
                        print("     整合 %s（第 N+1 次请求）…" % lk)
                        rr = subprocess.run(
                            [sys.executable, JUDGE, "summary-unit", "--infile", comb, "--layer", lk],
                            capture_output=True, text=True, encoding="utf-8", errors="replace",
                            timeout=600)
                        summaries[lk] = (rr.stdout or "").strip()
                        if rr.returncode != 0 or not summaries[lk]:
                            print("       !! 整合 %s 失败：%s" % (lk, (rr.stderr or rr.stdout or "")[:200]))
        else:
            print("      !! AI 层没产出结果")

        # 脚本自动把本层「已定」写进上游（不靠 agent 手写，agent 会漏）
        # 坏跑一律不落盘产物：没判完的层不许把「已定」和待改清单写进稿子。
        if ai_data and not bad_passes:
            _auto_write_upstream(args.layers or "层", ai_data, args.file)
            _write_todo(args.layers or "层", ai_data, args.file)

    elapsed = time.time() - t0
    body, stat = build_report(args.file, regex_fails, regex_warns, regex_raw,
                              ai_data, elapsed, skipped, summaries=summaries)

    name = os.path.splitext(os.path.basename(args.file))[0]
    base = os.path.join(REPORTS_DIR, "检查报告_%s_%s"
                        % (name, time.strftime("%Y%m%d_%H%M%S")))
    out = _unique_path(base, ".md")
    io.open(out, "w", encoding="utf-8").write(body)

    print("\n================ 结论 ================")
    _w = stat.get("wall_s") or stat["elapsed"]
    _t = stat.get("tokens") or {}
    print("正则硬错 %d ｜ AI 建议 %d ｜ 判据 %d ｜ %s"
          " ｜ token 入 %d ／ 缓存 %d ／ 出 %d ／ 推理 %d ／ 合计 %d"
          " ｜ 墙钟 %.1f 秒（各遍累加 %.1f 秒）"
          % (stat["regex_fails"], stat["ai_fails"], stat["ai_items"],
             _tally_text(stat.get("tally") or {}, stat.get("any_fail") or 0,
                         stat.get("ai_total") or 0),
             _t.get("input_tokens", 0), _t.get("cache_read_tokens", 0),
             _t.get("output_tokens", 0), _t.get("reasoning_tokens", 0),
             _tok_total(_t), _w, stat.get("acc_s") or 0))
    print("报告：%s" % out)

    if bad_passes:
        print("")
        print("【本轮作废·rc=7】有效遍不足半数（ceil(N/2)）：报告只作追因，未写待改清单、"
              "未写【%s 已定】、稿子未改动。重跑本层：python step_run.py --rerun"
              % (args.layers or "层"))
        return 7

    # ── 返回结果附带指令：脚本直接从 AI 结果生成"下一步要干什么"并输出（不让 agent 看结果判断）──
    _nxt = _next_instructions_text(args.layers or "层", ai_data, regex_fails)
    if _nxt:
        print(_nxt)

    return 0 if (stat["regex_fails"] + stat["ai_fails"]) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())