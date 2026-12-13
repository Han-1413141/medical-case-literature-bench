"""Offline inventory for a public AI benchmark. Standard library only."""
import hashlib
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def read(path):
    return json.loads(path.read_text("utf-8"))


def records(path):
    return [json.loads(row) for row in path.read_text("utf-8").splitlines() if row.strip()]


def check_files():
    meta = read(DATA / "catalog.json")
    for file, expected in meta["sha256"].items():
        path = DATA.parent / file
        if not path.resolve().is_relative_to(DATA.resolve()):
            raise ValueError("非法路径")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("文件已改变 " + file)
    return meta


if __name__ == "__main__":
    meta = check_files()
    report = read(DATA.parent / "full/manifest.json")
    print(meta["name"], "完整版公开题面与独立答案", report["items"])
    for task in report["assessments"]:
        print(" ", task["task"], task["items"], "独立分组", task["groups"])
    print("以下是原先的经方和医籍示例，已计入完整版。")
    for row in meta["assessments"]:
        print("实测" if row["task"] == "practice" else "知识", row["version"])
        print("  研究版", row["study_count"], row["unit"], "独立分组", row["groups"])
        print("  公开题面", row["distributed_questions"], "公开可判分", row["public_replay"])
        print(" ", row["limitations"])
