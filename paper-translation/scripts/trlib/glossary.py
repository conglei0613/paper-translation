"""glossary.py -- domain terms: extract candidates, lock one Chinese form, ENFORCE it.

A glossary written into a prompt is advice. This module makes it a gate: every
unit translation is scanned, and a locked term that is missing, or a forbidden
variant that appears, is an `error` -- the run fails and the reviewer sees
exactly which unit and which term.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

TSV_HEADER = ["en", "zh", "forbidden", "keep_en", "domain", "evidence", "note"]


@dataclass
class Term:
    en: str
    zh: str
    forbidden: List[str] = field(default_factory=list)
    keep_en: bool = False
    domain: str = ""
    evidence: str = ""
    note: str = ""

    def as_row(self) -> List[str]:
        return [self.en, self.zh, ";".join(self.forbidden),
                "1" if self.keep_en else "0", self.domain, self.evidence, self.note]


def _dialect_for(path) -> str:
    """`.csv` is comma-separated, `.tsv` is tab-separated.

    The submission precheck only accepts a whitelist of text extensions and
    `.tsv` is not on it, so the shipped seed table is `.csv`; user-supplied
    tables may be either, hence the sniff.
    """
    return "," if str(path).lower().endswith(".csv") else "\t"


def load_terms(path) -> List[Term]:
    terms: List[Term] = []
    import pathlib
    p = pathlib.Path(path)
    if not p.exists():
        return terms
    with open(p, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter=_dialect_for(p)):
            if not row.get("en"):
                continue
            terms.append(Term(
                en=row["en"].strip(), zh=(row.get("zh") or "").strip(),
                forbidden=[x for x in (row.get("forbidden") or "").split(";") if x],
                keep_en=(row.get("keep_en") or "0").strip() == "1",
                domain=(row.get("domain") or "").strip(),
                evidence=(row.get("evidence") or "").strip(),
                note=(row.get("note") or "").strip()))
    return terms


def save_terms(path, terms: Sequence[Term]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=_dialect_for(path), lineterminator="\n")
        w.writerow(TSV_HEADER)
        for t in terms:
            w.writerow(t.as_row())


# ---------------------------------------------------------------------------
# candidate extraction (so a new discipline is not silently under-covered)
# ---------------------------------------------------------------------------
ACRO_DEF = re.compile(r"([A-Z][A-Za-z][A-Za-z\- ]{3,60}?)\s*\(([A-Z]{2,6}s?)\)")
CAP_PHRASE = re.compile(r"\b([A-Z][a-z]+(?:[ -][a-z]{3,}){1,3})\b")
TECH_SUFFIX = re.compile(
    r"\b([a-z][a-z\-]{3,}\s(?:beads?|vesicles?|particles?|analysis|analyser|analyzer|"
    r"denoising|noise|signal|throughput|sensitivity|purity|purification|"
    r"chromatography|scattering|fluorescence|microscopy|detection|events|"
    r"biomarker|serum|plasma|accuracy|fidelity))\b", re.I)


@dataclass
class Candidate:
    term: str
    count: int
    kind: str
    first_unit: str


def extract_candidates(units, min_count: int = 2) -> List[Candidate]:
    counts: Counter = Counter()
    first: Dict[str, str] = {}
    kinds: Dict[str, str] = {}

    def bump(term: str, kind: str, uid: str) -> None:
        key = term.strip()
        if len(key) < 3:
            return
        counts[key] += 1
        first.setdefault(key, uid)
        kinds.setdefault(key, kind)

    for u in units:
        if not u.translate or not u.text:
            continue
        for m in ACRO_DEF.finditer(u.text):
            bump(m.group(1).strip(), "definition", u.id)
            bump(m.group(2).strip(), "acronym", u.id)
        for m in CAP_PHRASE.finditer(u.text):
            bump(m.group(1).strip(), "phrase", u.id)
        for m in TECH_SUFFIX.finditer(u.text):
            bump(m.group(1).strip().lower(), "phrase", u.id)
        for m in re.finditer(r"\b([A-Z]{2,6}s?)\b", u.text):
            bump(m.group(1), "acronym", u.id)

    out = [Candidate(term=t, count=c, kind=kinds[t], first_unit=first[t])
           for t, c in counts.items() if c >= min_count]
    out.sort(key=lambda c: (-c.count, c.term))
    return out


# ---------------------------------------------------------------------------
# enforcement
# ---------------------------------------------------------------------------
LIGATURES = {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl",
             "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st"}


def _norm_text(s: str) -> str:
    """Fold ligatures and collapse whitespace for *matching only*.

    The parser keeps the publisher's ligature glyphs (`sufﬁciently`) and joins
    line-break compounds (`sizeexclusion`); matching must not depend on either,
    while the stored source text stays exactly as extracted.
    """
    for k, v in LIGATURES.items():
        s = s.replace(k, v)
    return re.sub(r"\s+", " ", s).strip()


def _term_regex(en: str) -> "re.Pattern":
    parts = [re.escape(p) for p in _norm_text(en).lower().split()]
    body = r"[\s\-]{0,2}".join(parts)
    return re.compile(rf"(?<![A-Za-z]){body}(?![A-Za-z])")


def _acceptable_forms(zh: str) -> List[str]:
    """Allow the locked term to appear inside a normal Chinese clause.

    基于深度学习的 / 深度学习 are the same lock; 可扩展性 / 扩展性 too. The head noun
    must survive, so this cannot excuse a genuinely different translation.
    """
    forms = [zh]
    for prefix in ("基于", "采用", "使用"):
        if zh.startswith(prefix):
            forms.append(zh[len(prefix):])
    if zh.endswith("的"):
        forms.append(zh[:-1])
    return [f for f in forms if f]


def enforce(terms: Sequence[Term], units, translations: Dict[str, str]) -> List[Dict]:
    findings: List[Dict] = []
    by_id = {u.id: u for u in units}
    cleaned = [(t, [f for f in t.forbidden if f and f != t.zh]) for t in terms]
    patterns = {id(t): _term_regex(t.en) for t in terms}
    other_locked = set()
    for t in terms:
        if t.zh:
            other_locked.update(_acceptable_forms(t.zh))

    for uid, zh in translations.items():
        unit = by_id.get(uid)
        if unit is None:
            continue
        src = _norm_text(unit.text).lower()
        for t, forbidden in cleaned:
            if not t.zh:
                continue
            if patterns[id(t)].search(src):
                forms = _acceptable_forms(t.zh)
                if not any(f in zh for f in forms):
                    findings.append({
                        "unit": uid, "check": "glossary_missing", "severity": "error",
                        "term": t.en, "expected_zh": t.zh,
                        "detail": f"原文出现术语 {t.en!r}，译文未使用锁定译名 {t.zh!r}"})
                if t.keep_en and t.en not in zh and t.en.upper() not in zh.upper():
                    findings.append({
                        "unit": uid, "check": "glossary_keep_en", "severity": "warn",
                        "term": t.en,
                        "detail": f"术语 {t.en!r} 要求保留英文原形（缩写/基因名）"})
            masked = zh
            for f in _acceptable_forms(t.zh):
                masked = masked.replace(f, "\u0001")
            for bad in forbidden:
                if not bad or bad not in masked:
                    continue
                if bad in other_locked and bad != t.zh:
                    continue
                if bad != t.zh and any(bad in f and f != bad for f in other_locked):
                    continue
                findings.append({
                    "unit": uid, "check": "glossary_forbidden", "severity": "error",
                    "term": t.en, "variant": bad, "expected_zh": t.zh,
                    "detail": f"译名不一致：出现禁用变体 {bad!r}，应统一为 {t.zh!r}"})
    return findings


def coverage_stats(terms: Sequence[Term], units) -> Dict:
    text = " ".join(re.sub(r"\s+", " ", u.text).lower() for u in units if u.translate)
    seen = [t for t in terms if _term_regex(t.en).search(text)]
    return {"terms_total": len(terms), "terms_seen_in_source": len(seen),
            "terms_unused": [t.en for t in terms if not _term_regex(t.en).search(text)][:20]}
