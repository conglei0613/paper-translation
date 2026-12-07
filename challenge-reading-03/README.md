# Reading 03 · Research Paper Translation

赛题主页：<https://play.bohrium.com/challenge/product-arena-01-5a9928c1>
作品（GitHub）：<https://github.com/conglei0613/paper-translation/tree/main/paper-translation>
技能本体：[`../paper-translation/SKILL.md`](../paper-translation/SKILL.md)

> 本目录是**参赛材料**：赛题要点、作品的实现对应关系、实验证据与该次提交的记录。
> 技能本身不在这里，在上一级 `paper-translation/`。

---

## 1. 赛题要什么

题目要求围绕"文献翻译"做一个可被 Agent 调用的 Skill，在组织方提供的 3 个固定科研案例上
完成解析、翻译、问答、提取、核验，并交付**能够被复核**的结果。核心是四件事：

| 题目原文的要求 | 通俗说法 |
|-|-|
| 术语稳：同一术语在标题/摘要/正文/图注/结论始终同一译名，且术语表**被真正执行**而不是写在提示里 | 术语不能前后不一致 |
| 段落全：长文跨页、跨栏、跨章节时不漏段、不重复、不错位，段号能与原文一一对应 | 不能漏段、不能串栏 |
| 关系准：指代对象、否定与限定条件、因果与让步、数字单位、公式与文献编号与原文一致 | 不能改意思、不能丢数字 |
| 可核验：每段译文能指回原文并说明译法依据；译不准的部分**明确标注**而不是含混处理 | 翻错要说出来 |

评分维度：实际效果 40（完成度15/正确性15/完整性5/可核验5）、使用增益 25、创新增益 15、
可靠体验 10、生态贡献 10，另有 GitHub 公开链接 5 分。

## 2. 作品怎么对应

| 赛题要求 | 本作品的做法 | 证据文件 |
|-|-|-|
| 术语稳 | 98 条种子术语 + 本文候选；`forbidden` 禁用变体；**脚本整词匹配并判 error** | `submission/glossary.tsv` |
| 段落全 | 单元号 = 解析器块号 `p<页>b<块>`；跨栏/跨页接续合并后编号串联（如 `p0b9+p0b10+p1b13`） | `submission/units.json` |
| 关系准 | 逐段比对数字、单位、公式片段、文献标记、否定/限定词数量 | `submission/verify.json`、`findings.csv` |
| 可核验 | 每段带 bbox 与"译法依据"；`warn` 进 `human_review_queue` | `submission/bilingual.md`、`result.json` |
| 论文翻译成中文 | 纯中文阅读版（标题层级沿用解析器 `level`，单位脚注移文末） | `submission/zh_only.md` |
| 图表题注 | 图注单独成单元，图号与面板字母 a/b 不改 | `submission/bilingual.md`（`p1b18+p1b24`） |
| 与论文原图对比 | 中文回填原段落框 + 原文并排图 | `submission/figures/page2_compare.png` |

## 3. 实验证据（真实论文，前两页）

- 论文：`s41467-025-56812-y.pdf`（Nature Communications 2025, 16:1728）
- 解析：`pdf-paper-parser` `column-band-v1`，`parse_status=success`，逐页文字覆盖率 1.0
- 单元：17 个（可译 16），跳过 5 个版式元素（刊头/DOI/徽标）
- 核验：**error 0，warn 3**，数字保留 **0.961（69/72）**
- 质检：11 张图，中文回填溢出 7/16 单元（量化，不缩字号掩盖）
- 耗时：整链约 4 秒（不含翻译本身）

3 条 warn 全部集中在同一处：原文 `x = s + n, x ∈ R^T` 被 PDF 文字层解码成
`x = s + n, x 2 RT`，`p(n)` 显示为 `pðnÞ`。译文按数学语境复原，并在译法依据里写明
"属推断性复原，须按原图核对"——这是本次唯一需要人工确认的地方。

![段落框与块号](submission/figures/page1_units.png)

## 4. 提交记录

