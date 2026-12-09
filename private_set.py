# -*- coding: utf-8 -*-
"""private_set.py —— 私有判据集的生成工具（独立工具，不进主链）。

只做两件事：
    extract  把一份本地导演分析报告里的候选 ID 抽成骨架 yaml（缺字段一律写 `TODO:`）
    build    把填好的 yaml 变成 `rulesets/_private_<slug>/` 并跑 build_packs 生成三包

设计约束（改前先读）：
  · 本文件**不被** judge.py / step_run.py / pipeline.py / skill_intake.py 引用，
    也不引用它们；`grep -n private_set judge.py step_run.py pipeline.py skill_intake.py`
    必须为空。私有集只在人显式 `--ruleset` 点名时才用。
  · **绝不编造 ask / fail_hint**：报告里没有的就是 `TODO:`，build 见到 `TODO:` 直接 exit 7。
  · 不碰 `rulesets/v0.2_promptwriting`、`v0.1_antidestroy`：只从模板集读层目录名与
    layer/layer_desc 文案，不写回。
  · `rulesets/_private_*` 与 `local/` 都在 .gitignore 里，永不推送。

用法：
    python private_set.py extract --report <report.md> --slug <风格> --out <dir>
    python private_set.py build   --yaml <填好的yaml> --slug <风格> \\
                                  [--ruleset-template rulesets/v0.2_promptwriting] [--dry-run]

退出码：
    0  成功（extract 抽到 0 个 ID 也算 0，只在屏幕上告警并说明原因）
    2  参数错 / 报告或 yaml 读不了 / yaml 顶层不是列表 / 条目不是 dict
    6  模板集缺层目录、条目 layer 在模板里找不到对应层、目标私有集目录已存在
    7  build 硬拒：有条目 ask 或 fail_hint 为空或以 `TODO:` 开头（逐条打印，不落盘）
    其他 build_packs 的返回码原样透传（已回滚删除本次新建的目录）
"""
import argparse
import io
import os
import re
import shutil
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
RULESETS = os.path.join(ROOT, "rulesets")
DEFAULT_TEMPLATE = os.path.join("rulesets", "v0.2_promptwriting")

FIELDS = ("id", "scope", "name", "layer", "source", "ask", "fail_hint")
REQUIRED = ("ask", "fail_hint")        # build 硬拒只看这两项；其余缺了也能生成（judge 会当无描述）

TODO = "TODO:"
TODO_LABEL = {
    "scope": "scope（取值见模板集）",
    "name": "名称",
    "layer": "层号 L1–L8",
    "source": "出处（报告路径:行号）",
    "ask": "判据问法",
    "fail_hint": "不通过判据",
}

# snake_case 候选：至少一个下划线、小写开头、允许数字（vis_zy_color_dramaturgy）
RE_ID = re.compile(r"(?<![A-Za-z0-9_])[a-z][a-z0-9]*(?:_[a-z0-9]+)+(?![A-Za-z0-9_])")
# 层号：L5 / L5_visibility / `L4 分镜` 都吃；L610、L53 这类行号不吃（后面紧跟数字）
RE_LAYER = re.compile(r"(?<![A-Za-z0-9_])L([1-8])(?![0-9])")
# 报告内的证据行号记号：S:20 / M:24–25 / R:19,24
RE_REF = re.compile(r"(?<![A-Za-z0-9_])([A-KM-Z]):([0-9]+(?:,[0-9]+)*)(?:\s*[–\-]\s*([0-9]+))?")
# 07_11 那种「KH-01 / JC-01 / 67-A」短编号：抽不到 ID 时用它解释原因
RE_SHORTCODE = re.compile(r"(?<![A-Za-z0-9_])([A-Z]{2,4}-\d{1,3}|\d{1,3}-[A-Z])(?=[\s｜·:：]|$)")


# ---------------------------------------------------------------- 小工具

def _rel(p):
    try:
        return os.path.relpath(p, ROOT).replace("\\", "/")
    except ValueError:
        return p


