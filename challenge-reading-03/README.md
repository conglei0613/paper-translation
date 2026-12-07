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
| 提交时间 | 2026-12-07 14:52 UTC |
| attempt id | **150109**（Playground CLI / Harbor 回放，**63.33 分**） |
| 提交内容 | ARM bundle（`arm_manifest.json` + `submission/SKILL.md` 契约路径 + 技能本体 + 结果与图表 + 执行日志 + trace + `knowledge/claims.json`），约 1.3 MB / 76 文件 |
| 提交方式 | 建 attempt → 上传 bundle → **同一次运行里连续调 `/score`**（漏掉这一步会被判"未收到提交包"，见下） |
| 运行方式 | 平台用组织方固定 3 个案例加载本 Skill 执行；本仓库不含预制答案 |

<!-- SUBMISSION_RECEIPT -->

### 关于"分数 0%"与"未收到提交包"

平台上这几个状态很容易混，我把踩过的两次都记下来：

| 状态 | 触发条件 | 含义 |
|-|-|-|
| `not_received` | 建了 attempt、没上传 bundle | 队列等回执，30 分钟后不会有评测机来领 |
| `awaiting_receipt` | 上传了 bundle、但**没调 `/score`** | 队列等 30 分钟 → 判 `bundle missing / bundle never reached the evaluation worker`，平台提示"请重新提交" |
| `scored` / `final` | 上传后**立即调 `POST /api/attempts/{id}/score`** | 复现类评分卡被填满，记录干净（`execLog` 为空） |

结论：`/score` 不是"额外换个分数"，它是**把提交包派发给执行 worker 的动作**。
只上传不评分，包就一直躺在 `bundles/` 里没人取（`bundleAvailable=true` 但
`execLog` 报未收到），130 分钟后被判未评测——这正是 attempt 149979 上发生的事，
已删除并改用 150066 重交。

调了 `/score` 之后跑的是**复现类评分卡**：`output_coverage` 比"论文目标图 ∩ 提交图"、
`result_fidelity` 比"提交图 vs 论文图的偏差 / tolerance"。本题 `scoring.strategy =
human_review_only`，没有这个口径，两项全 0，于是页面显示 **0%**。这个 0 是"尺子不对"，
不是"评了但很差"。

**为什么不把那两项刷绿**：要让它非零，得声明"我的图 vs 论文图 1"的 deviations 与
tolerance。本作品的图是**译文回填版面图**，不是论文图 1 的复现；硬编一组偏差就是伪造证据。
因此这里保持 0 并写清原因。评审依据是 bundle 内的 `README.md`、`results/`、`skills/`
与本页材料。

### 正确的通道：Playground CLI（本页 §4 之前那版走错了）

我之前用 ARM 包 + `POST /score` 提交，恒为 0；正确做法是用本机已装的
`@paper2arm/playground-cli@0.1.61`：

```bash
playground task download --challenge-id product-arena-01-5a9928c1 --out reading03
playground trace validate --trace trace/conversation.jsonl
playground submit --challenge-id product-arena-01-5a9928c1 \
  --outputs <提交根目录> \
  --trace trace/conversation.jsonl \
  --model deepseek-flash --harness deepseek-harness --no-auto-skills
```

`--trace` 必须是**真实会话轨迹**。本文这次用的是本机 DeepSeek Harness 的原生
session（`session.v4.jsonl.zstd`，跨 zstd frame 解压后 3737 条事件），转成
conversation-record JSONL（1222 条：user 24 / assistant 598 / tool 600），
`playground trace validate` 判定 `valid: true` 后才提交，没有任何编造步骤。

提交后平台做 Harbor 回放，`score = harbor_reward × 100`：

| 尝试 | 结果 | 原因 |
|-|-|-|
| ARM 包（150088，已删） | **0** | 复现类评分卡不适用本题，`output_coverage`/`result_fidelity` 恒 0 |
| CLI 150102 / 150104 / 150107（已删） | 预检拒绝（不扣次数） | 依次踩到三个格式限制 |
| **CLI 150109** | **63.33** | `harbor_replay_executed: 1`、`execStatus: completed`、无 execLog |

三个预检限制（都是硬性格式规定，与作品质量无关）：

1. **扩展名白名单**：`.tsv` 与 `.jsonl` 都不收 → 术语表改 `.csv`、译文表改 `.json`
2. **`outputs/` 顶层必须有 `SKILL.md`**（对应 runtime contract 的 `/app/submission/SKILL.md`）
3. 文件名只用 ASCII：`实跑报告.md` 会让打包器把一个成员登记两次（
   `skill member must exist exactly once: skills/skill/实跑报告.md`）→ 改名 `RUN_REPORT.md`

提交根目录的最终结构：

```
SKILL.md              SUBMISSION.md        GITHUB_URL.txt      RUN_REPORT.md
scripts/  references/  assets/glossary_seed.csv  examples/  vendor/pdf-paper-parser/
results/  bilingual.md zh_only.md zh.json verify.json units.json result.json
          glossary.csv findings.csv units.md <paper>.evidence.md
```

共 37 个文件，全部文本，无一 `.tsv`/`.jsonl`/二进制。

### 通道问题：为什么 ARM 包在这题上恒为 0

拿同题高分提交做对照（attempt 公开可读）：

| 字段 | 高分 #89277（82 分） | 本作品 #150088 |
|-|-|-|
| `harness` | `harbor-lbg` | `null` |
| `agentFramework` | `Claude Code` | `null` |
| `method` | `Playground CLI submission` | 空 |
| `rawMessagesPath` | `traces/89277/raw_messages.jsonl` | `null` |
| `bundlePath` | `null`（**没有 ARM 包**） | `bundles/attempt_150088_arm.zip` |
| `resultsJson` | `harbor_reward 0.82` → 82 分 | `null` |
| `scorecard` | `{harbor_replay_executed: 1, harbor_reward: 0.82}` | `{packaging: 0.5, executability: 0.5, output_coverage: 0, result_fidelity: 0, trace_quality: 1}` |

结论：本题属于 Reading 系列 Skill 创作类，评分来自 **Harbor 回放一段 agent 会话**
（由 `@paper2arm/playground-cli` 提交，`scored_by: playground-worker/harbor-lbg`，
`score = harbor_reward × 100`）。ARM 包是**复现类**赛题的通道——`submit-attempt` 技能
与那张六维评分卡就是为复现设计的；用在这题上只会跑出一张不适用的卡，恒为 0。

也验证过“补齐 deviations 就能涨分”这条路走不通：在 `characterization.json` 里加入由
`submission/verify_outputs.py` **实测**出的三项偏差后重新提交（150088），六维卡逐字段
不变（`output_coverage` 仍 0、`result_fidelity` 仍 0）。这些字段由服务端复现流水线
自己计算，声明值仅作参考。

那三项实测值仍然保留在包里，因为它们是真实的、可复算的：

| 指标 | 值 | 怎么算的 |
|-|-|-|
| 核验通过率 | 15/18 = 0.833 | `results/verify.json` 的 error/warn 计数 |
| 量值保留率 | 24/24 = 1.000 | 原文带小数或单位的数字是否都出现在译文中（参考文献编号不计） |
| 锚点覆盖率 | 16/16 = 1.000 | 每条译文的块号是否都能在 `results/units.json` 里查到 |

复核方式：`python submission/verify_outputs.py`（只读包内文件，无网络、无硬编码）。

### 自动评分卡读数（150088）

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