| 项 | 值 |
|-|-|
| 赛题 | `product-arena-01-5a9928c1`（Reading 03 · Research Paper Translation） |
| 作品链接 | <https://github.com/conglei0613/paper-translation/tree/main/paper-translation> |
| 提交时间 | 2026-12-07 11:52 UTC |
| attempt id | **149979** |
| 提交内容 | ARM bundle（`arm_manifest.json` + `submission/SKILL.md` 契约路径 + 技能本体 + 结果与图表 + 执行日志 + trace + `knowledge/claims.json`），约 1.3 MB / 76 文件 |
| 提交方式 | **只上传 bundle，不触发自动评分**（本题无自动评测，见下） |
| 运行方式 | 平台用组织方固定 3 个案例加载本 Skill 执行；本仓库不含预制答案 |

<!-- SUBMISSION_RECEIPT -->

### 关于"分数 0%"：一次误触发，已撤回

平台上有三个容易混淆的状态：

| 状态 | 触发条件 | 含义 |
|-|-|-|
| `not_received`（排队中） | 建了 attempt 但没上传 bundle | 等回执；等够 30 分钟也不会有评测机来领 |
| `awaiting_receipt`（排队中） | 已上传 bundle、未评分 | **本题的正常落点**：`scoring.strategy = human_review_only`，没有自动评测 |
| `scored` / `final` | 调用了 `POST /api/attempts/{id}/score` | 跑通用**复现类**评分卡，并把分数写死 |

我最初多走了一步，调用了 `/score`：平台于是跑了复现类评分卡——
`output_coverage` 比"论文目标图 ∩ 提交图"、`result_fidelity` 比"提交图 vs 论文图的
偏差 / tolerance"。本题没有这个口径，两项全 0，记录被标成 `final` 与 **0%**
（attempt 149885，已删除）。现在的 149979 只上传 bundle，停在人工队列里，不再写死分数。

**为什么不把那两项刷绿**：要让它非零，得声明"我的图 vs 论文图 1"的 deviations 与
tolerance。本作品的图是**译文回填版面图**，不是论文图 1 的复现；硬编一组偏差就是伪造证据。
因此这里保持 0 并写清原因。评审依据是 bundle 内的 `README.md`、`results/`、`skills/`
与本页材料。

### 曾经的自动评分卡读数（149885，留档）

| 维度 | 值 | 说明 |
|-|-|-|
| `trace_quality` | 1.00 | 轨迹可用：tool_call/tool_result 成对，artifact 指向真实文件 |
| `packaging` | 0.50 | 部分材料被识别 |
| `executability` | 0.50 | 同上 |
| `output_coverage` | 0.00 | 比较"论文目标图 ∩ 提交图"，本题没有要复现的论文图 |
| `result_fidelity` | 0.00 | 无 figure tolerance 可比 |
| `bundleStatus` | `incomplete` | 自动完整性判据面向复现类作品 |


本作品被评审的依据是 bundle 内的 `README.md`、`results/`、`skills/` 与上面的人工可读材料。


## 5. 复现

```bash
cd ../paper-translation
python scripts/tr.py doctor
python scripts/tr.py units    --pdf s41467-025-56812-y.pdf --pages 1-2 --work work
python scripts/tr.py glossary --work work
python scripts/tr.py plan     --work work
#   写 work/03_translate/zh.jsonl（本目录 submission/zh.jsonl 即本次产物）
python scripts/tr.py check  --work work --zh work/03_translate/zh.jsonl
python scripts/tr.py align  --work work --zh work/03_translate/zh.jsonl
python scripts/tr.py qc     --work work --zh work/03_translate/zh.jsonl --pdf s41467-025-56812-y.pdf
python scripts/tr.py report --work work --zh work/03_translate/zh.jsonl
```

`submission/` 里的文件就是这次运行的输出，可直接与此命令重跑结果比对。

## 6. 已知限制（坦白写清）

- 版面质量上限 = 解析器的上限（三栏、旋转页、无线框三线表见技能 `references/integration.md`）
- 只翻译给定页范围；跨页段落到范围外会截断并以省略号明示
- 图区不译（图内文字清单见 `result.json.uncertainty.not_translated`）
- 参考文献保留原文，不做结构化解析
- 译文文采不评分：本作品保证"可核"，不保证"好看"
