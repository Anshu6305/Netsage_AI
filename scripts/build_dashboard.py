#!/usr/bin/env python3
"""
Build dashboard/NetSage_AI_Dashboard.xlsx from the project's real data.

    python3 scripts/build_dashboard.py

Sources (all generated, none hand-typed):
    data/cases.csv                     the dataset
    data/runs/latest_run.json          the recorded diagnosis run
    data/evaluation/evaluation.json    computed metrics
    human_review/review_log.csv        review decisions
    rule_checker/findings.json         deterministic findings

Sheets:
    Dashboard        headline metrics + 4 charts
    Raw Data         one row per case (every summary formula reads this)
    Rule Checker     findings by rule and severity
    Notes            provenance, terminology, and what the numbers do NOT mean

TERMINOLOGY (corrected from the earlier version of this workbook)
-----------------------------------------------------------------
The old sheet said "AI vs Human Agreement". That was wrong: the metric
compared the AI against the dataset's expected answer, not against a
human. This workbook uses:
    AI First-Pass Agreement   AI root cause vs the case's expected_fault
    Human Review Outcome      Accepted / Edited / Rejected by a person
    Human Correction Rate     (Edited + Rejected) / cases a human reviewed
Summary cells are Excel formulas over the Raw Data sheet, so the workbook
recomputes if a reviewer edits a row rather than carrying frozen numbers.
"""
from __future__ import annotations

import json
from collections import Counter

import _bootstrap  # noqa: F401
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app import config
from app.services import analytics_service, case_service

FONT = "Calibri"
NAVY = "1F3864"
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
HEADER_FONT = Font(name=FONT, bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name=FONT, bold=True, size=18, color=NAVY)
SUB_FONT = Font(name=FONT, size=10, italic=True, color="666666")
LABEL_FONT = Font(name=FONT, bold=True, size=10, color="444444")
STAT_FONT = Font(name=FONT, bold=True, size=20, color=NAVY)
BODY = Font(name=FONT, size=10)
WARN_FONT = Font(name=FONT, size=10, bold=True, color="B00020")
THIN = Side(style="thin", color="D6D6D6")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _provenance_sentence() -> str:
    """The dataset's provenance breakdown, in words, from live data.

    Written as a function rather than a literal because this sheet previously
    carried a hardcoded "All 32 cases are SYNTHETIC" line that silently became
    false the moment a verified real capture was added.
    """
    prov = analytics_service.provenance_metrics()
    counts = prov["counts"]
    total = prov["total"]
    parts = []
    label = {
        "verified_packet_tracer":
            "{n} captured from a real Packet Tracer session (screenshots included)",
        "reproducible_lab_scenario":
            "{n} authored but reproducible in Packet Tracer",
        "synthetic_evaluation":
            "{n} authored and NOT reproducible in Packet Tracer",
    }
    for tier in ("verified_packet_tracer", "reproducible_lab_scenario",
                 "synthetic_evaluation"):
        n = counts.get(tier, 0)
        if n:
            parts.append(label[tier].format(n=n))
    return (f"{total} cases: " + "; ".join(parts) + ". Every case declares its tier in "
            "the `provenance` column of data/cases.csv, and a test fails the build if a "
            "case claims the verified tier without a real-lab folder and screenshots "
            "behind it.")


def load_sources():
    cases = pd.read_csv(config.CASES_CSV)
    run = json.loads((config.RUNS_DIR / "latest_run.json").read_text(encoding="utf-8"))
    ev = json.loads(config.EVAL_JSON.read_text(encoding="utf-8"))
    reviews = (pd.read_csv(config.REVIEW_LOG_CSV) if config.REVIEW_LOG_CSV.exists()
               else pd.DataFrame(columns=["case_id"]))
    findings = json.loads(config.RULE_FINDINGS_JSON.read_text(encoding="utf-8"))
    return cases, run, ev, reviews, findings


