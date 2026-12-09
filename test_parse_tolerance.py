# -*- coding: utf-8 -*-
"""判据回复的解析容错：$0 回归（不发模型）。

背景（2026-12-09 实测）：B 层一次真实调用，模型把 157 条全判了，但块数与条目数差 2，
旧逻辑「块数 != 条目 → 整遍作废」把整层判成「未判」，rc=7 作废重跑，白烧 12.7 万 token；
另一次重试模型直接返回 `record.py queue-done q…` 的工具调用残片，也归为「未解析」看不出根因。

跑法：python -B test_parse_tolerance.py
"""
import io
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import judge  # noqa: E402


def _items(names):
    return [{"id": "r%d" % i, "name": n} for i, n in enumerate(names, 1)]


NAMES = ["机位五数写死", "机位能否装下写到的动作", "写的动作这个景别拍不拍得到"]


class CountMismatch(unittest.TestCase):
    def test_extra_blocks_still_parse_by_name(self):
        # 模型多编了两块（把 output_format 的示例行也编了号）
        text = ("1. 【机位五数写死】通过\n"
                "2. 【机位能否装下写到的动作】不通过 ｜ 缺失：脚出画 ｜ 改法：<Subject 1> stays inside frame\n"
                "3. 【写的动作这个景别拍不拍得到】通过\n"
                "4. 【示例行·不该被编号】通过\n"
                "5. 【另一个示例】不通过\n")
        p = judge.parse_unit_output(text, _items(NAMES))
        got = [p["r%d" % i]["verdict"] for i in (1, 2, 3)]
        self.assertEqual(got, ["通过", "不通过", "通过"])
        self.assertEqual(p["r2"]["missing"], "脚出画")
        self.assertIn("Subject 1", p["r2"]["fix"])

    def test_missing_blocks_fall_back_by_name(self):
        # 条目比块多一条：多出来的那条必须报错，不许沿用别人的判定
        text = "1. 【机位五数写死】通过\n2. 【机位能否装下写到的动作】不通过\n"
        p = judge.parse_unit_output(text, _items(NAMES))
        self.assertEqual(p["r1"]["verdict"], "通过")
        self.assertEqual(p["r3"]["verdict"], "")
        self.assertTrue(p["r3"]["parse_error"])


class ToolCallBlob(unittest.TestCase):
    def test_dsml_blob_is_named(self):
        text = ('<｜｜DSML｜｜ calls>\r\n<｜｜DSML｜｜ invoke name="terminal">\r\n'
                '<｜｜DSML｜｜ parameter name="command">cd "…/promptgate" && python record.py '
                'queue-done q12091212388908</｜｜DSML｜｜ parameter>\r\n</｜｜DSML｜｜ invoke>')
        p = judge.parse_unit_output(text, _items(NAMES))
        self.assertTrue(all(not v["verdict"] for v in p.values()))
        self.assertTrue(all("工具调用残片" in v["parse_error"] for v in p.values()))


class ArchivedSample(unittest.TestCase):
    """真样本：那份被判「整遍作废」的原始回复，现在必须能判出结论。"""

    def test_archived_B_response_parses(self):
        raw = os.path.join(HERE, "out", "raw_B_s0_p1.txt")
        if not os.path.exists(raw):
            self.skipTest("归档样本不在（out/ 是临时区，已清），跳过")
        text = io.open(raw, encoding="utf-8").read()
        draft = os.path.abspath(os.path.join(
            HERE, "..", "..", "projects", "餐桌抢肉_20261205", "01_参考", "提示词",
            "对坐吃饭_原话_真测试_20261209.md"))
        if not os.path.exists(draft):
            self.skipTest("测试稿不在")
        d = [x for x in judge.merge_cond_tags(judge.all_units(), ["画风域/toon_shaded"])
             if (x.get("layer") or "").startswith("B")][0]
        items, _ = judge.active_items(d, judge.detect_features(io.open(draft, encoding="utf-8").read()))
        p = judge.parse_unit_output(text, items)
        ok = sum(1 for v in p.values() if v["verdict"])
        print("\n归档样本：%d 条 → 有效判定 %d 条" % (len(items), ok))
        self.assertGreaterEqual(ok, len(items) - 2, "块数偏差不该让整遍作废")


if __name__ == "__main__":
    unittest.main(verbosity=2)
