# -*- coding: utf-8 -*-
"""自检：新版（试验副本）全部不变式。$0，不调 AI。退出码 0 = 全过。"""
import io
import os
import re
import sys
import json
import glob
import ast
import subprocess
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))  # 不再硬编码：母版/试验目录各自指向自己
os.chdir(ROOT)
sys.path.insert(0, ROOT)

import ruleset_loader as rl

# 默认规则集：只问 META 的 default: true，不在自检里写死某一版。
# 多个 default / 解析失败与命令行同一口径：打印【参数错】后 exit 2，不出 traceback。
try:
    RS = os.path.relpath(rl.default_set(), ROOT).replace("\\", "/")
except rl.RulesetError as e:
    print("【参数错】%s" % e)
    sys.exit(2)

fails = []


def check(name, cond, detail=""):
    print("  %s %-46s %s" % ("✓" if cond else "✗", name, detail))
    if not cond:
        fails.append(name)


print("========== 新版自检（$0）==========")

# 1 层序：三包（A 事实 / B 拍摄 / C 语法）+ 两道 $0
import step_run
order = step_run.DEFAULT_LAYERS.split(",")
check("层序 = L0,A,B,C,L7", order == ["L0", "A", "B", "C", "L7"], "→".join(order))
check("AI 调用 = 3 次（与小层无关）", len([x for x in order if x not in step_run.REGEX_ONLY]) == 3)

# 1b 三包与源同步（漂移即失败）
import build_packs
import hashlib as _hl
_want = build_packs.build(dry=True, ruleset=RS)
_made_counts = dict(build_packs.LAST_COUNTS)     # 同一函数按母体现算的包计数
_drift = []
for _pid, _txt in _want.items():
    _disk = io.open(RS + "/packs/%s.yaml" % _pid, encoding="utf-8").read()
    if _hl.sha256(_txt.encode("utf-8")).hexdigest() != _hl.sha256(_disk.encode("utf-8")).hexdigest():
        _drift.append(_pid)
check("packs 与成员层逐字节同步（漂移会失败）", not _drift,
      "漂移：%s（请跑 build_packs.py）" % "、".join(_drift) if _drift else "A/B/C 一致")

# 2 档位：默认 fast；default 保留作全量质量验证
src = io.open("step_run.py", encoding="utf-8").read()
check("默认档 = fast", 'add_argument("--preset", default="fast"' in src)
import pipeline as _pl
_f, _d = _pl.PRESETS["fast"], _pl.PRESETS["default"]
check("fast 档 = 每层单遍、不整合", all(v == 1 for v in _f["layers"].values()) and _f["integrate"] is False)
check("default 档 = 2 遍 + 整合（全量验证用）",
      _d["layers"]["L3"] == 2 and _d["layers"]["L4"] == 2 and _d["integrate"] is True)

# 3 输出契约：全部单元都不要证据原文
bad_of = []
for f in glob.glob(RS + "/*/*.yaml"):
    if any(x in f for x in ("_bak", "_已合并", "_旧版")):
        continue
    d = yaml.safe_load(io.open(f, encoding="utf-8")) or {}
    of = d.get("output_format") or ""
    if "证据：" in of or "证据: " in of:
        bad_of.append(os.path.basename(f))
check("所有单元 output_format 已去掉「证据原文」", not bad_of, "残留：" + ",".join(bad_of) if bad_of else "")

# 4 小层包齐全（仍作为规则库存在，只是不再单独跑）
PACKS = {"武戏": 21, "配乐": 8, "群像": 2, "续段": 3}
import judge
for name, n in PACKS.items():
    d = judge.load_unit(name)
    check("小层规则库 %s = %d 条" % (name, n), len(d.get("items") or []) == n,
          "owner 分布=" + str({it.get("owner") for it in (d.get("items") or [])}))
check("每条小层规则都有 owner", all(
    it.get("owner") for name in PACKS for it in (judge.load_unit(name).get("items") or [])))

# 5 小层包不进 judge --all
check("judge --all 跳过 SUB 层", 'startswith("SUB")' in io.open("judge.py", encoding="utf-8").read())

# 5b 单元清单：老层 7 个 + 三包 3 个 = 10，且不许混进任何 `_` 开头的目录
#    （只排 `_已合并`/`_旧版` 时 `_bak_…/` 会被当活规则：L1–L8 每层两份、--plan 25 次）
_uf = judge.all_unit_files()
_urel = [os.path.relpath(_p, RS).replace("\\", "/") for _p in _uf]
_u_dirs = sorted({_x.split("/")[0] for _x in _urel if "/" in _x})
_u_old = sorted(_d.split("_")[0] for _d in _u_dirs if _d.startswith("L"))
_u_pack = sorted(os.path.splitext(os.path.basename(_x))[0]
                 for _x in _urel if _x.startswith("packs/"))
_u_under = [_x for _x in _urel if any(_s.startswith("_") for _s in _x.split("/"))]
check("all_unit_files = 7 老层 + 3 包（10 个），无 `_` 开头目录",
      len(_uf) == 10 and _u_old == ["L1", "L2", "L3", "L4", "L5", "L6", "L8"]
      and _u_pack == ["A", "B", "C"] and not _u_under,
      "%d 个：%s%s" % (len(_uf),
                       "、".join(os.path.splitext(os.path.basename(_x))[0] for _x in _uf),
                       ("；混入：" + "、".join(_u_under)) if _u_under else ""))


