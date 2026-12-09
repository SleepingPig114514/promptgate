# -*- coding: utf-8 -*-
"""标签闸（S1.5）：$0 回归（不发模型）。

设计（用户 2026-12-09 定）：
  ① 起稿时必须让用户看到「本稿被判成什么风格/结构」，以及凭什么判的；
  ② 画风/题材这类是可选项，要摆给用户勾；单选轴（画风域、平台）只落一个，
     多选轴（内容、题材、阶段）可多个，结构里单镜/多镜互斥；
  ③ 没确认过不许进 L0 —— 标签决定跑 253 条还是最多 348 条，猜错整层白跑。
     确认 = 稿内写「## 声明」，或明确「就按推断的来」传 --tags-off。

跑法：python -B test_tag_gate.py
"""
import io
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import step_run  # noqa: E402

BODY = ("```text\nsubject_definitions:\n<Subject 1> is the seated figure.\n"
        "summary: Real-time 3D toon-shaded game render of <Subject 1> eating.\n"
        "[Shot 1] frames 0 to 96. <d>[Chinese] 你吃饭怎么这么客气啊</d>\n"
        "[Shot 2] frames 96 to 192.\n```\n")

DRAFT = """# t

## 原始信息

A1 谁在场：一人
A2 说什么：一句台词
A3 有什么道具：一只碗
A4 发生什么事：夹起一块肉

## 正文

""" + BODY


def _write(text):
    d = tempfile.mkdtemp(prefix="taggate-")
    p = os.path.join(d, "d.md")
    io.open(p, "w", encoding="utf-8", newline="\n").write(text)
    return p


class TagGate(unittest.TestCase):
    def test_no_declaration_blocks_until_decided(self):
        p = _write(DRAFT)
        st = {}
        rc = step_run.ensure_tags(p, st)
        self.assertEqual(rc, 7, "没写声明又没 --tags-off，必须拦住")
        self.assertFalse(st.get("tags_ack"), "被拦住时不许记成已确认")

    def test_tags_off_records_inferred(self):
        p = _write(DRAFT)
        st = {}
        rc = step_run.ensure_tags(p, st, tags_off=True)
        self.assertEqual(rc, 0)
        self.assertEqual(st.get("tags_ack"), "inferred")
        self.assertIn("toon_shaded", st.get("tags_judged") or [],
                      "三渲二必须从正文 toon-shaded 认出来（旧正则只认 cel-shaded，漏判）")

    def test_declaration_wins_and_passes(self):
        text = DRAFT.replace("## 正文", "## 声明\n\n| C1 | 画风 | 写实 |\n| C2 | 有台词 | 是 |\n\n## 正文")
        p = _write(text)
        st = {}
        rc = step_run.ensure_tags(p, st)
        self.assertEqual(rc, 0)
        self.assertEqual(st.get("tags_ack"), "declared")
        self.assertIn("realistic", st.get("tags_judged") or [], "声明优先于正文正则")
        self.assertNotIn("toon_shaded", st.get("tags_judged") or [],
                         "画风是单选：声明选了写实，就不许再带三渲二")

    def test_second_run_is_not_asked_again(self):
        p = _write(DRAFT)
        st = {"tags_ack": "inferred"}
        self.assertEqual(step_run.ensure_tags(p, st), 0)


class StyleDetection(unittest.TestCase):
    """画风识别：正文写 toon-shaded / photoreal / 赛璐璐 都要认。"""

    def test_style_words(self):
        import judge
        idx = judge.cond_index()
        for body, want in (("Real-time 3D toon-shaded game render.", "toon_shaded"),
                           ("a photoreal live-action frame", "realistic"),
                           ("赛璐璐二维动画质感", "cel_2d"),
                           ("full 3D CG cinematic render", "cg_3dcg")):
            tags, why, _w = judge.infer_tags("```text\n" + body + "\n```\n", idx)
            self.assertIn(want, tags, body)
            self.assertTrue(why.get(want), "每个标签都要有依据")


if __name__ == "__main__":
    unittest.main(verbosity=2)
