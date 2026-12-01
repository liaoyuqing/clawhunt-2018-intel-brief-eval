# -*- coding: utf-8 -*-
"""一致性检查脚本的单元测试（含反向测试：改动 1 个数字或日期必须报错）。"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import consistency_check as cc  # noqa: E402

CASES = cc.load_jsonl(os.path.join(ROOT, "data", "cases.jsonl"))


def first_policy_case():
    for c in CASES:
        if c["category"] == "policy":
            return c
    return CASES[0]


class TestConsistency(unittest.TestCase):
    def test_reference_brief_has_no_error(self):
        """参考简报自检必须零错误。"""
        errs = cc.check_dataset(CASES, cc.reference_briefs(CASES))
        self.assertEqual(errs, [], "参考简报不应有错误: %r" % errs[:3])

    def test_mutate_one_number_detected(self):
        """把摘要中的一个数字改掉，脚本必须报错并指出用例与来源。"""
        case = first_policy_case()
        items = [dict(x) for x in case["reference_brief"]]
        target = items[0]
        m = cc.QTY_RE.search(target["summary"])
        self.assertIsNotNone(m, "样例摘要应含有带单位的数字")
        mutated = target["summary"][:m.start(1)] + "999999" + target["summary"][m.end(1):]
        self.assertNotEqual(mutated, target["summary"])
        items[0] = dict(target, summary=mutated)
        errs = cc.check_case(case, items)
        kinds = [e["kind"] for e in errs]
        self.assertIn("number", kinds, "改动数字未被识别: %r" % errs)
        self.assertTrue(any(e["case_id"] == case["case_id"] and e["source_id"] == target["source_id"]
                            for e in errs), "错误未指出正确的用例/来源")

    def test_mutate_one_date_detected(self):
        """把摘要中的一个日期改掉，脚本必须报错。"""
        case = first_policy_case()
        items = [dict(x) for x in case["reference_brief"]]
        target = items[0]
        m = cc.DATE_ISO.search(target["summary"])
        self.assertIsNotNone(m, "样例摘要应含有日期")
        mutated = target["summary"][:m.start()] + "1999-01-01" + target["summary"][m.end():]
        items[0] = dict(target, summary=mutated)
        errs = cc.check_case(case, items)
        kinds = [e["kind"] for e in errs]
        self.assertIn("date", kinds, "改动日期未被识别: %r" % errs)
        self.assertTrue(any(e["case_id"] == case["case_id"] and e["source_id"] == target["source_id"]
                            for e in errs))

    def test_wrong_source_id_detected(self):
        """把来源编号指向错误的资讯，脚本必须报错。"""
        case = first_policy_case()
        items = [dict(x) for x in case["reference_brief"]]
        # S1 的摘要仍保留，但把来源编号改成 S2（内容与 S2 不符）
        items[0] = dict(items[0], source_id="S2")
        # 让 S2 缺失、S1 重复，构造出明显的错引
        errs = cc.check_case(case, items)
        kinds = {e["kind"] for e in errs}
        self.assertTrue(kinds & {"number", "date", "publisher", "dup", "cross"},
                        "错引来源未被识别: %r" % errs)

    def test_foreign_article_detected(self):
        """摘要中混入 context 之外的资讯（外部发布方），必须报错。"""
        case = first_policy_case()
        items = [dict(x) for x in case["reference_brief"]]
        items[0] = dict(items[0], summary=items[0]["summary"] + "另据《不存在的日报》报道。")
        errs = cc.check_case(case, items)
        self.assertTrue(any(e["kind"] == "cross" for e in errs),
                        "混入外部资讯未被识别: %r" % errs)

    def test_missing_item_detected(self):
        """少写一条简报，脚本必须报条数不一致。"""
        case = first_policy_case()
        items = [dict(x) for x in case["reference_brief"]][:-1]
        errs = cc.check_case(case, items)
        self.assertTrue(any(e["kind"] == "count" for e in errs), "缺条未被识别: %r" % errs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
