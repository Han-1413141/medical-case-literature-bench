"""医学研究五卷的离线出卷、评分和程序对照。只使用标准库。"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__:
    from .rules import TASKS, grade, read_json, records, render, require
else:
    from rules import TASKS, grade, read_json, records, render, require

BASE = Path(__file__).resolve().parent
SPLITS = ("dev", "test", "holdout")
DATA = {"questions.jsonl", "answers.jsonl", "evidence.jsonl", "bibliography.jsonl",
        "formula-names.json", "sample-map.jsonl"}


def digest(data):
    return sha256(data).hexdigest()


def compact(item):
    return json.dumps(item, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def lines(items):
    return "".join(compact(row) + "\n" for row in items).encode("utf8")


def index(name, key="id"):
    result = {}
    for row in records((BASE / name).read_bytes()):
        token = row[key]
        require(type(token) is str and token and token not in result, "编号空缺或重复 " + name)
        result[token] = row
    return result


class Suite:
    def __init__(self):
        manifest = (BASE / "manifest.json").read_bytes()
        self.version = digest(manifest)
        self.info = read_json(manifest)
        hashes = self.info["sha256"]
        require(set(hashes) == DATA, "清单缺项")
        for rel in DATA:
            require(digest((BASE / rel).read_bytes()) == hashes[rel], "文件校验失败 " + rel)
        self.questions = index("questions.jsonl")
        self.answers = index("answers.jsonl")
        self.evidence = index("evidence.jsonl")
        self.aliases = read_json((BASE / "formula-names.json").read_bytes())
        require(self.questions.keys() == self.answers.keys() == self.evidence.keys(), "题、答案、证据未对齐")
        require(len(self.questions) == self.info["items"] == 1198, "题量不符")

    def verify(self):
        refs = index("bibliography.jsonl", "catalog")
        group_splits = {}
        counts = defaultdict(Counter)
        groups = defaultdict(set)
        documents = defaultdict(set)
        for qid, q in self.questions.items():
            task, split = q["task"], q["split"]
            key, loc = self.answers[qid], self.evidence[qid]
            require(task in TASKS and split in SPLITS, qid)
            require(set(q) == {"task", "split", "id", "prompt"} and q["prompt"].strip(), qid)
            require(task == key["task"] == loc["task"], qid)
            require(group_splits.setdefault((task, loc["group"]), split) == split, "同一组跨区")
            groups[task].add(loc["group"])
            if task in ("classics", "knowledge"):
                for record in loc["sources"]:
                    ref = record["catalog"]
                    require(refs[ref]["track"] == task, qid)
                    documents[task].add(ref)
            else:
                require(loc["before"] and loc["decision"] and loc["cutoff"], qid)
                documents[task].add(loc["document"])
            replay = grade(task, render(task, key["answer"]), key, self.aliases)
            require(replay["exact"] == replay["literal"] == 1, "标准表无法回放 " + qid)
            counts[task][split] += 1
        require(set(counts) == set(TASKS), "任务未覆盖")
        require(len(refs) == 787, "来源目录计数错误")
        for row in self.info["assessments"]:
            task = row["task"]
            require(counts[task] == row["splits"] and sum(counts[task].values()) == row["items"], task)
            require(len(groups[task]) == row["groups"], "独立组数不符 " + task)
            require(len(documents[task]) == row["documents"], "材料数不符 " + task)
        examples = index("sample-map.jsonl", "example")
        require(len(examples) == len({r["id"] for r in examples.values()}) == 68, "示例数不符")
        require(all(self.questions[r["id"]]["task"] == r["task"] for r in examples.values()), "示例归属")
        return counts

    def paper(self, task, split, seed=41):
        require(task in TASKS and split in SPLITS, "未登记卷名或分区")
        chosen = [dict(id=qid, prompt=q["prompt"]) for qid, q in self.questions.items()
                  if q["task"] == task and q["split"] == split]
        chosen.sort(key=lambda q: digest((str(seed) + "/" + q["id"]).encode("utf8")))
        return chosen

    def baseline(self, task, split, seed=41, method="mode"):
        require(method in ("mode", "abstain"), "不存在的程序对照")
        require(split in ("test", "holdout"), "程序对照仅用于主测和来源留出")
        output = render(task, None)
        if method == "mode":
            pool = Counter()
            for q in self.paper(task, "dev"):
                answer = self.answers[q["id"]]["answer"]
                if task in ("practice", "formulas"):
                    answer = sorted(answer)
                pool[render(task, answer)] += 1
            output = min(pool, key=lambda name: (-pool[name], name))
        paper = self.paper(task, split, seed)
        form_hash = digest(lines(paper))
        return lines(dict(id=q["id"], attempt=1, input=q["prompt"], output=output,
                          form_sha256=form_hash, tools=[], error=None,
                          details={"method": method, "seed": seed, "offline": True}) for q in paper)


def aggregate(rows):
    n = len(rows)
    counts = Counter(r["status"] for r in rows)
    valid = counts["answered"]
    hits = sum(r["exact"] for r in rows)
    groups = defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r["exact"])
    means = [sum(v) / len(v) for v in groups.values()]
    return dict(n=n, hits=hits, literal_hits=sum(r["literal"] for r in rows),
                exact=hits / n if n else None, coverage=valid / n if n else None,
                conditional=hits / valid if valid else None, groups=len(groups),
                group_macro=sum(means) / len(means) if means else None,
                **{s: counts[s] for s in ("answered", "abstain", "missing", "error", "invalid")})


def report(task, rows):
    summary = {"all": aggregate(rows)}
    summary["by_level"] = {v: aggregate([r for r in rows if r["level"] == v])
                           for v in sorted({r["level"] for r in rows})}
    if task == "diagnosis":
        summary["primary"] = aggregate([r for r in rows if r["level"] != "原刊裁定"])
        summary["author_only"] = aggregate([r for r in rows if r["level"] == "原刊裁定"])
    if task == "practice":
        eligible = [r for r in rows if r["form"] in ("original", "combined_original", "modified", "combined_modified")]
        summary["modified_joint"] = dict(n=len(eligible), hits=sum(r.get("modified_joint") or 0 for r in eligible))
        for field in ("form", "scope"):
            summary["by_" + field] = {x: aggregate([r for r in rows if r[field] == x])
                                      for x in sorted({r[field] for r in rows})}
    return summary


def read_attempts(raw, questions, form_hash):
    submissions = defaultdict(dict)
    for row in records(raw):
        qid, attempt = row.get("id"), row.get("attempt", 1)
        require(type(qid) is str and qid in questions, "题号未收录或不属于本卷")
        require(type(attempt) is int and attempt >= 1, "试次必须为正整数")
        require(attempt not in submissions[qid], "同一题号与试次重复")
        if "input" in row:
            require(row["input"] == questions[qid], "输入与原题不同")
        if "form_sha256" in row:
            require(row["form_sha256"] == form_hash, "试卷校验值不同")
        if "tools" in row:
            require(type(row["tools"]) is list and all(type(x) is dict for x in row["tools"]), "工具记录错误")
        if "details" in row:
            require(type(row["details"]) is dict, "运行参数必须是对象")
        submissions[qid][attempt] = row
    for trial in submissions.values():
        require(max(trial) == len(trial), "从首答起需连续记录试次")
    return submissions


def one_trial(task, row, key, aliases):
    if row is None:
        return dict(status="missing", exact=0, literal=0)
    excluded = {"id", "attempt", "input", "tools", "details", "form_sha256", "error"}
    fields = set(row) - excluded
    invalid = dict(status="invalid", exact=0, literal=0)
    if row.get("error") is not None:
        error = row["error"]
        if fields <= {"output"} and ((type(error) is str and error.strip()) or (type(error) is dict and error)):
            return dict(status="error", exact=0, literal=0)
        return invalid
    if fields == {"output"}:
        value = row["output"]
    elif fields == {"answer"} or (task == "practice" and fields == {"answer", "modified"}):
        if "modified" in fields and (type(row["modified"]) is not bool or row["answer"] is None):
            return invalid
        value = render(task, row["answer"], row.get("modified"))
    else:
        return invalid
    return grade(task, value, key, aliases)


def evaluate(suite, task, split, raw, seed=41, out=None):
    paper = suite.paper(task, split, seed)
    public = lines(paper)
    if out is not None:
        out.mkdir(parents=True, exist_ok=False)
        (out / "submitted.jsonl").write_bytes(raw)
        (out / "questions.jsonl").write_bytes(public)
    try:
        form_hash = digest(public)
        submissions = read_attempts(raw, {q["id"]: q["prompt"] for q in paper}, form_hash)
        attempts = defaultdict(list)
        for q in paper:
            qid = q["id"]
            key, loc = suite.answers[qid], suite.evidence[qid]
            for number, row in sorted(submissions.get(qid, {1: None}).items()):
                result = one_trial(task, row, key, suite.aliases)
                result.update(id=qid, attempt=number, group=loc["group"], level=key["level"])
                if task == "practice":
                    result.update(form=key["form"], scope=key["scope"])
                attempts[number].append(result)
        summary = dict(task=task, split=split, seed=seed, manifest_sha256=suite.version,
                       form_sha256=form_hash, submission_sha256=digest(raw),
                       first=report(task, attempts[1]),
                       retries_only={str(n): report(task, attempts[n]) for n in sorted(attempts) if n > 1})
        if out is not None:
            (out / "results.jsonl").write_bytes(lines(r for n in sorted(attempts) for r in attempts[n]))
            (out / "scores.json").write_bytes((json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf8"))
        return summary
    except Exception as exc:
        if out is not None:
            (out / "failure.txt").write_text(str(exc), encoding="utf8")
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check", help="检查各卷、来源组和评分表")
    for command in ("draw", "baseline", "score"):
        cmd = sub.add_parser(command)
        cmd.add_argument("task", choices=TASKS)
        cmd.add_argument("split", choices=SPLITS)
        cmd.add_argument("file", type=Path)
        cmd.add_argument("--seed", default=41, type=int)
        if command == "score":
            cmd.add_argument("--out", type=Path)
        if command == "baseline":
            cmd.add_argument("--method", choices=("mode", "abstain"), default="mode")
    args = parser.parse_args()
    suite = Suite()
    if args.action == "check":
        for task, counts in suite.verify().items():
            print(task, sum(counts.values()), dict(counts))
        print("题面、答案与依据逐项对应", len(suite.questions))
        return
    if args.action == "score":
        result = evaluate(suite, args.task, args.split, args.file.read_bytes(), args.seed, args.out)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.action == "baseline":
        content = suite.baseline(args.task, args.split, args.seed, args.method)
    else:
        content = lines(suite.paper(args.task, args.split, args.seed))
    args.file.parent.mkdir(parents=True, exist_ok=True)
    with args.file.open("xb") as fp:
        fp.write(content)
    print(args.file, len(content.splitlines()), digest(content))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
