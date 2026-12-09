# -*- coding: utf-8 -*-
"""待改清单的「结清」闸门：$0 回归（不发模型）。

口径来自用户原话：**判据给了「不通过」就改；票数只在两条判断互相冲突时用来定优先级，
低分不得成为不改的理由。** 不采纳只认两类：①与稿内已核数字/已定事实冲突；
②会破坏已定镜头意图。

跑法：python -B test_closure_gate.py
"""
import io
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import step_run  # noqa: E402


def _draft(items):
    """造一份只有待改清单的稿子，items 是清单行（不含缩进）。"""
    body = "\n".join("  " + x for x in items)
    return "# t\n\n## 待改清单（脚本维护 · 未勾完不许进下一层） ｜ A\n" + body + "\n\n## 其他\n"


class RefusalRule(unittest.TestCase):
    def test_vote_count_is_not_a_reason(self):
        for bad in ("不采纳：票数低，只 1/5 通过",
                    "不采纳：摇摆项，单遍提出无印证",
                    "不采纳：多数票为通过",
                    "不采纳：占比不足"):
            ok, why = step_run._refusal_ok("- [ ] x：不通过（票数 1/5） ｜ L2 ｜ " + bad)
            self.assertFalse(ok, bad)
            self.assertTrue(why, bad)

    def test_conflict_with_verified_number_is_a_reason(self):
        ok, why = step_run._refusal_ok(
            "- [ ] x：不通过 ｜ L1 ｜ 不采纳：与已定机位 1.10 m 冲突（Shot 1 机位五数已核）")
        self.assertTrue(ok, why)

    def test_conflict_with_locked_intent_is_a_reason(self):
        ok, why = step_run._refusal_ok(
            "- [ ] x：不通过 ｜ L2 ｜ 不采纳：改法要改镜数，与分镜表两镜硬切矛盾")
        self.assertTrue(ok, why)

    def test_short_or_unanchored_reason_rejected(self):
        self.assertFalse(step_run._refusal_ok("- [ ] x 不采纳：不好")[0])
        self.assertFalse(step_run._refusal_ok(
            "- [ ] x 不采纳：这条写得不太对可以再想想")[0])


class TodoStatus(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="closure-")
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp, True))

    def _status(self, items):
        p = os.path.join(self.tmp, "d.md")
        io.open(p, "w", encoding="utf-8", newline="\n").write(_draft(items))
        return step_run._todo_status(p), step_run._todo_bad_refusals(p)

    def test_vote_based_refusal_stays_open(self):
        (left, rate), bad = self._status([
            "- [ ] a：不通过（票数 1/5） ｜ L2 ｜ 不采纳：票数低",
            "- [ ] b：不通过（票数 5/5） ｜ L1",
        ])
        self.assertEqual(left, 2, "以票数结清的那条必须仍算未结清")
        self.assertEqual(len(bad), 1)
        self.assertEqual(rate, "0/2")

    def test_real_edits_and_true_conflicts_close(self):
        (left, rate), bad = self._status([
            "- [x] a：不通过 ｜ L2 ｜ 处理：补了眨眼与呼吸",
            "- [ ] b：不通过 ｜ L1 ｜ 不采纳：与已定机位 1.10 m 冲突（Shot 1）",
        ])
        self.assertEqual(left, 0)
        self.assertEqual(bad, [])
        self.assertEqual(rate, "2/2")


class RealDraft(unittest.TestCase):
    """真稿：结论只许与稿内实际勾选一致——不许把「还没处理」报成 0，也不许反过来。"""

    def test_real_test_draft_status_is_consistent(self):
        p = os.path.abspath(os.path.join(
            HERE, "..", "..", "projects", "餐桌抢肉_20261205", "01_参考", "提示词",
            "对坐吃饭_原话_真测试_20261209.md"))
        if not os.path.exists(p):
            self.skipTest("真测稿不在，跳过（不伪造通过）")
        left, rate = step_run._todo_status(p)
        bad = step_run._todo_bad_refusals(p)
        done, total = (int(x) for x in rate.split("/"))
        print("\n真稿：未结清 %d 条，采纳率 %s，坏理由 %d 条" % (left, rate, len(bad)))
        self.assertEqual(left + done, total, "未结清 + 已结清 必须等于清单条数")
        self.assertEqual(bad, [], "靠票数/摇摆结清的不许算数")


if __name__ == "__main__":
    unittest.main(verbosity=2)
