# -*- coding: utf-8 -*-
"""t04 需求单内联 t05 落位 ＋ ask 数字源校验：零成本回归（不发模型）。

跑法（必须在 promptgate 内、或在已复制的独立副本里）：
    python -B test_intake_alignment.py

覆盖：
  1 t04plan 把 t05 落位（含理由片段）内联进每条候选；
  2 t05 缺行 / 缺文件 → exit 2，且点名缺的 ID；
  3 t04plan 入口拦「ask 数字不在 source 行」→ exit 2、不写需求单；
  4 数字确实在 source 行的正例放行（38 条既有条款 + 单条夹具）；
  5 t02 落盘闸（cmd_ai）拦缺源数字的 yaml 且不落盘；正例落盘。
"""
import argparse
import io
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

import skill_intake as si

HERE = os.path.dirname(os.path.abspath(__file__))
REQ = os.path.join(HERE, "out", "requests")
NARROW = os.path.join(REQ, "batch3_camera", "narrow_run", "02_条款_收窄.yaml")
NARROW_T05 = os.path.join(REQ, "batch3_camera", "narrow_run", "05_标签_落位_10.md")
FULL = os.path.join(REQ, "camera_language_02_条款.yaml")
FULL_T05 = os.path.join(REQ, "camera_language_05_标签_结果.md")
SRC = "skills/ksrsdv7/references/camera_language.md"

NARROW_IDS = ["sp_looking_room", "act_no_tears", "act_youth_clash", "cam_move_vocab",
              "cam_fpv_open_only", "sb_shot_function", "vis_light_physical",
              "wri_no_table_copy", "voice_footstep_gait", "seg_shots_per_prompt"]


def run(*args):
    return subprocess.run([sys.executable, "-B", os.path.join(HERE, "skill_intake.py"), *map(str, args)],
                          cwd=HERE, text=True, encoding="utf-8", errors="replace",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})


def cleaned_narrow(directory):
    """收窄副本去掉三处无出处数字（只用于让 t04plan 走到出需求单那一步）。"""
    with io.open(NARROW, encoding="utf-8") as f:
        text = f.read()
    for old, new in (("按 146–160 对照表", "按对照表"),
                     ("第 30 行起词表", "词表"),
                     ("规格组 15s/30s 条时", "规格组条时")):
        assert old in text, old
        text = text.replace(old, new)
    p = os.path.join(directory, "02_条款_收窄_清数字.yaml")
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return p


