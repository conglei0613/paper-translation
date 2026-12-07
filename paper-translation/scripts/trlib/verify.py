"""verify.py -- the checks that make a translation reviewable.

Nothing here judges style. Each rule protects a fact that must survive
translation (numbers, units, formula characters, citation markers, negation,
terminology) or a structural guarantee (no unit dropped, none translated
twice). Severities are a contract:

    error : demonstrably wrong or incomplete -> the run fails
    warn  : suspicious, needs a human -> goes to the review queue
    info  : audit trail only

The unit ids are the parser's own block-id chains (`p0b9+p0b10`), so every
finding is one lookup away from a bbox in `parsed.json`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# tokens
# ---------------------------------------------------------------------------
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")
#: superscript/full-width digits are the same number as their ASCII form, so
#: `kW/mm²` must satisfy the source's `kW/mm2` and vice versa
SUPERSCRIPT_MAP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹０１２３４５６７８９", "01234567890123456789")


def _fold_digits(text: str) -> str:
    return text.translate(SUPERSCRIPT_MAP)
CITE_RE = re.compile(r"\^\{([^}]*)\}")
UNIT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?\s*)(nm|µm|um|mm|cm|kW|W|mW|µW|kHz|MHz|Hz|"
    r"mL|µL|ng|µg|mg|kg|g|min|ms|s|°C|K|Pa|kPa|MPa|mM|µM|nM|%|"
    r"events/second|events/s|Da|kDa|bp|kb|rpm|fps|px)", re.I)
MATH_EQ = re.compile(r"[A-Za-z]\s*=\s*[^,;.]{1,48}")
MATH_DIGIT = re.compile(r"[A-Za-z]\s*2\s*[A-Za-z]")
GLYPH_ARTIFACTS = re.compile(r"[ðÞ\uE000-\uF8FF\uFFFD]")
NEG_EN = ["not", "no ", "cannot", "can not", "without", "fail", "lack", "rarely",
          "only", "less than", "fewer", "never", "insufficient", "limited",
          "barrier", "difficult", "struggle", "poor"]
NEG_ZH = ["不", "无", "未", "仅", "只", "难以", "缺乏", "限制", "障碍", "无法",
          "很少", "低于", "不足", "不能", "没有", "较难"]
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD = re.compile(r"\b[A-Za-z][A-Za-z\-]{3,}\b")

#: Latin script that legitimately survives in Chinese
LATIN_ALLOW = {
    "dna", "rna", "ev", "evs", "dnm", "cnn", "vae", "pmt", "pmts", "cd9", "cd147",
    "pbs", "fbs", "elisa", "pcr", "qpcr", "sds", "page", "hplc", "sec", "tem",
    "sem", "afm", "nmr", "maldi", "tof", "nih", "uk", "usa", "japan", "tokyo",
    "birmingham", "doi", "https", "org", "pdf", "cnn", "1d", "2d",
}
#: roles whose Latin script is expected (names, institutions, identifiers)
LATIN_ROLES = {"authors", "affiliation", "meta", "footnote", "reference", "formula",
               "figure", "figure_note"}
#: units that are translated into Chinese rather than copied
UNIT_TRANSLATABLE = {"events/second", "events/s"}


@dataclass
class Finding:
    unit: str
    check: str
    severity: str
    detail: str
    evidence: str = ""

    def as_dict(self) -> Dict:
        return {"unit": self.unit, "check": self.check, "severity": self.severity,
                "detail": self.detail, "evidence": self.evidence}


def _nums(text: str) -> List[str]:
    return [n.replace(" ", "") for n in NUM_RE.findall(_fold_digits(text))]


def _cites(text: str) -> List[str]:
    out: List[str] = []
    for group in CITE_RE.findall(text):
        out.extend([x.strip() for x in group.split(",") if x.strip()])
    return out


def _units_of(text: str) -> List[Tuple[str, str]]:
    return [(m.group(1).strip(), m.group(2)) for m in UNIT_RE.finditer(text)]


def _neg(text: str, cues: Sequence[str]) -> int:
    low = " " + text.lower() + " "
    return sum(low.count(c.lower()) for c in cues)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def check(units, zh: Dict[str, str], table_cells: Optional[Dict[str, List[Dict]]] = None
          ) -> Tuple[List[Finding], Dict]:
    findings: List[Finding] = []
    stats: Dict = {"units_total": len(units), "units_translated": 0,
                   "numbers_checked": 0, "numbers_matched": 0,
                   "units_checked": 0, "citations_checked": 0,
                   "table_cells_checked": 0, "table_cells_matched": 0}

    translatable = [u for u in units if u.translate]
    stats["units_translatable"] = len(translatable)
    ids = {u.id for u in units}

    # 1. coverage --------------------------------------------------------
    for u in translatable:
        if u.id not in zh or not zh[u.id].strip():
            findings.append(Finding(u.id, "coverage", "error",
                                    "该单元没有译文：漏译（长文分段最常见失败）"))
    for uid in zh:
        if uid not in ids:
            findings.append(Finding(uid, "coverage", "error",
                                    "译文 id 在原文单元表中不存在：可能是重复翻译或已合并单元"))

    # 2. duplicates ------------------------------------------------------
    seen: Dict[str, str] = {}
    for uid, text in zh.items():
        key = re.sub(r"\s+", "", text)
        if len(key) < 40:
            continue
        if key in seen:
            findings.append(Finding(uid, "duplicate", "warn",
                                    f"与 {seen[key]} 译文完全相同：疑似重复翻译", text[:60]))
        else:
            seen[key] = uid

    # 3. per-unit facts --------------------------------------------------
    for u in translatable:
        target = zh.get(u.id)
        if not target:
            continue
        stats["units_translated"] += 1

        src_nums = _nums(u.text)
        tgt_nums = _nums(target)
        math_ctx = MATH_DIGIT.search(u.text) is not None
        stats["numbers_checked"] += len(src_nums)
        for n in src_nums:
            if n in tgt_nums:
                stats["numbers_matched"] += 1
            elif math_ctx and len(n) == 1:
                findings.append(Finding(
                    u.id, "number_math", "warn",
                    f"数字 {n} 未保留：该处为数学符号误码（见 symbol_decode），"
                    "译文按符号处理属合理判断，需人工确认", u.text[:90]))
            else:
                findings.append(Finding(u.id, "number_missing", "error",
                                        f"数字 {n} 未出现在译文中", u.text[:90]))
        for n in tgt_nums:
            if n not in src_nums and n not in ("1", "2", "3", "0"):
                if u.role in ("meta", "table"):
                    continue
                findings.append(Finding(u.id, "number_added", "warn",
                                        f"译文出现原文没有的数字 {n}", target[:90]))

        for num_raw, unit_s in _units_of(u.text):
            if unit_s.lower() in UNIT_TRANSLATABLE:
                continue
            stats["units_checked"] += 1
            num = num_raw.replace(" ", "")
            if num not in target or unit_s.lower() not in target.lower():
                findings.append(Finding(u.id, "unit", "warn",
                                        f"单位 {num}{unit_s} 未完整保留", target[:90]))

        src_cites = _cites(u.text)
        stats["citations_checked"] += len(src_cites)
        tgt_cites = _cites(target)
        for c in src_cites:
            if c not in tgt_cites:
                findings.append(Finding(u.id, "citation", "warn",
                                        f"文献上标 {{{c}}} 未在译文中保留", u.text[:90]))

        for m in MATH_EQ.finditer(u.text):
            expr = m.group(0).strip()
            if len(expr) < 5:
                continue
            var = re.match(r"([A-Za-z])\s*=", expr).group(1)
            if f"{var} " not in target and f"{var}=" not in target:
                findings.append(Finding(u.id, "formula", "warn",
                                        f"公式片段 {expr!r} 在译文中缺失或改写", target[:90]))

        en_neg, zh_neg = _neg(u.text, NEG_EN), _neg(target, NEG_ZH)
        if en_neg and not zh_neg:
            findings.append(Finding(u.id, "negation", "warn",
                                    f"原文 {en_neg} 处否定/限定，译文无对应否定词"
                                    "（漏译否定会反转结论）", u.text[:110]))
        elif en_neg >= 3 and zh_neg * 2 < en_neg:
            findings.append(Finding(u.id, "negation", "warn",
                                    f"否定/限定词明显少译：原文 {en_neg} 处，译文 {zh_neg} 处",
                                    u.text[:110]))

        if MATH_DIGIT.search(u.text):
            findings.append(Finding(u.id, "symbol_decode", "warn",
                                    "原文形如 'x 2 R'，很可能是 '∈' 被 PDF 解码成 '2'："
                                    "须按原图核对，勿照抄", u.text[:90]))
        if GLYPH_ARTIFACTS.search(u.text) or u.glyph_loss:
            findings.append(Finding(u.id, "glyph_loss", "warn",
                                    "该块含无法映射的符号（ð/Þ/私有区字符）："
                                    "不得猜测补全，需按原图核对", u.text[:90]))

        if u.role not in LATIN_ROLES:
            latin = [w for w in LATIN_WORD.findall(target) if w.lower() not in LATIN_ALLOW]
            cjk = len(CJK_RE.findall(target))
            if len(latin) > max(3, cjk // 25):
                findings.append(Finding(u.id, "untranslated", "warn",
                                        f"译文残留 {len(latin)} 个英文词（正文仍未译完）",
                                        " ".join(latin[:12])))
            en_chars = len(re.findall(r"\S", u.text))
            if en_chars >= 40:
                ratio = cjk / max(en_chars, 1)
                if ratio < 0.20:
                    findings.append(Finding(u.id, "length", "warn",
                                            f"中文字数/原文字符 = {ratio:.2f}，疑似漏句",
                                            target[:90]))
                elif ratio > 1.20:
                    findings.append(Finding(u.id, "length", "info",
                                            f"中文字符比 {ratio:.2f} 偏高，可能增译",
                                            target[:90]))

    # 4. tables: structure + per-cell numbers ----------------------------
    for u in translatable:
        if u.role != "table" or not u.cells:
            continue
        target = zh.get(u.id, "")
        rows = target.count("\n") + 1 if target else 0
        if target and rows < 2:
            findings.append(Finding(u.id, "table_shape", "warn",
                                    "表格译文不是多行 Markdown 表：行列结构可能被压平",
                                    target[:90]))
        for cell in u.cells:
            ctext = (cell.get("text") or "").strip()
            if not ctext:
                continue
            stats["table_cells_checked"] += 1
            if ctext in target:
                stats["table_cells_matched"] += 1
                continue
            for n in _nums(ctext):
                if n in target:
                    stats["table_cells_matched"] += 1
                else:
                    findings.append(Finding(u.id, "table_cell_number", "warn",
                                            f"表单元格数字 {n} 未出现在表格译文中",
                                            ctext[:60]))

    summary = _summarise(findings, stats)
    return findings, summary


def dedupe(findings: List[Finding]) -> List[Finding]:
    seen, out = set(), []
    for f in findings:
        key = (f.unit, f.check, f.severity, f.detail)
        if key in seen:
            continue
        seen.add(key)
        out.append(f)
    return out


def _summarise(findings: List[Finding], stats: Dict) -> Dict:
    by_sev = {"error": 0, "warn": 0, "info": 0}
    by_check: Dict[str, int] = {}
    for f in findings:
        by_sev[f.severity] = by_sev.get(f.severity, 0) + 1
        by_check[f.check] = by_check.get(f.check, 0) + 1
    out = dict(stats)
    out.update({
        "findings_error": by_sev["error"],
        "findings_warn": by_sev["warn"],
        "findings_info": by_sev["info"],
        "findings_by_check": by_check,
        "number_retention": (round(stats["numbers_matched"] / stats["numbers_checked"], 4)
                             if stats.get("numbers_checked") else None),
        "table_cell_retention": (
            round(stats["table_cells_matched"] / stats["table_cells_checked"], 4)
            if stats.get("table_cells_checked") else None),
    })
    return out
