"""units.py -- turn the parser's reading flow into translation units.

A translation unit is the smallest thing a translator should receive: one
paragraph, one heading, one caption, one table, one footnote. The parser has
already solved the hard part (columns, cross-page stitching, figure text
separation), so this module is POLICY, not geometry:

* which `flow.kind` values get translated at all;
* what role each unit plays (which decides how strict the checks are);
* what id the unit carries -- always the parser's own `block_id` chain, so a
  Chinese sentence points at `[p3·b12]` in the parser's output and at a bbox in
  `blocks[]`.

Nothing here reads the PDF.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .source import Source

# ---------------------------------------------------------------------------
# policy
# ---------------------------------------------------------------------------
#: text that is publisher furniture no matter which bucket the parser put it in
SKIP_TEXT_PATTERNS = [
    r"^https?://",                       # banner DOI
    r"^doi:\s*",
    r"^article$",                        # running head "Article"
    r"^review$",
    r"^check for updates?\s*$",
    r"^open access\s*$",
    r"^this article is licensed",
    r"^reprints? and permissions",
    r"^\d{1,4}$",                        # stray page number
]

#: kinds that never produce a translation unit
SKIP_KINDS = {"banner", "toc"}

#: kinds that produce a unit but are not translated
NO_TRANSLATE_KINDS = {"figure", "formula", "reference"}

ROLE_BY_KIND = {
    "title": "title",
    "heading": "heading",
    "para": "body",
    "caption": "caption",
    "figure_note": "figure_note",
    "footnote": "footnote",
    "meta": "meta",
    "table": "table",
    "table_text": "table_text",
    "formula": "formula",
    "reference": "reference",
    "figure": "figure",
}

IDENTIFIER_RE = re.compile(r"^(https?://|doi:|e-?mail|orcid)", re.I)
ABSTRACT_MIN_CHARS = 180


@dataclass
class Unit:
    id: str
    kind: str
    role: str
    page: int
    text: str
    block_ids: List[str] = field(default_factory=list)
    bbox: List[float] = field(default_factory=list)   # on `page`
    size: float = 0.0
    translate: bool = True
    note: str = ""
    section: str = ""
    cells: List[Dict] = field(default_factory=list)    # tables only
    glyph_loss: bool = False
    figure_image: Optional[str] = None
    explanation: str = ""                              # why translate / not
    level: int = 0                                     # heading depth from parser

    def as_dict(self) -> Dict:
        return {
            "id": self.id, "kind": self.kind, "role": self.role,
            "page": self.page, "pages": self.pages, "block_ids": self.block_ids,
            "bbox": self.bbox, "bbox_on_page": self.page + 1,
            "size": round(self.size, 2), "translate": self.translate,
            "note": self.note, "section": self.section, "text": self.text,
            "n_chars": len(self.text), "glyph_loss": self.glyph_loss,
            "figure_image": self.figure_image, "explanation": self.explanation,
            "level": self.level, "cells": self.cells,
        }

    @property
    def pages(self) -> List[int]:
        """Pages this unit touches (1-based). A stitched unit can span two."""
        found = set()
        for b in self.block_ids:
            m = re.match(r"p(\d+)b", b or "")
            if m:
                found.add(int(m.group(1)) + 1)
        return sorted(found) or [self.page + 1]


def _is_skippable_text(text: str) -> Optional[str]:
    t = text.strip()
    if not t:
        return "empty"
    low = t.lower()
    for pat in SKIP_TEXT_PATTERNS:
        if re.match(pat, low):
            return f"版式/装饰文字（{pat}）"
    if len(t) < 2:
        return "过短"
    return None


def _union_bbox(blocks: Sequence[Dict]) -> List[float]:
    if not blocks:
        return []
    return [round(min(b["bbox"][0] for b in blocks), 1),
            round(min(b["bbox"][1] for b in blocks), 1),
            round(max(b["bbox"][2] for b in blocks), 1),
            round(max(b["bbox"][3] for b in blocks), 1)]


def _looks_like_authors(text: str) -> bool:
    if text.count(",") < 1:
        return False
    names = re.findall(r"[A-Z][a-z]{2,}", text)
    return len(names) >= 2 and len(text) < 400


#: sentence-terminating characters; a unit whose text ends with one is closed
TERMINAL = ".!?。！？:;"

#: roles that may be stitched when a paragraph was cut at a page boundary
STITCH_ROLES = {"body", "abstract"}


def merge_flow_continuations(units: List[Unit], debug: Dict) -> List[Unit]:
    """Rejoin a paragraph the parser deliberately left as two blocks.

    `pdf-paper-parser` prefers "宁可留两块" when its geometric+text evidence is
    not conclusive, which is right for citing the original but wrong for
    translating: half a sentence becomes two paragraphs. This pass adds ONLY
    text evidence on top of the parser's order -- it never re-derives geometry.

    Rules (both required):
      * the previous unit does not end a sentence (last char not in TERMINAL),
        or ends with a hyphen;
      * the next unit starts lower-case / with a bracket, i.e. it cannot start
        a paragraph in English scientific prose.

    Merged units keep every original block id, e.g. `p0b10+p1b13`, so both page
    locations stay citable.
    """
    out: List[Unit] = []
    links: List[Dict] = []

    # Work on the prose sub-stream. Footnote/affiliation units are printed at the
    # bottom of a page and sit BETWEEN page N's last paragraph and page N+1's
    # first one; if they took part in the comparison they would block every
    # cross-page stitch. They are re-interleaved below at their own position.
    prose = [u for u in units if u.role in STITCH_ROLES and u.translate]
    merged_prose: List[Unit] = []
    absorbed = set()
    for u in prose:
        prev = merged_prose[-1] if merged_prose else None
        if prev is not None and prev.role in STITCH_ROLES:
            tail = prev.text.rstrip()
            head = u.text.lstrip()
            if tail and head:
                hyphen = tail.endswith("-")
                open_sentence = tail[-1] not in TERMINAL
                lower_start = head[0].islower() or head[0] in "(（["
                if (hyphen or open_sentence) and (lower_start or hyphen):
                    parts = prev.block_ids + u.block_ids
                    prev.text = ((tail[:-1] if hyphen else tail)
                                 + ("" if hyphen else " ") + head).strip()
                    prev.block_ids = parts
                    prev.id = "+".join(parts) if parts else prev.id
                    prev.note = (prev.note + "；" if prev.note else "") + \
                        "跨页/跨栏接续合并（解析器留两块，译文合为一段）"
                    links.append({"merged": prev.id,
                                  "parts": [prev.id, u.id],
                                  "reason": "hyphen at line break" if hyphen
                                            else "sentence did not end"})
                    absorbed.add(id(u))
                    continue
        merged_prose.append(u)

    heads = {id(u): u for u in merged_prose if id(u) not in absorbed}
    by_block = {}
    for u in merged_prose:
        if id(u) in absorbed:
            continue
        for b in u.block_ids:
            by_block[b] = u
    for u in units:
        if id(u) in absorbed:
            continue
        if u.role in STITCH_ROLES and u.translate:
            target = by_block.get(u.block_ids[0]) if u.block_ids else None
            if target is not None and target is not u:
                continue
            out.append(target if target is not None else u)
        else:
            out.append(u)
    debug["stitched_units"] = links
    return out


#: journal furniture that can be glued to the end of a paragraph when only part
#: of a document is parsed (the parser's footer detection needs cross-page
#: repetition, which a one-page window does not provide)
TRAILING_FURNITURE = [
    re.compile(r"\s*(Nature|Science|Cell|PNAS|eLife)\s+\w+\s*\|\s*\(?\d{4}\)?[^.]{0,40}$", re.I),
    re.compile(r"\s*[A-Z][A-Za-z ]{2,40}\s*\|[^.]{0,40}\(\d{4}\)\s*\d*[^.]{0,20}$"),
    re.compile(r"\s*\b\d{1,4}\s*$"),
]


def strip_trailing_furniture(units: List[Unit], source: Source, debug: Dict) -> List[Unit]:
    """Remove a publisher footer accidentally glued to the end of a unit.

    Only text-level, only at the very end, only when the remainder is still a
    substantial paragraph. Every removal is logged with the removed string.
    """
    removed: List[Dict] = []
    for u in units:
        if u.role not in STITCH_ROLES or len(u.text) < 120:
            continue
        for pat in TRAILING_FURNITURE:
            m = pat.search(u.text)
            if not m:
                continue
            tail = m.group(0).strip()
            if not tail or len(tail) > 80:
                continue
            kept = u.text[:m.start()].rstrip()
            if len(kept) < 80:
                continue
            # drop the last block id when it is the furniture block
            if len(u.block_ids) > 1:
                last = source.blocks.get(u.block_ids[-1])
                if last and tail[:12].lower() in (last.get("text") or "").lower():
                    u.block_ids = u.block_ids[:-1]
                    u.id = "+".join(u.block_ids)
            u.text = kept
            removed.append({"unit": u.id, "removed": tail})
            break
    debug["stripped_trailing_furniture"] = removed
    return units


def build_units(source: Source, pages: Optional[str] = None,
                stitch: bool = True) -> Tuple[List[Unit], List[Dict], Dict]:
    """Return (units, skipped, debug)."""
    first, last = 1, 10 ** 6
    if pages:
        txt = str(pages).replace("–", "-").replace("~", "-")
        if "-" in txt:
            a, _, b = txt.partition("-")
            try:
                first, last = int(a), int(b or a)
            except ValueError:
                pass
        else:
            try:
                first = last = int(txt)
            except ValueError:
                pass
    lo, hi = first - 1, last - 1          # parser pages are 0-based

    units: List[Unit] = []
    skipped: List[Dict] = []
    seen_abstract = False
    debug: Dict = {"pages_window": [first, last], "flow_total": len(source.parsed["flow"])}

    for item in source.parsed["flow"]:
        kind = item.get("kind", "para")
        page = item.get("page")
        page = int(page) if isinstance(page, int) else (int(item["block_ids"][0][1]) if item.get("block_ids") else 0)
        if page < lo or page > hi:
            continue

        text = (item.get("text") or "").strip()
        block_ids = list(item.get("block_ids") or [])
        blocks = [source.blocks[b] for b in block_ids if b in source.blocks]

        if kind in SKIP_KINDS:
            skipped.append({"kind": kind, "page": page, "block_ids": block_ids,
                            "reason": "版式元素（banner/toc），不属于正文语义",
                            "text": text[:120]})
            continue
        why = _is_skippable_text(text) if text else None
        if why and kind != "figure":
            skipped.append({"kind": kind, "page": page, "block_ids": block_ids,
                            "reason": why, "text": text[:120]})
            continue

        role = ROLE_BY_KIND.get(kind, "body")
        translate = kind not in NO_TRANSLATE_KINDS
        note = ""
        explanation = ""

        if kind == "figure":
            unit = Unit(id=f"fig:{item.get('figure_id')}", kind=kind, role=role,
                        page=page, text="", block_ids=block_ids,
                        bbox=item.get("bbox") or [], translate=False,
                        figure_image=item.get("image"),
                        note="图区（无可译文字）；图内文字由解析器隔离在 inner_text",
                        explanation="图区本身不译，题注单独成单元")
            units.append(unit)
            continue

        if kind == "meta":
            role = "authors" if _looks_like_authors(text) else "meta"
            if IDENTIFIER_RE.match(text) or "@" in text:
                translate = False
                note = "标识符（DOI/邮箱）：保持原文，不译"
            elif role == "meta":
                note = "刊头元数据（日期等）；数字与日期格式按中文习惯重排"
            else:
                note = "作者列表；上标单位编号必须原样保留"
            explanation = "元数据按角色分别处理：日期可译，标识符不译"
        elif kind == "heading":
            note = "章节标题；层级由解析器 level 给出，不得并入正文"
            explanation = "标题单独成段，保留层级"
        elif kind == "caption":
            note = "图/表题注；编号与面板字母（a/b/c）原样保留"
            explanation = "题注单独成段，编号不可改"
        elif kind == "footnote":
            role = "affiliation"
            note = "作者单位/脚注；机构名保留英文原形并给中文通名"
            explanation = "单位名保留原文，便于核对"
        elif kind == "formula":
            translate = False
            note = "公式：按字符保真保留，不做文字化改写"
            explanation = "公式不是自然语言，翻译只会引入误差"
        elif kind == "reference":
            translate = False
            note = "参考文献条目：保留原文（作者/刊名/卷期页码）"
            explanation = "条目不是散文，保留原文更可核"
        elif kind == "table":
            tbl = source.tables.get(item.get("table_id") or "", {})
            note = "表格：按单元格翻译，行列结构不得改动"
            explanation = "表格逐格翻译，编号与单位保留"
            unit = Unit(id="+".join(block_ids) or f"tbl:{item.get('table_id')}",
                        kind=kind, role="table", page=page, text=text,
                        block_ids=block_ids, bbox=_union_bbox(blocks), translate=True,
                        note=note, cells=tbl.get("cells", []) or [], explanation=explanation)
            units.append(unit)
            continue
        elif kind == "figure_note":
            note = "图内注释（缩写表等）；保留缩写原形"
            explanation = "图注补充说明，与题注分开保留"
        elif kind == "para":
            if not seen_abstract and len(text) >= ABSTRACT_MIN_CHARS and not blocks_for_heading(blocks):
                role = "abstract"
                note = "摘要；数字、单位、终点指标须与原文一致"
                explanation = "首页首个长段落按摘要处理"
                seen_abstract = True
            else:
                note = "正文段落；数字/单位/公式/文献标记逐一保留"
                explanation = "正文段落"
        elif kind == "table_text":
            note = "表格附带文字；保留数字与单位"
            explanation = "表格说明文字"

        glyph_loss = any(bool(b.get("glyph_loss")) for b in blocks)
        if glyph_loss:
            note = (note + "；" if note else "") + "该块含无法映射的符号（解析器标记 glyph_loss），不猜测补全"

        section = ""
        if blocks:
            sec = source.sections.get(blocks[0].get("section_id") or "")
            section = (sec or {}).get("title", "") if sec else ""

        units.append(Unit(
            id="+".join(block_ids) if block_ids else f"{kind}:{page}",
            kind=kind, role=role, page=page, text=text, block_ids=block_ids,
            bbox=_union_bbox(blocks), size=float(blocks[0].get("size", 0.0)) if blocks else 0.0,
            translate=translate, note=note, section=section,
            glyph_loss=glyph_loss, explanation=explanation,
            level=int(item.get("level") or 0)))

    debug["units"] = len(units)
    debug["translatable"] = sum(1 for u in units if u.translate)
    debug["skipped"] = len(skipped)
    if stitch:
        before = len(units)
        units = merge_flow_continuations(units, debug)
        debug["units_after_stitch"] = len(units)
        debug["stitched"] = before - len(units)
    units = strip_trailing_furniture(units, source, debug)
    return units, skipped, debug


def blocks_for_heading(blocks: Sequence[Dict]) -> bool:
    return any(b.get("type") == "heading" for b in blocks)


def write_units(work: Path, units: Sequence[Unit], skipped: Sequence[Dict],
                debug: Dict) -> Path:
    path = Path(work) / "01_units" / "units.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"debug": debug, "units": [u.as_dict() for u in units],
               "skipped": list(skipped)}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# 翻译单元（来自 pdf-paper-parser 的 reading flow）", "",
          f"- 单元 {debug['units']} 个，其中可译 {debug['translatable']} 个，跳过 {debug['skipped']} 个",
          f"- 页窗口 {debug['pages_window'][0]}-{debug['pages_window'][1]}", ""]
    for u in units:
        flag = "译" if u.translate else "不译"
        md.append(f"- **`{u.id}`** · {u.role} · p{u.page + 1} · {flag} · {len(u.text)} 字"
                  f"{(' · ' + u.explanation) if u.explanation else ''}")
        md.append(f"  - {(u.text[:150] + '…') if len(u.text) > 150 else u.text}")
    if skipped:
        md += ["", "## 跳过的版式元素", ""]
        for s in skipped:
            md.append(f"- `{s['kind']}` p{s['page'] + 1} · {s['reason']} · {s['text'][:80]}")
    (path.parent / "units.md").write_text("\n".join(md), encoding="utf-8")
    return path


def load_units(work: Path) -> List[Unit]:
    path = Path(work) / "01_units" / "units.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    out: List[Unit] = []
    for d in data["units"]:
        out.append(Unit(id=d["id"], kind=d["kind"], role=d["role"], page=d["page"],
                        text=d["text"], block_ids=d.get("block_ids", []),
                        bbox=d.get("bbox", []), size=d.get("size", 0.0),
                        translate=d.get("translate", True), note=d.get("note", ""),
                        section=d.get("section", ""), cells=d.get("cells", []),
                        glyph_loss=d.get("glyph_loss", False),
                        figure_image=d.get("figure_image"),
                        explanation=d.get("explanation", ""),
                        level=int(d.get("level") or 0)))
    return out
