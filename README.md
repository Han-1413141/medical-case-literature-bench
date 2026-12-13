# 中医医案与现代医学 AI 基准集

**完整版已公开，共 1,198 题。** 900 条实测记录与 298 道知识题分成五卷，分别评分。原来的 68 道示例已在完整版中，不能重复计算。

[**下载 1,198 题完整 ZIP**](https://github.com/Han-1413141/tcm-case-bench/raw/refs/heads/main/downloads/tcm-case-bench-1198.zip) · [仅下载题面 JSONL](https://raw.githubusercontent.com/Han-1413141/tcm-case-bench/main/full/questions.jsonl) · [独立答案](full/answers.jsonl) · [逐题依据](full/evidence.jsonl) · [五卷说明](full/README.md) · [资料目录](full/bibliography.jsonl)

| 任务 | 开发 | 主测 | 来源留出 | 已公开 |
| --- | ---: | ---: | ---: | ---: |
| 经方实测 practice | 41 | 349 | 348 | **738 例** |
| 近现代经验方与制剂 formulas | 7 | 34 | 23 | **64 例** |
| 现代医学病例 diagnosis | 13 | 51 | 34 | **98 例** |
| 医籍文献 classics | 18 | 88 | 118 | **224 题** |
| 现代医学知识 knowledge | 7 | 27 | 40 | **74 题** |

本基准仅供文献研究。病例只要求复现公开记录中医家当时的选择或原刊判断，得分不能用来评估疗效或指导个人诊疗。独立测试时每次只发送一题的 `prompt`，不要给模型目录、答案或其他题目。题面和标准答案现已公开，使用时应注明可能存在训练语料重合。

## 试跑完整版

下载 ZIP 并解压，在包含 `full` 文件夹的目录使用 Python 3.11 或以上版本。无需联网。

```sh
python -X utf8 full/score.py check
python -X utf8 full/score.py draw practice test local/quiz.jsonl
python -X utf8 full/score.py baseline practice test local/mode.jsonl
python -X utf8 full/score.py score practice test local/mode.jsonl --out local/result
```

[五卷的题号、作答格式与评分规则](full/README.md) · [程序对照](full/baselines.json) · [下载包校验值](downloads/SHA256.txt)

## 从一例开始

以下为先期发布的示例和操作说明。

我们把已发表的病例整理成摘要，写到指定那次就诊为止，隐去方名和后续病程。**AI 能还原文献中实际记录的方名吗？**

> 女，五十多岁。既往健康，历次体检尿检未见异常。近日发热、咳嗽、倦怠和腰痛，次日开始面部及四肢水肿。数天后到当地诊所就诊，已诊断乙型流感。

这是[公开医案卷](data/practice/questions.jsonl)中的一例。问题停在当地医生开方前。模型只写原文所载的基础方名。合方可以调换顺序，多写或少写都不得分。公开卷统一空白和全半角后，逐一核对登记的方名。

本基准仅供文献研究。答对表示与文献相符，评分不涉及疗效，不能用于诊疗或指导用药。

另设[近现代与现代医学三卷](modern/README.md)，分别核对医家实际采用的制剂、原刊病例判断和肿瘤登记问题。

## 本地试一例

下载仓库，在根目录用 Python 3.11 或更高版本运行。无需联网或配置模型。

```sh
python -X utf8 example.py --check
```

按提示输入方名数组，例如 `["方名甲","方名乙"]`。这是格式示意。程序只显示回答是否与原文一致。想追溯这道题，可以用题号 `P-dc2d6343de457487a1` 查[题目与论文对照表](data/practice/credits.json)，再查[论文目录和许可](data/practice/bibliography.json)。

## 先期 68 道示例

| 公开卷 | 测什么 | 本地可判分 |
| --- | --- | ---: |
| [医案回顾](data/practice/questions.jsonl) | 还原本次就诊中医家实际选用的方剂 | 25 例 |
| [医籍知识](data/knowledge/questions.jsonl) | 核对古籍的版本、卷数和馆藏记录 | 18 题 |
| [经验方与制剂](modern/formulas/questions.jsonl) | 复现记录中的制剂全名，供试跑 | 1 例 |
| [现代医学病例](modern/diagnosis/questions.jsonl) | 复现原刊最终诊断，按证据分层 | 17 例 |
| [现代医学知识](modern/knowledge/questions.jsonl) | 按指定年度的登记规则判断 | 7 题 |

这里的示例是完整版的子集，可按[编号对照](full/sample-map.jsonl)去重。示例沿用自己的简化评分格式。完整版按五卷原有规则判分。

## 先期示例的评分

每次只给模型一题的病情摘要 `context`、记录截止点 `cutoff` 和问题 `prompt`。保留原始回答，再把每题的 `id` 和 `answer` 写成一行 JSON。假设医案卷的答卷文件名为 `answers.jsonl`，运行以下命令即可计分。

```sh
python -X utf8 score.py practice answers.jsonl
```

新三卷使用独立的[作答格式、评分器与研究报告](modern/README.md)。在仓库根目录执行 `python -X utf8 modern/score.py --check` 可检查三卷文件。每卷独立计分。

经方研究版用文字相似度查找相近医案的程序，在 349 道测试题中答对了 14 道。公开的 25 例另行计分，比较模型时请使用同一份卷。

[作答方法、研究结果和署名](GUIDE.md) · [医案研究报告](data/practice/report.json) · [医籍资料目录](data/knowledge/bibliography.json) · [五术 AI 基准集总目录](https://github.com/Han-1413141/five-arts-bench)