# 6 小层并入所属包：条数随标签增长（调用次数不变）
def counts(tags):
    os.environ["PROMPTGATE_SUB_TAGS"] = tags
    judge._SUB_CACHE.clear()
    out = {}
    for f in glob.glob(RS + "/packs/*.yaml"):
        d = yaml.safe_load(io.open(f, encoding="utf-8"))
        k = (d.get("layer") or "").split()[0]
        out[k] = out.get(k, 0) + len(judge.unit_items(d))
    return out

c0, c1, c2 = counts(""), counts("武戏"), counts("武戏,配乐")
# 期望值实算：从母体（L*/ 活条目）按层归包，不读 packs，避免与 counts() 同源
_exp0 = {_k: 0 for _k in judge.PACK_MEMBERS}
for _it in rl.load(RS)[0]:
    _lk = rl.layer_key(_it.get("layer"))
    for _pk, _mems in judge.PACK_MEMBERS.items():
        if _lk in _mems:
            _exp0[_pk] += 1


def _sub_delta(tag):
    """某个小层标签按 owner 归包的条数（从 sub/ 母库直接数）。"""
    out = {_k: 0 for _k in judge.PACK_MEMBERS}
    for _f in glob.glob(RS + "/sub/*.yaml"):
        _d = rl.read_doc(_f)
        if _d.get("unit") != tag and os.path.splitext(os.path.basename(_f))[0] != tag:
            continue
        for _it in (_d.get("items") or []):
            for _pk, _mems in judge.PACK_MEMBERS.items():
                if _it.get("owner") in _mems:
                    out[_pk] += 1
    return out


_d_wx, _d_py = _sub_delta("武戏"), _sub_delta("配乐")
check("无标签：包条数 = 母体按层归包（%d/%d/%d）" % (_exp0["A"], _exp0["B"], _exp0["C"]),
      all(c0.get(_k) == _exp0[_k] for _k in _exp0) and set(c0) == set(_exp0), str(c0))
check("武戏并入：A+%d B+%d（按子库 owner 实算）" % (_d_wx["A"], _d_wx["B"]),
      (c1["A"] - c0["A"], c1["B"] - c0["B"]) == (_d_wx["A"], _d_wx["B"]),
      "A %d→%d / B %d→%d" % (c0["A"], c1["A"], c0["B"], c1["B"]))
check("武戏+配乐：C 增量 = 配乐在 L6 的条数（%d）" % _d_py["C"],
      c2["C"] - c1["C"] == _d_py["C"],
      "C %d→%d" % (c1["C"], c2["C"]))

# 7 并入后 prompt 的输出行要覆盖全部条目（三包各自都要）
os.environ["PROMPTGATE_SUB_TAGS"] = "武戏,配乐"
judge._SUB_CACHE.clear()
import re as _re
for _f in sorted(glob.glob(RS + "/packs/*.yaml")):
    d = yaml.safe_load(io.open(_f, encoding="utf-8"))
    p = judge.build_unit_prompt(d, "[Shot 1] 他一剑劈下，刀锋命中肩甲。", 1)
    n_items = len(judge.unit_items(d))
    _tail = p.split("【输出格式")[-1]
    n_fmt = len(_re.findall(r"(?m)^\s*\d+\. 【", _tail))
    check("包 %s：输出格式覆盖 %d 条" % (os.path.basename(_f)[0], n_items),
          ("%d. 【" % n_items) in _tail and n_fmt >= n_items,
          "条目 %d / 格式行 %d" % (n_items, n_fmt))
os.environ["PROMPTGATE_SUB_TAGS"] = ""

# 6c 禁抿嘴的禁词表，不得把「闭嘴状态句」也禁掉
_l2 = None
for _f in glob.glob(RS + "/L2_*/*.yaml"):
    _l2 = yaml.safe_load(io.open(_f, encoding="utf-8"))
_no_lip = ""
for _it in (_l2 or {}).get("items") or []:
    if _it["id"] == "act_no_lip_press":
        _no_lip = _it.get("ask") or ""
# 只看「禁词区」（"不算" 之前的那段）；状态句必须只出现在豁免区
_ban_zone = _no_lip.split("不算")[0] if "不算" in _no_lip else _no_lip
_banned_status = [x for x in ("lips stay closed", "lips close and stay closed", "mouth closed", "jaw still")
                  if x in _ban_zone]
check("禁抿嘴未把「闭嘴状态句」列入禁词", not _banned_status,
      "被误禁：" + ",".join(_banned_status) if _banned_status else "无")

# 6d 抿嘴正则的回归闸：原文三短语必中，闭嘴状态句必放行
import check_guide as _cg
_must = ["抿嘴", "双唇压成一线", "嘴唇抿了一下"]
_miss = [x for x in _must if not _cg.LIP_PRESS.search("测试：" + x)]
check("抿嘴正则命中技能原文三短语", not _miss, "漏：" + ",".join(_miss) if _miss else "3/3")
_fp = [x for x in ("the lips stay closed", "the mouth closed", "the jaw still", "lips closed")
       if _cg.LIP_PRESS.search(x)]
check("抿嘴正则不误伤闭嘴状态句", not _fp, "误伤：" + ",".join(_fp) if _fp else "无")