class T04T05Alignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="align-")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)

    def test_t05_placement_inlined_per_candidate(self):
        clauses = cleaned_narrow(self.tmp)
        prefix = os.path.join(self.tmp, "t04")
        p = run("t04plan", clauses, "--out", prefix, "--ruleset", "rulesets/v0.2_promptwriting",
                "--tag-plan", NARROW_T05)
        self.assertEqual(p.returncode, 0, p.stdout)
        body = ""
        for f in sorted(os.listdir(self.tmp)):
            if f.startswith("t04_") and f.endswith(".md"):
                with io.open(os.path.join(self.tmp, f), encoding="utf-8") as fh:
                    body += fh.read()
        for ident in NARROW_IDS:
            self.assertIn("- id: %s" % ident, body)
        lines = [ln for ln in body.splitlines() if ln.strip().startswith("# t05 落位：")]
        self.assertGreaterEqual(len(lines), len(NARROW_IDS), body[:2000])
        self.assertTrue(all("always" in ln for ln in lines), lines[:5])
        self.assertIn("t05 落位：%s" % si.rel(os.path.abspath(NARROW_T05)), p.stdout)

    def test_t05_missing_row_exits_nonzero_and_names_id(self):
        with io.open(NARROW_T05, encoding="utf-8") as f:
            text = f.read()
        lines = [ln for ln in text.splitlines()
                 if not (ln.startswith("|") and "act_no_tears" in ln)]
        self.assertLess(len(lines), len(text.splitlines()))
        broken = os.path.join(self.tmp, "t05_缺行.md")
        with io.open(broken, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        prefix = os.path.join(self.tmp, "missing")
        p = run("t04plan", cleaned_narrow(self.tmp), "--out", prefix,
                "--ruleset", "rulesets/v0.2_promptwriting", "--tag-plan", broken)
        self.assertEqual(p.returncode, 2, p.stdout)
        self.assertIn("act_no_tears", p.stdout)
        self.assertIn("缺这些 ID 的落位", p.stdout)
        self.assertFalse([f for f in os.listdir(self.tmp) if f.startswith("missing_")])

    def test_t05_file_missing_exits_nonzero(self):
        prefix = os.path.join(self.tmp, "nofile")
        p = run("t04plan", cleaned_narrow(self.tmp), "--out", prefix,
                "--ruleset", "rulesets/v0.2_promptwriting",
                "--tag-plan", os.path.join(self.tmp, "不存在.md"))
        self.assertEqual(p.returncode, 2, p.stdout)
        self.assertIn("t05 产物不存在", p.stdout)
        self.assertFalse([f for f in os.listdir(self.tmp) if f.startswith("nofile_")])


class AskNumberGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="numgate-")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)

    def test_unsourced_numbers_block_t04plan_without_writing(self):
        prefix = os.path.join(self.tmp, "narrow")
        p = run("t04plan", NARROW, "--out", prefix, "--ruleset", "rulesets/v0.2_promptwriting",
                "--tag-plan", NARROW_T05)
        self.assertEqual(p.returncode, 2, p.stdout)
        for needle in ("vis_light_physical", "146-160", "cam_move_vocab", "第30行",
                       "seg_shots_per_prompt", "15s", "30s", "t02 数字源校验未过"):
            self.assertIn(needle, p.stdout)
        self.assertFalse([f for f in os.listdir(self.tmp) if f.startswith("narrow_")],
                         "被拦时不许写出需求单")

    def test_sourced_numbers_pass_full_camera_batch(self):
        prefix = os.path.join(self.tmp, "full")
        p = run("t04plan", FULL, "--out", prefix, "--ruleset", "rulesets/v0.2_promptwriting",
                "--tag-plan", FULL_T05)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertTrue([f for f in os.listdir(self.tmp) if f.startswith("full_")])

    def test_unit_checker_passes_two_positive_clauses(self):
        items, _ = si.load_fragment(FULL)
        by_id = {it["id"]: it for it in items}
        # 这两条的 ask 数字（1-4 / 3.5-8s、0.5-1s）都逐字在 source 行里
        for ident in ("seg_shots_per_prompt", "cam_bezier_arc"):
            self.assertEqual(si.ask_number_violations({ident: by_id[ident]}), [], ident)

    def test_unit_checker_flags_three_real_defects(self):
        items, _ = si.load_fragment(NARROW)
        hits = si.ask_number_violations({it["id"]: it for it in items})
        got = {(h["id"], h["field"], h["token"]) for h in hits}
        self.assertIn(("vis_light_physical", "ask", "146-160"), got)
        self.assertIn(("cam_move_vocab", "ask", "第30行"), got)
        self.assertIn(("seg_shots_per_prompt", "ask", "15s"), got)
        self.assertIn(("seg_shots_per_prompt", "ask", "30s"), got)

    def test_code_names_are_not_numbers(self):
        # 域代号 C-1 / C-2、层号 L3、规格 85-100mm 都不是「数值要求」，不能抽成数字去核源；
        # 否则 render24 那 8 条会把 C-1 当成数字 1，被误判成缺原文数字。
        self.assertEqual(si.number_tokens("C-1 域镜头按 C-2 处理"), [])
        self.assertEqual(si.number_tokens("见 A-2 与 C-1"), [])
        self.assertEqual(si.number_tokens("L3 层 3 拍"), ["3"])
        self.assertEqual(si.number_tokens("85-100mm 镜头"), [])
        # 真数字仍必须抓到，不能因为豁免代号而放过
        self.assertEqual(si.number_tokens("146–160 帧内"), ["146-160"])
        self.assertEqual(si.number_tokens("第30行起"), ["第30行"])
        self.assertEqual(si.number_tokens("15s/30s 一段"), ["15s", "30s"])

    def test_apply_number_tokens_strip_bare_codes_keep_lens_numbers(self):
        # apply 的原文证据核对与入口闸同口径：无连字号的域/表代号（M1/A3/C4/A7/A2/L122）
        # 不算数量承诺——否则 render27/color01 六条合法条款会被误判「缺 ask 数值」。
        for code in ("M1", "A3", "C4", "A7", "A2", "L122", "C-1", "F2.8", "h264"):
            self.assertEqual(si.ask_number_tokens(code), set(), code)
        # 景别焦段这类真数值（不带 ASCII 字母前缀）仍参与核对，不放宽
        self.assertEqual(si.ask_number_tokens("中景 50mm、特写 85-100mm"), {"50", "85", "100"})
        self.assertEqual(si.ask_number_tokens("动作场 4:1 起"), {"4", "1"})
        self.assertEqual(si.ask_number_tokens("1-2 帧冲击格"), {"1", "2"})
        # 真数字前有字母也不吞：24fps 的 24 要留
        self.assertEqual(si.ask_number_tokens("一拍一 24fps"), {"24"})


