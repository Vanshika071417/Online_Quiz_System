"""
Generate Review 3 & Review 4 TQM Excel Deliverables for Online Quiz System (QuizSphere Pro):
1. docs/Stakeholder_Analysis.xlsx  (Stakeholder Register + Power-Interest Summary & Chart)
2. docs/FMEA_Risk_Analysis.xlsx    (Module-Mapped FMEA w/ RPN formulas + Module Summary & Chart + Scales)
3. docs/House_of_Quality_HOQ.xlsx  (Full QFD House of Quality Matrix w/ Roof, SUMPRODUCT, Benchmark & Chart)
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


def build_stakeholder_workbook(out_path):
    wb = openpyxl.Workbook()

    # --- Sheet 1: Exact 11-column VOC -> Process -> Module -> SRS -> DB -> Poka-Yoke -> TQM KPI template ---
    ws_voc = wb.active
    ws_voc.title = "Online Quiz System-VOC-SRS"
    ws_voc.views.sheetView[0].showGridLines = True
    ws_voc.freeze_panes = "F2"  # frozenRows=1, frozenColumns=5 matching example template

    voc_headers = [
        "No.",
        "Stakeholder / Actor",
        "Voice of Customer (VOC) – Requirements",
        "Business Processes / Activities",
        "Final Module Allocation",
        "Submodules / Functionalities",
        "Software User Role",
        "SRS / Functional Requirements",
        "Key Database Entities",
        "Controls / Poka-Yoke",
        "TQM KPI",
    ]
    ws_voc.row_dimensions[1].height = 30
    grey_hdr = PatternFill("solid", fgColor="BFBFBF")
    for idx, text in enumerate(voc_headers, 1):
        c = ws_voc.cell(row=1, column=idx, value=text)
        c.font = Font(name="Calibri", size=10, bold=True, color="000000")
        c.fill = grey_hdr
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = GRID_BORDER

    voc_rows = [
        (1, "Student / Candidate", "Find assigned or public quizzes easily and verify availability before starting",
         "Quiz discovery, keyword search, schedule window check",
         "M01 – Quiz Discovery & Candidate Arena",
         "Search quiz bar, category tags, Upcoming / Live Now / Ended badges, duration & pass threshold preview",
         "Student",
         "FR-01: Search and filter published quizzes and view active live window status",
         "Quiz, Quiz_Version, Attempt",
         "Hide draft/archived items; prevent starting quiz outside liveFrom / liveUntil window",
         "Search response time; schedule adherence rate"),
        (2, "Student / Candidate", "Join a class quiz or classroom group quickly on mobile or desktop without typos",
         "Code normalization, QR scanning, deep-link routing",
         "M02 – Join Code & Scan QR Router",
         "6-character Join Code input, Scan QR modal/dialog (Live Camera, QR Image upload, pasted URL), ?code / ?group deep-links",
         "Student",
         "FR-02: Resolve normalized uppercase Join Codes or decoded Quiz/Group QR payloads",
         "Quiz, Classroom_Group, User",
         "Auto uppercase & whitespace trim; validate code format before launch",
         "QR / code join turnaround time; invalid-code error rate"),
        (3, "Student / Candidate", "Take exams cleanly on mobile Chrome or desktop without clutter or accidental taps",
         "Responsive exam delivery, question palette navigation, focus toggle",
         "M01 – Quiz Discovery & Candidate Arena",
         "360px/390px mobile breakpoints, question palette, review flag, distraction-free Focus Mode, bottom-sheet modals",
         "Student",
         "FR-03: Deliver timed MCQ assessment across Web PWA & Desktop UI cleanly",
         "Quiz, Attempt, Quiz_Attempt_State",
         "Prevent horizontal overflow; confirm dialog before final submission",
         "Mobile viewport fit (0px overflow target); task completion rate"),
        (4, "Student / Candidate", "Never lose answers if Wi-Fi drops, browser refreshes, or submit modal lags",
         "Incremental answer autosave, atomic submit lock, crash recovery",
         "M03 – Auto-Grading & Attempt Ledger",
         "Local cache + SQLite incremental save, Confirm & Submit lock, instant O(1) grading, Attempt Ledger update",
         "Student",
         "FR-04: Persist in-progress selections and record final graded attempts atomically",
         "Attempt, Attempt_Answer, Audit_Log",
         "Prevent duplicate submit clicks; reopen recovery from local/SQLite cache",
         "Unrecorded submission count (Target: 0); grading turnaround (<250ms target)"),
        (5, "Student / Candidate", "Receive instant scores, answer explanations, and track past attempt history",
         "Automated scoring, scorecard rendering, achievement verification",
         "M03 – Auto-Grading & Attempt Ledger",
         "Score %, Marks Scored, Questions Attempted/Wrong/Skipped, Answer Review explanations, Leaderboard & printable scorecard",
         "Student",
         "FR-05: Compute score breakdown and display question-by-question review immediately on submit",
         "Attempt, Grade, Quiz",
         "Reconcile Total Questions = Correct + Wrong + Skipped; lock answers post-submit",
         "Grading key-match verification (7/7 test target); scorecard latency"),
        (6, "Student / Candidate", "Stay connected with class peers, receive teacher notices, and join live polls/quizzes",
         "Classroom group messaging, pinned notices, in-chat poll voting",
         "M04 – Classroom Groups, Chat & Polls",
         "GRP-XXXX group join, unique STU-XXXX member identity badge, live chat stream, pinned announcements, 1-click Start Group Quiz",
         "Student",
         "FR-06: Participate in classroom group chat, vote in polls, and launch in-chat quizzes",
         "Classroom_Group, Group_Member, Group_Message, Poll",
         "Validate GRP-XXXX code membership; prevent cross-group unauthorized posting",
         "Group join success rate; poll & chat sync delay"),
        (7, "Faculty / Teacher", "Author structured quizzes manually or synthesize MCQs fast without broken questions",
         "Manual quiz authoring, AI syllabus question synthesis, validation",
         "M05 – Examiner Studio & AI Generator",
         "Multi-question Create/Edit/Delete, AI Topic/Difficulty/Count (3/5/8) generator with offline fallback, printable quiz paper",
         "Faculty / Teacher",
         "FR-07: Create, edit, and validate MCQs manually or via AI syllabus generator",
         "Quiz, Quiz_Version, Audit_Log",
         "Poka-Yoke guard blocks publish unless prompt, 4 options, and answer key are present",
         "Malformed quiz publish rate (Target: 0); quiz authoring time"),
        (8, "Faculty / Teacher", "Optionally control when a quiz automatically goes live and stops accepting entries",
         "Exam window scheduling, live badge transition, timer capping",
         "M06 – Timed Quiz Scheduler",
         "Optional liveFrom (Go Live At) & liveUntil (End At) inputs in Studio & Group quick-create, auto countdown cap & auto-submit",
         "Faculty / Teacher",
         "FR-08: Enforce optional quiz availability windows and cap active attempt duration",
         "Quiz, Attempt, Audit_Log",
         "Verify liveFrom < liveUntil when both set; compute remaining = min(duration, liveUntil - now)",
         "Early/late unauthorized entry count (Target: 0)"),
        (9, "Faculty / Teacher", "Distribute quizzes quickly to classes or specific students via code, QR, or chat",
         "QR generation, class group broadcasting, notice pinning",
         "M04 – Classroom Groups, Chat & Polls",
         "Per-quiz QR modal/PNG export (optional ?student= tag), Group QR invite, 1-click Launch Quiz in group chat",
         "Faculty / Teacher",
         "FR-09: Generate scannable Quiz/Group QR codes and publish directly to classroom groups",
         "Quiz, Classroom_Group, Group_Message",
         "Unique join_code & group_code generation; URL-encoded student deep-link",
         "Quiz distribution setup time; QR decode success rate"),
        (10, "Faculty / Teacher", "Review detailed student marks, skipped counts, per-question weakness, and export grades",
         "Gradebook inspection, question breakdown drill-down, CSV export",
         "M07 – Gradebook, Analytics & Exports",
         "Class Gradebook table (Marks, Attempted, Wrong/Skipped), Question Breakdown modal, RFC-4180 CSV export",
         "Faculty / Teacher",
         "FR-10: Display attempt breakdowns per student/question and export gradebook CSVs",
         "Attempt, Quiz, Audit_Log",
         "Escape CSV fields properly; isolate teacher-only studio from Admin Cloud controls",
         "Report generation time; reconciliation match with ledger"),
        (11, "Exam Proctor / Invigilator", "Detect and log when students leave the exam window or switch browser tabs",
         "Focus tracking, violation alerting, flagged-attempt review",
         "M08 – Anti-Cheat Proctoring Hub",
         "Window visibilitychange & OS FocusOut listeners, real-time warning banner, violation tally saved to attempt & Gradebook",
         "Proctor / Faculty",
         "FR-11: Capture window blur / tab-switch events with timestamps and flag high-violation attempts",
         "Attempt, Audit_Log, User",
         "Auto-increment immutable cheat_violations counter; flag ≥3 violations for faculty review",
         "Focus-event capture rate; flagged attempt closure time"),
        (12, "Course / Batch Coordinator", "Organize batches cleanly with unique Student/Teacher IDs and announcement channels",
         "Member ID provisioning, classroom group management, batch polls",
         "M04 – Classroom Groups, Chat & Polls",
         "Deterministic STU-XXXX / TCH-XXXX / ADM-XXXX IDs on login/register, group roster, pinned notices & quick polls",
         "Coordinator / Faculty",
         "FR-12: Provision unique role-prefixed member IDs and manage classroom group spaces",
         "User, Classroom_Group, Group_Member",
         "Enforce unique ID assignment per user role; restrict quiz creation actions to TCH/ADM",
         "Batch onboarding time; duplicate member ID incidents"),
        (13, "Academic HOD / Dept Chair", "Monitor course pass rates, exam integrity trends, and question-level fairness",
         "Department KPI review, violation rate monitoring, term reporting",
         "M07 – Gradebook, Analytics & Exports",
         "Platform pass-rate KPIs, score distribution analytics, candidate scorecard drill-down modal, Gradebook audit exports",
         "HOD / Admin",
         "FR-13: Generate consolidated pass-rate, violation-rate, and assessment analytics",
         "Quiz, Attempt, User, Audit_Log",
         "Reconcile KPI aggregates directly against committed Attempt Ledger rows",
         "Pass rate variance; unresolved integrity appeal count"),
        (14, "IT & Cloud Ops (Firebase/Pages)", "Keep static Web PWA and desktop clients synchronized reliably via Firebase RTDB",
         "Bidirectional RTDB sync, service worker cache control, connectivity checks",
         "M09 – Cloud Sync & Platform Governance",
         "Offline-first bidirectional sync for quizzes, attempts, users, groups & group_messages; pure-stdlib Python RTDB client; sw.js v17",
         "IT Ops / Admin",
         "FR-14: Synchronize local Web/Desktop stores with Firebase RTDB asynchronously via merge",
         "Quiz, Attempt, User, Classroom_Group, Group_Message",
         "Merge by record ID/timestamp (never naive overwrite); test-connection diagnostic action",
         "RTDB sync round-trip latency (~390ms observed); sync error count"),
        (15, "TQM Faculty / QA Auditor", "Verify full process traceability from VOC & SRS to SQC charts, FMEA, HOQ & tests",
         "SQC Pareto/Fishbone generation, FMEA risk scoring, automated testing",
         "M07 – Gradebook, Analytics & Exports",
         "Pareto 80/20 & Ishikawa Fishbone generator, Stakeholder/FMEA/HOQ Excel matrices, PDCA cycle log, pytest verification",
         "QA Auditor / Reviewer",
         "FR-15: Maintain reproducible SQC charts, FMEA/HOQ records, and automated test verification",
         "Audit_Log, KPI_Record, Error_Log",
         "Require RPN = S×O×D formula linkage; target post-mitigation RPN < 50 across modules",
         "Portfolio RPN reduction (-88.6% observed); pytest pass count (7/7)"),
        (16, "System Administrator", "Control user roles, restrict Cloud Settings to Admin only, and audit all state changes",
         "User governance, RBAC enforcement, forensic audit logging",
         "M09 – Cloud Sync & Platform Governance",
         "Filterable User Governance roster, Admin-only Cloud Sync Settings popover/button, Forensic Audit Log (Txn ID, Old/New, Reason)",
         "System Administrator",
         "FR-16: Restrict Cloud Settings and roster governance to ADM roles and log key mutations",
         "User, Role, Audit_Log, System_Config",
         "Hide Cloud Sync controls from Student & Teacher; require mandatory User/Time/Action/Reason logs",
         "Unauthorized config access count (Target: 0); audit completeness"),
        (17, "System Administrator / Platform Owner", "Protect assessment databases against crashes via automated snapshots & clean exports",
         "Database backup scheduling, integrity checks, consolidated CSV exports",
         "M09 – Cloud Sync & Platform Governance",
         "Automated timestamped SQLite backups in backups/, one-click Users & Submissions RFC-4180 CSV exports, dual-platform Web/Desktop health monitoring",
         "System Administrator",
         "FR-17: Create timestamped SQLite backups and export verified CSV rosters & attempt histories",
         "Backup_Snapshot, Attempt, User, Audit_Log",
         "Validate non-empty backup snapshot creation; preserve schema migrations without wiping records",
         "Backup verification pass rate; recovery point objective (RPO)"),
    ]

    for idx, row_vals in enumerate(voc_rows, start=2):
        ws_voc.row_dimensions[idx].height = 48
        row_bg = WHITE if idx % 2 == 0 else ZEBRA_LIGHT
        for col_i, val in enumerate(row_vals, 1):
            c = ws_voc.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            if col_i == 1:
                c.fill = grey_hdr
                c.font = Font(name="Calibri", size=10, bold=True, color="000000")
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.fill = PatternFill("solid", fgColor=row_bg)
                c.font = Font(name="Calibri", size=9.5, color=NAVY_DARK, bold=(col_i in (2, 5)))
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

    voc_widths = [6, 22, 34, 28, 28, 38, 18, 34, 26, 36, 28]
    for i, w in enumerate(voc_widths, 1):
        ws_voc.column_dimensions[get_column_letter(i)].width = w

    # --- Sheet 2: Stakeholder Register (existing Register preserved intact) ---
    ws = wb.create_sheet("Stakeholder Register")
    ws.views.sheetView[0].showGridLines = True

    style_banner(
        ws, 13,
        "QuizSphere Pro (Online Quiz System) — Stakeholder Analysis & Register",
        "Course: BBAT104 TQM | System: Baseline 9 | Goal: Q20 Overall Software Quality | Presenter: Vanshika Malik | Live Site: vanshika071417.github.io/Online_Quiz_System/"
    )

    headers = [
        "ID", "Stakeholder Group", "Category", "Role in QuizSphere Pro",
        "Power\n(1-5)", "Interest\n(1-5)", "P×I\nScore", "Quadrant",
        "Key Needs / CTQ Expectations", "Pain Points Addressed",
        "Modules Used", "Engagement Strategy", "Communication Channel"
    ]
    style_header_row(ws, 4, headers)
    ws.freeze_panes = "A5"

    stakeholders = [
        ("SH-01", "Students / Candidates", "Internal", "Join timed quizzes/groups, take proctored exams, view scorecards",
         3, 5, "Zero answer loss on crash/drop; instant <250ms results; easy mobile & QR joining",
         "Submission hangs, code typos, unresponsive mobile buttons", "M1, M4, M5, M6, M7",
         "Provide clear UI guidance, instant scorecards & in-group announcements", "Student Arena, Groups Chat, QR Links"),
        ("SH-02", "Faculty / Teachers", "Internal", "Author manual/AI quizzes, schedule live windows, review gradebooks",
         5, 5, "Fast quiz creation, Poka-Yoke validation, optional live/end times, CSV & question breakdown",
         "Manual grading burden, malformed MCQs, unmonitored tab switching", "M1, M2, M3, M6, M7, M9",
         "Collaborate closely; expose Examiner Studio & Group Quick-Quiz workflows", "Examiner Studio, Group Chat, CSV Exports"),
        ("SH-03", "System Administrators", "Internal", "Govern user rosters, Firebase cloud sync, DB backups & audit logs",
         5, 5, "RBAC separation, Admin-only Cloud Sync controls, automated DB snapshots, telemetry",
         "Accidental teacher/student sync tampering, single-point DB corruption", "M1, M8, M9",
         "Full system control & direct escalation alerts on DB/sync issues", "Platform Admin Console, Cloud Settings, Audit CSV"),
        ("SH-04", "Academic HOD / Dept Chair", "Internal", "Approve assessment policy, monitor pass rates & academic integrity",
         5, 3, "Verifiable integrity metrics, zero undetected cheating, institutional gradebook compliance",
         "Inconsistent faculty grading & lack of cheat audit evidence", "M5, M6, M9",
         "Deliver concise term KPI summaries & pass/violation compliance reports", "Admin Telemetry PDF/CSV & Dept Briefings"),
        ("SH-05", "TQM Faculty / Review Panel", "External", "Evaluate BBAT104 Reviews 1-4, SRS, FMEA, HOQ & live demo quality",
         5, 4, "100% traceability from CTQ -> HOQ -> FMEA -> code + live working GitHub deployment",
         "Disjointed documentation vs actual codebase bugs", "All (M1–M9) & TQM Docs",
         "Present verified Excel matrices, PPT deck & live Web/Desktop demo", "GitHub Repo, Live Web App, Review Presentation"),
        ("SH-06", "IT & Cloud Ops (Firebase/Pages)", "External", "Host GitHub Pages PWA & Firebase Realtime Database persistence",
         4, 3, "Clean HTTPS static PWA assets, low-latency REST sync, bounded schema rules",
         "Cross-origin failures, stale service worker caches, sync payload bloat", "M4, M8",
         "Keep RTDB payload lightweight & respect cache versioning (sw.js)", "Firebase Console & GitHub Actions/Pages"),
        ("SH-07", "Exam Proctors / Invigilators", "Internal", "Monitor live examination windows & inspect cheat violation tallies",
         3, 4, "Real-time focus/visibility violation tracking & scheduled quiz closure fairness",
         "Students switching browser tabs undetected in remote/hybrid tests", "M3, M5, M6",
         "Surface clear per-attempt violation badges in Teacher Gradebook", "Live Proctor Banner & Gradebook Violation Column"),
        ("SH-08", "Course / Batch Coordinators", "Internal", "Organize student batches, classroom groups & scheduled quiz timelines",
         4, 4, "Unique STU/TCH IDs, GRP-XXXX invite codes, Group QRs, optional quiz live/end windows",
         "Batch mix-ups and unscheduled quizzes staying open indefinitely", "M1, M3, M4, M7",
         "Empower via Classroom Groups hub, pinned notices & live polls", "Groups Hub & Group QR Invites"),
        ("SH-09", "Parents / Guardians", "External", "Track student academic progress and trustworthy examination outcomes",
         2, 3, "Transparent marks, fair grading, downloadable achievement scorecards/certificates",
         "Opaque grading delays and disputes over unrecorded submissions", "M6",
         "Share verifiable printable scorecards & certificates", "Printable Scorecards & Certificates"),
        ("SH-10", "Institutional QA Auditors", "External", "Verify SQC compliance (Pareto, Fishbone, FMEA, automated tests)",
         3, 3, "Reproducible test suites, timestamped backups/, immutable quiz/attempt audit logs",
         "Missing forensic trail or unverified defect claims", "M5, M8, M9",
         "Maintain docs/ FMEA/HOQ/PDCA logs & automated pytest records", "SQC Charts, Backups & Audit CSV")
    ]

    quad_colors = {
        "Manage Closely": (RED_BG, RED_FG),
        "Keep Satisfied": (AMBER_BG, AMBER_FG),
        "Keep Informed": (BLUE_BG, BLUE_FG),
        "Monitor": (GREEN_BG, GREEN_FG),
    }

    for idx, sh in enumerate(stakeholders, start=5):
        sh_id, grp, cat, role, pwr, intr, needs, pain, mods, strat, chan = sh
        row_bg = WHITE if idx % 2 == 1 else ZEBRA_LIGHT
        ws.row_dimensions[idx].height = 42

        # Determine expected quadrant just for static color hint (value itself is formula!)
        if pwr >= 4 and intr >= 4:
            q_hint = "Manage Closely"
        elif pwr >= 4 and intr < 4:
            q_hint = "Keep Satisfied"
        elif pwr < 4 and intr >= 4:
            q_hint = "Keep Informed"
        else:
            q_hint = "Monitor"

        vals = [
            sh_id, grp, cat, role, pwr, intr,
            f"=E{idx}*F{idx}",
            f'=IF(AND(E{idx}>=4,F{idx}>=4),"Manage Closely",IF(AND(E{idx}>=4,F{idx}<4),"Keep Satisfied",IF(AND(E{idx}<4,F{idx}>=4),"Keep Informed","Monitor")))',
            needs, pain, mods, strat, chan
        ]

        for col_i, val in enumerate(vals, 1):
            c = ws.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=9.5, color="0F172A", bold=(col_i in (1, 2, 7)))
            if col_i in (1, 3, 5, 6, 7, 8):
                c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            else:
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            if col_i == 8:
                bg, fg = quad_colors[q_hint]
                c.fill = PatternFill("solid", fgColor=bg)
                c.font = Font(name="Calibri", size=9.5, bold=True, color=fg)

    # Summary Row (Row 15)
    ws.row_dimensions[15].height = 24
    sum_cells = {
        1: "TOTAL / AVG",
        2: '=COUNTA(A5:A14)&" Stakeholders"',
        5: "=ROUND(AVERAGE(E5:E14),2)",
        6: "=ROUND(AVERAGE(F5:F14),2)",
        7: "=ROUND(AVERAGE(G5:G14),2)",
    }
    for col_i in range(1, 14):
        c = ws.cell(row=15, column=col_i, value=sum_cells.get(col_i, ""))
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i in (1, 5, 6, 7) else "left", vertical="center")

    widths = [10, 25, 11, 32, 9, 9, 9, 17, 36, 30, 18, 34, 28]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # --- Sheet 2: Power-Interest Summary & Module Matrix ---
    ws2 = wb.create_sheet("Power-Interest Summary")
    ws2.views.sheetView[0].showGridLines = True
    style_banner(
        ws2, 10,
        "Power-Interest Quadrant Distribution & Stakeholder-to-Module Matrix",
        "Formula-driven summary linked to 'Stakeholder Register' (rows 5–14)"
    )

    ws2.merge_cells("A3:D3")
    sec1 = ws2.cell(row=3, column=1, value="POWER-INTEREST QUADRANT SUMMARY")
    sec1.font = Font(name="Calibri", size=11, bold=True, color=NAVY_MED)
    ws2.row_dimensions[3].height = 22

    style_header_row(ws2, 4, ["Quadrant", "Count", "% Share", "Engagement Approach"])
    quad_rows = [
        ("Manage Closely", "Co-design features, weekly review, direct studio/admin controls"),
        ("Keep Satisfied", "Executive KPI briefs, strict SLA/reliability & policy adherence"),
        ("Keep Informed", "Clear UI cues, instant notifications, FAQ/manual onboarding"),
        ("Monitor", "Accessible reports, audit artifacts & minimal maintenance noise"),
    ]
    for r_offset, (q_name, q_desc) in enumerate(quad_rows):
        r = 5 + r_offset
        ws2.row_dimensions[r].height = 24
        bg, fg = quad_colors[q_name]
        c1 = ws2.cell(row=r, column=1, value=q_name)
        c1.fill = PatternFill("solid", fgColor=bg)
        c1.font = Font(name="Calibri", size=10, bold=True, color=fg)
        c1.alignment = Alignment(horizontal="center", vertical="center")
        c1.border = GRID_BORDER

        c2 = ws2.cell(row=r, column=2, value=f"=COUNTIF('Stakeholder Register'!$H$5:$H$14,A{r})")
        c2.alignment = Alignment(horizontal="center", vertical="center")
        c2.font = Font(name="Calibri", size=10, bold=True)
        c2.border = GRID_BORDER

        c3 = ws2.cell(row=r, column=3, value=f"=B{r}/$B$9")
        c3.number_format = "0.0%"
        c3.alignment = Alignment(horizontal="center", vertical="center")
        c3.border = GRID_BORDER

        c4 = ws2.cell(row=r, column=4, value=q_desc)
        c4.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        c4.border = GRID_BORDER

    # Total Row 9
    ws2.row_dimensions[9].height = 24
    for col_i, val in [(1, "Total Stakeholders"), (2, "=SUM(B5:B8)"), (3, "=SUM(C5:C8)"), (4, "100% Stakeholder Coverage")]:
        c = ws2.cell(row=9, column=col_i, value=val)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center" if col_i in (2, 3) else "left", vertical="center")
        if col_i == 3:
            c.number_format = "0.0%"

    # Module Interaction Matrix at Row 11
    ws2.merge_cells("A11:J11")
    sec2 = ws2.cell(row=11, column=1, value="STAKEHOLDER-TO-MODULE (M1–M9) INTERACTION MATRIX")
    sec2.font = Font(name="Calibri", size=11, bold=True, color=NAVY_MED)
    ws2.row_dimensions[11].height = 22

    mod_headers = [
        "Stakeholder Group", "M1 Auth\n& IDs", "M2 Studio\n& AI", "M3 Timed\nSchedule",
        "M4 Arena\n& Scan QR", "M5 Anti-\nCheat", "M6 Auto-\nGrading", "M7 Class\nGroups",
        "M8 Cloud\nSync", "M9 Admin\n& Audit"
    ]
    style_header_row(ws2, 12, mod_headers)

    # Interaction codes: Primary (P), Secondary (S), Oversight (O), "-"
    interactions = [
        ("P", "-", "S", "P", "S", "P", "P", "S", "-"),  # Students
        ("P", "P", "P", "S", "O", "P", "P", "S", "S"),  # Faculty
        ("P", "O", "O", "O", "O", "O", "O", "P", "P"),  # Admin
        ("-", "O", "O", "-", "O", "O", "-", "-", "O"),  # HOD
        ("O", "O", "O", "O", "O", "O", "O", "O", "O"),  # TQM Panel
        ("-", "-", "-", "S", "-", "-", "S", "P", "-"),  # IT/Cloud
        ("-", "-", "S", "-", "P", "S", "-", "-", "O"),  # Proctors
        ("S", "S", "P", "S", "-", "-", "P", "-", "-"),  # Coordinators
        ("-", "-", "-", "-", "-", "S", "-", "-", "-"),  # Parents
        ("-", "-", "-", "-", "O", "O", "-", "O", "P"),  # QA Auditors
    ]
    badge_map = {
        "P": (BLUE_BG, BLUE_FG, "Primary"),
        "S": (GREEN_BG, GREEN_FG, "Secondary"),
        "O": (PURPLE_BG, PURPLE_FG, "Oversight"),
        "-": (ZEBRA_LIGHT, "94A3B8", "—"),
    }
    for idx, row_vals in enumerate(interactions):
        r = 13 + idx
        src_r = 5 + idx
        ws2.row_dimensions[r].height = 22
        c_name = ws2.cell(row=r, column=1, value=f"='Stakeholder Register'!B{src_r}")
        c_name.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
        c_name.border = GRID_BORDER
        c_name.alignment = Alignment(horizontal="left", vertical="center")
        for m_i, code in enumerate(row_vals, 2):
            bg, fg, lbl = badge_map[code]
            cm = ws2.cell(row=r, column=m_i, value=lbl)
            cm.fill = PatternFill("solid", fgColor=bg)
            cm.font = Font(name="Calibri", size=9, bold=(code != "-"), color=fg)
            cm.alignment = Alignment(horizontal="center", vertical="center")
            cm.border = GRID_BORDER

    ws2_widths = [28, 12, 12, 12, 12, 12, 12, 12, 12, 12]
    for i, w in enumerate(ws2_widths, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    # Chart on Power-Interest Summary
    chart = BarChart()
    chart.type = "col"
    chart.title = "Stakeholders by Power-Interest Quadrant"
    chart.y_axis.title = "Count"
    chart.x_axis.title = "Quadrant"
    data = Reference(ws2, min_col=2, min_row=4, max_row=8)
    cats = Reference(ws2, min_col=1, min_row=5, max_row=8)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 14
    chart.height = 6.5
    ws2.add_chart(chart, "F3")

    wb.save(out_path)
    print(f"Saved: {out_path}")


def build_fmea_workbook(out_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Module-Process FMEA"
    ws.views.sheetView[0].showGridLines = True

    style_banner(
        ws, 20,
        "QuizSphere Pro — Module-Mapped Failure Mode & Effects Analysis (FMEA)",
        "RPN = Severity (S) × Occurrence (O) × Detection (D) | Mandatory Mitigation Threshold: Initial RPN ≥ 100 | Target Post-Mitigation RPN < 50"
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
         "Unhandled write contention without atomic transactions or backups",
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
        ws.row_dimensions[idx].height = 44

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

    # Row 19: Averages Row; Row 20: Max / Totals Row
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

    widths = [9, 24, 22, 30, 30, 28, 22, 5, 5, 5, 9, 10, 36, 5.5, 5.5, 5.5, 9, 10, 9, 10]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # --- Sheet 2: Module Risk Summary ---
    ws2 = wb.create_sheet("Module Risk Summary")
    ws2.views.sheetView[0].showGridLines = True
    style_banner(
        ws2, 8,
        "Module-Level RPN Summary & Risk Reduction Analytics",
        "All metrics dynamically aggregated via COUNTIF / SUMIF / AVERAGEIF from 'Module-Process FMEA'"
    )

    sum_headers = [
        "Module", "Mapped\nFailures", "Total Initial\nRPN", "Avg Initial\nRPN",
        "Total Revised\nRPN", "Avg Revised\nRPN", "RPN\nReduction %", "Threshold\n(<50 RPN)"
    ]
    style_header_row(ws2, 4, sum_headers)
    ws2.freeze_panes = "A5"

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
    for idx, mod_name in enumerate(modules, start=5):
        ws2.row_dimensions[idx].height = 24
        row_bg = WHITE if idx % 2 == 1 else ZEBRA_LIGHT
        row_vals = [
            mod_name,
            f"=COUNTIF('Module-Process FMEA'!$B$5:$B$18,A{idx})",
            f"=SUMIF('Module-Process FMEA'!$B$5:$B$18,A{idx},'Module-Process FMEA'!$K$5:$K$18)",
            f"=ROUND(AVERAGEIF('Module-Process FMEA'!$B$5:$B$18,A{idx},'Module-Process FMEA'!$K$5:$K$18),1)",
            f"=SUMIF('Module-Process FMEA'!$B$5:$B$18,A{idx},'Module-Process FMEA'!$Q$5:$Q$18)",
            f"=ROUND(AVERAGEIF('Module-Process FMEA'!$B$5:$B$18,A{idx},'Module-Process FMEA'!$Q$5:$Q$18),1)",
            f"=ROUND((D{idx}-F{idx})/D{idx}*100,1)",
            f'=IF(F{idx}<50,"PASS (<50)","REVIEW")',
        ]
        for col_i, val in enumerate(row_vals, 1):
            c = ws2.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=10, color=NAVY_DARK, bold=(col_i in (1, 7, 8)))
            c.alignment = Alignment(horizontal="left" if col_i == 1 else "center", vertical="center")
            if col_i == 7:
                c.number_format = '0.0"%"'
                c.fill = PatternFill("solid", fgColor=GREEN_BG)
                c.font = Font(name="Calibri", size=10, bold=True, color=GREEN_FG)
            elif col_i == 8:
                c.fill = PatternFill("solid", fgColor=BLUE_BG)
                c.font = Font(name="Calibri", size=10, bold=True, color=BLUE_FG)

    ws2.row_dimensions[14].height = 24
    tot_vals = [
        "ALL MODULES TOTAL / AVG",
        "=SUM(B5:B13)", "=SUM(C5:C13)", "=ROUND(C14/B14,1)",
        "=SUM(E5:E13)", "=ROUND(E14/B14,1)", "=ROUND((C14-E14)/C14*100,1)",
        '=IF(MAX(F5:F13)<50,"ALL PASS","REVIEW")'
    ]
    for col_i, val in enumerate(tot_vals, 1):
        c = ws2.cell(row=14, column=col_i, value=val)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="left" if col_i == 1 else "center", vertical="center")
        if col_i == 7:
            c.number_format = '0.0"%"'

    for i, w in enumerate([28, 12, 14, 14, 15, 15, 14, 14], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    # Clustered bar chart comparing Avg Initial RPN vs Avg Revised RPN
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Avg Initial RPN vs. Revised RPN by Project Module"
    chart.y_axis.title = "Risk Priority Number (RPN)"
    chart.x_axis.title = "Module"
    d_init = Reference(ws2, min_col=4, min_row=4, max_row=13)
    d_rev = Reference(ws2, min_col=6, min_row=4, max_row=13)
    cats = Reference(ws2, min_col=1, min_row=5, max_row=13)
    chart.add_data(d_init, titles_from_data=True)
    chart.add_data(d_rev, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 20
    chart.height = 10
    ws2.add_chart(chart, "A16")

    # --- Sheet 3: RPN Rating Scales ---
    ws3 = wb.create_sheet("RPN Rating Scales")
    ws3.views.sheetView[0].showGridLines = True
    style_banner(ws3, 4, "FMEA 1–10 Scoring Rubric (Severity, Occurrence & Detection)", "Standardized BBAT104 TQM Evaluation Criteria")
    style_header_row(ws3, 4, ["Score Range", "Severity (S)", "Occurrence (O)", "Detection (D)"])
    rubric = [
        ("9 – 10 (Extreme)", "Total data loss, exam failure, or undetected fraud", "Very high / daily failure (>1 in 5 runs)", "No automated check; invisible until complaint"),
        ("7 – 8 (High)", "Severe disruption blocking candidate/faculty task", "Frequent (1 in 20 runs)", "Low probability of detection before impact"),
        ("4 – 6 (Moderate)", "Noticeable delay or partial workaround required", "Occasional (1 in 100 runs)", "Moderate warning toast after minor impact"),
        ("1 – 3 (Low / Controlled)", "Minor cosmetic glitch; zero data or score impact", "Rare / prevented by Poka-Yoke (<1 in 1000)", "Automated validator/proctor blocks before harm"),
    ]
    for idx, row_r in enumerate(rubric, start=5):
        ws3.row_dimensions[idx].height = 30
        for col_i, val in enumerate(row_r, 1):
            c = ws3.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            c.font = Font(name="Calibri", size=10, bold=(col_i == 1), color=NAVY_DARK)
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    for i, w in enumerate([20, 38, 38, 38], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    wb.save(out_path)
    print(f"Saved: {out_path}")


def build_hoq_workbook(out_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "House of Quality (HOQ)"
    ws.views.sheetView[0].showGridLines = True

    style_banner(
        ws, 15,
        "QuizSphere Pro — House of Quality (QFD) Engineering Matrix",
        "Maps 10 Customer Requirements (WHATs) to 8 Technical Engineering Mechanisms (HOWs), Roof Correlations & Competitive Benchmarks"
    )

    hows = [
        ("HOW-1", "Offline-First\nFirebase RTDB Sync", "▲", "0 lost syncs; <400ms", "Live (~390ms across 5 nodes)"),
        ("HOW-2", "O(1) Auto-Grading\n& Submit Lock", "▼", "<250ms turnaround", "15–35ms atomic grading"),
        ("HOW-3", "QR Code Generator\n& Scan QR Router", "▲", "<3s join via code/QR", "1-click Quiz & Group QR"),
        ("HOW-4", "Focus / Visibility\nAnti-Cheat Engine", "▲", "100% switch capture", "100% blur/visibility logged"),
        ("HOW-5", "Optional liveFrom/\nliveUntil Scheduler", "▲", "0 premature entries", "Upcoming/Live/Ended + cap"),
        ("HOW-6", "Mobile PWA CSS\n& Focus Mode UI", "▲", "0 overflow at 360px", "Verified 360x800 & 390x844"),
        ("HOW-7", "RBAC, STU/TCH IDs\n& Admin Cloud Gate", "▲", "100% role isolation", "STU/TCH/ADM IDs + Admin lock"),
        ("HOW-8", "Automated Pytest &\nPoka-Yoke Checks", "▲", "0 malformed publishes", "7/7 tests + hard input gates"),
    ]

    # Roof section (Rows 4–11)
    ws.merge_cells("A4:C11")
    roof_title = ws.cell(
        row=4, column=1,
        value="HOQ ROOF\n(Technical Correlations)\n\n++ = Strong Synergy\n+ = Positive Support\n- = Engineering Trade-off"
    )
    roof_title.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
    roof_title.fill = PatternFill("solid", fgColor=BLUE_BG)
    roof_title.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Upper-triangle correlation map (1-indexed i < j)
    corr_pairs = {
        (1, 2): "+", (1, 3): "+", (1, 5): "+", (1, 6): "+", (1, 7): "++", (1, 8): "+",
        (2, 4): "+", (2, 5): "+", (2, 8): "++",
        (3, 5): "+", (3, 6): "++", (3, 7): "+",
        (4, 5): "+", (4, 6): "+", (4, 8): "+",
        (5, 7): "+", (5, 8): "+",
        (6, 7): "+", (6, 8): "+",
        (7, 8): "++",
        (1, 4): "-", (2, 6): "-",  # slight trade-offs: sync bandwidth vs background polling; rich mobile vs compute budget
    }

    for i in range(8):
        r = 4 + i
        ws.row_dimensions[r].height = 19
        lbl = ws.cell(row=r, column=4, value=f"{hows[i][0]} Correlation")
        lbl.font = Font(name="Calibri", size=9, bold=True, color=NAVY_DARK)
        lbl.fill = PatternFill("solid", fgColor="E2E8F0")
        lbl.alignment = Alignment(horizontal="right", vertical="center")
        lbl.border = GRID_BORDER
        for j in range(8):
            c = ws.cell(row=r, column=5 + j)
            c.border = GRID_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")
            if i == j:
                c.value = "■"
                c.fill = PatternFill("solid", fgColor=SLATE_HEADER)
                c.font = Font(name="Calibri", size=9, color=WHITE)
            elif i < j:
                sym = corr_pairs.get((i + 1, j + 1), "")
                c.value = sym
                if sym == "++":
                    c.fill = PatternFill("solid", fgColor=GREEN_BG)
                    c.font = Font(name="Calibri", size=9, bold=True, color=GREEN_FG)
                elif sym == "+":
                    c.fill = PatternFill("solid", fgColor=BLUE_BG)
                    c.font = Font(name="Calibri", size=9, bold=True, color=BLUE_FG)
                elif sym == "-":
                    c.fill = PatternFill("solid", fgColor=AMBER_BG)
                    c.font = Font(name="Calibri", size=9, bold=True, color=AMBER_FG)
            else:
                c.fill = PatternFill("solid", fgColor="F1F5F9")

    # Right of Roof: Legend
    ws.merge_cells("M4:O11")
    leg = ws.cell(
        row=4, column=13,
        value="RELATIONSHIP WEIGHTS\n9 = Strong (●)\n3 = Moderate (○)\n1 = Weak (△)\n\nCOMPETITIVE BENCHMARK\nScale: 1 (Poor) to 5 (Best)"
    )
    leg.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
    leg.fill = PatternFill("solid", fgColor="F8FAFC")
    leg.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Row 13: Improvement Direction
    ws.row_dimensions[13].height = 20
    ws.merge_cells("A13:D13")
    d_lbl = ws.cell(row=13, column=1, value="DIRECTION OF IMPROVEMENT (▲ Maximize | ▼ Minimize)")
    d_lbl.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
    d_lbl.fill = PatternFill("solid", fgColor=SLATE_HEADER)
    d_lbl.alignment = Alignment(horizontal="right", vertical="center")
    for j, h in enumerate(hows):
        c = ws.cell(row=13, column=5 + j, value=h[2])
        c.fill = PatternFill("solid", fgColor=SLATE_HEADER)
        c.font = Font(name="Calibri", size=10, bold=True, color="38BDF8")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = GRID_BORDER
    ws.merge_cells("M13:O13")
    cb_hdr = ws.cell(row=13, column=13, value="COMPETITIVE BENCHMARK (1–5)")
    cb_hdr.font = Font(name="Calibri", size=9, bold=True, color=WHITE)
    cb_hdr.fill = PatternFill("solid", fgColor=NAVY_MED)
    cb_hdr.alignment = Alignment(horizontal="center", vertical="center")

    # Row 14: Main Matrix Headers
    main_headers = [
        "ID", "Customer Requirements (WHATs)", "Imp.\n(1-5)", "Rel.\nWt %",
        *[f"{h[0]}\n{h[1]}" for h in hows],
        "QuizSphere\nPro", "Google\nForms", "Paper\nExam"
    ]
    style_header_row(ws, 14, main_headers)
    ws.row_dimensions[14].height = 42
    ws.freeze_panes = "E15"

    # 10 WHATs with relationship matrix values (rows 15..24) and competitive ratings
    # Matrix weights: 9, 3, 1, None
    whats = [
        ("W01", "Zero lost answers during crash or network drop", 5,      [9, 9, None, None, None, None, None, 3], 5, 3, 4),
        ("W02", "Instant, accurate grading & question breakdown", 5,     [3, 9, None, None, None, None, None, 9], 5, 4, 1),
        ("W03", "Effortless quiz & group joining (Code / Scan QR)", 4,   [3, None, 9, None, 3, 3, 3, 3],        5, 3, 1),
        ("W04", "Fair, cheat-resistant exam environment", 5,             [None, None, None, 9, 3, 1, 3, 3],     5, 2, 4),
        ("W05", "Flexible optional Go-Live & End-At scheduling", 4,      [3, 3, None, 3, 9, None, None, 3],     5, 2, 3),
        ("W06", "Real-time cross-device sync (Web & Desktop)", 5,        [9, None, 3, None, 3, 3, 9, 3],        5, 4, 1),
        ("W07", "Clean mobile-friendly UI & Focus Mode", 4,              [None, None, 3, 3, None, 9, None, 3],    5, 4, 2),
        ("W08", "Classroom groups, live chat & in-chat polls", 4,        [9, None, 9, None, 3, 3, 3, None],     5, 1, 2),
        ("W09", "Role-based security & unique STU/TCH/ADM IDs", 5,       [3, None, None, 3, None, None, 9, 3],   5, 2, 3),
        ("W10", "Exportable CSV gradebooks & automated DB backups", 4,   [3, 3, None, 3, None, None, 3, 9],      5, 3, 2),
    ]

    rel_styles = {
        9: (GREEN_BG, GREEN_FG),
        3: (BLUE_BG, BLUE_FG),
        1: (AMBER_BG, AMBER_FG),
    }

    for idx, (wid, wtext, imp, rels, qs_b, gf_b, pp_b) in enumerate(whats, start=15):
        ws.row_dimensions[idx].height = 28
        row_bg = WHITE if idx % 2 == 1 else ZEBRA_LIGHT
        row_fixed = [wid, wtext, imp, f"=C{idx}/$C$25"]
        for col_i, val in enumerate(row_fixed, 1):
            c = ws.cell(row=idx, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=9.5, color=NAVY_DARK, bold=(col_i in (1, 3)))
            c.alignment = Alignment(horizontal="left" if col_i == 2 else "center", vertical="center", wrap_text=True)
            if col_i == 4:
                c.number_format = "0.0%"

        for j, rval in enumerate(rels):
            c = ws.cell(row=idx, column=5 + j, value=rval)
            c.border = GRID_BORDER
            c.alignment = Alignment(horizontal="center", vertical="center")
            if rval in rel_styles:
                bg, fg = rel_styles[rval]
                c.fill = PatternFill("solid", fgColor=bg)
                c.font = Font(name="Calibri", size=10, bold=True, color=fg)
            else:
                c.fill = PatternFill("solid", fgColor=row_bg)

        for b_off, bval in enumerate([qs_b, gf_b, pp_b]):
            cb = ws.cell(row=idx, column=13 + b_off, value=bval)
            cb.border = GRID_BORDER
            cb.alignment = Alignment(horizontal="center", vertical="center")
            cb.font = Font(name="Calibri", size=10, bold=(b_off == 0), color=GREEN_FG if b_off == 0 else NAVY_DARK)
            cb.fill = PatternFill("solid", fgColor=GREEN_BG if b_off == 0 else row_bg)

    # Row 25: Totals / Avg Benchmark
    ws.row_dimensions[25].height = 24
    for col_i in range(1, 16):
        c = ws.cell(row=25, column=col_i)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(row=25, column=2, value="TOTAL CUSTOMER WEIGHT / AVG BENCHMARK").alignment = Alignment(horizontal="right", vertical="center")
    ws.cell(row=25, column=3, value="=SUM(C15:C24)")
    c25d = ws.cell(row=25, column=4, value="=SUM(D15:D24)")
    c25d.number_format = "0.0%"
    for b_col in ("M", "N", "O"):
        cb = ws[f"{b_col}25"]
        cb.value = f"=ROUND(AVERAGE({b_col}15:{b_col}24),2)"

    # Row 26: Raw Technical Importance (=SUMPRODUCT)
    # Row 27: Relative Technical Weight %
    # Row 28: Priority Rank
    # Row 29: Engineering Target
    # Row 30: Achieved Status
    calc_rows = [
        (26, "TECHNICAL IMPORTANCE SCORE (SUMPRODUCT)", "0"),
        (27, "RELATIVE TECHNICAL IMPORTANCE %", "0.0%"),
        (28, "PRIORITY RANK (1 = HIGHEST)", "0"),
        (29, "ENGINEERING TARGET SPECIFICATION", None),
        (30, "ACHIEVED RESULT (v4.13 LIVE)", None),
    ]
    for r_num, r_lbl, num_fmt in calc_rows:
        ws.row_dimensions[r_num].height = 26 if r_num < 29 else 34
        ws.merge_cells(start_row=r_num, start_column=1, end_row=r_num, end_column=4)
        lc = ws.cell(row=r_num, column=1, value=r_lbl)
        lc.font = Font(name="Calibri", size=9.5, bold=True, color=WHITE if r_num == 28 else NAVY_DARK)
        lc.fill = PatternFill("solid", fgColor=NAVY_MED if r_num == 28 else "CBD5E1")
        lc.alignment = Alignment(horizontal="right", vertical="center")
        lc.border = HEADER_BORDER

        for j in range(8):
            col_let = get_column_letter(5 + j)
            cell = ws.cell(row=r_num, column=5 + j)
            cell.border = GRID_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if r_num == 26:
                cell.value = f"=SUMPRODUCT($C$15:$C$24,{col_let}15:{col_let}24)"
                cell.fill = PatternFill("solid", fgColor=BLUE_BG)
                cell.font = Font(name="Calibri", size=10, bold=True, color=BLUE_FG)
            elif r_num == 27:
                cell.value = f"={col_let}26/SUM($E$26:$L$26)"
                cell.number_format = num_fmt
                cell.fill = PatternFill("solid", fgColor="F8FAFC")
                cell.font = Font(name="Calibri", size=9.5, bold=True, color=NAVY_DARK)
            elif r_num == 28:
                cell.value = f"=RANK({col_let}26,$E$26:$L$26,0)"
                cell.fill = PatternFill("solid", fgColor=NAVY_MED)
                cell.font = Font(name="Calibri", size=10.5, bold=True, color=WHITE)
            elif r_num == 29:
                cell.value = hows[j][3]
                cell.fill = PatternFill("solid", fgColor=WHITE)
                cell.font = Font(name="Calibri", size=8.5, color=NAVY_DARK)
            elif r_num == 30:
                cell.value = hows[j][4]
                cell.fill = PatternFill("solid", fgColor=GREEN_BG)
                cell.font = Font(name="Calibri", size=8.5, bold=True, color=GREEN_FG)

    hoq_widths = [7, 42, 7, 8, 15, 15, 15, 15, 15, 15, 15, 15, 10, 9, 9]
    for i, w in enumerate(hoq_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # --- Sheet 2: HOQ Priorities & Benchmark ---
    ws2 = wb.create_sheet("HOQ Priorities & Benchmark")
    ws2.views.sheetView[0].showGridLines = True
    style_banner(
        ws2, 6,
        "HOQ Technical Engineering Priorities & Competitive Benchmark Summary",
        "All values formula-linked directly to 'House of Quality (HOQ)'"
    )
    style_header_row(ws2, 4, ["HOW ID", "Technical Mechanism", "Raw Importance Score", "Relative Weight %", "Priority Rank", "Achieved Result (v4.13)"])
    ws2.freeze_panes = "A5"

    for j in range(8):
        r = 5 + j
        col_let = get_column_letter(5 + j)
        ws2.row_dimensions[r].height = 24
        row_bg = WHITE if r % 2 == 1 else ZEBRA_LIGHT
        vals = [
            hows[j][0],
            hows[j][1].replace("\n", " "),
            f"='House of Quality (HOQ)'!{col_let}26",
            f"='House of Quality (HOQ)'!{col_let}27",
            f"='House of Quality (HOQ)'!{col_let}28",
            f"='House of Quality (HOQ)'!{col_let}30",
        ]
        for col_i, val in enumerate(vals, 1):
            c = ws2.cell(row=r, column=col_i, value=val)
            c.border = GRID_BORDER
            c.fill = PatternFill("solid", fgColor=row_bg)
            c.font = Font(name="Calibri", size=10, color=NAVY_DARK, bold=(col_i in (1, 3, 5)))
            c.alignment = Alignment(horizontal="center" if col_i in (1, 3, 4, 5) else "left", vertical="center")
            if col_i == 4:
                c.number_format = "0.0%"

    ws2.row_dimensions[13].height = 24
    for col_i, val in [(1, "TOTAL"), (2, "All 8 Technical Mechanisms"), (3, "=SUM(C5:C12)"), (4, "=SUM(D5:D12)")]:
        c = ws2.cell(row=13, column=col_i, value=val)
        c.fill = PatternFill("solid", fgColor="E2E8F0")
        c.font = Font(name="Calibri", size=10, bold=True, color=NAVY_DARK)
        c.border = HEADER_BORDER
        if col_i == 4:
            c.number_format = "0.0%"

    for i, w in enumerate([10, 34, 20, 18, 14, 30], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    chart = BarChart()
    chart.type = "col"
    chart.title = "Technical Requirements Importance Score (HOQ)"
    chart.y_axis.title = "Importance Score (SUMPRODUCT)"
    chart.x_axis.title = "Technical Mechanism"
    data = Reference(ws2, min_col=3, min_row=4, max_row=12)
    cats = Reference(ws2, min_col=2, min_row=5, max_row=12)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 18
    chart.height = 9
    ws2.add_chart(chart, "A15")

    wb.save(out_path)
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    os.makedirs("docs", exist_ok=True)
    build_stakeholder_workbook("docs/Stakeholder_Analysis.xlsx")
    build_fmea_workbook("docs/FMEA_Risk_Analysis.xlsx")
    build_hoq_workbook("docs/House_of_Quality_HOQ.xlsx")
