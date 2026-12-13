# 医学文献评测完整版 1.0.0

**1,198 道开放题全部可下载。** 三套病例实测只评最终选择或判断，两套知识卷核对文献与指定规则。五卷分别统计，禁止相加排名。仅供研究，非个人诊疗或用药建议。

[下载完整 ZIP](https://github.com/Han-1413141/medical-case-literature-bench/raw/refs/heads/main/downloads/tcm-case-bench-1198.zip) · [全部题面](https://raw.githubusercontent.com/Han-1413141/medical-case-literature-bench/main/full/questions.jsonl) · [全部答案](answers.jsonl) · [逐题依据](evidence.jsonl) · [来源总目录](bibliography.jsonl) · [校验值](manifest.json) · [旧示例对照](sample-map.jsonl)

| 任务 | 题量 | 资料数 | 独立分组 | 开发 / 主测 / 来源留出 |
|---|---:|---:|---:|---|
| practice 经方 | 738 | 480 | 310 | 41 / 349 / 348 |
| formulas 经验方与制剂 | 64 | 41 | 41 | 7 / 34 / 23 |
| diagnosis 现代病例判断 | 98 | 92 | 91 | 13 / 51 / 34 |
| classics 医籍文献 | 224 | 134 | 163 | 18 / 88 / 118 |
| knowledge 现代医学知识 | 74 | 40 | 35 | 7 / 27 / 40 |

## 如何使用

下载 UTF-8 编码的 `questions.jsonl`，每行包含匿名题号 `id`、任务 `task`、分区 `split` 和完整问题 `prompt`。目录中的早期示例是同一道题的另一个入口，不能另加 68 题。只把当前题的 prompt 交给受试者，每题独立上下文，关闭检索。题号和分区由调度方保存。

`answers.jsonl` 用同一题号连接。经方与制剂是完整名称数组，合用不分先后。经方部分按 `formula-names.json`、逐案简称和合称判断，另记加减分层。医籍卷为有序数组，`accepted` 逐格列出等价答案。现代病例和现代医学知识各交一个字符串。允许主动弃答，未交、失败、无效和弃答均计入整卷分母。

经方直接记名 614 例，同案回指 124 例。现代医学病例中，87 例有后续检查、病理等客观依据，11 例只有原刊裁定。两层须分别报告。后续演变和处置效果不参与评分。原作者选择复现与临床效果分开解释。

## 用 Python 离线出卷与评分

使用 Python 3.11 或更高版本。在仓库根目录，或在解压后包含 `full` 文件夹的目录运行。无需依赖包、账号或网络。下面用经方主测演示。文件与输出目录须使用新名称，避免覆盖原始答卷。

```sh
python -X utf8 full/score.py check
python -X utf8 full/score.py draw practice test local/quiz.jsonl
python -X utf8 full/score.py baseline practice test local/mode.jsonl
python -X utf8 full/score.py score practice test local/mode.jsonl --out local/result
```

要评其他任务，将命令里的 `practice` 换成表中的任务英文名。开发、主测、来源留出分别使用 `dev`、`test`、`holdout`。出卷和计分默认用 `--seed 41`，再次换序时两处使用相同的新种子。请将出卷结果中的 id 留给调度端，只把 prompt 发给答题端。

### 提交格式

每份答卷只含同一任务同一分区，使用 UTF-8 JSONL。以下是格式占位，实际运行时用抽出的匿名题号与作答内容。实测中的合方顺序可交换，漏答、多答或重复列名不得分。知识题的分格顺序固定。

```jsonl
{"id":"经方题号","answer":["方名甲","方名乙"],"modified":true}
{"id":"制剂题号","answer":["制剂完整名称"]}
{"id":"现代病例题号","answer":"一个完整名称"}
{"id":"医籍题号","answer":["第一项","第二项"]}
{"id":"现代知识题号","answer":"单个值"}
```

经方的 modified 为可选布尔值，只用于加减联合指标。弃答用 `"answer":null`，调用失败用 `"error":"timeout"`。提交实际模型输出时，优先在同一行用 `output` 字符串原样记录模型输出的 JSON 文本，替代简化的 `answer`。题面写明每卷的原始作答字段。

```jsonl
{"id":"原题号","attempt":1,"input":"完整题面","output":null,"tools":[],"details":{"run":"示例"},"error":"timeout"}
{"id":"原题号","attempt":2,"input":"完整题面","output":"{\"弃答\":true}","tools":[],"details":{"run":"补测示例"},"error":null}
```

保留请求、环境、错误与工具轨迹。可附 `form_sha256` 核对出卷字节，`input` 须与 prompt 相同。编号重复、跳过首答或串卷将被拒收。`--out` 会保存原始提交、题面、逐题结果与报告，解析失败时保留原提交和错误。补测放在 retries_only，永远不覆盖 first。

### 阅读报告

`hits` 为规范化命中，`literal_hits` 为字面命中，`exact` 使用整卷分母。`coverage` 为有效回答率，`conditional` 只看有效回答，`group_macro` 对来源组等权。病例判断以 primary 为主要结果，author_only 另列。经方另按原方、加减、合方及文献归属报告。

[程序对照](baselines.json)只包含开发集最常见完整答案与全弃答两种方法。默认 `baseline` 用开发集众数，出现并列时按格式化后的字符串排序。另可指定 `--method abstain`。经方众数在主测命中 11/349，在来源留出命中 9/348。其他四卷的众数均未命中。全弃答用于检验分母。没有模型或人类答题成绩。标准答案回放只验证评分实现。

## 来源和隐私

所有病例均据既有公开资料中截点之前的事实独立编写。未附患者姓名、病历原件、处方用量、图像或个人联络方式。对 11 题的地域、年龄和家庭情境等再作泛化。医籍中的历史人物、典籍名称及医学术语已有的专名按问题需要保留。

`evidence.jsonl` 登记来源组、证据层级、截止点和定位。病例卷使用独立的文献编号 document，同一文献中不同病例仍各有一个题号。为减少身份关联，公开病例编号与总目录中的 catalog 不直接相连，医家、出版署名和逐案来源对照仅供私下核验。知识题保留可直接联结的目录号与依据。临床材料由公开刊物发表，出处指向已有出版页。文献中同名、缩写与跨机构重刊限制了跨来源去重，独立样本按各卷的可区分记录和来源组报告。

`bibliography.jsonl` 汇总 787 份来源，列出发布机构、查阅日期、获取信息和原件散列。个别索引来源仅有规范化文本摘要。来源条款与出版署名见 policy、license_url 和 attribution 链接。原下载文件名含人名时，改用 DOI 或机构入口与文献编号。使用者可打开 attribution 链接核对原刊署名及版权声明。引用书目事实或病例观察，自编中文问题，未打包第三方原文和图像。不同原件的使用条件分别适用。既有[京都大学资料署名](https://github.com/Han-1413141/medical-case-literature-bench/blob/main/data/knowledge/京都大学图像署名.md)和[国立国会图书馆书目署名](https://github.com/Han-1413141/medical-case-literature-bench/blob/main/data/knowledge/日本国立国会图书馆书目署名.md)可供核对。

**资料声明**　资料来源为美国疾病控制与预防中心（CDC）。[原课程](https://archive.cdc.gov/www_cdc_gov/csels/dsepd/ss1978/index.html)在 CDC 网站免费提供。材料的使用、中文独立改写和链接均不意味着 CDC、ATSDR、HHS 或美国政府认可或推荐本项目。见 [CDC 使用条件](https://www.cdc.gov/other/agencymaterials.html)。[SEER Inquiry System](https://seer.cancer.gov/seer-inquiry/) 由美国国家癌症研究所（National Cancer Institute）首发。参见 [NCI 使用条件](https://www.cancer.gov/policies/copyright-reuse)。

完整题库已公开。早期程序报告对应公开前的实验，分区名称沿用原设计。复测请明确标注版本与可能的训练重合，不能再将这些题表述为从未公开的测试材料。
