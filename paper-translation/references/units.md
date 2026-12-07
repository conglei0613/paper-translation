# 单元构建规则（units.md）

`units.py` 只做策略，不做几何。它读 `parsed.json.flow`，产出翻译单元。

## 1. 为什么以 `flow` 为单位

`flow` 是解析器给的"接回后的阅读流"：跨栏被切开的一段已经在一条 `para` 里
（`block_ids` 有多块），图区、题注、表格按"文 → 图 → 题注"排好。以它为翻译单位，
就不必重复实现"哪两半其实是一段"。

`blocks` 保持切开状态并提供 `bbox`：核验与取证都用它。**翻译看 `flow`，取证看 `blocks`。**

## 2. 单元 id

- 单块：`p0b7`
- 解析器合并的多块：`p0b9+p0b10`
- 本 Skill 追加合并：`p0b9+p0b10+p1b13`

id 就是 `blocks[].id` 的串联，因此任一单元可回查 `bbox`、页码、`section_id`。

## 3. 跳过规则

按 `SKIP_KINDS`（`banner`、`toc`）与 `SKIP_TEXT_PATTERNS` 判定，命中的记入
`units.json.skipped`（含原因），不进正文流：

```
^https?://            banner 上的 DOI
^article$             页眉"Article"
^check for updates?$  出版社徽标
^\d{1,4}$             游离页码
^doi: / ^open access
```

## 4. 接续合并（只在正文流内做）

解析器的原则是"判据不足宁可留两块"，这对取证正确、对翻译有害（半句话变两段）。
本 Skill 补一层**纯文本**判据（不碰几何）：

同时满足才合并：

1. 前单元句未结束：末字符不在 `.!?。！？:;`，或末尾是连字符 `-`；
2. 后单元不可能起段：首字符小写、或以 `(`/`（`/`[` 开头（或前单元以连字符结尾）。

只在 `body` / `abstract` 之间合并；`heading`、`caption`、`affiliation` 一律是边界。

**脚注块会挡路**：单位/脚注印在页底，正好夹在第 N 页末段与第 N+1 页首段之间。
因此合并只在"正文子序列"上进行，之后再按原位置把非正文单元插回去。

每条合并都写进 `units.json.debug.stitched_units`（含理由），译文段的 `note` 里也留一句。

## 5. 角色判定

| 判据 | 结果 |
|-|-|
| `kind=meta` 且含多人名与逗号 | `authors` |
| `kind=meta` 且匹配 DOI/邮箱 | `meta`，不译（标识符） |
| 首页首个长正文段（≥180 字符，未遇到标题） | `abstract` |
| `kind=footnote` | `affiliation` |
| 其余按 `ROLE_BY_KIND` 直映射 | `title/heading/body/caption/…` |

摘要判定**不看字号**：摘要框常比正文大一号，按字号判会把摘要误判成标题。

## 6. 表格 / 图 / 公式

- `table`：单元带 `cells`（来自 `parsed.json.tables[]`）。逐格翻译，行列不动；
  核验比对单元格数字是否进入译文（`table_cell_number`）。
- `figure`：不译。`figure_image` 指向解析器裁好的 PNG，质检时直接复制到
  `05_figures/parser_*.png`，所以"和原图对比"不需要重新裁图。
- `formula`：不译，字符保真；`glyph_loss` 为真时在 `note` 里写明不猜补。
- `figure_note`：译（缩写表等），保留缩写原形。

## 7. 跨页单元的 bbox

合并后的 bbox 取**首页**的块集合（`bbox_on_page`）。因此回填图只在该页画一次，
`pages` 字段列出该单元覆盖的所有页（如 `[1, 2]`）。这不是缺陷，回填图按页渲染，
一个单元只能落在它起始的那一页；溢出量会把"跨页段落在单页框里放不下"如实暴露出来。

## 8. 幂等

`units` 可重复运行：解析结果缓存于 `work/00_parse/`，`--parsed` 可跳过解析器。
重跑会覆盖 `01_units/`，不会动 `03_translate/zh.jsonl`（人工产物）。若 id 变化，
`check` 的 `coverage` 会立刻报出来。
