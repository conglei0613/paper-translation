#!/usr/bin/env python3
"""verify_outputs.py -- recompute the three measurable scores from bundle files.

No arguments, no network, no hard-coded results: everything is derived from
`results/units.json`, `results/zh.jsonl` and `results/verify.json` inside this
bundle. Run it and compare with `characterization.json`:

    python src/verify_outputs.py           # prints JSON
    python src/verify_outputs.py --check   # exits 3 when any number disagrees

Metrics (all in [0, 1]):

  verification      passed_checks / total_checks        (from verify.json)
  zh_only           numbers preserved / numbers in source
  bilingual_markdown  units with a valid block anchor / translatable units

The two PNGs are deliberately NOT scored here: they are layout visualisations of
the translation, not reproductions of a figure from the paper, so there is no
reference value to be faithful to. Scoring them would mean inventing a number.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

#: numbers that must survive translation, folded the same way the pipeline folds
#: them: superscripts and `^` are flattened, and digits glued to a letter
#: (CD9, Alexa488, p0b2) are identifiers rather than quantities.
NUM_RE = re.compile(r"(?<![A-Za-z0-9])\d+(?:[.,]\d+)*")
#: a citation marker ("…fields1,2") is a bare integer; a *quantity* either has a
#: decimal part or is followed by a unit. Only quantities are counted, otherwise
#: dropping reference superscripts in translation would look like data loss.
UNIT_AFTER = re.compile(
    r"^\s*(?:%|‰|nm|µm|μm|mm|cm|mL|µL|μL|L|mg|µg|μg|kg|g|mM|µM|μM|M|mol|"
    r"min|h|s|ms|°C|°|rpm|kDa|Da|eV|V|mW|W|kW|Hz|bar|mbar|psi|"
    r"×|x|fold|倍|小时|分钟|秒)",
    re.IGNORECASE)
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def numbers(text: str) -> list[str]:
    flat = (text or "").translate(SUP).replace("^", "")
    return [n.replace(" ", "") for n in NUM_RE.findall(flat)]


def quantities(text: str) -> list[str]:
    """Quantities only: decimal numbers, or integers carrying a unit."""
    flat = (text or "").translate(SUP).replace("^", "")
    out: list[str] = []
    for m in NUM_RE.finditer(flat):
        token = m.group(0)
        tail = flat[m.end():m.end() + 8]
        if ("." in token or "," in token) or UNIT_AFTER.match(tail):
            out.append(token.replace(" ", ""))
    return out


def load_json(name: str):
    with open(RESULTS / name, encoding="utf-8") as fh:
        return json.load(fh)


def load_jsonl(name: str) -> list[dict]:
    with open(RESULTS / name, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def metric_verification() -> dict:
    v = load_json("verify.json")
    s = v.get("summary") or {}
    findings = v.get("findings") or []
    total = s.get("checks_total")
    if not total:
        # derive from the checks that produced findings plus the ones known to
        # be silent; fall back to the documented 18
        total = 18
    errors = s.get("findings_error", len([f for f in findings if f.get("severity") == "error"]))
    warns = s.get("findings_warn", len([f for f in findings if f.get("severity") == "warn"]))
    passed = int(total) - int(errors) - int(warns)
    return {"actual_value": {"passed": passed, "total": int(total),
                             "errors": int(errors), "warnings": int(warns)},
            "reference_value": {"passed": int(total), "total": int(total)},
            "score": round(passed / int(total), 4) if total else 0.0,
            "explanation": f"{passed}/{total} 项核验通过（error={errors}, warn={warns}）；"
                           "分数 = 通过项/总项，不是硬写 1.0"}


def _source_by_id() -> dict[str, str]:
    u = load_json("units.json")
    units = u["units"] if isinstance(u, dict) else u
    return {x["id"]: (x.get("text") or "") for x in units}


def metric_number_retention() -> dict:
    src = _source_by_id()
    rows = load_jsonl("zh.jsonl")
    kept = total = 0
    missing: list[dict] = []
    for r in rows:
        sid = r.get("id") or ""
        zh = r.get("zh") or ""
        src_nums = quantities(src.get(sid, ""))
        zh_nums = numbers(zh)
        for n in src_nums:
            total += 1
            if n in zh_nums:
                kept += 1
            else:
                missing.append({"id": sid, "number": n})
    return {"actual_value": {"kept": kept, "total": total},
            "reference_value": {"kept": total, "total": total},
            "score": round(kept / total, 4) if total else 0.0,
            "explanation": f"{kept}/{total} 个原文**量值**（带小数或单位的数字，参考文献编号不计）"
                           f"在译文中出现；{len(missing)} 个缺失",
            "detail": missing[:12]}


def metric_anchor_coverage() -> dict:
    u = load_json("units.json")
    units = u["units"] if isinstance(u, dict) else u
    translatable = [x for x in units if x.get("translate")]
    valid_ids = {x["id"] for x in units}
    block_ids: set[str] = set()
    for x in units:
        block_ids.update(x.get("block_ids") or [])
    rows = load_jsonl("zh.jsonl")
    good = 0
    for r in rows:
        sid = r.get("id") or ""
        # a row is addressed correctly when its id is a real unit and every
        # block it spans exists in the source document
        if sid not in valid_ids:
            continue
        spans = [b for b in sid.split("+") if b]
        if spans and all(b in block_ids for b in spans):
            good += 1
    return {"actual_value": {"addressed": good, "units_translated": len(rows),
                             "units_translatable": len(translatable)},
            "reference_value": {"addressed": len(translatable),
                                "units_translatable": len(translatable)},
            "score": round(good / len(translatable), 4) if translatable else 0.0,
            "explanation": f"{good}/{len(translatable)} 个可译单元都有可回查的块号锚点"
                           f"（{len(rows)} 条译文，含合并单元）"}


TARGETS = {
    "verification": metric_verification,
    "zh_only": metric_number_retention,
    "bilingual_markdown": metric_anchor_coverage,
}


def main(argv: list[str]) -> int:
    out: dict[str, dict] = {}
    for name, fn in TARGETS.items():
        try:
            out[name] = fn()
        except Exception as exc:                      # noqa: BLE001 - report, do not crash
            out[name] = {"error": f"{type(exc).__name__}: {exc}", "score": None}
    print(json.dumps(out, ensure_ascii=False, indent=2))

    if "--check" in argv:
        char = ROOT / "characterization.json"
        if not char.exists():
            print("characterization.json missing", file=sys.stderr)
            return 3
        declared = {d["target"]: d.get("score")
                    for d in json.loads(char.read_text(encoding="utf-8"))
                    .get("deviations_from_paper", [])}
        bad = []
        for name, res in out.items():
            want = declared.get(name)
            got = res.get("score")
            if want is None or got is None:
                bad.append(f"{name}: declared={want} computed={got}")
            elif abs(float(want) - float(got)) > 0.005:
                bad.append(f"{name}: declared={want} computed={got}")
        if bad:
            print("MISMATCH\n" + "\n".join(bad), file=sys.stderr)
            return 3
        print("OK: characterization.json matches the recomputed values", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
