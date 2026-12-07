"""qc.py -- visual evidence: where each unit sits, and whether the Chinese fits.

Three pictures answer three reviewer questions:

1. `page<N>_units.png`   -- did the parser cut the page where I think it did?
2. `page<N>_zh.png`      -- if the Chinese were poured back into the original
                              boxes, would it fit? (overflow is measured, not
                              eyeballed)
3. `page<N>_compare.png` -- original page next to the Chinese re-typeset page

Rendering only. Text and coordinates come from `parsed.json`; this module never
decides reading order.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/System/Library/Fonts/PingFang.ttc",
]
ROLE_COLOURS = {
    "title": (219, 39, 119), "authors": (147, 51, 234), "abstract": (37, 99, 235),
    "heading": (217, 119, 6), "body": (22, 163, 74), "caption": (8, 145, 178),
    "figure_note": (13, 148, 136), "affiliation": (120, 113, 108),
    "footnote": (120, 113, 108), "meta": (107, 114, 128), "table": (124, 58, 237),
    "table_text": (124, 58, 237), "formula": (220, 38, 38),
    "reference": (100, 116, 139), "figure": (234, 88, 12),
}


def find_cjk_font(explicit: Optional[str] = None) -> Optional[str]:
    if explicit and Path(explicit).exists():
        return explicit
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def _fitz():
    """Import PyMuPDF without the `fitz` deprecation warning."""
    try:
        import pymupdf  # type: ignore
        return pymupdf
    except Exception:
        try:
            import fitz  # type: ignore
            return fitz
        except Exception:
            return None


def render_page(pdf: Path, page_1based: int, out_png: Path, dpi: int = 110) -> Optional[Path]:
    """Rasterise one page: PyMuPDF first (the parser already needs it), then pdftoppm."""
    fitz = _fitz()
    if fitz is not None:
        try:
            doc = fitz.open(str(pdf))
            if 0 <= page_1based - 1 < doc.page_count:
                doc[page_1based - 1].get_pixmap(dpi=dpi).save(str(out_png))
                doc.close()
                return out_png
            doc.close()
        except Exception:
            pass
    exe = shutil.which("pdftoppm")
    if exe:
        with tempfile.TemporaryDirectory() as td:
            stem = Path(td) / "p"
            subprocess.run([exe, "-f", str(page_1based), "-l", str(page_1based),
                            "-r", str(dpi), "-png", "-singlefile", str(pdf), str(stem)],
                           capture_output=True)
            produced = stem.with_suffix(".png")
            if produced.exists():
                shutil.copy(produced, out_png)
                return out_png
    return None


def page_size(pdf: Path, page_1based: int) -> Tuple[float, float]:
    fitz = _fitz()
    if fitz is None:
        return 595.0, 842.0
    try:
        doc = fitz.open(str(pdf))
        r = doc[page_1based - 1].rect
        doc.close()
        return float(r.width), float(r.height)
    except Exception:
        return 595.0, 842.0


def overlay_units(page_png: Path, units: Sequence, page_1based: int, out_png: Path,
                  dpi: int = 110) -> Optional[Path]:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    font = find_cjk_font()
    img = Image.open(page_png).convert("RGB")
    draw = ImageDraw.Draw(img)
    k = dpi / 72.0
    for u in units:
        if u.page + 1 != page_1based or not u.bbox:
            continue
        colour = ROLE_COLOURS.get(u.role, (17, 24, 39))
        x0, y0, x1, y1 = [v * k for v in u.bbox]
        draw.rectangle([x0, y0, x1, y1], outline=colour, width=2)
        f = ImageFont.truetype(font, 14) if font else None
        label = u.id.split("+")[0]
        draw.rectangle([x0 - 1, max(0, y0 - 16), x0 + 6 + 7.4 * len(label), max(12, y0 - 1)],
                       fill=colour)
        draw.text((x0 + 2, max(0, y0 - 15)), label, fill=(255, 255, 255), font=f)
    img.save(out_png)
    return out_png


def _wrap(draw, text: str, font, max_w: float) -> List[str]:
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if draw.textlength(trial, font=font) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def render_zh_page(units: Sequence, zh: Dict[str, str], out_png: Path, page_1based: int,
                   page_w: float, page_h: float, dpi: int = 110
                   ) -> Tuple[Optional[Path], List[Dict]]:
    """Pour the Chinese back into the original unit boxes and measure overflow."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None, []
    font_path = find_cjk_font()
    if not font_path:
        return None, []
    k = dpi / 72.0
    img = Image.new("RGB", (int(page_w * k), int(page_h * k)), "white")
    draw = ImageDraw.Draw(img)
    overflow: List[Dict] = []

    for u in units:
        if u.page + 1 != page_1based or not u.translate or not u.bbox:
            continue
        target = zh.get(u.id)
        if not target:
            continue
        x0, y0, x1, y1 = [v * k for v in u.bbox]
        # Chinese glyphs are ~1 em wide against ~0.5 em for Latin, so a fair
        # re-typeset uses near the original size and reports the overflow rather
        # than shrinking the type until the number looks good
        size = max(6.0, (u.size or 8.0) * k * 1.02)
        font = ImageFont.truetype(font_path, int(round(size)))
        lines = _wrap(draw, target.replace("^{", "").replace("}", ""), font, x1 - x0)
        line_h = size * 1.42
        box_h = y1 - y0
        if lines and len(lines) * line_h > box_h + 1:
            fits = max(1, int(box_h // line_h))
            overflow.append({"unit": u.id, "lines_needed": len(lines), "lines_fit": fits,
                             "overflow_lines": len(lines) - fits,
                             "tail": "".join(lines[fits:])[:40]})
            lines = lines[:fits]
        y = y0
        for ln in lines:
            draw.text((x0, y), ln, fill=(17, 24, 39), font=font)
            y += line_h
    img.save(out_png)
    return out_png, overflow


def side_by_side(left: Path, right: Path, out_png: Path,
                 left_label: str = "原文（PDF 渲染）",
                 right_label: str = "译文（回填原段落框）") -> Optional[Path]:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    a, b = Image.open(left).convert("RGB"), Image.open(right).convert("RGB")
    h, gap, head = max(a.height, b.height), 16, 34
    canvas = Image.new("RGB", (a.width + b.width + gap, h + head), "white")
    canvas.paste(a, (0, head))
    canvas.paste(b, (a.width + gap, head))
    d = ImageDraw.Draw(canvas)
    fp = find_cjk_font()
    f = ImageFont.truetype(fp, 18) if fp else None
    d.text((6, 8), left_label, fill=(17, 24, 39), font=f)
    d.text((a.width + gap + 6, 8), right_label, fill=(15, 118, 110), font=f)
    canvas.save(out_png)
    return out_png


def _bars(size, rows, title, font_path, pad=18):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(img)
    f_t = ImageFont.truetype(font_path, 20) if font_path else None
    f_l = ImageFont.truetype(font_path, 14) if font_path else None
    d.text((pad, pad), title, fill=(17, 24, 39), font=f_t)
    if not rows:
        d.text((pad, pad + 40), "no data", fill=(107, 114, 128), font=f_l)
        return img
    top, bottom = pad + 44, size[1] - pad - 20
    maxv = max(v for _, v in rows) or 1
    bh = max(14, (bottom - top) / max(len(rows), 1) - 8)
    for i, (label, value) in enumerate(rows):
        y = top + i * (bh + 8)
        w = (bottom - top - 90) * (value / maxv)
        colour = (220, 38, 38) if "error" in label.lower() else \
                 (234, 179, 8) if "warn" in label.lower() else (22, 163, 74)
        d.rectangle([pad + 150, y, pad + 150 + max(w, 2), y + bh], fill=colour)
        d.text((pad, y + 2), label[:24], fill=(31, 41, 55), font=f_l)
        d.text((pad + 156 + max(w, 2), y + 2), str(value), fill=(31, 41, 55), font=f_l)
    return img


def dashboard(out_png: Path, summary: Dict, findings: Sequence[Dict]) -> Optional[Path]:
    try:
        from PIL import Image
    except Exception:
        return None
    font_path = find_cjk_font()
    by_check: Dict[str, int] = {}
    for f in findings:
        k = f"{f['check']} ({f['severity']})"
        by_check[k] = by_check.get(k, 0) + 1
    left = _bars((760, 440), sorted(by_check.items(), key=lambda kv: -kv[1]),
                 "核验问题分布 / findings by check", font_path)
    right = _bars((560, 440), [
        ("单元总数 units", summary.get("units_total", 0)),
        ("已译 translated", summary.get("units_translated", 0)),
        ("数字保留 numbers kept", int(summary.get("numbers_matched", 0))),
        ("数字应保留 numbers", int(summary.get("numbers_checked", 0))),
        ("error", summary.get("findings_error", 0)),
        ("warn", summary.get("findings_warn", 0)),
    ], "覆盖率与事实核对 / coverage", font_path)
    canvas = Image.new("RGB", (left.width + right.width, 440), "white")
    canvas.paste(left, (0, 0))
    canvas.paste(right, (left.width, 0))
    canvas.save(out_png)
    return out_png


def scatter_length(out_png: Path, pairs: Sequence[Tuple[int, int]]) -> Optional[Path]:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return None
    W, H, pad = 720, 440, 56
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    fp = find_cjk_font()
    f = ImageFont.truetype(fp, 14) if fp else None
    if not pairs:
        img.save(out_png)
        return out_png
    top = max(max(x for x, _ in pairs), max(y for _, y in pairs), 1)
    for frac in (0.25, 0.5, 0.75, 1.0):
        X, Y = pad + (W - 2 * pad) * frac, H - pad - (H - 2 * pad) * frac
        d.line([pad, Y, W - pad, Y], fill=(243, 244, 246))
        d.line([X, pad, X, H - pad], fill=(243, 244, 246))
        d.text((W - pad + 2, Y - 6), f"{frac:.0%}", fill=(156, 163, 175), font=f)
    d.line([pad, H - pad, W - pad, pad], fill=(209, 213, 219), width=2)
    d.line([pad, H - pad, pad + (W - 2 * pad) * 0.5, H - pad - (H - 2 * pad) * 0.5],
           fill=(147, 197, 253), width=2)
    for x, y in pairs:
        X = pad + (W - 2 * pad) * (x / top)
        Y = H - pad - (H - 2 * pad) * (y / top)
        d.ellipse([X - 3, Y - 3, X + 3, Y + 3], fill=(15, 118, 110))
    d.text((pad, 14), "逐单元长度比 / length per unit", fill=(17, 24, 39), font=f)
    d.text((pad, H - 32), "x=原文字符  y=译文字数  灰线 1:1，蓝线 0.5:1",
           fill=(107, 114, 128), font=f)
    img.save(out_png)
    return out_png


def write_result(path: Path, payload: Dict) -> None:
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
