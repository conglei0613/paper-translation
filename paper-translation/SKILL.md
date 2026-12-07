---
name: paper-translation
version: 2.0.0
description: Translate a parsed research paper PDF into a reviewer-checkable bilingual document, with every paragraph, caption and table keyed to the parser's block id (p<page>b<block>) so each translated sentence traces back to a page and a bbox. Terminology is locked and enforced by script, and numbers, units, formulae, citation markers and negation are verified one by one. Performs no layout analysis — reading order, columns, cross-page stitching and figure-inner text come from pdf-paper-parser, which must be installed alongside. Use for paper or PDF translation, bilingual output, terminology unification, translation QA, caption and table translation, or diagnosing dropped paragraphs and altered numbers.
---

# 文献翻译（构建在 pdf-paper-parser 之上）

## 这个 Skill 解决什么

论文翻译真正难的不是"翻得通顺"，而是**翻完还能被查**：这句话来自哪一页哪一栏？
这个术语全文是不是同一个译法？数字、单位、上标文献、否定语气有没有被顺手改掉？
漏没漏段？

本 Skill 的做法是把自己钉在解析器的输出上：

```
PDF ──(pdf-paper-parser)──> parsed.json ──(本 Skill)──> 双语对照 / 核验报告 / 质检图
        ↑ 版面、阅读顺序、跨页接续、         ↑ 翻译单元、术语、核验、对照、取证
          图内文字、表格、公式，全在这里
```

**只有一层解析。** 分栏切错、上标丢失、图内文字串进正文——这些问题的修复点只有一个
（解析器）。本 Skill 不重复实现任何版面算法，因此不会出现"两套抽取结果互相打架"。

## 何时用 / 何时不用

用：

- 用户给一篇论文 PDF（或页范围），要求翻译、双语对照、术语表、译文核验
- 已经有 `<name>.parsed.json`，要求"在此基础上翻译"
- 用户抱怨"翻译漏段 / 术语不一致 / 数字对不上 / 双栏串行 / 图表题注没译"

不用：

- 只问结论的问答 → 那是阅读问答，交给解析 Skill 的证据检索
- 扫描件且环境无 OCR → 解析器会返回 `needs_ocr`，本 Skill 只能标"不可译"，不编造
- 图片（jpg/png）→ 只处理 PDF

## 环境与依赖

- Python 3.9+（验证 3.13.9）
- **pdf-paper-parser（文献提取skill）必须可见**：脚本自己找，顺序为
  ① `--parser-dir` ② 环境变量 `PAPER_PARSER_DIR`
  ③ 同级目录（`文献提取skill` / `pdf-paper-parser` / 任何含 `scripts/parse_pdf.py` 的兄弟目录）
  ④ 平台技能根（`/app/skills`、`~/.claude/skills`）
- 解析器本身需要 PyMuPDF；本 Skill 的质检图（渲染/回填）复用同一个 PyMuPDF
- Pillow（质检图）；中文字体（如 `msyh.ttc`）缺失时跳过回填图并在结果里记录

先自检，别猜：

```bash
python scripts/tr.py doctor
# 打印：解析器路径与定位方式、解析器版本与能力（--pages/--max-pages）、
#       PyMuPDF/Pillow/中文字体/术语种子 是否就绪
```

## 一次完整翻译

```bash
S=scripts/tr.py

# 1) 解析 + 建翻译单元（没有 parsed.json 就调用解析器生成；有就直接读，省一次解析）
python $S units --pdf paper.pdf --pages 1-2 --work work
#    已有解析结果时：python $S units --parsed out/paper.parsed.json --pages 1-2 --work work

# 2) 术语表：内置种子 + 本文候选术语（candidates.tsv 标出哪些还没锁）
python $S glossary --work work --seed assets/glossary_seed.csv

# 3) 逐单元翻译请求（携带上一单元译文 + 该单元适用术语 + 硬约束）
python $S plan --work work
#    按 work/03_translate/plan.jsonl 写 work/03_translate/zh.jsonl：
#      {"id": "p0b7", "zh": "……中文……", "note": "译法依据"}

# 4) 核验（error 时退出码 2，必须改）
python $S check --work work --zh work/03_translate/zh.jsonl

# 5) 双语对照 + 质检图 + 结构化结果
python $S align  --work work --zh work/03_translate/zh.jsonl
#    -> bilingual.md / .html / .csv / .jsonl（逐段对照 + 译法依据）
#    -> zh_only.md（纯中文阅读版：标题层级沿用解析器 level，单位与脚注移到文末）
python $S qc     --work work --zh work/03_translate/zh.jsonl --pdf paper.pdf
python $S report --work work --zh work/03_translate/zh.jsonl
```

