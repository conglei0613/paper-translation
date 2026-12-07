"""align.py -- bilingual artefacts keyed on the parser's block ids.

Every row carries the parser's own citation form (`[p0·b9]` … `[p1·b12]`), the
same markers used by `<name>.evidence.md`. That is what makes "this Chinese
sentence came from page 1, right column, block 9" checkable with the tool a
reader already has.
"""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from typing import Dict, List, Sequence

ROLE_LABEL = {
    "title": "标题", "authors": "作者", "abstract": "摘要", "body": "正文",
    "heading": "章节标题", "caption": "题注", "figure_note": "图注补充",
    "affiliation": "作者单位", "footnote": "脚注", "meta": "元数据",
    "table": "表格", "table_text": "表格文字", "formula": "公式",
    "reference": "参考文献", "figure": "图区",
}


def evidence_ids(unit) -> str:
    """`[p0·b9] … [p0·b10]` -- identical to the parser's evidence markers."""
    if not unit.block_ids:
        return f"[{unit.id}]"
    return " … ".join(f"[p{int(b[1:b.index('b')])}·b{b.split('b')[-1]}]"
                      if b.startswith("p") and "b" in b else f"[{b}]"
                      for b in unit.block_ids)


def write_markdown(path, units: Sequence, zh: Dict[str, str], notes: Dict[str, str],
                   title: str = "双语对照") -> None:
    lines = [f"# {title}", ""]
    lines.append("> 单元 id 直接沿用解析器（pdf-paper-parser）的块号："
                 "`p<页>b<块>`，页从 0 起；多块合并写作 `p0b9+p0b10`。"
                 "在 `<name>.evidence.md` 与 `parsed.json.blocks[]` 中可按同一编号回查 bbox。")
    lines.append("")
    for u in units:
        label = ROLE_LABEL.get(u.role, u.role)
        target = zh.get(u.id, "（不译）" if not u.translate else "（未译）")
        lines.append(f"### `{u.id}` · {label} · p{u.page + 1} · {evidence_ids(u)}")
        lines.append("")
        if u.text:
            lines.append(f"**EN.** {u.text.strip()}")
            lines.append("")
        lines.append(f"**ZH.** {target.strip()}")
        lines.append("")
        rationale = notes.get(u.id) or u.note
        if rationale:
            lines.append(f"*译法依据：* {rationale}")
            lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def write_zh_only(path, units: Sequence, zh: Dict[str, str], source_note: str = "",
                  with_ids: bool = False) -> int:
    """A clean Chinese reading copy (no English), in reading order.

    Two reading-copy conventions that differ from the bilingual file:

    * heading depth follows the parser's `level` (Results -> `##`,
      Apparatus -> `###`), so the section tree survives translation;
    * affiliation / footnote units are moved to the end, where a reader expects
      them, instead of interrupting the body at the page break.

    Traceability is preserved: `with_ids=True` prefixes every paragraph with
    `〔p0b8〕`, and the bilingual files keep the full mapping either way.
    """
    written = 0
    out: List[str] = []
    tail: List[str] = []
    if source_note:
        out += [f"> {source_note}", ""]

    for u in units:
        if not u.translate:
            continue
        target = zh.get(u.id, "").strip()
        if not target:
            continue
        written += 1
        mark = f"`〔{u.id}〕` " if with_ids else ""
        if u.role == "title":
            out += [f"# {target}", ""]
        elif u.role == "heading":
            depth = min(6, max(2, (u.level or 1) + 1))
            out += [f"{'#' * depth} {target}", ""]
        elif u.role == "authors":
            out += [f"{mark}*{target}*", ""]
        elif u.role in ("affiliation", "footnote"):
            tail += [f"{mark}{target}", ""]
        else:
            out += [f"{mark}{target}", ""]

    if tail:
        out += ["---", "", "## 作者单位与脚注", ""] + tail
    Path(path).write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    return written


def write_csv(path, units: Sequence, zh: Dict[str, str], notes: Dict[str, str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "page_1based", "role", "translate", "block_ids", "bbox",
                    "en_chars", "zh_chars", "en", "zh", "rationale"])
        for u in units:
            w.writerow([u.id, u.page + 1, u.role, int(u.translate),
                        " ".join(u.block_ids), u.bbox,
                        len(u.text), len(zh.get(u.id, "")), u.text.strip(),
                        zh.get(u.id, "").strip(), notes.get(u.id) or u.note])


CSS = """
:root{--ink:#1a1a1a;--muted:#6b7280;--line:#e5e7eb;--accent:#0f766e}
*{box-sizing:border-box}
body{font-family:"Microsoft YaHei","Source Han Sans SC","Noto Sans CJK SC",-apple-system,Segoe UI,sans-serif;
     color:var(--ink);margin:0;padding:24px 32px 64px;line-height:1.7;background:#fff}
h1{font-size:22px;margin:0 0 4px}
.meta{color:var(--muted);font-size:13px;margin-bottom:18px}
table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid var(--line);padding:10px 12px;vertical-align:top;font-size:14px}
th{text-align:left;background:#f9fafb;position:sticky;top:0;font-size:12px;letter-spacing:.04em;
   text-transform:uppercase;color:var(--muted)}
td.id{font-family:ui-monospace,Consolas,monospace;font-size:12px;color:var(--accent);white-space:nowrap;width:120px}
td.en{width:45%;color:#374151}
td.zh{width:45%}
tr.no-translate td.zh{color:var(--muted);font-style:italic}
.role{display:inline-block;font-size:11px;padding:1px 6px;border-radius:4px;background:#eef2ff;color:#4338ca;margin-left:4px}
.rationale{color:var(--muted);font-size:12px;margin-top:6px}
"""


def write_html(path, units: Sequence, zh: Dict[str, str], notes: Dict[str, str],
               title: str = "双语对照", subtitle: str = "") -> None:
    rows = []
    for u in units:
        label = ROLE_LABEL.get(u.role, u.role)
        target = zh.get(u.id, "（不译）" if not u.translate else "（未译）")
        cls = "" if u.translate else "no-translate"
        rationale = notes.get(u.id) or u.note or ""
        rows.append(
            f'<tr class="{cls}"><td class="id">{html.escape(u.id)}<br>'
            f'<span class="role">{html.escape(label)}</span><br>'
            f'<span style="color:#9ca3af">p{u.page + 1}</span></td>'
            f'<td class="en">{html.escape(u.text.strip())}</td>'
            f'<td class="zh">{html.escape(target.strip())}'
            + (f'<div class="rationale">{html.escape(rationale)}</div>' if rationale else "")
            + "</td></tr>")
    doc = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{html.escape(title)}</title><style>{CSS}</style></head><body>
<h1>{html.escape(title)}</h1><div class="meta">{html.escape(subtitle)}</div>
<table><thead><tr><th>单元 ID（解析器块号）</th><th>原文</th><th>译文 / 译法依据</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></body></html>"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)


def write_jsonl(path, units: Sequence, zh: Dict[str, str], notes: Dict[str, str]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        for u in units:
            fh.write(json.dumps({
                "id": u.id, "kind": u.kind, "role": u.role, "page": u.page + 1,
                "block_ids": u.block_ids, "bbox": u.bbox, "translate": u.translate,
                "section": u.section, "en": u.text.strip(),
                "zh": zh.get(u.id, "").strip(),
                "rationale": notes.get(u.id) or u.note or "",
            }, ensure_ascii=False) + "\n")