# 6e README 与真实状态不得漂移（手册不许说假话）
import re as _re3
_rd = io.open("README.md", encoding="utf-8").read() if os.path.exists("README.md") else ""
_m = _re3.search(r"一次跑 = (\d+) 次 AI 调用", _rd)
check("README 存在且写明调用次数", bool(_m), "")
_ai_n = len([x for x in step_run.DEFAULT_LAYERS.split(",") if x not in step_run.REGEX_ONLY])
check("README 的调用次数与实际一致", bool(_m) and int(_m.group(1)) == _ai_n,
      "README %s ／ 实际 %d" % (_m.group(1) if _m else "无", _ai_n))
# README 三包条数：按 README 自己声明的规则集目录核对（文档随默认集换版时跟着走，不写死某一版）
_pk = {}
_rd_dir_m = _re3.search(r"目录\s*`(rulesets/[^`]+?)`", _rd)
_rd_rs = _rd_dir_m.group(1).rstrip("/") if _rd_dir_m else None
if _rd_rs:
    for _k, _nm in (("A", "A 事实"), ("B", "B 拍摄"), ("C", "C 语法")):
        _pf = os.path.join(ROOT, _rd_rs, "packs", "%s.yaml" % _k)
        if os.path.exists(_pf):
            _pk[_k] = len(yaml.safe_load(io.open(_pf, encoding="utf-8"))["items"])
_rd_ok = (bool(_rd_rs) and len(_pk) == 3
          and all(("| %d |" % v) in _rd for v in _pk.values()))
check("README 三包条数与实际一致（其声明目录 %s）" % (_rd_rs or "未找到"),
      _rd_ok, str(_pk))

# 6e2 README §5.1 的两张档位表必须与 judge.PACK_REASONING 全表逐项一致
# （缺项 / 多项 / 值不一致都判红：只比 A/B/C 会把老七层的漂移放过去）
_sec51 = _rd.split("## 6.1", 1)[-1].split("## 7.", 1)[0]
_WANT_KEYS = ["A", "B", "C", "L1", "L2", "L3", "L4", "L5", "L6", "L8"]
_doc_tiers = {}
for _m2 in _re3.finditer(
        r"^\|\s*([A-C]|L\d{1,2})\b[^|]*\|\s*"
        r"`(none|minimal|low|medium|high|xhigh|max|ultra)`\s*\|", _sec51, _re3.M):
    _doc_tiers[_m2.group(1).upper()] = _m2.group(2)
_missing = [k for k in _WANT_KEYS if k not in _doc_tiers]
_extra = sorted(k for k in _doc_tiers if k not in _WANT_KEYS)
_wrong = sorted(k for k in _WANT_KEYS if k in _doc_tiers
                and _doc_tiers[k] != judge.PACK_REASONING.get(k))
_tier_ok = (not _missing and not _extra and not _wrong
            and _doc_tiers == judge.PACK_REASONING)
_why = []
if _missing:
    _why.append("README 缺 " + ",".join(_missing))
if _extra:
    _why.append("README 多 " + ",".join(_extra))
if _wrong:
    _why.append("值不一致 " + "；".join(
        "%s（README=%s／代码=%s）" % (k, _doc_tiers[k], judge.PACK_REASONING.get(k))
        for k in _wrong))
if not _doc_tiers:
    _why.append("README 一张表都没解析到")
check("README §5.1 档位表 = judge.PACK_REASONING 全表逐项一致（%d 层）" % len(_WANT_KEYS),
      _tier_ok, " ／ ".join(_why) if _why else "%d/%d 一致" % (len(_WANT_KEYS), len(_WANT_KEYS)))
if not _tier_ok:   # 双向打印，看得到是哪一侧不对
    print("      README %s ／ 代码 %s" % (_doc_tiers or "未解析", judge.PACK_REASONING))
check("兜底档位 = none（未列层不再走 low）", judge.DEFAULT_REASONING == "none",
      "DEFAULT_REASONING=%s" % judge.DEFAULT_REASONING)

# 6e3 C 层遍数 = 5，且与 README §5.1 表一致（A/C 二值核对靠多遍，B 靠换档）
_crow = _re3.search(r"^\|\s*C\b[^|]*\|[^|]*\|\s*(\d+)", _sec51, _re3.M)
_doc_c_passes = int(_crow.group(1)) if _crow else None
check("C 层遍数 = 5（代码与 README §5.1 一致）",
      _pl.PACK_PASSES.get("C") == 5 and _doc_c_passes == 5,
      "代码=%s ／ README=%s" % (_pl.PACK_PASSES.get("C"), _doc_c_passes))

# 6f README 必须写到空间链，且提到的判据 id 都得真实存在
_need_kw = ["空间", "俯视", "垂直覆盖", "sp_read_shot", "裁切"]
_miss_kw = [k for k in _need_kw if k not in _rd]
check("README 写到空间信息链", not _miss_kw, "缺：" + ",".join(_miss_kw) if _miss_kw else "5/5")
_all_ids = set()
for _f in (glob.glob(RS + "/L*/*.yaml") + glob.glob(RS + "/L*/**/*.yaml", recursive=True)
           + glob.glob(RS + "/sub/*.yaml") + glob.glob(RS + "/_cond/**/*.yaml", recursive=True)):
    for _it in (yaml.safe_load(io.open(_f, encoding="utf-8")).get("items") or []):
        _all_ids.add(_it["id"])
