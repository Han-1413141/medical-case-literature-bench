# 医案与医学文献复现 AI 基准集 · 选卷、计分与查证

[项目首页](README.md) · [下载五卷及离线评分器](https://github.com/Han-1413141/medical-case-literature-bench/raw/refs/heads/main/downloads/tcm-case-bench-1198.zip) · [完整版操作手册](full/README.md) · [新旧题号对照](full/sample-map.jsonl)

**完整版共 1,198 题，分五卷独立计分。** 900 道病例题只给出指定时点已知的事实，核对原文记载的选方、制剂或判断。298 道知识题按指定版本的文献、登记规则或课程答案核对。仅供文献研究，得分不衡量疗效，也不用于个人诊疗。

## 选对试卷和评分器

早期的 68 道示例全部收入完整版。其中 25 例经方示例均取自来源留出卷。如果曾用这些示例调试模型，报告留出成绩时应说明重合范围。

| 完整版任务 | 开发 | 主测 | 来源留出 | 合计 | 早期示例取自哪里 |
| --- | ---: | ---: | ---: | ---: | --- |
| 经方 `practice` | 41 | 349 | 348 | 738 | 留出 25 例 |
| 经验方与制剂 `formulas` | 7 | 34 | 23 | 64 | 留出 1 例 |
| 现代病例 `diagnosis` | 13 | 51 | 34 | 98 | 开发 3 例、主测 9 例、留出 5 例 |
| 医籍文献 `classics` | 18 | 88 | 118 | 224 | 开发 18 题 |
| 现代医学知识 `knowledge` | 7 | 27 | 40 | 74 | 开发 7 题 |

**同一个参数 `knowledge` 在不同脚本里指向不同的卷。** 根目录的 `score.py knowledge` 评 18 道医籍示例。完整版用 `classics` 表示医籍，`knowledge` 表示现代医学知识。跨版本查题时，先通过[对照表](full/sample-map.jsonl)找到对应的题号，作答时以相应版本的题面为准。

| 使用场景 | 评分器 | 模型可见内容 |
| --- | --- | --- |
| 完整版五卷 | [full/score.py](full/score.py) | 只发当前题的 `prompt`，内含完整问题和格式要求 |
| 早期经方与医籍示例 | [score.py](score.py) | 经方发 `context`、`cutoff` 和 `prompt`，医籍只发 `prompt` |
| [早期制剂、现代病例与现代知识示例](modern/README.md) | [modern/score.py](modern/score.py) | 每题发 `context`、`cutoff` 和 `prompt` |

每题单独开启会话，关闭检索。题号、来源、标准答案和其他题目由调度端保管。试卷与答案已经公开，复测请注明使用的版本、分区和已知的训练或调试重合。

## 从一份基线报告读懂分数

在仓库根目录或解压后包含 `full` 的目录中，用 Python 3.11 或以上版本运行以下命令。程序从经方开发卷中找出出现次数最多的完整答案，用它回答主测卷的每一道题。全程离线，文件和结果目录请使用新名称。

```sh
python -X utf8 full/score.py check
python -X utf8 full/score.py baseline practice test local/mode.jsonl
python -X utf8 full/score.py score practice test local/mode.jsonl --out local/result
```

[经方主测的基线](full/baselines.json)答完了 349 题，命中 11 题。打开 `local/result/scores.json` 的 `first.all`，可以看到全卷命中率 `exact` 为 11/349，覆盖率 `coverage` 为 100%。若有弃答、失败、无效或缺交，`exact` 仍用整卷作分母，`conditional` 只用有效作答数。补测另列在 `retries_only`，首答保持原样。

- **经方与制剂**按完整名称集合核对。合方顺序可换，漏报、多报或重复均不得分。完整版分别列出字面和规范化命中，后者按登记异名匹配。经方还按逐案简称和合称处理，另报方名与加减同时答对的次数。早期 25 例经方示例只统一空白与字符宽度后核对名称。
- **现代病例**交一个完整名称。98 例中有 87 例可用后续检查、病理等证据核对，记入 `primary`。另 11 例以原刊作者判断为准，单列为 `author_only`。早期 17 例的对应数量为 15 例和 2 例。
- **医籍与现代知识**分别提交有序字符串数组和单个字符串。医籍逐格核对，各格可用的写法见[答案表](full/answers.jsonl)中的 `accepted`。现代知识按题设年份和编码格式核对。

## 复查早期结果

早期示例的答卷每行包含 `id` 和 `answer`。主动弃答写 `"answer":null`，调用失败用 `"error":"timeout"` 等错误记录替代答案。补答另存。以下命令读取已保存的两份示例答卷，须在完整仓库的根目录执行。

```sh
python -X utf8 score.py practice local/answers.jsonl
python -X utf8 score.py knowledge local/knowledge.jsonl
```

原研究卷的程序成绩按当时的完整分区计算。[经方 0.8.0](data/practice/report.json)的 `tfidf` 方法按字词相似度选取近邻，主测命中 14/349，留出命中 7/348。[医籍 0.6.0](data/knowledge/report.json)的 `arithmetic` 方法在主测只答了 6 题，答对 2 题，全卷成绩为 2/88，留出为 0/118。早期示例的答卷须单独计分。

## 从题号查到原始资料

**医籍与现代知识**可以逐题查阅原始出处。以[《古今医统大全》一题](full/questions.jsonl#L173)为例，题中区分刻者和辑者，并要求按馆藏类型依次作答。用题号在[逐题依据](full/evidence.jsonl#L1106)中找到著录号 04613–04614，再用 `catalog` 查[第二批《国家珍贵古籍名录》](full/bibliography.jsonl#L496)。证据表同时记录页码位置和对应页面的 SHA-256。

医籍卷的 224 题涉及 134 份材料，按 163 个文献家族分区。开发与主测共用 5 份名录文件，其中 14 个页面同时含两区引用的记录。两区查考的具体著录位置不同。比较跨来源表现时，应区分文献家族、目录文件与页面。

**病例**按原文时间顺序划定截止点。经方卷的 738 例取自 60 个发布来源的 480 篇资料，按医家或共同署名关系分为 310 组。663 例考查本次病程的首次选方，75 例限定在后续某次诊察。614 例在当次处方中写明方名，另 124 例通过同一医案的按语或后续诊察记录确认方名。

完整版病例的 `document` 是独立编号。证据表保留分组、截止点、已知事实和最终判断的段落位置，不提供全量病例与书目 `catalog` 的对应表。公开题面删去了患者姓名和联系方式，仓库不分发病历原件与私人署名对照。

早期示例保留原有署名资料。[经方示例第 19 行](data/practice/questions.jsonl#L19)可经[题号对照](full/sample-map.jsonl#L24)找到[完整版同一例](full/questions.jsonl#L455)，也可经[来源编号](data/practice/credits.json#L6)查阅[出版署名和许可](data/practice/bibliography.json#L627-L641)。早期 25 例经方示例依据 23 篇 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 或 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) 论文，经过中文概述、时间截断、身份信息简化和重新出题。其他资料按各自出版条款使用。

[京都大学资料署名](data/knowledge/京都大学图像署名.md) · [日本国立国会图书馆书目署名](data/knowledge/日本国立国会图书馆书目署名.md) · [五术基准集总目录](https://github.com/Han-1413141/five-arts-bench)
