"""现代三套公开回放卷的本地评分。仅供文献研究，不联网。"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

BASE = Path(__file__).resolve().parent
TASKS = ("formulas", "diagnosis", "knowledge")
PARTS = ("questions.jsonl", "practice-key.json", "credits.json", "bibliography.json", "report.json")


def require(test, reason):
    if not test:
        raise ValueError(reason)


def unique_fields(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "JSON 对象包含重复字段")
        data[key] = value
    return data


def bad_constant(value):
    raise ValueError("非法 JSON 数值 " + value)


def read_json(value):
    return json.loads(value, object_pairs_hook=unique_fields, parse_constant=bad_constant)


def records(raw):
    for line_no, line in enumerate(raw.decode("utf-8-sig").splitlines(), start=1):
        if line.strip():
            try:
                row = read_json(line)
                require(type(row) is dict, "每行须为 JSON 对象")
            except ValueError as exc:
                raise ValueError(f"第 {line_no} 行格式错误，{exc}") from exc
            yield row


def normalize(value):
    require(type(value) is str and 0 < len(value) <= 180, "须为单个非空字符串")
    name = unicodedata.normalize("NFKC", value).casefold().strip()
    require(name and not re.search(r"[\x00-\x1f\u200b\ufeff]", name), "含非法控制符")
    return re.sub(r"\s+", "", re.sub(r"[‐‑‒–—－−]", "-", name))


def judge(task, answer, key):
    """同时返回原名逐字匹配和登记同名匹配。"""
    target = key["answer"]
    if task == "formulas":
        require(type(answer) is list and 1 <= len(answer) <= 8, "须交名称数组")
        aliases = {}
        for name in target:
            for term in [name, *key["aliases"].get(name, [])]:
                token = normalize(term)
                require(aliases.setdefault(token, name) == name, "异名重复指向")
        labels = [normalize(x) for x in answer]
        resolved = [aliases.get(x) for x in labels]
        known = [r for r in resolved if r is not None]
        require(len(set(labels)) == len(labels) and len(set(known)) == len(known), "重复名称")
        return sorted(answer) == sorted(target), set(resolved) == set(target)
    token = normalize(answer)
    if key.get("kind") == "部位" and re.fullmatch(r"c\d{2}\.\d", token):
        token = token.replace(".", "")
    allowed = {normalize(x) for x in [target, *key["aliases"]]}
    return answer == target, token in allowed


def inventory():
    manifest = read_json((BASE / "catalog.json").read_bytes())
    require([a["task"] for a in manifest["assessments"]] == list(TASKS), "目录缺卷")
    hashes = manifest["sha256"]
    require(set(hashes) == {t + "/" + f for t in TASKS for f in PARTS}, "清单不完整")
    for rel, expected in hashes.items():
        raw = (BASE / rel).read_bytes()
        require(raw and sha256(raw).hexdigest() == expected, "校验失败 " + rel)
    for row in manifest["assessments"]:
        task = row["task"]
        folder = BASE / task
        qs = list(records((folder / "questions.jsonl").read_bytes()))
        gold = read_json((folder / "practice-key.json").read_bytes())
        credits = read_json((folder / "credits.json").read_bytes())
        refs = read_json((folder / "bibliography.json").read_bytes())
        require(all(set(q) == {"id", "context", "cutoff", "prompt"} for q in qs), "题面字段不合规")
        require(len(qs) == len(gold) == row["distributed_questions"] == row["public_replay"], "题量不符")
        require({q["id"] for q in qs} == set(gold) == set(credits), "编号不符")
        require(set(refs) == {c["source"] for c in credits.values()}, "资料目录缺项")
        require(sum(row["splits"].values()) == row["study_count"], "分区计数异常")
        for key in gold.values():
            require(judge(task, key["answer"], key) == (True, True), "评分表无法回放")
    return manifest


def evaluate(task, raw):
    require(task in TASKS, "未登记的任务")
    inventory()
    folder = BASE / task
    qs = list(records((folder / "questions.jsonl").read_bytes()))
    keys = read_json((folder / "practice-key.json").read_bytes())
    submitted = {}
    for row in records(raw):
        qid = row.get("id")
        require(type(qid) is str and qid in keys, "缺失或未知题号")
        require(qid not in submitted, "重复题号，补答请单独保存")
        submitted[qid] = row
    results = []
    for q in qs:
        qid = q["id"]
        key = keys[qid]
        row = submitted.get(qid)
        status = "missing"
        literal = matched = False
        if row is not None:
            fields = set(row) - {"id", "trace"}
            if "trace" in row and type(row["trace"]) is not dict:
                status = "invalid"
            elif fields == {"error"} and type(row["error"]) is str and row["error"].strip():
                status = "error"
            elif fields != {"answer"}:
                status = "invalid"
            elif row["answer"] is None:
                status = "abstain"
            else:
                try:
                    literal, matched = judge(task, row["answer"], key)
                    status = "answered"
                except ValueError:
                    status = "invalid"
        results.append(dict(id=qid, level=key["level"], status=status, literal=literal, match=matched))

    def metrics(items):
        counts = Counter(r["status"] for r in items)
        n = len(items)
        hits = sum(r["match"] for r in items)
        valid = counts["answered"]
        return dict(n=n, hits=hits, literal_hits=sum(r["literal"] for r in items),
                    exact=hits / n if n else None, coverage=valid / n if n else None,
                    conditional=hits / valid if valid else None,
                    **{k: counts[k] for k in ("answered", "missing", "invalid", "error", "abstain")})

    summary = {"task": task, "scope": "公开回放卷", "all": metrics(results)}
    if task == "diagnosis":
        summary["primary"] = metrics([r for r in results if r["level"] != "原刊裁定"])
        summary["author_only"] = metrics([r for r in results if r["level"] == "原刊裁定"])
    return summary, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="检查公开文件与评分表")
    parser.add_argument("task", choices=TASKS, nargs="?")
    parser.add_argument("answers", type=Path, nargs="?")
    parser.add_argument("--out", type=Path, help="新建目录保留原始答卷、试题和逐题结果")
    args = parser.parse_args()
    if args.check:
        for row in inventory()["assessments"]:
            print(row["task"], "公开可判分", row["public_replay"], "研究版", row["study_count"])
        return
    if not (args.task and args.answers):
        parser.error("请提供卷名与答卷，或使用 --check")
    raw = args.answers.read_bytes()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "submitted.jsonl").write_bytes(raw)
        (args.out / "questions.jsonl").write_bytes((BASE / args.task / "questions.jsonl").read_bytes())
    try:
        metrics, results = evaluate(args.task, raw)
        metrics["input_sha256"] = sha256(raw).hexdigest()
        metrics["catalog_sha256"] = sha256((BASE / "catalog.json").read_bytes()).hexdigest()
        report = json.dumps(metrics, ensure_ascii=False, indent=2)
        if args.out:
            (args.out / "scores.json").write_text(report + "\n", encoding="utf8")
            lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results)
            (args.out / "items.jsonl").write_text(lines, encoding="utf8")
        print(report)
    except (ValueError, OSError) as exc:
        if args.out:
            (args.out / "failure.txt").write_text(str(exc), encoding="utf8")
        raise


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit(str(error))