def _read_text(path):
    with io.open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _write_text(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _clean_cell(s):
    """去掉 markdown 记号，留下可用于名称的正文。"""
    s = s.replace("**", "").replace("`", "")
    s = re.sub(r"^[\s·｜|—\-:：,，]+", "", s)
    s = re.sub(r"[\s·｜|—\-:：,，]+$", "", s)
    return s.strip()


def _has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s))


def _cells(line):
    """一行 markdown 表格 → 单元格列表；不是表格行 → []。"""
    s = line.strip()
    if not s.startswith("|"):
        return []
    parts = s.split("|")
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    cells = [p.strip() for p in parts]
    if len(cells) < 2:
        return []
    return cells


def _is_sep(cells):
    return all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells if c) and any(cells)


# ---------------------------------------------------------------- extract

def _candidate_from_cells(cells):
    """从表格行里认一个候选 ID；不是候选行 → None。

    只认「第一格基本就是一个 snake_case ID（+层号/短名）」这种行，
    这样来源表（第一格是简称 S/M/P）、以及正文里顺带提到的旧 ID 都不会被当成候选。
    """
    c0 = cells[0]
    tokens = RE_ID.findall(c0)
    if not tokens:
        return None
    tok = tokens[0]
    rest = _clean_cell(c0.replace(tok, "", 1))
    # 残料太长说明这一格是整句判面描述，不是 ID 格
    if len(re.sub(r"[\s*`·｜|—\-（）()\[\]<>:：0-9L]", "", rest)) > 20:
        return None
    return tok


def _layer_of(cells):
    for c in cells[:2]:
        m = RE_LAYER.search(c)
        if m:
            return "L" + m.group(1)
    return ""


def _refs_of(cells, start=1):
    """证据列里的 S:20 / M:24–25 / R:19,24 → 紧凑串；没有 → ''。"""
    found = []
    for c in cells[start:]:
        for m in RE_REF.finditer(c):
            unit, a, b = m.group(1), m.group(2), m.group(3)
            found.append("%s:%s%s" % (unit, a, ("–" + b) if b else ""))
        if found:
            break
    # 去重保序
    out, seen = [], set()
    for f in found:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return "、".join(out[:6])


def _short_codes(lines):
    got = []
    for ln in lines:
        if re.match(r"^\s{0,3}#{2,4}\s", ln):
            for m in RE_SHORTCODE.finditer(ln):
                got.append(m.group(1))
    return got