def build_raw(cases, ev, reviews, findings):
    """One row per case, straight from the analytics service.

    The Analytics page in the app renders this same list, so the spreadsheet
    and the screen cannot disagree.
    """
    df = pd.DataFrame(analytics_service.per_case_table())
    order = ["case_id", "category", "severity", "difficulty", "osi_layer", "concept_tag",
             "provenance", "ai_verdict", "ai_confidence", "ai_correct_first_pass",
             "evidence_grounded", "rule_findings_fail", "top_rule_severity",
             "review_status", "review_source", "human_reviewed", "reviewer",
             "fix_state", "verification_status", "ai_root_cause", "final_diagnosis"]
    df = df[[c for c in order if c in df.columns]]
    return df.fillna("")


def write_sheet(ws, df, widths=None):
    for c, col in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=c, value=str(col))
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for r, row in enumerate(df.itertuples(index=False), start=2):
        for c, val in enumerate(row, start=1):
            cell = ws.cell(row=r, column=c, value=val if not isinstance(val, (list, dict))
                           else str(val))
            cell.font, cell.border = BODY, BOX
    for i, w in enumerate(widths or [], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"


def stat(ws, cell, label, value, note=""):
    col = cell[0]
    row = int(cell[1:])
    ws[f"{col}{row}"] = label
    ws[f"{col}{row}"].font = LABEL_FONT
    ws[f"{col}{row+1}"] = value
    ws[f"{col}{row+1}"].font = STAT_FONT
    if note:
        ws[f"{col}{row+2}"] = note
        ws[f"{col}{row+2}"].font = SUB_FONT




# ------------------------------------------------------------- extra sheets
def write_evaluation_sheet(wb, ev):
    ws = wb.create_sheet("Evaluation")
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 74
    ws["A1"] = "AI evaluation"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = ev["provenance"]["label"]
    ws["A2"].font = WARN_FONT if ev["provenance"]["is_mock"] else SUB_FONT

    rows = [
        ("", "", ""),
        ("METRIC", "VALUE", "WHAT IT MEANS"),
        ("Total cases", ev["totals"]["total_cases"], "Cases in the evaluated run"),
        ("Gradeable cases", ev["totals"]["gradeable_cases"],
         "Cases the automated grader could judge"),
        ("Correct on first pass", ev["totals"]["correct_first_pass"],
         "AI root cause matched the case's expected_fault"),
        ("Partially correct", ev["totals"]["partially_correct"],
         "Right direction, extra or missing concept"),
        ("Incorrect", ev["totals"]["incorrect"], "No concept overlap with the answer key"),
        ("Abstained", ev["totals"]["abstained_insufficient_evidence"],
         "Declared insufficient evidence instead of guessing - honest, but unresolved"),
        ("Pipeline errors", ev["totals"]["pipeline_errors"],
         "Cases where no usable structured diagnosis was produced"),
        ("", "", ""),
        ("AI FIRST-PASS AGREEMENT", ev["rates"]["first_pass_agreement"],
         "Agreement with the ANSWER KEY, judged by the automated concept-key grader. "
         "NOT agreement with a human, and NOT clinical accuracy."),
        ("Agreement including partial", ev["rates"]["first_pass_agreement_incl_partial"],
         "Correct + partially correct, over gradeable cases"),
        ("Incorrect rate", ev["rates"]["incorrect_rate"], "Incorrect over gradeable cases"),
        ("Abstention rate", ev["rates"]["abstention_rate"],
         "Read this alongside the agreement rate - a high abstention rate can flatter it"),
        ("", "", ""),
        ("GRADING METHOD", "", ev["provenance"]["grading_method"]),
    ]
    for i, (k, v, note) in enumerate(rows, start=4):
        ws.cell(row=i, column=1, value=k).font = LABEL_FONT if k.isupper() else BODY
        c = ws.cell(row=i, column=2, value=v)
        c.font = STAT_FONT if k.isupper() and v != "" else BODY
        if isinstance(v, float):
            c.number_format = "0%"
        n = ws.cell(row=i, column=3, value=note)
        n.font = BODY
        n.alignment = Alignment(wrap_text=True, vertical="top")

    start = len(rows) + 6
    ws.cell(row=start, column=1, value="AGREEMENT BY CATEGORY").font = LABEL_FONT
    hdr = ["Category", "Correct", "Partial", "Incorrect", "Abstained"]
    for j, h in enumerate(hdr, start=1):
        cell = ws.cell(row=start + 1, column=j, value=h)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for i, (cat, counts) in enumerate(sorted(ev["by_category"].items()), start=start + 2):
        ws.cell(row=i, column=1, value=cat).font = BODY
        for j, key in enumerate(["CORRECT", "PARTIAL", "INCORRECT", "ABSTAINED"], start=2):
            ws.cell(row=i, column=j, value=counts.get(key, 0)).font = BODY

    start2 = start + len(ev["by_category"]) + 4
    ws.cell(row=start2, column=1, value="AGREEMENT BY SEVERITY").font = LABEL_FONT
    for j, h in enumerate(["Severity"] + hdr[1:], start=1):
        cell = ws.cell(row=start2 + 1, column=j, value=h)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for i, (sev, counts) in enumerate(sorted(ev["by_severity"].items()), start=start2 + 2):
        ws.cell(row=i, column=1, value=sev).font = BODY
        for j, key in enumerate(["CORRECT", "PARTIAL", "INCORRECT", "ABSTAINED"], start=2):
            ws.cell(row=i, column=j, value=counts.get(key, 0)).font = BODY

    start3 = start2 + len(ev["by_severity"]) + 4
    ws.cell(row=start3, column=1, value="CONFIDENCE DISTRIBUTION").font = LABEL_FONT
    for j, h in enumerate(["Stated confidence", "Cases"], start=1):
        cell = ws.cell(row=start3 + 1, column=j, value=h)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for i, (conf, n) in enumerate(sorted(ev["confidence_distribution"].items()),
                                  start=start3 + 2):
        ws.cell(row=i, column=1, value=conf or "(none)").font = BODY
        ws.cell(row=i, column=2, value=n).font = BODY
    return ws


def write_human_review_sheet(wb, review_metrics, reviews_df):
    ws = wb.create_sheet("Human Review")
    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 74
    ws["A1"] = "Human review outcome"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = ("Only decisions recorded by a NAMED PERSON count here. Staged proposals - "
                "an AI assistant's written analysis, or automated keyword triage - are "
                "listed separately and never mixed in.")
    ws["A2"].font = SUB_FONT
    ws["A2"].alignment = Alignment(wrap_text=True)

    h = review_metrics["human"]
    st = review_metrics["staged"]
    rows = [
        ("", "", ""),
        ("HUMAN DECISIONS", "", ""),
        ("Reviewed by a named human", review_metrics["reviewed_by_human"], ""),
        ("Accepted", h["accepted"], "Diagnosis correct as written"),
        ("Edited", h["edited"], "Right direction, detail corrected"),
        ("Rejected", h["rejected"], "Wrong - following it would have misled an engineer"),
        ("HUMAN CORRECTION RATE", h["correction_rate"] if h["correction_rate"] is not None
         else "n/a", "(Edited + Rejected) / cases a human reviewed"),
        ("", "", ""),
        ("STAGED, NOT YET HUMAN", "", ""),
        ("Awaiting human confirmation", review_metrics["awaiting_human"], ""),
        ("  staged Accepted", st["accepted"], ""),
        ("  staged Edited", st["edited"], ""),
        ("  staged Rejected", st["rejected"], ""),
    ]
    for tier, n in sorted(st.get("by_source", {}).items()):
        rows.append((f"  tier: {tier}", n,
                     "AI assistant's written analysis" if tier == "assistant-review"
                     else "automated keyword grading"))
    rows += [
        ("", "", ""),
        ("FIX LIFECYCLE", "", "NetSage only ever sets RECOMMENDED"),
    ]
    for state, n in review_metrics["fix_state"].items():
        rows.append((f"  {state}", n, ""))

    for i, (k, v, note) in enumerate(rows, start=4):
        cell = ws.cell(row=i, column=1, value=k)
        cell.font = LABEL_FONT if k.isupper() else BODY
        c = ws.cell(row=i, column=2, value=v)
        c.font = STAT_FONT if k.isupper() and v not in ("", None) else BODY
        if isinstance(v, float):
            c.number_format = "0%"
        n = ws.cell(row=i, column=3, value=note)
        n.font, n.alignment = BODY, Alignment(wrap_text=True, vertical="top")

    if len(reviews_df):
        start = len(rows) + 6
        ws.cell(row=start, column=1, value="ALL RECORDED DECISIONS").font = LABEL_FONT
        cols = [c for c in ["case_id", "review_status", "reviewer", "review_source",
                            "review_date", "fix_state", "verification_status",
                            "correction_reason"] if c in reviews_df.columns]
        for j, col in enumerate(cols, start=1):
            cell = ws.cell(row=start + 1, column=j, value=col)
            cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        for i, row in enumerate(reviews_df[cols].itertuples(index=False), start=start + 2):
            for j, val in enumerate(row, start=1):
                ws.cell(row=i, column=j, value=str(val)[:600]).font = BODY
        for j, w in enumerate([12, 14, 30, 18, 26, 14, 26, 90], start=1):
            ws.column_dimensions[get_column_letter(j)].width = w
    return ws


def write_case_summary_sheet(wb, cases_df, prov_metrics):
    ws = wb.create_sheet("Case Summary")
    ws["A1"] = "Case summary"
    ws["A1"].font = TITLE_FONT
    ws["A2"] = ("One line per case. Provenance says how far each can be trusted as "
                "evidence: only `verified_packet_tracer` came from a real captured "
                "session.")
    ws["A2"].font = SUB_FONT

    ws.cell(row=4, column=1, value="PROVENANCE BREAKDOWN").font = LABEL_FONT
    for j, h in enumerate(["Tier", "Cases", "What it means"], start=1):
        cell = ws.cell(row=5, column=j, value=h)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    tier_note = {
        "verified_packet_tracer": "Built and broken in a real Packet Tracer session; "
                                  "screenshots of the capture are included",
        "reproducible_lab_scenario": "Authored, but Packet Tracer supports the topology "
                                     "and the fault - a reviewer can rebuild and confirm it",
        "synthetic_evaluation": "Authored and NOT reproducible in Packet Tracer; the lab "
                                "spec says why",
    }
    row = 6
    for tier, n in prov_metrics["counts"].items():
        ws.cell(row=row, column=1, value=tier).font = BODY
        ws.cell(row=row, column=2, value=n).font = BODY
        c = ws.cell(row=row, column=3, value=tier_note.get(tier, ""))
        c.font, c.alignment = BODY, Alignment(wrap_text=True, vertical="top")
        row += 1

    start = row + 2
    cols = ["case_id", "category", "severity", "difficulty", "osi_layer", "concept_tag",
            "provenance", "ai_verdict", "review_status", "review_source",
            "rule_findings_fail"]
    cols = [c for c in cols if c in cases_df.columns]
    for j, col in enumerate(cols, start=1):
        cell = ws.cell(row=start, column=j, value=col)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for i, r in enumerate(cases_df[cols].itertuples(index=False), start=start + 1):
        for j, val in enumerate(r, start=1):
            ws.cell(row=i, column=j, value=val).font = BODY
    for j, w in enumerate([13, 11, 10, 11, 11, 40, 26, 13, 14, 18, 10], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = ws.cell(row=start + 1, column=1)
    return ws


def main() -> int:
    cases, run, ev, reviews, findings = load_sources()
    raw = build_raw(cases, ev, reviews, findings)
    n = len(raw)
    last = n + 1  # last data row on the Raw Data sheet

    wb = Workbook()
    wb.remove(wb.active)

    # ------------------------------------------------------------ Raw Data
    ws_raw = wb.create_sheet("Raw Data")
    write_sheet(ws_raw, raw, [13, 11, 10, 11, 11, 40, 26, 12, 12, 12, 16, 10, 14,
                              14, 18, 15, 26, 14, 26, 70, 70])
    colmap = {c: get_column_letter(i) for i, c in enumerate(raw.columns, start=1)}

    # ----------------------------------------------------------- Dashboard
    ws = wb.create_sheet("Dashboard", 0)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 2
    for col in "BCDEFGHIJKL":
        ws.column_dimensions[col].width = 16

    ws.merge_cells("B2:L2")
    ws["B2"] = "NetSage AI — Troubleshooting Analytics"
    ws["B2"].font = TITLE_FONT
    ws.merge_cells("B3:L3")
    prov = ev["provenance"]
    ws["B3"] = prov["label"]
    ws["B3"].font = WARN_FONT if prov["is_mock"] else SUB_FONT
    ws.merge_cells("B4:L4")
    ws["B4"] = (f"Run {prov['run_timestamp']} · provider {prov['provider']}:"
                f"{prov['model']} · grading: automated concept-key grader "
                f"(approximate — see the Notes sheet)")
    ws["B4"].font = SUB_FONT

    # headline stats (formulas over Raw Data, not frozen values)
    cid, cat, ver, hr, rs, rf = (colmap["case_id"], colmap["category"],
                                 colmap["ai_verdict"], colmap["human_reviewed"],
                                 colmap["review_status"], colmap["rule_findings_fail"])
    stat(ws, "B6", "TOTAL CASES", f"=COUNTA('Raw Data'!{cid}2:{cid}{last})")
    stat(ws, "D6", "ISSUE CATEGORIES",
         f"=SUMPRODUCT((COUNTIF('Raw Data'!{cat}2:{cat}{last},"
         f"'Raw Data'!{cat}2:{cat}{last})>0)/COUNTIF('Raw Data'!{cat}2:{cat}{last},"
         f"'Raw Data'!{cat}2:{cat}{last}))")
    stat(ws, "F6", "AI CORRECT (1st PASS)",
         f"=COUNTIF('Raw Data'!{ver}2:{ver}{last},\"CORRECT\")")
    stat(ws, "H6", "AI FIRST-PASS AGREEMENT",
         f"=IF(COUNTA('Raw Data'!{cid}2:{cid}{last})=0,0,"
         f"COUNTIF('Raw Data'!{ver}2:{ver}{last},\"CORRECT\")/"
         f"COUNTA('Raw Data'!{cid}2:{cid}{last}))",
         "vs the dataset's expected answer — not vs a human")
    ws["H7"].number_format = "0%"
    stat(ws, "J6", "RULE-CHECKER VIOLATIONS",
         f"=SUM('Raw Data'!{rf}2:{rf}{last})")

    stat(ws, "B10", "REVIEWED BY A HUMAN",
         f"=COUNTIF('Raw Data'!{hr}2:{hr}{last},\"Yes\")")
    stat(ws, "D10", "ACCEPTED (human)",
         f"=COUNTIFS('Raw Data'!{hr}2:{hr}{last},\"Yes\","
         f"'Raw Data'!{rs}2:{rs}{last},\"Accepted\")")
    stat(ws, "F10", "EDITED (human)",
         f"=COUNTIFS('Raw Data'!{hr}2:{hr}{last},\"Yes\","
         f"'Raw Data'!{rs}2:{rs}{last},\"Edited\")")
    stat(ws, "H10", "REJECTED (human)",
         f"=COUNTIFS('Raw Data'!{hr}2:{hr}{last},\"Yes\","
         f"'Raw Data'!{rs}2:{rs}{last},\"Rejected\")")
    prov_col = colmap.get("provenance", "G")
    stat(ws, "L6", "VERIFIED REAL CAPTURES",
         f"=COUNTIF('Raw Data'!{prov_col}2:{prov_col}{last},\"verified_packet_tracer\")",
         "backed by a real Packet Tracer session")
    stat(ws, "J10", "HUMAN CORRECTION RATE",
         f"=IF(COUNTIF('Raw Data'!{hr}2:{hr}{last},\"Yes\")=0,\"n/a\","
         f"(COUNTIFS('Raw Data'!{hr}2:{hr}{last},\"Yes\","
         f"'Raw Data'!{rs}2:{rs}{last},\"Edited\")+"
         f"COUNTIFS('Raw Data'!{hr}2:{hr}{last},\"Yes\","
         f"'Raw Data'!{rs}2:{rs}{last},\"Rejected\"))/"
         f"COUNTIF('Raw Data'!{hr}2:{hr}{last},\"Yes\"))",
         "(Edited + Rejected) / human-reviewed")
    ws["J11"].number_format = "0%"

    if ev["human_review"]["reviewed_by_human"] == 0:
        ws.merge_cells("B14:L14")
        ws["B14"] = ("NOTE: no case has been reviewed by a named human yet. The "
                     f"{ev['human_review']['auto_triage_only']['count']} decisions in the "
                     "review log are automated triage proposals and are deliberately "
                     "excluded from the human figures above.")
        ws["B14"].font = WARN_FONT

    # ---- lookup tables that feed the charts
    def table(anchor_row, title, keys, formula):
        ws.cell(row=anchor_row, column=2, value=title).font = LABEL_FONT
        ws.cell(row=anchor_row, column=3, value="Count").font = LABEL_FONT
        for i, k in enumerate(keys):
            r = anchor_row + 1 + i
            ws.cell(row=r, column=2, value=k).font = BODY
            ws.cell(row=r, column=3, value=formula(r)).font = BODY
        return anchor_row + 1, anchor_row + len(keys)

    categories = sorted(raw["category"].unique())
    severities = [s for s in ["Critical", "High", "Medium", "Low"]
                  if s in set(raw["severity"])]
    verdicts = ["CORRECT", "PARTIAL", "INCORRECT", "ABSTAINED", "UNGRADEABLE"]
    statuses = ["Accepted", "Edited", "Rejected"]

    t1 = table(17, "Cases by category", categories,
               lambda r: f"=COUNTIF('Raw Data'!{cat}2:{cat}{last},B{r})")
    t2 = table(17 + len(categories) + 2, "Cases by severity", severities,
               lambda r: f"=COUNTIF('Raw Data'!{colmap['severity']}2:"
                         f"{colmap['severity']}{last},B{r})")
    t3 = table(17 + len(categories) + len(severities) + 4, "AI first-pass verdict", verdicts,
               lambda r: f"=COUNTIF('Raw Data'!{ver}2:{ver}{last},B{r})")
    t4 = table(17 + len(categories) + len(severities) + len(verdicts) + 6,
               "Review outcome (all sources)", statuses,
               lambda r: f"=COUNTIF('Raw Data'!{rs}2:{rs}{last},B{r})")
    tiers = ["verified_packet_tracer", "reproducible_lab_scenario", "synthetic_evaluation"]
    t5 = table(17 + len(categories) + len(severities) + len(verdicts) + len(statuses) + 8,
               "Cases by provenance", tiers,
               lambda r: f"=COUNTIF('Raw Data'!{prov_col}2:{prov_col}{last},B{r})")

    def add_chart(chart, title, span, anchor, y_title="Cases"):
        chart.title = title
        chart.height, chart.width = 7.5, 11
        data = Reference(ws, min_col=3, min_row=span[0] - 1, max_row=span[1])
        cats = Reference(ws, min_col=2, min_row=span[0], max_row=span[1])
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(cats)
        if hasattr(chart, "y_axis"):
            chart.y_axis.title = y_title
        chart.legend = None if isinstance(chart, BarChart) else chart.legend
        ws.add_chart(chart, anchor)

    add_chart(BarChart(), "Cases by issue category", t1, "E17")
    add_chart(BarChart(), "Cases by severity", t2, "E33")
    add_chart(BarChart(), "AI first-pass verdict (vs expected answer)", t3, "J17")
    pie = PieChart()
    add_chart(pie, "Review outcome (incl. staged proposals)", t4, "J33")
    prov_chart = BarChart()
    add_chart(prov_chart, "Cases by provenance tier", t5, "E49")

    # ------------------------------------------- Evaluation / Human Review /
    #                                              Case Summary
    write_evaluation_sheet(wb, ev)
    write_human_review_sheet(wb, analytics_service.review_metrics(), reviews)
    write_case_summary_sheet(wb, raw, analytics_service.provenance_metrics())

    # -------------------------------------------------------- Rule Checker
    ws_rc = wb.create_sheet("Rule Checker")
    fdf = pd.DataFrame(findings)
    if len(fdf):
        pivot = (fdf.groupby(["check", "status"]).size().unstack(fill_value=0)
                 .reset_index())
        write_sheet(ws_rc, pivot, [22, 10, 10, 12])
        start = len(pivot) + 4
        ws_rc.cell(row=start, column=1, value="All findings").font = LABEL_FONT
        detail = fdf[["related_case_id", "check", "status", "severity",
                      "message", "evidence"]]
        for c, col in enumerate(detail.columns, start=1):
            cell = ws_rc.cell(row=start + 1, column=c, value=col)
            cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        for r, row in enumerate(detail.itertuples(index=False), start=start + 2):
            for c, val in enumerate(row, start=1):
                ws_rc.cell(row=r, column=c, value=val).font = BODY
        for i, w in enumerate([12, 20, 10, 10, 80, 70], start=1):
            ws_rc.column_dimensions[get_column_letter(i)].width = w

    # --------------------------------------------------------------- Notes
    ws_n = wb.create_sheet("Notes")
    ws_n.column_dimensions["A"].width = 30
    ws_n.column_dimensions["B"].width = 110
    notes = [
        ("PROVENANCE OF THE DIAGNOSES", prov["label"]),
        ("", prov.get("grading_method", "")),
        ("DATA PROVENANCE", _provenance_sentence()),
        ("", "No .pkt file exists in this project and none can be generated - Packet "
             "Tracer's save format can only be written by the application itself. "
             "See docs/PACKET_TRACER.md."),
        ("", ""),
        ("TERMINOLOGY", ""),
        ("AI First-Pass Agreement", "How often the AI's root cause matched the case's "
                                    "known-correct expected_fault, judged by an automated "
                                    "concept-key grader. Agreement with the ANSWER KEY, "
                                    "not with a human, and not clinical accuracy."),
        ("Human Review Outcome", "Accepted / Edited / Rejected recorded by a NAMED person. "
                                 "Staged proposals - an AI assistant's written analysis "
                                 "(assistant-review) or automated keyword triage - are "
                                 "stored separately and excluded from every human figure."),
        ("Human Correction Rate", "(Edited + Rejected) / cases a human reviewed."),
        ("", ""),
        ("WHAT THESE NUMBERS DO NOT MEAN", ""),
        ("Not a fix success rate", "NetSage recommends fixes. It never applies "
                                   "configuration to any device. A 'recommended' fix, an "
                                   "'executed' fix and a 'verified' fix are tracked "
                                   "separately in human_review/review_log.csv."),
        ("Rule checker coverage", "The deterministic checks cover six fault families only. "
                                  "Zero findings is not a clean bill of health — it is "
                                  "recorded as SKIPPED where the evidence was absent."),
        ("Grader is approximate", "The concept-key grader can mark a correct but "
                                  "differently-worded diagnosis as PARTIAL. That is exactly "
                                  "why the human review step exists."),
        ("", ""),
        ("SHEETS", "Dashboard (headline metrics + 5 charts) · Raw Data (one row per "
                   "case, every formula reads this) · Evaluation · Human Review · Case "
                   "Summary · Rule Checker · Notes"),
        ("", ""),
        ("REBUILD", "python3 scripts/rebuild_all.py"),
    ]
    ws_n["A1"] = "NetSage AI — dashboard notes"
    ws_n["A1"].font = TITLE_FONT
    for i, (k, v) in enumerate(notes, start=3):
        ws_n.cell(row=i, column=1, value=k).font = LABEL_FONT
        c = ws_n.cell(row=i, column=2, value=v)
        c.font = BODY
        c.alignment = Alignment(wrap_text=True, vertical="top")

    config.DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    wb.save(config.DASHBOARD_XLSX)
    print(f"Wrote {config.DASHBOARD_XLSX}")
    print(f"  {n} cases | AI first-pass agreement "
          f"{ev['rates']['first_pass_agreement']:.0%} | "
          f"human-reviewed {ev['human_review']['reviewed_by_human']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
