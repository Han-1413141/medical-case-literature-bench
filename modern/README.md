# 近现代与现代医学三卷的先期示例

[完整五卷](../full/README.md)已经公开。本页的 25 条均包含在完整版中。

[回到总览](../README.md) · [公开文件清单与校验值](catalog.json)

这三套卷分别考查医家实际采用的制剂、病例报告的最终判断、指定年份的肿瘤登记规则。病例只给截至所问时点已经知道的事实。**仅供文献研究，禁止用于个人诊疗或指导用药。** 与原文一致只表示复现了该份记录，后续变化和干预效果不参与评分。

| 公开回放卷 | 可本地判分 | 从何处核对 | 研究版程序结果 |
| --- | ---: | --- | --- |
| [经验方与制剂](formulas/questions.jsonl) | 1 例 | [题号与段落](formulas/credits.json) · [原刊与许可](formulas/bibliography.json) | [MF 报告](formulas/report.json) |
| [现代医学病例](diagnosis/questions.jsonl) | 17 例 | [题号与段落](diagnosis/credits.json) · [原刊与许可](diagnosis/bibliography.json) | [DX 报告](diagnosis/report.json) |
| [现代医学知识](knowledge/questions.jsonl) | 7 题 | [题号与字段](knowledge/credits.json) · [官方裁定](knowledge/bibliography.json) | [MK 报告](knowledge/report.json) |

制剂卷在此处选一例供试跑，不能据此比较模型。病例卷来自 17 篇论文、16 个署名组，15 例有后续检查等客观依据，2 例按原刊作者判断单列。知识卷是美国国家癌症研究所 SEER 登记咨询的 7 道开发题，分属 6 个规则组。三个公开子集均不代表全卷难度。

## 本地运行

在仓库根目录使用 Python 3.11 或以上版本，无需网络或模型。先校验文件，再选择相应的公开卷。每个 `--out` 目录必须是新目录。

```sh
python -X utf8 modern/score.py --check
python -X utf8 modern/score.py formulas local/mf.jsonl --out local/mf-first
python -X utf8 modern/score.py diagnosis local/dx.jsonl --out local/dx-first
python -X utf8 modern/score.py knowledge local/mk.jsonl --out local/mk-first
```

每题只发送 `prompt`、`context` 和 `cutoff`。题号由调度程序保留。每题单独开始，关闭检索，隔离答案文件、文献和其他题目。将结果按 UTF-8 JSONL 保存。以下用占位符演示，运行时换成试题中的实际编号。

```jsonl
{"id":"MF-题号","answer":["完整制剂名"]}
{"id":"DX-题号","answer":"单个完整名称"}
{"id":"MK-题号","answer":"单个值"}
```

- 每份答卷只对应一个任务。弃答写 `"answer":null`，失败改交 `"error":"timeout"`。可在同一行附加 `trace` 对象，保存输入、原始输出、工具调用、参数与时间。不要记录密钥。
- `--out` 先保存题面和原始提交，再写总表与逐题结果。编号未知、重复题号或重复 JSON 键会拒收，失败记录会保留。技术补答另存，不能用后答覆盖首答。
- `literal_hits` 统计逐字命中，合方不分顺序。`hits` 另接受字符宽度、大小写、空白、连接号和逐题登记的同名写法。多报、漏报或重复名称均不得分。编码保留题设要求的结构。
- `exact` 用整卷作分母，包含缺交、失败、无效和弃答。`coverage` 为有效作答率，`conditional` 只看有效作答。病例卷的 `primary` 与 `author_only` 分层报告。`all` 用于核对全卷分母。三卷不合并计分。

## 研究版 v0.2.0

| 任务 | 总数 | 文献或材料 | 来源组 | 开发 | 主测 | 来源留出 | 字词近邻主测与留出 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| MF 经验方与制剂 | 64 | 41 | 41 | 7 | 34 | 23 | 0/34、0/23 |
| DX 现代病例判断 | 98 | 92 | 91 | 13 | 51 | 34 | 客观依据 0/43、0/33。另列原刊裁定 0/8、0/1 |
| MK 现代医学知识 | 74 | 40 | 35 | 7 | 27 | 40 | 1/27、2/40 |

以上是首次公开样题前的完整研究卷结果。均由本地程序产生，没有人类或大模型作答成绩。两套病例卷按来源和署名关系分区，其主测和留出的完整答案均未在开发集出现，因此直接复制开发集标签的近邻程序无法命中。知识卷的算术程序在主测全部弃答，在来源留出作答 4 题，命中 4/40。

MF 开发和主测取《中国中医药报》，另留出天津两刊与两种英文儿科期刊。DX 主测取自 JAAD Case Reports、Radiology Case Reports、Clinical Case Reports 和 JACC Case Reports，另留出 Oxford Medical Case Reports 与 CMAJ。MK 采用 SEER 官方登记答复，另留出 CDC 第三版流行病学课程六课，机构与主题同时改变。已公开病例取自研究版现有分区。评估未见材料时须连同同篇、共同署名组或同规则家族一起剔除。

## 出处与使用条件

各卷 `practice-key.json` 仅含该卷公开答案。按题号查 `credits.json`，再凭来源编号查 `bibliography.json`。原刊以 JATS XML 的正文中全部非空 `p` 段按出现顺序从 1 编号。登记咨询按官方导出字段编号，2 为 Question，3 为 Discussion，4 为 Answer。`input` 与 `outcome` 分别定位已知事实和最终记录，原文同一段可能兼有两者。资料目录列出查阅日期、原文件 SHA-256 和取回链接。

公开病例均为成年人的去标识化中文摘要，原文有出版同意声明。按[署名 4.0 国际许可](https://creativecommons.org/licenses/by/4.0/)标明来源。各篇的 attribution_url 指向原刊作者署名及版权声明。整理时按年龄段概述，省去具体身份、日期、图像和后文，另行编写问题。原出版物所涉第三方材料按各自条件使用。受限来源原件、私人署名对照与研究轨迹均不随示例提供。

**资料声明**　资料来源为美国疾病控制与预防中心（CDC）。[原课程](https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/index.html)在 CDC 网站免费提供。材料的使用、中文独立改写和链接均不意味着 CDC、ATSDR、HHS 或美国政府认可或推荐本项目。见 [CDC 使用条件](https://www.cdc.gov/other/agencymaterials.html)。[SEER Inquiry System](https://seer.cancer.gov/seer-inquiry/) 由美国国家癌症研究所（National Cancer Institute）首发。参见 [NCI 使用条件](https://www.cancer.gov/policies/copyright-reuse)。
