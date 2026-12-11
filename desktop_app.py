"""
Online Quiz System — Secure Multi-Platform Desktop Application (Pro 2.0)
Designed to mirror the modern web interface (QuizSphere Pro) with rich dark obsidian aesthetics,
top navigation bar, Candidate Arena, Examiner Studio, Live Exam Arena, Scorecard, and Accessibility controls.
"""

import os
import sys
import json
import time
import shutil
import random
import sqlite3
import datetime
import threading
import uuid
import mimetypes
import urllib.request
import urllib.error
from urllib.parse import quote, urlparse, parse_qs
import tkinter as tk
from tkinter import messagebox, filedialog
import customtkinter as ctk
import qrcode
from PIL import Image, ImageDraw, ImageFont

from ai_quiz_generator import generate_quiz_with_ai
from firebase_sync import FirebaseCloudSync
from tqm_sqc_tools import (
    generate_pareto_chart,
    generate_fishbone_diagram,
    run_automated_db_backup,
    export_class_reports_to_csv
)

# CustomTkinter Visual Configuration (Professional Light Theme Default)
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

DB_PATH = "quiz_system.db"
BACKUPS_DIR = "backups"
REPORTS_DIR = "reports"
os.makedirs(BACKUPS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)


def decode_qr_image_file(filepath):
    """Decodes a QR code image file using OpenCV if installed, else GoQR API."""
    if not filepath or not os.path.exists(filepath):
        return False, "Selected image file was not found."

    try:
        import cv2
        img = cv2.imread(filepath)
        if img is not None:
            detector = cv2.QRCodeDetector()
            val, _, _ = detector.detectAndDecode(img)
            if val and val.strip():
                return True, val.strip()
    except Exception:
        pass

    try:
        boundary = f"----QuizSphereQR{uuid.uuid4().hex}"
        mime_type = mimetypes.guess_type(filepath)[0] or "image/png"
        filename = os.path.basename(filepath)
        with open(filepath, "rb") as f:
            file_bytes = f.read()

        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = urllib.request.Request(
            "https://api.qrserver.com/v1/read-qr-code/",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        if isinstance(payload, list) and payload:
            symbols = payload[0].get("symbol") or []
            if symbols:
                data = (symbols[0].get("data") or "").strip()
                err = symbols[0].get("error")
                if data:
                    return True, data
                if err:
                    return False, f"QR decode failed: {err}"
        return False, "No QR code detected in the selected image."
    except Exception as e:
        return False, f"QR scan failed: {e}"


def parse_schedule_dt(value):
    """Parses optional YYYY-MM-DD HH:MM or YYYY-MM-DDTHH:MM string into naive local datetime."""
    if not value or not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    normalized = raw.replace(" ", "T")
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.datetime.strptime(normalized[:19], fmt)
        except ValueError:
            continue
    try:
        dt = datetime.datetime.fromisoformat(normalized.replace("Z", ""))
        return dt.replace(tzinfo=None)
    except ValueError:
        return None


def get_quiz_schedule_status(quiz, now=None):
    """Evaluates optional liveFrom/liveUntil window and returns status metadata."""
    raw_from = (quiz.get("liveFrom") or "").strip() if isinstance(quiz, dict) else ""
    raw_until = (quiz.get("liveUntil") or "").strip() if isinstance(quiz, dict) else ""
    start_dt = parse_schedule_dt(raw_from)
    end_dt = parse_schedule_dt(raw_until)

    if not start_dt and not end_dt:
        return {
            "state": "always",
            "can_start": True,
            "badge": "",
            "detail": "Always Live",
            "start_dt": None,
            "end_dt": None,
        }

    current = now if now is not None else datetime.datetime.now()
    if start_dt and current < start_dt:
        return {
            "state": "upcoming",
            "can_start": False,
            "badge": "🕒 Upcoming",
            "detail": f"Opens {start_dt.strftime('%b %d, %H:%M')}",
            "start_dt": start_dt,
            "end_dt": end_dt,
        }
    if end_dt and current > end_dt:
        return {
            "state": "ended",
            "can_start": False,
            "badge": "⛔ Ended",
            "detail": f"Closed {end_dt.strftime('%b %d, %H:%M')}",
            "start_dt": start_dt,
            "end_dt": end_dt,
        }
    detail = f"Ends {end_dt.strftime('%b %d, %H:%M')}" if end_dt else f"Live since {start_dt.strftime('%b %d, %H:%M')}"
    return {
        "state": "live",
        "can_start": True,
        "badge": "🟢 Live Now",
        "detail": detail,
        "start_dt": start_dt,
        "end_dt": end_dt,
    }


class DatabaseManager:
    """SQLite Database Engine supporting full CRUD, Migrations, and Audit Logs."""
    def __init__(self):
        self.init_db()
        self.cloud = FirebaseCloudSync()

    def get_connection(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Quizzes Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quizzes (
                id TEXT PRIMARY KEY,
                join_code TEXT UNIQUE NOT NULL,
                teacher_name TEXT NOT NULL DEFAULT 'Prof. Alan Turing',
                title TEXT NOT NULL,
                category TEXT,
                description TEXT,
                duration_minutes INTEGER,
                passing_score INTEGER,
                tags TEXT,
                questions_json TEXT NOT NULL,
                live_from TEXT DEFAULT '',
                live_until TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Attempts Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attempts (
                id TEXT PRIMARY KEY,
                quiz_id TEXT NOT NULL,
                join_code TEXT NOT NULL,
                quiz_title TEXT NOT NULL,
                teacher_name TEXT NOT NULL,
                student_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                attempted_questions INTEGER DEFAULT 0,
                percentage INTEGER NOT NULL,
                passed INTEGER NOT NULL,
                cheat_violations INTEGER DEFAULT 0,
                answers_json TEXT DEFAULT '{}',
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
            )
        """)

        # Schema Migrations
        cursor.execute("PRAGMA table_info(quizzes)")
        quiz_cols = [c[1] for c in cursor.fetchall()]
        if "join_code" not in quiz_cols:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN join_code TEXT DEFAULT 'QZ-1001'")
        if "teacher_name" not in quiz_cols:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN teacher_name TEXT DEFAULT 'Prof. Alan Turing'")
        if "live_from" not in quiz_cols:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN live_from TEXT DEFAULT ''")
        if "live_until" not in quiz_cols:
            cursor.execute("ALTER TABLE quizzes ADD COLUMN live_until TEXT DEFAULT ''")
        cursor.execute("UPDATE quizzes SET join_code = 'QZ-1001' WHERE join_code IS NULL OR join_code = ''")

        cursor.execute("PRAGMA table_info(attempts)")
        attempt_cols = [c[1] for c in cursor.fetchall()]
        if "join_code" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN join_code TEXT DEFAULT 'QZ-1001'")
        if "teacher_name" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN teacher_name TEXT DEFAULT 'Prof. Alan Turing'")
        if "student_name" not in attempt_cols:
            if "candidate_name" in attempt_cols:
                cursor.execute("ALTER TABLE attempts ADD COLUMN student_name TEXT DEFAULT ''")
                cursor.execute("UPDATE attempts SET student_name = candidate_name WHERE student_name = ''")
            else:
                cursor.execute("ALTER TABLE attempts ADD COLUMN student_name TEXT DEFAULT 'Candidate'")
        if "attempted_questions" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN attempted_questions INTEGER DEFAULT 0")
        if "answers_json" not in attempt_cols:
            cursor.execute("ALTER TABLE attempts ADD COLUMN answers_json TEXT DEFAULT '{}'")

        conn.commit()

        # Users Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL,
                full_name TEXT NOT NULL,
                department TEXT DEFAULT 'Computer Science & Engineering',
                member_code TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("PRAGMA table_info(users)")
        user_cols = [c[1] for c in cursor.fetchall()]
        if "member_code" not in user_cols:
            cursor.execute("ALTER TABLE users ADD COLUMN member_code TEXT DEFAULT ''")
        conn.commit()

        # Seed default users if empty
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            default_users = [
                ("usr-admin", "admin", "admin123", "admin", "System Administrator", "Operations & Quality Assurance", "ADM-1001"),
                ("usr-fac-1", "faculty", "faculty123", "faculty", "Prof. Alan Turing", "Computer Science & Engineering", "TCH-1001"),
                ("usr-stu-1", "student", "student123", "student", "Alex Mercer", "B.Tech CSE - 2026", "STU-1001")
            ]
            cursor.executemany("""
                INSERT INTO users (id, username, password, role, full_name, department, member_code)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, default_users)
            conn.commit()
        else:
            cursor.execute("SELECT id, username, role, member_code FROM users")
            existing_rows = cursor.fetchall()
            used_codes = {r[3] for r in existing_rows if r[3]}
            for uid, uname, urole, mcode in existing_rows:
                if not mcode:
                    rl = (urole or "student").lower()
                    if uname == "student" and "STU-1001" not in used_codes:
                        new_code = "STU-1001"
                    elif uname == "faculty" and "TCH-1001" not in used_codes:
                        new_code = "TCH-1001"
                    elif uname == "admin" and "ADM-1001" not in used_codes:
                        new_code = "ADM-1001"
                    else:
                        prefix = "ADM" if rl == "admin" else ("TCH" if rl in ("faculty", "teacher", "examiner", "instructor") else "STU")
                        new_code = f"{prefix}-{random.randint(1002, 9999)}"
                        while new_code in used_codes:
                            new_code = f"{prefix}-{random.randint(1002, 9999)}"
                    used_codes.add(new_code)
                    cursor.execute("UPDATE users SET member_code = ? WHERE id = ?", (new_code, uid))
            conn.commit()

        # Classroom Groups / Servers Tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                subject TEXT DEFAULT 'General',
                description TEXT DEFAULT '',
                invite_code TEXT UNIQUE NOT NULL,
                teacher_id TEXT NOT NULL,
                teacher_code TEXT DEFAULT 'TCH-1001',
                teacher_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_members (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                member_code TEXT DEFAULT '',
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(group_id, user_id),
                FOREIGN KEY (group_id) REFERENCES groups(id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_messages (
                id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                sender_id TEXT NOT NULL,
                sender_code TEXT DEFAULT '',
                sender_name TEXT NOT NULL,
                sender_role TEXT NOT NULL,
                msg_type TEXT DEFAULT 'text',
                content TEXT DEFAULT '',
                quiz_id TEXT DEFAULT '',
                quiz_join_code TEXT DEFAULT '',
                quiz_title TEXT DEFAULT '',
                pinned INTEGER DEFAULT 0,
                meta_json TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES groups(id)
            )
        """)
        cursor.execute("SELECT COUNT(*) FROM groups")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO groups (id, name, subject, description, invite_code, teacher_id, teacher_code, teacher_name)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                "grp-cs101",
                "CS-101 Software Engineering Hub",
                "Software Engineering",
                "Official class server for quizzes, live announcements, and Q&A.",
                "GRP-1001",
                "usr-fac-1",
                "TCH-1001",
                "Prof. Alan Turing"
            ))
            cursor.executemany("""
                INSERT OR IGNORE INTO group_members (id, group_id, user_id, member_code, full_name, role)
                VALUES (?, ?, ?, ?, ?, ?)
            """, [
                ("gm-seed-1", "grp-cs101", "usr-fac-1", "TCH-1001", "Prof. Alan Turing", "faculty"),
                ("gm-seed-2", "grp-cs101", "usr-stu-1", "STU-1001", "Alex Mercer", "student")
            ])
            cursor.executemany("""
                INSERT INTO group_messages (id, group_id, sender_id, sender_code, sender_name, sender_role, msg_type, content, quiz_id, quiz_join_code, quiz_title, pinned, meta_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                ("gmsg-seed-1", "grp-cs101", "usr-fac-1", "TCH-1001", "Prof. Alan Turing", "faculty", "announcement",
                 "Welcome to CS-101! Share invite code GRP-1001 with classmates so everyone receives quizzes directly in this chat.",
                 "", "", "", 1, "{}"),
                ("gmsg-seed-2", "grp-cs101", "usr-fac-1", "TCH-1001", "Prof. Alan Turing", "faculty", "quiz",
                 "New Quiz Assigned! Click Start Quiz below to begin.",
                 "quiz-web-dev", "QZ-1001", "Full Stack Web & System Architecture", 0, json.dumps({"durationMinutes": 10, "questionCount": 5, "passingScore": 70}))
            ])
        conn.commit()

        # Seed initial quiz if empty
        cursor.execute("SELECT COUNT(*) FROM quizzes")
        if cursor.fetchone()[0] == 0:
            seed_q1 = [
                {
                    "id": "q1",
                    "text": "What does HTTP status code 403 Forbidden indicate?",
                    "code": None,
                    "options": [
                        "The server understood the request but refuses authorization",
                        "The requested URL resource does not exist on the server",
                        "The server encountered an unhandled internal exception",
                        "The request method is unsupported by the gateway"
                    ],
                    "correct": 0,
                    "explanation": "403 Forbidden indicates the server authenticated the request but refuses access permissions."
                },
                {
                    "id": "q2",
                    "text": "Which statement best describes the Worst-Case time complexity of searching in an unbalanced BST?",
                    "code": None,
                    "options": ["O(log N)", "O(N)", "O(1)", "O(N log N)"],
                    "correct": 1,
                    "explanation": "An unbalanced BST degenerates into a linear linked list in the worst case, yielding O(N) complexity."
                },
                {
                    "id": "q3",
                    "text": "What is the primary function of Python's '__slots__' class declaration?",
                    "code": "class Particle:\n    __slots__ = ('x', 'y')",
                    "options": [
                        "Restricts dynamic attributes and optimizes object memory footprint",
                        "Compiles the class to native machine bytecode ahead-of-time",
                        "Prevents the class from being inherited or subclassed",
                        "Automatically synchronizes object state across distributed nodes"
                    ],
                    "correct": 0,
                    "explanation": "__slots__ disables the default __dict__ instance dictionary, drastically reducing RAM overhead."
                },
                {
                    "id": "q4",
                    "text": "In Statistical Quality Control, which principle isolates the vital few causes from the trivial many?",
                    "code": None,
                    "options": [
                        "Pareto 80/20 Rule",
                        "Central Limit Theorem",
                        "Ishikawa 4M Rule",
                        "Deming Cycle"
                    ],
                    "correct": 0,
                    "explanation": "Vilfredo Pareto's 80/20 rule demonstrates that roughly 80% of defects stem from 20% of causes."
                }
            ]
            cursor.execute("""
                INSERT INTO quizzes (id, join_code, teacher_name, title, category, description, duration_minutes, passing_score, tags, questions_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                "quiz-sample-1",
                "QZ-1001",
                "Prof. Alan Turing",
                "Computer Science & System Architecture",
                "Software Engineering",
                "Baseline assessment covering algorithms, memory optimization, and web networking protocols.",
                10,
                70,
                json.dumps(["Computer Science", "Algorithms", "Core"]),
                json.dumps(seed_q1)
            ))
            conn.commit()

        conn.close()

    def get_all_quizzes(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quizzes ORDER BY created_at DESC")
        rows = cursor.fetchall()
        result = []
        for r in rows:
            keys = r.keys()
            join_code = r["join_code"] if "join_code" in keys else "QZ-1001"
            teacher_name = r["teacher_name"] if "teacher_name" in keys else "Prof. Alan Turing"
            result.append({
                "id": r["id"],
                "joinCode": join_code,
                "teacherName": teacher_name,
                "title": r["title"],
                "category": r["category"] or "General",
                "description": r["description"] or "",
                "durationMinutes": r["duration_minutes"],
                "passingScore": r["passing_score"],
                "tags": json.loads(r["tags"]) if r["tags"] else [],
                "liveFrom": r["live_from"] if "live_from" in keys and r["live_from"] else "",
                "liveUntil": r["live_until"] if "live_until" in keys and r["live_until"] else "",
                "questions": json.loads(r["questions_json"]),
                "createdAt": r["created_at"]
            })
        conn.close()
        return result

    def get_quiz_by_code(self, code):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quizzes WHERE UPPER(join_code) = UPPER(?)", (code.strip(),))
        r = cursor.fetchone()
        conn.close()
        if not r and hasattr(self, "cloud") and self.cloud.is_enabled():
            self.cloud.sync_all_with_db(self)
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM quizzes WHERE UPPER(join_code) = UPPER(?)", (code.strip(),))
            r = cursor.fetchone()
            conn.close()
        if not r:
            return None
        keys = r.keys()
        return {
            "id": r["id"],
            "joinCode": r["join_code"],
            "teacherName": r["teacher_name"],
            "title": r["title"],
            "category": r["category"] or "General",
            "description": r["description"] or "",
            "durationMinutes": r["duration_minutes"],
            "passingScore": r["passing_score"],
            "tags": json.loads(r["tags"]) if r["tags"] else [],
            "liveFrom": r["live_from"] if "live_from" in keys and r["live_from"] else "",
            "liveUntil": r["live_until"] if "live_until" in keys and r["live_until"] else "",
            "questions": json.loads(r["questions_json"]),
            "createdAt": r["created_at"]
        }

    def save_quiz(self, quiz, sync_cloud=True):
        conn = self.get_connection()
        cursor = conn.cursor()
        join_code = quiz.get("joinCode") or f"QZ-{random.randint(1000, 9999)}"
        teacher_name = quiz.get("teacherName") or "Prof. Alan Turing"
        live_from = (quiz.get("liveFrom") or "").strip()
        live_until = (quiz.get("liveUntil") or "").strip()
        cursor.execute("""
            INSERT OR REPLACE INTO quizzes (id, join_code, teacher_name, title, category, description, duration_minutes, passing_score, tags, live_from, live_until, questions_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            quiz["id"],
            join_code,
            teacher_name,
            quiz["title"],
            quiz.get("category", "General"),
            quiz.get("description", ""),
            quiz.get("durationMinutes", 10),
            quiz.get("passingScore", 70),
            json.dumps(quiz.get("tags", [])),
            live_from,
            live_until,
            json.dumps(quiz["questions"])
        ))
        conn.commit()
        conn.close()
        if sync_cloud and hasattr(self, "cloud") and self.cloud.is_enabled():
            quiz_copy = dict(quiz)
            quiz_copy["joinCode"] = join_code
            quiz_copy["teacherName"] = teacher_name
            quiz_copy["liveFrom"] = live_from
            quiz_copy["liveUntil"] = live_until
            self.cloud.push_async(self.cloud.push_quiz, quiz_copy)

    def delete_quiz(self, quiz_id, sync_cloud=True):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quizzes WHERE id = ?", (quiz_id,))
        conn.commit()
        conn.close()
        if sync_cloud and hasattr(self, "cloud") and self.cloud.is_enabled():
            self.cloud.push_async(self.cloud.delete_quiz, quiz_id)

    def record_attempt(self, attempt, sync_cloud=True):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(attempts)")
        cols = [c[1] for c in cursor.fetchall()]
        st_name = attempt.get("studentName") or attempt.get("candidateName") or "Candidate"
        attempted_q = attempt.get("attemptedQuestions")
        if attempted_q is None:
            attempted_q = len([v for v in (attempt.get("answers") or {}).values() if v is not None]) if attempt.get("answers") else attempt.get("totalQuestions", 0)
        answers_serialized = json.dumps(attempt.get("answers") or {})

        if "candidate_name" in cols:
            cursor.execute("""
                INSERT INTO attempts (id, quiz_id, join_code, quiz_title, teacher_name, student_name, candidate_name, score, total_questions, attempted_questions, percentage, passed, cheat_violations, answers_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                attempt["id"],
                attempt["quizId"],
                attempt["joinCode"],
                attempt["quizTitle"],
                attempt["teacherName"],
                st_name,
                st_name,
                attempt["score"],
                attempt["totalQuestions"],
                attempted_q,
                attempt["percentage"],
                1 if attempt["passed"] else 0,
                attempt["cheatViolations"],
                answers_serialized
            ))
        else:
            cursor.execute("""
                INSERT INTO attempts (id, quiz_id, join_code, quiz_title, teacher_name, student_name, score, total_questions, attempted_questions, percentage, passed, cheat_violations, answers_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                attempt["id"],
                attempt["quizId"],
                attempt["joinCode"],
                attempt["quizTitle"],
                attempt["teacherName"],
                st_name,
                attempt["score"],
                attempt["totalQuestions"],
                attempted_q,
                attempt["percentage"],
                1 if attempt["passed"] else 0,
                attempt["cheatViolations"],
                answers_serialized
            ))
        conn.commit()
        conn.close()
        if sync_cloud and hasattr(self, "cloud") and self.cloud.is_enabled():
            payload = dict(attempt)
            payload["studentName"] = st_name
            payload["candidateName"] = st_name
            payload["attemptedQuestions"] = attempted_q
            payload.setdefault("submittedAt", datetime.datetime.now().isoformat())
            self.cloud.push_async(self.cloud.push_attempt, payload)

    def record_attempt_if_missing(self, attempt):
        if not attempt or not attempt.get("id"):
            return
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM attempts WHERE id = ?", (attempt["id"],))
        exists = cursor.fetchone()
        if exists:
            conn.close()
            return
        cursor.execute("PRAGMA table_info(attempts)")
        cols = [c[1] for c in cursor.fetchall()]
        st_name = attempt.get("studentName") or attempt.get("candidateName") or "Candidate"
        total_q = int(attempt.get("totalQuestions", 0) or 0)
        attempted_q = attempt.get("attemptedQuestions")
        if attempted_q is None:
            attempted_q = len([v for v in (attempt.get("answers") or {}).values() if v is not None]) if attempt.get("answers") else total_q
        answers_serialized = json.dumps(attempt.get("answers") or {})
        sub_at = attempt.get("submittedAt") or datetime.datetime.now().isoformat()
        if "candidate_name" in cols:
            cursor.execute("""
                INSERT OR IGNORE INTO attempts (id, quiz_id, join_code, quiz_title, teacher_name, student_name, candidate_name, score, total_questions, attempted_questions, percentage, passed, cheat_violations, answers_json, submitted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                attempt["id"], attempt.get("quizId", ""), attempt.get("joinCode", "QZ-1001"),
                attempt.get("quizTitle", "Quiz"), attempt.get("teacherName", "Prof. Alan Turing"),
                st_name, st_name, int(attempt.get("score", 0) or 0), total_q, int(attempted_q or 0),
                int(attempt.get("percentage", 0) or 0), 1 if attempt.get("passed") else 0,
                int(attempt.get("cheatViolations", 0) or 0), answers_serialized, sub_at
            ))
        else:
            cursor.execute("""
                INSERT OR IGNORE INTO attempts (id, quiz_id, join_code, quiz_title, teacher_name, student_name, score, total_questions, attempted_questions, percentage, passed, cheat_violations, answers_json, submitted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                attempt["id"], attempt.get("quizId", ""), attempt.get("joinCode", "QZ-1001"),
                attempt.get("quizTitle", "Quiz"), attempt.get("teacherName", "Prof. Alan Turing"),
                st_name, int(attempt.get("score", 0) or 0), total_q, int(attempted_q or 0),
                int(attempt.get("percentage", 0) or 0), 1 if attempt.get("passed") else 0,
                int(attempt.get("cheatViolations", 0) or 0), answers_serialized, sub_at
            ))
        conn.commit()
        conn.close()

    def get_teacher_reports(self, teacher_name=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        if teacher_name:
            cursor.execute("SELECT * FROM attempts WHERE teacher_name = ? ORDER BY submitted_at DESC", (teacher_name,))
        else:
            cursor.execute("SELECT * FROM attempts ORDER BY submitted_at DESC")
        rows = cursor.fetchall()
        result = []
        for r in rows:
            keys = r.keys()
            student_name = r["student_name"] if "student_name" in keys else "Student"
            total_q = r["total_questions"] or 0
            raw_attempted = r["attempted_questions"] if "attempted_questions" in keys else None
            if raw_attempted is None or (raw_attempted == 0 and (r["score"] or 0) > 0):
                attempted_q = total_q
            else:
                attempted_q = int(raw_attempted)
            raw_answers = r["answers_json"] if "answers_json" in keys else "{}"
            try:
                parsed_answers = json.loads(raw_answers or "{}")
            except Exception:
                parsed_answers = {}
            result.append({
                "id": r["id"],
                "quizId": r["quiz_id"] if "quiz_id" in keys else "",
                "quizTitle": r["quiz_title"],
                "joinCode": r["join_code"] if "join_code" in keys else "QZ-1001",
                "teacherName": r["teacher_name"] if "teacher_name" in keys else "Prof. Alan Turing",
                "studentName": student_name,
                "score": r["score"],
                "totalQuestions": total_q,
                "attemptedQuestions": attempted_q,
                "unansweredQuestions": max(0, total_q - attempted_q),
                "wrongAnswers": max(0, attempted_q - (r["score"] or 0)),
                "answers": parsed_answers,
                "percentage": r["percentage"],
                "passed": bool(r["passed"]),
                "cheatViolations": r["cheat_violations"],
                "submittedAt": r["submitted_at"]
            })
        conn.close()
        return result

    def get_global_stats(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM quizzes")
        total_quizzes = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*), SUM(passed) FROM attempts")
        row = cursor.fetchone()
        total_attempts = row[0] or 0
        passed_attempts = row[1] or 0
        pass_rate = round((passed_attempts / total_attempts) * 100) if total_attempts > 0 else 0

        cursor.execute("SELECT COUNT(DISTINCT teacher_name) FROM quizzes")
        active_teachers = cursor.fetchone()[0] or 1

        cursor.execute("SELECT COUNT(DISTINCT student_name) FROM attempts")
        active_students = cursor.fetchone()[0] or 0
        conn.close()

        return {
            "totalQuizzes": total_quizzes,
            "totalAttempts": total_attempts,
            "passRate": pass_rate,
            "activeTeachers": active_teachers,
            "activeStudents": active_students
        }

    @staticmethod
    def _generate_member_code(cursor, role):
        rl = (role or "student").lower()
        prefix = "ADM" if rl == "admin" else ("TCH" if rl in ("faculty", "teacher", "examiner", "instructor") else "STU")
        for _ in range(30):
            candidate = f"{prefix}-{random.randint(1000, 9999)}"
            cursor.execute("SELECT 1 FROM users WHERE member_code = ?", (candidate,))
            if not cursor.fetchone():
                return candidate
        return f"{prefix}-{int(time.time()) % 10000}"

    def authenticate_user(self, username, password):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (username.strip(),))
        row = cursor.fetchone()
        if not row and hasattr(self, "cloud") and self.cloud.is_enabled():
            conn.close()
            self.cloud.sync_all_with_db(self)
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (username.strip(),))
            row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        if row["password"] == password.strip():
            keys = row.keys()
            member_code = row["member_code"] if "member_code" in keys and row["member_code"] else ""
            if not member_code:
                member_code = self._generate_member_code(cursor, row["role"])
                cursor.execute("UPDATE users SET member_code = ? WHERE id = ?", (member_code, row["id"]))
                conn.commit()
            conn.close()
            return {
                "id": row["id"],
                "username": row["username"],
                "role": row["role"],
                "full_name": row["full_name"],
                "department": row["department"] if "department" in keys else "General",
                "member_code": member_code
            }
        conn.close()
        return None

    def register_user(self, username, password, role, full_name, department="General"):
        username = username.strip()
        password = password.strip()
        full_name = full_name.strip()
        department = department.strip() or "General"
        if not username or not password or not full_name:
            return False, "Username, password, and full name are required."
        if len(username) < 3:
            return False, "Username must be at least 3 characters."
        if len(password) < 4:
            return False, "Password must be at least 4 characters."

        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?)", (username,))
        if cursor.fetchone():
            conn.close()
            return False, f"Username '{username}' already exists. Please choose a different username."

        user_id = f"usr-{int(time.time())}-{random.randint(100, 999)}"
        member_code = self._generate_member_code(cursor, role)
        cursor.execute("""
            INSERT INTO users (id, username, password, role, full_name, department, member_code)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, username, password, role, full_name, department, member_code))
        conn.commit()
        conn.close()

        user_payload = {
            "id": user_id,
            "username": username,
            "password": password,
            "role": role,
            "full_name": full_name,
            "department": department,
            "member_code": member_code
        }
        if hasattr(self, "cloud") and self.cloud.is_enabled():
            self.cloud.push_async(self.cloud.push_user, user_payload)

        return True, {
            "id": user_id,
            "username": username,
            "role": role,
            "full_name": full_name,
            "department": department,
            "member_code": member_code
        }

    def get_all_users_raw(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, password, role, full_name, department, member_code, created_at FROM users ORDER BY created_at ASC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def upsert_cloud_user(self, user):
        if not user or not user.get("username") or not user.get("id"):
            return
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?) OR id = ?", (user["username"].strip(), user["id"]))
        if cursor.fetchone():
            conn.close()
            return
        member_code = user.get("member_code") or self._generate_member_code(cursor, user.get("role", "student"))
        cursor.execute("""
            INSERT OR IGNORE INTO users (id, username, password, role, full_name, department, member_code)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user["id"], user["username"].strip(), user.get("password", "student123"),
            (user.get("role") or "student").lower(), user.get("full_name", user["username"]),
            user.get("department", "General"), member_code
        ))
        conn.commit()
        conn.close()

    # --- Classroom Groups / Servers CRUD ---
    def get_user_groups(self, user_id=None, role="student"):
        conn = self.get_connection()
        cursor = conn.cursor()
        if user_id and (role or "").lower() != "admin":
            cursor.execute("""
                SELECT DISTINCT g.* FROM groups g
                LEFT JOIN group_members gm ON g.id = gm.group_id
                WHERE g.teacher_id = ? OR gm.user_id = ?
                ORDER BY g.created_at DESC
            """, (user_id, user_id))
        else:
            cursor.execute("SELECT * FROM groups ORDER BY created_at DESC")
        group_rows = cursor.fetchall()
        groups = []
        for g in group_rows:
            cursor.execute("SELECT user_id, member_code, full_name, role, joined_at FROM group_members WHERE group_id = ? ORDER BY joined_at ASC", (g["id"],))
            members = [
                {
                    "userId": m["user_id"],
                    "memberCode": m["member_code"],
                    "fullName": m["full_name"],
                    "role": m["role"],
                    "joinedAt": m["joined_at"]
                }
                for m in cursor.fetchall()
            ]
            groups.append({
                "id": g["id"],
                "name": g["name"],
                "subject": g["subject"],
                "description": g["description"],
                "inviteCode": g["invite_code"],
                "teacherId": g["teacher_id"],
                "teacherCode": g["teacher_code"],
                "teacherName": g["teacher_name"],
                "createdAt": g["created_at"],
                "memberCount": len(members),
                "members": members
            })
        conn.close()
        return groups

    def create_group(self, name, subject, description, teacher_id, teacher_code, teacher_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        group_id = f"grp-{int(time.time() * 1000)}"
        invite_code = f"GRP-{random.randint(1000, 9999)}"
        for _ in range(20):
            cursor.execute("SELECT 1 FROM groups WHERE invite_code = ?", (invite_code,))
            if not cursor.fetchone():
                break
            invite_code = f"GRP-{random.randint(1000, 9999)}"

        cursor.execute("""
            INSERT INTO groups (id, name, subject, description, invite_code, teacher_id, teacher_code, teacher_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (group_id, name.strip(), (subject or "General").strip(), (description or "").strip(), invite_code, teacher_id, teacher_code or "TCH-1001", teacher_name))

        gm_id = f"gm-{int(time.time() * 1000)}"
        cursor.execute("""
            INSERT OR IGNORE INTO group_members (id, group_id, user_id, member_code, full_name, role)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (gm_id, group_id, teacher_id, teacher_code or "TCH-1001", teacher_name, "faculty"))

        welcome_id = f"gmsg-{int(time.time() * 1000)}"
        cursor.execute("""
            INSERT INTO group_messages (id, group_id, sender_id, sender_code, sender_name, sender_role, msg_type, content, pinned)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (welcome_id, group_id, teacher_id, teacher_code or "TCH-1001", teacher_name, "faculty", "announcement",
              f"Welcome to {name.strip()}! Share invite code {invite_code} with students to join.", 1))
        welcome_msg = {
            "id": welcome_id,
            "groupId": group_id,
            "senderId": teacher_id,
            "senderCode": teacher_code or "TCH-1001",
            "senderName": teacher_name,
            "senderRole": "faculty",
            "msgType": "announcement",
            "content": f"Welcome to {name.strip()}! Share invite code {invite_code} with students to join.",
            "pinned": True,
            "meta": {},
            "createdAt": datetime.datetime.now().isoformat(),
        }
        conn.commit()
        conn.close()
        if hasattr(self, "cloud") and self.cloud.is_enabled():
            grp_payload = self._get_group_by_id(group_id)
            if grp_payload:
                self.cloud.push_async(self.cloud.push_group, grp_payload)
            self.cloud.push_async(self.cloud.push_group_message, group_id, welcome_msg)
        return {"id": group_id, "name": name.strip(), "inviteCode": invite_code}

    def _get_group_by_id(self, group_id):
        groups = self.get_user_groups(role="admin")
        return next((g for g in groups if g["id"] == group_id), None)

    def _get_group_message_by_id(self, group_id, msg_id):
        msgs = self.get_group_messages(group_id)
        return next((m for m in msgs if m["id"] == msg_id), None)

    def join_group_by_code(self, invite_code, user_id, member_code, full_name, role="student"):
        code = (invite_code or "").strip().upper()
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM groups WHERE UPPER(invite_code) = UPPER(?)", (code,))
        grp = cursor.fetchone()
        if not grp and hasattr(self, "cloud") and self.cloud.is_enabled():
            conn.close()
            self.cloud.sync_all_with_db(self)
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM groups WHERE UPPER(invite_code) = UPPER(?)", (code,))
            grp = cursor.fetchone()
        if not grp:
            conn.close()
            return False, f"No group found with invite code '{code}'."
        gm_id = f"gm-{int(time.time() * 1000)}-{random.randint(10, 99)}"
        cursor.execute("""
            INSERT OR IGNORE INTO group_members (id, group_id, user_id, member_code, full_name, role)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (gm_id, grp["id"], user_id, member_code or "", full_name, (role or "student").lower()))
        conn.commit()
        grp_id = grp["id"]
        grp_name = grp["name"]
        grp_code = grp["invite_code"]
        conn.close()
        if hasattr(self, "cloud") and self.cloud.is_enabled():
            grp_payload = self._get_group_by_id(grp_id)
            if grp_payload:
                self.cloud.push_async(self.cloud.push_group, grp_payload)
        return True, {"groupId": grp_id, "groupName": grp_name, "inviteCode": grp_code}

    def remove_group_member(self, group_id, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM group_members WHERE group_id = ? AND user_id = ?", (group_id, user_id))
        conn.commit()
        conn.close()
        if hasattr(self, "cloud") and self.cloud.is_enabled():
            grp_payload = self._get_group_by_id(group_id)
            if grp_payload:
                self.cloud.push_async(self.cloud.push_group, grp_payload)

    def get_group_messages(self, group_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM group_messages WHERE group_id = ? ORDER BY created_at ASC", (group_id,))
        rows = cursor.fetchall()
        msgs = []
        for r in rows:
            try:
                meta = json.loads(r["meta_json"] or "{}")
            except Exception:
                meta = {}
            msgs.append({
                "id": r["id"],
                "groupId": r["group_id"],
                "senderId": r["sender_id"],
                "senderCode": r["sender_code"],
                "senderName": r["sender_name"],
                "senderRole": r["sender_role"],
                "msgType": r["msg_type"],
                "content": r["content"],
                "quizId": r["quiz_id"],
                "quizJoinCode": r["quiz_join_code"],
                "quizTitle": r["quiz_title"],
                "pinned": bool(r["pinned"]),
                "meta": meta,
                "createdAt": r["created_at"]
            })
        conn.close()
        return msgs

    def post_group_message(self, group_id, sender_id, sender_code, sender_name, sender_role, msg_type="text", content="", quiz_id="", quiz_join_code="", quiz_title="", pinned=False, meta=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        msg_id = f"gmsg-{int(time.time() * 1000)}-{random.randint(10, 99)}"
        created_at = datetime.datetime.now().isoformat()
        cursor.execute("""
            INSERT INTO group_messages (id, group_id, sender_id, sender_code, sender_name, sender_role, msg_type, content, quiz_id, quiz_join_code, quiz_title, pinned, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            msg_id, group_id, sender_id, sender_code or "", sender_name,
            (sender_role or "student").lower(), msg_type, (content or "").strip(),
            quiz_id or "", quiz_join_code or "", quiz_title or "",
            1 if pinned else 0, json.dumps(meta or {}), created_at
        ))
        conn.commit()
        conn.close()
        if hasattr(self, "cloud") and self.cloud.is_enabled():
            msg_payload = {
                "id": msg_id,
                "groupId": group_id,
                "senderId": sender_id,
                "senderCode": sender_code or "",
                "senderName": sender_name,
                "senderRole": (sender_role or "student").lower(),
                "msgType": msg_type,
                "content": (content or "").strip(),
                "quizId": quiz_id or "",
                "quizJoinCode": quiz_join_code or "",
                "quizTitle": quiz_title or "",
                "pinned": bool(pinned),
                "meta": meta or {},
                "createdAt": created_at,
            }
            self.cloud.push_async(self.cloud.push_group_message, group_id, msg_payload)
        return msg_id

    def toggle_pin_message(self, group_id, msg_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT pinned FROM group_messages WHERE id = ? AND group_id = ?", (msg_id, group_id))
        row = cursor.fetchone()
        if row:
            new_val = 0 if row["pinned"] else 1
            cursor.execute("UPDATE group_messages SET pinned = ? WHERE id = ?", (new_val, msg_id))
            conn.commit()
        conn.close()
        if row and hasattr(self, "cloud") and self.cloud.is_enabled():
            msg_payload = self._get_group_message_by_id(group_id, msg_id)
            if msg_payload:
                self.cloud.push_async(self.cloud.push_group_message, group_id, msg_payload)

    def vote_group_poll(self, group_id, msg_id, user_id, option_index):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT meta_json FROM group_messages WHERE id = ? AND group_id = ?", (msg_id, group_id))
        row = cursor.fetchone()
        if row:
            try:
                meta = json.loads(row["meta_json"] or "{}")
            except Exception:
                meta = {}
            votes = meta.get("votes", {})
            votes[user_id] = option_index
            meta["votes"] = votes
            cursor.execute("UPDATE group_messages SET meta_json = ? WHERE id = ?", (json.dumps(meta), msg_id))
            conn.commit()
        conn.close()
        if row and hasattr(self, "cloud") and self.cloud.is_enabled():
            msg_payload = self._get_group_message_by_id(group_id, msg_id)
            if msg_payload:
                self.cloud.push_async(self.cloud.push_group_message, group_id, msg_payload)

    def upsert_cloud_group(self, group):
        if not group or not group.get("id"):
            return
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO groups (id, name, subject, description, invite_code, teacher_id, teacher_code, teacher_name, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            group["id"], group.get("name", "Class Group"), group.get("subject", "General"),
            group.get("description", ""), group.get("inviteCode", f"GRP-{random.randint(1000,9999)}"),
            group.get("teacherId", "usr-fac-1"), group.get("teacherCode", "TCH-1001"),
            group.get("teacherName", "Teacher"), group.get("createdAt") or datetime.datetime.now().isoformat()
        ))
        for m in (group.get("members") or []):
            if not isinstance(m, dict) or not m.get("userId"):
                continue
            gm_id = f"gm-{group['id']}-{m['userId']}"
            cursor.execute("""
                INSERT OR IGNORE INTO group_members (id, group_id, user_id, member_code, full_name, role, joined_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                gm_id, group["id"], m["userId"], m.get("memberCode", ""),
                m.get("fullName", "Member"), (m.get("role") or "student").lower(),
                m.get("joinedAt") or datetime.datetime.now().isoformat()
            ))
        conn.commit()
        conn.close()

    def upsert_cloud_group_message(self, msg):
        if not msg or not msg.get("id") or not msg.get("groupId"):
            return
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO group_messages (id, group_id, sender_id, sender_code, sender_name, sender_role, msg_type, content, quiz_id, quiz_join_code, quiz_title, pinned, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            msg["id"], msg["groupId"], msg.get("senderId", ""), msg.get("senderCode", ""),
            msg.get("senderName", "User"), (msg.get("senderRole") or "student").lower(),
            msg.get("msgType", "text"), msg.get("content", ""), msg.get("quizId", ""),
            msg.get("quizJoinCode", ""), msg.get("quizTitle", ""), 1 if msg.get("pinned") else 0,
            json.dumps(msg.get("meta") or {}), msg.get("createdAt") or datetime.datetime.now().isoformat()
        ))
        conn.commit()
        conn.close()

    def get_admin_users_with_stats(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role, full_name, department, created_at FROM users ORDER BY created_at ASC")
        users_rows = cursor.fetchall()
        result = []
        for idx, u in enumerate(users_rows, start=1):
            keys = u.keys()
            uname = u["username"].strip()
            fname = u["full_name"].strip()
            cursor.execute("""
                SELECT COUNT(*), SUM(passed), AVG(percentage), MAX(percentage), SUM(cheat_violations)
                FROM attempts
                WHERE LOWER(student_name) = LOWER(?) OR LOWER(student_name) = LOWER(?)
            """, (fname, uname))
            stat_row = cursor.fetchone()
            attempts_count = stat_row[0] or 0
            passed_count = stat_row[1] or 0
            avg_score = round(stat_row[2]) if stat_row[2] is not None else 0
            highest_score = stat_row[3] or 0
            violations = stat_row[4] or 0
            pass_rate = round((passed_count / attempts_count) * 100) if attempts_count > 0 else 0

            result.append({
                "user_no": idx,
                "id": u["id"],
                "username": u["username"],
                "full_name": u["full_name"],
                "role": u["role"].lower(),
                "department": u["department"] if "department" in keys and u["department"] else "General",
                "created_at": u["created_at"] if "created_at" in keys else "",
                "total_attempts": attempts_count,
                "passed_attempts": passed_count,
                "failed_attempts": max(0, attempts_count - passed_count),
                "pass_rate": pass_rate,
                "avg_score": avg_score,
                "highest_score": highest_score,
                "total_violations": violations
            })
        conn.close()
        return result

    def get_admin_user_report(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        if not user_row:
            conn.close()
            return None

        uname = user_row["username"].strip()
        fname = user_row["full_name"].strip()
        cursor.execute("""
            SELECT * FROM attempts
            WHERE LOWER(student_name) = LOWER(?) OR LOWER(student_name) = LOWER(?)
            ORDER BY submitted_at DESC
        """, (fname, uname))
        attempts_rows = cursor.fetchall()
        attempts = []
        total_passed = 0
        total_violations = 0
        percentages = []

        for r in attempts_rows:
            keys = r.keys()
            pct = r["percentage"]
            percentages.append(pct)
            passed = bool(r["passed"])
            if passed:
                total_passed += 1
            violations = r["cheat_violations"] if "cheat_violations" in keys else 0
            total_violations += violations
            attempts.append({
                "id": r["id"],
                "quiz_title": r["quiz_title"],
                "join_code": r["join_code"] if "join_code" in keys else "QZ-1001",
                "teacher_name": r["teacher_name"] if "teacher_name" in keys else "Prof. Alan Turing",
                "score": r["score"],
                "total_questions": r["total_questions"],
                "percentage": pct,
                "passed": passed,
                "cheat_violations": violations,
                "submitted_at": r["submitted_at"]
            })
        conn.close()

        total = len(attempts)
        avg = round(sum(percentages) / total) if total > 0 else 0
        highest = max(percentages) if percentages else 0
        lowest = min(percentages) if percentages else 0
        pass_rate = round((total_passed / total) * 100) if total > 0 else 0

        keys = user_row.keys()
        return {
            "user": {
                "id": user_row["id"],
                "username": user_row["username"],
                "full_name": user_row["full_name"],
                "role": user_row["role"].lower(),
                "department": user_row["department"] if "department" in keys and user_row["department"] else "General",
                "created_at": user_row["created_at"] if "created_at" in keys else ""
            },
            "summary": {
                "total_attempts": total,
                "passed_attempts": total_passed,
                "failed_attempts": max(0, total - total_passed),
                "pass_rate": pass_rate,
                "avg_score": avg,
                "highest_score": highest,
                "lowest_score": lowest,
                "total_violations": total_violations
            },
            "attempts": attempts
        }

    def get_admin_quiz_analytics(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        # KPIs
        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN LOWER(role) = 'student' THEN 1 ELSE 0 END), SUM(CASE WHEN LOWER(role) = 'faculty' THEN 1 ELSE 0 END) FROM users")
        u_counts = cursor.fetchone()
        total_users = u_counts[0] or 0
        total_students = u_counts[1] or 0
        total_faculty = u_counts[2] or 0

        cursor.execute("SELECT COUNT(*), SUM(passed), AVG(percentage), SUM(cheat_violations) FROM attempts")
        a_counts = cursor.fetchone()
        total_attempts = a_counts[0] or 0
        total_passed = a_counts[1] or 0
        overall_pass_rate = round((total_passed / total_attempts) * 100) if total_attempts > 0 else 0
        platform_avg = round(a_counts[2]) if a_counts[2] is not None else 0
        total_violations = a_counts[3] or 0

        cursor.execute("SELECT id, title, category, join_code, teacher_name, duration_minutes, passing_score FROM quizzes ORDER BY created_at DESC")
        q_rows = cursor.fetchall()
        quizzes = []
        for q in q_rows:
            qid = q["id"]
            cursor.execute("""
                SELECT COUNT(*), SUM(passed), AVG(percentage), MAX(percentage), MIN(percentage), SUM(cheat_violations)
                FROM attempts
                WHERE quiz_id = ?
            """, (qid,))
            qs = cursor.fetchone()
            count = qs[0] or 0
            passed = qs[1] or 0
            pass_rate = round((passed / count) * 100) if count > 0 else 0
            avg = round(qs[2]) if qs[2] is not None else 0
            high = qs[3] or 0
            low = qs[4] or 0
            viols = qs[5] or 0

            diff = "Balanced (Standard)"
            if count == 0:
                diff = "Balanced (Standard)"
            elif pass_rate >= 80:
                diff = "Beginner (High Pass)"
            elif pass_rate >= 50:
                diff = "Balanced (Standard)"
            else:
                diff = "Rigorous (Challenging)"

            quizzes.append({
                "id": q["id"],
                "title": q["title"],
                "category": q["category"],
                "join_code": q["join_code"],
                "teacher_name": q["teacher_name"],
                "duration_minutes": q["duration_minutes"],
                "passing_score": q["passing_score"],
                "attempts_count": count,
                "pass_rate": pass_rate,
                "avg_score": avg,
                "highest_score": high,
                "lowest_score": low,
                "total_violations": viols,
                "difficulty": diff
            })
        conn.close()

        return {
            "kpis": {
                "total_users": total_users,
                "total_students": total_students,
                "total_faculty": total_faculty,
                "total_quizzes": len(q_rows),
                "total_attempts": total_attempts,
                "pass_rate": overall_pass_rate,
                "platform_avg": platform_avg,
                "total_violations": total_violations
            },
            "quizzes": quizzes
        }


class OnlineQuizDesktopApp(ctk.CTk):
    """
    Native Desktop GUI mirroring the QuizSphere Pro Web Architecture.
    Features:
    - Dedicated Sign In & Registration Portal with instant 1-Click Demo Accounts
    - Role-aware Top Navbar (Candidate Arena for Students, Examiner Studio for Faculty/Admin)
    - Candidate Arena Catalog with real-time search & fast Quiz Code joiner
    - Readiness Check Modal with security briefing & custom candidate names
    - Live Exam Arena with timer urgency, code blocks, option cards & palette matrix
    - Minimalist Layout (Focus Mode) that collapses peripheral elements (hotkey: F)
    - Full Result Scorecard with detailed question explanations
    - Examiner Studio with Quiz Creator, AI Synthesizer, Submissions Gradebook, and CSV Export
    """
    def __init__(self):
        super().__init__()

        self.title("Online Quiz System — Secure Multi-Platform Assessment")
        self.geometry("1300x840")
        self.minsize(1060, 720)

        # Accessibility, Theme & Display Settings
        self.current_theme = "light"  # "light" (default) or "dark"
        self.high_contrast = False
        self.font_scale = 1.0  # 0.85 to 1.45
        self.minimalist_focus_mode = False
        self.current_nav_view = "login"  # login, candidate-arena, examiner-studio, exam-arena, result-scorecard

        c = self.get_theme_colors()
        self.configure(fg_color=c["bg_primary"])

        self.db = DatabaseManager()

        # Session & Authentication State
        self.logged_in_user = None  # User dict when authenticated
        self.current_role = None    # "student", "faculty", "admin"
        self.student_name = "Candidate"
        self.teacher_name = "Prof. Alan Turing"
        self.admin_sub_view = "users"
        self.admin_user_filter_role = "all"
        self.admin_user_search_q = ""
        self.admin_quiz_search_q = ""
        self.admin_sub_search_q = ""
        self.admin_sub_filter_res = "all"

        # Exam Session Variables
        self.active_quiz = None
        self.current_q_index = 0
        self.user_answers = {}  # q_id -> selected_index
        self.review_flags = set()  # set of marked q_ids
        self.time_left_seconds = 0
        self.timer_running = False
        self.cheat_violations = 0
        self.last_attempt_result = None
        self.last_focus_loss_time = 0

        # Global anti-cheat window focus listener
        self.bind("<FocusOut>", self.on_window_focus_loss)

        # Global keyboard navigation
        self.setup_keyboard_shortcuts()

        # Main Layout Configuration (Row 0: Top Nav, Row 1: Workspace)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.setup_top_nav()
        self.setup_workspace()

        # Initial Session State & Launch into Login View
        self.update_nav_session_state()
        self.switch_nav_view("login")

        # Background Firebase Realtime Database sync on startup
        if hasattr(self.db, "cloud") and self.db.cloud.is_enabled():
            def _bg_sync():
                ok, _ = self.db.cloud.sync_all_with_db(self.db)
                if ok:
                    try:
                        self.after(0, self.refresh_current_view)
                    except Exception:
                        pass
            threading.Thread(target=_bg_sync, daemon=True).start()

    # =========================================================================
    # ACCESSIBILITY & SCALING HELPERS
    # =========================================================================
    def scaled_font(self, size, weight="normal", family=None):
        scaled_size = max(9, int(round(size * self.font_scale)))
        kwargs = {"size": scaled_size, "weight": weight}
        if family:
            kwargs["family"] = family
        return ctk.CTkFont(**kwargs)

    def get_theme_colors(self):
        if self.high_contrast:
            return {
                "bg_primary": "#000000",
                "bg_card": "#050505",
                "bg_card_secondary": "#111111",
                "bg_card_hover": "#18181b",
                "card_border": "#ffffff",
                "border_width": 2,
                "text_primary": "#ffffff",
                "text_secondary": "#fde047",  # High-vis yellow
                "text_dim": "#fde047",
                "text_cyan": "#38bdf8",
                "accent_primary": "#fbbf24",
                "accent_hover": "#f59e0b",
                "btn_cyan": "#fde047",
                "btn_cyan_text": "#000000",
                "btn_cyan_hover": "#facc15",
                "btn_neutral": "#000000",
                "btn_neutral_text": "#ffffff",
                "btn_neutral_hover": "#222222",
                "palette_current": "#ffffff",
                "palette_answered": "#22c55e",
                "palette_review": "#f59e0b",
                "palette_unanswered": "#18181b",
                "palette_unanswered_text": "#ffffff",
                "code_bg": "#000000",
                "code_text": "#38bdf8",
                "table_header_bg": "#18181b",
                "table_row_alt": "#000000",
                "badge_cyan_bg": "#082f49",
                "badge_cyan_text": "#38bdf8",
                "badge_indigo_bg": "#312e81",
                "badge_indigo_text": "#c7d2fe",
                "option_selected_bg": "#18181b",
                "option_selected_border": "#fde047"
            }
        elif self.current_theme == "light":
            # Executive Professional Cream Theme (Default)
            return {
                "bg_primary": "#f6f1e5",         # Rich, soothing warm cream canvas
                "bg_card": "#fdfbf7",            # Warm ivory elevated card surface
                "bg_card_secondary": "#eee7d5",  # Warm beige container / well / header
                "bg_card_hover": "#f3ecda",
                "card_border": "#dfd7c2",        # Warm linen hairline border
                "border_width": 1,
                "text_primary": "#1c1917",       # Stone-900 warm deep espresso charcoal
                "text_secondary": "#44403c",     # Stone-700 warm readable secondary
                "text_dim": "#78716c",           # Stone-500 warm taupe
                "text_cyan": "#0284c7",          # Sapphire / deep sky
                "accent_primary": "#4338ca",     # Deep rich authoritative indigo
                "accent_hover": "#3730a3",
                "btn_cyan": "#0284c7",           # Sky / sapphire action button
                "btn_cyan_text": "#ffffff",
                "btn_cyan_hover": "#0369a1",
                "btn_neutral": "#fdfbf7",        # Warm ivory button
                "btn_neutral_text": "#1c1917",
                "btn_neutral_hover": "#eee7d5",
                "palette_current": "#4338ca",
                "palette_answered": "#059669",
                "palette_review": "#d97706",
                "palette_unanswered": "#eee7d5",
                "palette_unanswered_text": "#44403c",
                "code_bg": "#292524",            # Warm dark stone terminal block
                "code_text": "#38bdf8",          # High-contrast sky blue syntax
                "table_header_bg": "#eee7d5",
                "table_row_alt": "#f3ecda",
                "badge_cyan_bg": "#daf0fa",
                "badge_cyan_text": "#0369a1",
                "badge_indigo_bg": "#ebe9fe",
                "badge_indigo_text": "#4338ca",
                "option_selected_bg": "#ede4ce", # Warm cream active card tint
                "option_selected_border": "#4338ca"
            }
        else:
            # Modern Obsidian Midnight Dark Theme (Enhanced)
            return {
                "bg_primary": "#090d16",         # Deep obsidian midnight canvas
                "bg_card": "#111827",            # Elevated slate/zinc card container
                "bg_card_secondary": "#1a2336",  # Refined container & input surface
                "bg_card_hover": "#222f46",      # Distinct, elegant hover lift
                "card_border": "#28354c",        # Clean, modern hairline border
                "border_width": 1,
                "text_primary": "#f8fafc",       # Crisp slate-50 primary typography
                "text_secondary": "#cbd5e1",     # Highly readable slate-300 secondary
                "text_dim": "#94a3b8",           # Soft slate-400 auxiliary notes
                "text_cyan": "#38bdf8",          # Luminous sky accent
                "accent_primary": "#6366f1",     # Electric Indigo-500
                "accent_hover": "#4f46e5",       # Indigo-600 hover
                "btn_cyan": "#0ea5e9",           # Sky-500 primary action
                "btn_cyan_text": "#ffffff",      # Clean white text
                "btn_cyan_hover": "#0284c7",     # Sky-600 hover
                "btn_neutral": "#1e293b",        # Slate-800 control button
                "btn_neutral_text": "#f1f5f9",   # High-contrast light text
                "btn_neutral_hover": "#334155",  # Slate-700 hover
                "palette_current": "#6366f1",    # Matches active electric indigo
                "palette_answered": "#10b981",   # Emerald-500
                "palette_review": "#f59e0b",     # Amber-500
                "palette_unanswered": "#1e293b",
                "palette_unanswered_text": "#cbd5e1",
                "code_bg": "#0d1117",            # Modern GitHub-dark code frame
                "code_text": "#38bdf8",          # Sky blue syntax
                "table_header_bg": "#1a2336",
                "table_row_alt": "#141c2c",      # Alternating row contrast
                "badge_cyan_bg": "#0c283d",      # Deep translucent cyan pill
                "badge_cyan_text": "#38bdf8",    # Glowing cyan text
                "badge_indigo_bg": "#1e1b4b",    # Deep translucent indigo pill
                "badge_indigo_text": "#a5b4fc",  # Glowing indigo text
                "option_selected_bg": "#22204c", # Luminous active selection tint
                "option_selected_border": "#818cf8"
            }

    def toggle_appearance_mode(self):
        if self.current_theme == "light":
            self.current_theme = "dark"
            ctk.set_appearance_mode("Dark")
            if hasattr(self, "theme_btn"):
                self.theme_btn.configure(text="🌙 Dark")
        else:
            self.current_theme = "light"
            ctk.set_appearance_mode("Light")
            if hasattr(self, "theme_btn"):
                self.theme_btn.configure(text="☀️ Light")

        c = self.get_theme_colors()
        self.configure(fg_color=c["bg_primary"])
        self.nav_header.configure(fg_color=c["bg_primary"], border_color=c["card_border"])
        self.update_nav_controls_colors()
        self.refresh_current_view()

    def update_nav_controls_colors(self):
        c = self.get_theme_colors()
        if hasattr(self, "brand_lbl"):
            self.brand_lbl.configure(text_color=c["text_primary"])
        if hasattr(self, "pro_badge"):
            self.pro_badge.configure(fg_color=c["badge_cyan_bg"], text_color=c["badge_cyan_text"])
        if hasattr(self, "nav_tabs_frame"):
            self.nav_tabs_frame.configure(fg_color=c["bg_card_secondary"], border_color=c["card_border"])
        if hasattr(self, "tab_candidate_btn") and hasattr(self, "tab_examiner_btn"):
            active_color = c["accent_primary"]
            if self.current_nav_view in ["candidate-arena", "exam-arena", "result-scorecard"]:
                self.tab_candidate_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
                self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
                if hasattr(self, "tab_admin_btn"):
                    self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            elif self.current_nav_view == "examiner-studio":
                self.tab_examiner_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
                self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
                if hasattr(self, "tab_admin_btn"):
                    self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            elif self.current_nav_view == "admin-panel":
                if hasattr(self, "tab_admin_btn"):
                    self.tab_admin_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
                self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
                self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            else:
                self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
                self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
                if hasattr(self, "tab_admin_btn"):
                    self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
        if hasattr(self, "theme_btn"):
            self.theme_btn.configure(
                text="Light" if self.current_theme == "light" else "Dark",
                fg_color=c["btn_neutral"],
                text_color=c["btn_neutral_text"],
                hover_color=c["btn_neutral_hover"]
            )
        if hasattr(self, "contrast_btn"):
            self.contrast_btn.configure(
                text="AAA" if self.high_contrast else "Contrast",
                fg_color="#000000" if self.high_contrast else c["btn_neutral"],
                text_color="#fde047" if self.high_contrast else c["btn_neutral_text"],
                hover_color=c["btn_neutral_hover"]
            )
        if hasattr(self, "font_down_btn"):
            self.font_down_btn.configure(fg_color=c["btn_neutral"], text_color=c["btn_neutral_text"], hover_color=c["btn_neutral_hover"])
        if hasattr(self, "font_up_btn"):
            self.font_up_btn.configure(fg_color=c["btn_neutral"], text_color=c["btn_neutral_text"], hover_color=c["btn_neutral_hover"])
        if hasattr(self, "focus_btn"):
            self.focus_btn.configure(
                fg_color=c["accent_primary"] if self.minimalist_focus_mode else c["btn_neutral"],
                text_color="#ffffff" if self.minimalist_focus_mode else c["btn_neutral_text"],
                hover_color=c["accent_hover"] if self.minimalist_focus_mode else c["btn_neutral_hover"]
            )
        if hasattr(self, "cloud_btn"):
            self.cloud_btn.configure(fg_color=c["btn_neutral"], text_color=c["btn_neutral_text"], hover_color=c["btn_neutral_hover"])
        if hasattr(self, "user_chip_btn"):
            self.user_chip_btn.configure(fg_color=c["badge_cyan_bg"], text_color=c["badge_cyan_text"], hover_color=c["bg_card_hover"])
        if hasattr(self, "logout_btn"):
            self.logout_btn.configure(fg_color="#dc2626", text_color="#ffffff", hover_color="#b91c1c")

    def adjust_font_scale(self, delta):
        new_scale = round(self.font_scale + delta, 2)
        if 0.85 <= new_scale <= 1.45:
            self.font_scale = new_scale
            self.refresh_current_view()

    def toggle_high_contrast(self):
        self.high_contrast = not self.high_contrast
        c = self.get_theme_colors()
        self.configure(fg_color=c["bg_primary"])
        self.nav_header.configure(fg_color=c["bg_primary"], border_color=c["card_border"])
        self.update_nav_controls_colors()
        self.refresh_current_view()

    def toggle_minimalist_mode(self):
        self.minimalist_focus_mode = not self.minimalist_focus_mode
        self.update_nav_controls_colors()
        if self.current_nav_view == "exam-arena":
            self.render_exam_arena()

    def refresh_current_view(self):
        if self.current_nav_view == "login":
            self.render_login_view()
        elif self.current_nav_view == "candidate-arena":
            self.render_candidate_arena()
        elif self.current_nav_view == "examiner-studio":
            self.render_examiner_studio()
        elif self.current_nav_view == "exam-arena":
            self.render_exam_arena()
        elif self.current_nav_view == "result-scorecard":
            self.render_result_scorecard()
        elif self.current_nav_view == "admin-panel":
            self.render_admin_panel()
        elif self.current_nav_view == "groups-hub":
            self.render_groups_hub()

    # =========================================================================
    # KEYBOARD NAVIGATION & SHORTCUTS
    # =========================================================================
    def setup_keyboard_shortcuts(self):
        def _on_key(event):
            # Do not intercept hotkeys if user is currently typing in an Entry or Textbox
            focused = self.focus_get()
            if isinstance(focused, (tk.Entry, tk.Text, ctk.CTkEntry, ctk.CTkTextbox)):
                return

            key = event.keysym.lower()

            # Global Focus Mode toggle (F key)
            if key == "f":
                self.toggle_minimalist_mode()
                return

            if self.current_nav_view != "exam-arena" or not self.active_quiz:
                return

            # Exam Question Option selection (1-4 or A-D)
            q = self.active_quiz["questions"][self.current_q_index]
            opts_len = len(q["options"])

            if key in ["1", "2", "3", "4"] and (int(key) - 1) < opts_len:
                self.handle_option_selection(int(key) - 1)
            elif key in ["a", "b", "c", "d"]:
                idx_map = {"a": 0, "b": 1, "c": 2, "d": 3}
                if idx_map[key] < opts_len:
                    self.handle_option_selection(idx_map[key])
            elif key in ["left", "p"]: # Previous
                self.navigate_question(-1)
            elif key in ["right", "n"]: # Next
                self.navigate_question(1)
            elif key == "m": # Mark for Review
                self.toggle_review_flag()
            elif key == "s": # Submit Confirm
                self.confirm_exam_submission()

        self.bind("<Key>", _on_key)

    # =========================================================================
    # TOP NAVIGATION BAR (Mirrors Web App Navbar)
    # =========================================================================
    def setup_top_nav(self):
        c = self.get_theme_colors()
        self.nav_header = ctk.CTkFrame(self, height=66, fg_color=c["bg_primary"], corner_radius=0, border_width=1, border_color=c["card_border"])
        self.nav_header.grid(row=0, column=0, sticky="ew")
        self.nav_header.grid_propagate(False)

        # Brand Wrapper
        brand_frame = ctk.CTkFrame(self.nav_header, fg_color="transparent")
        brand_frame.pack(side="left", padx=(25, 15), pady=12)

        logo_lbl = ctk.CTkLabel(brand_frame, text="⚡", font=self.scaled_font(20))
        logo_lbl.pack(side="left", padx=(0, 6))

        self.brand_lbl = ctk.CTkLabel(
            brand_frame,
            text="QuizSphere",
            font=self.scaled_font(18, weight="bold"),
            text_color=c["text_primary"]
        )
        self.brand_lbl.pack(side="left")

        self.pro_badge = ctk.CTkLabel(
            brand_frame,
            text="Pro 2.0",
            font=self.scaled_font(10, weight="bold"),
            text_color=c["badge_cyan_text"],
            fg_color=c["badge_cyan_bg"],
            corner_radius=6,
            padx=7,
            pady=2
        )
        self.pro_badge.pack(side="left", padx=(8, 0))

        # Center Navigation Tabs (Role Switcher)
        self.nav_tabs_frame = ctk.CTkFrame(self.nav_header, fg_color=c["bg_card_secondary"], corner_radius=8, border_width=1, border_color=c["card_border"])
        self.nav_tabs_frame.pack(side="left", padx=20, pady=12)

        self.tab_candidate_btn = ctk.CTkButton(
            self.nav_tabs_frame,
            text="Candidate Arena",
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["accent_primary"],
            hover_color=c["accent_hover"],
            text_color="#ffffff",
            corner_radius=6,
            height=34,
            command=lambda: self.switch_nav_view("candidate-arena")
        )
        self.tab_candidate_btn.pack(side="left", padx=3, pady=3)

        self.tab_examiner_btn = ctk.CTkButton(
            self.nav_tabs_frame,
            text="Examiner Studio",
            font=self.scaled_font(12, weight="bold"),
            fg_color="transparent",
            hover_color=c["bg_card_hover"],
            text_color=c["text_secondary"],
            corner_radius=6,
            height=34,
            command=lambda: self.switch_nav_view("examiner-studio")
        )
        self.tab_examiner_btn.pack(side="left", padx=3, pady=3)

        self.tab_groups_btn = ctk.CTkButton(
            self.nav_tabs_frame,
            text="💬 Groups",
            font=self.scaled_font(12, weight="bold"),
            fg_color="transparent",
            hover_color=c["bg_card_hover"],
            text_color=c["text_secondary"],
            corner_radius=6,
            height=34,
            command=lambda: self.switch_nav_view("groups-hub")
        )

        self.tab_admin_btn = ctk.CTkButton(
            self.nav_tabs_frame,
            text="Admin Panel",
            font=self.scaled_font(12, weight="bold"),
            fg_color="transparent",
            hover_color=c["bg_card_hover"],
            text_color=c["text_secondary"],
            corner_radius=6,
            height=34,
            command=lambda: self.switch_nav_view("admin-panel")
        )

        # Right Controls: Accessibility, Theme & Session
        controls_frame = ctk.CTkFrame(self.nav_header, fg_color="transparent")
        controls_frame.pack(side="right", padx=(10, 25), pady=12)

        self.theme_btn = ctk.CTkButton(
            controls_frame,
            text="Light" if self.current_theme == "light" else "Dark",
            width=68,
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            command=self.toggle_appearance_mode
        )
        self.theme_btn.pack(side="left", padx=3)

        self.contrast_btn = ctk.CTkButton(
            controls_frame,
            text="Contrast",
            width=76,
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            command=self.toggle_high_contrast
        )
        self.contrast_btn.pack(side="left", padx=3)

        self.font_down_btn = ctk.CTkButton(
            controls_frame,
            text="A-",
            width=36,
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            command=lambda: self.adjust_font_scale(-0.1)
        )
        self.font_down_btn.pack(side="left", padx=2)

        self.font_up_btn = ctk.CTkButton(
            controls_frame,
            text="A+",
            width=36,
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            command=lambda: self.adjust_font_scale(0.1)
        )
        self.font_up_btn.pack(side="left", padx=2)

        self.focus_btn = ctk.CTkButton(
            controls_frame,
            text="Focus",
            width=68,
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            command=self.toggle_minimalist_mode
        )
        self.focus_btn.pack(side="left", padx=3)

        self.cloud_btn = ctk.CTkButton(
            controls_frame,
            text="☁️ Cloud",
            width=78,
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            command=self.open_cloud_settings_dialog
        )
        self.cloud_btn.pack(side="left", padx=3)

        # Candidate / User Name Pill
        self.user_chip_btn = ctk.CTkButton(
            controls_frame,
            text="Sign In",
            height=34,
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["badge_cyan_bg"],
            text_color=c["badge_cyan_text"],
            hover_color=c["bg_card_hover"],
            command=self.handle_user_chip_click
        )
        self.user_chip_btn.pack(side="left", padx=(6, 0))

        # Sign Out Button
        self.logout_btn = ctk.CTkButton(
            controls_frame,
            text="Sign Out",
            height=34,
            width=78,
            font=self.scaled_font(11, weight="bold"),
            fg_color="#dc2626",
            text_color="#ffffff",
            hover_color="#b91c1c",
            command=self.handle_logout
        )

    def setup_workspace(self):
        c = self.get_theme_colors()
        self.workspace = ctk.CTkFrame(self, fg_color=c["bg_primary"], corner_radius=0)
        self.workspace.grid(row=1, column=0, sticky="nsew")

    def clear_workspace(self):
        for w in self.workspace.winfo_children():
            w.destroy()

    def update_nav_session_state(self):
        c = self.get_theme_colors()
        if not self.logged_in_user:
            # When logged out, hide the tab switcher
            if hasattr(self, "nav_tabs_frame"):
                self.nav_tabs_frame.pack_forget()
            if hasattr(self, "user_chip_btn"):
                self.user_chip_btn.configure(
                    text="🔒 Sign In",
                    fg_color=c["badge_cyan_bg"],
                    text_color=c["badge_cyan_text"]
                )
            if hasattr(self, "logout_btn"):
                self.logout_btn.pack_forget()
        else:
            # When logged in, restore tab switcher
            if hasattr(self, "nav_tabs_frame"):
                self.nav_tabs_frame.pack(side="left", padx=20, pady=12)
            role = self.logged_in_user.get("role", "student").lower()
            name = self.logged_in_user.get("full_name", "User")
            member_code = self.logged_in_user.get("member_code")
            if not member_code:
                prefix = "ADM" if role == "admin" else ("TCH" if role in ("faculty", "teacher", "examiner", "instructor") else "STU")
                member_code = f"{prefix}-1001"
                self.logged_in_user["member_code"] = member_code

            if hasattr(self, "user_chip_btn"):
                self.user_chip_btn.configure(
                    text=f"👤 {name} • {member_code}",
                    fg_color=c["badge_cyan_bg"],
                    text_color=c["badge_cyan_text"]
                )

            # Role-tailored Navigation tabs:
            # - Student: Candidate Arena + Groups
            # - Faculty/Teacher/Examiner: Examiner Studio + Groups
            # - Admin: Candidate Arena + Examiner Studio + Groups + Admin Panel
            if hasattr(self, "tab_candidate_btn") and hasattr(self, "tab_examiner_btn"):
                if role == "student":
                    self.tab_candidate_btn.pack(side="left", padx=3, pady=3)
                    self.tab_examiner_btn.pack_forget()
                    if hasattr(self, "tab_groups_btn"):
                        self.tab_groups_btn.pack(side="left", padx=3, pady=3)
                    if hasattr(self, "tab_admin_btn"):
                        self.tab_admin_btn.pack_forget()
                elif role in ["faculty", "examiner", "teacher"]:
                    self.tab_candidate_btn.pack_forget()
                    self.tab_examiner_btn.pack(side="left", padx=3, pady=3)
                    self.tab_examiner_btn.configure(command=lambda: self.switch_nav_view("examiner-studio"))
                    if hasattr(self, "tab_groups_btn"):
                        self.tab_groups_btn.pack(side="left", padx=3, pady=3)
                    if hasattr(self, "tab_admin_btn"):
                        self.tab_admin_btn.pack_forget()
                else:
                    self.tab_candidate_btn.pack(side="left", padx=3, pady=3)
                    self.tab_examiner_btn.pack(side="left", padx=3, pady=3)
                    self.tab_examiner_btn.configure(command=lambda: self.switch_nav_view("examiner-studio"))
                    if hasattr(self, "tab_groups_btn"):
                        self.tab_groups_btn.pack(side="left", padx=3, pady=3)
                    if hasattr(self, "tab_admin_btn"):
                        self.tab_admin_btn.pack(side="left", padx=3, pady=3)

            if hasattr(self, "logout_btn"):
                self.logout_btn.pack(side="left", padx=(6, 0))

    def handle_user_chip_click(self):
        if not self.logged_in_user:
            self.switch_nav_view("login")
        else:
            self.show_user_profile_modal()

    def open_cloud_settings_dialog(self):
        c = self.get_theme_colors()
        cfg = self.db.cloud.get_config()
        dialog = ctk.CTkToplevel(self)
        dialog.title("☁️ Firebase Cloud Sync Settings")
        dialog.geometry("540x430")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        box = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        box.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(box, text="☁️ Firebase Realtime Database Sync", font=self.scaled_font(17, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(box, text="Syncs quizzes, submissions, users & group chats across Web and Desktop.", font=self.scaled_font(11), text_color=c["text_secondary"]).pack(anchor="w", padx=18, pady=(0, 12))

        ctk.CTkLabel(box, text="Firebase Realtime Database URL:", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18)
        url_in = ctk.CTkEntry(box, height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        url_in.insert(0, cfg.get("database_url", ""))
        url_in.pack(fill="x", padx=18, pady=(4, 10))

        ctk.CTkLabel(box, text="Database Auth Token / Secret (Optional):", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18)
        tok_in = ctk.CTkEntry(box, height=36, show="*", placeholder_text="Leave blank for public/test-mode RTDB", fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        if cfg.get("api_key"):
            tok_in.insert(0, cfg["api_key"])
        tok_in.pack(fill="x", padx=18, pady=(4, 10))

        enabled_var = tk.BooleanVar(value=bool(cfg.get("enabled", True)))
        ctk.CTkCheckBox(box, text="Enable Automatic Firebase Sync", variable=enabled_var, font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18, pady=(2, 8))

        last_sync = cfg.get("last_sync_at") or "Never"
        status_lbl = ctk.CTkLabel(box, text=f"🟢 Ready • Last sync: {last_sync}", font=self.scaled_font(11, weight="bold"), text_color="#10b981", wraplength=470, justify="left")
        status_lbl.pack(anchor="w", padx=18, pady=(2, 12))

        def do_test():
            self.db.cloud.save_config(database_url=url_in.get(), api_key=tok_in.get(), enabled=enabled_var.get())
            ok, lat, msg = self.db.cloud.test_connection()
            status_lbl.configure(text=("🟢 " if ok else "🔴 ") + msg, text_color="#10b981" if ok else "#ef4444")

        def do_sync():
            self.db.cloud.save_config(database_url=url_in.get(), api_key=tok_in.get(), enabled=enabled_var.get())
            ok, res = self.db.cloud.sync_all_with_db(self.db)
            if ok:
                status_lbl.configure(
                    text=f"🟢 Synced {res.get('quizzes', 0)} quizzes, {res.get('attempts', 0)} attempts, {res.get('groups', 0)} groups",
                    text_color="#10b981"
                )
                self.refresh_current_view()
            else:
                status_lbl.configure(text=f"🔴 Sync failed: {res.get('error', 'Error')}", text_color="#ef4444")

        def do_reset():
            c_def = self.db.cloud.reset_default_config()
            url_in.delete(0, "end")
            url_in.insert(0, c_def["database_url"])
            tok_in.delete(0, "end")
            enabled_var.set(True)
            status_lbl.configure(text=f"🟢 Reset to default Firebase URL", text_color="#10b981")

        def do_save_close():
            do_sync()
            dialog.destroy()

        btn_row = ctk.CTkFrame(box, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(4, 14))
        ctk.CTkButton(btn_row, text="🧪 Test", width=86, height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=do_test).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="🔄 Sync Now", width=102, height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=do_sync).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="↩ Default", width=88, height=34, font=self.scaled_font(11), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=do_reset).pack(side="left")
        ctk.CTkButton(btn_row, text="Save & Sync", width=116, height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=do_save_close).pack(side="right")

    def handle_login_success(self, user):
        self.logged_in_user = dict(user)
        self.current_role = self.logged_in_user.get("role", "student")
        if not self.logged_in_user.get("member_code"):
            r_low = (self.current_role or "student").lower()
            prefix = "ADM" if r_low == "admin" else ("TCH" if r_low in ("faculty", "teacher", "examiner", "instructor") else "STU")
            self.logged_in_user["member_code"] = f"{prefix}-1001"
        if not self.logged_in_user.get("id"):
            self.logged_in_user["id"] = f"usr-{self.current_role}-local"
        full_name = self.logged_in_user.get("full_name", "Candidate")

        if self.current_role == "student":
            self.student_name = full_name
            target_view = "candidate-arena"
        elif self.current_role == "admin":
            self.teacher_name = full_name
            self.student_name = full_name
            target_view = "admin-panel"
        else:
            self.teacher_name = full_name
            self.student_name = full_name
            target_view = "examiner-studio"

        self.update_nav_session_state()
        self.switch_nav_view(target_view)

    def handle_logout(self):
        if messagebox.askyesno("Sign Out", "Are you sure you want to sign out of QuizSphere Pro?"):
            self.logged_in_user = None
            self.current_role = None
            self.update_nav_session_state()
            self.switch_nav_view("login")

    def show_user_profile_modal(self):
        if not self.logged_in_user:
            return
        c = self.get_theme_colors()
        modal = ctk.CTkToplevel(self)
        modal.title("User Profile")
        modal.geometry("480x420")
        modal.transient(self)
        modal.grab_set()
        modal.configure(fg_color=c["bg_primary"])

        content = ctk.CTkFrame(modal, fg_color=c["bg_card"], corner_radius=16, border_width=c["border_width"], border_color=c["card_border"])
        content.pack(fill="both", expand=True, padx=25, pady=25)

        ctk.CTkLabel(content, text="👤 User Profile & Credentials", font=self.scaled_font(18, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=20, pady=(20, 15))

        role_low = (self.logged_in_user.get("role") or "student").lower()
        id_label = "Admin ID:" if role_low == "admin" else ("Teacher ID:" if role_low in ("faculty", "teacher", "examiner", "instructor") else "Student ID:")
        member_code = self.logged_in_user.get("member_code") or "N/A"

        details = [
            (id_label, member_code),
            ("Full Name:", self.logged_in_user.get("full_name", "")),
            ("Username:", self.logged_in_user.get("username", "")),
            ("Role:", role_low.upper()),
            ("Department / Class:", self.logged_in_user.get("department", "General")),
            ("Account UUID:", self.logged_in_user.get("id", ""))
        ]

        for label, val in details:
            row = ctk.CTkFrame(content, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=4)
            ctk.CTkLabel(row, text=label, font=self.scaled_font(12, weight="bold"), text_color=c["text_secondary"], width=130, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=val, font=self.scaled_font(12, weight="bold" if label == id_label else "normal"), text_color=c["text_cyan"] if label == id_label else c["text_primary"], anchor="w").pack(side="left")

        btn_row = ctk.CTkFrame(content, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(25, 10))

        def on_copy_id():
            self.clipboard_clear()
            self.clipboard_append(member_code)
            messagebox.showinfo("ID Copied", f"{id_label} '{member_code}' copied to clipboard!")

        ctk.CTkButton(
            btn_row,
            text=f"📋 Copy {id_label.replace(':', '')}",
            fg_color=c["btn_cyan"],
            hover_color=c["btn_cyan_hover"],
            text_color=c["btn_cyan_text"],
            font=self.scaled_font(12, weight="bold"),
            command=on_copy_id
        ).pack(side="left", padx=(0, 8))

        def on_signout_click():
            modal.destroy()
            self.handle_logout()

        ctk.CTkButton(
            btn_row,
            text="🚪 Sign Out",
            fg_color="#ef4444",
            hover_color="#dc2626",
            text_color="#ffffff",
            font=self.scaled_font(12, weight="bold"),
            command=on_signout_click
        ).pack(side="left")

        ctk.CTkButton(
            btn_row,
            text="Close",
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            font=self.scaled_font(12),
            command=modal.destroy
        ).pack(side="right")

    def switch_nav_view(self, view_name):
        c = self.get_theme_colors()
        active_color = c["accent_primary"]

        if view_name == "login":
            self.current_nav_view = "login"
            self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_login_view()
            return

        # If not logged in, force login screen
        if not self.logged_in_user:
            self.current_nav_view = "login"
            self.render_login_view()
            return

        # Enforce role boundaries
        role = (self.logged_in_user.get("role") or "student").lower()
        if role == "student" and view_name in ["examiner-studio", "admin-panel"]:
            view_name = "candidate-arena"
        elif role in ["faculty", "examiner", "teacher"] and view_name in ["candidate-arena", "exam-arena", "admin-panel"]:
            view_name = "examiner-studio"

        self.current_nav_view = view_name

        # Update top tab buttons
        if hasattr(self, "tab_groups_btn"):
            if view_name == "groups-hub":
                self.tab_groups_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
            else:
                self.tab_groups_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])

        if view_name == "candidate-arena":
            self.tab_candidate_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
            self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            if hasattr(self, "tab_admin_btn"):
                self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_candidate_arena()
        elif view_name == "groups-hub":
            self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            if hasattr(self, "tab_admin_btn"):
                self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_groups_hub()
        elif view_name == "examiner-studio":
            self.tab_examiner_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
            self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            if hasattr(self, "tab_admin_btn"):
                self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_examiner_studio()
        elif view_name == "admin-panel":
            if hasattr(self, "tab_admin_btn"):
                self.tab_admin_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
            self.tab_candidate_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_admin_panel()
        elif view_name == "exam-arena":
            self.tab_candidate_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
            self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            if hasattr(self, "tab_admin_btn"):
                self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_exam_arena()
        elif view_name == "result-scorecard":
            self.tab_candidate_btn.configure(fg_color=active_color, text_color="#ffffff", hover_color=c["accent_hover"])
            self.tab_examiner_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            if hasattr(self, "tab_admin_btn"):
                self.tab_admin_btn.configure(fg_color="transparent", text_color=c["text_secondary"], hover_color=c["bg_card_hover"])
            self.render_result_scorecard()

    # =========================================================================
    # VIEW 0: LOGIN & REGISTRATION PORTAL
    # =========================================================================
    def render_login_view(self):
        self.clear_workspace()
        c = self.get_theme_colors()

        scroll = ctk.CTkScrollableFrame(self.workspace, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=20, pady=(20, 20))

        # Centered container
        center_box = ctk.CTkFrame(scroll, fg_color="transparent")
        center_box.pack(expand=True, pady=10)

        # Login Card
        card = ctk.CTkFrame(
            center_box,
            width=540,
            fg_color=c["bg_card"],
            corner_radius=16,
            border_width=c["border_width"],
            border_color=c["card_border"]
        )
        card.pack(padx=20, pady=10)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=36, pady=32)

        # Top Badge & Logo
        brand_row = ctk.CTkFrame(inner, fg_color="transparent")
        brand_row.pack(anchor="center", pady=(0, 6))

        ctk.CTkLabel(brand_row, text="⚡", font=self.scaled_font(26)).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            brand_row,
            text="QuizSphere",
            font=self.scaled_font(22, weight="bold"),
            text_color=c["text_primary"]
        ).pack(side="left")
        ctk.CTkLabel(
            brand_row,
            text="Pro 2.0",
            font=self.scaled_font(10, weight="bold"),
            text_color=c["badge_cyan_text"],
            fg_color=c["badge_cyan_bg"],
            corner_radius=6,
            padx=7,
            pady=2
        ).pack(side="left", padx=(8, 0))

        ctk.CTkLabel(
            inner,
            text="Assessment Portal Sign In",
            font=self.scaled_font(18, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="center", pady=(4, 2))

        ctk.CTkLabel(
            inner,
            text="Secure sign in for students, examiners, and evaluators.",
            font=self.scaled_font(12),
            text_color=c["text_secondary"]
        ).pack(anchor="center", pady=(0, 16))

        # Tab Segment Switcher: Sign In vs Register
        tab_switcher = ctk.CTkSegmentedButton(
            inner,
            values=["🔑 Sign In", "✨ Create Account"],
            font=self.scaled_font(12, weight="bold"),
            height=36,
            selected_color=c["accent_primary"],
            selected_hover_color=c["accent_hover"],
            unselected_color=c["bg_card_secondary"],
            unselected_hover_color=c["bg_card_hover"],
            text_color=c["text_primary"]
        )
        tab_switcher.set("🔑 Sign In")
        tab_switcher.pack(fill="x", pady=(0, 20))

        # Dynamic Form Container
        form_frame = ctk.CTkFrame(inner, fg_color="transparent")
        form_frame.pack(fill="x")

        def render_form_content(mode):
            for widget in form_frame.winfo_children():
                widget.destroy()

            if mode == "🔑 Sign In":
                # --- SIGN IN MODE ---
                ctk.CTkLabel(form_frame, text="Username / Student ID:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 3))
                user_entry = ctk.CTkEntry(
                    form_frame,
                    placeholder_text="e.g. student or faculty",
                    height=38,
                    font=self.scaled_font(12),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    border_color=c["card_border"]
                )
                user_entry.pack(fill="x", pady=(0, 10))

                ctk.CTkLabel(form_frame, text="Password:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 3))
                pass_box = ctk.CTkFrame(form_frame, fg_color="transparent")
                pass_box.pack(fill="x", pady=(0, 4))

                pass_entry = ctk.CTkEntry(
                    pass_box,
                    placeholder_text="••••••••",
                    show="*",
                    height=38,
                    font=self.scaled_font(12),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    border_color=c["card_border"]
                )
                pass_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

                show_btn = ctk.CTkButton(
                    pass_box,
                    text="👁️",
                    width=42,
                    height=38,
                    font=self.scaled_font(13),
                    fg_color=c["btn_neutral"],
                    text_color=c["btn_neutral_text"],
                    hover_color=c["btn_neutral_hover"]
                )
                show_btn.pack(side="right")

                def toggle_pass_visibility():
                    if pass_entry.cget("show") == "*":
                        pass_entry.configure(show="")
                        show_btn.configure(text="🙈")
                    else:
                        pass_entry.configure(show="*")
                        show_btn.configure(text="👁️")

                show_btn.configure(command=toggle_pass_visibility)

                status_lbl = ctk.CTkLabel(form_frame, text="", font=self.scaled_font(11, weight="bold"), text_color="#ef4444")
                status_lbl.pack(anchor="w", pady=(2, 6))

                def do_login(custom_user=None, custom_pwd=None):
                    u = custom_user if custom_user is not None else user_entry.get().strip()
                    p = custom_pwd if custom_pwd is not None else pass_entry.get().strip()
                    if not u or not p:
                        status_lbl.configure(text="⚠️ Please enter both username and password.", text_color="#ef4444")
                        return
                    user = self.db.authenticate_user(u, p)
                    if not user:
                        status_lbl.configure(text="❌ Invalid credentials. Check your username and password.", text_color="#ef4444")
                        return
                    self.handle_login_success(user)

                user_entry.bind("<Return>", lambda _: do_login())
                pass_entry.bind("<Return>", lambda _: do_login())

                ctk.CTkButton(
                    form_frame,
                    text="Sign In 🚀",
                    font=self.scaled_font(13, weight="bold"),
                    fg_color=c["btn_cyan"],
                    hover_color=c["btn_cyan_hover"],
                    text_color=c["btn_cyan_text"],
                    height=42,
                    command=do_login
                ).pack(fill="x", pady=(8, 16))

                # Quick Access Demo Logins
                demo_box = ctk.CTkFrame(form_frame, fg_color=c["bg_card_secondary"], corner_radius=10, border_width=1, border_color=c["card_border"])
                demo_box.pack(fill="x", pady=(4, 0))

                ctk.CTkLabel(
                    demo_box,
                    text="⚡ One-Click Demo Logins:",
                    font=self.scaled_font(11, weight="bold"),
                    text_color=c["text_secondary"]
                ).pack(anchor="w", padx=12, pady=(10, 6))

                pills_row = ctk.CTkFrame(demo_box, fg_color="transparent")
                pills_row.pack(fill="x", padx=12, pady=(0, 10))

                def set_and_login(u, p):
                    user_entry.delete(0, "end")
                    user_entry.insert(0, u)
                    pass_entry.delete(0, "end")
                    pass_entry.insert(0, p)
                    do_login(u, p)

                ctk.CTkButton(
                    pills_row,
                    text="🎓 Student",
                    height=32,
                    font=self.scaled_font(11, weight="bold"),
                    fg_color=c["btn_neutral"],
                    text_color=c["btn_neutral_text"],
                    hover_color=c["btn_neutral_hover"],
                    command=lambda: set_and_login("student", "student123")
                ).pack(side="left", padx=(0, 6), fill="x", expand=True)

                ctk.CTkButton(
                    pills_row,
                    text="🛠️ Faculty",
                    height=32,
                    font=self.scaled_font(11, weight="bold"),
                    fg_color=c["btn_neutral"],
                    text_color=c["btn_neutral_text"],
                    hover_color=c["btn_neutral_hover"],
                    command=lambda: set_and_login("faculty", "faculty123")
                ).pack(side="left", padx=(0, 6), fill="x", expand=True)

                ctk.CTkButton(
                    pills_row,
                    text="🛡️ Admin",
                    height=32,
                    font=self.scaled_font(11, weight="bold"),
                    fg_color=c["btn_neutral"],
                    text_color=c["btn_neutral_text"],
                    hover_color=c["btn_neutral_hover"],
                    command=lambda: set_and_login("admin", "admin123")
                ).pack(side="left", fill="x", expand=True)

            else:
                # --- CREATE ACCOUNT MODE ---
                ctk.CTkLabel(form_frame, text="Full Name:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 3))
                name_reg = ctk.CTkEntry(
                    form_frame,
                    placeholder_text="e.g. Eleanor Vance",
                    height=36,
                    font=self.scaled_font(12),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    border_color=c["card_border"]
                )
                name_reg.pack(fill="x", pady=(0, 8))

                ctk.CTkLabel(form_frame, text="Username:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 3))
                uname_reg = ctk.CTkEntry(
                    form_frame,
                    placeholder_text="e.g. evance2026",
                    height=36,
                    font=self.scaled_font(12),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    border_color=c["card_border"]
                )
                uname_reg.pack(fill="x", pady=(0, 8))

                ctk.CTkLabel(form_frame, text="Password:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 3))
                pwd_reg = ctk.CTkEntry(
                    form_frame,
                    placeholder_text="Minimum 4 characters",
                    show="*",
                    height=36,
                    font=self.scaled_font(12),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    border_color=c["card_border"]
                )
                pwd_reg.pack(fill="x", pady=(0, 8))

                # Role Selection
                role_row = ctk.CTkFrame(form_frame, fg_color="transparent")
                role_row.pack(fill="x", pady=(0, 8))

                ctk.CTkLabel(role_row, text="Role:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 10))
                role_menu = ctk.CTkOptionMenu(
                    role_row,
                    values=["🎓 Student / Candidate", "🛠️ Faculty / Examiner"],
                    height=34,
                    font=self.scaled_font(11),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    button_color=c["card_border"]
                )
                role_menu.pack(side="left", fill="x", expand=True)

                ctk.CTkLabel(form_frame, text="Department / Cohort:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 3))
                dept_reg = ctk.CTkEntry(
                    form_frame,
                    placeholder_text="e.g. Computer Science & Engineering",
                    height=36,
                    font=self.scaled_font(12),
                    fg_color=c["bg_card_secondary"],
                    text_color=c["text_primary"],
                    border_color=c["card_border"]
                )
                dept_reg.insert(0, "Computer Science & Engineering")
                dept_reg.pack(fill="x", pady=(0, 6))

                reg_status_lbl = ctk.CTkLabel(form_frame, text="", font=self.scaled_font(11, weight="bold"), text_color="#ef4444")
                reg_status_lbl.pack(anchor="w", pady=(2, 6))

                def do_register():
                    fn = name_reg.get().strip()
                    un = uname_reg.get().strip()
                    pw = pwd_reg.get().strip()
                    dp = dept_reg.get().strip() or "General"
                    rl = "faculty" if "Faculty" in role_menu.get() else "student"

                    ok, res = self.db.register_user(un, pw, rl, fn, dp)
                    if not ok:
                        reg_status_lbl.configure(text=f"❌ {res}", text_color="#ef4444")
                        return

                    messagebox.showinfo("Account Created", f"Account '{un}' registered successfully as {rl.title()}!\nSigning you in...")
                    self.handle_login_success(res)

                ctk.CTkButton(
                    form_frame,
                    text="Create Account & Sign In 🎉",
                    font=self.scaled_font(13, weight="bold"),
                    fg_color="#10b981",
                    hover_color="#059669",
                    text_color="#ffffff",
                    height=42,
                    command=do_register
                ).pack(fill="x", pady=(8, 10))

        tab_switcher.configure(command=render_form_content)
        render_form_content("🔑 Sign In")

    # =========================================================================
    # VIEW 1: CANDIDATE ARENA (Student Catalog & Quick Join)
    # =========================================================================
    def render_candidate_arena(self):
        self.clear_workspace()
        c = self.get_theme_colors()

        scroll = ctk.CTkScrollableFrame(self.workspace, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=40, pady=(20, 30))

        # Hero Header Row
        header_row = ctk.CTkFrame(scroll, fg_color="transparent")
        header_row.pack(fill="x", pady=(10, 20))

        left_hero = ctk.CTkFrame(header_row, fg_color="transparent")
        left_hero.pack(side="left", fill="y", anchor="w")

        engine_badge = ctk.CTkLabel(
            left_hero,
            text="Cross-Platform Quiz Engine",
            font=self.scaled_font(10, weight="bold"),
            text_color=c["badge_cyan_text"],
            fg_color=c["badge_cyan_bg"],
            corner_radius=6,
            padx=8,
            pady=3
        )
        engine_badge.pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            left_hero,
            text="Explore Available Quizzes",
            font=self.scaled_font(26, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            left_hero,
            text="Select a quiz to begin your timed, proctored evaluation.",
            font=self.scaled_font(13),
            text_color=c["text_secondary"]
        ).pack(anchor="w", pady=(2, 0))

        # Real-time search box & Leaderboard button on the right of header
        right_search = ctk.CTkFrame(header_row, fg_color="transparent")
        right_search.pack(side="right", anchor="e", pady=(10, 0))

        ctk.CTkButton(
            right_search,
            text="🏆 Leaderboard & History",
            height=40,
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            command=self.open_leaderboard_history_dialog
        ).pack(side="right", padx=(10, 0))

        self.search_entry = ctk.CTkEntry(
            right_search,
            placeholder_text="🔍 Search quizzes or topics...",
            width=280,
            height=40,
            font=self.scaled_font(12),
            fg_color=c["bg_card"],
            text_color=c["text_primary"],
            border_color=c["card_border"]
        )
        self.search_entry.pack(side="right")
        self.search_entry.bind("<KeyRelease>", lambda e: self.filter_quiz_cards())

        # Quick Join by Quiz Code Banner
        join_banner = ctk.CTkFrame(scroll, fg_color=c["bg_card"], corner_radius=12, border_width=1, border_color=c["card_border"])
        join_banner.pack(fill="x", pady=(0, 25))

        banner_inner = ctk.CTkFrame(join_banner, fg_color="transparent")
        banner_inner.pack(fill="x", padx=24, pady=18)

        left_info = ctk.CTkFrame(banner_inner, fg_color="transparent")
        left_info.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            left_info,
            text="🔑 Have a Quiz Code from your Teacher?",
            font=self.scaled_font(15, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            left_info,
            text="Enter the 6-character code (e.g. QZ-1001) to load your class quiz.",
            font=self.scaled_font(12),
            text_color=c["text_secondary"]
        ).pack(anchor="w", pady=(3, 0))

        right_join = ctk.CTkFrame(banner_inner, fg_color="transparent")
        right_join.pack(side="right")

        self.join_input = ctk.CTkEntry(
            right_join,
            placeholder_text="e.g. QZ-1001",
            width=160,
            height=40,
            font=self.scaled_font(13, weight="bold"),
            justify="center",
            fg_color=c["bg_card_secondary"],
            text_color=c["text_primary"],
            border_color=c["card_border"]
        )
        self.join_input.pack(side="left", padx=(0, 10))

        join_btn = ctk.CTkButton(
            right_join,
            text="Join Quiz 🚀",
            width=130,
            height=40,
            font=self.scaled_font(13, weight="bold"),
            fg_color=c["btn_cyan"],
            hover_color=c["btn_cyan_hover"],
            text_color=c["btn_cyan_text"],
            command=self.handle_join_quiz_code
        )
        join_btn.pack(side="left", padx=(0, 8))

        scan_qr_btn = ctk.CTkButton(
            right_join,
            text="📷 Scan QR",
            width=116,
            height=40,
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            command=self.open_student_qr_scanner_dialog
        )
        scan_qr_btn.pack(side="left")

        # Quizzes Grid Container
        self.cards_container = ctk.CTkFrame(scroll, fg_color="transparent")
        self.cards_container.pack(fill="both", expand=True)

        self.all_quizzes_cache = self.db.get_all_quizzes()
        self.render_quiz_cards_list(self.all_quizzes_cache)

    def filter_quiz_cards(self):
        query = self.search_entry.get().strip().lower()
        if not query:
            filtered = self.all_quizzes_cache
        else:
            filtered = [
                q for q in self.all_quizzes_cache
                if query in q["title"].lower() or query in q.get("category", "").lower() or query in q.get("description", "").lower()
            ]
        self.render_quiz_cards_list(filtered)

    def render_quiz_cards_list(self, quizzes):
        for w in self.cards_container.winfo_children():
            w.destroy()

        if not quizzes:
            ctk.CTkLabel(
                self.cards_container,
                text="No quizzes matched your query.",
                font=self.scaled_font(14),
                text_color="#94a3b8"
            ).pack(pady=40)
            return

        c = self.get_theme_colors()

        # Render 2 columns of rich cards
        for q in quizzes:
            card = ctk.CTkFrame(
                self.cards_container,
                fg_color=c["bg_card"],
                corner_radius=12,
                border_width=c["border_width"],
                border_color=c["card_border"]
            )
            card.pack(fill="x", pady=8, padx=4)

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=22, pady=18)

            # Tags row
            tags_row = ctk.CTkFrame(inner, fg_color="transparent")
            tags_row.pack(fill="x", pady=(0, 6))

            cat_badge = ctk.CTkLabel(
                tags_row,
                text=q.get("category", "Engineering"),
                font=self.scaled_font(10, weight="bold"),
                text_color=c["badge_cyan_text"],
                fg_color=c["badge_cyan_bg"],
                corner_radius=6,
                padx=8,
                pady=2
            )
            cat_badge.pack(side="left", padx=(0, 6))

            for tag in q.get("tags", [])[:2]:
                ctk.CTkLabel(
                    tags_row,
                    text=tag,
                    font=self.scaled_font(10, weight="bold"),
                    text_color=c["badge_indigo_text"],
                    fg_color=c["badge_indigo_bg"],
                    corner_radius=6,
                    padx=8,
                    pady=2
                ).pack(side="left", padx=4)

            # Code badge on the right
            ctk.CTkLabel(
                tags_row,
                text=f"Code: {q['joinCode']}",
                font=self.scaled_font(11, weight="bold"),
                text_color=c["badge_cyan_text"],
                fg_color=c["badge_cyan_bg"],
                corner_radius=6,
                padx=8,
                pady=2
            ).pack(side="right")

            # Title & Description
            ctk.CTkLabel(
                inner,
                text=q["title"],
                font=self.scaled_font(17, weight="bold"),
                text_color=c["text_primary"],
                anchor="w"
            ).pack(fill="x", pady=(4, 4))

            ctk.CTkLabel(
                inner,
                text=q.get("description", "Test your proficiency with challenging questions."),
                font=self.scaled_font(12),
                text_color=c["text_secondary"],
                anchor="w",
                wraplength=800
            ).pack(fill="x", pady=(0, 10))

            # Info chips & Action button row
            bottom_row = ctk.CTkFrame(inner, fg_color="transparent")
            bottom_row.pack(fill="x", pady=(4, 0))

            chips_box = ctk.CTkFrame(bottom_row, fg_color="transparent")
            chips_box.pack(side="left", fill="y")

            chips_info = [
                f"❓ {len(q['questions'])} Questions",
                f"⏱️ {q['durationMinutes']} Minutes",
                f"🎯 Pass: {q['passingScore']}%"
            ]
            for chip_text in chips_info:
                chip_lbl = ctk.CTkLabel(
                    chips_box,
                    text=chip_text,
                    font=self.scaled_font(11, weight="bold"),
                    text_color=c["text_secondary"],
                    fg_color=c["bg_card_secondary"],
                    corner_radius=6,
                    padx=9,
                    pady=4
                )
                chip_lbl.pack(side="left", padx=(0, 8))

            sched = get_quiz_schedule_status(q)
            if sched["state"] != "always":
                ctk.CTkLabel(
                    chips_box,
                    text=f"{sched['badge']} • {sched['detail']}",
                    font=self.scaled_font(11, weight="bold"),
                    text_color="#10b981" if sched["state"] == "live" else ("#f59e0b" if sched["state"] == "upcoming" else "#ef4444"),
                    fg_color=c["bg_card_secondary"],
                    corner_radius=6,
                    padx=9,
                    pady=4
                ).pack(side="left", padx=(0, 8))

            start_btn = ctk.CTkButton(
                bottom_row,
                text="Start Quiz ⚡" if sched["can_start"] else (f"🕒 {sched['detail']}" if sched["state"] == "upcoming" else "⛔ Quiz Ended"),
                font=self.scaled_font(12, weight="bold"),
                fg_color=c["accent_primary"] if sched["can_start"] else c["btn_neutral"],
                hover_color=c["accent_hover"] if sched["can_start"] else c["btn_neutral_hover"],
                text_color="#ffffff" if sched["can_start"] else c["text_secondary"],
                height=36,
                corner_radius=8,
                state="normal" if sched["can_start"] else "disabled",
                command=lambda quiz=q: self.open_readiness_modal(quiz)
            )
            start_btn.pack(side="right")

    def handle_join_quiz_code(self):
        raw_val = self.join_input.get().strip()
        if not raw_val:
            messagebox.showwarning("Quiz Code", "Please enter a valid 6-character Quiz Code or QR Share URL.")
            return

        code = raw_val.upper()
        if "code=" in raw_val.lower():
            parsed = urlparse(raw_val)
            qs = parse_qs(parsed.query)
            if "code" in qs and qs["code"]:
                code = qs["code"][0].strip().upper()
            if "student" in qs and qs["student"] and qs["student"][0].strip():
                self.student_name = qs["student"][0].strip()

        quiz = self.db.get_quiz_by_code(code)
        if not quiz:
            messagebox.showerror("Not Found", f"No quiz found matching Quiz Code: {code}")
            return
        self.open_readiness_modal(quiz)

    def handle_scanned_qr_payload(self, raw_text):
        raw = (raw_text or "").strip()
        if not raw:
            messagebox.showwarning("QR Payload", "Please provide or scan a valid QR link or code.")
            return

        quiz_code = ""
        student_name = ""
        group_code = ""
        if "code=" in raw.lower() or "group=" in raw.lower() or raw.lower().startswith(("http://", "https://")):
            parsed = urlparse(raw)
            qs = parse_qs(parsed.query)
            if "code" in qs and qs["code"]:
                quiz_code = qs["code"][0].strip().upper()
            if "student" in qs and qs["student"] and qs["student"][0].strip():
                student_name = qs["student"][0].strip()
            if "group" in qs and qs["group"]:
                group_code = qs["group"][0].strip().upper()

        if not quiz_code and not group_code:
            upper = raw.upper()
            if upper.startswith("GRP-"):
                group_code = upper
            else:
                quiz_code = upper

        if group_code:
            user = self.logged_in_user or {}
            ok, res = self.db.join_group_by_code(
                group_code,
                user.get("id", "usr-stu-1"),
                user.get("member_code", "STU-1001"),
                user.get("full_name", self.student_name),
                user.get("role", "student")
            )
            if ok:
                self.active_group_id = res["groupId"]
                messagebox.showinfo("Group Joined", f"Joined group '{res['groupName']}' ({res['inviteCode']}) via QR!")
                self.switch_nav_view("groups-hub")
            else:
                messagebox.showerror("Group Not Found", res)
            return

        if student_name:
            self.student_name = student_name
        if hasattr(self, "join_input") and self.join_input.winfo_exists():
            self.join_input.delete(0, "end")
            self.join_input.insert(0, quiz_code)
            self.handle_join_quiz_code()
        else:
            quiz = self.db.get_quiz_by_code(quiz_code)
            if not quiz:
                messagebox.showerror("Not Found", f"No quiz found matching Quiz Code: {quiz_code}")
                return
            self.open_readiness_modal(quiz)

    def open_student_qr_scanner_dialog(self):
        c = self.get_theme_colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title("📷 Scan Quiz or Group QR Code")
        dialog.geometry("500x340")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        box = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        box.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(box, text="📷 Scan Quiz or Group QR", font=self.scaled_font(17, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(box, text="Select a QR code image from your device or paste a scanned Quiz/Group QR link.", font=self.scaled_font(11), text_color=c["text_secondary"], wraplength=420, justify="left").pack(anchor="w", padx=18, pady=(0, 12))

        status_lbl = ctk.CTkLabel(box, text="Ready to scan a QR image or URL payload.", font=self.scaled_font(11, weight="bold"), text_color=c["text_cyan"], wraplength=420, justify="left")

        def scan_image():
            filepath = filedialog.askopenfilename(
                title="Select Quiz or Group QR Image",
                filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.webp"), ("All Files", "*.*")]
            )
            if not filepath:
                return
            status_lbl.configure(text="⏳ Decoding QR image...", text_color=c["text_cyan"])
            dialog.update_idletasks()
            ok, res = decode_qr_image_file(filepath)
            if not ok:
                status_lbl.configure(text=f"⚠️ {res}", text_color="#ef4444")
                return
            dialog.destroy()
            self.handle_scanned_qr_payload(res)

        ctk.CTkButton(
            box,
            text="🖼️ Scan QR from Image File",
            height=38,
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["btn_cyan"],
            hover_color=c["btn_cyan_hover"],
            text_color=c["btn_cyan_text"],
            command=scan_image
        ).pack(fill="x", padx=18, pady=(0, 12))

        ctk.CTkLabel(box, text="Or Paste QR Link / Code:", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18)
        payload_in = ctk.CTkEntry(box, placeholder_text="https://.../?code=QZ-1001 or GRP-1001", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        payload_in.pack(fill="x", padx=18, pady=(4, 8))

        status_lbl.pack(anchor="w", padx=18, pady=(2, 10))

        def submit_payload():
            val = payload_in.get().strip()
            if not val:
                status_lbl.configure(text="⚠️ Paste a QR link or code first.", text_color="#ef4444")
                return
            dialog.destroy()
            self.handle_scanned_qr_payload(val)

        btn_row = ctk.CTkFrame(box, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=(0, 14))
        ctk.CTkButton(btn_row, text="Close", width=90, height=34, font=self.scaled_font(11), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=dialog.destroy).pack(side="left")
        ctk.CTkButton(btn_row, text="Join via QR Payload 🚀", height=34, font=self.scaled_font(12, weight="bold"), fg_color=c["accent_primary"], hover_color=c["accent_hover"], text_color="#ffffff", command=submit_payload).pack(side="right")

    # =========================================================================
    # VIEW 2: READINESS CHECK MODAL (Mirrors Web Readiness Modal)
    # =========================================================================
    def open_readiness_modal(self, quiz):
        sched = get_quiz_schedule_status(quiz)
        if not sched["can_start"]:
            messagebox.showwarning(
                "Quiz Schedule",
                f"This quiz cannot be started right now.\n\nStatus: {sched['badge']} ({sched['detail']})"
            )
            return

        c = self.get_theme_colors()

        modal = ctk.CTkToplevel(self)
        modal.title("Quiz Readiness Check")
        modal.geometry("560x520")
        modal.transient(self)
        modal.grab_set()
        modal.configure(fg_color=c["bg_primary"])

        content = ctk.CTkFrame(modal, fg_color=c["bg_card"], corner_radius=16, border_width=c["border_width"], border_color=c["card_border"])
        content.pack(fill="both", expand=True, padx=25, pady=25)

        # Header
        ctk.CTkLabel(
            content,
            text="⚡ Quiz Readiness Check",
            font=self.scaled_font(18, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w", padx=25, pady=(20, 4))

        ctk.CTkLabel(
            content,
            text=f"Selected: {quiz['title']}",
            font=self.scaled_font(13),
            text_color=c["text_cyan"]
        ).pack(anchor="w", padx=25, pady=(0, 15))

        # Metadata Chips
        meta_row = ctk.CTkFrame(content, fg_color=c["bg_card_secondary"], corner_radius=8)
        meta_row.pack(fill="x", padx=25, pady=(0, 15))

        ctk.CTkLabel(meta_row, text=f"⏱️ Duration: {quiz['durationMinutes']} Mins", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=12, pady=8)
        ctk.CTkLabel(meta_row, text=f"🎯 Pass: {quiz['passingScore']}%", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=12, pady=8)
        ctk.CTkLabel(meta_row, text=f"❓ Items: {len(quiz['questions'])}", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=12, pady=8)

        # Candidate Name Entry
        ctk.CTkLabel(
            content,
            text="Candidate Legal Name:",
            font=self.scaled_font(12, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w", padx=25, pady=(0, 4))

        name_in = ctk.CTkEntry(content, height=38, font=self.scaled_font(13), fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        name_in.insert(0, self.student_name)
        name_in.pack(fill="x", padx=25, pady=(0, 15))

        # Proctoring & Anti-Cheat Rules Box
        rules_box = ctk.CTkFrame(content, fg_color=c["bg_card_secondary"], corner_radius=10, border_width=1, border_color=c["card_border"])
        rules_box.pack(fill="x", padx=25, pady=(0, 20))

        ctk.CTkLabel(
            rules_box,
            text="🛡️ Proctoring & Security Rules",
            font=self.scaled_font(12, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w", padx=15, pady=(10, 4))

        rules = [
            "• Do not switch application windows or minimize during the exam.",
            "• Window blur events are logged as proctor violations.",
            "• Answers are autosaved with monotonic revision tracking.",
            "• Time is strictly server-authoritative; exam auto-submits on timeout."
        ]
        for r in rules:
            ctk.CTkLabel(
                rules_box,
                text=r,
                font=self.scaled_font(11),
                text_color=c["text_secondary"],
                anchor="w"
            ).pack(anchor="w", padx=15, pady=1)

        shuffle_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            content,
            text="🔀 Shuffle question order for this attempt",
            variable=shuffle_var,
            font=self.scaled_font(12, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w", padx=25, pady=(0, 8))

        # Buttons Row
        btns_row = ctk.CTkFrame(content, fg_color="transparent")
        btns_row.pack(fill="x", padx=25, pady=(6, 20))

        def on_begin():
            custom_name = name_in.get().strip()
            if custom_name:
                self.student_name = custom_name
                self.user_chip_btn.configure(text=f"👤 {self.student_name}")
            run_quiz = json.loads(json.dumps(quiz))
            if shuffle_var.get() and isinstance(run_quiz.get("questions"), list):
                random.shuffle(run_quiz["questions"])
            modal.destroy()
            self.start_live_exam(run_quiz)

        begin_btn = ctk.CTkButton(
            btns_row,
            text="Begin Examination ⚡",
            font=self.scaled_font(13, weight="bold"),
            fg_color=c["btn_cyan"],
            hover_color=c["btn_cyan_hover"],
            text_color=c["btn_cyan_text"],
            height=40,
            command=on_begin
        )
        begin_btn.pack(side="right", padx=(10, 0))

        cancel_btn = ctk.CTkButton(
            btns_row,
            text="Cancel",
            font=self.scaled_font(13),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            height=40,
            command=modal.destroy
        )
        cancel_btn.pack(side="right")

    # =========================================================================
    # VIEW 3: LIVE EXAM ARENA (Timer, Question Card, Palette, Hotkeys)
    # =========================================================================
    def start_live_exam(self, quiz):
        self.active_quiz = quiz
        self.current_q_index = 0
        self.user_answers = {}
        self.review_flags = set()
        self.cheat_violations = 0
        duration_sec = quiz["durationMinutes"] * 60
        end_dt = parse_schedule_dt(quiz.get("liveUntil", ""))
        if end_dt:
            rem_sec = int((end_dt - datetime.datetime.now()).total_seconds())
            if rem_sec < duration_sec:
                duration_sec = max(1, rem_sec)
        self.time_left_seconds = duration_sec
        self.timer_running = True

        self.switch_nav_view("exam-arena")
        self.run_timer_tick()

    def run_timer_tick(self):
        if not self.timer_running or self.current_nav_view != "exam-arena":
            return

        if self.time_left_seconds <= 0:
            self.timer_running = False
            messagebox.showinfo("Time Expired", "Exam time has expired! Finalizing assessment submission...")
            self.finalize_exam_submission()
            return

        mins = self.time_left_seconds // 60
        secs = self.time_left_seconds % 60
        timer_text = f"⏱️ {mins:02d}:{secs:02d}"

        if hasattr(self, "exam_timer_lbl") and self.exam_timer_lbl.winfo_exists():
            self.exam_timer_lbl.configure(text=timer_text)
            # Urgency state: turn red when < 60s
            if self.time_left_seconds <= 60:
                self.exam_timer_lbl.configure(text_color="#ef4444")
            else:
                self.exam_timer_lbl.configure(text_color="#38bdf8")

        self.time_left_seconds -= 1
        self.after(1000, self.run_timer_tick)

    def render_exam_arena(self):
        self.clear_workspace()
        c = self.get_theme_colors()

        if not self.active_quiz:
            self.switch_nav_view("candidate-arena")
            return

        q = self.active_quiz["questions"][self.current_q_index]
        total_q = len(self.active_quiz["questions"])

        # Main Exam Container
        exam_container = ctk.CTkFrame(self.workspace, fg_color="transparent")
        exam_container.pack(fill="both", expand=True, padx=30, pady=(15, 15))

        # Top Exam Bar
        top_bar = ctk.CTkFrame(exam_container, fg_color=c["bg_card"], corner_radius=10, border_width=c["border_width"], border_color=c["card_border"], height=58)
        top_bar.pack(fill="x", pady=(0, 15))
        top_bar.pack_propagate(False)

        top_inner = ctk.CTkFrame(top_bar, fg_color="transparent")
        top_inner.pack(fill="both", expand=True, padx=20, pady=10)

        # Left: Quiz Title & Question Index
        left_meta = ctk.CTkFrame(top_inner, fg_color="transparent")
        left_meta.pack(side="left", fill="y")

        ctk.CTkLabel(
            left_meta,
            text=f"Question {self.current_q_index + 1} of {total_q}",
            font=self.scaled_font(13, weight="bold"),
            text_color=c["text_cyan"]
        ).pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            left_meta,
            text=f"|  {self.active_quiz['title']}",
            font=self.scaled_font(13),
            text_color=c["text_primary"]
        ).pack(side="left")

        # Right: Timer & Submit
        right_tools = ctk.CTkFrame(top_inner, fg_color="transparent")
        right_tools.pack(side="right")

        mins = self.time_left_seconds // 60
        secs = self.time_left_seconds % 60
        self.exam_timer_lbl = ctk.CTkLabel(
            right_tools,
            text=f"⏱️ {mins:02d}:{secs:02d}",
            font=self.scaled_font(14, weight="bold"),
            text_color="#ef4444" if self.time_left_seconds <= 60 else c["badge_cyan_text"],
            fg_color=c["badge_cyan_bg"],
            corner_radius=6,
            padx=12,
            pady=4
        )
        self.exam_timer_lbl.pack(side="left", padx=(0, 10))

        is_marked = q["id"] in self.review_flags
        self.review_btn = ctk.CTkButton(
            right_tools,
            text="★ Marked for Review" if is_marked else "☆ Mark for Review",
            font=self.scaled_font(11, weight="bold"),
            fg_color="#f59e0b" if is_marked else c["btn_neutral"],
            hover_color="#d97706" if is_marked else c["btn_neutral_hover"],
            text_color="#000000" if is_marked else c["btn_neutral_text"],
            height=34,
            command=self.toggle_review_flag
        )
        self.review_btn.pack(side="left", padx=(0, 10))

        submit_btn = ctk.CTkButton(
            right_tools,
            text="Finish & Review →",
            font=self.scaled_font(12, weight="bold"),
            fg_color="#10b981",
            hover_color="#059669",
            text_color="#ffffff",
            height=34,
            command=self.confirm_exam_submission
        )
        submit_btn.pack(side="left")

        # Live Progress Bar
        answered_count = sum(1 for qq in self.active_quiz["questions"] if qq["id"] in self.user_answers)
        prog_ratio = (answered_count / total_q) if total_q > 0 else 0
        prog_pct = round(prog_ratio * 100)
        prog_card = ctk.CTkFrame(exam_container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        prog_card.pack(fill="x", pady=(0, 12))
        prog_lbl_row = ctk.CTkFrame(prog_card, fg_color="transparent")
        prog_lbl_row.pack(fill="x", padx=14, pady=(8, 4))
        ctk.CTkLabel(prog_lbl_row, text=f"Progress: {answered_count} / {total_q} Answered ({prog_pct}%)", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left")
        ctk.CTkLabel(prog_lbl_row, text="Shortcuts: 1-4 / A-D, ←/→, M, S", font=self.scaled_font(10), text_color=c["text_dim"]).pack(side="right")
        prog_bar = ctk.CTkProgressBar(prog_card, height=8, progress_color=c["accent_primary"])
        prog_bar.set(prog_ratio)
        prog_bar.pack(fill="x", padx=14, pady=(0, 10))

        # Split Body (Question Card Column vs Palette Matrix Column)
        body_split = ctk.CTkFrame(exam_container, fg_color="transparent")
        body_split.pack(fill="both", expand=True)

        # Question Column
        q_col = ctk.CTkScrollableFrame(
            body_split,
            fg_color=c["bg_card"],
            corner_radius=12,
            border_width=c["border_width"],
            border_color=c["card_border"]
        )
        q_col.pack(side="left", fill="both", expand=True, padx=(0, 0 if self.minimalist_focus_mode else 15))

        q_inner = ctk.CTkFrame(q_col, fg_color="transparent")
        q_inner.pack(fill="both", expand=True, padx=25, pady=22)

        # Question Prompt
        ctk.CTkLabel(
            q_inner,
            text=f"{self.current_q_index + 1}.  {q['text']}",
            font=self.scaled_font(17, weight="bold"),
            text_color=c["text_primary"],
            anchor="w",
            justify="left",
            wraplength=760 if not self.minimalist_focus_mode else 1050
        ).pack(fill="x", pady=(0, 14))

        # Code block (if present)
        if q.get("code"):
            code_card = ctk.CTkFrame(q_inner, fg_color=c["code_bg"], corner_radius=8, border_width=1, border_color=c["card_border"])
            code_card.pack(fill="x", pady=(0, 16))
            ctk.CTkLabel(
                code_card,
                text=q["code"],
                font=ctk.CTkFont(family="Consolas", size=13),
                text_color=c["code_text"],
                justify="left",
                anchor="w",
                padx=16,
                pady=12
            ).pack(fill="x")

        # Options Cards
        letters = ["A", "B", "C", "D", "E", "F"]
        current_selection = self.user_answers.get(q["id"])

        for idx, opt_text in enumerate(q["options"]):
            is_selected = current_selection == idx
            opt_frame = ctk.CTkFrame(
                q_inner,
                fg_color=c["option_selected_bg"] if is_selected else c["bg_card"],
                corner_radius=8,
                border_width=2 if is_selected else 1,
                border_color=c["option_selected_border"] if is_selected else c["card_border"]
            )
            opt_frame.pack(fill="x", pady=6)

            opt_row = ctk.CTkFrame(opt_frame, fg_color="transparent")
            opt_row.pack(fill="x", padx=16, pady=12)

            # Circular marker
            marker = ctk.CTkLabel(
                opt_row,
                text=letters[idx] if idx < len(letters) else str(idx + 1),
                font=self.scaled_font(12, weight="bold"),
                text_color="#ffffff" if is_selected else c["text_secondary"],
                fg_color=c["accent_primary"] if is_selected else c["bg_card_secondary"],
                corner_radius=12,
                width=28,
                height=28
            )
            marker.pack(side="left", padx=(0, 14))

            # Option text
            opt_lbl = ctk.CTkLabel(
                opt_row,
                text=opt_text,
                font=self.scaled_font(14, weight="bold" if is_selected else "normal"),
                text_color=c["text_primary"],
                anchor="w",
                justify="left"
            )
            opt_lbl.pack(side="left", fill="x", expand=True)

            # Hotkey badge
            hotkey_chip = ctk.CTkLabel(
                opt_row,
                text=f"[{idx + 1} / {letters[idx]}]",
                font=self.scaled_font(10, weight="bold"),
                text_color=c["text_dim"]
            )
            hotkey_chip.pack(side="right")

            # Click binding
            for w in [opt_frame, opt_row, marker, opt_lbl, hotkey_chip]:
                w.bind("<Button-1>", lambda e, opt_idx=idx: self.handle_option_selection(opt_idx))

        # Prev / Next Navigation Row
        nav_row = ctk.CTkFrame(q_inner, fg_color="transparent")
        nav_row.pack(fill="x", pady=(22, 10))

        prev_btn = ctk.CTkButton(
            nav_row,
            text="← Previous Question",
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            state="normal" if self.current_q_index > 0 else "disabled",
            height=38,
            command=lambda: self.navigate_question(-1)
        )
        prev_btn.pack(side="left")

        next_btn = ctk.CTkButton(
            nav_row,
            text="Finish & Review" if self.current_q_index == total_q - 1 else "Next Question →",
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["accent_primary"],
            hover_color=c["accent_hover"],
            text_color="#ffffff",
            height=38,
            command=lambda: self.navigate_question(1)
        )
        next_btn.pack(side="right")

        # Palette Column (Collapsed in Minimalist Mode)
        if not self.minimalist_focus_mode:
            palette_frame = ctk.CTkFrame(
                body_split,
                fg_color=c["bg_card"],
                corner_radius=12,
                border_width=c["border_width"],
                border_color=c["card_border"],
                width=260
            )
            palette_frame.pack(side="right", fill="y")
            palette_frame.pack_propagate(False)

            p_inner = ctk.CTkFrame(palette_frame, fg_color="transparent")
            p_inner.pack(fill="both", expand=True, padx=16, pady=16)

            ctk.CTkLabel(
                p_inner,
                text="Question Palette",
                font=self.scaled_font(13, weight="bold"),
                text_color=c["text_primary"]
            ).pack(anchor="w", pady=(0, 12))

            grid_box = ctk.CTkFrame(p_inner, fg_color="transparent")
            grid_box.pack(fill="x", pady=(0, 16))

            cols = 4
            for i, question in enumerate(self.active_quiz["questions"]):
                row_idx = i // cols
                col_idx = i % cols

                # Determine badge color
                if i == self.current_q_index:
                    btn_color = c["palette_current"]
                    btn_text_color = "#ffffff"
                elif question["id"] in self.user_answers:
                    btn_color = c["palette_answered"]
                    btn_text_color = "#ffffff"
                elif question["id"] in self.review_flags:
                    btn_color = c["palette_review"]
                    btn_text_color = "#000000"
                else:
                    btn_color = c["palette_unanswered"]
                    btn_text_color = c["palette_unanswered_text"]

                p_btn = ctk.CTkButton(
                    grid_box,
                    text=str(i + 1),
                    width=46,
                    height=38,
                    corner_radius=8,
                    font=self.scaled_font(12, weight="bold"),
                    fg_color=btn_color,
                    text_color=btn_text_color,
                    hover_color=c["btn_cyan_hover"],
                    command=lambda target_idx=i: self.jump_to_question(target_idx)
                )
                p_btn.grid(row=row_idx, column=col_idx, padx=3, pady=3)

            # Palette Legend
            legend_box = ctk.CTkFrame(p_inner, fg_color=c["bg_card_secondary"], corner_radius=8)
            legend_box.pack(fill="x", side="bottom", pady=(10, 0))

            legends = [
                ("● Answered", "#10b981"),
                ("● Marked for Review", "#f59e0b"),
                ("● Current Question", c["palette_current"]),
                ("● Unanswered", c["text_dim"])
            ]
            for leg_text, leg_color in legends:
                ctk.CTkLabel(
                    legend_box,
                    text=leg_text,
                    font=self.scaled_font(10, weight="bold"),
                    text_color=leg_color
                ).pack(anchor="w", padx=12, pady=2)

        # Bottom Shortcut Strip
        shortcut_strip = ctk.CTkFrame(exam_container, fg_color=c["bg_card"], corner_radius=8, height=36)
        shortcut_strip.pack(fill="x", pady=(12, 0))
        shortcut_strip.pack_propagate(False)

        legend_text = "[1-4 / A-D] Select Option   |   [← / P] Previous   |   [→ / N] Next   |   [M] Mark Review   |   [S] Submit   |   [F] Minimalist Focus"
        ctk.CTkLabel(
            shortcut_strip,
            text=legend_text,
            font=self.scaled_font(11, weight="bold"),
            text_color="#94a3b8"
        ).pack(side="left", padx=16, pady=8)

    def handle_option_selection(self, opt_idx):
        if not self.active_quiz:
            return
        q_id = self.active_quiz["questions"][self.current_q_index]["id"]
        self.user_answers[q_id] = opt_idx
        self.render_exam_arena()

    def toggle_review_flag(self):
        if not self.active_quiz:
            return
        q_id = self.active_quiz["questions"][self.current_q_index]["id"]
        if q_id in self.review_flags:
            self.review_flags.remove(q_id)
        else:
            self.review_flags.add(q_id)
        self.render_exam_arena()

    def navigate_question(self, direction):
        if not self.active_quiz:
            return
        target = self.current_q_index + direction
        total_q = len(self.active_quiz["questions"])
        if 0 <= target < total_q:
            self.current_q_index = target
            self.render_exam_arena()
        elif target >= total_q:
            self.confirm_exam_submission()

    def jump_to_question(self, index):
        if self.active_quiz and 0 <= index < len(self.active_quiz["questions"]):
            self.current_q_index = index
            self.render_exam_arena()

    def confirm_exam_submission(self):
        total_q = len(self.active_quiz["questions"])
        answered_q = len(self.user_answers)
        unanswered = total_q - answered_q

        msg = f"Are you sure you want to finalize your exam?\n\n• Total Questions: {total_q}\n• Answered: {answered_q}\n• Unanswered: {unanswered}\n• Proctor Violations: {self.cheat_violations}"
        if messagebox.askyesno("Confirm Final Submission", msg):
            self.finalize_exam_submission()

    def finalize_exam_submission(self):
        self.timer_running = False
        quiz = self.active_quiz
        questions = quiz["questions"]

        # Deterministic grading
        score = 0
        review_details = []
        for idx, q in enumerate(questions):
            q_id = q["id"]
            user_sel = self.user_answers.get(q_id)
            correct_idx = q["correct"]
            is_correct = (user_sel == correct_idx)
            if is_correct:
                score += 1

            review_details.append({
                "index": idx + 1,
                "text": q["text"],
                "options": q["options"],
                "userSelection": user_sel,
                "correctSelection": correct_idx,
                "isCorrect": is_correct,
                "explanation": q.get("explanation", "")
            })

        total = len(questions)
        attempted_questions = sum(1 for q in questions if self.user_answers.get(q["id"]) is not None)
        percentage = round((score / total) * 100) if total > 0 else 0
        passed = percentage >= quiz["passingScore"]

        attempt_record = {
            "id": f"att-{int(time.time() * 1000)}",
            "quizId": quiz["id"],
            "joinCode": quiz["joinCode"],
            "quizTitle": quiz["title"],
            "teacherName": quiz["teacherName"],
            "studentName": self.student_name,
            "score": score,
            "totalQuestions": total,
            "attemptedQuestions": attempted_questions,
            "answers": dict(self.user_answers),
            "percentage": percentage,
            "passed": passed,
            "cheatViolations": self.cheat_violations
        }
        self.db.record_attempt(attempt_record)

        self.last_attempt_result = {
            "attempt": attempt_record,
            "review": review_details
        }
        self.active_quiz = None
        self.switch_nav_view("result-scorecard")

    # =========================================================================
    # VIEW 4: RESULT SCORECARD & DETAILED EXPLANATIONS (Mirrors Web Result)
    # =========================================================================
    def render_result_scorecard(self):
        self.clear_workspace()
        c = self.get_theme_colors()

        if not self.last_attempt_result:
            self.switch_nav_view("candidate-arena")
            return

        attempt = self.last_attempt_result["attempt"]
        reviews = self.last_attempt_result["review"]

        scroll = ctk.CTkScrollableFrame(self.workspace, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=40, pady=(20, 30))

        # Result Summary Card
        card = ctk.CTkFrame(
            scroll,
            fg_color=c["bg_card"],
            corner_radius=16,
            border_width=c["border_width"],
            border_color=c["card_border"]
        )
        card.pack(fill="x", pady=(10, 20))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=30, pady=25)

        # Status badge
        is_passed = attempt["passed"]
        status_badge = ctk.CTkLabel(
            inner,
            text="PASSED 🏆" if is_passed else "NEEDS IMPROVEMENT",
            font=self.scaled_font(12, weight="bold"),
            text_color="#ffffff",
            fg_color="#10b981" if is_passed else "#ef4444",
            corner_radius=8,
            padx=14,
            pady=4
        )
        status_badge.pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            inner,
            text=attempt["quizTitle"],
            font=self.scaled_font(22, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            inner,
            text=f"Candidate: {attempt['studentName']}   |   Evaluator: {attempt['teacherName']}",
            font=self.scaled_font(13),
            text_color=c["text_secondary"]
        ).pack(anchor="w", pady=(2, 16))

        # Score Gauge Box
        gauge_box = ctk.CTkFrame(inner, fg_color=c["bg_card_secondary"], corner_radius=12)
        gauge_box.pack(fill="x", pady=(0, 18))

        g_inner = ctk.CTkFrame(gauge_box, fg_color="transparent")
        g_inner.pack(fill="x", padx=25, pady=16)

        ctk.CTkLabel(
            g_inner,
            text=f"{attempt['percentage']}%",
            font=self.scaled_font(36, weight="bold"),
            text_color="#10b981" if is_passed else "#ef4444"
        ).pack(side="left", padx=(0, 20))

        attempted_q = attempt.get("attemptedQuestions", attempt["totalQuestions"])
        stats_meta = f"Score: {attempt['score']} / {attempt['totalQuestions']} Correct Points   •   Attempted: {attempted_q} / {attempt['totalQuestions']}\nPassing Standard: 70%\nProctor Violations: {attempt['cheatViolations']}"
        ctk.CTkLabel(
            g_inner,
            text=stats_meta,
            font=self.scaled_font(13),
            text_color=c["text_primary"],
            justify="left"
        ).pack(side="left")

        # Action Buttons
        act_row = ctk.CTkFrame(inner, fg_color="transparent")
        act_row.pack(fill="x")

        cert_btn = ctk.CTkButton(
            act_row,
            text="📜 Download Certificate",
            font=self.scaled_font(13, weight="bold"),
            fg_color=c["btn_cyan"],
            hover_color=c["btn_cyan_hover"],
            text_color=c["btn_cyan_text"],
            height=40,
            command=lambda a=attempt: self.generate_certificate_png(a["studentName"], a["quizTitle"], a["percentage"])
        )
        cert_btn.pack(side="left", padx=(0, 10))

        back_btn = ctk.CTkButton(
            act_row,
            text="Return to Candidate Arena 🎓",
            font=self.scaled_font(13, weight="bold"),
            fg_color=c["accent_primary"],
            hover_color=c["accent_hover"],
            text_color="#ffffff",
            height=40,
            command=lambda: self.switch_nav_view("candidate-arena")
        )
        back_btn.pack(side="left", padx=(0, 10))

        export_btn = ctk.CTkButton(
            act_row,
            text="Export Gradebook CSV 📥",
            font=self.scaled_font(13),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            height=40,
            command=self.handle_export_csv
        )
        export_btn.pack(side="left")

        # Question-by-Question Review Header
        ctk.CTkLabel(
            scroll,
            text="Detailed Question Review & Explanations:",
            font=self.scaled_font(18, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w", pady=(15, 12))

        # Review Cards
        for item in reviews:
            rev_card = ctk.CTkFrame(
                scroll,
                fg_color=c["bg_card"],
                corner_radius=10,
                border_width=1,
                border_color="#10b981" if item["isCorrect"] else "#ef4444"
            )
            rev_card.pack(fill="x", pady=8)

            r_inner = ctk.CTkFrame(rev_card, fg_color="transparent")
            r_inner.pack(fill="x", padx=20, pady=16)

            # Header row
            r_top = ctk.CTkFrame(r_inner, fg_color="transparent")
            r_top.pack(fill="x", pady=(0, 6))

            ctk.CTkLabel(
                r_top,
                text=f"Question {item['index']}",
                font=self.scaled_font(14, weight="bold"),
                text_color=c["text_primary"]
            ).pack(side="left")

            badge_text = "Correct ✅" if item["isCorrect"] else ("Skipped ⚠️" if item["userSelection"] is None else "Incorrect ❌")
            badge_color = "#10b981" if item["isCorrect"] else ("#f59e0b" if item["userSelection"] is None else "#ef4444")
            ctk.CTkLabel(
                r_top,
                text=badge_text,
                font=self.scaled_font(11, weight="bold"),
                text_color=badge_color,
                fg_color=c["bg_card_secondary"],
                corner_radius=6,
                padx=8,
                pady=2
            ).pack(side="right")

            ctk.CTkLabel(
                r_inner,
                text=item["text"],
                font=self.scaled_font(14, weight="bold"),
                text_color=c["text_primary"],
                anchor="w",
                justify="left"
            ).pack(fill="x", pady=(0, 10))

            user_ans_str = item["options"][item["userSelection"]] if item["userSelection"] is not None else "Not Answered"
            correct_ans_str = item["options"][item["correctSelection"]]

            ctk.CTkLabel(
                r_inner,
                text=f"Your Answer: {user_ans_str}",
                font=self.scaled_font(12),
                text_color="#10b981" if item["isCorrect"] else "#ef4444",
                anchor="w"
            ).pack(fill="x")

            ctk.CTkLabel(
                r_inner,
                text=f"Correct Answer: {correct_ans_str}",
                font=self.scaled_font(12, weight="bold"),
                text_color="#10b981",
                anchor="w"
            ).pack(fill="x", pady=(2, 8))

            if item.get("explanation"):
                exp_box = ctk.CTkFrame(r_inner, fg_color=c["badge_cyan_bg"], corner_radius=6)
                exp_box.pack(fill="x", pady=(4, 0))
                ctk.CTkLabel(
                    exp_box,
                    text=f"💡 Explanation: {item['explanation']}",
                    font=self.scaled_font(12),
                    text_color=c["badge_cyan_text"],
                    anchor="w",
                    justify="left",
                    padx=12,
                    pady=8
                ).pack(fill="x")

    # =========================================================================
    # VIEW 5: EXAMINER STUDIO (Dashboard, Creator, AI Synthesizer & Reports)
    # =========================================================================
    def render_examiner_studio(self):
        self.clear_workspace()
        c = self.get_theme_colors()

        scroll = ctk.CTkScrollableFrame(self.workspace, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=40, pady=(20, 30))

        # Header Row
        header_row = ctk.CTkFrame(scroll, fg_color="transparent")
        header_row.pack(fill="x", pady=(10, 20))

        left_hero = ctk.CTkFrame(header_row, fg_color="transparent")
        left_hero.pack(side="left", fill="y", anchor="w")

        ctk.CTkLabel(
            left_hero,
            text="Examiner Studio & Quiz Builder",
            font=self.scaled_font(24, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            left_hero,
            text="Synthesize AI quizzes, manage join codes & QR codes, and inspect live gradebook analytics.",
            font=self.scaled_font(13),
            text_color=c["text_secondary"]
        ).pack(anchor="w", pady=(2, 0))

        # Metrics Overview Row
        stats = self.db.get_global_stats()
        metrics_row = ctk.CTkFrame(scroll, fg_color="transparent")
        metrics_row.pack(fill="x", pady=(0, 25))

        metrics_data = [
            ("Total Quizzes", f"{stats['totalQuizzes']} Quizzes", c["text_cyan"]),
            ("Total Submissions", f"{stats['totalAttempts']} Attempts", c["accent_primary"]),
            ("Average Pass Rate", f"{stats['passRate']}% Passed", "#10b981"),
            ("Active Students", f"{stats['activeStudents']} Candidates", "#f59e0b")
        ]

        for title, val, col in metrics_data:
            m_card = ctk.CTkFrame(metrics_row, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
            m_card.pack(side="left", fill="both", expand=True, padx=6)

            m_inner = ctk.CTkFrame(m_card, fg_color="transparent")
            m_inner.pack(fill="both", expand=True, padx=18, pady=16)

            ctk.CTkLabel(m_inner, text=title, font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w")
            ctk.CTkLabel(m_inner, text=val, font=self.scaled_font(20, weight="bold"), text_color=col).pack(anchor="w", pady=(4, 0))

        # Action Toolbar (New Assessment, AI Generator, CSV Export, DB Backup)
        tool_bar = ctk.CTkFrame(scroll, fg_color=c["bg_card"], corner_radius=10, border_width=c["border_width"], border_color=c["card_border"])
        tool_bar.pack(fill="x", pady=(0, 20))

        t_inner = ctk.CTkFrame(tool_bar, fg_color="transparent")
        t_inner.pack(fill="x", padx=16, pady=12)

        ctk.CTkButton(
            t_inner,
            text="+ Create Quiz",
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["accent_primary"],
            hover_color=c["accent_hover"],
            text_color="#ffffff",
            command=self.open_create_quiz_dialog
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            t_inner,
            text="🤖 AI Quiz Synthesizer",
            font=self.scaled_font(12, weight="bold"),
            fg_color=c["btn_cyan"],
            hover_color=c["btn_cyan_hover"],
            text_color=c["btn_cyan_text"],
            command=self.open_ai_synthesizer_dialog
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            t_inner,
            text="📂 Import JSON",
            font=self.scaled_font(12),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            command=self.handle_import_quiz_json
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            t_inner,
            text="📥 Export Gradebook CSV",
            font=self.scaled_font(12),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            command=self.handle_export_csv
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            t_inner,
            text="💾 Database Snapshot",
            font=self.scaled_font(12),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            command=self.handle_db_backup
        ).pack(side="left")

        # Active Quizzes & Student Join Codes Showcase + Search
        quiz_hdr_row = ctk.CTkFrame(scroll, fg_color="transparent")
        quiz_hdr_row.pack(fill="x", pady=(10, 8))

        ctk.CTkLabel(
            quiz_hdr_row,
            text="Active Quizzes & Student Join Codes:",
            font=self.scaled_font(16, weight="bold"),
            text_color=c["text_primary"]
        ).pack(side="left")

        ex_quiz_search = ctk.CTkEntry(
            quiz_hdr_row,
            placeholder_text="🔍 Filter quizzes by title, category, or code...",
            width=290,
            height=34,
            font=self.scaled_font(11),
            fg_color=c["bg_card"],
            text_color=c["text_primary"],
            border_color=c["card_border"]
        )
        ex_quiz_search.pack(side="right")

        all_quizzes = self.db.get_all_quizzes()
        quiz_grid = ctk.CTkFrame(scroll, fg_color="transparent")
        quiz_grid.pack(fill="x", pady=(0, 20))

        def render_examiner_quiz_cards():
            for w in quiz_grid.winfo_children():
                w.destroy()

            q_query = ex_quiz_search.get().strip().lower()
            visible_quizzes = [
                qz for qz in all_quizzes
                if not q_query
                or q_query in qz.get("title", "").lower()
                or q_query in qz.get("category", "").lower()
                or q_query in qz.get("joinCode", "").lower()
            ]

            if not visible_quizzes:
                ctk.CTkLabel(quiz_grid, text="No quizzes matched your filter.", font=self.scaled_font(12), text_color=c["text_secondary"]).pack(pady=16)
                return

            for q in visible_quizzes:
                q_card = ctk.CTkFrame(quiz_grid, fg_color=c["bg_card"], corner_radius=10, border_width=c["border_width"], border_color=c["card_border"])
                q_card.pack(fill="x", pady=4)

                q_row = ctk.CTkFrame(q_card, fg_color="transparent")
                q_row.pack(fill="x", padx=16, pady=10)

                # Left: Title and metadata
                q_left = ctk.CTkFrame(q_row, fg_color="transparent")
                q_left.pack(side="left", fill="both", expand=True)

                ctk.CTkLabel(q_left, text=q["title"], font=self.scaled_font(13, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
                ctk.CTkLabel(
                    q_left,
                    text=f"📂 {q.get('category', 'General')}  •  ⏱️ {q.get('durationMinutes', 10)} Mins  •  📝 {len(q.get('questions', []))} Questions  •  🎯 Pass: {q.get('passingScore', 70)}%",
                    font=self.scaled_font(11),
                    text_color=c["text_secondary"]
                ).pack(anchor="w", pady=(2, 0))
                ex_sched = get_quiz_schedule_status(q)
                if ex_sched["state"] != "always":
                    ctk.CTkLabel(
                        q_left,
                        text=f"📅 {ex_sched['badge']}  •  {ex_sched['detail']}",
                        font=self.scaled_font(10, weight="bold"),
                        text_color="#10b981" if ex_sched["state"] == "live" else ("#f59e0b" if ex_sched["state"] == "upcoming" else "#ef4444")
                    ).pack(anchor="w", pady=(2, 0))

                # Right: Code badge and action buttons
                code_str = q.get("joinCode") or "QZ-1001"
                q_right = ctk.CTkFrame(q_row, fg_color="transparent")
                q_right.pack(side="right")

                code_badge = ctk.CTkFrame(q_right, fg_color=c["bg_card_secondary"], corner_radius=8, border_width=1, border_color=c["card_border"])
                code_badge.pack(side="left", padx=(0, 8))

                ctk.CTkLabel(
                    code_badge,
                    text=f"🔑 CODE: {code_str}",
                    font=self.scaled_font(12, weight="bold"),
                    text_color=c["accent_primary"],
                    padx=10,
                    pady=4
                ).pack()

                def make_copy_handler(cd=code_str, ttl=q["title"]):
                    def _cp():
                        self.clipboard_clear()
                        self.clipboard_append(cd)
                        messagebox.showinfo("Join Code Copied", f"Join Code '{cd}' for '{ttl}' copied to clipboard!\n\nStudents can enter this code in the Candidate Arena to join.")
                    return _cp

                ctk.CTkButton(
                    q_right,
                    text="📋 Copy",
                    width=70,
                    height=30,
                    font=self.scaled_font(11, weight="bold"),
                    fg_color=c["btn_neutral"],
                    hover_color=c["btn_neutral_hover"],
                    text_color=c["btn_neutral_text"],
                    command=make_copy_handler(code_str, q["title"])
                ).pack(side="left", padx=(0, 6))

                ctk.CTkButton(
                    q_right,
                    text="📱 QR",
                    width=66,
                    height=30,
                    font=self.scaled_font(11, weight="bold"),
                    fg_color=c["btn_cyan"],
                    hover_color=c["btn_cyan_hover"],
                    text_color=c["btn_cyan_text"],
                    command=lambda quiz=q: self.open_qr_share_dialog(quiz)
                ).pack(side="left", padx=(0, 6))

                ctk.CTkButton(
                    q_right,
                    text="✏️ Edit",
                    width=66,
                    height=30,
                    font=self.scaled_font(11),
                    fg_color=c["btn_neutral"],
                    hover_color=c["btn_neutral_hover"],
                    text_color=c["btn_neutral_text"],
                    command=lambda quiz=q: self.open_quiz_editor_dialog(quiz)
                ).pack(side="left", padx=(0, 6))

                ctk.CTkButton(
                    q_right,
                    text="🖨️ Paper",
                    width=72,
                    height=30,
                    font=self.scaled_font(11),
                    fg_color=c["btn_neutral"],
                    hover_color=c["btn_neutral_hover"],
                    text_color=c["btn_neutral_text"],
                    command=lambda quiz=q: self.handle_export_question_paper(quiz)
                ).pack(side="left", padx=(0, 6))

                ctk.CTkButton(
                    q_right,
                    text="💾 JSON",
                    width=70,
                    height=30,
                    font=self.scaled_font(11),
                    fg_color=c["btn_neutral"],
                    hover_color=c["btn_neutral_hover"],
                    text_color=c["btn_neutral_text"],
                    command=lambda quiz=q: self.handle_export_quiz_json(quiz)
                ).pack(side="left", padx=(0, 6))

                ctk.CTkButton(
                    q_right,
                    text="🗑️",
                    width=36,
                    height=30,
                    font=self.scaled_font(11),
                    fg_color="#ef4444",
                    hover_color="#dc2626",
                    text_color="#ffffff",
                    command=lambda quiz=q: self.handle_delete_quiz(quiz)
                ).pack(side="left")

        ex_quiz_search.bind("<KeyRelease>", lambda _: render_examiner_quiz_cards())
        render_examiner_quiz_cards()

        # Class Gradebook & Submissions Table
        ctk.CTkLabel(
            scroll,
            text="Student Submissions & Class Gradebook Roster:",
            font=self.scaled_font(16, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w", pady=(15, 6))

        # Filter and Search Bar for Submissions
        filter_bar = ctk.CTkFrame(scroll, fg_color=c["bg_card"], corner_radius=10, border_width=c["border_width"], border_color=c["card_border"])
        filter_bar.pack(fill="x", pady=(0, 10))

        fb_inner = ctk.CTkFrame(filter_bar, fg_color="transparent")
        fb_inner.pack(fill="x", padx=16, pady=10)

        ctk.CTkLabel(fb_inner, text="Filter by Quiz:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))

        quiz_filter_opts = ["All Quizzes"] + [f"{q.get('joinCode', 'QZ')}: {q['title']}" for q in all_quizzes]
        quiz_filter_menu = ctk.CTkOptionMenu(
            fb_inner,
            values=quiz_filter_opts,
            height=32,
            width=240,
            font=self.scaled_font(11),
            fg_color=c["bg_card_secondary"],
            text_color=c["text_primary"],
            button_color=c["card_border"]
        )
        quiz_filter_menu.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(fb_inner, text="Search Student:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))
        search_student_entry = ctk.CTkEntry(
            fb_inner,
            placeholder_text="Enter student name...",
            height=32,
            width=200,
            font=self.scaled_font(11),
            fg_color=c["bg_card_secondary"],
            text_color=c["text_primary"],
            border_color=c["card_border"]
        )
        search_student_entry.pack(side="left", padx=(0, 12))

        table_card = ctk.CTkFrame(scroll, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        table_card.pack(fill="x", pady=(0, 20))

        all_reports = self.db.get_teacher_reports()

        def render_roster_rows():
            for widget in table_card.winfo_children():
                widget.destroy()

            selected_filter = quiz_filter_menu.get()
            search_query = search_student_entry.get().strip().lower()

            filtered = all_reports
            if selected_filter != "All Quizzes":
                code_part = selected_filter.split(":")[0].strip().upper()
                filtered = [r for r in filtered if r.get("joinCode", "").upper() == code_part or code_part in r.get("quizTitle", "").upper()]

            if search_query:
                filtered = [r for r in filtered if search_query in r.get("studentName", "").lower()]

            if not filtered:
                ctk.CTkLabel(table_card, text="No candidate submissions matching current filters.", font=self.scaled_font(13), text_color=c["text_secondary"]).pack(pady=30)
                return

            # Table Header
            th_frame = ctk.CTkFrame(table_card, fg_color=c["table_header_bg"], corner_radius=0)
            th_frame.pack(fill="x")

            headers = [("Candidate", 140), ("Quiz", 165), ("Code", 76), ("Marks", 68), ("Attempted", 78), ("Percent", 68), ("Status", 84), ("Violations", 68), ("Date", 115), ("Actions", 140)]
            for h_title, h_width in headers:
                lbl = ctk.CTkLabel(th_frame, text=h_title, font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"], width=h_width, anchor="w")
                lbl.pack(side="left", padx=6, pady=8)

            for idx, r in enumerate(filtered[:25]):
                row_frame = ctk.CTkFrame(table_card, fg_color=c["bg_card"] if idx % 2 == 0 else c["table_row_alt"], corner_radius=0)
                row_frame.pack(fill="x")

                passed = r["passed"]
                attempted_q = r.get("attemptedQuestions", r["totalQuestions"])
                vals = [
                    (r["studentName"], 140, c["text_primary"]),
                    (r["quizTitle"], 165, c["text_cyan"]),
                    (r.get("joinCode", "QZ-1001"), 76, c["accent_primary"]),
                    (f"{r['score']} / {r['totalQuestions']}", 68, c["text_primary"]),
                    (f"{attempted_q} / {r['totalQuestions']}", 78, c["text_cyan"]),
                    (f"{r['percentage']}%", 68, "#10b981" if passed else "#ef4444"),
                    ("PASSED 🏆" if passed else "FAILED", 84, "#10b981" if passed else "#ef4444"),
                    (str(r["cheatViolations"]), 68, "#f59e0b" if r["cheatViolations"] > 0 else c["text_dim"]),
                    (r["submittedAt"][:16] if r["submittedAt"] else "", 115, c["text_secondary"])
                ]
                for v_text, v_width, v_color in vals:
                    ctk.CTkLabel(row_frame, text=v_text, font=self.scaled_font(11), text_color=v_color, width=v_width, anchor="w").pack(side="left", padx=6, pady=7)

                act_cell = ctk.CTkFrame(row_frame, fg_color="transparent")
                act_cell.pack(side="left", padx=6, pady=5)

                ctk.CTkButton(
                    act_cell,
                    text="📊 Details",
                    width=68,
                    height=26,
                    font=self.scaled_font(10, weight="bold"),
                    fg_color=c["btn_cyan"],
                    hover_color=c["btn_cyan_hover"],
                    text_color=c["btn_cyan_text"],
                    command=lambda rec=r: self.open_attempt_detail_dialog(rec)
                ).pack(side="left", padx=(0, 4))

                ctk.CTkButton(
                    act_cell,
                    text="📜 Cert",
                    width=56,
                    height=26,
                    font=self.scaled_font(10, weight="bold"),
                    fg_color=c["btn_neutral"],
                    hover_color=c["btn_neutral_hover"],
                    text_color=c["btn_neutral_text"],
                    command=lambda rec=r: self.generate_certificate_png(rec["studentName"], rec["quizTitle"], rec["percentage"])
                ).pack(side="left")

        quiz_filter_menu.configure(command=lambda _: render_roster_rows())
        search_student_entry.bind("<KeyRelease>", lambda _: render_roster_rows())

        ctk.CTkButton(
            fb_inner,
            text="🔄 Refresh",
            width=80,
            height=32,
            font=self.scaled_font(11),
            fg_color=c["btn_neutral"],
            hover_color=c["btn_neutral_hover"],
            text_color=c["btn_neutral_text"],
            command=render_roster_rows
        ).pack(side="left")

        render_roster_rows()

    # =========================================================================
    # VIEW 6: ENTERPRISE ADMIN PANEL (User Governance, Analytics & Reports)
    # =========================================================================
    def render_admin_panel(self):
        self.clear_workspace()
        c = self.get_theme_colors()

        scroll = ctk.CTkScrollableFrame(self.workspace, fg_color="transparent", corner_radius=0)
        scroll.pack(fill="both", expand=True, padx=25, pady=(15, 25))

        # Admin Header
        header_row = ctk.CTkFrame(scroll, fg_color="transparent")
        header_row.pack(fill="x", pady=(0, 15))

        left_hero = ctk.CTkFrame(header_row, fg_color="transparent")
        left_hero.pack(side="left", fill="y", anchor="w")

        badge = ctk.CTkLabel(
            left_hero,
            text="ENTERPRISE GOVERNANCE & TELEMETRY",
            font=self.scaled_font(9, weight="bold"),
            fg_color=c["badge_cyan_bg"],
            text_color=c["badge_cyan_text"],
            corner_radius=4,
            padx=8,
            pady=3
        )
        badge.pack(anchor="w", pady=(0, 3))

        ctk.CTkLabel(
            left_hero,
            text="Platform Administration Console",
            font=self.scaled_font(22, weight="bold"),
            text_color=c["text_primary"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            left_hero,
            text="Candidate governance, individual scorecard diagnostics, and quiz performance telemetry.",
            font=self.scaled_font(11),
            text_color=c["text_secondary"]
        ).pack(anchor="w")

        right_actions = ctk.CTkFrame(header_row, fg_color="transparent")
        right_actions.pack(side="right", anchor="e")

        ctk.CTkButton(
            right_actions,
            text="Export Roster CSV",
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            height=32,
            corner_radius=6,
            command=self.export_admin_users_csv
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right_actions,
            text="Export Submissions CSV",
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            height=32,
            corner_radius=6,
            command=self.export_admin_submissions_csv
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right_actions,
            text="Refresh",
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["accent_primary"],
            text_color="#ffffff",
            hover_color=c["accent_hover"],
            height=32,
            width=76,
            corner_radius=6,
            command=self.render_admin_panel
        ).pack(side="left", padx=4)

        # Sub-Navigation Tabs Row
        subnav_card = ctk.CTkFrame(scroll, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        subnav_card.pack(fill="x", pady=(0, 15))

        subnav_inner = ctk.CTkFrame(subnav_card, fg_color="transparent")
        subnav_inner.pack(fill="x", padx=8, pady=6)

        def switch_sub(sub_id):
            self.admin_sub_view = sub_id
            self.render_admin_panel()

        tabs = [
            ("users", "Candidates & Faculty Roster"),
            ("quizzes", "Quiz Performance Telemetry"),
            ("submissions", "Global Submissions Audit Log")
        ]

        for tab_id, tab_label in tabs:
            is_active = (self.admin_sub_view == tab_id)
            btn = ctk.CTkButton(
                subnav_inner,
                text=tab_label,
                font=self.scaled_font(11, weight="bold" if is_active else "normal"),
                fg_color=c["accent_primary"] if is_active else "transparent",
                text_color="#ffffff" if is_active else c["text_secondary"],
                hover_color=c["accent_hover"] if is_active else c["bg_card_hover"],
                height=32,
                corner_radius=6,
                command=lambda tid=tab_id: switch_sub(tid)
            )
            btn.pack(side="left", padx=3)

        # Sub-view container
        content_box = ctk.CTkFrame(scroll, fg_color="transparent")
        content_box.pack(fill="both", expand=True)

        if self.admin_sub_view == "quizzes":
            self._render_admin_quizzes_view(content_box, c)
        elif self.admin_sub_view == "submissions":
            self._render_admin_submissions_view(content_box, c)
        else:
            self._render_admin_users_view(content_box, c)

    def _render_admin_users_view(self, container, c):
        users = self.db.get_admin_users_with_stats()

        # Top KPI Cards
        total_users = len(users)
        total_students = sum(1 for u in users if u["role"] == "student")
        total_faculty = sum(1 for u in users if u["role"] in ["faculty", "teacher", "examiner"])
        total_violations = sum(u["total_violations"] for u in users)

        kpis_row = ctk.CTkFrame(container, fg_color="transparent")
        kpis_row.pack(fill="x", pady=(0, 15))

        kpi_defs = [
            ("TOTAL ACCOUNTS", str(total_users), "Registered users", c["text_cyan"], "#3b82f6"),
            ("ACTIVE CANDIDATES", str(total_students), "Enrolled quiz takers", "#10b981", "#10b981"),
            ("FACULTY EXAMINERS", str(total_faculty), "Assessment creators", "#8b5cf6", "#8b5cf6"),
            ("PROCTOR ALERTS", str(total_violations), "Recorded infractions", "#f59e0b" if total_violations > 0 else c["text_secondary"], "#f59e0b")
        ]

        for title, val, sub, val_col, stripe_col in kpi_defs:
            card = ctk.CTkFrame(kpis_row, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
            card.pack(side="left", fill="both", expand=True, padx=4)
            ctk.CTkFrame(card, height=3, fg_color=stripe_col, corner_radius=0).pack(fill="x")
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="both", expand=True, padx=14, pady=(8, 12))
            ctk.CTkLabel(inner, text=title, font=self.scaled_font(9, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w")
            ctk.CTkLabel(inner, text=val, font=self.scaled_font(24, weight="bold"), text_color=val_col).pack(anchor="w", pady=(1, 0))
            ctk.CTkLabel(inner, text=sub, font=self.scaled_font(10), text_color=c["text_dim"]).pack(anchor="w")

        # Filters Card
        filter_card = ctk.CTkFrame(container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        filter_card.pack(fill="x", pady=(0, 12))
        filter_inner = ctk.CTkFrame(filter_card, fg_color="transparent")
        filter_inner.pack(fill="x", padx=14, pady=8)

        ctk.CTkLabel(filter_inner, text="Search:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))
        search_entry = ctk.CTkEntry(
            filter_inner,
            width=280,
            height=34,
            corner_radius=6,
            placeholder_text="Search name, username, dept, user ID...",
            fg_color=c["bg_card_secondary"],
            text_color=c["text_primary"],
            border_color=c["card_border"],
            font=self.scaled_font(11)
        )
        if self.admin_user_search_q:
            search_entry.insert(0, self.admin_user_search_q)
        search_entry.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(filter_inner, text="Role:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))
        role_options = ["All Roles", "Student", "Faculty", "Admin"]
        role_menu = ctk.CTkOptionMenu(
            filter_inner,
            values=role_options,
            width=130,
            height=34,
            corner_radius=6,
            fg_color=c["bg_card_secondary"],
            button_color=c["btn_neutral"],
            button_hover_color=c["btn_neutral_hover"],
            text_color=c["text_primary"],
            font=self.scaled_font(11)
        )
        if self.admin_user_filter_role in role_options:
            role_menu.set(self.admin_user_filter_role)
        else:
            role_menu.set("All Roles")
        role_menu.pack(side="left", padx=(0, 15))

        count_badge = ctk.CTkLabel(filter_inner, text="", font=self.scaled_font(11), text_color=c["text_dim"])
        count_badge.pack(side="right")

        # Table Card
        table_card = ctk.CTkFrame(container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        table_card.pack(fill="both", expand=True)

        cols_spec = [
            ("#", 45, 0, "w"),
            ("User ID", 110, 0, "w"),
            ("Candidate / User Name", 190, 1, "w"),
            ("Role", 85, 0, "w"),
            ("Department", 140, 0, "w"),
            ("Quizzes", 85, 0, "w"),
            ("Avg Score", 75, 0, "w"),
            ("Pass Rate", 75, 0, "w"),
            ("Flags", 65, 0, "w"),
            ("Action", 95, 0, "w")
        ]

        def render_table():
            for w in table_card.winfo_children():
                w.destroy()

            q = search_entry.get().strip().lower()
            self.admin_user_search_q = q
            sel_role = role_menu.get().strip().lower()
            self.admin_user_filter_role = role_menu.get().strip()

            filtered = users
            if sel_role != "all roles":
                filtered = [u for u in filtered if u["role"] == sel_role]
            if q:
                filtered = [u for u in filtered if q in u["full_name"].lower() or q in u["username"].lower() or q in u["department"].lower() or q in u["id"].lower()]

            count_badge.configure(text=f"Showing {len(filtered)} of {len(users)} accounts")

            if not filtered:
                ctk.CTkLabel(table_card, text="No users matching current filters.", font=self.scaled_font(13), text_color=c["text_secondary"]).pack(pady=40)
                return

            # Table Header
            th = ctk.CTkFrame(table_card, fg_color=c["table_header_bg"], corner_radius=0, height=36)
            th.pack(fill="x")
            th.pack_propagate(False)

            for col_idx, (col_title, min_w, col_wt, alignment) in enumerate(cols_spec):
                th.grid_columnconfigure(col_idx, weight=col_wt, minsize=min_w)
                lbl = ctk.CTkLabel(
                    th,
                    text=col_title,
                    font=self.scaled_font(10, weight="bold"),
                    text_color=c["text_secondary"],
                    anchor=alignment
                )
                lbl.grid(row=0, column=col_idx, sticky=alignment, padx=6, pady=8)

            # Table Rows
            for idx, u in enumerate(filtered):
                row = ctk.CTkFrame(table_card, fg_color=c["bg_card"] if idx % 2 == 0 else c["table_row_alt"], corner_radius=0, height=44)
                row.pack(fill="x")
                row.pack_propagate(False)

                for col_idx, (_, min_w, col_wt, _) in enumerate(cols_spec):
                    row.grid_columnconfigure(col_idx, weight=col_wt, minsize=min_w)

                role_str = u["role"].upper()
                role_col = "#0284c7" if role_str == "STUDENT" else ("#8b5cf6" if role_str in ["FACULTY", "TEACHER", "EXAMINER"] else "#d97706")

                # Col 0: #
                ctk.CTkLabel(row, text=f"#{u['user_no']}", font=self.scaled_font(11, weight="bold"), text_color=c["accent_primary"], anchor="w").grid(row=0, column=0, sticky="w", padx=6, pady=4)
                
                # Col 1: ID
                ctk.CTkLabel(row, text=u["id"], font=self.scaled_font(10), text_color=c["text_dim"], anchor="w").grid(row=0, column=1, sticky="w", padx=6, pady=4)

                # Col 2: Name & Username
                ctk.CTkLabel(row, text=f"{u['full_name']}\n@{u['username']}", font=self.scaled_font(10, weight="bold"), text_color=c["text_primary"], anchor="w", justify="left").grid(row=0, column=2, sticky="w", padx=6, pady=2)

                # Col 3: Role
                ctk.CTkLabel(row, text=role_str, font=self.scaled_font(10, weight="bold"), text_color=role_col, anchor="w").grid(row=0, column=3, sticky="w", padx=6, pady=4)

                # Col 4: Department
                ctk.CTkLabel(row, text=u["department"], font=self.scaled_font(10), text_color=c["text_secondary"], anchor="w").grid(row=0, column=4, sticky="w", padx=6, pady=4)

                # Col 5: Quizzes
                ctk.CTkLabel(row, text=f"{u['total_attempts']} quiz(zes)", font=self.scaled_font(10), text_color=c["text_primary"], anchor="w").grid(row=0, column=5, sticky="w", padx=6, pady=4)

                # Col 6: Avg Score
                ctk.CTkLabel(row, text=f"{u['avg_score']}%", font=self.scaled_font(11, weight="bold"), text_color=c["text_cyan"], anchor="w").grid(row=0, column=6, sticky="w", padx=6, pady=4)

                # Col 7: Pass Rate
                pr_col = "#10b981" if u["pass_rate"] >= 50 else ("#ef4444" if u["total_attempts"] > 0 else c["text_dim"])
                ctk.CTkLabel(row, text=f"{u['pass_rate']}%" if u["total_attempts"] > 0 else "-", font=self.scaled_font(10, weight="bold"), text_color=pr_col, anchor="w").grid(row=0, column=7, sticky="w", padx=6, pady=4)

                # Col 8: Violations
                viol_col = "#ef4444" if u["total_violations"] > 0 else c["text_dim"]
                ctk.CTkLabel(row, text=str(u["total_violations"]), font=self.scaled_font(10), text_color=viol_col, anchor="w").grid(row=0, column=8, sticky="w", padx=6, pady=4)

                # Col 9: Action
                btn = ctk.CTkButton(
                    row,
                    text="View Report",
                    font=self.scaled_font(10, weight="bold"),
                    fg_color=c["badge_cyan_bg"],
                    text_color=c["badge_cyan_text"],
                    hover_color=c["bg_card_hover"],
                    height=26,
                    width=85,
                    corner_radius=5,
                    command=lambda uid=u["id"]: self.show_admin_user_report_modal(uid)
                )
                btn.grid(row=0, column=9, sticky="w", padx=6, pady=8)

        search_entry.bind("<KeyRelease>", lambda _: render_table())
        role_menu.configure(command=lambda _: render_table())
        render_table()

    def _render_admin_quizzes_view(self, container, c):
        analytics = self.db.get_admin_quiz_analytics()
        kpis = analytics.get("kpis", {})
        quizzes = analytics.get("quizzes", [])

        # Top KPI Cards
        kpis_row = ctk.CTkFrame(container, fg_color="transparent")
        kpis_row.pack(fill="x", pady=(0, 15))

        kpi_defs = [
            ("PUBLISHED ASSESSMENTS", str(kpis.get("total_quizzes", len(quizzes))), "Available on platform", c["text_cyan"], "#3b82f6"),
            ("TOTAL QUIZ ATTEMPTS", str(kpis.get("total_attempts", 0)), "Submissions processed", "#38bdf8", "#0284c7"),
            ("SYSTEM PASS RATE", f"{kpis.get('pass_rate', 0)}%", "Overall candidate success", "#10b981", "#10b981"),
            ("AVERAGE ACCURACY", f"{kpis.get('platform_avg', 0)}%", "Across all quizzes", "#8b5cf6", "#8b5cf6")
        ]

        for title, val, sub, val_col, stripe_col in kpi_defs:
            card = ctk.CTkFrame(kpis_row, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
            card.pack(side="left", fill="both", expand=True, padx=4)
            ctk.CTkFrame(card, height=3, fg_color=stripe_col, corner_radius=0).pack(fill="x")
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="both", expand=True, padx=14, pady=(8, 12))
            ctk.CTkLabel(inner, text=title, font=self.scaled_font(9, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w")
            ctk.CTkLabel(inner, text=val, font=self.scaled_font(24, weight="bold"), text_color=val_col).pack(anchor="w", pady=(1, 0))
            ctk.CTkLabel(inner, text=sub, font=self.scaled_font(10), text_color=c["text_dim"]).pack(anchor="w")

        # Filters Card
        filter_card = ctk.CTkFrame(container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        filter_card.pack(fill="x", pady=(0, 12))
        filter_inner = ctk.CTkFrame(filter_card, fg_color="transparent")
        filter_inner.pack(fill="x", padx=14, pady=8)

        ctk.CTkLabel(filter_inner, text="Search:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))
        search_entry = ctk.CTkEntry(
            filter_inner,
            width=320,
            height=34,
            corner_radius=6,
            placeholder_text="Filter quiz title, join code, creator...",
            fg_color=c["bg_card_secondary"],
            text_color=c["text_primary"],
            border_color=c["card_border"],
            font=self.scaled_font(11)
        )
        if self.admin_quiz_search_q:
            search_entry.insert(0, self.admin_quiz_search_q)
        search_entry.pack(side="left", padx=(0, 15))

        count_badge = ctk.CTkLabel(filter_inner, text="", font=self.scaled_font(11), text_color=c["text_dim"])
        count_badge.pack(side="right")

        table_card = ctk.CTkFrame(container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        table_card.pack(fill="both", expand=True)

        cols_spec = [
            ("Join Code", 95, 0, "w"),
            ("Quiz Title", 210, 1, "w"),
            ("Examiner / Creator", 140, 0, "w"),
            ("Attempts", 80, 0, "w"),
            ("Avg Score", 80, 0, "w"),
            ("Pass Rate", 80, 0, "w"),
            ("Score Range", 95, 0, "w"),
            ("Difficulty Diagnosis", 140, 0, "w"),
            ("Violations", 75, 0, "w")
        ]

        def render_table():
            for w in table_card.winfo_children():
                w.destroy()

            q = search_entry.get().strip().lower()
            self.admin_quiz_search_q = q

            filtered = quizzes
            if q:
                filtered = [qz for qz in filtered if q in qz["title"].lower() or q in qz.get("join_code", "").lower() or q in qz.get("teacher_name", "").lower() or q in qz.get("category", "").lower()]

            count_badge.configure(text=f"Showing {len(filtered)} of {len(quizzes)} quizzes")

            if not filtered:
                ctk.CTkLabel(table_card, text="No quizzes found matching search.", font=self.scaled_font(13), text_color=c["text_secondary"]).pack(pady=40)
                return

            th = ctk.CTkFrame(table_card, fg_color=c["table_header_bg"], corner_radius=0, height=36)
            th.pack(fill="x")
            th.pack_propagate(False)

            for col_idx, (col_title, min_w, col_wt, alignment) in enumerate(cols_spec):
                th.grid_columnconfigure(col_idx, weight=col_wt, minsize=min_w)
                lbl = ctk.CTkLabel(
                    th,
                    text=col_title,
                    font=self.scaled_font(10, weight="bold"),
                    text_color=c["text_secondary"],
                    anchor=alignment
                )
                lbl.grid(row=0, column=col_idx, sticky=alignment, padx=6, pady=8)

            for idx, qz in enumerate(filtered):
                row = ctk.CTkFrame(table_card, fg_color=c["bg_card"] if idx % 2 == 0 else c["table_row_alt"], corner_radius=0, height=44)
                row.pack(fill="x")
                row.pack_propagate(False)

                for col_idx, (_, min_w, col_wt, _) in enumerate(cols_spec):
                    row.grid_columnconfigure(col_idx, weight=col_wt, minsize=min_w)

                ctk.CTkLabel(row, text=qz.get("join_code", "QZ-1001"), font=self.scaled_font(11, weight="bold"), text_color=c["accent_primary"], anchor="w").grid(row=0, column=0, sticky="w", padx=6, pady=4)
                
                ctk.CTkLabel(row, text=f"{qz['title']}\n{qz.get('category', 'Computer Science')} • {qz.get('duration_minutes', 15)}m", font=self.scaled_font(10, weight="bold"), text_color=c["text_primary"], anchor="w", justify="left").grid(row=0, column=1, sticky="w", padx=6, pady=2)

                ctk.CTkLabel(row, text=qz.get("teacher_name", "Faculty"), font=self.scaled_font(10), text_color=c["text_secondary"], anchor="w").grid(row=0, column=2, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=str(qz["attempts_count"]), font=self.scaled_font(10), text_color=c["text_primary"], anchor="w").grid(row=0, column=3, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=f"{qz['avg_score']}%", font=self.scaled_font(11, weight="bold"), text_color=c["text_cyan"], anchor="w").grid(row=0, column=4, sticky="w", padx=6, pady=4)

                pr_col = "#10b981" if qz["pass_rate"] >= 50 else ("#ef4444" if qz["attempts_count"] > 0 else c["text_dim"])
                ctk.CTkLabel(row, text=f"{qz['pass_rate']}%" if qz["attempts_count"] > 0 else "-", font=self.scaled_font(10, weight="bold"), text_color=pr_col, anchor="w").grid(row=0, column=5, sticky="w", padx=6, pady=4)

                range_str = f"{qz['lowest_score']}% - {qz['highest_score']}%" if qz["attempts_count"] > 0 else "N/A"
                ctk.CTkLabel(row, text=range_str, font=self.scaled_font(10), text_color=c["text_secondary"], anchor="w").grid(row=0, column=6, sticky="w", padx=6, pady=4)

                diff_str = qz.get("difficulty", "Balanced")
                diff_col = "#10b981" if "Beginner" in diff_str else ("#d97706" if "Rigorous" in diff_str else "#0284c7")
                ctk.CTkLabel(row, text=diff_str, font=self.scaled_font(10, weight="bold"), text_color=diff_col, anchor="w").grid(row=0, column=7, sticky="w", padx=6, pady=4)

                viol_col = "#ef4444" if qz["total_violations"] > 0 else c["text_dim"]
                ctk.CTkLabel(row, text=str(qz["total_violations"]), font=self.scaled_font(10), text_color=viol_col, anchor="w").grid(row=0, column=8, sticky="w", padx=6, pady=4)

        search_entry.bind("<KeyRelease>", lambda _: render_table())
        render_table()

    def _render_admin_submissions_view(self, container, c):
        all_reports = self.db.get_teacher_reports()

        filter_card = ctk.CTkFrame(container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        filter_card.pack(fill="x", pady=(0, 12))
        filter_inner = ctk.CTkFrame(filter_card, fg_color="transparent")
        filter_inner.pack(fill="x", padx=14, pady=8)

        ctk.CTkLabel(filter_inner, text="Search:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))
        search_entry = ctk.CTkEntry(
            filter_inner,
            width=280,
            height=34,
            corner_radius=6,
            placeholder_text="Search candidate, quiz title, code...",
            fg_color=c["bg_card_secondary"],
            text_color=c["text_primary"],
            border_color=c["card_border"],
            font=self.scaled_font(11)
        )
        if self.admin_sub_search_q:
            search_entry.insert(0, self.admin_sub_search_q)
        search_entry.pack(side="left", padx=(0, 15))

        ctk.CTkLabel(filter_inner, text="Result:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 6))
        res_menu = ctk.CTkOptionMenu(
            filter_inner,
            values=["All Submissions", "Passed Only", "Failed Only"],
            width=140,
            height=34,
            corner_radius=6,
            fg_color=c["bg_card_secondary"],
            button_color=c["btn_neutral"],
            button_hover_color=c["btn_neutral_hover"],
            text_color=c["text_primary"],
            font=self.scaled_font(11)
        )
        res_menu.set("All Submissions")
        res_menu.pack(side="left", padx=(0, 15))

        count_badge = ctk.CTkLabel(filter_inner, text="", font=self.scaled_font(11), text_color=c["text_dim"])
        count_badge.pack(side="right")

        table_card = ctk.CTkFrame(container, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["card_border"])
        table_card.pack(fill="both", expand=True)

        cols_spec = [
            ("Attempt ID", 105, 0, "w"),
            ("Candidate Name", 145, 0, "w"),
            ("Quiz Title", 190, 1, "w"),
            ("Join Code", 80, 0, "w"),
            ("Score", 68, 0, "w"),
            ("Attempted", 76, 0, "w"),
            ("Percent", 68, 0, "w"),
            ("Status", 80, 0, "w"),
            ("Violations", 70, 0, "w"),
            ("Submitted At", 120, 0, "w")
        ]

        def render_table():
            for w in table_card.winfo_children():
                w.destroy()

            q = search_entry.get().strip().lower()
            self.admin_sub_search_q = q
            sel_res = res_menu.get().strip().lower()

            filtered = all_reports
            if "passed" in sel_res:
                filtered = [r for r in filtered if r["passed"]]
            elif "failed" in sel_res:
                filtered = [r for r in filtered if not r["passed"]]

            if q:
                filtered = [r for r in filtered if q in r.get("studentName", "").lower() or q in r.get("quizTitle", "").lower() or q in r.get("joinCode", "").lower()]

            count_badge.configure(text=f"Showing {len(filtered)} of {len(all_reports)} records")

            if not filtered:
                ctk.CTkLabel(table_card, text="No candidate submissions found.", font=self.scaled_font(13), text_color=c["text_secondary"]).pack(pady=40)
                return

            th = ctk.CTkFrame(table_card, fg_color=c["table_header_bg"], corner_radius=0, height=36)
            th.pack(fill="x")
            th.pack_propagate(False)

            for col_idx, (col_title, min_w, col_wt, alignment) in enumerate(cols_spec):
                th.grid_columnconfigure(col_idx, weight=col_wt, minsize=min_w)
                lbl = ctk.CTkLabel(
                    th,
                    text=col_title,
                    font=self.scaled_font(10, weight="bold"),
                    text_color=c["text_secondary"],
                    anchor=alignment
                )
                lbl.grid(row=0, column=col_idx, sticky=alignment, padx=6, pady=8)

            for idx, r in enumerate(filtered[:60]):
                row = ctk.CTkFrame(table_card, fg_color=c["bg_card"] if idx % 2 == 0 else c["table_row_alt"], corner_radius=0, height=40)
                row.pack(fill="x")
                row.pack_propagate(False)

                for col_idx, (_, min_w, col_wt, _) in enumerate(cols_spec):
                    row.grid_columnconfigure(col_idx, weight=col_wt, minsize=min_w)

                passed = r["passed"]
                attempted_q = r.get("attemptedQuestions", r["totalQuestions"])
                ctk.CTkLabel(row, text=r["id"][:12], font=self.scaled_font(10), text_color=c["text_dim"], anchor="w").grid(row=0, column=0, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=r["studentName"], font=self.scaled_font(10, weight="bold"), text_color=c["text_primary"], anchor="w").grid(row=0, column=1, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=r["quizTitle"], font=self.scaled_font(10), text_color=c["text_cyan"], anchor="w").grid(row=0, column=2, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=r.get("joinCode", "QZ-1001"), font=self.scaled_font(10, weight="bold"), text_color=c["accent_primary"], anchor="w").grid(row=0, column=3, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=f"{r['score']}/{r['totalQuestions']}", font=self.scaled_font(10), text_color=c["text_primary"], anchor="w").grid(row=0, column=4, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=f"{attempted_q}/{r['totalQuestions']}", font=self.scaled_font(10), text_color=c["text_cyan"], anchor="w").grid(row=0, column=5, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=f"{r['percentage']}%", font=self.scaled_font(10, weight="bold"), text_color="#10b981" if passed else "#ef4444", anchor="w").grid(row=0, column=6, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text="PASSED" if passed else "FAILED", font=self.scaled_font(10, weight="bold"), text_color="#10b981" if passed else "#ef4444", anchor="w").grid(row=0, column=7, sticky="w", padx=6, pady=4)

                viol = r["cheatViolations"]
                ctk.CTkLabel(row, text=str(viol), font=self.scaled_font(10), text_color="#ef4444" if viol > 0 else c["text_dim"], anchor="w").grid(row=0, column=8, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(row, text=(r["submittedAt"] or "")[:16], font=self.scaled_font(9), text_color=c["text_secondary"], anchor="w").grid(row=0, column=9, sticky="w", padx=6, pady=4)

        search_entry.bind("<KeyRelease>", lambda _: render_table())
        res_menu.configure(command=lambda _: render_table())
        render_table()

    def show_admin_user_report_modal(self, user_id):
        report = self.db.get_admin_user_report(user_id)
        if not report:
            messagebox.showerror("Error", f"No candidate report found for user ID: {user_id}")
            return

        c = self.get_theme_colors()
        u = report["user"]
        s = report["summary"]
        attempts = report["attempts"]

        modal = ctk.CTkToplevel(self)
        modal.title(f"Performance Scorecard — {u['full_name']}")
        modal.geometry("740x660")
        modal.transient(self)
        modal.grab_set()
        modal.configure(fg_color=c["bg_primary"])

        scroll = ctk.CTkScrollableFrame(modal, fg_color=c["bg_card"], corner_radius=12, border_width=1, border_color=c["card_border"])
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        # Header Profile
        h_box = ctk.CTkFrame(scroll, fg_color="transparent")
        h_box.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(h_box, text=u['full_name'], font=self.scaled_font(20, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(h_box, text=f"@{u['username']} • Role: {u['role'].upper()} • Dept: {u['department']} • ID: {u['id']}", font=self.scaled_font(11), text_color=c["text_secondary"]).pack(anchor="w", pady=(2, 0))

        # Metrics Summary Cards
        summary_grid = ctk.CTkFrame(scroll, fg_color="transparent")
        summary_grid.pack(fill="x", pady=(0, 15))

        m_cards = [
            ("TOTAL QUIZZES", str(s["total_attempts"]), "Completed attempts", c["text_cyan"], "#3b82f6"),
            ("AVERAGE ACCURACY", f"{s['avg_score']}%", "Mean score", "#8b5cf6", "#8b5cf6"),
            ("PASS RATE", f"{s['pass_rate']}%", f"{s['passed_attempts']} pass, {s['failed_attempts']} fail", "#10b981", "#10b981"),
            ("SCORE RANGE", f"{s['lowest_score']}% - {s['highest_score']}%", "Min to Max", c["accent_primary"], c["accent_primary"]),
            ("PROCTOR ALERTS", str(s["total_violations"]), "Infraction flags", "#ef4444" if s["total_violations"] > 0 else c["text_secondary"], "#ef4444")
        ]

        for m_title, m_val, m_sub, m_col, stripe_c in m_cards:
            cd = ctk.CTkFrame(summary_grid, fg_color=c["bg_card_secondary"], corner_radius=6, border_width=1, border_color=c["card_border"])
            cd.pack(side="left", fill="both", expand=True, padx=3)
            ctk.CTkFrame(cd, height=2, fg_color=stripe_c, corner_radius=0).pack(fill="x")
            cin = ctk.CTkFrame(cd, fg_color="transparent")
            cin.pack(fill="both", expand=True, padx=8, pady=(6, 8))
            ctk.CTkLabel(cin, text=m_title, font=self.scaled_font(8, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w")
            ctk.CTkLabel(cin, text=m_val, font=self.scaled_font(16, weight="bold"), text_color=m_col).pack(anchor="w")
            ctk.CTkLabel(cin, text=m_sub, font=self.scaled_font(9), text_color=c["text_dim"]).pack(anchor="w")

        # Past Attempts Section
        ctk.CTkLabel(scroll, text="Quiz Attempt History", font=self.scaled_font(13, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(10, 8))

        if not attempts:
            ctk.CTkLabel(scroll, text="No completed quizzes recorded yet for this candidate.", font=self.scaled_font(12), text_color=c["text_secondary"]).pack(pady=30)
        else:
            tbl = ctk.CTkFrame(scroll, fg_color=c["bg_card_secondary"], corner_radius=6, border_width=1, border_color=c["card_border"])
            tbl.pack(fill="x", pady=(0, 15))

            att_cols = [
                ("Date", 100, 0, "w"),
                ("Assessment Title", 200, 1, "w"),
                ("Join Code", 85, 0, "w"),
                ("Score", 70, 0, "w"),
                ("Percent", 70, 0, "w"),
                ("Result", 80, 0, "w"),
                ("Flags", 65, 0, "w")
            ]

            th = ctk.CTkFrame(tbl, fg_color=c["table_header_bg"], corner_radius=0, height=32)
            th.pack(fill="x")
            th.pack_propagate(False)

            for c_idx, (col_name, col_w, col_wt, alignment) in enumerate(att_cols):
                th.grid_columnconfigure(c_idx, weight=col_wt, minsize=col_w)
                ctk.CTkLabel(th, text=col_name, font=self.scaled_font(9, weight="bold"), text_color=c["text_secondary"], anchor=alignment).grid(row=0, column=c_idx, sticky=alignment, padx=6, pady=6)

            for idx, att in enumerate(attempts):
                r_frame = ctk.CTkFrame(tbl, fg_color=c["bg_card_secondary"] if idx % 2 == 0 else c["table_row_alt"], corner_radius=0, height=36)
                r_frame.pack(fill="x")
                r_frame.pack_propagate(False)

                for c_idx, (_, col_w, col_wt, _) in enumerate(att_cols):
                    r_frame.grid_columnconfigure(c_idx, weight=col_wt, minsize=col_w)

                passed = att["passed"]
                ctk.CTkLabel(r_frame, text=(att["submitted_at"] or "")[:10], font=self.scaled_font(9), text_color=c["text_dim"], anchor="w").grid(row=0, column=0, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(r_frame, text=att["quiz_title"], font=self.scaled_font(9, weight="bold"), text_color=c["text_primary"], anchor="w").grid(row=0, column=1, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(r_frame, text=att.get("join_code", "QZ-1001"), font=self.scaled_font(9, weight="bold"), text_color=c["accent_primary"], anchor="w").grid(row=0, column=2, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(r_frame, text=f"{att['score']}/{att['total_questions']}", font=self.scaled_font(9), text_color=c["text_primary"], anchor="w").grid(row=0, column=3, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(r_frame, text=f"{att['percentage']}%", font=self.scaled_font(9, weight="bold"), text_color="#10b981" if passed else "#ef4444", anchor="w").grid(row=0, column=4, sticky="w", padx=6, pady=4)
                ctk.CTkLabel(r_frame, text="PASS" if passed else "FAIL", font=self.scaled_font(9, weight="bold"), text_color="#10b981" if passed else "#ef4444", anchor="w").grid(row=0, column=5, sticky="w", padx=6, pady=4)
                
                viol_c = "#ef4444" if att["cheat_violations"] > 0 else c["text_dim"]
                ctk.CTkLabel(r_frame, text=str(att["cheat_violations"]), font=self.scaled_font(9), text_color=viol_c, anchor="w").grid(row=0, column=6, sticky="w", padx=6, pady=4)

        ctk.CTkButton(
            scroll,
            text="Close Report",
            font=self.scaled_font(11, weight="bold"),
            fg_color=c["btn_neutral"],
            text_color=c["btn_neutral_text"],
            hover_color=c["btn_neutral_hover"],
            height=32,
            width=100,
            corner_radius=6,
            command=modal.destroy
        ).pack(anchor="e", pady=(10, 0))

    def export_admin_users_csv(self):
        import csv
        users = self.db.get_admin_users_with_stats()
        os.makedirs(REPORTS_DIR, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"users_governance_{ts}.csv"
        filepath = os.path.join(REPORTS_DIR, filename)

        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["No", "User ID", "Username", "Full Name", "Role", "Department", "Created At", "Total Quizzes", "Passed", "Failed", "Pass Rate (%)", "Average Score (%)", "Highest Score (%)", "Violations"])
            for u in users:
                writer.writerow([
                    u["user_no"],
                    u["id"],
                    u["username"],
                    u["full_name"],
                    u["role"],
                    u["department"],
                    u["created_at"],
                    u["total_attempts"],
                    u["passed_attempts"],
                    u["failed_attempts"],
                    u["pass_rate"],
                    u["avg_score"],
                    u["highest_score"],
                    u["total_violations"]
                ])
        messagebox.showinfo("Export Successful", f"Authoritative Users Governance CSV exported to:\n\n{filepath}")

    def export_admin_submissions_csv(self):
        import csv
        all_reports = self.db.get_teacher_reports()
        os.makedirs(REPORTS_DIR, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"global_submissions_{ts}.csv"
        filepath = os.path.join(REPORTS_DIR, filename)

        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Attempt ID", "Join Code", "Assessment Title", "Examiner", "Candidate Name", "Score", "Total Questions", "Percentage", "Passed", "Cheat Violations", "Submitted At"])
            for r in all_reports:
                writer.writerow([
                    r["id"],
                    r.get("joinCode", ""),
                    r.get("quizTitle", ""),
                    r.get("teacherName", ""),
                    r.get("studentName", ""),
                    r.get("score", 0),
                    r.get("totalQuestions", 0),
                    r.get("percentage", 0),
                    "Passed" if r.get("passed") else "Failed",
                    r.get("cheatViolations", 0),
                    r.get("submittedAt", "")
                ])
        messagebox.showinfo("Export Successful", f"Global Assessment Submissions CSV exported to:\n\n{filepath}")

    def handle_export_csv(self):
        filepath = export_class_reports_to_csv()
        messagebox.showinfo("Export Successful", f"Class Gradebook CSV generated successfully:\n\n{filepath}")

    def handle_db_backup(self):
        backup_path = run_automated_db_backup()
        messagebox.showinfo("Backup Successful", f"Authoritative SQLite snapshot generated:\n\n{backup_path}")

    def open_qr_share_dialog(self, quiz):
        c = self.get_theme_colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Share Quiz QR — {quiz.get('joinCode', 'QZ-1001')}")
        dialog.geometry("500x660")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        code = quiz.get("joinCode") or "QZ-1001"
        ctk.CTkLabel(scroll, text="📱 Share Quiz via QR Code", font=self.scaled_font(18, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(scroll, text=f"{quiz['title']}  (Code: {code})", font=self.scaled_font(12, weight="bold"), text_color=c["text_cyan"]).pack(anchor="w", pady=(0, 14))

        ctk.CTkLabel(scroll, text="Assign to Specific Student (Optional):", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
        student_in = ctk.CTkEntry(scroll, placeholder_text="e.g. Alex Mercer (leave blank for any student)", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        student_in.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(scroll, text="Web Server Base URL:", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
        url_in = ctk.CTkEntry(scroll, height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        url_in.insert(0, "http://localhost:8000")
        url_in.pack(fill="x", pady=(4, 12))

        qr_holder = ctk.CTkFrame(scroll, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=c["card_border"])
        qr_holder.pack(pady=(4, 10))
        qr_img_lbl = ctk.CTkLabel(qr_holder, text="")
        qr_img_lbl.pack(padx=12, pady=12)

        link_lbl = ctk.CTkEntry(scroll, height=32, fg_color=c["bg_card_secondary"], text_color=c["text_secondary"], border_color=c["card_border"], font=self.scaled_font(10))
        link_lbl.pack(fill="x", pady=(0, 12))

        state = {"pil_img": None, "share_url": ""}

        def refresh_qr():
            base = (url_in.get().strip() or "http://localhost:8000").rstrip("/")
            stu = student_in.get().strip()
            share_url = f"{base}/?code={quote(code.upper())}"
            if stu:
                share_url += f"&student={quote(stu)}"
            state["share_url"] = share_url

            qr = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=8,
                border=3,
            )
            qr.add_data(share_url)
            qr.make(fit=True)
            pil_img = qr.make_image(fill_color="#0f172a", back_color="#ffffff").convert("RGB")
            state["pil_img"] = pil_img

            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(220, 220))
            qr_img_lbl.configure(image=ctk_img)
            qr_img_lbl.image = ctk_img

            link_lbl.configure(state="normal")
            link_lbl.delete(0, "end")
            link_lbl.insert(0, share_url)
            link_lbl.configure(state="readonly")

        btn_row = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_row.pack(fill="x", pady=(4, 6))

        ctk.CTkButton(btn_row, text="🔄 Update QR", height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=refresh_qr).pack(side="left", expand=True, fill="x", padx=(0, 6))

        def copy_link():
            self.clipboard_clear()
            self.clipboard_append(state["share_url"])
            messagebox.showinfo("Copied", f"Quiz QR link copied to clipboard:\n\n{state['share_url']}")

        ctk.CTkButton(btn_row, text="📋 Copy Link", height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["accent_primary"], hover_color=c["accent_hover"], text_color="#ffffff", command=copy_link).pack(side="left", expand=True, fill="x", padx=(0, 6))

        def save_png():
            if not state["pil_img"]:
                return
            path = filedialog.asksaveasfilename(
                defaultextension=".png",
                initialfile=f"quiz-qr-{code.lower()}.png",
                filetypes=[("PNG Image", "*.png")]
            )
            if path:
                state["pil_img"].save(path, format="PNG")
                messagebox.showinfo("Saved", f"QR Code image saved to:\n\n{path}")

        ctk.CTkButton(btn_row, text="💾 Save PNG", height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=save_png).pack(side="left", expand=True, fill="x")

        refresh_qr()

    def open_attempt_detail_dialog(self, record):
        c = self.get_theme_colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Submission Details — {record.get('studentName', 'Student')}")
        dialog.geometry("600x540")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        student_name = record.get("studentName", "Candidate")
        quiz_title = record.get("quizTitle", "Quiz")
        code = record.get("joinCode", "QZ-1001")
        total_q = int(record.get("totalQuestions") or 0)
        score = int(record.get("score") or 0)
        attempted_q = int(record.get("attemptedQuestions") if record.get("attemptedQuestions") is not None else total_q)
        wrong_q = max(0, attempted_q - score)
        skipped_q = max(0, total_q - attempted_q)
        pct = record.get("percentage", 0)
        passed = bool(record.get("passed"))
        violations = int(record.get("cheatViolations") or 0)
        submitted_at = record.get("submittedAt") or ""

        ctk.CTkLabel(scroll, text=f"📊 {student_name} — Submission Report", font=self.scaled_font(17, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 4))
        ctk.CTkLabel(scroll, text=f"{quiz_title}  •  Code: {code}  •  {submitted_at[:19]}", font=self.scaled_font(11), text_color=c["text_secondary"]).pack(anchor="w", pady=(0, 14))

        kpi_grid = ctk.CTkFrame(scroll, fg_color="transparent")
        kpi_grid.pack(fill="x", pady=(0, 16))
        kpi_items = [
            ("MARKS SCORED", f"{score} / {total_q}", c["text_primary"]),
            ("ATTEMPTED", f"{attempted_q} / {total_q}", c["text_cyan"]),
            ("WRONG / SKIPPED", f"{wrong_q} / {skipped_q}", "#ef4444" if wrong_q > 0 else c["text_secondary"]),
            ("RESULT", f"{pct}% ({'PASSED' if passed else 'FAILED'})", "#10b981" if passed else "#ef4444"),
            ("VIOLATIONS", str(violations), "#f59e0b" if violations > 0 else c["text_dim"])
        ]
        for label, val, col in kpi_items:
            card = ctk.CTkFrame(kpi_grid, fg_color=c["bg_card_secondary"], corner_radius=8, border_width=1, border_color=c["card_border"])
            card.pack(side="left", fill="both", expand=True, padx=4)
            ctk.CTkLabel(card, text=label, font=self.scaled_font(9, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w", padx=10, pady=(8, 2))
            ctk.CTkLabel(card, text=val, font=self.scaled_font(13, weight="bold"), text_color=col).pack(anchor="w", padx=10, pady=(0, 8))

        answers = record.get("answers") or {}
        quizzes = self.db.get_all_quizzes()
        matched_quiz = next(
            (q for q in quizzes if q["id"] == record.get("quizId") or (q.get("joinCode", "").upper() == code.upper())),
            None
        )

        ctk.CTkLabel(scroll, text="Question-by-Question Breakdown", font=self.scaled_font(13, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(4, 8))
        if matched_quiz and answers:
            for idx, q in enumerate(matched_quiz.get("questions", []), start=1):
                sel = answers.get(q["id"])
                is_skipped = sel is None
                is_correct = (not is_skipped) and (sel == q.get("correct"))
                status_txt = "Correct" if is_correct else ("Skipped" if is_skipped else "Wrong")
                status_col = "#10b981" if is_correct else ("#f59e0b" if is_skipped else "#ef4444")
                opts = q.get("options", [])
                chosen_txt = opts[sel] if (not is_skipped and 0 <= sel < len(opts)) else "Not Attempted"
                correct_idx = q.get("correct", 0)
                correct_txt = opts[correct_idx] if 0 <= correct_idx < len(opts) else ""

                q_card = ctk.CTkFrame(scroll, fg_color=c["bg_card_secondary"], corner_radius=8, border_width=1, border_color=c["card_border"])
                q_card.pack(fill="x", pady=4)
                ctk.CTkLabel(q_card, text=f"Q{idx}: {q.get('text', '')}", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"], wraplength=510, justify="left").pack(anchor="w", padx=12, pady=(8, 2))
                ctk.CTkLabel(q_card, text=f"Status: {status_txt}  •  Student: {chosen_txt}  •  Correct: {correct_txt}", font=self.scaled_font(10), text_color=status_col, wraplength=510, justify="left").pack(anchor="w", padx=12, pady=(0, 8))
        else:
            ctk.CTkLabel(scroll, text="Per-question answer breakdown is recorded for new submissions.", font=self.scaled_font(11), text_color=c["text_secondary"]).pack(anchor="w", pady=8)

        btn_bar = ctk.CTkFrame(scroll, fg_color="transparent")
        btn_bar.pack(fill="x", pady=(14, 4))
        ctk.CTkButton(btn_bar, text="📜 Download Certificate", height=32, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=lambda: self.generate_certificate_png(student_name, quiz_title, pct)).pack(side="left")
        ctk.CTkButton(btn_bar, text="Close", height=32, width=100, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=dialog.destroy).pack(side="right")

    @staticmethod
    def build_certificate_image(student_name, quiz_title, percentage):
        img = Image.new("RGB", (1000, 700), "#0f172a")
        draw = ImageDraw.Draw(img)
        draw.rectangle([24, 24, 976, 676], outline="#38bdf8", width=4)
        draw.rectangle([40, 40, 960, 660], outline="#6366f1", width=2)

        try:
            f_title = ImageFont.truetype("arialbd.ttf", 40)
            f_name = ImageFont.truetype("arialbd.ttf", 44)
            f_sub = ImageFont.truetype("arial.ttf", 22)
            f_bold = ImageFont.truetype("arialbd.ttf", 26)
            f_small = ImageFont.truetype("arial.ttf", 18)
        except Exception:
            f_title = f_name = f_sub = f_bold = f_small = ImageFont.load_default()

        draw.text((500, 120), "CERTIFICATE OF ACHIEVEMENT", fill="#38bdf8", font=f_title, anchor="mm")
        draw.text((500, 195), "This certifies that", fill="#cbd5e1", font=f_sub, anchor="mm")
        draw.text((500, 270), str(student_name or "Candidate"), fill="#ffffff", font=f_name, anchor="mm")
        draw.text((500, 345), "has successfully completed the quiz", fill="#cbd5e1", font=f_sub, anchor="mm")
        draw.text((500, 405), str(quiz_title or "Quiz")[:55], fill="#a5b4fc", font=f_bold, anchor="mm")
        draw.text((500, 485), f"Final Score: {percentage}%", fill="#10b981" if int(percentage or 0) >= 60 else "#f59e0b", font=f_bold, anchor="mm")
        date_str = datetime.datetime.now().strftime("%Y-%m-%d")
        draw.text((500, 585), f"QuizSphere Pro  •  Issued on {date_str}", fill="#94a3b8", font=f_small, anchor="mm")
        return img

    def generate_certificate_png(self, student_name, quiz_title, percentage):
        safe_name = "".join(ch if ch.isalnum() else "-" for ch in str(student_name or "candidate").lower()).strip("-")
        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            initialfile=f"certificate-{safe_name or 'student'}.png",
            filetypes=[("PNG Image", "*.png")]
        )
        if not path:
            return
        img = self.build_certificate_image(student_name, quiz_title, percentage)
        img.save(path, format="PNG")
        messagebox.showinfo("Certificate Saved", f"Achievement certificate saved to:\n\n{path}")

    def handle_export_quiz_json(self, quiz):
        safe_title = "".join(ch if ch.isalnum() else "-" for ch in quiz.get("title", "quiz").lower()).strip("-")
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=f"{safe_title or 'quiz'}-quiz.json",
            filetypes=[("JSON Files", "*.json")]
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(quiz, f, indent=2)
        messagebox.showinfo("Exported", f"Quiz exported as JSON:\n\n{path}")

    @staticmethod
    def build_question_paper_html(quiz, include_key=True):
        import html as _html
        esc = lambda s: _html.escape(str(s or ""))
        questions = quiz.get("questions", [])
        q_blocks = []
        for idx, q in enumerate(questions, start=1):
            opts_html = "".join(
                f'<li style="margin:4px 0;"><strong>{chr(65 + oi)}.</strong> {esc(opt)}</li>'
                for oi, opt in enumerate(q.get("options", []))
            )
            code_html = f'<pre style="background:#f1f5f9;padding:10px;border-radius:6px;overflow-x:auto;">{esc(q["code"])}</pre>' if q.get("code") else ""
            q_blocks.append(f'''
                <div style="margin-bottom:18px; page-break-inside:avoid;">
                  <div style="font-weight:700; margin-bottom:6px;">Q{idx}. {esc(q.get("text", ""))}</div>
                  {code_html}
                  <ul style="list-style:none; padding-left:14px; margin:6px 0;">{opts_html}</ul>
                </div>
            ''')

        key_html = ""
        if include_key:
            key_items = []
            for idx, q in enumerate(questions, start=1):
                c_idx = int(q.get("correct", 0))
                opts = q.get("options", [])
                ans_txt = opts[c_idx] if 0 <= c_idx < len(opts) else ""
                key_items.append(f'<li style="margin:4px 0;"><strong>Q{idx}: {chr(65 + c_idx)}</strong> — {esc(ans_txt)}</li>')
            key_html = f'''
                <div style="margin-top:30px; padding-top:16px; border-top:2px solid #cbd5e1;">
                  <h2 style="font-size:16px; margin-bottom:10px;">Answer Key</h2>
                  <ol style="padding-left:20px;">{"".join(key_items)}</ol>
                </div>
            '''

        return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{esc(quiz.get("title", "Quiz"))} — Question Paper</title>
  <style>body {{ font-family: Arial, sans-serif; max-width: 820px; margin: 32px auto; padding: 0 20px; color: #0f172a; line-height: 1.5; }} @media print {{ .no-print {{ display: none; }} }}</style>
</head>
<body>
  <div class="no-print" style="margin-bottom:16px;">
    <button onclick="window.print()" style="padding:8px 14px; background:#4f46e5; color:#fff; border:none; border-radius:6px; cursor:pointer; font-weight:700;">🖨️ Print / Save PDF</button>
  </div>
  <h1 style="margin:0 0 6px;">{esc(quiz.get("title", "Quiz"))}</h1>
  <div style="color:#475569; font-size:14px; margin-bottom:18px; border-bottom:2px solid #0f172a; padding-bottom:10px;">
    Category: <strong>{esc(quiz.get("category", "General"))}</strong> &bull;
    Join Code: <strong>{esc(quiz.get("joinCode", "QZ-1001"))}</strong> &bull;
    Duration: <strong>{quiz.get("durationMinutes", 15)} mins</strong> &bull;
    Total Questions: <strong>{len(questions)}</strong> &bull;
    Pass: <strong>{quiz.get("passingScore", 70)}%</strong>
  </div>
  {"".join(q_blocks)}
  {key_html}
</body>
</html>'''

    def handle_export_question_paper(self, quiz):
        include_key = messagebox.askyesno("Answer Key", "Include Answer Key at the end of the printable Question Paper?")
        safe_title = "".join(ch if ch.isalnum() else "-" for ch in quiz.get("title", "quiz").lower()).strip("-")
        path = filedialog.asksaveasfilename(
            defaultextension=".html",
            initialfile=f"{safe_title or 'quiz'}-question-paper.html",
            filetypes=[("Printable HTML", "*.html")]
        )
        if not path:
            return
        html_doc = self.build_question_paper_html(quiz, include_key=include_key)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html_doc)
        messagebox.showinfo("Question Paper Saved", f"Printable Question Paper saved to:\n\n{path}\n\nOpen it in any browser to print or save as PDF.")

    def open_leaderboard_history_dialog(self):
        c = self.get_theme_colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title("🏆 Leaderboard & Attempt History")
        dialog.geometry("760x540")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        container = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        container.pack(fill="both", expand=True, padx=20, pady=20)

        tab_row = ctk.CTkFrame(container, fg_color="transparent")
        tab_row.pack(fill="x", padx=16, pady=(16, 10))

        body_scroll = ctk.CTkScrollableFrame(container, fg_color="transparent")
        body_scroll.pack(fill="both", expand=True, padx=16, pady=(0, 14))

        all_reports = self.db.get_teacher_reports()
        state = {"tab": "leaderboard"}

        def render_tab():
            for w in body_scroll.winfo_children():
                w.destroy()

            btn_lb.configure(fg_color=c["btn_cyan"] if state["tab"] == "leaderboard" else c["btn_neutral"], text_color=c["btn_cyan_text"] if state["tab"] == "leaderboard" else c["btn_neutral_text"])
            btn_hist.configure(fg_color=c["btn_cyan"] if state["tab"] == "history" else c["btn_neutral"], text_color=c["btn_cyan_text"] if state["tab"] == "history" else c["btn_neutral_text"])

            if state["tab"] == "leaderboard":
                ranked = sorted(all_reports, key=lambda r: (r.get("percentage", 0), r.get("score", 0)), reverse=True)[:15]
                if not ranked:
                    ctk.CTkLabel(body_scroll, text="No quiz submissions yet.", font=self.scaled_font(12), text_color=c["text_secondary"]).pack(pady=30)
                    return
                for idx, r in enumerate(ranked):
                    medal = "🥇" if idx == 0 else ("🥈" if idx == 1 else ("🥉" if idx == 2 else f"#{idx + 1}"))
                    row = ctk.CTkFrame(body_scroll, fg_color=c["bg_card_secondary"], corner_radius=8)
                    row.pack(fill="x", pady=3)
                    att_q = r.get("attemptedQuestions", r.get("totalQuestions", 0))
                    ctk.CTkLabel(row, text=medal, width=42, font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(10, 4), pady=8)
                    ctk.CTkLabel(row, text=r.get("studentName", "Candidate"), width=150, anchor="w", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=4)
                    ctk.CTkLabel(row, text=r.get("quizTitle", "Quiz"), width=210, anchor="w", font=self.scaled_font(11), text_color=c["text_cyan"]).pack(side="left", padx=4)
                    ctk.CTkLabel(row, text=f"Marks: {r.get('score', 0)}/{r.get('totalQuestions', 0)} | Att: {att_q}/{r.get('totalQuestions', 0)}", width=165, anchor="w", font=self.scaled_font(10), text_color=c["text_secondary"]).pack(side="left", padx=4)
                    ctk.CTkLabel(row, text=f"{r.get('percentage', 0)}%", width=60, anchor="e", font=self.scaled_font(12, weight="bold"), text_color="#10b981" if r.get("passed") else "#ef4444").pack(side="right", padx=12)
            else:
                stu = (self.student_name or "").lower()
                uname = (self.current_user.get("username", "") if self.current_user else "").lower()
                mine = [r for r in all_reports if r.get("studentName", "").lower() in (stu, uname, "candidate")]
                if not mine:
                    ctk.CTkLabel(body_scroll, text="You haven't completed any quizzes yet.", font=self.scaled_font(12), text_color=c["text_secondary"]).pack(pady=30)
                    return
                for r in mine:
                    row = ctk.CTkFrame(body_scroll, fg_color=c["bg_card_secondary"], corner_radius=8)
                    row.pack(fill="x", pady=3)
                    att_q = r.get("attemptedQuestions", r.get("totalQuestions", 0))
                    ctk.CTkLabel(row, text=r.get("quizTitle", "Quiz"), width=220, anchor="w", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(10, 6), pady=8)
                    ctk.CTkLabel(row, text=f"{r.get('score', 0)}/{r.get('totalQuestions', 0)} (Att {att_q})", width=120, anchor="w", font=self.scaled_font(10), text_color=c["text_cyan"]).pack(side="left", padx=4)
                    ctk.CTkLabel(row, text=f"{r.get('percentage', 0)}% {'PASSED' if r.get('passed') else 'FAILED'}", width=110, anchor="w", font=self.scaled_font(10, weight="bold"), text_color="#10b981" if r.get("passed") else "#ef4444").pack(side="left", padx=4)
                    ctk.CTkButton(row, text="📜 Cert", width=68, height=26, font=self.scaled_font(10, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=lambda rec=r: self.generate_certificate_png(rec["studentName"], rec["quizTitle"], rec["percentage"])).pack(side="right", padx=10, pady=5)

        def switch_tab(t):
            state["tab"] = t
            render_tab()

        btn_lb = ctk.CTkButton(tab_row, text="🏆 Top Leaderboard", height=32, font=self.scaled_font(11, weight="bold"), command=lambda: switch_tab("leaderboard"))
        btn_lb.pack(side="left", padx=(0, 8))
        btn_hist = ctk.CTkButton(tab_row, text="📊 My Attempt History", height=32, font=self.scaled_font(11, weight="bold"), command=lambda: switch_tab("history"))
        btn_hist.pack(side="left")
        ctk.CTkButton(tab_row, text="Close", width=80, height=32, font=self.scaled_font(11), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=dialog.destroy).pack(side="right")

        render_tab()

    def handle_delete_quiz(self, quiz):
        if messagebox.askyesno("Delete Quiz", f"Are you sure you want to delete '{quiz['title']}'?\nThis action cannot be undone."):
            self.db.delete_quiz(quiz["id"])
            messagebox.showinfo("Deleted", f"Quiz '{quiz['title']}' deleted.")
            self.render_examiner_studio()

    def handle_import_quiz_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                quiz = json.load(f)
            if not quiz.get("title") or not isinstance(quiz.get("questions"), list) or len(quiz["questions"]) == 0:
                raise ValueError("Invalid quiz JSON schema")
            quiz["id"] = f"quiz-{int(time.time())}"
            if not quiz.get("joinCode"):
                quiz["joinCode"] = f"QZ-{random.randint(1000, 9999)}"
            if not quiz.get("teacherName"):
                quiz["teacherName"] = self.teacher_name
            self.db.save_quiz(quiz)
            messagebox.showinfo("Imported", f"Imported '{quiz['title']}' (Code: {quiz['joinCode']}) successfully!")
            self.render_examiner_studio()
        except Exception as exc:
            messagebox.showerror("Import Failed", f"Failed to import quiz JSON:\n{exc}")

    # =========================================================================
    # DIALOGS: CREATE / EDIT QUIZ & AI SYNTHESIZER
    # =========================================================================
    def open_create_quiz_dialog(self):
        self.open_quiz_editor_dialog(None)

    def open_quiz_editor_dialog(self, quiz=None):
        c = self.get_theme_colors()
        is_edit = quiz is not None
        working_quiz = json.loads(json.dumps(quiz)) if is_edit else {
            "id": f"quiz-{int(time.time())}",
            "joinCode": f"QZ-{random.randint(1000, 9999)}",
            "title": "",
            "category": "Computer Science",
            "description": "",
            "durationMinutes": 15,
            "passingScore": 70,
            "teacherName": self.teacher_name,
            "tags": ["Quiz"],
            "questions": [
                {
                    "id": f"q-{int(time.time())}",
                    "text": "Sample Question 1",
                    "code": None,
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct": 0,
                    "explanation": "Explanation for why Option A is correct."
                }
            ]
        }
        if not working_quiz.get("questions"):
            working_quiz["questions"] = [{
                "id": f"q-{int(time.time())}",
                "text": "Sample Question 1",
                "code": None,
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct": 0,
                "explanation": ""
            }]

        dialog = ctk.CTkToplevel(self)
        dialog.title("Edit Quiz & Questions" if is_edit else "Create New Quiz")
        dialog.geometry("700x740")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(scroll, text="✏️ Edit Quiz & Questions" if is_edit else "⚡ New Quiz Setup", font=self.scaled_font(18, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 12))

        ctk.CTkLabel(scroll, text="Quiz Title:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(2, 2))
        title_in = ctk.CTkEntry(scroll, placeholder_text="e.g. Distributed Database Architecture", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        title_in.insert(0, working_quiz.get("title", ""))
        title_in.pack(fill="x", pady=(0, 8))

        code_row = ctk.CTkFrame(scroll, fg_color="transparent")
        code_row.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(code_row, text="Student Join Code:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 10))
        code_in = ctk.CTkEntry(code_row, width=140, height=36, fg_color=c["bg_card_secondary"], text_color=c["accent_primary"], border_color=c["card_border"], font=self.scaled_font(12, weight="bold"))
        code_in.insert(0, working_quiz.get("joinCode", f"QZ-{random.randint(1000, 9999)}"))
        code_in.pack(side="left", padx=(0, 10))

        def roll_code():
            code_in.delete(0, "end")
            code_in.insert(0, f"QZ-{random.randint(1000, 9999)}")

        ctk.CTkButton(code_row, text="🎲 Roll New", width=90, height=32, font=self.scaled_font(11), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=roll_code).pack(side="left")

        ctk.CTkLabel(scroll, text="Category:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(2, 2))
        cat_in = ctk.CTkEntry(scroll, placeholder_text="e.g. Cloud Engineering", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        cat_in.insert(0, working_quiz.get("category", "Computer Science"))
        cat_in.pack(fill="x", pady=(0, 8))

        meta_row = ctk.CTkFrame(scroll, fg_color="transparent")
        meta_row.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(meta_row, text="Duration (Minutes):", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 6))
        dur_in = ctk.CTkEntry(meta_row, width=80, height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        dur_in.insert(0, str(working_quiz.get("durationMinutes", 15)))
        dur_in.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(meta_row, text="Passing Score (%):", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 6))
        pass_in = ctk.CTkEntry(meta_row, width=80, height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        pass_in.insert(0, str(working_quiz.get("passingScore", 70)))
        pass_in.pack(side="left")

        ctk.CTkLabel(scroll, text="Description / Instructions:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(2, 2))
        desc_in = ctk.CTkEntry(scroll, placeholder_text="Provide quiz overview or instructions...", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        desc_in.insert(0, working_quiz.get("description", ""))
        desc_in.pack(fill="x", pady=(0, 8))

        sched_box = ctk.CTkFrame(scroll, fg_color=c["bg_card_secondary"], corner_radius=8, border_width=1, border_color=c["card_border"])
        sched_box.pack(fill="x", pady=(2, 10))
        sched_hdr = ctk.CTkFrame(sched_box, fg_color="transparent")
        sched_hdr.pack(fill="x", padx=10, pady=(8, 4))
        ctk.CTkLabel(sched_hdr, text="⏰ Optional Live Schedule (YYYY-MM-DD HH:MM — blank = Always Live)", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left")

        sched_inputs = ctk.CTkFrame(sched_box, fg_color="transparent")
        sched_inputs.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkLabel(sched_inputs, text="Go Live At:", font=self.scaled_font(10, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 4))
        live_from_in = ctk.CTkEntry(sched_inputs, placeholder_text="2026-12-10 14:00", width=155, height=30, fg_color=c["bg_card"], text_color=c["text_primary"], border_color=c["card_border"])
        live_from_in.insert(0, (working_quiz.get("liveFrom") or "").replace("T", " ")[:16])
        live_from_in.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(sched_inputs, text="End At:", font=self.scaled_font(10, weight="bold"), text_color=c["text_secondary"]).pack(side="left", padx=(0, 4))
        live_until_in = ctk.CTkEntry(sched_inputs, placeholder_text="2026-12-10 16:00", width=155, height=30, fg_color=c["bg_card"], text_color=c["text_primary"], border_color=c["card_border"])
        live_until_in.insert(0, (working_quiz.get("liveUntil") or "").replace("T", " ")[:16])
        live_until_in.pack(side="left", padx=(0, 10))

        def clear_sched():
            live_from_in.delete(0, "end")
            live_until_in.delete(0, "end")

        ctk.CTkButton(sched_hdr, text="✕ Clear", width=66, height=24, font=self.scaled_font(10), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=clear_sched).pack(side="right")

        # Multi-question editor controls
        q_nav_row = ctk.CTkFrame(scroll, fg_color=c["bg_card_secondary"], corner_radius=8, border_width=1, border_color=c["card_border"])
        q_nav_row.pack(fill="x", pady=(4, 10))

        q_status_lbl = ctk.CTkLabel(q_nav_row, text="", font=self.scaled_font(12, weight="bold"), text_color=c["text_cyan"])
        q_status_lbl.pack(side="left", padx=12, pady=8)

        q_btn_box = ctk.CTkFrame(q_nav_row, fg_color="transparent")
        q_btn_box.pack(side="right", padx=8, pady=6)

        ctk.CTkLabel(scroll, text="Question Prompt:", font=self.scaled_font(12, weight="bold"), text_color=c["text_cyan"]).pack(anchor="w", pady=(4, 2))
        q_prompt_in = ctk.CTkEntry(scroll, placeholder_text="Type the question prompt...", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        q_prompt_in.pack(fill="x", pady=(0, 8))

        correct_var = tk.IntVar(value=0)
        opt_inputs = []
        for i in range(4):
            opt_row = ctk.CTkFrame(scroll, fg_color="transparent")
            opt_row.pack(fill="x", pady=(0, 4))
            ctk.CTkRadioButton(opt_row, text=f"{chr(65 + i)}", variable=correct_var, value=i, width=46, font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left")
            oi = ctk.CTkEntry(opt_row, height=32, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
            oi.pack(side="left", fill="x", expand=True)
            opt_inputs.append(oi)

        ctk.CTkLabel(scroll, text="Explanation:", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w", pady=(6, 2))
        exp_in = ctk.CTkEntry(scroll, placeholder_text="Explain why the chosen answer is correct...", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        exp_in.pack(fill="x", pady=(0, 10))

        ed_state = {"idx": 0}

        def save_current_q():
            q_obj = working_quiz["questions"][ed_state["idx"]]
            q_obj["text"] = q_prompt_in.get().strip() or "Untitled Question"
            q_obj["options"] = [oi.get().strip() or f"Option {chr(65 + i)}" for i, oi in enumerate(opt_inputs)]
            q_obj["correct"] = int(correct_var.get())
            q_obj["explanation"] = exp_in.get().strip()

        def load_current_q():
            total_q = len(working_quiz["questions"])
            idx = ed_state["idx"]
            q_obj = working_quiz["questions"][idx]
            q_status_lbl.configure(text=f"Question {idx + 1} of {total_q}")
            q_prompt_in.delete(0, "end")
            q_prompt_in.insert(0, q_obj.get("text", ""))
            opts = q_obj.get("options", ["Option A", "Option B", "Option C", "Option D"])
            for i, oi in enumerate(opt_inputs):
                oi.delete(0, "end")
                oi.insert(0, opts[i] if i < len(opts) else f"Option {chr(65 + i)}")
            correct_var.set(int(q_obj.get("correct", 0)))
            exp_in.delete(0, "end")
            exp_in.insert(0, q_obj.get("explanation", ""))

        def prev_q():
            save_current_q()
            if ed_state["idx"] > 0:
                ed_state["idx"] -= 1
                load_current_q()

        def next_q():
            save_current_q()
            if ed_state["idx"] < len(working_quiz["questions"]) - 1:
                ed_state["idx"] += 1
                load_current_q()

        def add_q():
            save_current_q()
            working_quiz["questions"].append({
                "id": f"q-{int(time.time() * 1000)}",
                "text": f"Question {len(working_quiz['questions']) + 1}",
                "code": None,
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct": 0,
                "explanation": ""
            })
            ed_state["idx"] = len(working_quiz["questions"]) - 1
            load_current_q()

        def remove_q():
            if len(working_quiz["questions"]) <= 1:
                messagebox.showwarning("Cannot Remove", "A quiz must contain at least 1 question.")
                return
            working_quiz["questions"].pop(ed_state["idx"])
            if ed_state["idx"] >= len(working_quiz["questions"]):
                ed_state["idx"] = len(working_quiz["questions"]) - 1
            load_current_q()

        ctk.CTkButton(q_btn_box, text="◀ Prev", width=62, height=28, font=self.scaled_font(10), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=prev_q).pack(side="left", padx=2)
        ctk.CTkButton(q_btn_box, text="Next ▶", width=62, height=28, font=self.scaled_font(10), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=next_q).pack(side="left", padx=2)
        ctk.CTkButton(q_btn_box, text="+ Add", width=62, height=28, font=self.scaled_font(10, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=add_q).pack(side="left", padx=2)
        ctk.CTkButton(q_btn_box, text="✕ Remove", width=74, height=28, font=self.scaled_font(10), fg_color="#ef4444", hover_color="#dc2626", text_color="#ffffff", command=remove_q).pack(side="left", padx=2)

        load_current_q()

        def on_save():
            save_current_q()
            title = title_in.get().strip()
            if not title:
                messagebox.showerror("Error", "Title is required")
                return
            lf_raw = live_from_in.get().strip()
            lu_raw = live_until_in.get().strip()
            lf_dt = parse_schedule_dt(lf_raw) if lf_raw else None
            lu_dt = parse_schedule_dt(lu_raw) if lu_raw else None
            if lf_raw and not lf_dt:
                messagebox.showerror("Invalid Schedule", "Go Live At must use YYYY-MM-DD HH:MM format (or leave blank).")
                return
            if lu_raw and not lu_dt:
                messagebox.showerror("Invalid Schedule", "End At must use YYYY-MM-DD HH:MM format (or leave blank).")
                return
            if lf_dt and lu_dt and lu_dt <= lf_dt:
                messagebox.showerror("Invalid Schedule", "End At time must be after Go Live At time.")
                return
            join_code = code_in.get().strip().upper() or f"QZ-{random.randint(1000, 9999)}"
            working_quiz["title"] = title
            working_quiz["joinCode"] = join_code
            working_quiz["category"] = cat_in.get().strip() or "General"
            working_quiz["description"] = desc_in.get().strip() or "Standardized academic quiz."
            working_quiz["durationMinutes"] = int(dur_in.get().strip() or 10)
            working_quiz["passingScore"] = int(pass_in.get().strip() or 70)
            working_quiz["liveFrom"] = lf_dt.strftime("%Y-%m-%dT%H:%M") if lf_dt else ""
            working_quiz["liveUntil"] = lu_dt.strftime("%Y-%m-%dT%H:%M") if lu_dt else ""
            working_quiz["teacherName"] = working_quiz.get("teacherName") or self.teacher_name
            working_quiz["tags"] = working_quiz.get("tags") or [working_quiz["category"], "Core"]
            self.db.save_quiz(working_quiz)
            dialog.destroy()
            messagebox.showinfo("Quiz Saved", f"Quiz '{title}' saved with Join Code: {working_quiz['joinCode']}")
            self.render_examiner_studio()

        ctk.CTkButton(
            scroll,
            text="Save & Publish Quiz 🚀",
            font=self.scaled_font(13, weight="bold"),
            fg_color="#10b981",
            hover_color="#059669",
            text_color="#ffffff",
            height=40,
            command=on_save
        ).pack(fill="x", pady=(10, 8))

    def open_ai_synthesizer_dialog(self):
        c = self.get_theme_colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title("AI Quiz Synthesizer")
        dialog.geometry("560x440")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        content = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        content.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(content, text="🤖 AI Quiz Synthesizer", font=self.scaled_font(18, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=20, pady=(20, 4))
        ctk.CTkLabel(content, text="Generate multi-item quiz banks dynamically with verified keys.", font=self.scaled_font(12), text_color=c["text_secondary"]).pack(anchor="w", padx=20, pady=(0, 16))

        ctk.CTkLabel(content, text="Subject / Topic:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=20, pady=(0, 2))
        topic_in = ctk.CTkEntry(content, placeholder_text="e.g. Distributed Consensus Algorithms", height=38, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        topic_in.insert(0, "Distributed Systems (Raft & Paxos)")
        topic_in.pack(fill="x", padx=20, pady=(0, 12))

        diff_row = ctk.CTkFrame(content, fg_color="transparent")
        diff_row.pack(fill="x", padx=20, pady=(0, 20))

        ctk.CTkLabel(diff_row, text="Questions:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 8))
        count_menu = ctk.CTkOptionMenu(diff_row, values=["3", "5", "8"], width=80, height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], button_color=c["card_border"])
        count_menu.set("5")
        count_menu.pack(side="left", padx=(0, 18))

        ctk.CTkLabel(diff_row, text="Difficulty:", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 8))
        diff_menu = ctk.CTkOptionMenu(diff_row, values=["Beginner", "Medium", "Advanced"], height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], button_color=c["card_border"])
        diff_menu.set("Medium")
        diff_menu.pack(side="left")

        def on_generate():
            topic = topic_in.get().strip() or "General Technology"
            diff = diff_menu.get()
            num_q = int(count_menu.get())
            dialog.destroy()
            self.generate_ai_quiz(topic, diff, num_q)

        ctk.CTkButton(
            content,
            text="Synthesize Quiz ⚡",
            font=self.scaled_font(13, weight="bold"),
            fg_color=c["btn_cyan"],
            hover_color="#0369a1",
            text_color=c["btn_cyan_text"],
            height=42,
            command=on_generate
        ).pack(fill="x", padx=20, pady=(10, 20))

    def generate_ai_quiz(self, topic, difficulty, num_questions=5):
        raw_res = generate_quiz_with_ai(topic=topic, num_questions=num_questions, difficulty=difficulty)
        questions = raw_res if isinstance(raw_res, list) else raw_res.get("questions", [])
        if not questions:
            messagebox.showerror("Error", "Failed to synthesize questions.")
            return

        new_quiz = {
            "id": f"quiz-ai-{int(time.time())}",
            "joinCode": f"QZ-{random.randint(1000, 9999)}",
            "title": f"{topic} ({difficulty})",
            "category": "AI Synthesized",
            "description": f"Automated quiz focusing on core principles of {topic}.",
            "durationMinutes": 10,
            "passingScore": 70,
            "teacherName": self.teacher_name,
            "tags": [topic.split()[0], difficulty, "AI"],
            "questions": questions
        }
        self.db.save_quiz(new_quiz)
        messagebox.showinfo("AI Generated", f"Quiz '{new_quiz['title']}' generated successfully with Code: {new_quiz['joinCode']}")
        self.render_examiner_studio()

    # =========================================================================
    # VIEW 7: CLASSROOM GROUPS / SERVERS & IN-CHAT QUIZZES
    # =========================================================================
    def render_groups_hub(self):
        self.clear_workspace()
        c = self.get_theme_colors()
        user = self.logged_in_user or {}
        role = (user.get("role") or "student").lower()
        is_staff = role in ("faculty", "teacher", "examiner", "instructor", "admin")
        member_code = user.get("member_code") or ("TCH-1001" if is_staff else "STU-1001")
        user_id = user.get("id") or f"usr-{role}-local"

        outer = ctk.CTkFrame(self.workspace, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=28, pady=(16, 20))

        # Top Hero Row
        hdr = ctk.CTkFrame(outer, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 12))
        hdr_left = ctk.CTkFrame(hdr, fg_color="transparent")
        hdr_left.pack(side="left")
        ctk.CTkLabel(hdr_left, text="💬 Classroom Groups & In-Chat Quizzes", font=self.scaled_font(22, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(hdr_left, text="Join a teacher's group with a code, stay connected, and take quizzes posted inside the chat.", font=self.scaled_font(12), text_color=c["text_secondary"]).pack(anchor="w")

        hdr_right = ctk.CTkFrame(hdr, fg_color="transparent")
        hdr_right.pack(side="right")
        id_label = "Admin ID" if role == "admin" else ("Teacher ID" if is_staff else "Student ID")
        ctk.CTkLabel(hdr_right, text=f"{id_label}: {member_code}", font=self.scaled_font(12, weight="bold"), text_color=c["badge_cyan_text"], fg_color=c["badge_cyan_bg"], corner_radius=8, padx=12, pady=6).pack(side="left", padx=(0, 10))
        if is_staff:
            ctk.CTkButton(hdr_right, text="+ Create Group / Server", height=36, font=self.scaled_font(12, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=self.open_create_group_dialog).pack(side="left")

        # Main 2-Column Split
        split = ctk.CTkFrame(outer, fg_color="transparent")
        split.pack(fill="both", expand=True)

        # Left Sidebar: Join & Group List
        sidebar = ctk.CTkFrame(split, width=290, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        sidebar.pack(side="left", fill="y", padx=(0, 14))
        sidebar.pack_propagate(False)

        ctk.CTkLabel(sidebar, text="🔑 Join Group with Code", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=14, pady=(14, 4))
        join_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        join_row.pack(fill="x", padx=14, pady=(0, 12))
        join_entry = ctk.CTkEntry(join_row, placeholder_text="e.g. GRP-1001", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"], font=self.scaled_font(12, weight="bold"))
        join_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        def do_join():
            cd = join_entry.get().strip().upper()
            if not cd:
                messagebox.showwarning("Invite Code", "Enter a Group Invite Code (e.g. GRP-1001).")
                return
            ok, res = self.db.join_group_by_code(cd, user_id, member_code, user.get("full_name", "User"), role)
            if not ok:
                messagebox.showerror("Not Found", res)
                return
            self.active_group_id = res["groupId"]
            messagebox.showinfo("Joined Group", f"Joined '{res['groupName']}'! You will stay in this group.")
            self.render_groups_hub()

        ctk.CTkButton(join_row, text="Join", width=56, height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["accent_primary"], hover_color=c["accent_hover"], text_color="#ffffff", command=do_join).pack(side="left")

        ctk.CTkLabel(sidebar, text="MY JOINED GROUPS", font=self.scaled_font(10, weight="bold"), text_color=c["text_dim"]).pack(anchor="w", padx=14, pady=(4, 6))

        groups_scroll = ctk.CTkScrollableFrame(sidebar, fg_color="transparent")
        groups_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 10))

        my_groups = self.db.get_user_groups(user_id, role)
        active_gid = getattr(self, "active_group_id", None)
        if not active_gid or not any(g["id"] == active_gid for g in my_groups):
            active_gid = my_groups[0]["id"] if my_groups else None
            self.active_group_id = active_gid

        if not my_groups:
            ctk.CTkLabel(groups_scroll, text="No groups yet.\nJoin with code GRP-1001!", font=self.scaled_font(11), text_color=c["text_secondary"], justify="center").pack(pady=30)
        else:
            for g in my_groups:
                is_sel = g["id"] == active_gid
                g_btn = ctk.CTkButton(
                    groups_scroll,
                    text=f"{g['name']}\n🔑 {g['inviteCode']}  •  👥 {g['memberCount']}",
                    anchor="w",
                    height=52,
                    font=self.scaled_font(11, weight="bold" if is_sel else "normal"),
                    fg_color=c["accent_primary"] if is_sel else c["bg_card_secondary"],
                    hover_color=c["accent_hover"] if is_sel else c["bg_card_hover"],
                    text_color="#ffffff" if is_sel else c["text_primary"],
                    command=lambda gid=g["id"]: (setattr(self, "active_group_id", gid), self.render_groups_hub())
                )
                g_btn.pack(fill="x", pady=3, padx=4)

        # Right Panel: Active Group Chat & Quizzes
        chat_panel = ctk.CTkFrame(split, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        chat_panel.pack(side="left", fill="both", expand=True)

        active_group = next((g for g in my_groups if g["id"] == active_gid), None)
        if not active_group:
            ctk.CTkLabel(chat_panel, text="💬 Select or join a classroom group to view chats & quizzes.", font=self.scaled_font(14), text_color=c["text_secondary"]).pack(expand=True)
            return

        # Group Header
        g_hdr = ctk.CTkFrame(chat_panel, fg_color=c["bg_card_secondary"], corner_radius=0)
        g_hdr.pack(fill="x")
        gh_inner = ctk.CTkFrame(g_hdr, fg_color="transparent")
        gh_inner.pack(fill="x", padx=16, pady=12)

        gh_left = ctk.CTkFrame(gh_inner, fg_color="transparent")
        gh_left.pack(side="left")
        ctk.CTkLabel(gh_left, text=active_group["name"], font=self.scaled_font(15, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(gh_left, text=f"{active_group['subject']}  •  Host: {active_group['teacherName']} ({active_group.get('teacherCode', 'TCH-1001')})", font=self.scaled_font(11), text_color=c["text_secondary"]).pack(anchor="w")

        gh_right = ctk.CTkFrame(gh_inner, fg_color="transparent")
        gh_right.pack(side="right")

        def copy_grp_code():
            self.clipboard_clear()
            self.clipboard_append(active_group["inviteCode"])
            messagebox.showinfo("Copied", f"Group Invite Code '{active_group['inviteCode']}' copied!")

        ctk.CTkButton(gh_right, text=f"🔑 {active_group['inviteCode']} 📋", height=30, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=copy_grp_code).pack(side="left", padx=4)
        ctk.CTkButton(gh_right, text="📱 QR", width=62, height=30, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=lambda g=active_group: self.open_group_qr_dialog(g)).pack(side="left", padx=4)
        ctk.CTkButton(gh_right, text=f"👥 Members ({active_group['memberCount']})", height=30, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=lambda g=active_group: self.open_group_members_dialog(g)).pack(side="left", padx=4)
        if active_group["teacherId"] != user_id:
            def leave_grp():
                if messagebox.askyesno("Leave Group", f"Leave '{active_group['name']}'?"):
                    self.db.remove_group_member(active_group["id"], user_id)
                    self.active_group_id = None
                    self.render_groups_hub()
            ctk.CTkButton(gh_right, text="🚪 Leave", width=70, height=30, font=self.scaled_font(11, weight="bold"), fg_color="#ef4444", hover_color="#dc2626", text_color="#ffffff", command=leave_grp).pack(side="left", padx=4)

        msgs = self.db.get_group_messages(active_group["id"])
        pinned = [m for m in msgs if m.get("pinned")]
        if pinned:
            pin_bar = ctk.CTkFrame(chat_panel, fg_color="#fef3c7" if self.current_theme == "light" else "#451a03", corner_radius=0)
            pin_bar.pack(fill="x")
            ctk.CTkLabel(pin_bar, text=f"📌 Pinned: {pinned[-1].get('content', '')}", font=self.scaled_font(11, weight="bold"), text_color="#92400e" if self.current_theme == "light" else "#fde68a", anchor="w").pack(fill="x", padx=16, pady=6)

        # Chat Feed
        feed_scroll = ctk.CTkScrollableFrame(chat_panel, fg_color="transparent")
        feed_scroll.pack(fill="both", expand=True, padx=14, pady=10)

        for m in msgs:
            is_ann = m.get("msgType") == "announcement"
            card = ctk.CTkFrame(feed_scroll, fg_color=c["bg_card_secondary"], corner_radius=10, border_width=1, border_color="#f59e0b" if is_ann else c["card_border"])
            card.pack(fill="x", pady=4)
            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=12, pady=(8, 2))
            s_role = (m.get("senderRole") or "student").upper()
            s_code = m.get("senderCode") or ""
            ctk.CTkLabel(top, text=f"{m.get('senderName', 'User')}  •  {s_role}  •  {s_code}", font=self.scaled_font(11, weight="bold"), text_color=c["text_cyan"]).pack(side="left")
            if is_staff:
                ctk.CTkButton(top, text="📌 Unpin" if m.get("pinned") else "📌 Pin", width=62, height=22, font=self.scaled_font(9, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=lambda mid=m["id"]: (self.db.toggle_pin_message(active_group["id"], mid), self.render_groups_hub())).pack(side="right")

            if m.get("msgType") == "quiz":
                if m.get("content"):
                    ctk.CTkLabel(card, text=m["content"], font=self.scaled_font(11), text_color=c["text_secondary"], anchor="w").pack(fill="x", padx=12, pady=(0, 4))
                qbox = ctk.CTkFrame(card, fg_color=c["bg_card"], corner_radius=8, border_width=1, border_color=c["accent_primary"])
                qbox.pack(fill="x", padx=12, pady=(2, 10))
                meta = m.get("meta") or {}
                db_quizzes = self.db.get_all_quizzes()
                matched_q = next((dq for dq in db_quizzes if dq["id"] == m.get("quizId") or (m.get("quizJoinCode") and dq.get("joinCode", "").upper() == m.get("quizJoinCode", "").upper())), None)
                sched_target = matched_q if matched_q else {"liveFrom": meta.get("liveFrom", ""), "liveUntil": meta.get("liveUntil", "")}
                q_sched = get_quiz_schedule_status(sched_target)
                q_info = ctk.CTkFrame(qbox, fg_color="transparent")
                q_info.pack(side="left", fill="x", expand=True, padx=12, pady=8)
                ctk.CTkLabel(q_info, text=f"📝 IN-CHAT QUIZ  •  CODE: {m.get('quizJoinCode', 'QZ-1001')}" + (f"  •  {q_sched['badge']}" if q_sched["state"] != "always" else ""), font=self.scaled_font(10, weight="bold"), text_color=c["accent_primary"]).pack(anchor="w")
                ctk.CTkLabel(q_info, text=m.get("quizTitle", "Quiz"), font=self.scaled_font(13, weight="bold"), text_color=c["text_primary"]).pack(anchor="w")
                ctk.CTkLabel(q_info, text=f"⏱️ {meta.get('durationMinutes', 10)} mins  •  ❓ {meta.get('questionCount', '?')} Questions" + (f"  •  📅 {q_sched['detail']}" if q_sched["state"] != "always" else ""), font=self.scaled_font(10), text_color=c["text_secondary"]).pack(anchor="w")
                ctk.CTkButton(
                    qbox,
                    text="Start Quiz ⚡" if q_sched["can_start"] else ("🕒 Upcoming" if q_sched["state"] == "upcoming" else "⛔ Ended"),
                    height=34,
                    font=self.scaled_font(11, weight="bold"),
                    fg_color=c["btn_cyan"] if q_sched["can_start"] else c["btn_neutral"],
                    hover_color=c["btn_cyan_hover"] if q_sched["can_start"] else c["btn_neutral_hover"],
                    text_color=c["btn_cyan_text"] if q_sched["can_start"] else c["text_secondary"],
                    state="normal" if q_sched["can_start"] else "disabled",
                    command=lambda qid=m.get("quizId", ""), qcd=m.get("quizJoinCode", ""): self.start_quiz_from_group(qid, qcd)
                ).pack(side="right", padx=12)
            elif m.get("msgType") == "poll":
                ctk.CTkLabel(card, text=f"📊 {m.get('content', '')}", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"], anchor="w").pack(fill="x", padx=12, pady=(2, 6))
                meta = m.get("meta") or {}
                opts = meta.get("options") or []
                votes = meta.get("votes") or {}
                total_v = len(votes)
                for oi, opt_txt in enumerate(opts):
                    cnt = sum(1 for v in votes.values() if v == oi)
                    pct = round((cnt / total_v) * 100) if total_v > 0 else 0
                    voted = votes.get(user_id) == oi
                    ctk.CTkButton(
                        card,
                        text=f"{'✅ ' if voted else ''}{opt_txt}   —   {cnt} vote(s) ({pct}%)",
                        anchor="w",
                        height=30,
                        font=self.scaled_font(11, weight="bold" if voted else "normal"),
                        fg_color=c["accent_primary"] if voted else c["bg_card"],
                        hover_color=c["accent_hover"] if voted else c["bg_card_hover"],
                        text_color="#ffffff" if voted else c["text_primary"],
                        command=lambda mid=m["id"], idx=oi: (self.db.vote_group_poll(active_group["id"], mid, user_id, idx), self.render_groups_hub())
                    ).pack(fill="x", padx=12, pady=2)
                ctk.CTkLabel(card, text=f"{total_v} total vote(s)", font=self.scaled_font(9), text_color=c["text_dim"]).pack(anchor="w", padx=12, pady=(2, 8))
            else:
                ctk.CTkLabel(card, text=m.get("content", ""), font=self.scaled_font(12), text_color=c["text_primary"], wraplength=680, justify="left", anchor="w").pack(fill="x", padx=12, pady=(2, 10))

        # Bottom Composer
        comp = ctk.CTkFrame(chat_panel, fg_color=c["bg_card_secondary"], corner_radius=0)
        comp.pack(fill="x")

        if is_staff:
            t_bar = ctk.CTkFrame(comp, fg_color="transparent")
            t_bar.pack(fill="x", padx=14, pady=(8, 4))
            ann_var = tk.BooleanVar(value=False)
            ctk.CTkCheckBox(t_bar, text="📢 Post as Announcement", variable=ann_var, font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=(0, 12))
            ctk.CTkButton(t_bar, text="📝 Post / Create Quiz in Chat", height=28, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=lambda gid=active_group["id"]: self.open_group_quiz_dialog(gid)).pack(side="left", padx=(0, 8))
            ctk.CTkButton(t_bar, text="📊 Create Poll", height=28, font=self.scaled_font(11, weight="bold"), fg_color=c["btn_neutral"], hover_color=c["btn_neutral_hover"], text_color=c["btn_neutral_text"], command=lambda gid=active_group["id"]: self.open_group_poll_dialog(gid)).pack(side="left")
        else:
            ann_var = tk.BooleanVar(value=False)

        msg_row = ctk.CTkFrame(comp, fg_color="transparent")
        msg_row.pack(fill="x", padx=14, pady=(6, 12))
        msg_in = ctk.CTkEntry(msg_row, placeholder_text="Message group or ask your teacher...", height=38, fg_color=c["bg_card"], text_color=c["text_primary"], border_color=c["card_border"], font=self.scaled_font(12))
        msg_in.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def send_msg():
            txt = msg_in.get().strip()
            if not txt:
                return
            mtype = "announcement" if (is_staff and ann_var.get()) else "text"
            self.db.post_group_message(active_group["id"], user_id, member_code, user.get("full_name", "User"), role, msg_type=mtype, content=txt)
            self.render_groups_hub()

        msg_in.bind("<Return>", lambda _: send_msg())
        ctk.CTkButton(msg_row, text="Send ➤", width=90, height=38, font=self.scaled_font(12, weight="bold"), fg_color=c["accent_primary"], hover_color=c["accent_hover"], text_color="#ffffff", command=send_msg).pack(side="left")

    def start_quiz_from_group(self, quiz_id, join_code):
        quizzes = self.db.get_all_quizzes()
        found = next((q for q in quizzes if q["id"] == quiz_id or (join_code and q.get("joinCode", "").upper() == join_code.upper())), None)
        if not found:
            messagebox.showerror("Not Found", "Could not find this quiz in the database.")
            return
        self.open_readiness_modal(found)

    def open_create_group_dialog(self):
        c = self.get_theme_colors()
        user = self.logged_in_user or {}
        dialog = ctk.CTkToplevel(self)
        dialog.title("Create Classroom Group / Server")
        dialog.geometry("480x380")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        box = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        box.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(box, text="💬 Create Classroom Group", font=self.scaled_font(17, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18, pady=(16, 10))
        ctk.CTkLabel(box, text="Group Name:", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18)
        name_in = ctk.CTkEntry(box, placeholder_text="e.g. CSE-B Computer Networks", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        name_in.pack(fill="x", padx=18, pady=(4, 10))
        ctk.CTkLabel(box, text="Subject:", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18)
        subj_in = ctk.CTkEntry(box, placeholder_text="e.g. Computer Networks", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        subj_in.pack(fill="x", padx=18, pady=(4, 10))
        ctk.CTkLabel(box, text="Description:", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18)
        desc_in = ctk.CTkEntry(box, placeholder_text="Class notes & quiz instructions...", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        desc_in.pack(fill="x", padx=18, pady=(4, 16))

        def create_now():
            gname = name_in.get().strip()
            if not gname:
                messagebox.showwarning("Required", "Please enter a Group Name.")
                return
            created = self.db.create_group(gname, subj_in.get().strip(), desc_in.get().strip(), user.get("id", "usr-fac-1"), user.get("member_code", "TCH-1001"), user.get("full_name", "Teacher"))
            self.active_group_id = created["id"]
            dialog.destroy()
            messagebox.showinfo("Group Created", f"Group '{gname}' created!\nInvite Code: {created['inviteCode']}")
            self.render_groups_hub()

        ctk.CTkButton(box, text="Create Group 🚀", height=38, font=self.scaled_font(12, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=create_now).pack(fill="x", padx=18)

    def open_group_members_dialog(self, group):
        c = self.get_theme_colors()
        user = self.logged_in_user or {}
        role = (user.get("role") or "student").lower()
        is_staff = role in ("faculty", "teacher", "examiner", "instructor", "admin")
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Members — {group['name']}")
        dialog.geometry("500x440")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        ctk.CTkLabel(scroll, text=f"👥 {group['name']} ({len(group.get('members', []))} Members)", font=self.scaled_font(15, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(4, 10))

        for m in group.get("members", []):
            row = ctk.CTkFrame(scroll, fg_color=c["bg_card_secondary"], corner_radius=8)
            row.pack(fill="x", pady=4)
            is_host = m["userId"] == group["teacherId"]
            ctk.CTkLabel(row, text=f"{m['fullName']} {'👑' if is_host else ''}  •  {m['role'].upper()}  •  {m.get('memberCode', 'N/A')}", font=self.scaled_font(11, weight="bold"), text_color=c["text_primary"]).pack(side="left", padx=12, pady=10)
            if is_staff and not is_host and m["userId"] != user.get("id"):
                ctk.CTkButton(row, text="Remove", width=68, height=26, font=self.scaled_font(10, weight="bold"), fg_color="#ef4444", hover_color="#dc2626", text_color="#ffffff", command=lambda uid=m["userId"]: (self.db.remove_group_member(group["id"], uid), dialog.destroy(), self.render_groups_hub())).pack(side="right", padx=10)

    def open_group_qr_dialog(self, group):
        c = self.get_theme_colors()
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Group QR — {group['inviteCode']}")
        dialog.geometry("420x440")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        box = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        box.pack(fill="both", expand=True, padx=20, pady=20)

        share_url = f"https://vanshika071417.github.io/Online_Quiz_System/?group={quote(group['inviteCode'])}"
        ctk.CTkLabel(box, text=f"📱 {group['name']}", font=self.scaled_font(15, weight="bold"), text_color=c["text_primary"]).pack(pady=(16, 2))
        ctk.CTkLabel(box, text=f"Invite Code: {group['inviteCode']}", font=self.scaled_font(12, weight="bold"), text_color=c["text_cyan"]).pack(pady=(0, 10))

        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=3)
        qr.add_data(share_url)
        qr.make(fit=True)
        pil_img = qr.make_image(fill_color="#0f172a", back_color="#ffffff").convert("RGB")
        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(200, 200))
        lbl = ctk.CTkLabel(box, text="", image=ctk_img)
        lbl.image = ctk_img
        lbl.pack(pady=6)

        ctk.CTkButton(box, text="📋 Copy Invite Link", height=34, font=self.scaled_font(11, weight="bold"), fg_color=c["accent_primary"], hover_color=c["accent_hover"], text_color="#ffffff", command=lambda: (self.clipboard_clear(), self.clipboard_append(share_url), messagebox.showinfo("Copied", share_url))).pack(pady=(10, 14))

    def open_group_quiz_dialog(self, group_id):
        c = self.get_theme_colors()
        user = self.logged_in_user or {}
        quizzes = self.db.get_all_quizzes()
        dialog = ctk.CTkToplevel(self)
        dialog.title("Post / Create Quiz in Group Chat")
        dialog.geometry("560x520")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        scroll = ctk.CTkScrollableFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        ctk.CTkLabel(scroll, text="📝 Post or Quick-Create Quiz in Chat", font=self.scaled_font(16, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(value="existing")
        ctk.CTkRadioButton(scroll, text="Pick an existing quiz", variable=mode_var, value="existing", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=2)
        quiz_opts = [f"{q.get('joinCode', 'QZ')}: {q['title']}" for q in quizzes] or ["No quizzes"]
        quiz_menu = ctk.CTkOptionMenu(scroll, values=quiz_opts, height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], button_color=c["card_border"])
        quiz_menu.pack(fill="x", pady=(2, 12))

        ctk.CTkRadioButton(scroll, text="Quick-Create a new quiz & post to chat", variable=mode_var, value="quick", font=self.scaled_font(12, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", pady=2)
        qt_in = ctk.CTkEntry(scroll, placeholder_text="New Quiz Title (e.g. Pop Quiz: OSI Model)", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        qt_in.pack(fill="x", pady=4)
        qq_in = ctk.CTkEntry(scroll, placeholder_text="Question 1 prompt...", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        qq_in.pack(fill="x", pady=4)
        qa_in = ctk.CTkEntry(scroll, placeholder_text="Correct Option (A)", height=32, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        qa_in.pack(fill="x", pady=3)
        qb_in = ctk.CTkEntry(scroll, placeholder_text="Option B", height=32, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        qb_in.pack(fill="x", pady=3)
        gq_sched_row = ctk.CTkFrame(scroll, fg_color="transparent")
        gq_sched_row.pack(fill="x", pady=(4, 2))
        gq_lf_in = ctk.CTkEntry(gq_sched_row, placeholder_text="Go Live At (Optional YYYY-MM-DD HH:MM)", height=32, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        gq_lf_in.pack(side="left", fill="x", expand=True, padx=(0, 6))
        gq_lu_in = ctk.CTkEntry(gq_sched_row, placeholder_text="End At (Optional YYYY-MM-DD HH:MM)", height=32, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        gq_lu_in.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(scroll, text="Chat Note (Optional):", font=self.scaled_font(11, weight="bold"), text_color=c["text_secondary"]).pack(anchor="w", pady=(10, 2))
        note_in = ctk.CTkEntry(scroll, placeholder_text="e.g. Complete before 8 PM!", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        note_in.pack(fill="x", pady=(0, 14))

        def post_now():
            chosen = None
            if mode_var.get() == "existing":
                sel_code = quiz_menu.get().split(":")[0].strip().upper()
                chosen = next((q for q in quizzes if q.get("joinCode", "").upper() == sel_code), quizzes[0] if quizzes else None)
            else:
                t = qt_in.get().strip()
                qp = qq_in.get().strip()
                if not t or not qp:
                    messagebox.showwarning("Required", "Enter a Quiz Title and Question.")
                    return
                g_lf_raw = gq_lf_in.get().strip()
                g_lu_raw = gq_lu_in.get().strip()
                g_lf_dt = parse_schedule_dt(g_lf_raw) if g_lf_raw else None
                g_lu_dt = parse_schedule_dt(g_lu_raw) if g_lu_raw else None
                if g_lf_raw and not g_lf_dt:
                    messagebox.showerror("Invalid Schedule", "Go Live At must use YYYY-MM-DD HH:MM format (or leave blank).")
                    return
                if g_lu_raw and not g_lu_dt:
                    messagebox.showerror("Invalid Schedule", "End At must use YYYY-MM-DD HH:MM format (or leave blank).")
                    return
                if g_lf_dt and g_lu_dt and g_lu_dt <= g_lf_dt:
                    messagebox.showerror("Invalid Schedule", "End At time must be after Go Live At time.")
                    return
                chosen = {
                    "id": f"quiz-grp-{int(time.time())}",
                    "joinCode": f"QZ-{random.randint(1000, 9999)}",
                    "title": t,
                    "category": "Group Quiz",
                    "description": "Created inside group chat.",
                    "durationMinutes": 10,
                    "passingScore": 70,
                    "liveFrom": g_lf_dt.strftime("%Y-%m-%dT%H:%M") if g_lf_dt else "",
                    "liveUntil": g_lu_dt.strftime("%Y-%m-%dT%H:%M") if g_lu_dt else "",
                    "teacherName": user.get("full_name", self.teacher_name),
                    "tags": ["Group"],
                    "questions": [{
                        "id": "q-1",
                        "text": qp,
                        "code": None,
                        "options": [qa_in.get().strip() or "Option A", qb_in.get().strip() or "Option B", "Option C", "Option D"],
                        "correct": 0,
                        "explanation": "Created inside Group Chat."
                    }]
                }
                self.db.save_quiz(chosen)
            if not chosen:
                return
            self.db.post_group_message(
                group_id, user.get("id", "usr-fac-1"), user.get("member_code", "TCH-1001"),
                user.get("full_name", self.teacher_name), user.get("role", "faculty"),
                msg_type="quiz", content=note_in.get().strip() or "New Quiz Assigned! Click Start Quiz below.",
                quiz_id=chosen["id"], quiz_join_code=chosen.get("joinCode", "QZ-1001"), quiz_title=chosen["title"],
                meta={
                    "durationMinutes": chosen.get("durationMinutes", 10),
                    "questionCount": len(chosen.get("questions", [])),
                    "passingScore": chosen.get("passingScore", 70),
                    "liveFrom": chosen.get("liveFrom", ""),
                    "liveUntil": chosen.get("liveUntil", ""),
                }
            )
            dialog.destroy()
            self.render_groups_hub()

        ctk.CTkButton(scroll, text="Post Quiz to Chat 🚀", height=38, font=self.scaled_font(12, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=post_now).pack(fill="x")

    def open_group_poll_dialog(self, group_id):
        c = self.get_theme_colors()
        user = self.logged_in_user or {}
        dialog = ctk.CTkToplevel(self)
        dialog.title("Create In-Chat Poll")
        dialog.geometry("460x380")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=c["bg_primary"])

        box = ctk.CTkFrame(dialog, fg_color=c["bg_card"], corner_radius=12, border_width=c["border_width"], border_color=c["card_border"])
        box.pack(fill="both", expand=True, padx=20, pady=20)
        ctk.CTkLabel(box, text="📊 Create Poll", font=self.scaled_font(16, weight="bold"), text_color=c["text_primary"]).pack(anchor="w", padx=18, pady=(14, 8))
        pq_in = ctk.CTkEntry(box, placeholder_text="Poll Question (e.g. Preferred quiz slot?)", height=36, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        pq_in.pack(fill="x", padx=18, pady=4)
        p1_in = ctk.CTkEntry(box, placeholder_text="Option 1", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        p1_in.pack(fill="x", padx=18, pady=4)
        p2_in = ctk.CTkEntry(box, placeholder_text="Option 2", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        p2_in.pack(fill="x", padx=18, pady=4)
        p3_in = ctk.CTkEntry(box, placeholder_text="Option 3 (Optional)", height=34, fg_color=c["bg_card_secondary"], text_color=c["text_primary"], border_color=c["card_border"])
        p3_in.pack(fill="x", padx=18, pady=(4, 14))

        def post_poll():
            q = pq_in.get().strip()
            opts = [p1_in.get().strip(), p2_in.get().strip(), p3_in.get().strip()]
            opts = [o for o in opts if o]
            if not q or len(opts) < 2:
                messagebox.showwarning("Required", "Enter a poll question and at least 2 options.")
                return
            self.db.post_group_message(
                group_id, user.get("id", "usr-fac-1"), user.get("member_code", "TCH-1001"),
                user.get("full_name", self.teacher_name), user.get("role", "faculty"),
                msg_type="poll", content=q, meta={"options": opts, "votes": {}}
            )
            dialog.destroy()
            self.render_groups_hub()

        ctk.CTkButton(box, text="Post Poll 📊", height=38, font=self.scaled_font(12, weight="bold"), fg_color=c["btn_cyan"], hover_color=c["btn_cyan_hover"], text_color=c["btn_cyan_text"], command=post_poll).pack(fill="x", padx=18)

    # =========================================================================
    # ANTI-CHEAT LISTENER (WINDOW BLUR DETECTION)
    # =========================================================================
    def on_window_focus_loss(self, event):
        if self.current_nav_view == "exam-arena" and self.active_quiz:
            now = time.time()
            if now - self.last_focus_loss_time > 2.0:
                self.cheat_violations += 1
                self.last_focus_loss_time = now


if __name__ == "__main__":
    app = OnlineQuizDesktopApp()
    app.mainloop()
