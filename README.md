# 医案与医学文献复现 AI 基准集

**一份医案在开方前停笔，模型能还原医家当时选用的方剂吗？** 换成一条古籍目录，模型能否分清谁辑书、谁刻书，以及哪家图书馆收藏了这个版本？

![五卷共 1,198 题。经方 738 例，经验方与制剂 64 例，现代医学病例 98 例，医籍 224 题，现代医学知识 74 题](assets/overview.svg)

**[下载 1,198 题及评分器](https://github.com/Han-1413141/medical-case-literature-bench/raw/refs/heads/main/downloads/tcm-case-bench-1198.zip)** · [只取题面](https://raw.githubusercontent.com/Han-1413141/medical-case-literature-bench/main/full/questions.jsonl) · [答案](full/answers.jsonl) · [逐题依据](full/evidence.jsonl) · [787 份来源](full/bibliography.jsonl) · [校验值](downloads/SHA256.txt)

三份病例卷记录原刊的选方或判断，两份知识卷核对文献和指定年度的规则。五卷分别评分。**本项目用于医学文献研究，成绩衡量与原记录的吻合程度，不评价疗效，也不用于个人诊疗。**

## 从一道题追到原书目

> 《国家珍贵古籍名录》第二批有两条《古今医统大全》一百卷的陈长卿刻本著录。若有人把刻者写成辑者，应怎样更正？请写出辑者，再按高校馆、省级馆的顺序写出两家藏书机构全名。

这道[开发题](full/questions.jsonl#L173)同时考查责任者和馆藏信息。三个位置依次核对，只答书名或刻者都无法得分。

<details>
<summary>展开答案和文献定位</summary>

辑者是徐春甫。两家收藏机构依次是南京中医药大学图书馆、四川省图书馆。陈长卿在这两条著录中都是刻者。

沿题号 `45e4e27e1fba8f65cbae` 可查到[依据和名录序号 04613–04614](full/evidence.jsonl#L1106)，再用资料编号找到[对应的书目来源](full/bibliography.jsonl#L496)。

</details>

病例题采用不同的材料边界。比如[早期医案示例](data/practice/questions.jsonl#L19)只保留就诊时已知的摘要，隐去处方和之后的病程。经方卷使用方名数组，合方不计先后，漏写或多写均不得分。[方名异体与逐案别称](full/README.md)按登记范围处理。

## 选一份卷

| 任务 | 开发 | 主测 | 来源留出 | 合计 |
| --- | ---: | ---: | ---: | ---: |
| 经方选用 `practice` | 41 | 349 | 348 | **738** |
| 近现代经验方与制剂 `formulas` | 7 | 34 | 23 | **64** |
| 现代医学病例判断 `diagnosis` | 13 | 51 | 34 | **98** |
| 医籍著录与文献 `classics` | 18 | 88 | 118 | **224** |
| 现代医学知识 `knowledge` | 7 | 27 | 40 | **74** |

在 98 例现代病例里，87 例有后续检查、病理等客观依据，11 例按原刊裁定。两类结果分别报告。题面和答案均已公开，分区沿用研究时的设计。医籍题可以按编号追到书目，完整版的病例编号与来源总目录未公开逐案对应。

完整版每题单开会话，只发送当前题的 `prompt`。早期医案示例须同时发送 `context`、`cutoff` 和 `prompt`。来源、病例对照和答案留在评分端。

## 离线复现一项程序成绩

解压完整 ZIP，在包含 `full` 目录的位置用 Python 3.11 或更新版本运行。以下命令先检查文件，再导出经方测试卷，用开发卷中最常见的答案作答并计分。

```sh
python -X utf8 full/score.py check
python -X utf8 full/score.py draw practice test local/quiz.jsonl
python -X utf8 full/score.py baseline practice test local/mode.jsonl
python -X utf8 full/score.py score practice test local/mode.jsonl --out local/result
```

在 `local/result/scores.json` 中查看 `first.all.hits`，应与[随包保存的程序成绩](full/baselines.json)一致，349 题中命中 **11 题**。重跑时请更换输出文件和目录名。早期研究中按字词相似度查找近邻的程序命中 **14/349**，两份记录使用不同方法。未答、弃答、失败和无效回答都留在全卷分母内。

<details>
<summary>以前下载过 68 道示例，应该用哪个评分器？</summary>

68 道示例都在完整版内。[编号对照表](full/sample-map.jsonl)可以定位原题。若使用早期格式，[25 例经方](data/practice/questions.jsonl)和[18 道医籍题](data/knowledge/questions.jsonl)用根目录的 `score.py`，另外 25 道用 [`modern/score.py`](modern/README.md)。在完整仓库中运行 `python -X utf8 example.py --check` 可以交互试答一例。完整五卷统一使用 `full/score.py`。

</details>

[五卷答题与评分规则](full/README.md) · [研究方法与署名](GUIDE.md) · [原医案研究报告](data/practice/report.json) · [五术 AI 基准集](https://github.com/Han-1413141/five-arts-bench)