_cited = set(_re3.findall(r"`([a-z][a-z0-9_]{4,})`", _rd))
_ghost = sorted(x for x in _cited if ("_" in x) and x not in _all_ids
                and x not in ("_upstream", "step_run", "check_zero", "build_packs", "audit_rules",
                              "acting_craft", "camera_language", "camera-audio-continuity",
                              "geo_check", "calc_fov"))
check("README 引用的判据 id 都真实存在", not _ghost, "查无此条：" + ",".join(_ghost) if _ghost else "全部存在")

# 6g 生成规格：带 spec 的条目必须有对应规格文件，且真被注入 prompt
_spec_items = [it for f in glob.glob(RS + "/L*/*.yaml") + glob.glob(RS + "/sub/*.yaml")
               for it in (yaml.safe_load(io.open(f, encoding="utf-8")).get("items") or [])
               if (it.get("spec") or "").strip()]
_specs = sorted({it["spec"] for it in _spec_items})
_missing_spec = [x for x in _specs if not os.path.exists("specs/%s.md" % x)]
check("spec 标签指向的规格文件都存在", not _missing_spec,
      "缺：" + ",".join(_missing_spec) if _missing_spec else "%d 个规格 / %d 条判据" % (len(_specs), len(_spec_items)))
if _specs:
    _sp_txt = io.open("specs/%s.md" % _specs[0], encoding="utf-8").read()
    check("规格文件含「最小字段」节（可注入）", "## 四、" in _sp_txt or "最小字段" in _sp_txt)
    _dd = yaml.safe_load(io.open(RS + "/packs/A.yaml", encoding="utf-8"))
    _pp = judge.build_unit_prompt(_dd, "x [Shot 1] y", 1)
    check("规格真的注入到 prompt", "【生成规格" in _pp, "%d 字" % len(_pp))

# 6h 七层 ≡ 三包：同源、一一对应、无遗漏无重复（微调要能单独跑一层）
PACK_OF = {"A": ["L1", "L2"], "B": ["L4", "L3", "L5"], "C": ["L6", "L8"]}
_layer_ids = {}
for _L in ["L1", "L2", "L3", "L4", "L5", "L6", "L8"]:
    _ids = []
    for _f in glob.glob(RS + "/%s_*/*.yaml" % _L):
        if any(x in _f for x in ("_bak", "_旧版")):
            continue
        _ids += [it["id"] for it in (yaml.safe_load(io.open(_f, encoding="utf-8")).get("items") or [])]
    _layer_ids[_L] = _ids
for _pk, _members in PACK_OF.items():
    _want = [i for _L in _members for i in _layer_ids[_L]]
    _got = [it["id"] for it in (yaml.safe_load(io.open(RS + "/packs/%s.yaml" % _pk, encoding="utf-8")).get("items") or [])]
    check("包 %s 的条目 = 成员层并集且顺序一致" % _pk, _want == _got,
          "%d vs %d" % (len(_want), len(_got)))
_all_pack_ids = []
for _pk in PACK_OF:
    _all_pack_ids += [it["id"] for it in (yaml.safe_load(io.open(RS + "/packs/%s.yaml" % _pk, encoding="utf-8")).get("items") or [])]
check("三包之间无重复条目", len(_all_pack_ids) == len(set(_all_pack_ids)),
      "%d 条 / %d 唯一" % (len(_all_pack_ids), len(set(_all_pack_ids))))
_all_layer_ids = [i for _L in _layer_ids for i in _layer_ids[_L]]
check("七层并集 = 三包并集", set(_all_layer_ids) == set(_all_pack_ids),
      "层 %d / 包 %d" % (len(set(_all_layer_ids)), len(set(_all_pack_ids))))
_spec_mismatch = []
for _pk, _members in PACK_OF.items():
    _src = {}
    for _L in _members:
        for _f in glob.glob(RS + "/%s_*/*.yaml" % _L):
            for it in (yaml.safe_load(io.open(_f, encoding="utf-8")).get("items") or []):
                _src[it["id"]] = it.get("spec")
    for it in (yaml.safe_load(io.open(RS + "/packs/%s.yaml" % _pk, encoding="utf-8")).get("items") or []):
        if it.get("spec") != _src.get(it["id"]):
            _spec_mismatch.append(it["id"])
check("包内规格标签与层一致", not _spec_mismatch, "不一致：" + ",".join(_spec_mismatch[:5]) if _spec_mismatch else "全部一致")

# 6i 技能条款覆盖率：漏一条就是红（audit_coverage.py 属可删审计脚本，未随包时跳过）
_ac = "audit_coverage.py"
if os.path.exists(_ac):
    _rc = subprocess.run([sys.executable, _ac, "--check"], capture_output=True,
                         text=True, encoding="utf-8")
    check("技能条款覆盖率（每条要么有判据要么标不做）", _rc.returncode == 0,
          (_rc.stdout or "").strip().splitlines()[-1][:60] if _rc.stdout else "")
else:
    print("  ○ 技能条款覆盖率检查跳过（audit_coverage.py 不在包里，属可删的审计脚本）")

# 7a 小层不得有重复条目（同源同文）
import hashlib as _h2
_seen, _dup = {}, []
for _f in glob.glob(RS + "/sub/*.yaml"):
    for _it in (yaml.safe_load(io.open(_f, encoding="utf-8")).get("items") or []):
        _body = (_it.get("ask") or "").split("【按原文判】")[0].strip()
        _k = _h2.sha256(_body.encode("utf-8")).hexdigest()[:12]
        if _k in _seen:
            _dup.append("%s=%s" % (_it["id"], _seen[_k]))
        else:
            _seen[_k] = _it["id"]
