# paper-translation

**可复核的论文翻译**：把科研 PDF 翻成中英对照，每一段都能回查到页码与 bbox；
术语由脚本强制统一，数字、单位、公式、文献上标、否定语气逐条核验；核对不了的
**显式标红**，而不是悄悄放过。

- 技能本体：[`paper-translation/`](paper-translation/SKILL.md)
- 赛题作品：[`challenge-reading-03/`](challenge-reading-03/README.md)（Reading 03 · Research Paper Translation）

## 它和"又一个翻译 prompt"的区别

| 常见做法 | 本技能 |
|-|-|
| 把全文丢给模型，输出一段中文 | 按解析器的段落单元逐条翻译，单元号可回查 |
| 术语写在提示里"请统一" | 术语表 + 禁用变体，**脚本判定 error** |
| 数字/单位靠模型自觉 | 逐段比对数字与量纲，缺失即 error |
| 没法知道有没有漏段 | 覆盖率 + 重复 + 长度比检查 |
| 译不准的地方含混过去 | 进 `human_review_queue`，并写明"需按原图核对" |

## 依赖：不重复造版面算法

本技能**不做版面分析**。阅读顺序、双栏、跨页接续、图内文字、表格、公式全部由
[pdf-paper-parser](../pdf-paper-parser) 完成，本技能只做翻译层的事。

解析器已作为**固定副本**放在 `paper-translation/vendor/pdf-paper-parser/`，
所以本仓库可以独立安装运行；若你已单独安装了解析器，查找顺序是

```
--parser-dir  >  PAPER_PARSER_DIR  >  同级目录  >  vendor/ 副本  >  平台技能根
```

## 安装

```bash
git clone https://github.com/conglei0613/paper-translation.git
cp -r paper-translation/paper-translation ~/.claude/skills/paper-translation
python ~/.claude/skills/paper-translation/scripts/tr.py doctor
```

`doctor` 会打印：解析器位置与定位方式、解析器版本与能力、PyMuPDF/Pillow/中文字体/术语种子。

## 三步跑通

```bash
cd paper-translation
python scripts/tr.py units    --pdf paper.pdf --pages 1-2 --work work
python scripts/tr.py glossary --work work
python scripts/tr.py plan     --work work
#   按 work/03_translate/plan.jsonl 写 work/03_translate/zh.jsonl
python scripts/tr.py check  --work work --zh work/03_translate/zh.jsonl   # error!=0 退出码 2
python scripts/tr.py align  --work work --zh work/03_translate/zh.jsonl   # bilingual.* + zh_only.md
python scripts/tr.py qc     --work work --zh work/03_translate/zh.jsonl --pdf paper.pdf
python scripts/tr.py report --work work --zh work/03_translate/zh.jsonl
```

## 演示（真实论文，前两页）

Nature Communications 2025, 16:1728：

- 17 个翻译单元（可译 16），跳过 5 个版式元素
- **error = 0**，warn = 3（全部集中在同一处 PDF 公式解码损坏）
- 数字保留率 **0.961（69/72）**，整链约 4 秒（不含翻译本身）
- 质检图 11 张，中文回填原段落框溢出 7/16 单元

产物见 [`challenge-reading-03/submission/`](challenge-reading-03/submission/)：
`zh_only.md`（纯中文阅读版）、`bilingual.md`（逐段对照）、`units.json`、
`glossary.tsv`、`verify.json`、`figures/`。

![译文回填原版面](challenge-reading-03/submission/figures/page2_compare.png)

## 目录

```
paper-translation/          技能本体（SKILL.md / scripts / references / assets / examples）
  vendor/pdf-paper-parser/  解析器固定副本（运行必需，可替换为外部安装）
challenge-reading-03/       赛题作品与提交材料
```

## 许可与来源

`vendor/pdf-paper-parser/` 是对方 skill 的固定副本，仅保留运行所需文件（未含
fixtures 与自测脚本）。解析器有问题请改它自己的仓库，本仓库不另立分支逻辑。
