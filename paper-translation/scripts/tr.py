#!/usr/bin/env python3
"""tr.py -- 文献翻译流水线（构建在 pdf-paper-parser 解析结果之上）

本脚本不解析 PDF。版面、阅读顺序、跨页接续、图内文字全部由
`文献提取skill`（pdf-paper-parser）完成；这里只做翻译层该做的事。

    # 0) 环境/依赖自检（会去探测解析器在不在、能不能用）
    python tr.py doctor

    # 1) 取解析结果 + 建翻译单元（没有 parsed.json 就调用解析器生成一份）
    python tr.py units --pdf paper.pdf --pages 1-2 --work work

    # 2) 术语表：种子 + 本文候选
    python tr.py glossary --work work

    # 3) 逐单元翻译请求（带上一单元译文与适用术语）
    python tr.py plan --work work
    #    -> 按 work/03_translate/plan.jsonl 写 work/03_translate/zh.jsonl
    #       {"id": "p0b7", "zh": "……", "note": "译法依据"}

    # 4) 核验（退出码 2 = 有 error）
    python tr.py check --work work --zh work/03_translate/zh.jsonl

    # 5) 双语对照 + 图表 + 结构化结果
    python tr.py align  --work work --zh work/03_translate/zh.jsonl
    python tr.py qc     --work work --zh work/03_translate/zh.jsonl --pdf paper.pdf
    python tr.py report --work work --zh work/03_translate/zh.jsonl

    # 平台用法（/input/case.json -> /app/output）
    python tr.py case prepare  --case /input/case.json --work /app/work --out /app/output
    python tr.py case finalize --case /input/case.json --work /app/work --out /app/output
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from trlib import align as align_mod
from trlib import glossary as glossary_mod
from trlib import qc as qc_mod
from trlib import source as source_mod
from trlib import units as units_mod
from trlib import verify as verify_mod
from trlib import __version__

VERSION = __version__
ASSETS = HERE.parent / "assets"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def workdir(p: str) -> Path:
    w = Path(p)
    for sub in ("00_parse", "01_units", "02_glossary", "03_translate",
                "04_verify", "05_figures"):
        (w / sub).mkdir(parents=True, exist_ok=True)
    return w


def load_state(w: Path) -> Dict:
    p = w / "state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_state(w: Path, state: Dict) -> None:
    (w / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2),
                                  encoding="utf-8")


def load_zh(path: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not Path(path).exists():
        return out
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        out[rec["id"]] = rec.get("zh", "")
    return out


def load_notes(path: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    if not Path(path).exists():
        return out
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = json.loads(line)
        if rec.get("note"):
            out[rec["id"]] = rec["note"]
    return out


def _units(w: Path):
    return units_mod.load_units(w)


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------
def cmd_doctor(args) -> int:
    print(f"tr {VERSION} · python {sys.version.split()[0]}")
    try:
        pdir, how = source_mod.find_parser(args.parser_dir)
    except source_mod.ParserNotFound as exc:
        print(f"[x] 解析器未找到\n{exc}")
        return 3
    caps = source_mod.parser_capabilities(pdir)
    print(f"[ok] 解析器: {pdir}\n     定位方式: {how}")
    print(f"     版本: {json.dumps(caps.get('version'), ensure_ascii=False)}")
    print(f"     能力: --max-pages={caps['has_max_pages']} --pages={caps['has_pages']}")
    try:
        import fitz  # noqa: F401
        print("[ok] PyMuPDF 可用（渲染质检图需要）")
    except Exception:
        print("[!] PyMuPDF 不可用：将退回 pdftoppm，或跳过回填图")
    try:
        from PIL import Image  # noqa: F401
        print("[ok] Pillow 可用")
    except Exception:
        print("[!] Pillow 不可用：QC 图会跳过（不影响译文本体）")
    font = qc_mod.find_cjk_font()
    print(f"[{'ok' if font else '!'}] CJK 字体: {font or '未找到（回填图会跳过）'}")
    print(f"[ok] 术语种子: {ASSETS / 'glossary_seed.tsv'}"
          f" ({'存在' if (ASSETS / 'glossary_seed.tsv').exists() else '缺失'})")
    return 0


def cmd_units(args) -> int:
    t0 = time.time()
    w = workdir(args.work)
    state = load_state(w)

    run = source_mod.ensure_parsed(
        pdf=Path(args.pdf) if args.pdf else Path(state.get("pdf", "")),
        pages=args.pages, work=w, parser_dir=args.parser_dir,
        parsed_path=args.parsed, extra_args=args.parser_arg)
    src = source_mod.load_source(run.parsed_json)
    units, skipped, debug = units_mod.build_units(src, pages=args.pages)
    path = units_mod.write_units(w, units, skipped, debug)

    doc = src.document
    state.update({
        "pdf": str(args.pdf) if args.pdf else state.get("pdf"),
        "pages": args.pages, "parsed_json": str(run.parsed_json),
        "parser_dir": str(run.parser_dir), "parser_found_by": run.parser_filter,
        "parser_exit": run.exit_code, "parse_status": run.status,
        "parser_name": src.parser_name, "schema_version": src.schema_version,
        "document": {"title": doc.get("title"), "doi": doc.get("doi"),
                     "n_pages": doc.get("n_pages"), "sha256": doc.get("sha256")},
        "units": len(units), "translatable": sum(1 for u in units if u.translate),
        "skipped": len(skipped), "uncertainties": src.uncertainties,
        "units_seconds": round(time.time() - t0, 2), "version": VERSION,
    })
    save_state(w, state)
    print(f"[units] parsed={run.parsed_json.name} status={run.status} "
          f"units={len(units)} translatable={sum(1 for u in units if u.translate)} "
          f"skipped={len(skipped)} ({time.time() - t0:.1f}s)")
    if src.uncertainties:
        print(f"[units] 解析器给出 {len(src.uncertainties)} 条不确定项，已随结果转述")
    return 0


def cmd_glossary(args) -> int:
    w = workdir(args.work)
    units = _units(w)
    seed = glossary_mod.load_terms(args.seed) if args.seed else []
    extra = glossary_mod.load_terms(args.extra) if args.extra else []
    terms, seen = [], set()
    for t in extra + seed:                 # --extra 优先
        if t.en.lower() in seen:
            continue
        seen.add(t.en.lower())
        terms.append(t)

    cands = glossary_mod.extract_candidates(units)
    out = w / "02_glossary"
    with open(out / "candidates.tsv", "w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh, delimiter="\t", lineterminator="\n")
        wr.writerow(["term", "count", "kind", "first_unit", "in_glossary"])
        known = {t.en.lower() for t in terms}
        for c in cands:
            wr.writerow([c.term, c.count, c.kind, c.first_unit,
                         int(c.term.lower() in known)])

    for t in terms:
        if not t.evidence:
            for u in units:
                if u.translate and glossary_mod._term_regex(t.en).search(u.text.lower()):
                    t.evidence = u.id
                    break
    glossary_mod.save_terms(out / "glossary.tsv", terms)
    stats = glossary_mod.coverage_stats(terms, units)
    (out / "glossary_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[glossary] terms={len(terms)} candidates={len(cands)} "
          f"seen_in_source={stats['terms_seen_in_source']}")
    return 0


def cmd_plan(args) -> int:
    w = workdir(args.work)
    units = _units(w)
    terms = glossary_mod.load_terms(w / "02_glossary" / "glossary.tsv")
    prev_zh = load_zh(Path(args.zh)) if args.zh else {}
    out = w / "03_translate"

    lines = []
    for i, u in enumerate(units):
        if not u.translate:
            continue
        applicable = [{"en": t.en, "zh": t.zh, "forbidden": t.forbidden,
                       "keep_en": t.keep_en}
                      for t in terms
                      if t.zh and glossary_mod._term_regex(t.en).search(u.text.lower())]
        prev = units[i - 1] if i else None
        lines.append({
            "id": u.id, "role": u.role, "kind": u.kind, "page": u.page + 1,
            "block_ids": u.block_ids, "section": u.section,
            "en": u.text, "n_chars": len(u.text),
            "evidence": f"[p{u.page}·b{u.block_ids[0].split('b')[-1]}]" if u.block_ids else "",
            "context_prev_id": prev.id if prev else None,
            "context_prev_zh": prev_zh.get(prev.id, "")[:400] if prev else "",
            "glossary": applicable,
            "constraints": [
                "数字/单位/公式/文献标记必须逐一保留",
                "否定与限定条件不得丢失或加强",
                "术语必须使用 glossary 中的 zh，禁止 forbidden 变体",
                "只输出一段中文，不加解释；译法依据写进 note",
            ],
        })
    (out / "plan.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in lines), encoding="utf-8")
    (out / "zh.template.jsonl").write_text(
        "\n".join(json.dumps({"id": x["id"], "zh": "", "note": ""}, ensure_ascii=False)
                  for x in lines), encoding="utf-8")
    print(f"[plan] units_to_translate={len(lines)} -> {out / 'plan.jsonl'}")
    return 0


def cmd_check(args) -> int:
    w = workdir(args.work)
    units = _units(w)
    zh = load_zh(Path(args.zh))
    terms = glossary_mod.load_terms(w / "02_glossary" / "glossary.tsv")
    findings, summary = verify_mod.check(units, zh)
    findings = verify_mod.dedupe(findings)
    gfind = glossary_mod.enforce(terms, units, zh)

    all_findings = [f.as_dict() for f in findings] + gfind
    summary["glossary_findings"] = len(gfind)
    summary["findings_error"] = sum(1 for f in all_findings if f["severity"] == "error")
    summary["findings_warn"] = sum(1 for f in all_findings if f["severity"] == "warn")
    summary["findings_info"] = sum(1 for f in all_findings if f["severity"] == "info")
    by_check: Dict[str, int] = {}
    for f in all_findings:
        by_check[f["check"]] = by_check.get(f["check"], 0) + 1
    summary["findings_by_check"] = by_check

    out = w / "04_verify"
    (out / "verify.json").write_text(json.dumps(
        {"summary": summary, "findings": all_findings}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    with open(out / "findings.csv", "w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["unit", "check", "severity", "detail", "evidence"])
        for f in all_findings:
            wr.writerow([f["unit"], f["check"], f["severity"], f["detail"],
                         f.get("evidence", "")])
    print(f"[check] translated={summary['units_translated']}/"
          f"{summary.get('units_translatable') or summary['units_total']} "
          f"error={summary['findings_error']} warn={summary['findings_warn']} "
          f"number_retention={summary['number_retention']}")
    return 0 if summary["findings_error"] == 0 else 2


def cmd_align(args) -> int:
    w = workdir(args.work)
    units = _units(w)
    zh = load_zh(Path(args.zh))
    notes = load_notes(Path(args.zh))
    out = w / "03_translate"
    align_mod.write_markdown(out / "bilingual.md", units, zh, notes, args.title)
    align_mod.write_csv(out / "bilingual.csv", units, zh, notes)
    align_mod.write_jsonl(out / "bilingual.jsonl", units, zh, notes)
    align_mod.write_html(out / "bilingual.html", units, zh, notes, args.title,
                         subtitle="单元 ID = 解析器块号（pXbY），可在 parsed.json / "
                                  "evidence.md 中回查页码与 bbox")
    state = load_state(w)
    n = align_mod.write_zh_only(
        out / "zh_only.md", units, zh,
        source_note=f"译文（纯中文阅读版）· 原文 {Path(state.get('pdf') or '').name} "
                    f"第 {state.get('pages')} 页 · 由 paper-translation 生成；"
                    "逐段对照与译法依据见 bilingual.md / bilingual.html",
        with_ids=bool(args.with_ids))
    print(f"[align] -> {out / 'bilingual.md'} , .html , .csv , .jsonl , zh_only.md "
          f"({n} 段纯中文)")
    return 0


def cmd_qc(args) -> int:
    w = workdir(args.work)
    units = _units(w)
    zh = load_zh(Path(args.zh))
    state = load_state(w)
    figdir = w / "05_figures"
    made: List[str] = []

    pdf = Path(args.pdf or state.get("pdf") or "")
    dpi = args.dpi
    pages = sorted({u.page + 1 for u in units})
    rendered: Dict[int, Path] = {}
    if pdf.exists():
        for pno in pages:
            png = figdir / f"page{pno}_units.png"
            raw = figdir / f"page{pno}_original.png"
            if qc_mod.render_page(pdf, pno, raw, dpi=dpi):
                rendered[pno] = raw
                made.append(raw.name)
                if qc_mod.overlay_units(raw, units, pno, png, dpi=dpi):
                    made.append(png.name)

    verify_path = w / "04_verify" / "verify.json"
    if verify_path.exists():
        v = json.loads(verify_path.read_text(encoding="utf-8"))
        if qc_mod.dashboard(figdir / "qc_dashboard.png", v["summary"], v["findings"]):
            made.append("qc_dashboard.png")

    if qc_mod.scatter_length(figdir / "length_ratio.png",
                             [(len(u.text), len(zh.get(u.id, "")))
                              for u in units if u.translate]):
        made.append("length_ratio.png")

    overflow: List[Dict] = []
    for pno, raw in rendered.items():
        if not any(u.page + 1 == pno and u.translate for u in units):
            continue
        pw, ph = qc_mod.page_size(pdf, pno)
        zh_png = figdir / f"page{pno}_zh.png"
        img, over = qc_mod.render_zh_page(units, zh, zh_png, pno, pw, ph, dpi=dpi)
        overflow.extend(over)
        if img:
            made.append(zh_png.name)
            if qc_mod.side_by_side(raw, zh_png, figdir / f"page{pno}_compare.png"):
                made.append(f"page{pno}_compare.png")

    # parser's own figure crops are copied in, so "compare with the original
    # figure" does not require re-cropping anything
    parsed_figs = Path(state.get("parsed_json", "")).parent / "figures"
    if parsed_figs.exists():
        for png in sorted(parsed_figs.glob("*.png")):
            target = figdir / f"parser_{png.name}"
            target.write_bytes(png.read_bytes())
            made.append(target.name)

    (figdir / "overflow.json").write_text(json.dumps(overflow, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print(f"[qc] figures={len(made)} overflow_units={len(overflow)}")
    return 0


def cmd_report(args) -> int:
    w = workdir(args.work)
    units = _units(w)
    zh = load_zh(Path(args.zh))
    state = load_state(w)
    vpath = w / "04_verify" / "verify.json"
    v = json.loads(vpath.read_text(encoding="utf-8")) if vpath.exists() else {
        "summary": {}, "findings": []}
    ovp = w / "05_figures" / "overflow.json"
    overflow = json.loads(ovp.read_text(encoding="utf-8")) if ovp.exists() else []

    n_total, n_tr = len(units), sum(1 for u in units if u.translate)
    n_done = sum(1 for u in units if u.translate and zh.get(u.id))
    status = "success" if n_done == n_tr else ("partial" if n_done else "failed")
    review = [f for f in v["findings"] if f["severity"] in ("warn", "error")]

    result = {
        "case_id": args.case_id or state.get("case_id") or w.name,
        "status": status,
        "skill": {"name": "paper-translation", "version": VERSION,
                  "built_on": {"skill": "pdf-paper-parser",
                               "path": state.get("parser_dir"),
                               "located_by": state.get("parser_found_by"),
                               "schema_version": state.get("schema_version"),
                               "reading_order_model": state.get("parser_name")}},
        "input": {"pdf": state.get("pdf"), "pages": state.get("pages"),
                  "parsed_json": state.get("parsed_json"),
                  "document": state.get("document"),
                  "parse_status": state.get("parse_status")},
        "outputs": {
            "units": "01_units/units.json",
            "glossary": "02_glossary/glossary.tsv",
            "bilingual_markdown": "03_translate/bilingual.md",
            "bilingual_html": "03_translate/bilingual.html",
            "bilingual_csv": "03_translate/bilingual.csv",
            "bilingual_jsonl": "03_translate/bilingual.jsonl",
            "verification": "04_verify/verify.json",
            "findings": "04_verify/findings.csv",
        },
        "counts": {
            "units_total": n_total, "units_translatable": n_tr, "units_translated": n_done,
            "units_skipped_as_furniture": state.get("skipped"),
            "glossary_terms": len(glossary_mod.load_terms(w / "02_glossary" / "glossary.tsv")),
            "findings_error": v["summary"].get("findings_error", 0),
            "findings_warn": v["summary"].get("findings_warn", 0),
            "number_retention": v["summary"].get("number_retention"),
            "overflow_units": len(overflow),
        },
        "evidence": {
            "id_scheme": "解析器块号 p<page>b<block>（页从 0 起），多块合并写作 a+b；"
                         "与 <name>.evidence.md、parsed.json.blocks[].bbox 同一编号",
            "parsed_json": state.get("parsed_json"),
            "layout_owner": "pdf-paper-parser（本 Skill 不含版面算法）",
            "figures": sorted(p.name for p in (w / "05_figures").glob("*.png")),
            "document_sha256": (state.get("document") or {}).get("sha256"),
        },
        "uncertainty": {
            "parser_uncertainties": state.get("uncertainties", []),
            "human_review_queue": review[:80],
            "not_translated": [u.id for u in units if not u.translate],
            "symbol_decode_suspects": [
                {"unit": u.id, "text": u.text[:120]}
                for u in units if re.search(r"[A-Za-z]\s2\s[A-Za-z]", u.text)],
            "units_with_glyph_loss": [u.id for u in units if u.glyph_loss],
        },
        "limits": [
            "只翻译给定页范围；页外内容未处理",
            "图区本身不译；图内文字由解析器隔离在 inner_text，默认不译（见 not_translated）",
            "参考文献条目保留原文，不做结构化解析",
            "无文字层页面：解析器标 needs_ocr，本 Skill 不补写内容",
        ],
    }
    qc_mod.write_result(w / "result.json", result)
    print(f"[report] status={status} translated={n_done}/{n_tr} "
          f"error={result['counts']['findings_error']} -> {w / 'result.json'}")
    return 0


# ---------------------------------------------------------------------------
# platform adapter
# ---------------------------------------------------------------------------
def _load_case(path: Path) -> Dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return {}


def _case_field(case: Dict, keys, default=None):
    for k in keys:
        if k in case and case[k] not in (None, "", []):
            return case[k]
    return default


def _resolve_pdf(candidate, case_path: Path) -> Optional[str]:
    """Turn the case's pdf field into a path that actually exists.

    Order: as given (absolute or CWD-relative) -> relative to the case file ->
    /input -> any *.pdf next to the case file.
    """
    if not candidate:
        return None
    p = Path(str(candidate)).expanduser()
    for trial in (p, case_path.parent / p, Path("/input") / p.name,
                  Path("/input") / p):
        if trial.exists():
            return str(trial.resolve())
    if case_path.parent.exists():
        found = sorted(case_path.parent.rglob("*.pdf"))
        if found:
            return str(found[0].resolve())
    return str(p)


def cmd_case(args) -> int:
    w = workdir(args.work)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    case_path = Path(args.case)
    case = _load_case(case_path)
    case_id = _case_field(case, ("case_id", "id", "name", "title"), w.name)
    # CLI flags win over the case file; the case file wins over state
    pdf = args.pdf or _resolve_pdf(
        _case_field(case, ("pdf", "pdf_path", "file", "path", "material")), case_path)
    if not pdf:
        pdf = load_state(w).get("pdf")
    pages = args.pages or _case_field(case, ("pages", "page_range", "page", "range"), "1-1")
    state = load_state(w)
    state["case_id"] = case_id
    save_state(w, state)

    if args.stage == "prepare":
        rc = cmd_units(argparse.Namespace(work=args.work, pdf=pdf, pages=pages,
                                          parser_dir=args.parser_dir, parsed=None,
                                          parser_arg=None))
        if rc != 0:
            return rc
        cmd_glossary(argparse.Namespace(work=args.work,
                                        seed=str(ASSETS / "glossary_seed.tsv"),
                                        extra=None))
        cmd_plan(argparse.Namespace(work=args.work,
                                    zh=str(Path(args.work) / "03_translate" / "zh.jsonl")))
        zh = Path(args.work) / "03_translate" / "zh.jsonl"
        if not zh.exists() or not load_zh(zh):
            units = _units(w)
            pending = [u.id for u in units if u.translate]
            qc_mod.write_result(out / "result.json", {
                "case_id": case_id, "status": "partial",
                "reason": f"解析与术语表已完成，尚无译文：待译 {len(pending)} 个单元",
                "skill": {"name": "paper-translation", "version": VERSION},
                "outputs": {"units": "01_units/units.json",
                            "plan": "03_translate/plan.jsonl",
                            "glossary": "02_glossary/glossary.tsv"},
                "uncertainty": {"pending_units": pending[:200]},
                "limits": ["未产出双语对照：翻译步骤未完成"],
            })
        print(f"[case:prepare] {case_id} -> 待译单元见 {args.work}/03_translate/plan.jsonl")
        return 0

    zh = Path(args.work) / "03_translate" / "zh.jsonl"
    if not zh.exists():
        qc_mod.write_result(out / "result.json", {
            "case_id": case_id, "status": "partial",
            "reason": "找不到 zh.jsonl：翻译步骤尚未完成",
            "skill": {"name": "paper-translation", "version": VERSION}})
        return 3
    cmd_check(argparse.Namespace(work=args.work, zh=str(zh)))
    cmd_align(argparse.Namespace(work=args.work, zh=str(zh), title="双语对照"))
    cmd_qc(argparse.Namespace(work=args.work, zh=str(zh), pdf=pdf, dpi=110))
    rc = cmd_report(argparse.Namespace(work=args.work, zh=str(zh), case_id=case_id))

    import shutil
    for rel, name in [("03_translate/bilingual.md", "bilingual.md"),
                      ("03_translate/bilingual.html", "bilingual.html"),
                      ("03_translate/bilingual.csv", "bilingual.csv"),
                      ("02_glossary/glossary.tsv", "glossary.tsv"),
                      ("01_units/units.json", "units.json"),
                      ("04_verify/verify.json", "verification.json"),
                      ("04_verify/findings.csv", "findings.csv")]:
        src = Path(args.work) / rel
        if src.exists():
            shutil.copy(src, out / name)
    figs = Path(args.work) / "05_figures"
    if figs.exists():
        (out / "figures").mkdir(exist_ok=True)
        for png in sorted(figs.glob("*.png")):
            shutil.copy(png, out / "figures" / png.name)
    payload = json.loads((Path(args.work) / "result.json").read_text(encoding="utf-8"))
    payload["artifacts"] = sorted(p.name for p in out.iterdir() if p.is_file())
    qc_mod.write_result(out / "result.json", payload)
    print(f"[case:finalize] {payload['status']} -> {out / 'result.json'}")
    return rc


# ---------------------------------------------------------------------------
def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="tr", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"tr {VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("doctor", help="自检：解析器/渲染/字体/术语种子")
    p.add_argument("--parser-dir", default=None)
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("units", help="解析（或读取 parsed.json）并生成翻译单元")
    p.add_argument("--pdf", default=None)
    p.add_argument("--pages", default=None, help="如 1-2（1 起）；支持任意起页")
    p.add_argument("--work", default="work")
    p.add_argument("--parsed", default=None, help="直接给 parsed.json，跳过调用解析器")
    p.add_argument("--parser-dir", default=None)
    p.add_argument("--parser-arg", action="append", default=None,
                   help="透传给 parse_pdf.py 的额外参数，可重复")
    p.set_defaults(func=cmd_units)

    p = sub.add_parser("glossary", help="术语表：种子 + 本文候选")
    p.add_argument("--work", default="work")
    p.add_argument("--seed", default=str(ASSETS / "glossary_seed.tsv"))
    p.add_argument("--extra", default=None, help="本文专用锁定表（同 en 时优先）")
    p.set_defaults(func=cmd_glossary)

    p = sub.add_parser("plan", help="逐单元翻译请求")
    p.add_argument("--work", default="work")
    p.add_argument("--zh", default=None)
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("check", help="核验（error 时退出码 2）")
    p.add_argument("--work", default="work")
    p.add_argument("--zh", default="work/03_translate/zh.jsonl")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("align", help="双语对照 md/html/csv/jsonl + 纯中文阅读版")
    p.add_argument("--work", default="work")
    p.add_argument("--zh", default="work/03_translate/zh.jsonl")
    p.add_argument("--title", default="双语对照 · 段落对齐")
    p.add_argument("--with-ids", action="store_true",
                   help="纯中文版每段附 〔pXbY〕 定位标记")
    p.set_defaults(func=cmd_align)

    p = sub.add_parser("qc", help="版面框图 / 回填图 / 对比图 / 看板")
    p.add_argument("--work", default="work")
    p.add_argument("--zh", default="work/03_translate/zh.jsonl")
    p.add_argument("--pdf", default=None)
    p.add_argument("--dpi", type=int, default=110)
    p.set_defaults(func=cmd_qc)

    p = sub.add_parser("report", help="汇总 result.json")
    p.add_argument("--work", default="work")
    p.add_argument("--zh", default="work/03_translate/zh.jsonl")
    p.add_argument("--case-id", default=None)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("case", help="平台适配：/input/case.json -> /app/output")
    p.add_argument("stage", choices=("prepare", "finalize"))
    p.add_argument("--case", default="/input/case.json")
    p.add_argument("--work", default="/app/work")
    p.add_argument("--out", default="/app/output")
    p.add_argument("--pdf", default=None)
    p.add_argument("--pages", default=None)
    p.add_argument("--parser-dir", default=None)
    p.set_defaults(func=cmd_case)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