check("小层无重复条目（同源同文）", not _dup, "重复：" + ",".join(_dup) if _dup else "无")

# 7b 不通过项必须给「怎么改」
_pa = yaml.safe_load(io.open(RS + "/packs/A.yaml", encoding="utf-8"))
check("包输出格式含「改法」字段", "改法：" in (_pa.get("output_format") or ""))
_fk = judge.parse_unit_output(
    "1. 【x】不通过 ｜ 缺失：缺数值 ｜ 改法：「add the table width: 1.4 metres」",
    judge.unit_items(_pa)[:1])
check("解析能取到 改法", (list(_fk.values())[0].get("fix") or "").startswith("add the table"))

# 8 标签判定：三个样本
cases = {
    "../../projects/餐桌抢肉_20261205/01_参考/提示词/对坐吃饭_原话重生成_v1.md": [],
    "_zt/fight.md": ["武戏"],
    "_zt/eq.md": [],
}
for f, want in cases.items():
    got = step_run.detect_tags(f)
    check("标签 %s" % os.path.basename(f), got == want, "得到 %s" % (got or "无"))

# 9 不再有单独跑包的路径
# 本项只验 --sub 被取消，所以必须让规则集与当前任务状态一致——否则先撞「换集必须 --reset」，
# 测到的就不是 --sub 这条。状态里没记就按 META 默认集。
try:
    _cur_rs = (json.load(open("_step_state.json", encoding="utf-8")) or {}).get("ruleset")
except Exception:
    _cur_rs = None
r0 = subprocess.run([sys.executable, "step_run.py", "--file", "_zt/fight.md", "--sub", "武戏",
                     "--ruleset", _cur_rs or step_run.DEFAULT_RULESET],
                    capture_output=True, text=True, encoding="utf-8")
check("--sub 已取消（exit 2 并说明）",
      r0.returncode == 2 and "已取消单独跑小层包" in (r0.stdout or ""),
      (r0.stdout or "").strip().splitlines()[0][:44] if r0.stdout else "")

# 8 $0 硬闸：真稿 0 硬错 / 坏样本有硬错
r1 = subprocess.run([sys.executable, "check_zero.py",
                     "../../projects/餐桌抢肉_20261205/01_参考/提示词/对坐吃饭_原话重生成_v1.md"],
                    capture_output=True, text=True, encoding="utf-8")
r2 = subprocess.run([sys.executable, "check_zero.py", "_zt/bad.md"],
                    capture_output=True, text=True, encoding="utf-8")
check("$0 闸：真稿 0 硬错", r1.returncode == 0, (r1.stdout or "").strip().splitlines()[-1] if r1.stdout else "")
check("$0 闸：坏样本被抓", r2.returncode == 1, (r2.stdout or "").strip().splitlines()[-1] if r2.stdout else "")

# 8b 只报 token，不报钱（防回退）：三个脚本的 print 里不许出现金额
#    判据：print 的整段源码（含跨行续行）命中 ¥/￥ 或 $ 紧跟数字/%.  → 红
_MONEY = re.compile(r"[¥￥]|\$\s*(?:\d|%|\.)")
_bad_money = []
for _f in ("pipeline.py", "step_run.py", "judge.py"):
    _srcf = io.open(_f, encoding="utf-8").read()
    _lns = _srcf.splitlines()
    for _nd in ast.walk(ast.parse(_srcf)):
        if isinstance(_nd, ast.Call) and getattr(_nd.func, "id", "") == "print":
            _seg = "\n".join(_lns[_nd.lineno - 1:_nd.end_lineno])
            if _MONEY.search(_seg):
                _bad_money.append("%s:%d" % (_f, _nd.lineno))
check("print 只报 token，不出现金额（$数字 / ¥）", not _bad_money,
      "命中：" + "、".join(_bad_money[:6]) if _bad_money else "三个脚本全部干净")

# 8b2 计划表：必须有「预计 token」，且整张表没有金额
_rp = subprocess.run([sys.executable, "pipeline.py", "--file", "_zt/fight.md", "--plan"],
                     capture_output=True, text=True, encoding="utf-8")
_po = _rp.stdout or ""
_ph = _MONEY.search(_po)
check("plan 打印「预计 token」且无金额",
      _rp.returncode == 0 and "预计 token" in _po and not _ph,
      ("有金额：%s" % _ph.group(0)) if _ph else
      (("exit %d" % _rp.returncode) if _rp.returncode else "有「预计 token」，无 $/¥"))

# 8c 报告口径：总览的 token 明细按 input/cache_read/output/reasoning/total 顺序写
_srcp = io.open("pipeline.py", encoding="utf-8").read()
_order = ["token 输入", "token 缓存读", "token 输出", "token 推理", "token 合计"]
_pos = [_srcp.find(_x) for _x in _order]
check("报告 token 明细顺序 = 输入/缓存/输出/推理/合计",
      all(p >= 0 for p in _pos) and _pos == sorted(_pos),
      "顺序 ok" if _pos == sorted(_pos) and all(p >= 0 for p in _pos) else str(_pos))

