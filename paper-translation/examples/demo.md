# 最小调用示例（demo.md）

> 本文是**示例**，用来说明接口与完整流程；下面的译文片段摘自本仓库的一次真实运行，
> 但**不是**任何正式评测案卷的结果。

## 1. 输入

`examples/case_demo.json`

```json
{
  "case_id": "demo-001",
  "task": "把所给论文第 1-2 页翻译成中文，输出双语对照、术语表与核验记录。",
  "pdf": "paper.pdf",
  "pages": "1-2",
  "target_language": "zh-CN"
}
```

需要 `pdf-paper-parser`（文献提取skill）与 `paper.pdf` 同机可见。
先自检：

```bash
python scripts/tr.py doctor
# [ok] 解析器: …/文献提取skill    定位方式: sibling search
#      能力: --max-pages=True --pages=False
# [ok] PyMuPDF / Pillow / CJK 字体 / 术语种子
```

## 2. 调用

```bash
# 阶段一：解析 + 单元 + 术语表 + 翻译请求（确定性部分，约 3 秒/2 页）
python scripts/tr.py units    --pdf paper.pdf --pages 1-2 --work work
python scripts/tr.py glossary --work work
python scripts/tr.py plan     --work work

# 阶段二：翻译（由调用方 LLM 完成，写入 work/03_translate/zh.jsonl）

# 阶段三：核验 + 对照 + 图表 + 结果
python scripts/tr.py check  --work work --zh work/03_translate/zh.jsonl
python scripts/tr.py align  --work work --zh work/03_translate/zh.jsonl
python scripts/tr.py qc     --work work --zh work/03_translate/zh.jsonl --pdf paper.pdf
python scripts/tr.py report --work work --zh work/03_translate/zh.jsonl
```

## 3. 示意输出（节选）

`work/03_translate/zh.jsonl`（**示例**，两条）：

```json
{"id": "p0b2", "zh": "基于无监督去噪实现深度增强灵敏度的稀有纳米颗粒高通量分析", "note": "标题按中文语序重排；throughput 用锁定译名“通量”。"}
{"id": "p0b9+p0b10+p1b13", "zh": "以细胞外囊泡（EVs）为例，……", "note": "本段为跨栏+跨页接续段（解析器留三块，译文合为一段）。"}
```

`work/03_translate/bilingual.md`：

```markdown
### `p0b2` · 标题 · p1 · [p0·b2]

**EN.** High throughput analysis of rare nanoparticles with deep-enhanced
sensitivity via unsupervised denoising

**ZH.** 基于无监督去噪实现深度增强灵敏度的稀有纳米颗粒高通量分析

*译法依据：* 标题按中文语序重排：方式状语前置；deep-enhanced 为双关
（deep learning + 深度增强），译"深度增强"；throughput 用锁定译名"通量"。
```

`work/result.json` 的关键字段（**示例**）：

```json
{
  "case_id": "demo-001",
  "status": "success",
  "skill": {"name": "paper-translation", "version": "2.0.0",
            "built_on": {"skill": "pdf-paper-parser", "schema_version": "1.0",
                         "reading_order_model": "column-band-v1"}},
  "counts": {"units_total": 17, "units_translatable": 16, "units_translated": 16,
             "findings_error": 0, "findings_warn": 3, "number_retention": 0.961},
  "evidence": {"id_scheme": "解析器块号 p<page>b<block>",
               "parsed_json": "work/00_parse/paper.parsed.json",
               "layout_owner": "pdf-paper-parser"},
  "uncertainty": {"human_review_queue": [], "parser_uncertainties": [],
                  "not_translated": ["fig:fig1-0"]}
}
```

## 4. 确认核验真的会失败

```bash
python - <<'PY'
import json, pathlib
p = pathlib.Path("work/03_translate/zh.jsonl")
rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
rows[0]["zh"] = "这是一段漏掉数字与术语的示例"
p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
PY
python scripts/tr.py check --work work --zh work/03_translate/zh.jsonl; echo "exit=$?"
# [check] translated=16/16 error=2 warn=3 number_retention=0.961
# exit=2
```
