"""
Generate Review 3 & Review 4 TQM Excel Deliverables for Online Quiz System (QuizSphere Pro):
1. docs/Stakeholder_Analysis.xlsx  (Sheet 1: 38 Stakeholder Rows w/ VOC-SRS-HOW + P×I Chart; Sheet 2: Consolidated FMEA Risk Analysis)
2. docs/FMEA_Risk_Analysis.xlsx    (Standalone Consolidated Module-Mapped FMEA w/ RPN formulas, Module Summary, Chart & Rubric)
3. docs/House_of_Quality_HOQ.xlsx  (Single-Sheet QFD Matrix: 36 Customer Requests × 20 HOWs, Roof, SUMPRODUCT, Ranks & Chart)
"""

import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference


# Common corporate TQM palette
NAVY_DARK = "0F172A"
NAVY_MED = "1E3A8A"
BLUE_ACCENT = "2563EB"
SLATE_HEADER = "1E293B"
ZEBRA_LIGHT = "F8FAFC"
WHITE = "FFFFFF"
BORDER_COLOR = "CBD5E1"

GREEN_BG = "DCFCE7"
GREEN_FG = "166534"
AMBER_BG = "FEF3C7"
AMBER_FG = "92400E"
RED_BG = "FEE2E2"
RED_FG = "991B1B"
BLUE_BG = "DBEAFE"
BLUE_FG = "1E40AF"
PURPLE_BG = "EDE9FE"
PURPLE_FG = "5B21B6"

THIN_SIDE = Side(style="thin", color=BORDER_COLOR)
MED_NAVY = Side(style="medium", color=NAVY_MED)
GRID_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
HEADER_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=MED_NAVY, bottom=MED_NAVY)


def style_banner(ws, max_col, title, subtitle):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_col)
    c1 = ws.cell(row=1, column=1, value=title)
    c1.font = Font(name="Calibri", size=14, bold=True, color=WHITE)
    c1.fill = PatternFill("solid", fgColor=NAVY_DARK)
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max_col)
    c2 = ws.cell(row=2, column=1, value=subtitle)
    c2.font = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
    c2.fill = PatternFill("solid", fgColor=SLATE_HEADER)
    c2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 8


def style_header_row(ws, row_idx, headers, bg=NAVY_MED):
    ws.row_dimensions[row_idx].height = 30
    for idx, text in enumerate(headers, 1):
        cell = ws.cell(row=row_idx, column=idx, value=text)
        cell.font = Font(name="Calibri", size=10, bold=True, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=bg)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = HEADER_BORDER


