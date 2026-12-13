"""只测公开文件和评分逻辑。标准答案回放属于测试夹具。"""
import json
import unittest

from modern import score as modern


def payload(rows):
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf8")


class ModernReplay(unittest.TestCase):
    def test_inventory_and_order(self):
        for task in modern.TASKS:
            records = modern.read_json((modern.BASE / task / "practice-key.json").read_bytes())
            rows = [{"id": k, "answer": v["answer"]} for k, v in records.items()]
            report, _ = modern.evaluate(task, payload(reversed(rows)))
            self.assertEqual(report["all"]["hits"], len(rows))
            if task == "diagnosis":
                self.assertEqual(report["primary"]["n"], 15)
                self.assertEqual(report["author_only"]["n"], 2)

    def test_denominators(self):
        ids = list(modern.read_json((modern.BASE / "knowledge/practice-key.json").read_bytes()))
        rows = [{"id": ids[0], "answer": None}, {"id": ids[1], "error": "timeout"},
                {"id": ids[2], "answer": ["x"]}, {"id": ids[3], "answer": "未知值", "trace": {}}]
        report, _ = modern.evaluate("knowledge", payload(rows))
        result = report["all"]
        self.assertEqual([result[k] for k in ("n", "answered", "abstain", "error", "invalid", "missing", "hits")],
                         [7, 1, 1, 1, 1, 3, 0])

    def test_combinations_and_synonyms(self):
        key = {"answer": ["甲", "乙"], "aliases": {"甲": ["A"]}}
        self.assertEqual(modern.judge("formulas", ["乙", "Ａ"], key), (False, True))
        self.assertEqual(modern.judge("formulas", ["甲"], key), (False, False))
        self.assertEqual(modern.judge("formulas", ["乙", "甲", "丙"], key), (False, False))
        with self.assertRaises(ValueError):
            modern.judge("formulas", ["甲", "乙", "A"], key)

    def test_rejects_duplicate_and_unknown(self):
        qid = next(iter(modern.read_json((modern.BASE / "diagnosis/practice-key.json").read_bytes())))
        row = {"id": qid, "answer": None}
        with self.assertRaises(ValueError):
            modern.evaluate("diagnosis", payload([row, row]))
        with self.assertRaises(ValueError):
            modern.evaluate("diagnosis", payload([{"id": "unknown", "answer": None}]))
        with self.assertRaises(ValueError):
            modern.read_json('{"id":"a","id":"b"}')