def cmd_extract(args):
    report = args.report
    if not os.path.isfile(report):
        print("【参数错】报告不存在：%s" % report)
        return 2
    lines = _read_text(report).splitlines()

    cands = []
    seen = set()
    for i, ln in enumerate(lines, 1):
        cells = _cells(ln)
        if not cells or _is_sep(cells):
            continue
        cid = _candidate_from_cells(cells)
        if not cid or cid in seen:
            continue
        seen.add(cid)
        layer = _layer_of(cells)
        refs = _refs_of(cells)
        # 名称：只从 ID 格里取短名，取不到就写 TODO，不从整段判面描述里硬编
        rest = _clean_cell(cells[0].replace(cid, "", 1))
        name = rest if (_has_cjk(rest) and len(rest) <= 24) else ""
        cands.append({
            "id": cid,
            "scope": "",
            "name": name,
            "layer": layer,
            "source": refs,
            "ask": "",
            "fail_hint": "",
            "_line": i,
        })

    slug = args.slug.strip()
    if not slug:
        print("【参数错】--slug 不能为空")
        return 2

    outdir = args.out
    os.makedirs(outdir, exist_ok=True)
    rel_report = _rel(os.path.abspath(report))

    items, todo_rows, full = [], [], 0
    n_missing = 0
    for c in cands:
        missing = []
        it = {}
        for f in FIELDS:
            v = (c[f] or "").strip()
            if v.startswith(TODO):        # 从报告里读出来的也带 TODO: 就是没填
                v = ""
            if f == "source" and v and not v.startswith(TODO):
                it[f] = "报告 %s:%d 内 %s（上游路径/行号见报告「取源与复跑」表）" % (
                    rel_report, c["_line"], v)
            elif v:
                it[f] = v
            else:
                it[f] = "%s 待补%s" % (TODO, TODO_LABEL.get(f, f))
                missing.append(f)
                n_missing += 1
        have = [f for f in FIELDS if it[f] and not it[f].startswith(TODO)]
        if not missing:
            full += 1
        it["_missing"] = missing
        items.append(it)
        todo_rows.append("| `%s` | %s | %s | %s:%d |" % (
            it["id"],
            "、".join(have) or "—",
            "、".join(missing) or "—",
            rel_report, c["_line"]))

    skel = os.path.join(outdir, "%s__skeleton.yaml" % slug)
    todof = os.path.join(outdir, "%s__TODO.md" % slug)
    _write_text(skel, yaml.safe_dump(items, allow_unicode=True, sort_keys=False, width=200))
    md = ["# 私有判据骨架 · %s" % slug,
          "",
          "来源报告：`%s`。**ask / fail_hint 一律待填，脚本不代写**。" % rel_report,
          "填完把 `TODO:` 全部删掉再 `python private_set.py build --yaml <本文件> --slug %s`；" % slug,
          "`build` 见到任何 `TODO:` / 空值会 exit 7 并逐条打印。",
          "",
          "| ID | 已有字段 | 缺什么 | 报告位置 |",
          "|---|---|---|---|"]
    if todo_rows:
        md.extend(todo_rows)
    else:
        md.append("| — | — | — | 本报告没抽到 snake_case 候选 ID |")
    md.extend(["",
               "字段取值参考：`scope` 用模板集已有的意图/内容/结构等值；`layer` 写 `L1`…`L8`；",
               "`source` 要能被你自己复核（报告路径 + 原文件行号），别写成「某篇分析」。",
               ""])
    _write_text(todof, "\n".join(md))

    print("报告：%s" % rel_report)
    print("抽到 %d 个 ID；字段齐全 %d 个；缺字段 %d 个（共缺 %d 处）"
          % (len(items), full, len(items) - full, n_missing))
    for it in items:
        print("  - %-40s layer=%-3s 缺 %s" % (
            it["id"], it["layer"] or "?", "、".join(it["_missing"]) or "无"))
    print("骨架：%s" % _rel(os.path.abspath(skel)))
    print("清单：%s" % _rel(os.path.abspath(todof)))
    if not items:
        codes = _short_codes(lines)
        print("")
        print("【0 个】本报告没有 snake_case 候选 ID，不硬造。")
        if codes:
            print("  报告用的是短编号（%s 等），没有正式 ID 列；要私有化得先人工定 ID 和 ask/fail_hint，"
                  "本工具不替你做这一步。" % "、".join(sorted(set(codes))[:8]))
        else:
            print("  报告里既没有 ID 列也没有短编号小节，格式与 extract 的识别口径不匹配。")
        print("  处置：如实记 0，不改报告；要入库就按报告小节手写 yaml 再走 build。")
    return 0


# ---------------------------------------------------------------- build

def _layer_dirs(template_dir):
    """模板集的层目录：{'L1': '/abs/L1_space', ...}。"""
    out = {}
    for e in sorted(os.listdir(template_dir)):
        p = os.path.join(template_dir, e)
        m = re.match(r"^(L[0-9]+)_", e)
        if os.path.isdir(p) and m:
            out[m.group(1)] = p
    return out


def _layer_header(layer_dir, lk):
    """模板层文件的 layer / layer_desc 文案（找不到就按 lk 兜底）。"""
    names = sorted(n for n in os.listdir(layer_dir) if n.endswith(".yaml"))
    for n in names:
        try:
            with io.open(os.path.join(layer_dir, n), "r", encoding="utf-8", errors="replace") as f:
                d = yaml.safe_load(f)
        except Exception:  # noqa: BLE001
            continue
        if isinstance(d, dict) and d.get("layer"):
            return str(d.get("layer")), str(d.get("layer_desc") or "")
    return lk, "私有临时判据（仅本机）"