# 9 语法
for f in ("step_run.py", "pipeline.py", "judge.py", "check_zero.py"):
    rc = subprocess.run([sys.executable, "-m", "py_compile", f], capture_output=True)
    check("语法 %s" % f, rc.returncode == 0)


# ---- 出处可核：每条判据的 source 必须解析到本工具 skills/ 备份里的行号 ----
# 只认**工具内备份**，不探机器外部技能目录：打包给别人时外部路径不存在，
# 而规则与出处备份都在本目录。解析不到的条目不算红，单独累计成一行提示。
_SK = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")]


def _resolve_src(src):
    # 技能名可能不带斜杠（h3-prompt-guide:199），也可能带子路径（skills/references/x.md:20）
    m = re.search(r"([A-Za-z0-9_\-]+(?:/[A-Za-z0-9_\-\u4e00-\u9fa5\./]*)?)\s*[:：]\s*(\d{1,4})", str(src))
    if not m:
        return "miss", "无 `文件:行号` 形式"
    unit, n = m.group(1), int(m.group(2))
    base = unit[len("creative/"):] if unit.startswith("creative/") else unit
    cands = [base] if base.endswith(".md") else [
        base + ".md", os.path.join(base, "SKILL.md"),
        os.path.join("creative", base), os.path.join("creative", base + ".md"),
        os.path.join("creative", base, "SKILL.md")]
    for d in _SK:
        for c in cands:
            p = os.path.join(d, c)
            if os.path.exists(p):
                lines = sum(1 for _ in io.open(p, encoding="utf-8", errors="replace"))
                return (True, "") if 1 <= n <= lines else (False, "行号 %d 越界（%s 共 %d 行）" % (n, unit, lines))
    # 别名兜底：cinema-director/22 → references/22_xxx.md；ksr_principles → references/ksr_principles.md
    import glob as _g
    for d in _SK:
        hits = []
        for pat in (os.path.join(d, unit + "*"), os.path.join(d, unit, "**", "*.md"),
                    os.path.join(d, unit.split("/")[0], "**", os.path.basename(unit) + "*")):
            hits += _g.glob(pat, recursive=True)
        hits = [h for h in hits if h.endswith(".md")]
        if hits:
            p = sorted(hits)[0]
            lines = sum(1 for _ in io.open(p, encoding="utf-8", errors="replace"))
            return (True, "") if 1 <= n <= lines else (False, "行号 %d 越界（%s 共 %d 行）" % (n, os.path.basename(p), lines))
    return "miss", "文件未备份：%s" % unit


_bad_src = []
_unresolved = []
_seen = set()
for _p in glob.glob(os.path.join(ROOT, RS, "*", "*.yaml")):
    if "_bak" in _p or "_已合并" in _p or "_旧版" in _p:
        continue
    _d = yaml.safe_load(io.open(_p, encoding="utf-8"))
    if not isinstance(_d, dict):
        continue
    for _it in _d.get("items") or []:
        _id = _it.get("id")
        if _id in _seen:
            continue
        _seen.add(_id)
        _src = str(_it.get("source", ""))
        if _src.startswith("用户·推论") or "无技能原文对应" in _src:
            continue
        _ok, _why = _resolve_src(_src)
        if _ok == "miss":
            _unresolved.append("%s：%s" % (_id, _why))
        elif not _ok:
            _bad_src.append("%s：%s" % (_id, _why))
check("出处可核（能对到 skills/ 备份的真实行号）", not _bad_src,
      "可核但行号不对 %d 条：%s" % (len(_bad_src), "；".join(_bad_src[:3])) if _bad_src else
      "%d 条可核" % len(_seen))
