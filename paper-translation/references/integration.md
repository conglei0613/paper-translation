# 与 pdf-paper-parser 的接口（integration.md）

本 Skill 的所有版面信息都来自 `文献提取skill`（`pdf-paper-parser`）。这里是两者之间
唯一的契约面，改动只需看这一页。

## 1. 解析器怎么被找到

`source.find_parser()` 的确定性顺序：

1. `--parser-dir <目录>`（里面必须有 `scripts/parse_pdf.py`）
2. 环境变量 `PAPER_PARSER_DIR`
3. 同级搜索：`<向上 2 层>/文献提取skill`、`pdf-paper-parser`、`paper-parser`、
   `paper_parser`、`pdf_paper_parser`、`文献提取`，以及"任何含 `scripts/parse_pdf.py`
   的兄弟目录"
4. 平台技能根：`/app/skills`、`/skills`、`~/.claude/skills` 下的一层子目录

找不到就报错并给三种解法，**不会**退回自己解析 PDF。

## 2. 能力探测（不假设版本）

`parser_capabilities()` 跑 `parse_pdf.py --help` 与 `--version-check`，得到：

```json
{"has_pages": false, "has_max_pages": true,
 "version": {"python": "3.13.9", "pymupdf": "2.1", "ocr": "missing (...)"}}
```

- 有 `--pages` 就用页区间；
- 只有 `--max-pages` 时：解析到**末页**，再按页过滤（记录这次多解析的代价）；
- `--version-check` 的 JSON 原样进 `state.json` 与 `result.json`，便于复现时对齐环境。

## 3. 读哪些字段

| 用途 | 字段 |
|-|-|
| 翻译单元 | `flow[]`（`kind` / `text` / `block_ids` / `page` / `figure_id` / `figure.image`） |
| 取证 bbox | `blocks[].id`、`bbox`、`size`、`type`、`section_id`、`glyph_loss` |
| 表格 | `tables[]`（`cells[]` 含 `row/col/text/bbox`、`markdown`、`caption`） |
| 图 | `figures[]`（`bbox`、`image`、`caption`、`inner_text`） |
| 溯源 | `schema_version`、`parser`、`document.sha256`、`document.doi` |
| 诚实标注 | `parse_status`、`uncertainties[]`、`page_furniture[]`、`references[]` |

本 Skill **不写** `parsed.json`，只读；解析器升级后如果能保持 `schema_version` 兼容，
本 Skill 无需改动（契约见解析器 `references/output-contract.md`：字段只增不改）。

## 4. 状态与退出码的映射

| 解析器 | 含义 | 本 Skill 行为 |
|-|-|-|
| exit 0 `success` | 正常 | 继续 |
| exit 2 `partial` | 部分页无文字层/符号丢失 | 继续，但把 `uncertainties` 原样进结果 |
| exit 3 `cannot_determine` | 加密/全扫描件 | `units` 失败，透传原因，不产出空译文 |
| exit 4 | 输入错误（路径/参数） | 直接失败 |

`tr.py check` 的退出码：`0` 无 error；`2` 有 error。二者不要混用。

## 5. 本 Skill 追加的三件事（解析器不做）

1. **翻译单元**：`flow` → 带角色与译/不译策略的单元（`units.py`）
2. **跨页接续**：解析器判据不足留两块时，用纯文本证据合一段（`units.merge_flow_continuations`）
3. **核验与取证**：数字/单位/公式/否定/术语 + 回填溢出图（`verify.py`、`qc.py`）

## 6. 已知边界（继承自解析器）

- 三栏/混排：解析器按 column-band 处理，1–3 栏；异常时退化为通栏（看
  `reading_order.columns_per_page`）
- 无线框三线表可能漏检 → 表格文字以 `table_text` 出现
- 竖排/旋转页未处理
- `glyph_loss` 只标注不修正（本 Skill 同样不猜补）
- 图区裁切是页面渲染，矢量图与位图效果相同

## 7. 联调排查顺序

1. `python scripts/tr.py doctor` —— 解析器找到没有？能力对不对？
2. `work/00_parse/*.parsed.json` 的 `parse_status.status` 与 `reading_order`
3. `work/01_units/units.md` —— 单元切得对不对、`skipped` 有没有错杀
4. `work/05_figures/page*_units.png` —— 框和段落对得上吗
5. `work/04_verify/verify.json` —— 剩下的问题是谁的（翻译 or 解析）