平台用法（`/input/case.json` → `/app/output/result.json`，两阶段，因为翻译这一步
必须由调用方 LLM 完成）：

```bash
python $S case prepare  --case /input/case.json --work /app/work --out /app/output
#   … 写 /app/work/03_translate/zh.jsonl …
python $S case finalize --case /input/case.json --work /app/work --out /app/output
```

## 单元编号 = 解析器块号

**沿用解析器自己的编号，不另起一套。** `p<页>b<块>`，页从 0 起：

| 编号 | 含义 |
|-|-|
| `p0b7` | 第 1 页第 7 块（解析器 `blocks[]` 的 `id`） |
| `p0b9+p0b10` | 解析器把一段切成两块（跨栏），`flow` 已接回，编号串联 |
| `p0b9+p0b10+p1b13` | 再跨页——本 Skill 判定句未结束（"…depending on the" + "separation…"）后合并 |
| `fig:fig1-0` | 图区（不译），题注另有自己的编号 |

好处是：`units.json` 里的任一单元，都能用同一编号在 `parsed.json.blocks[]` 查到 `bbox`，
也能在解析器产出的 `<name>.evidence.md` 里对到同一段原文。翻译、核验、图表三条线
因此共用同一套定位。

## 角色策略（不同角色，检查强度不同）

| 解析器 kind | 本 Skill 角色 | 译？ | 硬要求 |
|-|-|-|-|
| `title` | title | 是 | 术语首现处，标题术语须与正文一致 |
| `meta`（作者行） | authors | 是 | 人名不音译；上标单位编号原样保留 |
| `meta`（日期） | meta | 是 | 日期本地化，年月日数字保留 |
| `para`（首页首个长段） | abstract | 是 | 数字/单位/终点指标逐项一致 |
| `para` | body | 是 | 数字/单位/公式/文献标记/否定全保留 |
| `heading` | heading | 是 | 层级不并段 |
| `caption` | caption | 是 | 图号与面板字母 a/b 不改 |
| `footnote` | affiliation | 是 | 机构名保留英文原形 + 中文通名 |
| `formula` | formula | 否 | 字符保真；`glyph_loss` 不猜补 |
| `reference` | reference | 否 | 条目保留原文 |
| `figure` | figure | 否 | 图内文字由解析器隔离，不译 |
| `banner` / `toc` / DOI / 页码 | — | 跳过 | 记入 `skipped`，不进正文流 |

## 术语表：被脚本执行，而不是被提示建议

`glossary.tsv` 列：`en  zh  forbidden  keep_en  domain  evidence  note`

- 每段译文做**整词**匹配：缺锁名 → `glossary_missing`（error）；
  出现禁用变体 → `glossary_forbidden`（error）；`keep_en=1` 却丢了英文缩写 → warn。
- 三条防误报规则（详见 `references/glossary.md`）：整词边界、先屏蔽锁定译名再查变体、
  跳过"另一术语的正确译名"；并容忍 `基于…的` 这类语法外壳省略。
- 源文里的连字/连写（`sufﬁciently`、`sizeexclusion`）在**匹配时**折叠，不改动存下的原文。

## 核验口径

