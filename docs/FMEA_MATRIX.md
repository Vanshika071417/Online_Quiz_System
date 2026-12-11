# Failure Mode and Effects Analysis (FMEA) Matrix
## Online Quiz System — QuizSphere Pro (BBAT104: TQM Module-Process Risk Audit)

> **Excel Workbook:** [`docs/FMEA_Risk_Analysis.xlsx`](./FMEA_Risk_Analysis.xlsx) (with live `RPN = S × O × D` formulas, Module Summary `COUNTIF`/`AVERAGEIF` aggregations, and clustered RPN reduction chart)

**Scale Definitions (1 to 10 Scale):**
* **Severity (S):** 1 (Negligible effect) to 10 (Critical failure / total loss of exam data).
* **Occurrence (O):** 1 (Extremely unlikely) to 10 (Inevitably frequent).
* **Detection (D):** 1 (Certain detection before user impact) to 10 (Undetectable defect).
* **Risk Priority Number (RPN):** $RPN = S \times O \times D$ (Range: 1 to 1000). Failure modes with $RPN \ge 100$ receive mandatory mitigation; target post-mitigation threshold is $RPN < 50$.

---

## 1. Module-Process FMEA Risk & Mitigation Matrix (14 Failure Modes across M1–M9)

| ID | Module | Sub-Process | Potential Failure Mode | S | O | D | Initial RPN | Mitigation / Poka-Yoke Implemented | Rev S | Rev O | Rev D | Revised RPN | Reduction |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **FM-01** | M1: Identity & Auth | Role Login & ID Assignment | Unauthorized cross-role access or missing member ID | 8 | 4 | 5 | **160** | RBAC tab isolation + auto `STU/TCH/ADM-XXXX` IDs on login/register | 6 | 1 | 2 | **12** | **-92.5%** |
| **FM-02** | M1: Identity & Auth | Credential Validation | Blank inputs or case mismatches cause session error | 7 | 5 | 4 | **140** | Poka-Yoke trim/blank validator, role selector guard & safe error alert | 5 | 1 | 2 | **10** | **-92.9%** |
| **FM-03** | M2: Examiner Studio & AI | Manual Quiz Authoring | Blank prompt, <4 choices, or missing answer key | 7 | 5 | 5 | **175** | Poka-Yoke dialog blocks publish until prompt, 4 options & key radio set | 7 | 1 | 3 | **21** | **-88.0%** |
| **FM-04** | M2: Examiner Studio & AI | AI Syllabus Synthesis | Network outage or timeout breaks AI generation | 6 | 5 | 4 | **120** | Deterministic offline topic synthesizer + strict MCQ JSON schema check | 5 | 2 | 2 | **20** | **-83.3%** |
| **FM-05** | M3: Timed Quiz Scheduling | Live Window Enforcement | Attempt before Go-Live or submission after End-At | 8 | 5 | 5 | **200** | Optional `liveFrom`/`liveUntil` badges (Upcoming/Live/Ended) + timer cap | 6 | 1 | 2 | **12** | **-94.0%** |
| **FM-06** | M4: Student Arena & QR | Code & QR Quiz Joining | Join code casing/space typo or unreadable QR link | 6 | 6 | 4 | **144** | Auto uppercase/trim + Web/Desktop `Scan QR` (Camera, QR Image & Link) | 4 | 2 | 2 | **16** | **-88.9%** |
| **FM-07** | M4: Student Arena & QR | Mobile Web View & Focus Mode | Clipped action buttons or overflow on 360px mobile | 7 | 6 | 4 | **168** | Mobile CSS breakpoints (`360/390px`), bottom-sheet modals & Focus Mode | 5 | 1 | 2 | **10** | **-94.0%** |
| **FM-08** | M5: Anti-Cheat Proctoring | Focus & Visibility Tracking | Student switches browser tabs/windows undetected | 8 | 6 | 7 | **336** | `visibilitychange` + OS `<FocusOut>` hooks log violations in real time | 6 | 2 | 4 | **48** | **-85.7%** |
| **FM-09** | M6: Auto-Grading & Scorecard | Submission & Scoring Lock | Confirm & Submit hangs or duplicates attempt | 6 | 4 | 4 | **96** | $O(1)$ key dictionary (~25ms), instant modal close & idempotent lock | 5 | 1 | 2 | **10** | **-89.6%** |
| **FM-10** | M6: Auto-Grading & Scorecard | Network Drop Recovery | Wi-Fi disconnect or refresh wipes exam progress | 9 | 5 | 6 | **270** | Incremental `localStorage` / SQLite answer autosave & reopen recovery | 6 | 2 | 3 | **36** | **-86.7%** |
| **FM-11** | M7: Classroom Groups & Chat | Group Codes & In-Chat Quizzes | Wrong student joins group or misses quiz link | 7 | 4 | 5 | **140** | Unique `GRP-XXXX` codes, Group QR, pinned notices, polls & 1-click Launch | 5 | 1 | 3 | **15** | **-89.3%** |
| **FM-12** | M8: Firebase Cloud Sync | Bidirectional Cloud Persistence | Stale cache overwrites live Firebase records | 8 | 5 | 5 | **200** | ID/timestamp RTDB merge sync across 5 nodes + Admin-only Cloud Settings | 6 | 2 | 2 | **24** | **-88.0%** |
| **FM-13** | M9: Admin & DB Persistence | SQLite Atomicity & Snapshots | Concurrent SQLite writes lock or corrupt DB | 10 | 3 | 5 | **150** | ACID atomic DB commits + automated timestamped backups in `backups/` | 10 | 1 | 3 | **30** | **-80.0%** |
| **FM-14** | M9: Admin & DB Persistence | Gradebook & Audit Exports | CSV drops question breakdown or corrupts UTF-8 | 6 | 4 | 4 | **96** | RFC-4180 escaped CSVs (Marks, Attempted, Wrong/Skipped) + Breakdown | 4 | 1 | 2 | **8** | **-91.7%** |

---

## 2. Overall FMEA Risk Reduction Summary
* **Total Failure Modes Audited:** 14 across all 9 system modules (`M1`–`M9`)
* **Average Initial RPN:** **171.1** (Peak: **336** in `M5: Anti-Cheat Proctoring`)
* **Average Revised RPN:** **19.4** (Peak: **48** — 100% below the critical threshold of 50)
* **Overall Portfolio RPN Reduction:** **-88.6%**