print("出处未备份：%d 条（不阻断；老板本可由 check_sources.py 查）" % len(_unresolved))
_cs_py = os.path.join(ROOT, "check_sources.py")
if os.path.exists(_cs_py):
    _rcs = subprocess.run([sys.executable, _cs_py], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if _rcs.returncode == 0:
        print("  ✓ check_sources.py exit=0")
    else:
        _line = ((_rcs.stdout or "") + (_rcs.stderr or "")).strip().splitlines()
        print("  ⚠ check_sources.py exit=%d（仅警告，不计失败）%s"
              % (_rcs.returncode, ("：" + _line[-1][:70]) if _line else ""))

# 10 封旧通道 / 启动自检 / 退出码 / 命名后缀 / --plan 整合层（新增断言）
# 10a 旧单规则通道 run/merge 必须拒用并 exit 2（不删实现，只封入口）
_r_run = subprocess.run([sys.executable, "judge.py", "run", "--file", "_zt/fight.md",
                         "--layer", "acting"], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
check("judge run 旧通道已封（exit 2 + 拒用）",
      _r_run.returncode == 2 and "旧单规则通道已停用" in (_r_run.stdout or ""),
      "exit %d" % _r_run.returncode)
_r_mg = subprocess.run([sys.executable, "judge.py", "merge", "--layer", "acting"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
check("judge merge 旧通道已封（exit 2 + 拒用）",
      _r_mg.returncode == 2 and "旧单规则通道已停用" in (_r_mg.stdout or ""),
      "exit %d" % _r_mg.returncode)
_r_ut = subprocess.run([sys.executable, "judge.py", "units"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
check("judge units 仍正常", _r_ut.returncode == 0 and "判定单元" in (_r_ut.stdout or ""),
      "exit %d" % _r_ut.returncode)

# 10b 启动自检五闸必须真的会拒；纯函数假数据直测
check("启动自检五闸全过", step_run._selftest_gates() == 0, "")
check("判了没改：不通过3且块未变 → 拒", step_run._no_change_reject(False, 3, False) is True)
check("判了没改：块已变 → 放行", step_run._no_change_reject(True, 3, False) is False)
check("判了没改：待改清单未结清 → 拒",
      step_run._no_change_reject(False, 0, False, left_todo=2) is True)
check("穿透断：缺【A 已定】→ 拒", step_run._upstream_broken("", "A") is True)
check("穿透断：已有【A 已定】→ 放行", step_run._upstream_broken("【A 已定】x", "A") is False)
check("层序错：A→L0 倒序 → 拒", step_run._order_bad(["A", "L0"], False, step_run.CANON) is True)
check("层序错：L0→A 正序 → 放行", step_run._order_bad(["L0", "A"], False, step_run.CANON) is False)
_st_fake = {"file": "假.md", "layers": ["L0", "A"], "idx": 1, "_sig": "deadbeefdeadbeef"}
check("state 手改：签名不符 → rc=8", step_run._state_sig_rc(_st_fake) == 8)
_items = [{"id": "a", "name": "甲"}, {"id": "b", "name": "乙"}]
_pa3 = judge.parse_unit_output("1. 【甲】通过\n2. 【乙】不通过 ｜ 缺失：脚出画\n3. 【丙】通过", _items)
# 块数比条目多（模型把示例行也编了号）不再整遍作废：按【条目名】对齐，多出的块不许串给任何条目
check("块数闸：3 块 vs 2 条 → 按名称对齐、多出的块不串位",
      ((_pa3.get("a") or {}).get("verdict") == "通过"
       and (_pa3.get("b") or {}).get("verdict") == "不通过"
       and (_pa3.get("b") or {}).get("missing") == "脚出画"))
_pa4 = judge.parse_unit_output("1. 【甲】通过\n2. 【乙】通过", _items)
check("块数闸：2 块 vs 3 条 → 缺的那条空判（不沿用别人的）",
      (_pa4.get("a") or {}).get("verdict") == "通过")

# 10c 命名后缀：同名目标自动 _02
import tempfile as _tmp
with _tmp.TemporaryDirectory() as _td:
    _base = os.path.join(_td, "units_20260101_000000")
    io.open(_base + ".json", "w", encoding="utf-8").write("{}")
    _p2 = _pl._unique_path(_base, ".json")
    check("命名后缀：同名 → _02", _p2 == _base + "_02.json", os.path.basename(_p2))

# 10d --plan 不计整合层（integrate 仍计算，但不进总次数）
_meta_one = [{"key": "L4", "layer": "L4 分镜", "name": "u1", "items": 2,
              "applies_if": "always"}]
_rows_one, _tot_one = _pl.build_plan(_meta_one, ["L4"], 2, 1, True, "default")
check("--plan 整合层不计入总次数",
      _tot_one == 2 and _rows_one[0]["integrate"] == 1 and _rows_one[0]["judge_fixed"] == 2,
      "total=%d integrate=%d" % (_tot_one, _rows_one[0]["integrate"]))

# 11 规则集参数化（--ruleset）：默认集不变；名字错 exit 2；临时集能换出不同判据数
_rs_env_backup = os.environ.get("PROMPTGATE_RULESET")
os.environ.pop("PROMPTGATE_RULESET", None)
_rs_default = judge.units_dir()
_rs_rel = os.path.relpath(_rs_default, ROOT).replace("\\", "/")
_rs_pk = {_k: len(yaml.safe_load(io.open(os.path.join(_rs_default, "packs", "%s.yaml" % _k),
                                         encoding="utf-8"))["items"]) for _k in ("A", "B", "C")}
# 默认集：恰好一个 default: true；它 == default_set() == spec_text() 解析出的目录；
# 三包条数 == build_packs 同一函数从母体现算的条数（不写死版本与数字）
_defaults = [r["name"] for r in rl.list_sets() if r["default"]]
_spec_ok = (os.path.relpath(rl.parse_spec(rl.spec_text())[0], ROOT).replace("\\", "/") == _rs_rel)
check("规则集解析：默认集唯一且与 spec_text() 一致，三包 = 母体实算",
      len(_defaults) == 1 and _rs_rel == RS and _spec_ok
      and (_rs_pk["A"], _rs_pk["B"], _rs_pk["C"]) ==
          (_made_counts["A"], _made_counts["B"], _made_counts["C"]),
      "%s %s ／ 母体 %s" % (os.path.basename(_rs_default), _rs_pk, _made_counts))
_rs_units = judge.all_unit_files()
_rs_items = sum(len((yaml.safe_load(io.open(_p, encoding="utf-8")) or {}).get("items") or [])
                for _p in _rs_units)
# 双计口径实算：层单元 = 母体活条目数；包单元与层一一对应 → 合计 = 2 × 母体；
# 单元数 = 出现的层数（PACK_OF 展开的层）+ 三包
_exp_layers = [_L for _mems in PACK_OF.values() for _L in _mems]
_exp_units = sum(1 for _L in _exp_layers if _layer_ids.get(_L)) + len(PACK_OF)
_exp_items = 2 * len(rl.load(RS)[0])
check("judge units 经新解析路径仍是 %d 单元 / %d 判据（母体双计）" % (_exp_units, _exp_items),
      len(_rs_units) == _exp_units and _rs_items == _exp_items,
      "%d 单元 / %d 判据" % (len(_rs_units), _rs_items))
os.environ["PROMPTGATE_RULESET"] = _rs_default     # env 也要能选到同一套
check("PROMPTGATE_RULESET 指向绝对路径同样解析成功", judge.units_dir() == _rs_default)
os.environ.pop("PROMPTGATE_RULESET", None)

_r_bad = subprocess.run([sys.executable, "pipeline.py", "--file", "_zt/fight.md", "--plan",
                         "--ruleset", "__no_such_set__"], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
check("--ruleset 不存在 → exit 2 且列可用集",
      _r_bad.returncode == 2 and "【参数错】找不到规则集" in (_r_bad.stdout or "")
      and os.path.basename(step_run.resolve_ruleset()).split("_")[0] in (_r_bad.stdout or ""), "exit %d" % _r_bad.returncode)

# 11c 临时集：结构同默认集，只放 1 条 → --plan 判据数变小；验完删干净
import shutil as _sh
_tmp_set = os.path.join(ROOT, "rulesets", "_tmp_min")
_tmp_row = _tmp_rc = None
try:
    os.makedirs(os.path.join(_tmp_set, "packs"), exist_ok=True)
    io.open(os.path.join(_tmp_set, "packs", "A.yaml"), "w", encoding="utf-8").write(yaml.safe_dump({
        "unit": "A 事实（临时最小集）", "layer": "A 事实", "layer_desc": "自检用：只 1 条",
        "members": ["L1"], "applies_if": "always",
        "items": [{"id": "tmp_only", "name": "唯一判据", "owner": "L1",
                   "ask": "测试用：正文是否有 detailed_description。", "source": "用户·推论"}],
        "output_format": "  1. 【唯一判据】<通过/不通过/不适用>\n",
    }, allow_unicode=True, sort_keys=False))
    _r_min = subprocess.run([sys.executable, "pipeline.py", "--file", "_zt/fight.md",
                             "--layers", "A", "--plan", "--ruleset", "_tmp_min"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    _tmp_rc = _r_min.returncode
    for _ln in (_r_min.stdout or "").splitlines():
        if _ln.startswith("A 事实"):
            _m_min = re.search(r"\s(\d+)\s+5\s+(\d+)\s+(\d+)\s+—", _ln)
            _tmp_row = int(_m_min.group(1)) if _m_min else None
            break
    check("临时集 rulesets/_tmp_min --plan：exit 0、判据 1 条（默认集是 %d）" % _exp0["A"],
          _tmp_rc == 0 and _tmp_row == 1, "exit %s / 判据 %s" % (_tmp_rc, _tmp_row))
finally:
    _sh.rmtree(_tmp_set, ignore_errors=True)     # 只删临时集；rulesets/ 是默认集的家，不动
check("临时集已删干净（rulesets/_tmp_min 不存在）", not os.path.exists(_tmp_set))
check("step_run：state 记默认集，本次默认集 → 不冲突",
      step_run._ruleset_conflict({"ruleset": RS}, RS) is False)
check("step_run：state 记默认集，本次 _tmp_min → 冲突（换集必须 --reset）",
      step_run._ruleset_conflict({"ruleset": RS}, "_tmp_min") is True)
check("step_run：老 state 无 ruleset 字段 → 按 step_run 的默认集算（不误报冲突）",
      step_run._ruleset_conflict({}, step_run.DEFAULT_RULESET) is False and
      step_run._ruleset_conflict({}, "_tmp_min") is True,
      "DEFAULT_RULESET=%s" % step_run.DEFAULT_RULESET)
if _rs_env_backup is None:
    os.environ.pop("PROMPTGATE_RULESET", None)
else:
    os.environ["PROMPTGATE_RULESET"] = _rs_env_backup

# 10e 档位覆盖：默认表 B=medium；--reasoning 按包覆盖；PROMPTGATE_REASONING 全盘优先
_os_env_backup = {k: os.environ.get(k) for k in ("PROMPTGATE_REASONING", "PROMPTGATE_REASONING_MAP")}
os.environ.pop("PROMPTGATE_REASONING", None)
os.environ.pop("PROMPTGATE_REASONING_MAP", None)
check("默认档位 B = medium（渠道兼容；high 只有 low/medium/xhigh 的渠道不认）",
      judge.reasoning_of("B 拍摄") == "medium", judge.reasoning_of("B 拍摄"))
judge.set_reasoning_map("B=high")
check("--reasoning B=high 覆盖默认表（B→high，C 不动）",
      judge.reasoning_of("B 拍摄") == "high" and judge.reasoning_of("C 语法") == "none",
      "%s / %s" % (judge.reasoning_of("B 拍摄"), judge.reasoning_of("C 语法")))
os.environ["PROMPTGATE_REASONING"] = "xhigh"
check("PROMPTGATE_REASONING 全盘覆盖优先于按包覆盖",
      judge.reasoning_of("B 拍摄") == "xhigh" and judge.reasoning_of("A 事实") == "xhigh",
      judge.reasoning_of("B 拍摄"))
for _k, _v in _os_env_backup.items():
    if _v is None:
        os.environ.pop(_k, None)
    else:
        os.environ[_k] = _v

print("\n结论：%s（失败 %d 项）" % ("全部通过" if not fails else "有失败", len(fails)))
sys.exit(0 if not fails else 1)