| 检查 | 级别 | 说明 |
|-|-|-|
| `coverage` | error | 该单元无译文 / 译文 id 不存在 |
| `duplicate` | warn | 两段译文完全相同 |
| `number_missing` / `number_added` | error / warn | 数字增删（上下标数字等价折算；`number_math` 为公式误码特例） |
| `unit` | warn | 单位符号/量纲缺失 |
| `citation` | warn | `^{…}` 上标标记丢失（解析器把上标保留为行内数字时由数字检查覆盖） |
| `formula` | warn | `x = …` 片段缺失/改写 |
| `negation` | warn | 否定/限定词失衡（漏译否定会反转结论） |
| `glossary_*` | error / warn | 术语漂移 |
| `untranslated` | warn | 正文残留英文（作者/单位/标识符/公式豁免） |
| `length` | warn / info | 中文/原文字符比异常 |
| `table_shape` / `table_cell_number` | warn | 表格结构被压平、单元格数字丢失 |
| `symbol_decode` | warn | `x 2 R` 类 PDF 符号误码，须按原图核对 |
| `glyph_loss` | warn | 解析器标记的不可映射符号，不猜补 |

`error` 必须改；`warn` 进 `result.json.uncertainty.human_review_queue`，不算通过。

## 异常处理（不猜、不含混）

| 情形 | 行为 |
|-|-|
| 找不到解析器 | `doctor`/`units` 直接报错，给出三种解决办法（`--parser-dir`/环境变量/`--parsed`） |
| 解析器返回 3（全扫描件/加密） | `units` 失败并透传解析器原因；不产出空译文 |
| 部分页 `needs_ocr` | 只译有文字层的页，`result.json` 转述解析器的 `uncertainties` |
| 公式符号丢失（`glyph_loss`） | 译文按语境复原 + 标注"推断性复原"，进人工复核 |
| 图内文字 | 不译，列入 `not_translated` |
| 中文比英文占位大 | 回填图量化溢出（`overflow.json`），不悄悄缩小字号假装合适 |
| 页范围非首页起 | 解析器只支持 `--max-pages`，本 Skill 解析到末页后按页过滤，并记录该代价 |

## 交付前自查

- [ ] `tr.py doctor` 全部 ok（解析器、PyMuPDF、Pillow、字体）
- [ ] `units.json` 里没有把 banner/DOI 当正文（看 `skipped`）
- [ ] 抽 3 个单元：`id` 能在 `parsed.json.blocks[]` 找到同一 `bbox`
- [ ] 跨页单元（形如 `…+p1b13`）读起来是一段，不是半句
- [ ] `check` 退出码 0；每个 warn 都能说清"为什么可以接受"或"谁来确认"
- [ ] `page*_compare.png` 打开看：中文落在原段落框内，没有串栏，图注在正确位置
- [ ] `result.json.uncertainty.parser_uncertainties` 已原样转述给用户

## 内附资源

```
SKILL.md                        本说明
scripts/tr.py                   流水线入口（units/glossary/plan/check/align/qc/report/case/doctor）
scripts/trlib/source.py         与解析器的唯一接口：定位、能力探测、调用、读取
scripts/trlib/units.py          flow → 翻译单元（角色策略、接续合并、跳过规则）
scripts/trlib/glossary.py       术语提取/锁定/强制
scripts/trlib/verify.py         12 类核验
scripts/trlib/align.py          双语对照 md/html/csv/jsonl
scripts/trlib/qc.py             版面框图/回填图/对比图/看板
assets/glossary_seed.csv        98 条跨学科术语种子（含禁用变体与取舍理由）
references/units.md             单元构建规则与接续判据
references/glossary.md          术语表协议与误报规避
references/verification.md      核验项、严重级、人工复核口径
references/integration.md       与 pdf-paper-parser 的接口契约、版本探测、已知边界
examples/case_demo.json         最小输入
examples/demo.md                调用方式与示意输出（示例）
GITHUB_URL.txt                  作品公开链接（提交前替换）
```

## 已知边界

- 不解析 PDF：所有版面判断的准确性上限由解析器决定（本版验证解析器 `column-band-v1`）
- 接续合并只加文本证据（句未结束/连字符），不做几何推断；解析器已合并的不会重复处理
- 表格：逐格翻译，不改行列；无线框三线表可能被解析器漏检，此时表格文字会以 `table_text` 出现
- 参考文献保留原文，不做条目结构化
- 目录页/刊头/DOI/页码一律当版式元素跳过
- 翻译质量本身不评分：本 Skill 保证"可核"，不保证"文采"