def populate_fmea_sheet(ws):
    """Populate a complete single-sheet FMEA matrix + Module Summary + Chart + RPN Scales onto `ws`."""
    ws.views.sheetView[0].showGridLines = True

    style_banner(
        ws, 20,
        "QuizSphere Pro — Module-Mapped Failure Mode & Effects Analysis (FMEA)",
        "RPN = Severity (S) × Occurrence (O) × Detection (D) | Threshold: RPN ≥ 100 | Target Post-Mitigation RPN < 50 | Avg Drop: 171.1 -> 19.4 (-88.6%)"
    )

    headers = [
        "FMEA ID", "Module", "Sub-Process", "Potential Failure Mode",
        "Potential Effect of Failure", "Potential Root Cause", "Pre-Mitigation Controls",
        "S", "O", "D", "Initial\nRPN", "Initial\nRisk",
        "Mitigation / Poka-Yoke Action Implemented",
        "Rev\nS", "Rev\nO", "Rev\nD", "Revised\nRPN", "Revised\nRisk",
        "RPN\nRed. %", "Status"
    ]
    style_header_row(ws, 4, headers)
    ws.freeze_panes = "A5"

    fmea_rows = [
        ("FM-01", "M1: Identity & Auth", "Role Login & ID Assignment",
         "Unauthorized cross-role access or missing member ID",
         "Student opens Studio/Admin or lacks traceable student/teacher ID",
         "Client tab UI lacks strict role gate & deterministic ID generator",
         "Basic login check without ID prefix", 8, 4, 5,
         "RBAC tab isolation + auto STU/TCH/ADM-XXXX ID assignment on login/register", 6, 1, 2, "Verified"),
        ("FM-02", "M1: Identity & Auth", "Credential Validation",
         "Blank registration inputs or case mismatches cause session error",
         "New account saved with empty fields or failed login hang",
         "Untrimmed user input & missing pre-submit guard",
         "Generic exception toast", 7, 5, 4,
         "Poka-Yoke trim/blank validator, role selector guard & safe error alert", 5, 1, 2, "Verified"),
        ("FM-03", "M2: Examiner Studio & AI", "Manual Quiz Authoring",
         "Blank prompt, <4 choices, or missing correct answer key",
         "Un-gradable MCQ published to candidates during test",
         "Faculty oversight during rapid manual question entry",
         "Manual visual proofreading only", 7, 5, 5,
         "Poka-Yoke dialog blocks publish until prompt, 4 options & key radio set", 7, 1, 3, "Verified"),
        ("FM-04", "M2: Examiner Studio & AI", "AI Syllabus Synthesis",
         "Network outage or API timeout breaks AI question generation",
         "Teacher blocked from generating quiz in classroom",
         "External LLM dependency without offline fallback",
         "Failure alert with empty canvas", 6, 5, 4,
         "Built-in deterministic offline topic synthesizer + strict MCQ JSON schema check", 5, 2, 2, "Verified"),
        ("FM-05", "M3: Timed Quiz Scheduling", "Live Window Enforcement",
         "Candidate enters scheduled quiz early or submits after closing time",
         "Premature question leak or invalid late submission accepted",
         "Static availability card without timestamp enforcement",
         "Verbal teacher time notice only", 8, 5, 5,
         "Optional liveFrom/liveUntil badges (Upcoming/Live/Ended) + timer capped at liveUntil", 6, 1, 2, "Verified"),
        ("FM-06", "M4: Student Arena & QR", "Code & QR Quiz Joining",
         "Join code casing/space typo or unreadable QR link",
         "Student unable to enter exam on time",
         "Case-sensitive raw string compare & manual URL typing",
         "Generic 'Invalid Code' toast", 6, 6, 4,
         "Auto uppercase/trim + Web/Desktop Scan QR modal (Camera, QR Image & Link router)", 4, 2, 2, "Verified"),
        ("FM-07", "M4: Student Arena & QR", "Mobile Web View & Focus Mode",
         "Clipped action buttons or horizontal overflow on 360px mobile Chrome",
         "Candidate mis-taps controls or cannot reach Delete/Submit easily",
         "Desktop fixed widths & non-scrolling modal containers",
         "Pinch-zoom / horizontal scroll workaround", 7, 6, 4,
         "Mobile CSS breakpoints (360/390px), bottom-sheet modals & working Focus Mode", 5, 1, 2, "Verified"),
        ("FM-08", "M5: Anti-Cheat Proctoring", "Focus & Visibility Tracking",
         "Student switches tabs or windows to look up answers",
         "Compromised exam integrity and inflated dishonest scores",
         "Unmonitored browser visibility / OS window focus state",
         "Honor system only", 8, 6, 7,
         "visibilitychange + OS FocusOut hooks log real-time violations to attempt & teacher audit", 6, 2, 4, "Verified"),
        ("FM-09", "M6: Auto-Grading & Scorecard", "Submission & Scoring Lock",
         "Confirm & Submit freezes or submits duplicate attempts (>2s latency)",
         "UI stuck open on Confirm modal; duplicate attempt rows created",
         "Slow nested loops + missing modal close / submit-in-flight lock",
         "Synchronous unguarded click handler", 6, 4, 4,
         "O(1) key dictionary (~25ms), instant modal close & idempotent submission lock", 5, 1, 2, "Verified"),
        ("FM-10", "M6: Auto-Grading & Scorecard", "Network Drop Recovery",
         "Wi-Fi disconnect or accidental refresh wipes exam progress",
         "Total loss of student answers and forced retake",
         "Volatile RAM-only answer state during exam",
         "In-memory object only", 9, 5, 6,
         "Incremental localStorage / SQLite answer autosave & instant recovery on reopen", 6, 2, 3, "Verified"),
        ("FM-11", "M7: Classroom Groups & Chat", "Group Codes & In-Chat Quizzes",
         "Wrong student enters class group or misses in-chat quiz notification",
         "Fragmented communication & unauthorized channel access",
         "Manual external chat links with no group QR or pinned notice",
         "Unstructured messaging link", 7, 4, 5,
         "Unique GRP-XXXX invite codes, Group QR, pinned notices, polls & 1-click Start Quiz", 5, 1, 3, "Verified"),
        ("FM-12", "M8: Firebase Cloud Sync", "Bidirectional Cloud Persistence",
         "Stale cache overwrites live Firebase records or script syntax breaks render",
         "Quiz/attempt mismatch between Web & Desktop or Group chat crash",
         "Unmerged array replacement & manual cloud settings altered by non-admins",
         "Manual JSON export/import", 8, 5, 5,
         "ID/timestamp bidirectional RTDB merge sync across 5 nodes + Admin-only Cloud Settings", 6, 2, 2, "Verified"),
        ("FM-13", "M9: Admin & DB Persistence", "SQLite Atomicity & Snapshots",
         "Concurrent SQLite writes lock or corrupt database file",
         "Partial attempt write or total loss of quiz banks/history",
         "Unhandled write contention without atomic transactions or snapshots",
         "Single DB file without scheduled snapshots", 10, 3, 5,
         "ACID atomic DB commits + automated timestamped snapshot engine in backups/", 10, 1, 3, "Verified"),
        ("FM-14", "M9: Admin & DB Persistence", "Gradebook & Audit Exports",
         "Exported CSV omits question breakdown or corrupts UTF-8 characters",
         "Faculty lacks granular Weak-Question insight; Excel garbles headers",
         "Minimal CSV serializer without attempted/wrong breakdown or escaping",
         "Manual copy-paste from screen", 6, 4, 4,
         "RFC-4180 escaped CSVs (Marks, Attempted, Wrong/Skipped) + Question Breakdown modal", 4, 1, 2, "Verified"),
    ]

    def risk_style(rpn):
        if rpn >= 200:
            return RED_BG, RED_FG
        if rpn >= 100:
            return AMBER_BG, AMBER_FG
        if rpn >= 50:
            return BLUE_BG, BLUE_FG
        return GREEN_BG, GREEN_FG

    for idx, row_d in enumerate(fmea_rows, start=5):
        fid, mod, subp, fm, eff, rc, ctrl, s, o, d, mit, rs, ro, rd, status = row_d
        init_rpn_val = s * o * d
        rev_rpn_val = rs * ro * rd
        row_bg = WHITE if idx % 2 == 1 else ZEBRA_LIGHT
        ws.row_dimensions[idx].height = 42

        vals = [
            fid, mod, subp, fm, eff, rc, ctrl,
            s, o, d,
            f"=H{idx}*I{idx}*J{idx}",
            f'=IF(K{idx}>=200,"Critical",IF(K{idx}>=100,"High",IF(K{idx}>=50,"Medium","Low")))',
            mit, rs, ro, rd,
            f"=N{idx}*O{idx}*P{idx}",
            f'=IF(Q{idx}>=200,"Critical",IF(Q{idx}>=100,"High",IF(Q{idx}>=50,"Medium","Low")))',
            f"=ROUND((K{idx}-Q{idx})/K{idx}*100,1)",
            status
        ]
        for col_i, val in enumerate(vals, 1):
            c = ws.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=9.5, color=NAVY_DARK, bold=(col_i in (1, 11, 17, 19)))
            if col_i in (1, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20):
                c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            else:
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

            if col_i in (11, 12):
                bg, fg = risk_style(init_rpn_val)
                c.fill = PatternFill("solid", fgColor=bg)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=fg)
            elif col_i in (17, 18):
                bg, fg = risk_style(rev_rpn_val)
                c.fill = PatternFill("solid", fgColor=bg)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=fg)
            elif col_i == 19:
                c.number_format = '0.0"%"'
                c.fill = PatternFill("solid", fgColor=GREEN_BG)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=GREEN_FG)
            elif col_i == 20:
                c.fill = PatternFill("solid", fgColor=BLUE_BG)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=BLUE_FG)

    ws.row_dimensions[19].height = 24
    avg_cells = {
        1: "AVERAGE", 2: '=COUNTA(A5:A18)&" Modes Mapped"',
        8: "=ROUND(AVERAGE(H5:H18),1)", 9: "=ROUND(AVERAGE(I5:I18),1)", 10: "=ROUND(AVERAGE(J5:J18),1)",
        11: "=ROUND(AVERAGE(K5:K18),1)",
        14: "=ROUND(AVERAGE(N5:N18),1)", 15: "=ROUND(AVERAGE(O5:O18),1)", 16: "=ROUND(AVERAGE(P5:P18),1)",
        17: "=ROUND(AVERAGE(Q5:Q18),1)",
        19: "=ROUND((K19-Q19)/K19*100,1)"
    }
    for col_i in range(1, 21):
        c = ws.cell(row=19, column=col_i, value=avg_cells.get(col_i, ""))
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i >= 8 else "left", vertical="center")
        if col_i == 19:
            c.number_format = '0.0"%"'

    ws.row_dimensions[20].height = 24
    max_cells = {
        1: "PEAK / SUM", 2: "Cumulative & Worst-Case Check",
        11: "=SUM(K5:K18)", 12: '="Max: "&MAX(K5:K18)',
        17: "=SUM(Q5:Q18)", 18: '="Max: "&MAX(Q5:Q18)',
        19: "=ROUND((K20-Q20)/K20*100,1)"
    }
    for col_i in range(1, 21):
        c = ws.cell(row=20, column=col_i, value=max_cells.get(col_i, ""))
        c.fill = PatternFill("solid", fgColor="CBD5E1")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i >= 8 else "left", vertical="center")
        if col_i == 19:
            c.number_format = '0.0"%"'

    # --- Same-Sheet Module Risk Summary (Rows 22..33) + BarChart (J22) ---
    ws.row_dimensions[21].height = 12
    ws.merge_cells("A22:H22")
    sec_m = ws.cell(row=22, column=1, value="MODULE-LEVEL RPN SUMMARY (SAME-SHEET COUNTIF / SUMIF / AVERAGEIF)")
    sec_m.font = Font(name="Calibri", size=11, bold=True, color=NAVY_MED)
    ws.row_dimensions[22].height = 24

    sum_headers = [
        "Module", "Mapped\nFailures", "Total Initial\nRPN", "Avg Initial\nRPN",
        "Total Revised\nRPN", "Avg Revised\nRPN", "RPN\nReduction %", "Threshold\n(<50 RPN)"
    ]
    ws.row_dimensions[23].height = 28
    for idx_h, h_txt in enumerate(sum_headers, 1):
        ch = ws.cell(row=23, column=idx_h, value=h_txt)
        ch.font = Font(name="Calibri", size=9.5, bold=True, color=WHITE)
        ch.fill = PatternFill("solid", fgColor=NAVY_MED)
        ch.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ch.border = HEADER_BORDER

    modules = [
        "M1: Identity & Auth",
        "M2: Examiner Studio & AI",
        "M3: Timed Quiz Scheduling",
        "M4: Student Arena & QR",
        "M5: Anti-Cheat Proctoring",
        "M6: Auto-Grading & Scorecard",
        "M7: Classroom Groups & Chat",
        "M8: Firebase Cloud Sync",
        "M9: Admin & DB Persistence",
    ]
    for offset, mod_name in enumerate(modules):
        r = 24 + offset
        ws.row_dimensions[r].height = 22
        row_bg = WHITE if r % 2 == 0 else ZEBRA_LIGHT
        row_vals = [
            mod_name,
            f"=COUNTIF($B$5:$B$18,A{r})",
            f"=SUMIF($B$5:$B$18,A{r},$K$5:$K$18)",
            f"=ROUND(AVERAGEIF($B$5:$B$18,A{r},$K$5:$K$18),1)",
            f"=SUMIF($B$5:$B$18,A{r},$Q$5:$Q$18)",
            f"=ROUND(AVERAGEIF($B$5:$B$18,A{r},$Q$5:$Q$18),1)",
            f"=ROUND((D{r}-F{r})/D{r}*100,1)",
            f'=IF(F{r}<50,"PASS (<50)","REVIEW")',
        ]
        for col_i, val in enumerate(row_vals, 1):
            c = ws.cell(row=r, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=9.5, color=NAVY_DARK, bold=(col_i in (1, 7, 8)))
            c.alignment = Alignment(horizontal="left" if col_i == 1 else "center", vertical="center")
            if col_i == 7:
                c.number_format = '0.0"%"'
                c.fill = PatternFill("solid", fgColor=GREEN_BG)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=GREEN_FG)
            elif col_i == 8:
                c.fill = PatternFill("solid", fgColor=BLUE_BG)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=BLUE_FG)

    ws.row_dimensions[33].height = 24
    tot_vals = [
        "ALL MODULES TOTAL / AVG",
        "=SUM(B24:B32)", "=SUM(C24:C32)", "=ROUND(C33/B33,1)",
        "=SUM(E24:E32)", "=ROUND(E33/B33,1)", "=ROUND((C33-E33)/C33*100,1)",
        '=IF(MAX(F24:F32)<50,"ALL PASS","REVIEW")'
    ]
    for col_i, val in enumerate(tot_vals, 1):
        c = ws.cell(row=33, column=col_i, value=val)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="left" if col_i == 1 else "center", vertical="center")
        if col_i == 7:
            c.number_format = '0.0"%"'

    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Avg Initial RPN vs. Revised RPN by Project Module"
    chart.y_axis.title = "Risk Priority Number (RPN)"
    chart.x_axis.title = "Module"
    d_init = Reference(ws, min_col=4, min_row=23, max_row=32)
    d_rev = Reference(ws, min_col=6, min_row=23, max_row=32)
    cats = Reference(ws, min_col=1, min_row=24, max_row=32)
    chart.add_data(d_init, titles_from_data=True)
    chart.add_data(d_rev, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 20
    chart.height = 10
    ws.add_chart(chart, "J22")

    # --- Same-Sheet RPN Rating Scales (Rows 35..40) ---
    ws.row_dimensions[34].height = 10
    ws.merge_cells("A35:D35")
    sec_r = ws.cell(row=35, column=1, value="FMEA 1–10 SCORING RUBRIC (SEVERITY, OCCURRENCE & DETECTION)")
    sec_r.font = Font(name="Calibri", size=10.5, bold=True, color=NAVY_MED)
    ws.row_dimensions[35].height = 22

    ws.row_dimensions[36].height = 24
    for idx_h, h_txt in enumerate(["Score Range", "Severity (S)", "Occurrence (O)", "Detection (D)"], 1):
        ch = ws.cell(row=36, column=idx_h, value=h_txt)
        ch.font = Font(name="Calibri", size=9.5, bold=True, color=WHITE)
        ch.fill = PatternFill("solid", fgColor=NAVY_MED)
        ch.alignment = Alignment(horizontal="center", vertical="center")
        ch.border = HEADER_BORDER

    rubric = [
        ("9 – 10 (Extreme)", "Total data loss, exam failure, or undetected fraud", "Very high / daily failure (>1 in 5 runs)", "No automated check; invisible until complaint"),
        ("7 – 8 (High)", "Severe disruption blocking candidate/faculty task", "Frequent (1 in 20 runs)", "Low probability of detection before impact"),
        ("4 – 6 (Moderate)", "Noticeable delay or partial workaround required", "Occasional (1 in 100 runs)", "Moderate warning toast after minor impact"),
        ("1 – 3 (Low / Controlled)", "Minor cosmetic glitch; zero data or score impact", "Rare / prevented by Poka-Yoke (<1 in 1000)", "Automated validator/proctor blocks before harm"),
    ]
    for offset, row_r in enumerate(rubric):
        r = 37 + offset
        ws.row_dimensions[r].height = 26
        for col_i, val in enumerate(row_r, 1):
            c = ws.cell(row=r, column=col_i, value=val)
            c.border = GRID_BORDER
            c.font = Font(name="Calibri", size=9.5, bold=(col_i == 1), color=NAVY_DARK)
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

    widths = [14, 24, 22, 30, 30, 28, 22, 6, 6, 6, 9, 11, 36, 6, 6, 6, 9, 11, 10, 10]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def build_stakeholder_workbook(out_path):
    """
    Build consolidated Stakeholder & FMEA Workbook (`docs/Stakeholder_Analysis.xlsx`):
    - Sheet 1: 'Stakeholder VOC-SRS-HOW' (38 rows mapping Stakeholders -> VOC -> Modules -> HOW-01..20 -> SRS -> DB -> Poka-Yoke -> KPI -> P×I Quadrant -> FMEA + Summary Chart)
    - Sheet 2: 'FMEA Risk Analysis' (Full Module-Process FMEA + Module Risk Summary + RPN Chart + Rubric)
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Stakeholder VOC-SRS-HOW"
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "F5"

    style_banner(
        ws, 16,
        "QuizSphere Pro — Master Stakeholder Register, VOC-SRS-HOW Traceability & Power-Interest Analysis",
        "38 Stakeholder Flows (≥36) mapped across Modules M01–M09 & all 20 Engineering HOWs | Power-Interest Summary on 1 Sheet | FMEA included in Tab 2"
    )

    headers = [
        "No.", "Stakeholder / Actor", "Voice of Customer (VOC) – Requirements",
        "Business Processes / Activities", "Final Module Allocation",
        "Technical Mechanism (HOW)", "Submodules / Functionalities",
        "Software User Role", "SRS / Functional Requirements",
        "Key Database Entities", "Controls / Poka-Yoke", "TQM KPI",
        "Power\n(1-5)", "Interest\n(1-5)", "Quadrant", "Linked\nFMEA"
    ]
    style_header_row(ws, 4, headers)
    grey_hdr = PatternFill("solid", fgColor="BFBFBF")
    for col_i in range(1, 17):
        ws.cell(row=4, column=col_i).fill = grey_hdr
        ws.cell(row=4, column=col_i).font = Font(name="Calibri", size=9.5, bold=True, color="000000")

    rows_38 = [
        (1, "Student / Candidate", "Never lose answers if Wi-Fi drops or browser refreshes mid-exam", "Incremental answer saving & session recovery", "M03 – Auto-Grading & Ledger", "HOW-07: Incremental Autosave Cache", "LocalStorage & SQLite real-time answer cache on selection", "Student", "NFR-01: Persist in-progress quiz state automatically across refreshes", "Attempt, Attempt_Answer", "Auto-flush cache on every option click & reopen recovery", "Unrecorded submission count (Target: 0)", 3, 5, "FM-10"),
        (2, "Student / Candidate", "Click Confirm & Submit without UI hanging or duplicate entries", "Atomic submission & instant scorecard release", "M03 – Auto-Grading & Ledger", "HOW-08: O(1) Auto-Grading & Submit Lock", "Confirm modal close guard, submit-in-flight lock, O(1) scorer", "Student", "NFR-02: Complete grading in <250ms and release UI modal cleanly", "Attempt, Grade", "Prevent double-click posts; lock answers post-submit", "Grading turnaround (~15–35ms observed)", 3, 5, "FM-09"),
        (3, "Student / Candidate", "Receive instant marks, pass/fail status, and Q&A explanations", "Scorecard viewing & self-review of answers", "M03 – Auto-Grading & Ledger", "HOW-14: Attempt Ledger & Q&A Breakdown", "Score %, Marks Scored, Skipped count, Answer Review pane", "Student", "FR-05: Render graded breakdown & question explanations on submit", "Attempt, Quiz, Grade", "Reconcile Total Questions = Correct + Wrong + Skipped", "Ledger accuracy (7/7 verified tests)", 3, 5, "FM-09"),
        (4, "Student / Candidate", "Join quizzes rapidly via short 6-character teacher Join Code", "Join Code entry & pre-flight validation", "M02 – Join Code & Scan QR", "HOW-04: Normalized 6-Char Join Code Engine", "Uppercase normalization, whitespace trim, code lookup API", "Student", "FR-02: Resolve normalized 6-character quiz Join Codes rapidly", "Quiz, Classroom_Group", "Auto-uppercase & trim; instant friendly error on unknown code", "Code lookup latency (<25ms observed)", 3, 5, "FM-06"),
        (5, "Mobile Student", "Scan Quiz or Group QR codes on mobile camera or uploaded PNG", "QR scanning & deep-link routing", "M02 – Join Code & Scan QR", "HOW-05: QR Generator & Scan QR Router", "Camera jsQR/BarcodeDetector, QR PNG decode, ?code/?group handler", "Student", "FR-02B: Decode Quiz and Group QR codes across Web & Desktop", "Quiz, Classroom_Group", "Validate QR URI schema before routing to Arena or Group", "QR scan join turnaround (<5s target)", 3, 5, "FM-06"),
        (6, "Student / Candidate", "Find assigned quizzes cleanly by searching quiz title", "Quiz catalog search & filtering", "M01 – Quiz Discovery & Arena", "HOW-03: Real-Time Quiz Search Filter", "'Search quiz...' input, category tags, card filtering", "Student", "FR-01: Search published quizzes by title cleanly", "Quiz, Quiz_Version", "Hide draft/archived items; debounce live search filter", "Search response speed (<100ms)", 3, 5, "FM-06"),
        (7, "Mobile Chrome Student", "Take timed exams cleanly on 360px/390px smartphones with zero clipping", "Responsive mobile test-taking UI", "M01 – Quiz Discovery & Arena", "HOW-10: Mobile PWA CSS & Focus Mode UI", "360px/390px CSS breakpoints, 2-row navbar, bottom-sheet modals", "Student", "NFR-03: Render responsive UI across mobile phones without overflow", "Quiz, Attempt", "Prevent horizontal scroll overflow & clipped action buttons", "Mobile viewport overflow (0px verified)", 3, 5, "FM-07"),
        (8, "Focus-Mode Learner", "Hide non-essential UI chrome during exams for deep concentration", "Distraction-free Focus Mode toggling", "M01 – Quiz Discovery & Arena", "HOW-10: Mobile PWA CSS & Focus Mode UI", "body.minimalist-mode arena layout toggle across CSS views", "Student", "FR-03B: Toggle distraction-free Focus Mode during active attempts", "Attempt, UI_State", "Preserve timer & palette visibility inside Focus Mode", "Focus Mode task completion smoothness", 2, 4, "FM-07"),
        (9, "Student / Candidate", "Know clearly if a quiz is Upcoming, Live Now, or Ended before start", "Exam schedule visibility & timer cap check", "M06 – Timed Quiz Scheduler", "HOW-06: Optional Timed Scheduler + Cap", "Live window badges, timer capped at min(duration, liveUntil-now)", "Student", "FR-08: Display live schedule badge & prevent out-of-window starts", "Quiz, Attempt", "Block early/late Start clicks; auto-submit at closing timestamp", "Out-of-window entry rate (Target: 0)", 3, 5, "FM-05"),
        (10, "Group Member (Student)", "Join class groups via invite code, vote in polls & launch group quizzes", "Group onboarding, chat, polls & quiz launch", "M04 – Classroom Groups & Chat", "HOW-13: Classroom Groups Chat & Polls", "GRP-XXXX join, pinned notices, live polls, 1-click Start Quiz", "Student", "FR-06: Join classroom groups via code/QR and participate in chat/polls", "Classroom_Group, Group_Message", "Require valid GRP-XXXX code; verify membership before post", "Group chat & poll sync responsiveness", 3, 4, "FM-11"),
        (11, "Student / Candidate", "Download printable scorecards/certificates & inspect attempt history", "Scorecard printing & leaderboard checking", "M07 – Gradebook & Exports", "HOW-18: RFC-4180 CSV & Print Scorecard", "Leaderboard & History modal, printable scorecard view, PNG export", "Student", "FR-05B: View historical attempts and export personal scorecards", "Attempt, Grade", "Lock score values post-submit so certificates stay immutable", "Scorecard export availability", 2, 4, "FM-14"),
        (12, "First-Time Student", "Register smoothly with unique Student ID and clear validation errors", "Self-registration & role authentication", "M01 – Identity & Auth", "HOW-02: STU/TCH/ADM Unique IDs", "Auto STU-XXXX ID badge, signup role selection, form feedback", "Student", "FR-00: Register/login with unique role-prefixed STU IDs", "User, Role", "Trim whitespace, validate non-empty fields, assign unique STU ID", "Duplicate ID count (Target: 0)", 2, 4, "FM-02"),
        (13, "Faculty / Teacher", "Author clean 4-option MCQs without accidentally saving broken tests", "Manual quiz authoring & validation", "M05 – Examiner Studio & AI", "HOW-11: Examiner Studio & Poka-Yoke", "Multi-question Create/Edit/Delete studio with form guardrails", "Faculty / Teacher", "FR-07: Create, edit, and validate MCQs before publication", "Quiz, Quiz_Version", "Disable save/publish until prompt, 4 choices & answer key valid", "Malformed quiz publish rate (Target: 0)", 5, 5, "FM-03"),
        (14, "Faculty / Teacher", "Synthesize syllabus questions rapidly even without internet access", "AI quiz generation & offline fallback", "M05 – Examiner Studio & AI", "HOW-12: AI Generator & Offline Fallback", "Topic, difficulty & count (3/5/8) generator w/ local fallback bank", "Faculty / Teacher", "FR-07B: Synthesize structured MCQs with resilient offline fallback", "Quiz, Quiz_Version", "Validate generated MCQ JSON structure before loading into Studio", "AI synthesis completion rate", 5, 4, "FM-04"),
        (15, "Faculty / Teacher", "Optionally configure exact Go-Live & End-At exam windows per quiz", "Exam window scheduling & editing", "M06 – Timed Quiz Scheduler", "HOW-06: Optional Timed Scheduler + Cap", "Optional liveFrom / liveUntil datetime controls in Studio & Groups", "Faculty / Teacher", "FR-08B: Configure optional quiz start/end timestamps cleanly", "Quiz, Audit_Log", "Validate liveFrom < liveUntil; default blank = always live", "Schedule validation compliance", 5, 5, "FM-05"),
        (16, "Faculty / Teacher", "Generate scannable Quiz QRs with optional pre-filled student links", "QR code creation & PNG sharing", "M02 – Join Code & Scan QR", "HOW-05: QR Generator & Scan QR Router", "Per-quiz QR modal/dialog (?code=QZ&student=Name) + PNG download", "Faculty / Teacher", "FR-09: Generate scannable QR codes & URLs for student distribution", "Quiz", "URL-encode student tag safely; enforce uppercase Join Code", "Quiz QR generation speed", 4, 4, "FM-06"),
        (17, "Faculty / Teacher", "Publish quick quizzes inside classroom group chat for 1-click entry", "Group announcement, poll & quiz dispatch", "M04 – Classroom Groups & Chat", "HOW-13: Classroom Groups Chat & Polls", "In-chat Quick-Create Quiz card, Group QR & pinned notice controls", "Faculty / Teacher", "FR-09B: Create & broadcast quizzes directly inside class groups", "Classroom_Group, Group_Message", "Restrict quiz-publish actions in chat to Faculty/Admin roles", "Class participation latency", 5, 4, "FM-11"),
        (18, "Faculty / Teacher", "Inspect Marks Scored, Attempted, Wrong & Skipped per candidate", "Gradebook grading review & appeal check", "M07 – Gradebook & Exports", "HOW-14: Attempt Ledger & Q&A Breakdown", "Class Gradebook table + Question-by-Question Breakdown modal", "Faculty / Teacher", "FR-10: Display attempt breakdowns per student and per question", "Attempt, Quiz, Audit_Log", "Compute breakdowns directly from serialized answers_json ledger", "Gradebook reconciliation match", 5, 5, "FM-14"),
        (19, "Faculty / Teacher", "Export class gradebooks and printable question papers to CSV/PDF", "Gradebook & exam paper exporting", "M07 – Gradebook & Exports", "HOW-18: RFC-4180 CSV & Print Scorecard", "Download Gradebook CSV + Printable Question Paper button", "Faculty / Teacher", "FR-10B: Export UTF-8 RFC-4180 class gradebooks cleanly", "Attempt, Quiz", "Escape commas/quotes cleanly so Excel never breaks columns", "CSV export formatting error rate", 4, 4, "FM-14"),
        (20, "Faculty / Teacher", "Use clean Examiner Studio free of Admin/Cloud or JSON backup clutter", "Streamlined teacher studio workflow", "M01 – Identity & Auth", "HOW-16: Admin-Only Cloud Sync Governance", "Hide Cloud Sync Settings & JSON/Backup buttons in Teacher view", "Faculty / Teacher", "FR-16B: Keep Teacher workspace focused without Admin cloud clutter", "User, Role", "Enforce role-based DOM/Tkinter menu hiding on login", "Teacher UI clutter defect count (0)", 4, 4, "FM-01"),
        (21, "Subject Matter Expert", "Update quiz durations, questions, and sync Desktop <-> Web instantly", "Cross-platform quiz revision & sync", "M09 – Cloud Sync & Governance", "HOW-15: Offline-First Firebase RTDB", "Bidirectional /quizzes merge sync between Desktop & Web PWA", "Faculty / SME", "FR-14: Sync created/updated quizzes across devices automatically", "Quiz, Quiz_Version", "Merge by quiz ID & timestamp; never drop local edits offline", "Cross-device sync turnaround (~390ms)", 4, 4, "FM-12"),
        (22, "Teaching Assistant", "Track which students completed group quizzes and monitor skipped items", "Class progress & submission checking", "M07 – Gradebook & Exports", "HOW-14: Attempt Ledger & Q&A Breakdown", "Quiz filter dropdown, Attempted/Skipped tallies, student ID column", "Faculty / TA", "FR-10C: Filter class submissions by quiz and track completion", "Attempt, User", "Read-only score protection prevents accidental grade alteration", "Submission tracking completeness", 3, 4, "FM-14"),
        (23, "Exam Proctor / Invigilator", "Capture window focus loss & browser tab switches in real time", "Live exam integrity proctoring", "M08 – Anti-Cheat Proctoring", "HOW-09: Focus / Visibility Proctor Engine", "Browser visibilitychange & Desktop <FocusOut> infraction listeners", "Proctor / Faculty", "FR-11: Detect and increment immutable violation tallies on blur", "Attempt, Audit_Log", "Immediate warning banner + atomic persistence of cheat_violations", "Focus-switch capture reliability", 3, 4, "FM-08"),
        (24, "Exam Proctor / Invigilator", "Flag high-violation attempts automatically for faculty audit", "Post-exam infraction review & escalation", "M08 – Anti-Cheat Proctoring", "HOW-19: Forensic Audit Transaction Log", "Threshold flag (≥3 violations) highlighted in Gradebook & Audit", "Proctor / Faculty", "FR-11B: Escalate flagged attempts with transaction trace to audit log", "Attempt, Audit_Log", "Prevent students from resetting client violation counters", "Flagged-attempt audit closure time", 3, 4, "FM-08"),
        (25, "Batch / Course Coordinator", "Organize batches cleanly with STU/TCH IDs and GRP-XXXX invite codes", "Batch creation & member directory sync", "M04 – Classroom Groups & Chat", "HOW-02: STU/TCH/ADM Unique IDs", "Role-prefixed member badges + GRP-XXXX group member roster", "Coordinator / Faculty", "FR-12: Provision unique member IDs & manage classroom group spaces", "User, Classroom_Group", "Validate unique member IDs & group codes on creation", "Batch onboarding turnaround time", 4, 4, "FM-11"),
        (26, "Batch / Course Coordinator", "Share Group QRs and pin schedule announcements for upcoming tests", "Notice pinning & group coordination", "M04 – Classroom Groups & Chat", "HOW-05: QR Generator & Scan QR Router", "Group QR share modal, ?group=GRP deep-link & pinned notices", "Coordinator / Faculty", "FR-12B: Distribute Group QR links and pin announcements cleanly", "Classroom_Group, Group_Message", "Validate ?group param on Student scan before auto-joining group", "Group join success rate via QR", 4, 4, "FM-06"),
        (27, "Academic HOD / Dept Chair", "Monitor pass rates, violation rates, and quiz activity across batches", "Department KPI & integrity oversight", "M07 – Gradebook & Exports", "HOW-14: Attempt Ledger & Q&A Breakdown", "Admin & Teacher KPI cards, pass-rate summaries, candidate history", "HOD / Admin", "FR-13: Aggregate verified pass rates and violation rates by quiz", "Quiz, Attempt, User", "Compute KPIs directly from reconciled Attempt Ledger records", "Pass rate & violation variance tracking", 5, 3, "FM-14"),
        (28, "Dean / Controller of Exams", "Prevent unauthorized changes to exam schedules or submitted grades", "Exam governance & schedule lock audit", "M09 – Cloud Sync & Governance", "HOW-19: Forensic Audit Transaction Log", "Timestamped audit entries (Txn ID, User, Old/New Value, Reason)", "Controller / Admin", "FR-13B: Maintain immutable audit records for schedule & grade events", "Audit_Log, Quiz, Attempt", "Log every schedule edit and review action with user ID & reason", "Audit trail completeness target", 5, 3, "FM-13"),
        (29, "System Administrator", "Restrict Firebase Cloud Sync settings exclusively to Admin accounts", "Cloud config protection & access control", "M09 – Cloud Sync & Governance", "HOW-16: Admin-Only Cloud Sync Governance", "Show Cloud Settings button/popover strictly to Admin role on Web+Desktop", "System Administrator", "FR-16: Lock Cloud Sync Settings & manual Sync Now to Admin role", "User, Role, System_Config", "Hide & guard Cloud Config actions from Student & Faculty sessions", "Unauthorized Cloud edits (Target: 0)", 5, 5, "FM-12"),
        (30, "System Administrator", "Enforce strict RBAC so roles never cross module boundaries", "Role verification & permission gating", "M01 – Identity & Auth", "HOW-01: RBAC Role Access Control", "Dynamic tab visibility & API/client role permission enforcement", "System Administrator", "FR-16C: Enforce Student, Faculty, and Admin role isolation end-to-end", "User, Role, Permission", "Verify authenticated role before mounting Studio or Admin tabs", "Cross-role access incidents (Target: 0)", 5, 5, "FM-01"),
        (31, "System Administrator", "Search/filter platform user roster by role, member ID, or name", "User governance & candidate history check", "M09 – Cloud Sync & Governance", "HOW-03: Real-Time Quiz Search Filter", "Admin User Governance table with search box, role filter & drilldown", "System Administrator", "FR-16D: Filter users across Student/Faculty/Admin IDs instantaneously", "User, Attempt", "Real-time case-insensitive filter across ID, name & username", "Roster lookup responsiveness", 4, 5, "FM-01"),
        (32, "System Administrator", "Trigger one-click CSV exports of full user rosters & submission logs", "Regulatory/institutional data export", "M07 – Gradebook & Exports", "HOW-18: RFC-4180 CSV & Print Scorecard", "Admin CSV streaming endpoints (/export/users.csv, submissions.csv)", "System Administrator", "FR-17B: Export verified CSV user rosters & attempt histories", "User, Attempt, Audit_Log", "RFC-4180 field escaping + UTF-8 compatibility", "CSV export completion time", 4, 4, "FM-14"),
        (33, "Database Administrator", "Prevent SQLite corruption during concurrent writes via ACID & backups", "Atomic transactions & snapshot backups", "M09 – Cloud Sync & Governance", "HOW-17: ACID SQLite & Auto Snapshots", "ACID commit transactions + automated backups/ snapshot engine", "Admin / DBA", "FR-17: Protect SQLite persistence with atomic commits & daily backups", "Backup_Snapshot, Quiz, Attempt", "Automated timestamped backups in backups/ + safe migrations", "Backup pass rate & RPO adherence", 5, 4, "FM-13"),
        (34, "IT & Cloud Infrastructure Ops", "Maintain lightweight bidirectional sync across 5 RTDB nodes cleanly", "Firebase RTDB health & PWA caching", "M09 – Cloud Sync & Governance", "HOW-15: Offline-First Firebase RTDB", "5-node RTDB sync (quizzes, attempts, users, groups, messages) + sw.js", "IT Ops / Admin", "FR-14B: Sync Web PWA & Desktop via merge-safe RTDB HTTP REST", "Quiz, Attempt, User, Group", "Non-blocking async sync + versioned service worker cache", "RTDB sync latency (~390ms observed)", 4, 3, "FM-12"),
        (35, "Security & Compliance Officer", "Trace every CRUD, schedule, violation & backup action via Forensic Log", "Security auditing & anomaly detection", "M09 – Cloud Sync & Governance", "HOW-19: Forensic Audit Transaction Log", "7-column Audit Log schema (Txn ID, User, Date/Time, Old/New, Reason)", "Security Officer / Admin", "FR-18: Retain traceable transaction & proctor audit logs across modules", "Audit_Log, Error_Log", "Require User ID, timestamp & reason for state changes", "Unexplained state mutations (Target: 0)", 4, 3, "FM-01"),
        (36, "TQM Faculty / Review Panel", "Verify VOC -> SRS -> HOQ -> FMEA traceability and automated tests", "BBAT104 Reviews 1–4 & code verification", "M09 – Cloud Sync & Governance", "HOW-20: Automated Pytest & SQC Tooling", "7/7 pytest tests, Excel workbooks (Stakeholder, FMEA, HOQ), PPT & Report", "QA / Reviewer", "FR-15: Maintain automated test suite & TQM Excel/SQC audit artifacts", "KPI_Record, Audit_Log", "Formula-driven RPN & SUMPRODUCT traceability; zero banned absolutes", "FMEA RPN drop (-88.6%) & test pass (7/7)", 5, 4, "FM-09"),
        (37, "Institutional QA Auditor", "Inspect Pareto 80/20 & Ishikawa Fishbone root-cause evidence cleanly", "SQC monitoring & PDCA continuous review", "M07 – Gradebook & Exports", "HOW-20: Automated Pytest & SQC Tooling", "tqm_sqc_tools.py generating pareto_analysis.png & ishikawa_fishbone.png", "QA Auditor", "FR-15B: Generate visual SQC Pareto & Fishbone root-cause charts", "Error_Log, Audit_Log, KPI_Record", "Tie defect tallies directly to logged proctor & validation events", "Pareto top-cause mitigation coverage", 3, 3, "FM-08"),
        (38, "Parents / External Evaluators", "Verify fair, transparent assessment marks and readable achievements", "Scorecard review & certificate validation", "M07 – Gradebook & Exports", "HOW-18: RFC-4180 CSV & Print Scorecard", "Printable achievement scorecards, clear grading criteria & public demo", "External / Parent", "FR-19: Present clear verifiable scorecards & transparent pass thresholds", "Attempt, Grade", "Show exact scored vs total marks, percentage & pass threshold", "Evaluation transparency satisfaction", 2, 3, "FM-14"),
    ]

    quad_colors = {
        "Manage Closely": (RED_BG, RED_FG),
        "Keep Satisfied": (AMBER_BG, AMBER_FG),
        "Keep Informed": (BLUE_BG, BLUE_FG),
        "Monitor": (GREEN_BG, GREEN_FG),
    }

    start_r = 5
    end_r = start_r + len(rows_38) - 1  # 42

    for idx, rdata in enumerate(rows_38, start=start_r):
        no, actor, voc, proc, mod, how_txt, submod, role, srs, db_ent, poka, kpi, pwr, intr, fm_id = rdata
        ws.row_dimensions[idx].height = 40
        row_bg = WHITE if idx % 2 == 1 else ZEBRA_LIGHT
        q_hint = (
            "Manage Closely" if (pwr >= 4 and intr >= 4)
            else ("Keep Satisfied" if (pwr >= 4 and intr < 4)
                  else ("Keep Informed" if (pwr < 4 and intr >= 4) else "Monitor"))
        )
        q_formula = f'=IF(AND(M{idx}>=4,N{idx}>=4),"Manage Closely",IF(AND(M{idx}>=4,N{idx}<4),"Keep Satisfied",IF(AND(M{idx}<4,N{idx}>=4),"Keep Informed","Monitor")))'
        vals = [no, actor, voc, proc, mod, how_txt, submod, role, srs, db_ent, poka, kpi, pwr, intr, q_formula, fm_id]

        for col_i, val in enumerate(vals, 1):
            c = ws.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            if col_i == 1:
                c.fill = grey_hdr
                c.font = Font(name="Calibri", size=9.5, bold=True, color="000000")
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.fill = PatternFill("solid", fgColor=row_bg)
                c.font = Font(name="Calibri", size=9, color=NAVY_DARK, bold=(col_i in (2, 5, 6, 16)))
                if col_i in (13, 14, 15, 16):
                    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                else:
                    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                if col_i == 6:
                    c.fill = PatternFill("solid", fgColor=BLUE_BG)
                    c.font = Font(name="Calibri", size=9, bold=True, color=BLUE_FG)
                elif col_i == 15:
                    bg, fg = quad_colors[q_hint]
                    c.fill = PatternFill("solid", fgColor=bg)
                    c.font = Font(name="Calibri", size=9, bold=True, color=fg)

    sum_r = end_r + 1  # 43
    ws.row_dimensions[sum_r].height = 24
    sum_cells = {
        1: "TOTAL",
        2: f'=COUNTA(A{start_r}:A{end_r})&" Stakeholder Rows (≥36)"',
        6: "All 20 Engineering HOWs (HOW-01..HOW-20) Mapped",
        13: f"=ROUND(AVERAGE(M{start_r}:M{end_r}),2)",
        14: f"=ROUND(AVERAGE(N{start_r}:N{end_r}),2)",
    }
    for col_i in range(1, 17):
        c = ws.cell(row=sum_r, column=col_i, value=sum_cells.get(col_i, ""))
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i in (1, 13, 14) else "left", vertical="center")

    # Same-Sheet Power-Interest Quadrant Summary (Rows 45..51) + BarChart (F45)
    ws.row_dimensions[44].height = 12
    ws.merge_cells("A45:D45")
    s_hdr = ws.cell(row=45, column=1, value="SAME-SHEET POWER-INTEREST QUADRANT SUMMARY")
    s_hdr.font = Font(name="Calibri", size=11, bold=True, color=NAVY_MED)
    ws.row_dimensions[45].height = 24

    for idx_h, h_txt in enumerate(["Quadrant", "Row Count", "% Share", "Engagement Cadence"], 1):
        ch = ws.cell(row=46, column=idx_h, value=h_txt)
        ch.font = Font(name="Calibri", size=9.5, bold=True, color=WHITE)
        ch.fill = PatternFill("solid", fgColor=NAVY_MED)
        ch.alignment = Alignment(horizontal="center", vertical="center")
        ch.border = HEADER_BORDER
    ws.row_dimensions[46].height = 24

    quad_rows = [
        ("Manage Closely", "Co-design studio/admin controls, weekly QA & direct sign-off"),
        ("Keep Satisfied", "Executive KPI briefs, RTDB reliability & audit accountability"),
        ("Keep Informed", "Clear QR/Schedule UI prompts, notices & help manuals"),
        ("Monitor", "Accessible printable scorecards & periodic compliance reviews"),
    ]
    for off, (q_name, q_desc) in enumerate(quad_rows):
        r = 47 + off
        ws.row_dimensions[r].height = 24
        bg, fg = quad_colors[q_name]
        c1 = ws.cell(row=r, column=1, value=q_name)
        c1.fill = PatternFill("solid", fgColor=bg)
        c1.font = Font(name="Calibri", size=9.5, bold=True, color=fg)
        c1.alignment = Alignment(horizontal="center", vertical="center")
        c1.border = GRID_BORDER

        c2 = ws.cell(row=r, column=2, value=f"=COUNTIF($O${start_r}:$O${end_r},A{r})")
        c2.alignment = Alignment(horizontal="center", vertical="center")
        c2.font = Font(name="Calibri", size=9.5, bold=True)
        c2.border = GRID_BORDER

        c3 = ws.cell(row=r, column=3, value=f"=B{r}/$B$51")
        c3.number_format = "0.0%"
        c3.alignment = Alignment(horizontal="center", vertical="center")
        c3.border = GRID_BORDER

        c4 = ws.cell(row=r, column=4, value=q_desc)
        c4.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        c4.border = GRID_BORDER

    ws.row_dimensions[51].height = 24
    for col_i, val in [(1, "Total Mapped Rows"), (2, "=SUM(B47:B50)"), (3, "=SUM(C47:C50)"), (4, "100% Mapped across 38 Stakeholder Flows")]:
        c = ws.cell(row=51, column=col_i, value=val)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i in (2, 3) else "left", vertical="center")
        if col_i == 3:
            c.number_format = "0.0%"

    sh_widths = [6, 22, 34, 26, 24, 30, 34, 16, 32, 24, 32, 26, 8, 8, 16, 10]
    for i, w in enumerate(sh_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    chart = BarChart()
    chart.type = "col"
    chart.title = "Stakeholder Rows by Power-Interest Quadrant (38 Flows)"
    chart.y_axis.title = "Count"
    chart.x_axis.title = "Quadrant"
    data = Reference(ws, min_col=2, min_row=46, max_row=50)
    cats = Reference(ws, min_col=1, min_row=47, max_row=50)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 16
    chart.height = 7.5
    ws.add_chart(chart, "F45")

    # --- Sheet 2: FMEA Risk Analysis right inside the same workbook! ---
    ws_fmea = wb.create_sheet("FMEA Risk Analysis")
    populate_fmea_sheet(ws_fmea)

    try:
        wb.save(out_path)
        print(f"Saved: {out_path}")
        return out_path
    except PermissionError:
        alt_path = out_path.replace(".xlsx", "_Updated.xlsx")
        wb.save(alt_path)
        print(f"Primary file locked by open Excel; saved to: {alt_path}")
        return alt_path


def build_fmea_workbook(out_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "FMEA Risk Analysis"
    populate_fmea_sheet(ws)
    try:
        wb.save(out_path)
        print(f"Saved: {out_path}")
        return out_path
    except PermissionError:
        alt_path = out_path.replace(".xlsx", "_Updated.xlsx")
        wb.save(alt_path)
        print(f"Primary file locked by open Excel; saved to: {alt_path}")
        return alt_path


def build_hoq_workbook(out_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "House of Quality (HOQ)"
    ws.views.sheetView[0].showGridLines = True

    style_banner(
        ws, 27,
        "QuizSphere Pro — Complete Single-Sheet House of Quality (QFD) Engineering Matrix",
        "36 Customer Requests (W01–W36) × 20 Technical Requirements (HOW-01–HOW-20) | 20×20 Roof | Competitive Benchmark | Live SUMPRODUCT Priorities & Chart on 1 Sheet"
    )

    hows = [
        ("HOW-01", "RBAC Role\nAccess Control", "▲", "Zero unauthorized cross-role routes", "Student/Faculty/Admin tabs isolated"),
        ("HOW-02", "STU/TCH/ADM\nUnique IDs", "▲", "100% deterministic prefix IDs", "Auto STU/TCH/ADM-XXXX assigned"),
        ("HOW-03", "Real-Time Quiz\nSearch Filter", "▲", "<100ms client search response", "Live 'Search quiz...' filter bar"),
        ("HOW-04", "Normalized 6-Char\nJoin Code Engine", "▲", "<25ms uppercase code resolution", "Sub-25ms trim + case normalization"),
        ("HOW-05", "QR Generator &\nScan QR Router", "▲", "<5s join via Camera/Image/Link", "Camera jsQR, PNG upload & URL router"),
        ("HOW-06", "Optional Timed\nScheduler + Cap", "▲", "0 early/late entries; timer cap", "liveFrom/liveUntil + min(dur, end-now)"),
        ("HOW-07", "Incremental\nAutosave Cache", "▲", "0 lost answers on crash/drop", "Real-time localStorage + SQLite cache"),
        ("HOW-08", "O(1) Auto-Grading\n& Submit Lock", "▼", "<250ms turnaround; no modal hang", "15–35ms scoring + instant modal close"),
        ("HOW-09", "Focus / Visibility\nProctor Engine", "▲", "Log focus loss & tab switches", "visibilitychange + OS FocusOut logged"),
        ("HOW-10", "Mobile PWA CSS\n& Focus Mode UI", "▲", "0px horizontal overflow at 360px", "Verified 360x800, 390x844 & Focus"),
        ("HOW-11", "Examiner Studio\n& Poka-Yoke", "▲", "Block incomplete MCQs before save", "Hard check: prompt + 4 opts + key"),
        ("HOW-12", "AI Generator &\nOffline Fallback", "▲", "Generate 3/5/8 MCQs w/o outage", "Topic/difficulty AI + offline bank"),
        ("HOW-13", "Classroom Groups\nChat & Polls", "▲", "GRP-XXXX invite, QR & chat quiz", "Group QR, notices, polls & 1-click launch"),
        ("HOW-14", "Attempt Ledger &\nQ&A Breakdown", "▲", "Reconcile Total = C + W + Skipped", "Marks, Attempted, Wrong & Breakdown"),
        ("HOW-15", "Offline-First\nFirebase RTDB", "▲", "<1000ms bidirectional cloud sync", "~390ms merge sync across 5 RTDB nodes"),
        ("HOW-16", "Admin-Only Cloud\nSync Governance", "▲", "Hide Cloud Settings from Stu/Tch", "Admin-exclusive popover & navbar gate"),
        ("HOW-17", "ACID SQLite &\nAuto Snapshots", "▲", "Atomic commits + hourly backups/", "ACID transactions + snapshot engine"),
        ("HOW-18", "RFC-4180 CSV &\nPrint Scorecard", "▲", "UTF-8 clean CSV & printable sheets", "Roster, Gradebook & Exam Paper exports"),
        ("HOW-19", "Forensic Audit\nTransaction Log", "▲", "Txn ID, User, Time, Old/New, Reason", "Traceable CRUD, schedule & flag logs"),
        ("HOW-20", "Automated Pytest\n& SQC Tooling", "▲", "Reproducible tests, Pareto & FMEA", "7/7 pytest + Pareto/Fishbone/FMEA"),
    ]

    ws.merge_cells("A4:C23")
    roof_title = ws.cell(
        row=4, column=1,
        value=(
            "HOUSE OF QUALITY ROOF\n"
            "(20 × 20 Technical Correlations)\n\n"
            "++  Strong Positive Synergy\n"
            "+   Positive Support\n"
            "-   Engineering Trade-Off\n"
            "■   Self Diagonal"
        )
    )
    roof_title.font = Font(name="Calibri", size=10.5, bold=True, color=NAVY_DARK)
    roof_title.fill = PatternFill("solid", fgColor=BLUE_BG)
    roof_title.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    corr_pairs = {
        (1, 2): "++", (1, 13): "+", (1, 16): "++", (1, 19): "++",
        (2, 13): "++", (2, 14): "+", (2, 15): "+", (2, 19): "++",
        (3, 4): "+", (3, 6): "+", (3, 10): "+",
        (4, 5): "++", (4, 6): "+", (4, 13): "+",
        (5, 10): "++", (5, 13): "++",
        (6, 8): "+", (6, 9): "+", (6, 13): "+", (6, 19): "+",
        (7, 8): "++", (7, 14): "+", (7, 15): "++", (7, 17): "+",
        (8, 14): "++", (8, 17): "+", (8, 19): "+", (8, 20): "+",
        (9, 10): "+", (9, 14): "+", (9, 19): "++", (9, 20): "+",
        (10, 13): "+", (10, 15): "-",
        (11, 12): "++", (11, 18): "+", (11, 20): "++",
        (12, 15): "+", (12, 20): "+",
        (13, 15): "++", (13, 19): "+",
        (14, 18): "++", (14, 19): "++", (14, 20): "+",
        (15, 16): "++", (15, 17): "+", (15, 9): "-",
        (16, 19): "++",
        (17, 18): "+", (17, 19): "++", (17, 20): "++",
        (18, 20): "+",
        (19, 20): "++",
    }

    for i in range(20):
        r = 4 + i
        ws.row_dimensions[r].height = 17
        lbl = ws.cell(row=r, column=4, value=f"{hows[i][0]}")
        lbl.font = Font(name="Calibri", size=8.5, bold=True, color=NAVY_DARK)
        lbl.fill = PatternFill("solid", fgColor="E2E8F0")
        lbl.alignment = Alignment(horizontal="center", vertical="center")
        lbl.border = GRID_BORDER
        for j in range(20):
            c = ws.cell(row=r, column=5 + j)
            c.border = GRID_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")
            if i == j:
                c.value = "■"
                c.fill = PatternFill("solid", fgColor=SLATE_HEADER)
                c.font = Font(name="Calibri", size=8, color=WHITE)
            elif i < j:
                sym = corr_pairs.get((i + 1, j + 1), corr_pairs.get((j + 1, i + 1), ""))
                c.value = sym
                if sym == "++":
                    c.fill = PatternFill("solid", fgColor=GREEN_BG)
                    c.font = Font(name="Calibri", size=8.5, bold=True, color=GREEN_FG)
                elif sym == "+":
                    c.fill = PatternFill("solid", fgColor=BLUE_BG)
                    c.font = Font(name="Calibri", size=8.5, bold=True, color=BLUE_FG)
                elif sym == "-":
                    c.fill = PatternFill("solid", fgColor=AMBER_BG)
                    c.font = Font(name="Calibri", size=8.5, bold=True, color=AMBER_FG)
            else:
                c.fill = PatternFill("solid", fgColor="F1F5F9")

    ws.merge_cells("Y4:AA23")
    leg = ws.cell(
        row=4, column=25,
        value=(
            "RELATIONSHIP SCORING\n"
            "9 = Strong (Direct)\n"
            "3 = Moderate\n"
            "1 = Weak\n"
            "Blank = None\n\n"
            "FEATURE RUBRIC BENCHMARK\n"
            "Scale: 1 (None) to 5 (Full)\n"
            "Evaluated across all 36\n"
            "QuizSphere Pro requests"
        )
    )
    leg.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
    leg.fill = PatternFill("solid", fgColor="F8FAFC")
    leg.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.row_dimensions[25].height = 20
    ws.merge_cells("A25:D25")
    d_lbl = ws.cell(row=25, column=1, value="DIRECTION OF IMPROVEMENT (▲ Maximize | ▼ Minimize)")
    d_lbl.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
    d_lbl.fill = PatternFill("solid", fgColor=SLATE_HEADER)
    d_lbl.alignment = Alignment(horizontal="right", vertical="center")
    for j, h in enumerate(hows):
        c = ws.cell(row=25, column=5 + j, value=h[2])
        c.fill = PatternFill("solid", fgColor=SLATE_HEADER)
        c.font = Font(name="Calibri", size=10, bold=True, color="38BDF8")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = GRID_BORDER
    ws.merge_cells("Y25:AA25")
    cb_hdr = ws.cell(row=25, column=25, value="COMPETITIVE BENCHMARK (1–5)")
    cb_hdr.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
    cb_hdr.fill = PatternFill("solid", fgColor=NAVY_MED)
    cb_hdr.alignment = Alignment(horizontal="center", vertical="center")

    main_headers = [
        "ID", "Customer Request / Requirement (WHAT)", "Imp.\n(1-5)", "Rel.\nWt %",
        *[f"{h[0]}\n{h[1]}" for h in hows],
        "QuizSphere\nPro", "Google\nForms", "Paper\nExam"
    ]
    style_header_row(ws, 26, main_headers)
    ws.row_dimensions[26].height = 44
    ws.freeze_panes = "E27"

    whats = [
        ("W01", "Never lose answers if Wi-Fi drops or browser refreshes mid-quiz", 5,      {7: 9, 8: 9, 15: 9, 17: 3, 20: 3}, 5, 3, 4),
        ("W02", "Submit button closes cleanly with zero modal freeze on click", 5,        {8: 9, 14: 3, 20: 9},               5, 4, 2),
        ("W03", "Receive instant marks, pass/fail status, and Q&A explanations", 5,       {8: 9, 14: 9, 18: 3, 20: 3},        5, 4, 1),
        ("W04", "Join quizzes rapidly using a short 6-character teacher code", 4,         {4: 9, 3: 3, 10: 3},                5, 3, 1),
        ("W05", "Scan Quiz or Group QR codes via phone camera or image upload", 4,        {5: 9, 4: 3, 10: 9, 13: 3},         5, 2, 1),
        ("W06", "Search quizzes by title cleanly without cluttered UI labels", 4,           {3: 9, 10: 3, 11: 3},               5, 3, 1),
        ("W07", "Take exams comfortably on 360px/390px mobile Chrome browsers", 5,         {10: 9, 5: 3, 8: 3, 20: 3},         5, 4, 2),
        ("W08", "Enable distraction-free Focus Mode during timed tests", 4,               {10: 9, 9: 3},                      5, 2, 3),
        ("W09", "View live remaining exam countdown capped to scheduled closing time", 4,  {6: 9, 8: 3, 10: 3},                5, 2, 3),
        ("W10", "See clear Upcoming / Live Now / Ended status before clicking Start", 4,  {6: 9, 3: 3, 11: 3},                5, 2, 2),
        ("W11", "Join classroom groups, view pinned notices, and vote in live polls", 4,  {13: 9, 2: 3, 5: 3, 15: 9},         5, 1, 2),
        ("W12", "Track personal attempt history, leaderboard rank, and print scorecards", 4,{14: 9, 18: 9, 15: 3},              5, 3, 1),
        ("W13", "Author multi-question MCQs quickly without publishing broken tests", 5,  {11: 9, 19: 3, 20: 9},              5, 4, 3),
        ("W14", "Synthesize MCQs automatically from topic & difficulty with fallback", 4, {12: 9, 11: 9, 20: 3},              5, 1, 1),
        ("W15", "Optionally configure Go-Live and End-At exam windows per quiz", 4,     {6: 9, 11: 3, 19: 3},               5, 2, 3),
        ("W16", "Generate scannable Quiz QRs with optional pre-filled student name", 4,  {5: 9, 4: 3, 11: 3},                5, 2, 1),
        ("W17", "Launch quizzes directly inside classroom group chat for 1-click entry", 4,{13: 9, 4: 3, 6: 3, 15: 9},         5, 1, 1),
        ("W18", "Inspect Marks Scored, Attempted, Wrong & Skipped in Gradebook", 5,      {14: 9, 8: 3, 18: 3},               5, 3, 2),
        ("W19", "Drill down into student answers question-by-question for appeals", 4,    {14: 9, 19: 9, 18: 3},               5, 3, 2),
        ("W20", "Export clean UTF-8 class gradebooks and printable question papers", 4,   {18: 9, 14: 3, 11: 3},               5, 4, 1),
        ("W21", "Keep Examiner Studio uncluttered without Admin/JSON sync dialogs", 4,    {1: 9, 16: 9, 11: 3},               5, 3, 3),
        ("W22", "Ensure quizzes created on Desktop appear seamlessly on Mobile Web", 5,   {15: 9, 11: 3, 13: 3, 17: 3},        5, 4, 1),
        ("W23", "Detect browser tab switches and window focus losses automatically", 5,   {9: 9, 10: 3, 14: 3, 19: 9},        5, 1, 4),
        ("W24", "Flag high-violation attempts automatically for faculty review", 4,         {9: 9, 14: 9, 19: 3},               5, 1, 3),
        ("W25", "Assign unique role-prefixed STU/TCH/ADM IDs to every registered user", 5,{2: 9, 1: 9, 13: 3, 19: 3},         5, 1, 2),
        ("W26", "Prevent students from opening Examiner Studio or Admin Console", 5,      {1: 9, 2: 3, 16: 9, 19: 3},         5, 2, 4),
        ("W27", "Prevent premature quiz entry before scheduled Go-Live timestamp", 4,     {6: 9, 4: 3, 9: 3},                 5, 2, 3),
        ("W28", "Restrict Firebase Cloud Sync settings exclusively to Administrators", 5,  {16: 9, 1: 9, 15: 3, 19: 3},        5, 2, 3),
        ("W29", "Monitor global KPIs, active quizzes, pass rates & proctor alerts", 4,    {14: 9, 1: 3, 18: 3, 20: 3},        5, 2, 2),
        ("W30", "Filter user roster quickly by role, ID prefix, or candidate name", 4,    {2: 9, 1: 3, 3: 3, 14: 3},          5, 2, 1),
        ("W31", "Protect local SQLite databases via ACID transactions & snapshots", 5,    {17: 9, 7: 3, 19: 3, 20: 3},        5, 3, 2),
        ("W32", "Maintain forensic Audit Logs (Txn ID, User, Time, Old/New, Reason)", 5, {19: 9, 1: 3, 17: 3, 20: 3},        5, 2, 2),
        ("W33", "Sync all 5 data collections across devices without overwriting updates", 5,{15: 9, 17: 3, 19: 3},              5, 4, 1),
        ("W34", "Verify core grading, auth, and Poka-Yoke behavior via automated tests", 5,{20: 9, 8: 3, 11: 9, 17: 3},        5, 3, 1),
        ("W35", "Isolate vital defect drivers via Pareto 80/20 & Fishbone analytics", 4,  {20: 9, 9: 3, 19: 3},               5, 1, 1),
        ("W36", "Verify low Firebase sync latency and zero-cost static GitHub hosting", 4, {15: 9, 10: 3, 16: 3, 20: 3},        5, 4, 1),
    ]

    rel_styles = {
        9: (GREEN_BG, GREEN_FG),
        3: (BLUE_BG, BLUE_FG),
        1: (AMBER_BG, AMBER_FG),
    }

    start_r = 27
    end_r = start_r + len(whats) - 1  # 62
    tot_r = end_r + 1                 # 63

    for idx, (wid, wtext, imp, rel_map, qs_b, gf_b, pp_b) in enumerate(whats, start=start_r):
        ws.row_dimensions[idx].height = 24
        row_bg = WHITE if idx % 2 == 1 else ZEBRA_LIGHT
        row_fixed = [wid, wtext, imp, f"=C{idx}/$C${tot_r}"]
        for col_i, val in enumerate(row_fixed, 1):
            c = ws.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=9.5, color=NAVY_DARK, bold=(col_i in (1, 3)))
            c.alignment = Alignment(horizontal="left" if col_i == 2 else "center", vertical="center", wrap_text=True)
            if col_i == 4:
                c.number_format = "0.0%"

        for j in range(1, 21):
            rval = rel_map.get(j)
            c = ws.cell(row=idx, column=4 + j, value=rval)
            c.border = GRID_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")
            if rval in rel_styles:
                bg, fg = rel_styles[rval]
                c.fill = PatternFill("solid", fgColor=bg)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=fg)
            else:
                c.fill = PatternFill("solid", fgColor=row_bg)

        for b_off, bval in enumerate([qs_b, gf_b, pp_b]):
            cb = ws.cell(row=idx, column=25 + b_off, value=bval)
            cb.border = GRID_BORDER
            cb.alignment = Alignment(horizontal="center", vertical="center")
            cb.font = Font(name="Calibri", size=9.5, bold=(b_off == 0), color=GREEN_FG if b_off == 0 else NAVY_DARK)
            cb.fill = PatternFill("solid", fgColor=GREEN_BG if b_off == 0 else row_bg)

    ws.row_dimensions[tot_r].height = 24
    for col_i in range(1, 28):
        c = ws.cell(row=tot_r, column=col_i)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=tot_r, column=2, value=f"TOTAL CUSTOMER WEIGHT ({len(whats)} REQUESTS) / AVG BENCHMARK").alignment = Alignment(horizontal="right", vertical="center")
    ws.cell(row=tot_r, column=3, value=f"=SUM(C{start_r}:C{end_r})")
    cd_tot = ws.cell(row=tot_r, column=4, value=f"=SUM(D{start_r}:D{end_r})")
    cd_tot.number_format = "0.0%"
    for b_col in ("Y", "Z", "AA"):
        cb = ws[f"{b_col}{tot_r}"]
        cb.value = f"=ROUND(AVERAGE({b_col}{start_r}:{b_col}{end_r}),2)"

    raw_r, rel_r, rank_r, tgt_r, obs_r = 64, 65, 66, 67, 68
    calc_rows = [
        (raw_r, "TECHNICAL IMPORTANCE SCORE (SUMPRODUCT)", "0"),
        (rel_r, "RELATIVE TECHNICAL IMPORTANCE %", "0.0%"),
        (rank_r, "PRIORITY RANK (1 = HIGHEST)", "0"),
        (tgt_r, "ENGINEERING TARGET SPECIFICATION", None),
        (obs_r, "OBSERVED STATUS (v4.13 LIVE)", None),
    ]
    for r_num, r_lbl, num_fmt in calc_rows:
        ws.row_dimensions[r_num].height = 24 if r_num < tgt_r else 34
        ws.merge_cells(start_row=r_num, start_column=1, end_row=r_num, end_column=4)
        lc = ws.cell(row=r_num, column=1, value=r_lbl)
        lc.font = Font(name="Calibri", size=9.5, bold=True, color=WHITE if r_num == rank_r else NAVY_DARK)
        lc.fill = PatternFill("solid", fgColor=NAVY_MED if r_num == rank_r else "CBD5E1")
        lc.alignment = Alignment(horizontal="right", vertical="center")
        lc.border = HEADER_BORDER

        for j in range(20):
            col_let = get_column_letter(5 + j)
            cell = ws.cell(row=r_num, column=5 + j)
            cell.border = GRID_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if r_num == raw_r:
                cell.value = f"=SUMPRODUCT($C${start_r}:$C${end_r},{col_let}{start_r}:{col_let}{end_r})"
                cell.fill = PatternFill("solid", fgColor=BLUE_BG)
                cell.font = Font(name="Calibri", size=10, bold=True, color=BLUE_FG)
            elif r_num == rel_r:
                cell.value = f"={col_let}{raw_r}/SUM($E${raw_r}:$X${raw_r})"
                cell.number_format = num_fmt
                cell.fill = PatternFill("solid", fgColor="F8FAFC")
                cell.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
            elif r_num == rank_r:
                cell.value = f"=RANK({col_let}{raw_r},$E${raw_r}:$X${raw_r},0)"
                cell.fill = PatternFill("solid", fgColor=NAVY_MED)
                cell.font = Font(name="Calibri", size=10.5, bold=True, color=WHITE)
            elif r_num == tgt_r:
                cell.value = hows[j][3]
                cell.fill = PatternFill("solid", fgColor=WHITE)
                cell.font = Font(name="Calibri", size=8.5, color=NAVY_DARK)
            elif r_num == obs_r:
                cell.value = hows[j][4]
                cell.fill = PatternFill("solid", fgColor=GREEN_BG)
                cell.font = Font(name="Calibri", size=8.5, bold=True, color=GREEN_FG)

    ws.row_dimensions[69].height = 12
    ws.merge_cells("A70:G70")
    sec_hdr = ws.cell(row=70, column=1, value="SAME-SHEET SUMMARY: ALL 20 ENGINEERING PRIORITIES (FORMULA-LINKED ABOVE)")
    sec_hdr.font = Font(name="Calibri", size=11, bold=True, color=NAVY_MED)
    ws.row_dimensions[70].height = 24

    sum_hdrs = ["HOW ID", "Technical Engineering Mechanism", "Dir", "Importance Score", "Rel. Weight %", "Priority Rank", "Observed Status (v4.13 Live)"]
    ws.row_dimensions[71].height = 26
    for idx_h, h_txt in enumerate(sum_hdrs, 1):
        ch = ws.cell(row=71, column=idx_h, value=h_txt)
        ch.font = Font(name="Calibri", size=9.5, bold=True, color=WHITE)
        ch.fill = PatternFill("solid", fgColor=NAVY_MED)
        ch.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ch.border = HEADER_BORDER

    for j in range(20):
        r = 72 + j
        col_let = get_column_letter(5 + j)
        ws.row_dimensions[r].height = 22
        row_bg = WHITE if r % 2 == 0 else ZEBRA_LIGHT
        vals = [
            hows[j][0],
            hows[j][1].replace("\n", " "),
            hows[j][2],
            f"={col_let}{raw_r}",
            f"={col_let}{rel_r}",
            f"={col_let}{rank_r}",
            f"={col_let}{obs_r}",
        ]
        for col_i, val in enumerate(vals, 1):
            c = ws.cell(row=r, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=9.5, color=NAVY_DARK, bold=(col_i in (1, 4, 6)))
            c.alignment = Alignment(horizontal="center" if col_i in (1, 3, 4, 5, 6) else "left", vertical="center")
            if col_i == 5:
                c.number_format = "0.0%"

    ws.row_dimensions[92].height = 24
    for col_i, val in [(1, "TOTAL"), (2, "All 20 Technical Engineering Requirements"), (4, "=SUM(D72:D91)"), (5, "=SUM(E72:E91)")]:
        c = ws.cell(row=92, column=col_i, value=val)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i in (1, 4, 5) else "left", vertical="center")
        if col_i == 5:
            c.number_format = "0.0%"

    hoq_widths = [7, 46, 7, 8, *([14] * 20), 10, 9, 9]
    for i, w in enumerate(hoq_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    chart = BarChart()
    chart.type = "col"
    chart.title = "Technical Requirements Importance Score (36 WHATs × 20 HOWs)"
    chart.y_axis.title = "Importance Score (SUMPRODUCT)"
    chart.x_axis.title = "Technical Requirement (HOW-01 to HOW-20)"
    data = Reference(ws, min_col=4, min_row=71, max_row=91)
    cats = Reference(ws, min_col=1, min_row=72, max_row=91)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 28
    chart.height = 12
    ws.add_chart(chart, "I70")

    try:
        wb.save(out_path)
        print(f"Saved: {out_path}")
        return out_path
    except PermissionError:
        alt_path = out_path.replace(".xlsx", "_Updated.xlsx")
        wb.save(alt_path)
        print(f"Primary file locked by open Excel; saved to: {alt_path}")
        return alt_path


if __name__ == "__main__":
    os.makedirs("docs", exist_ok=True)
    build_stakeholder_workbook("docs/Stakeholder_Analysis.xlsx")
    build_fmea_workbook("docs/FMEA_Risk_Analysis.xlsx")
    build_hoq_workbook("docs/House_of_Quality_HOQ.xlsx")