class DupsTagPlanGate(unittest.TestCase):
    """dups --tag-plan 缺行必须拒，不许把该条静默归到 always 组。"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="dupsgate-")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)

    def test_missing_t05_row_aborts_dups(self):
        with io.open(NARROW_T05, encoding="utf-8") as f:
            lines = f.read().splitlines()
        drop = "act_no_tears"
        keep = [ln for ln in lines if drop not in ln]
        self.assertLess(len(keep), len(lines), "夹具里应有这一行")
        t05 = os.path.join(self.tmp, "t05_missing.md")
        with io.open(t05, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(keep) + "\n")
        p = run("dups", NARROW, "--ruleset", "rulesets/v0.2_promptwriting",
                "--tag-plan", t05, "--out-dir", os.path.join(self.tmp, "dups"))
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn(drop, p.stdout)
        self.assertNotIn("按 always 处理", p.stdout)


class AiWriteGate(unittest.TestCase):
    """cmd_ai 在写 t02 yaml 前拦缺源数字；用假 judge 模块，零调用。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="aiw-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.req = os.path.join(self.tmp, "x_02_抽取.md")
        with io.open(self.req, "w", encoding="utf-8") as f:
            f.write("# t02 需求单\n\n## 输出格式（严格按 yaml 片段）\n\n- 只输出 YAML。\n")
        self.old = sys.modules.get("judge")

    def tearDown(self):
        if self.old is None:
            sys.modules.pop("judge", None)
        else:
            sys.modules["judge"] = self.old

    def fake_judge(self, answer):
        fake = types.ModuleType("judge")
        fake.MAX_FILE_CHARS = 10 ** 9
        fake.OUT_DIR = self.tmp
        fake._call_judge_file = lambda *a, **k: (
            answer, {"input_tokens": 1, "output_tokens": 1}, 0.0, None)
        sys.modules["judge"] = fake

    def call(self, out):
        a = argparse.Namespace(request=self.req, out=out, exclude=None, reasoning=None,
                               max_chars=None, dry_run=False)
        return si.cmd_ai(a)

    def yaml(self, ask):
        return ("- id: gate_probe\n  scope: 分段\n  name: 探针\n  layer: L8\n"
                "  source: %s:115「每条prompt装1-4个镜头行；每镜3.5-8s」\n"
                "  ask: |\n    %s\n  fail_hint: 把超过 4 镜的 prompt 拆成两条。\n" % (SRC, ask))

    def test_bad_number_refused_without_writing(self):
        out = os.path.join(self.tmp, "bad.yaml")
        self.fake_judge(self.yaml("每条 prompt 是否装 15 个镜头行？"))
        rc = self.call(out)
        self.assertEqual(rc, 2)
        self.assertFalse(os.path.exists(out), "拒写时不许落盘")
        sys.stdout.flush()

    def test_good_number_written(self):
        out = os.path.join(self.tmp, "good.yaml")
        self.fake_judge(self.yaml("每条 prompt 是否只装 1-4 个镜头行，且每镜 3.5-8s？"))
        rc = self.call(out)
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(out))
        with io.open(out, encoding="utf-8") as f:
            self.assertIn("gate_probe", f.read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
