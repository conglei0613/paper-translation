# 核验口径（verification.md）

核验不是"再读一遍译文"，而是把**必须守恒的事实**逐项比对，并把结论分成三类：

- `error`：可证明的错误（漏译、数字丢失、术语漂移）——必须修
- `warn`：可疑，需人判断（否定失衡、符号误码、单位残缺）——进复核队列
- `info`：只记录（译文明细偏长等）

## 检查项

| check | 级别 | 判据 |
|-|-|-|
| `coverage` | error | 可译单元没有译文；或译文 id 不在单元表里 |
| `duplicate` | warn | 两段译文去空白后完全相同且长度 ≥40 |
| `number_missing` | error | 原文数字未出现在译文（上下标数字先折算为 ASCII） |
| `number_math` | warn | 单数字处于 `x 2 R` 一类数学上下文（∈ 被解码成 2 的特例） |
| `number_added` | warn | 译文出现原文没有的数字（1/2/3/0、`meta`/`table` 豁免） |
| `unit` | warn | 数字 + 单位符号缺失（`events/second` 等可中文化者除外） |
| `citation` | warn | `^{…}` 上标文献标记丢失 |
| `formula` | warn | `x = …` 片段中的变量在译文里找不到 |
| `negation` | warn | 原文有否定/限定而译文无；或数量严重失衡 |
| `glossary_missing` | error | 见 glossary.md |
| `glossary_forbidden` | error | 见 glossary.md |
| `glossary_keep_en` | warn | 该保留英文原形却没保留 |
| `untranslated` | warn | 正文残留英文词 > max(3, 中文字数/25) |
| `length` | warn / info | 中文字数 / 原文字符 < 0.20 或 > 1.20 |
| `table_shape` | warn | 表格译文不是多行 Markdown（结构可能被压平） |
| `table_cell_number` | warn | 单元格里的数字没有进入表格译文 |
| `symbol_decode` | warn | 出现 `x 2 R` 片段，须按原图核对 |
| `glyph_loss` | warn | 解析器标记的不可映射符号（ð/Þ/私有区字符），不得猜补 |

## 豁免规则（避免"正确译文被判错"）

- 角色豁免：`authors`、`affiliation`、`meta`、`footnote`、`reference`、`formula`、
  `figure`、`figure_note` 不做"残留英文"与"长度比"检查——人名、机构、DOI、公式
  本来就该保留原形。
- 数字等价：`²`≈`2`、`４`≈`4`、`µ`/`μ` 视为同一单位符号。
- 表格：`table` 单元的 `number_added` 豁免（逐格翻译会引入重复数字）。

## 上标与文献标记的两种形态

解析器可能把上标保留成行内数字（`tools10`、`essential11,12`、`15-21`），也可能保留
`^{…}`。因此：

- `^{…}` 由 `citation` 检查；
- 行内数字由 `number_missing` 覆盖（数字守恒即标记守恒）。

不要为了"看起来像上标"把行内数字改成 `^{}`——原文形式是取证依据，形式一致比好看重要。

## 人工复核清单

`result.json.uncertainty`：

- `human_review_queue`：全部 error + warn（含单元 id、检查项、依据文本）；
- `parser_uncertainties`：解析器的不确定项，**原样转述**，不改写含义；
- `not_translated`：不译单元清单（图区/公式/参考文献/标识符）；
- `symbol_decode_suspects`：疑似符号误码的单元与原文片段；
- `units_with_glyph_loss`：解析器标记符号丢失的单元。

`warn` 不等于通过：只有 `units_translated == units_translatable` 且
`findings_error == 0` 才是 `success`。

## 自测（确认核验真的在跑）

```bash
python - <<'PY'
import json, pathlib
p = pathlib.Path("work/03_translate/zh.jsonl")
rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
rows[0]["zh"] = "这是一段漏掉数字与术语的示例"
p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
PY
python scripts/tr.py check --work work --zh work/03_translate/zh.jsonl
echo "exit=$?"     # 应为 2，并列出 number_missing / glossary_missing
```

改回原译文后退出码应恢复 0。这一步把"核验只是摆设"和"核验真的在跑"区分开。