def _load_entries(path):
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except Exception as e:  # noqa: BLE001
        print("【参数错】yaml 读不了：%s（%s）" % (path, e))
        return None
    if not isinstance(data, list):
        print("【参数错】yaml 顶层必须是列表（一条一个 dict）：%s" % path)
        return None
    bad = [i for i, it in enumerate(data, 1) if not isinstance(it, dict)]
    if bad:
        print("【参数错】第 %s 项不是 dict" % "、".join(str(i) for i in bad))
        return None
    return data


def _check_entries(entries):
    """硬拒：ask / fail_hint 为空或 TODO:。返回 [(id, 字段, 实际值)]。"""
    bad = []
    for it in entries:
        ident = str(it.get("id") or "").strip() or "<无 id>"
        for f in REQUIRED:
            v = it.get(f)
            v = "" if v is None else str(v).strip()
            if not v or v.startswith(TODO):
                bad.append((ident, f, v or "（空）"))
    return bad


def cmd_build(args):
    entries = _load_entries(args.yaml)
    if entries is None:
        return 2

    bad = _check_entries(entries)
    if bad:
        print("【硬拒】以下条目的 ask / fail_hint 为空或以 `TODO:` 开头（exit 7，一字未写）：")
        for ident, f, v in bad:
            print("  - %s  %s = %s" % (ident, f, v))
        print("共 %d 处。按报告补成人话再跑；本工具不代写判据。" % len(bad))
        return 7

    ids = [str(it.get("id") or "").strip() for it in entries]
    if not all(ids):
        print("【参数错】有条目缺 id")
        return 2
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        print("【参数错】重复 id：%s" % "、".join(dup))
        return 2

    slug = args.slug.strip()
    if not slug:
        print("【参数错】--slug 不能为空")
        return 2

    tmpl = args.ruleset_template
    if not os.path.isabs(tmpl):
        tmpl = os.path.join(ROOT, tmpl)
    if not os.path.isdir(tmpl):
        print("【模板错】模板集不存在：%s" % args.ruleset_template)
        return 6
    ldirs = _layer_dirs(tmpl)
    if not ldirs:
        print("【模板错】模板集里没有 L*_* 层目录：%s" % _rel(tmpl))
        return 6

    groups = {}
    for it in entries:
        lk = re.match(r"\s*(L[0-9]+)", str(it.get("layer") or ""))
        lk = lk.group(1) if lk else ""
        if not lk:
            print("【层错】条目 %s 没有可识别的 layer（要 L1…L8）：%r"
                  % (it.get("id"), it.get("layer")))
            return 6
        if lk not in ldirs:
            print("【层错】条目 %s 的层 %s 在模板集里没有对应目录（模板有：%s）"
                  % (it.get("id"), lk, "、".join(sorted(ldirs))))
            return 6
        groups.setdefault(lk, []).append({k: v for k, v in it.items() if not k.startswith("_")})

    target = os.path.join(RULESETS, "_private_%s" % slug)
    rel_target = _rel(target)
    if os.path.exists(target):
        print("【已存在】%s 已存在。先手动删掉再生成（本工具不替人删旧目录）。" % rel_target)
        return 6

    # ── 计划 ──
    plan = [rel_target + "/META.yaml"]
    for lk in sorted(ldirs):
        sub = os.path.basename(ldirs[lk])
        plan.append("%s/%s/%s_%s.yaml（%d 条）" % (rel_target, sub, slug, lk, len(groups.get(lk, []))))
    plan.append(rel_target + "/packs/（build_packs 生成）")

    if args.dry_run:
        print("【dry-run】将写 %d 个文件，共 %d 条（不落盘）：" % (len(plan), len(entries)))
        for p in plan:
            print("  " + p)
        print("将跑：python build_packs.py --ruleset %s" % rel_target)
        return 0

    # ── 落盘 ──
    made = []
    try:
        os.makedirs(target)
        made.append(target)
        meta = {
            "name": "private_%s" % slug,
            "label_zh": "私有·%s（仅本机，不入库）" % slug,
            "version": "0.0.1",
            "default": False,
            "status": "本地自用：由 private_set.py build 生成，条目 ask/fail_hint 人工填写",
            "purpose": "候选来自 local/ 下的分析存档；上游出处不可正式复查或不允许演绎，"
                       "所以不进入库链、不写台账、不推送。",
            "note": "本集只含私有条目。要与正式集一起跑：\n"
                    "  python step_run.py --file <稿> --ruleset 'v0.2_promptwriting+%s'\n"
                    "不要在 META 里写 includes：build_packs 要求单集，写了会 exit 2。" % rel_target,
            "scope": "只在本机人工点名时生效；不对私有集跑 apply / lint / check_sources。",
        }
        _write_text(os.path.join(target, "META.yaml"),
                    yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=200))
        for lk in sorted(ldirs):
            sub = os.path.join(target, os.path.basename(ldirs[lk]))
            os.makedirs(sub, exist_ok=True)
            layer, layer_desc = _layer_header(ldirs[lk], lk)
            doc = {
                "unit": "私有 %s %s" % (slug, lk),
                "layer": layer,
                "layer_desc": layer_desc or "私有临时判据（仅本机）",
                "applies_if": "always",
                "items": groups.get(lk, []),
            }
            _write_text(os.path.join(sub, "%s_%s.yaml" % (slug, lk)),
                        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=200))
        os.makedirs(os.path.join(target, "packs"), exist_ok=True)
    except Exception as e:  # noqa: BLE001 —— 写盘失败也要回滚
        print("【写盘失败】%s；已删除本次新建目录" % e)
        _rollback(made)
        return 6

    # ── build_packs ──
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run([sys.executable, os.path.join(ROOT, "build_packs.py"),
                           "--ruleset", rel_target],
                          cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    if proc.returncode != 0:
        print("【build_packs 失败】exit %d，已回滚删除 %s" % (proc.returncode, rel_target))
        _rollback(made)
        return proc.returncode

    print("%s/ 已生成 %d 条；用法：python step_run.py --file <稿> --ruleset %s"
          % (rel_target, len(entries), rel_target))
    return 0


def _rollback(made):
    for p in reversed(made):
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="private_set.py",
        description="私有判据集：extract 出骨架（缺字段写 TODO:）／build 生成 rulesets/_private_<slug>/",
        epilog="本工具与 judge/step_run/pipeline/skill_intake 互不引用；私有结果不进公开仓库。")
    sub = ap.add_subparsers(dest="cmd")

    pe = sub.add_parser("extract", help="从报告抽候选 ID，产出 <slug>__skeleton.yaml 与 <slug>__TODO.md")
    pe.add_argument("--report", required=True, help="本地分析报告 report.md")
    pe.add_argument("--slug", required=True, help="风格名（作为文件名/集名后缀，如 zhang_yimou）")
    pe.add_argument("--out", required=True, help="输出目录（建议 out/_priv_test 这类已忽略目录）")

    pb = sub.add_parser("build", help="把填好的 yaml 生成为 rulesets/_private_<slug>/ 并跑 build_packs")
    pb.add_argument("--yaml", required=True, help="填好的骨架 yaml（顶层列表）")
    pb.add_argument("--slug", required=True, help="风格名（目标目录 rulesets/_private_<slug>/）")
    pb.add_argument("--ruleset-template", default=DEFAULT_TEMPLATE,
                    help="层目录与 layer 文案的模板集（默认 %s）" % DEFAULT_TEMPLATE)
    pb.add_argument("--dry-run", dest="dry_run", action="store_true", help="只打印将写哪些文件，不落盘")

    a = ap.parse_args(argv)
    if a.cmd == "extract":
        return cmd_extract(a)
    if a.cmd == "build":
        return cmd_build(a)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
