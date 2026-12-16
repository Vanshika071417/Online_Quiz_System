# Online Quiz System (QuizSphere Pro) — BBAT104 TQM Course Project

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![TQM Project](https://img.shields.io/badge/Course-BBAT104%20TQM-purple.svg)]()
[![Quality Goal](https://img.shields.io/badge/Assigned%20Goal-Q20%20Software%20Quality-success.svg)]()
[![System](https://img.shields.io/badge/Baseline%20System-9%20Online%20Quiz-cyan.svg)]()
[![ER Diagram](https://img.shields.io/badge/Schema-ER%20Diagram%20v2.0-emerald.svg)](docs/ER_DIAGRAM.md)
[![Live Website](https://img.shields.io/badge/Live%20Website-GitHub%20Pages-brightgreen.svg)](https://vanshika071417.github.io/Online_Quiz_System/)

An integrated, multi-platform examination platform engineered in Python for **Windows Desktop** and **Android Mobile / Web**, designed in compliance with **Total Quality Management (TQM)** principles and **Statistical Quality Control (SQC)** audits.

---

## 🌐 Live Website (GitHub Pages)

* **Deployed Web App:** **[https://vanshika071417.github.io/Online_Quiz_System/](https://vanshika071417.github.io/Online_Quiz_System/)**
* **Demo Credentials:**
  * **Student:** `student` / `student123`
  * **Teacher / Faculty:** `faculty` / `faculty123`
  * **Administrator:** `admin` / `admin123`
* **Mode Note:** GitHub Pages runs the offline-first PWA connected by default to **Firebase Realtime Database** (`https://quiz-40602-default-rtdb.asia-southeast1.firebasedatabase.app`) alongside `localStorage`, so quizzes, student attempts/gradebooks, registered users, and classroom group chats sync across devices. Configurable anytime via **Cloud Settings** on both Web & Desktop; for local FastAPI SQLite + WebSockets + `/api/quizzes/code/{code}/qr`, launch [server.py](server.py).

---

## 🔄 Dual-Platform Feature Parity (Web & Desktop)

Both the **Web PWA** ([index.html](index.html) + [assets/js/](assets/js/)) and the **Desktop App** ([desktop_app.py](desktop_app.py)) maintain strict **1:1 feature parity**—every new capability is added to both platforms:

| Feature Area | Web App (PWA / GitHub Pages) | Desktop App (CustomTkinter) |
|---|---|---|
| **Auth & Roles** | Sign In, Register, Student / Faculty / Admin RBAC + unique `STU-XXXX` / `TCH-XXXX` / `ADM-XXXX` IDs | Sign In, Register, Student / Faculty / Admin RBAC + unique `STU-XXXX` / `TCH-XXXX` / `ADM-XXXX` IDs |
| **Classroom Groups & Chat** | Create/join class groups (`GRP-XXXX`), Group QR, Member IDs, pinned notices, live polls, in-chat Quiz creation & 1-click Start Quiz | Create/join class groups (`GRP-XXXX`), Group QR, Member IDs, pinned notices, live polls, in-chat Quiz creation & 1-click Start Quiz |
| **Student Lobby** | Search quizzes, Leaderboard & Attempt History, join via 6-char code, QR deep-link, or **`📷 Scan QR`** (camera / QR image / link for Quizzes & Groups) | Search quizzes, Leaderboard & Attempt History, join via 6-char code or **`📷 Scan QR`** (QR image scan / pasted link for Quizzes & Groups) |
| **Live Exam & Anti-Cheat** | Timed exam, shuffle toggle, live progress bar, hotkeys, palette, review flags, blur tracking | Timed exam, shuffle toggle, live progress bar, hotkeys, palette, review flags, focus tracking |
| **Result Scorecard** | Score, Attempted count, Violations, Certificate, Answer Review | Score, Attempted count, Violations, Certificate PNG, Answer Review |
| **Quiz Studio CRUD** | Quiz search filter, Multi-question Create/Edit/Delete, Optional Live/End Schedule (`liveFrom` / `liveUntil`), Printable Question Paper, JSON Import/Export | Quiz search filter, Multi-question Create/Edit/Delete, Optional Live/End Schedule (`liveFrom` / `liveUntil`), Printable Question Paper, JSON Import/Export |
| **Timed Quiz Scheduling** | Optional Go Live At & End At windows (`🕒 Upcoming` / `🟢 Live Now` / `⛔ Ended`), auto-enforced start & auto-submit timer cap | Optional Go Live At & End At windows (`🕒 Upcoming` / `🟢 Live Now` / `⛔ Ended`), auto-enforced start & auto-submit timer cap |
| **Firebase Cloud Sync** | Real-time bidirectional sync (quizzes, attempts, users, groups & chat) via [firebase-config.js](assets/js/firebase-config.js) + Cloud Settings (`Test`, `Sync Now`) | Real-time bidirectional sync via [firebase_sync.py](firebase_sync.py) + navbar `☁️ Cloud` Settings dialog (`Test`, `Sync Now`) |
| **AI Quiz Generator** | Topic, Difficulty & Count (`3`/`5`/`8`) with offline fallback | Topic, Difficulty & Count (`3`/`5`/`8`) with offline fallback |
| **QR Code Sharing** | Scannable QR modal (optional student name), copy link, PNG download | Scannable QR dialog (optional student name), copy link, PNG save |
| **Teacher Gradebook** | Marks Scored, Attempted, Question Breakdown modal, CSV & JSON Backup | Marks Scored, Attempted, Question Breakdown dialog, CSV & DB Snapshot |
| **Admin Control Center** | KPIs, User Governance, Quiz Analytics, Audit Trail + CSV Exports | KPIs, User Governance, Quiz Telemetry, Audit Log + CSV Exports |

---

## 📌 Academic Project Allotment Details

* **Course Code & Title:** BBAT104: Fundamentals of TQM
* **Academic Session:** 2026–27 | Max Assessment: 70 Raw Marks
* **Assigned Baseline System:** **Digit 9 — Online Quiz System**
* **Core TQM Mandate:** *Ensure zero latency during submissions & auto-grading*
* **Assigned Quality Goal (Q01–Q20):** **Q20 — Overall Software Quality**
* **Implemented Q20 Features:**
  1. **Multi-Role Dashboards:** Administrator, Teacher/Faculty, and Student/Candidate workspaces.
  2. **Poka-Yoke Input Validation:** Form masking, required options checks, bounds validation.
  3. **Export Reports:** Automated CSV gradebook exports and printable achievement scorecards.
  4. **Automated Database Backups:** Automated SQLite snapshots in `backups/`.
  5. **Role Controls & Anti-Cheat:** Role-based access control (RBAC) and OS window focus tracking.
  6. **QR Code Quiz Sharing & Auto-Join:** Teachers can generate and download scannable QR codes per quiz (with optional student assignment `?code=QZ-XXXX&student=<Name>`) on both Web and Desktop (`GET /api/quizzes/code/{code}/qr`).
  7. **Detailed Teacher Gradebook:** Tracks and displays **Marks Scored**, **Questions Attempted**, **Wrong / Skipped** counts, and a **Question-by-Question Breakdown** modal (`attempted_questions`, `answers_json`), plus expanded CSV exports.
  8. **Consistent Quiz Terminology:** Unified `Quiz` labeling across search bars, filters, modals, and gradebook tables on Web and Desktop.
  9. **Optional Quiz Live/End Scheduling:** Teachers can optionally configure Go Live At (`liveFrom`) and End At (`liveUntil`) timestamps in Quiz Studio or Group Quick-Create; blank leaves the quiz always live, while scheduled quizzes enforce availability (`🕒 Upcoming`, `🟢 Live Now`, `⛔ Ended`) and cap exam timers to the closing timestamp across Web & Desktop.

---

## 🗄️ Entity-Relationship (ER) Architecture

The database architecture is designed with strict multi-tenancy, server-authoritative deadlines, immutable quiz snapshots, monotonic answer revisions, and comprehensive forensic audit logging.

### 🖼️ High-Resolution Architecture Diagram
![QuizSphere Pro Entity-Relationship Diagram](./docs/assets/er_diagram.png)

### 📊 Interactive Mermaid ER Diagram
GitHub renders the interactive schema diagram below natively:

```mermaid
erDiagram
    TENANT ||--o{ PLATFORM_USER : "provisions (1:N)"
    TENANT ||--o{ QUIZ_V2 : "owns (1:N)"
    TENANT ||--o{ ATTEMPT_V2 : "scopes (1:N)"
    TENANT ||--o{ AUDIT_EVENT_V2 : "logs (1:N)"

    PLATFORM_USER ||--o{ ATTEMPT_V2 : "submits (1:N)"
    PLATFORM_USER ||--o{ GRADE_APPEAL_V2 : "files (1:N)"

    QUIZ_V2 ||--|{ QUIZ_VERSION : "freezes into (1:N)"
    QUIZ_V2 ||--o{ ATTEMPT_V2 : "instantiates (1:N)"

    QUIZ_VERSION ||--o{ ATTEMPT_V2 : "locks snapshot (1:N)"

    ATTEMPT_V2 ||--o{ ATTEMPT_ANSWER_V2 : "records (1:N)"
    ATTEMPT_V2 ||--|| GRADE_V2 : "produces (1:1)"

    GRADE_V2 ||--o{ GRADE_FEEDBACK_V2 : "provides (1:N)"
    GRADE_V2 ||--o{ GRADE_APPEAL_V2 : "receives (1:N)"

    CORE_QUIZ ||--o{ CORE_ATTEMPT : "records (1:N)"
    CORE_USER ||--o{ CORE_ATTEMPT : "attempts (1:N)"

    TENANT {
        string id PK "Unique tenant ID (ten-xxx)"
        string name "Organization or School name"
        string domain "Optional custom domain"
        string settings_json "Tenant policy configuration"
        datetime created_at "Registration timestamp"
    }

    PLATFORM_USER {
        string id PK "Unique user ID (usr-xxx)"
        string tenant_id FK "References tenants.id"
        string username "Unique login username"
        string email "User email address"
        string hashed_password "PBKDF2/Argon2 password hash"
        string full_name "Full legal display name"
        string role "learner | instructor | grader | admin"
        string department "Academic department"
        boolean is_active "Account status flag"
        int extra_time_percent "Time accommodation (+%)"
        datetime created_at "Account creation date"
    }

    QUIZ_V2 {
        string id PK "Unique quiz ID (qz-xxx)"
        string tenant_id FK "References tenants.id"
        string title "Assessment title"
        string category "Domain / subject category"
        string join_code "Unique 6-char join pin"
        string teacher_name "Faculty author name"
        int duration_minutes "Allotted exam duration"
        int passing_score "Passing threshold percentage"
        string status "draft | published | archived"
        string current_version_id "Latest active snapshot"
        datetime created_at "Creation timestamp"
    }

    QUIZ_VERSION {
        string id PK "Unique version ID (qv-xxx)"
        string quiz_id FK "References quizzes_v2.id"
        int version_number "Monotonic version counter"
        string snapshot_json "Immutable frozen questions & keys"
        string published_by_id "Authorizing instructor ID"
        datetime published_at "Publication timestamp"
    }

    ATTEMPT_V2 {
        string id PK "Unique attempt ID (att-xxx)"
        string tenant_id FK "References tenants.id"
        string quiz_id FK "References quizzes_v2.id"
        string quiz_version_id FK "References quiz_versions.id"
        string learner_id FK "References platform_users.id"
        string learner_name "Candidate display name"
        string state "in_progress | submitted | evaluated"
        datetime started_at "Candidate start timestamp"
        datetime deadline_at "Server-authoritative deadline"
        datetime submitted_at "Final submission timestamp"
        int form_seed "Deterministic shuffling seed"
        int cheat_violations "Tab-switch / blur counter"
        string idempotency_key "Unique client submission token"
    }

    ATTEMPT_ANSWER_V2 {
        string id PK "Unique answer record (ans-xxx)"
        string attempt_id FK "References attempts_v2.id"
        string item_id "Question ID in version snapshot"
        string answer_payload_json "Selected option payload"
        int revision "Monotonic revision counter"
        string idempotency_key "Autosave idempotency key"
        datetime saved_at "Server committed timestamp"
    }

    GRADE_V2 {
        string id PK "Unique grade ID (grd-xxx)"
        string attempt_id FK "References attempts_v2.id (1:1)"
        float score "Raw score obtained"
        float total_points "Maximum attainable marks"
        float percentage "Calculated percentage"
        boolean passed "Pass or fail decision"
        string grading_policy_ver "Scoring engine version"
        string status "provisional | released | under_appeal"
        datetime released_at "Grade publication date"
        datetime created_at "Calculation timestamp"
    }

    GRADE_FEEDBACK_V2 {
        string id PK "Unique feedback ID (fb-xxx)"
        string grade_id FK "References grades_v2.id"
        string feedback_text "Instructor or auto note"
        string item_breakdown_json "Question-by-question scoring"
        datetime created_at "Creation timestamp"
    }

    GRADE_APPEAL_V2 {
        string id PK "Unique appeal ID (apl-xxx)"
        string grade_id FK "References grades_v2.id"
        string learner_id "Appealing student user ID"
        string reason "Student justification text"
        string status "pending | approved | rejected"
        string reviewer_notes "Faculty review remarks"
        datetime resolved_at "Resolution timestamp"
    }

    AUDIT_EVENT_V2 {
        string id PK "Unique audit event (aud-xxx)"
        string tenant_id "Tenant scope boundary"
        string actor_id "User performing action"
        string actor_name "Display name of actor"
        string action "ATTEMPT_START | SUBMIT | GRADE"
        string target_resource "Resource affected"
        string request_id "Correlated request UUID"
        string payload_json "Audit metadata payload"
        datetime timestamp "Immutable event timestamp"
    }

    OUTBOX_EVENT_V2 {
        string id PK "Unique outbox event (obx-xxx)"
        string event_type "ATTEMPT_SUBMITTED | GRADE_DONE"
        string aggregate_type "Attempt | Grade | Quiz"
        string aggregate_id "Target entity ID"
        string payload_json "Serialized message payload"
        string status "pending | processed | dead_letter"
        string retry_count "Delivery attempt counter"
        datetime created_at "Enqueued timestamp"
    }

    CORE_USER {
        string id PK "User ID"
        string username "Unique login username"
        string password "Hashed credentials"
        string role "Admin | Teacher | Student"
        string full_name "User full name"
        string department "Department"
        datetime created_at "Creation date"
    }

    CORE_QUIZ {
        string id PK "Quiz ID"
        string title "Quiz title"
        string category "Topic category"
        string join_code "Unique access code"
        string teacher_name "Authoring faculty"
        int duration_minutes "Time limit"
        int passing_score "Passing percentage"
        string questions_json "Serialized questions array"
    }

    CORE_ATTEMPT {
        string id PK "Attempt ID"
        string quiz_id FK "References quizzes.id"
        string candidate_name "Student name"
        int score "Raw score"
        int total_questions "Total questions"
        int attempted_questions "Questions answered"
        int percentage "Score percentage"
        int passed "Binary 1 or 0 flag"
        int cheat_violations "Window switch count"
        string answers_json "Serialized answer map"
        datetime submitted_at "Submission date"
    }
```

> 📖 **Full Data Dictionary:** For column-by-column descriptions, foreign key constraints, indexes, and ACID guarantees, refer to [`docs/ER_DIAGRAM.md`](docs/ER_DIAGRAM.md).

---

## 📁 Repository Structure & TQM Documentation Suite

```text
Online_Quiz_System/
├── docs/
│   ├── ER_DIAGRAM.md             # Complete Entity-Relationship & Data Dictionary (CO1/CO2)
│   ├── SRS_Document.md           # Master Software Requirements Specification
│   ├── SRS.md                    # Software Requirements Specification (CO1)
│   ├── SIPOC_AND_CTQ.md          # SIPOC Process Map & Critical-to-Quality Tree (CO2)
│   ├── FMEA_MATRIX.md            # Failure Mode & Effects Analysis Summary (CO2)
│   ├── Stakeholder_Analysis.xlsx # Review 3 & 4 Combined 38-Row Stakeholder (w/ HOWs) + FMEA Workbook
│   ├── FMEA_Risk_Analysis.xlsx   # Standalone Single-Sheet Module-Process FMEA w/ RPN Formulas
│   ├── House_of_Quality_HOQ.xlsx # Review 3 & 4 Single-Sheet 36×20 HOQ Matrix & Chart
│   ├── PDCA_CYCLE.md             # Plan-Do-Check-Act Continuous Improvement Log (CO3)
│   ├── USER_MANUAL.md            # Step-by-Step User Manual for all 3 roles (CO3)
│   └── assets/                   # ER Diagram, FMEA RPN Chart & HOQ Diagram PNGs
├── sqc_charts/                   # Generated Statistical Quality Control Charts
│   ├── pareto_analysis.png       # 80/20 Pareto Chart (Matplotlib)
│   └── ishikawa_fishbone.png     # Ishikawa (Fishbone) Root Cause Diagram
├── backups/                      # Automated SQLite Database Snapshots
├── reports/                      # Exported Class Gradebooks (CSV)
├── desktop_app.py                # Native Python Desktop Application (CustomTkinter)
├── server.py                     # Python FastAPI Backend & WebSocket Server
├── ai_quiz_generator.py          # AI Question Synthesizer Module
├── tqm_sqc_tools.py              # Automated SQC Chart & Backup Generator Script
├── generate_review34_excels.py   # Generator for Stakeholder, FMEA & HOQ Workbooks
├── generate_review_1_to_4_ppt.py # Generator for 25-Slide Review 1–4 PPT & Visuals
├── generate_project_report.py    # Generator for Amrapali BBAT104 TQM Project Report
├── DEMO_GUIDE.md                 # End-to-End Live Demonstration Walkthrough
├── QuizSphere_TQM_Project_Report.docx # Formal Amrapali Institute TQM Project Report
├── QuizSphere_Review_Presentation.pptx # 25-Slide Review 1–4 Presentation Deck
├── Review_1_PPT_Deck.md          # Slide-by-Slide Speaker Notes & Viva Guide
├── index.html                    # Mobile/Web PWA Quiz Client (deployed on GitHub Pages)
├── requirements.txt              # Core Python Dependencies
├── ARCHITECTURE.md               # Technical System Architecture Specification
└── README.md                     # Project Hub & Guidelines Mapping
```

---

## 🚀 Quick Start Guide

### 1. Installation
Clone the repository and install core dependencies:
```powershell
git clone https://github.com/Vanshika071417/Online_Quiz_System.git
cd Online_Quiz_System
pip install -r requirements.txt
```

### 2. Launching the Desktop Application (Primary)
```powershell
python desktop_app.py
```
> Select between **Student**, **Teacher**, and **Administrator** directly using the top-left sidebar menu.

### 3. Launching the Backend Server (Mobile / Android)
```powershell
python server.py
```
> Runs the FastAPI server on `http://localhost:8000`. Mobile users on the same network can access `http://<HOST_IP>:8000` from their Android devices.

### 4. Running TQM SQC Tools & Database Backup
```powershell
python tqm_sqc_tools.py
```
> Generates updated Pareto Charts, Fishbone Diagrams, and timestamped database backups.

---

## 📊 TQM Statistical Quality Control (SQC) Artefacts

### 1. Pareto Analysis (80/20 Rule)
* Located at: [`sqc_charts/pareto_analysis.png`](./sqc_charts/pareto_analysis.png)
* Isolates the vital 20% of causes driving 80% of student exam friction (window focus switches and join code typos).

### 2. Ishikawa (Fishbone) Diagram
* Located at: [`sqc_charts/ishikawa_fishbone.png`](./sqc_charts/ishikawa_fishbone.png)
* Maps root causes across **People**, **Process**, **Software Code**, and **Infrastructure**.

### 3. FMEA Risk Audit & RPN Reduction (Module-Process Mapped)
* Excel Workbook: [`docs/FMEA_Risk_Analysis.xlsx`](./docs/FMEA_Risk_Analysis.xlsx) | Markdown Summary: [`docs/FMEA_MATRIX.md`](./docs/FMEA_MATRIX.md)
* Maps **14 potential failure modes across all 9 project modules (`M1`–`M9`)** with live Excel `RPN = S × O × D` formulas, reducing portfolio average RPN from **171.1 → 19.4 (-88.6% reduction)**.

### 4. Review 3 & 4 TQM Deliverables
* **Formal Project Report:** [`QuizSphere_TQM_Project_Report.docx`](./QuizSphere_TQM_Project_Report.docx) — Formatted per the Amrapali Institute BBAT104 Word template (unnumbered Cover/Title pages with official logo, Roman `[I–VI]` front matter, Arabic `[1–N]` 5-chapter body, References, Abbreviations, Appendices, 5 figures & 10 tables).
* **Updated 25-Slide Presentation:** [`QuizSphere_Review_Presentation.pptx`](./QuizSphere_Review_Presentation.pptx) — Uses the editorial Warm Cream / Sage Teal theme and includes the complete 12-step workflow, Role-wise process flows (5 roles), Stakeholder-to-SRS Traceability, Attempt Ledger equations, Forensic Audit Log, all v4.13 upgrades, plus Review 3 & 4 Stakeholder, End-to-End FMEA, and HOQ slides.
* **Combined Stakeholder + FMEA Excel Workbook:** [`docs/Stakeholder_Analysis.xlsx`](./docs/Stakeholder_Analysis.xlsx) — Contains **Sheet 1 (`Stakeholder VOC-SRS-HOW`)** with **38 stakeholder rows** mapped across Modules `M01`–`M09`, all **20 Technical Requirements (`HOW-01`–`HOW-20`)**, SRS IDs, DB Entities, Poka-Yoke controls, KPIs, `IF` Power-Interest Quadrant formulas, linked FMEA IDs & same-sheet summary chart, plus **Sheet 2 (`FMEA Risk Analysis`)** embedding the complete 14-mode Module FMEA right alongside the stakeholders (`206` total formulas, `0` errors).
* **Standalone Single-Sheet FMEA Workbook:** [`docs/FMEA_Risk_Analysis.xlsx`](./docs/FMEA_Risk_Analysis.xlsx) — Consolidated single-sheet copy of the Module-Process FMEA (`M1`–`M9`, Initial vs. Revised RPN, Module Summary, RPN Rubric & clustered RPN chart).
* **House of Quality (HOQ / QFD) Excel Sheet:** [`docs/House_of_Quality_HOQ.xlsx`](./docs/House_of_Quality_HOQ.xlsx) — Consolidated **single-sheet** QFD matrix mapping **36 Customer Requests (`W01`–`W36`) × 20 Technical Requirements (`HOW-01`–`HOW-20`)** with a 20×20 Roof correlation grid, `SUMPRODUCT` importance scores (`183` formulas), same-sheet Ranked Priority Summary, embedded BarChart, and Feature-Coverage Benchmarks (`QuizSphere Pro 5.00/5.00` vs. `Google Forms 2.50/5.00` vs. `Paper Exam 1.97/5.00`).

---

## 🛡️ Key Features Checklist (Review Deliverables Mapped)

- [x] **Review 1 (Setup & SRS):** GitHub repository linked, architecture diagrams, complete ER diagram, comprehensive `docs/SRS.md`.
- [x] **Review 2 (Base System & CRUD):** Full CRUD for Quizzes, Questions, Groups & Submissions across 1:1 Web PWA & Desktop App.
- [x] **Review 3 & 4 (Stakeholders, Module FMEA, HOQ & SQC):** [`Stakeholder_Analysis.xlsx`](docs/Stakeholder_Analysis.xlsx), [`FMEA_Risk_Analysis.xlsx`](docs/FMEA_Risk_Analysis.xlsx) (14 modes mapped to M1–M9, `-88.6%` RPN), [`House_of_Quality_HOQ.xlsx`](docs/House_of_Quality_HOQ.xlsx), Pareto Analysis, Fishbone Diagram, and PDCA Cycle log.
- [x] **Presentation & Viva Defense:** 25-slide Reviews 1–4 presentation deck ([`QuizSphere_Review_Presentation.pptx`](QuizSphere_Review_Presentation.pptx)) and live GitHub Pages deployment.
- [x] **Documentation & GitHub Health:** Comprehensive User Manual, organized codebase, and live Firebase-backed repository.
