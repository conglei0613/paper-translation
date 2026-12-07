# 术语表协议（glossary.md）

术语一致性有两种做法：写在提示里"请统一术语"（靠模型自觉），或者写成表并让脚本
逐条校验（靠机制）。本 Skill 是后者。

## 表结构

`glossary.tsv`（UTF-8、制表符）：

| 列 | 含义 |
|-|-|
| `en` | 原文术语，整词匹配（大小写不敏感） |
| `zh` | 唯一锁定译名 |
| `forbidden` | 明确禁止的变体，`;` 分隔 |
| `keep_en` | `1` = 中文里保留英文原形（缩写、基因名、人名） |
| `domain` | 领域，便于按学科拆表 |
| `evidence` | 该术语在本 PDF 首次出现的单元 id（`p0b7`） |
| `note` | 取舍理由，一行 |

`assets/glossary_seed.tsv` 是跨学科种子（98 条：纳米/生物/信号/统计/临床/栏目标题）。
新学科复制一份改成 `locked.tsv`，用 `--extra` 叠加（同 `en` 时 `--extra` 优先）。

## 强制执行

`tr.py check` → `glossary.enforce()`：

- 原文命中术语、译文未使用锁名 → `glossary_missing`（error）
- 译文出现 `forbidden` 变体 → `glossary_forbidden`（error）
- `keep_en=1` 但译文丢了英文原形 → `glossary_keep_en`（warn）

退出码非 0 即未通过：要么改译文，要么改术语表，不许两头含糊。

## 四条防误报规则（都是踩过的坑）

1. **整词匹配**：`supervised` 不能命中 `unsupervised`，`EV` 不能命中 `EVs`。
   实现 `(?<![A-Za-z])term(?![A-Za-z])`。
2. **先屏蔽锁定译名再查变体**：`扩展性` 是 `可扩展性` 的子串、`胞外囊泡` 是
   `细胞外囊泡` 的子串——直接子串匹配会把**正确**的译文判成错误。
3. **跳过"另一术语的正确译名"**：`血浆` 是 `plasma` 的锁名，也可能是 `serum` 的
   禁用变体；当变体恰好是别的术语的锁定形式（或其子串）时跳过。
4. **容忍语法外壳**：锁的是术语不是句式。`基于深度学习的` 允许句中写作 `深度学习`
   （剥掉"基于…的"），但不放过"深度机器学习"这种真换词。

## 解析器带来的两个噪声，在匹配层折叠，不改原文

- **连字**：`sufﬁciently`、`ﬂuorescence`、`ﬁeld`（U+FB01…）。解析器忠实保留排版字符，
  匹配前把 `ﬁ→fi`、`ﬂ→fl` 等折叠即可。
- **跨行连写**：`sizeexclusion`、`learningbased`、`doublepositive`（解析器去掉行末连字符
  后没有补回）。术语匹配的间隔符用 `[\s\-]{0,2}`，因此 `size-exclusion` 与
  `sizeexclusion` 都能命中"尺寸排阻色谱"。

**存下来的原文一律不动**：它是取证依据，改了就和 `parsed.json` 对不上。

## 新增术语的流程

1. 跑 `tr.py glossary`，看 `02_glossary/candidates.tsv`（按出现次数排序，标出是否已收录）；
2. 只给"跨单元复现"或"一旦不一致就会误导读者"的词上锁（缩写、仪器名、统计量、疾病名、栏目名）；
3. `forbidden` 只写**真实的竞争译法**（编辑会改的那种），不要穷举；
4. `note` 写清"为什么选这个"——下一个维护者只有这一行线索；
5. 重跑 `check`，确认新增术语没有把正确译文判错。

## 一致率怎么算（机器口径，不靠自述）

`result.json.counts` 里：

- `glossary_terms`：参与校验的术语数
- `findings_by_check.glossary_missing` / `glossary_forbidden`：违规数

窗口期一致率下界 = `1 - 违规数 / (参评术语数 × 命中单元数)`。这个数由脚本算出，
评审可以直接复算。
