"""完整版的本地测试。不请求网络，不运行受试模型。"""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from full.score import BASE, Suite, evaluate, lines, records
from full.rules import TASKS, grade, render


class FullRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = Suite()

    def test_full_set_and_sample_map(self):
        result = self.suite.verify()
        expected = dict(practice=738, classics=224, formulas=64, diagnosis=98, knowledge=74)
        self.assertEqual({key: sum(row.values()) for key, row in result.items()}, expected)
        sample_ids = set()
        for path in ("data/practice", "data/knowledge", "modern/formulas", "modern/diagnosis", "modern/knowledge"):
            sample_ids.update(q["id"] for q in records((BASE.parent / path / "questions.jsonl").read_bytes()))
        linked = {r["example"] for r in records((BASE / "sample-map.jsonl").read_bytes())}
        self.assertEqual(sample_ids, linked)
        for qid, q in self.suite.questions.items():
            if q["task"] in ("practice", "diagnosis", "formulas"):
                self.assertFalse({"catalog", "url", "credit", "team", "principal"} & set(self.suite.evidence[qid]))
                self.assertNotRegex(q["prompt"], r"住院号|身份证号|患者姓名|https?://|日期为\d+")

    def test_key_replay_and_order(self):
        for task in TASKS:
            for split in ("dev", "test", "holdout"):
                paper = self.suite.paper(task, split, seed=927)
                answer = lines(dict(id=q["id"], answer=self.suite.answers[q["id"]]["answer"]) for q in reversed(paper))
                summary = evaluate(self.suite, task, split, answer)["first"]
                self.assertEqual(summary["all"]["hits"], len(paper))
                self.assertEqual(summary["all"]["literal_hits"], len(paper))
                if task == "diagnosis":
                    self.assertEqual(summary["primary"]["n"] + summary["author_only"]["n"], len(paper))

    def test_errors_and_retries(self):
        task, split = "formulas", "dev"
        first, second, third, fourth, *_ = self.suite.paper(task, split)
        qid = first["id"]
        rows = [
            dict(id=qid, error="network timeout", tools=[], input=first["prompt"]),
            dict(id=qid, attempt=2, answer=self.suite.answers[qid]["answer"]),
            dict(id=second["id"], answer=None),
            dict(id=third["id"], output='{"方名":["甲"],"方名":["乙"]}'),
            dict(id=fourth["id"], answer=["模拟无匹配"]),
        ]
        scores = evaluate(self.suite, task, split, lines(rows))
        stats = scores["first"]["all"]
        self.assertEqual([stats[k] for k in ("n","answered","error","invalid","abstain","missing","hits")],
                         [7, 1, 1, 1, 1, 3, 0])
        self.assertEqual(scores["retries_only"]["2"]["all"]["hits"], 1)
        for rejected in ([rows[1]], [rows[0], rows[0]], [dict(id="alien", answer=None)],
                         [dict(id=qid, answer=None, form_sha256="wrong")],
                         [dict(id=qid, answer=None, input="wrong")]):
            with self.assertRaises(ValueError):
                evaluate(self.suite, task, split, lines(rejected))

    def test_rules(self):
        key = dict(answer=["甲方","乙方"], form="combined_modified", local_aliases={"别称":"甲方"})
        self.assertEqual(grade("practice", render("practice", ["乙方","别称"], True), key, {})["modified_joint"], 1)
        self.assertEqual(grade("practice", render("practice", ["别称","甲方","乙方"]), key, {})["status"], "invalid")
        self.assertEqual(grade("practice", render("practice", ["甲方"]), key, {})["exact"], 0)
        key = {"accepted":[["四","4"], ["甲"]]}
        self.assertEqual(grade("classics", render("classics", ["４","甲"]), key, {})["exact"], 1)
        self.assertEqual(grade("classics", render("classics", ["甲","4"]), key, {})["exact"], 0)
        key = dict(answer="C012", kind="部位", aliases=[])
        self.assertEqual(grade("knowledge", render("knowledge", "C01.2"), key, {})["exact"], 1)
        self.assertEqual(grade("diagnosis", render("diagnosis", ["甲","乙"]), key, {})["status"], "invalid")

    def test_preserve_invalid_submission(self):
        raw = b'{"id":"1","id":"2"}\n'
        with TemporaryDirectory() as t:
            dest = Path(t) / "failed"
            with self.assertRaises(ValueError):
                evaluate(self.suite, "classics", "dev", raw, out=dest)
            self.assertEqual((dest / "submitted.jsonl").read_bytes(), raw)
            self.assertTrue((dest / "failure.txt").is_file())
            with self.assertRaises(FileExistsError):
                evaluate(self.suite, "classics", "dev", b"", out=dest)

    def test_bundle(self):
        with ZipFile(BASE.parent / "downloads/tcm-case-bench-1198.zip") as archive:
            self.assertIsNone(archive.testzip())
            expected = {f.relative_to(BASE.parent).as_posix() for f in BASE.iterdir() if f.is_file()}
            self.assertEqual(set(archive.namelist()), expected)
            for name in expected:
                self.assertEqual(archive.read(name), (BASE.parent / name).read_bytes())
