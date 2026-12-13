"""Score public examples offline. Preserve the original model output separately."""
import argparse
import json
from pathlib import Path
import unicodedata
from summary import DATA, records, read


def strict(obj):
    result = dict(obj)
    if len(result) != len(obj):
        raise ValueError("一行 JSON 中存在重复字段")
    return result


def invalid_number(value):
    raise ValueError("数值应为标准 JSON 数值")


def submissions(path, expected):
    found = {}
    for n, line in enumerate(path.read_text("utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line, object_pairs_hook=strict, parse_constant=invalid_number)
        if not isinstance(row, dict) or set(row) not in ({"id", "answer"}, {"id", "error"}):
            raise ValueError(f"第 {n} 行需要 id 和 answer 或 error")
        key = row["id"]
        if not isinstance(key, str) or key not in expected or key in found:
            raise ValueError(f"第 {n} 行题号重复，或不属于该公开计分卷")
        found[key] = row
    return found


def normalize(value):
    return "".join(unicodedata.normalize("NFKC", value).split())


def check(condition):
    if not condition:
        raise ValueError("作答格式无效")


def ratio(n, d):
    return round(n / d, 8) if d else None


def grade(task, answer, reference):
    check(isinstance(answer, list) and 1 <= len(answer) <= 32)
    check(all(isinstance(v, str) and 0 < len(v.strip()) <= 100 for v in answer))
    submitted = [normalize(v) for v in answer]
    if task == "practice":
        expected = [normalize(v) for v in reference["formulas"]]
        return sorted(submitted) == sorted(expected), None
    slots = reference["slots"]
    exact = len(submitted) == len(slots) and all(
        x in {normalize(y) for y in accepted} for x, accepted in zip(submitted, slots)
    )
    return exact, None


def extra_metrics(rows, n, task):
    return {}


def score(task, path):
    keys = read(DATA / task / "practice-key.json")
    answers = submissions(path, keys)
    totals = dict(correct=0, wrong=0, abstain=0, invalid=0, error=0, missing=0)
    metrics = []
    for ident, reference in keys.items():
        if ident not in answers:
            totals["missing"] += 1
            continue
        row = answers[ident]
        if "error" in row:
            totals["error"] += 1
            continue
        if row["answer"] is None:
            totals["abstain"] += 1
            continue
        try:
            correct, result = grade(task, row["answer"], reference)
        except ValueError:
            totals["invalid"] += 1
            continue
        totals["correct" if correct else "wrong"] += 1
        metrics.append(result)
    n = len(keys)
    valid = totals["correct"] + totals["wrong"]
    return dict(task=task, scope="public_replay", n=n, valid=valid, counts=totals,
                coverage=ratio(valid, n), exact_all=ratio(totals["correct"], n),
                exact_answered=ratio(totals["correct"], valid), **extra_metrics(metrics, n, task))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=["practice", "knowledge"])
    parser.add_argument("answers", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        text = json.dumps(score(args.task, args.answers), ensure_ascii=False, indent=2)
        if args.out:
            with args.out.open("x", encoding="utf-8", newline="\n") as dst:
                dst.write(text + "\n")
        else:
            print(text)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
