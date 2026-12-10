"""
Online Quiz System - Unified Python Backend (FastAPI + WebSockets)
Features:
- 3 Roles: Administrator, Teacher/Faculty, Student
- 🤖 AI Quiz Generator endpoint (/api/ai-generate)
- Quiz Join Code endpoint (/api/quizzes/code/{code})
- Teacher Class Reports endpoint (/api/teacher/reports)
- Mobile & Desktop static client hosting
"""

import os
import json
import random
import sqlite3
import datetime
import io
import csv
from urllib.parse import quote
from contextlib import asynccontextmanager
from typing import List, Optional, Dict, Any
import qrcode
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ai_quiz_generator import generate_quiz_with_ai
from backend.core.telemetry import RequestIDMiddleware
from backend.core.bootstrap import init_and_seed_db
from backend.api.v1.router import api_v1_router

DB_PATH = "quiz_system.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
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
    # Migrate existing database columns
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
    else:
        # Backfill missing member_code for any pre-existing users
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
    conn.close()

def _generate_member_code(cursor, role: str) -> str:
    rl = (role or "student").lower()
    prefix = "ADM" if rl == "admin" else ("TCH" if rl in ("faculty", "teacher", "examiner", "instructor") else "STU")
    for _ in range(30):
        candidate = f"{prefix}-{random.randint(1000, 9999)}"
        cursor.execute("SELECT 1 FROM users WHERE member_code = ?", (candidate,))
        if not cursor.fetchone():
            return candidate
    return f"{prefix}-{int(datetime.datetime.now().timestamp()) % 10000}"

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    init_and_seed_db()
    yield

app = FastAPI(
    title="Online Quiz System API",
    description="Enterprise Multi-Tenant Assessment Engine with Server Deadlines & Durable Autosave",
    version="2.2.0",
    lifespan=lifespan
)

app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router)

# Pydantic Schemas
class QuestionSchema(BaseModel):
    id: str
    text: str
    code: Optional[str] = None
    options: List[str]
    correct: int
    explanation: Optional[str] = ""

def parse_schedule_dt(value: Optional[str]) -> Optional[datetime.datetime]:
    """Parses optional YYYY-MM-DDTHH:MM or YYYY-MM-DD HH:MM schedule strings into naive local datetime."""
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

def validate_and_check_schedule(live_from: Optional[str], live_until: Optional[str], grace_seconds: int = 0) -> Dict[str, Any]:
    start_dt = parse_schedule_dt(live_from)
    end_dt = parse_schedule_dt(live_until)
    now = datetime.datetime.now()
    if start_dt and now < start_dt:
        return {"can_start": False, "state": "upcoming", "reason": f"Quiz is scheduled to go live at {start_dt.strftime('%Y-%m-%d %H:%M')}."}
    if end_dt and now > (end_dt + datetime.timedelta(seconds=grace_seconds)):
        return {"can_start": False, "state": "ended", "reason": f"Quiz ended at {end_dt.strftime('%Y-%m-%d %H:%M')}."}
    return {"can_start": True, "state": "live" if (start_dt or end_dt) else "always", "reason": ""}

class QuizCreateSchema(BaseModel):
    id: Optional[str] = None
    joinCode: Optional[str] = None
    teacherName: str = "Prof. Alan Turing"
    title: str
    category: str = "General"
    description: Optional[str] = ""
    durationMinutes: int = 10
    passingScore: int = 70
    tags: List[str] = []
    liveFrom: Optional[str] = ""
    liveUntil: Optional[str] = ""
    questions: List[QuestionSchema]

class SubmitAnswersSchema(BaseModel):
    studentName: str
    answers: Dict[str, int]
    cheatViolations: int = 0

class AIGenerateRequest(BaseModel):
    topic: str
    numQuestions: int = 5
    difficulty: str = "Medium"

class UserLoginSchema(BaseModel):
    username: str
    password: str

class UserRegisterSchema(BaseModel):
    username: str
    password: str
    role: str = "student"
    full_name: str
    department: Optional[str] = "Computer Science & Engineering"

class CurrentUserQuery(BaseModel):
    username: Optional[str] = None
    user_id: Optional[str] = None


# ---------------- API ENDPOINTS ----------------

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)

@app.api_route("/api/get_current_user", methods=["GET", "POST"])
def api_get_current_user(query: Optional[CurrentUserQuery] = None):
    uname = query.username if query else None
    uid = query.user_id if query else None
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if uid:
        cursor.execute("SELECT * FROM users WHERE id = ?", (uid,))
    elif uname:
        cursor.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (uname.strip(),))
    else:
        cursor.execute("SELECT * FROM users ORDER BY created_at ASC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    keys = row.keys()
    member_code = row["member_code"] if "member_code" in keys and row["member_code"] else ""
    return {
        "id": row["id"],
        "username": row["username"],
        "role": row["role"].lower(),
        "full_name": row["full_name"],
        "department": row["department"] if "department" in keys else "General",
        "member_code": member_code
    }

@app.post("/api/auth/login")
def api_auth_login(req: UserLoginSchema):
    """Authenticates username and password against users table."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE LOWER(username) = LOWER(?)", (req.username.strip(),))
    row = cursor.fetchone()
    if not row or row["password"] != req.password.strip():
        conn.close()
        raise HTTPException(status_code=401, detail="Invalid credentials. Check your username and password.")
    keys = row.keys()
    member_code = row["member_code"] if "member_code" in keys and row["member_code"] else ""
    if not member_code:
        member_code = _generate_member_code(cursor, row["role"])
        cursor.execute("UPDATE users SET member_code = ? WHERE id = ?", (member_code, row["id"]))
        conn.commit()
    conn.close()
    return {
        "id": row["id"],
        "username": row["username"],
        "role": row["role"].lower(),
        "full_name": row["full_name"],
        "department": row["department"] if "department" in keys else "General",
        "member_code": member_code
    }

@app.post("/api/auth/register")
def api_auth_register(req: UserRegisterSchema):
    """Registers a new student or faculty account."""
    username = req.username.strip()
    password = req.password.strip()
    full_name = req.full_name.strip()
    department = (req.department or "General").strip()
    role = req.role.strip().lower()

    if len(username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters.")
    if len(password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters.")
    if not full_name:
        raise HTTPException(status_code=400, detail="Full name is required.")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?)", (username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail=f"Username '{username}' already exists. Please choose a different username.")

    user_id = f"usr-{int(datetime.datetime.now().timestamp() * 1000)}"
    member_code = _generate_member_code(cursor, role)
    cursor.execute("""
        INSERT INTO users (id, username, password, role, full_name, department, member_code)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_id, username, password, role, full_name, department, member_code))
    conn.commit()
    conn.close()

    return {
        "id": user_id,
        "username": username,
        "role": role,
        "full_name": full_name,
        "department": department,
        "member_code": member_code
    }


@app.post("/api/ai-generate")
def ai_generate_quiz(req: AIGenerateRequest):
    """Generates structured multiple-choice questions for teachers based on topic & difficulty."""
    questions = generate_quiz_with_ai(
        topic=req.topic,
        num_questions=req.numQuestions,
        difficulty=req.difficulty
    )
    return {
        "topic": req.topic,
        "difficulty": req.difficulty,
        "questions": questions
    }

@app.get("/api/quizzes")
def get_all_quizzes():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quizzes ORDER BY created_at DESC")
    rows = cursor.fetchall()
    quizzes = []
    for r in rows:
        keys = r.keys()
        quizzes.append({
            "id": r["id"],
            "joinCode": r["join_code"],
            "teacherName": r["teacher_name"],
            "title": r["title"],
            "category": r["category"],
            "description": r["description"],
            "durationMinutes": r["duration_minutes"],
            "passingScore": r["passing_score"],
            "tags": json.loads(r["tags"] or "[]"),
            "liveFrom": r["live_from"] if "live_from" in keys and r["live_from"] else "",
            "liveUntil": r["live_until"] if "live_until" in keys and r["live_until"] else "",
            "questions": json.loads(r["questions_json"]),
            "createdAt": r["created_at"]
        })
    conn.close()
    return quizzes

@app.get("/api/quizzes/code/{code}")
def get_quiz_by_join_code(code: str):
    """Enables students to join an assessment via 6-char Quiz Code."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quizzes WHERE UPPER(join_code) = UPPER(?)", (code.strip(),))
    r = cursor.fetchone()
    conn.close()
    if not r:
        raise HTTPException(status_code=404, detail=f"No quiz found with code '{code}'")
    keys = r.keys()
    return {
        "id": r["id"],
        "joinCode": r["join_code"],
        "teacherName": r["teacher_name"],
        "title": r["title"],
        "category": r["category"],
        "description": r["description"],
        "durationMinutes": r["duration_minutes"],
        "passingScore": r["passing_score"],
        "tags": json.loads(r["tags"] or "[]"),
        "liveFrom": r["live_from"] if "live_from" in keys and r["live_from"] else "",
        "liveUntil": r["live_until"] if "live_until" in keys and r["live_until"] else "",
        "questions": json.loads(r["questions_json"])
    }

@app.get("/api/quizzes/code/{code}/qr")
def get_quiz_qr_code(code: str, student: Optional[str] = None, base_url: Optional[str] = None):
    """Generates a scannable PNG QR code linking directly to a quiz (and optionally a specific student)."""
    target_base = (base_url or "http://localhost:8000").rstrip("/")
    clean_code = code.strip().upper()
    target_url = f"{target_base}/?code={quote(clean_code)}"
    if student and student.strip():
        target_url += f"&student={quote(student.strip())}"

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=3,
    )
    qr.add_data(target_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")

@app.post("/api/quizzes")
def save_or_update_quiz(quiz: QuizCreateSchema):
    quiz_id = quiz.id or f"quiz-{int(datetime.datetime.now().timestamp() * 1000)}"
    join_code = quiz.joinCode or f"QZ-{random.randint(1000, 9999)}"
    live_from = (quiz.liveFrom or "").strip()
    live_until = (quiz.liveUntil or "").strip()
    start_dt = parse_schedule_dt(live_from)
    end_dt = parse_schedule_dt(live_until)
    if start_dt and end_dt and end_dt <= start_dt:
        raise HTTPException(status_code=400, detail="End time must be after Go Live time.")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO quizzes (id, join_code, teacher_name, title, category, description, duration_minutes, passing_score, tags, live_from, live_until, questions_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title = excluded.title,
            category = excluded.category,
            description = excluded.description,
            duration_minutes = excluded.duration_minutes,
            passing_score = excluded.passing_score,
            tags = excluded.tags,
            live_from = excluded.live_from,
            live_until = excluded.live_until,
            questions_json = excluded.questions_json
    """, (
        quiz_id,
        join_code,
        quiz.teacherName,
        quiz.title,
        quiz.category,
        quiz.description,
        quiz.durationMinutes,
        quiz.passingScore,
        json.dumps(quiz.tags),
        live_from,
        live_until,
        json.dumps([q.model_dump() for q in quiz.questions])
    ))
    conn.commit()
    conn.close()
    return {"status": "success", "id": quiz_id, "joinCode": join_code}

@app.post("/api/quizzes/{quiz_id}/submit")
def submit_quiz_attempt(quiz_id: str, payload: SubmitAnswersSchema):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
    quiz_row = cursor.fetchone()
    if not quiz_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Quiz not found")

    q_keys = quiz_row.keys()
    sched = validate_and_check_schedule(
        quiz_row["live_from"] if "live_from" in q_keys else "",
        quiz_row["live_until"] if "live_until" in q_keys else "",
        grace_seconds=30
    )
    if not sched["can_start"]:
        conn.close()
        raise HTTPException(status_code=403, detail=sched["reason"])

    questions = json.loads(quiz_row["questions_json"])
    total_questions = len(questions)
    attempted_questions = sum(1 for q in questions if payload.answers.get(q["id"]) is not None)
    unanswered_questions = max(0, total_questions - attempted_questions)
    correct_count = 0
    feedback = []

    for q in questions:
        user_choice = payload.answers.get(q["id"])
        is_correct = user_choice == q["correct"]
        if is_correct:
            correct_count += 1
        feedback.append({
            "id": q["id"],
            "prompt": q["text"],
            "userChoice": user_choice,
            "correctChoice": q["correct"],
            "isCorrect": is_correct,
            "explanation": q.get("explanation", "")
        })

    percentage = round((correct_count / total_questions) * 100) if total_questions > 0 else 0
    passed = 1 if percentage >= quiz_row["passing_score"] else 0
    attempt_id = f"attempt-{int(datetime.datetime.now().timestamp() * 1000)}"
    answers_serialized = json.dumps(payload.answers or {})

    cursor.execute("PRAGMA table_info(attempts)")
    attempt_cols = [c[1] for c in cursor.fetchall()]

    if "candidate_name" in attempt_cols:
        cursor.execute("""
            INSERT INTO attempts (id, quiz_id, join_code, quiz_title, teacher_name, student_name, candidate_name, score, total_questions, attempted_questions, percentage, passed, cheat_violations, answers_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            attempt_id,
            quiz_id,
            quiz_row["join_code"],
            quiz_row["title"],
            quiz_row["teacher_name"],
            payload.studentName,
            payload.studentName,
            correct_count,
            total_questions,
            attempted_questions,
            percentage,
            passed,
            payload.cheatViolations,
            answers_serialized
        ))
    else:
        cursor.execute("""
            INSERT INTO attempts (id, quiz_id, join_code, quiz_title, teacher_name, student_name, score, total_questions, attempted_questions, percentage, passed, cheat_violations, answers_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            attempt_id,
            quiz_id,
            quiz_row["join_code"],
            quiz_row["title"],
            quiz_row["teacher_name"],
            payload.studentName,
            correct_count,
            total_questions,
            attempted_questions,
            percentage,
            passed,
            payload.cheatViolations,
            answers_serialized
        ))
    conn.commit()
    conn.close()

    return {
        "attemptId": attempt_id,
        "score": correct_count,
        "totalQuestions": total_questions,
        "attemptedQuestions": attempted_questions,
        "unansweredQuestions": unanswered_questions,
        "percentage": percentage,
        "passed": bool(passed),
        "passingScore": quiz_row["passing_score"],
        "cheatViolations": payload.cheatViolations,
        "teacherName": quiz_row["teacher_name"],
        "feedback": feedback
    }

@app.get("/api/teacher/reports")
def get_teacher_class_reports(teacher: Optional[str] = None):
    """Returns student submission records for the teacher's quizzes."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if teacher:
        cursor.execute("SELECT * FROM attempts WHERE teacher_name = ? ORDER BY submitted_at DESC", (teacher,))
    else:
        cursor.execute("SELECT * FROM attempts ORDER BY submitted_at DESC")
    rows = cursor.fetchall()
    reports = []
    for r in rows:
        keys = r.keys()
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
        reports.append({
            "id": r["id"],
            "quizId": r["quiz_id"],
            "quizTitle": r["quiz_title"],
            "joinCode": r["join_code"],
            "teacherName": r["teacher_name"],
            "studentName": r["student_name"],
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
    return reports

@app.get("/api/admin/stats")
def get_admin_global_stats():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM quizzes")
    total_quizzes = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*), SUM(passed) FROM attempts")
    row = cursor.fetchone()
    total_attempts = row[0] or 0
    total_passed = row[1] or 0
    pass_rate = round((total_passed / total_attempts) * 100) if total_attempts > 0 else 0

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

@app.get("/api/admin/users")
def get_admin_all_users():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role, full_name, department, created_at FROM users ORDER BY created_at ASC")
    users_rows = cursor.fetchall()

    users_list = []
    for idx, u in enumerate(users_rows, start=1):
        uname = u["username"].strip()
        fname = u["full_name"].strip()
        cursor.execute("""
            SELECT COUNT(*), SUM(passed), AVG(percentage), MAX(percentage), SUM(cheat_violations), MAX(submitted_at)
            FROM attempts
            WHERE LOWER(student_name) = LOWER(?) OR LOWER(student_name) = LOWER(?)
        """, (fname, uname))
        stat_row = cursor.fetchone()
        attempts_count = stat_row[0] or 0
        passed_count = stat_row[1] or 0
        avg_score = round(stat_row[2]) if stat_row[2] is not None else 0
        highest_score = stat_row[3] or 0
        violations = stat_row[4] or 0
        last_attempt = stat_row[5] or None

        pass_rate = round((passed_count / attempts_count) * 100) if attempts_count > 0 else 0

        users_list.append({
            "userNo": idx,
            "id": u["id"],
            "username": u["username"],
            "fullName": u["full_name"],
            "role": u["role"].lower(),
            "department": u["department"] or "General",
            "createdAt": u["created_at"],
            "totalAttempts": attempts_count,
            "passedAttempts": passed_count,
            "failedAttempts": max(0, attempts_count - passed_count),
            "passRate": pass_rate,
            "avgScore": avg_score,
            "highestScore": highest_score,
            "totalViolations": violations,
            "latestAttempt": last_attempt
        })
    conn.close()
    return users_list

@app.get("/api/admin/users/{user_id}/report")
def get_admin_user_report(user_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role, full_name, department, created_at FROM users WHERE id = ?", (user_id,))
    user_row = cursor.fetchone()
    if not user_row:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    uname = user_row["username"].strip()
    fname = user_row["full_name"].strip()

    cursor.execute("""
        SELECT * FROM attempts
        WHERE LOWER(student_name) = LOWER(?) OR LOWER(student_name) = LOWER(?)
        ORDER BY submitted_at DESC
    """, (fname, uname))
    attempts_rows = cursor.fetchall()
    attempts_list = []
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

        attempts_list.append({
            "id": r["id"],
            "quizId": r["quiz_id"],
            "quizTitle": r["quiz_title"],
            "joinCode": r["join_code"] if "join_code" in keys else "QZ-1001",
            "teacherName": r["teacher_name"] if "teacher_name" in keys else "Prof. Alan Turing",
            "studentName": r["student_name"] if "student_name" in keys else fname,
            "score": r["score"],
            "totalQuestions": r["total_questions"],
            "percentage": pct,
            "passed": passed,
            "cheatViolations": violations,
            "submittedAt": r["submitted_at"]
        })
    conn.close()

    total_attempts = len(attempts_list)
    avg_score = round(sum(percentages) / total_attempts) if total_attempts > 0 else 0
    highest_score = max(percentages) if percentages else 0
    lowest_score = min(percentages) if percentages else 0
    pass_rate = round((total_passed / total_attempts) * 100) if total_attempts > 0 else 0

    return {
        "user": {
            "id": user_row["id"],
            "username": user_row["username"],
            "fullName": user_row["full_name"],
            "role": user_row["role"].lower(),
            "department": user_row["department"] or "General",
            "createdAt": user_row["created_at"]
        },
        "summary": {
            "totalAttempts": total_attempts,
            "passedAttempts": total_passed,
            "failedAttempts": max(0, total_attempts - total_passed),
            "passRate": pass_rate,
            "avgScore": avg_score,
            "highestScore": highest_score,
            "lowestScore": lowest_score,
            "totalViolations": total_violations
        },
        "attempts": attempts_list
    }

@app.get("/api/admin/analytics")
def get_admin_comprehensive_analytics():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # User counts
    cursor.execute("SELECT COUNT(*), SUM(CASE WHEN LOWER(role) = 'student' THEN 1 ELSE 0 END), SUM(CASE WHEN LOWER(role) = 'faculty' THEN 1 ELSE 0 END) FROM users")
    user_counts = cursor.fetchone()
    total_users = user_counts[0] or 0
    total_students = user_counts[1] or 0
    total_faculty = user_counts[2] or 0

    # Attempts counts & aggregate metrics
    cursor.execute("SELECT COUNT(*), SUM(passed), AVG(percentage), SUM(cheat_violations) FROM attempts")
    att_stats = cursor.fetchone()
    total_attempts = att_stats[0] or 0
    total_passed = att_stats[1] or 0
    overall_pass_rate = round((total_passed / total_attempts) * 100) if total_attempts > 0 else 0
    platform_avg_score = round(att_stats[2]) if att_stats[2] is not None else 0
    total_violations = att_stats[3] or 0

    # Quizzes count & breakdown
    cursor.execute("SELECT id, title, category, join_code, teacher_name, duration_minutes, passing_score FROM quizzes ORDER BY created_at DESC")
    quiz_rows = cursor.fetchall()
    quizzes_analytics = []

    for q in quiz_rows:
        qid = q["id"]
        cursor.execute("""
            SELECT COUNT(*), SUM(passed), AVG(percentage), MAX(percentage), MIN(percentage), SUM(cheat_violations)
            FROM attempts
            WHERE quiz_id = ?
        """, (qid,))
        q_stats = cursor.fetchone()
        q_attempts = q_stats[0] or 0
        q_passed = q_stats[1] or 0
        q_pass_rate = round((q_passed / q_attempts) * 100) if q_attempts > 0 else 0
        q_avg_score = round(q_stats[2]) if q_stats[2] is not None else 0
        q_highest = q_stats[3] if q_stats[3] is not None else 0
        q_lowest = q_stats[4] if q_stats[4] is not None else 0
        q_violations = q_stats[5] or 0

        # Difficulty rating calculation
        if q_attempts == 0:
            difficulty = "Balanced"
        elif q_pass_rate >= 80:
            difficulty = "Beginner (High Pass)"
        elif q_pass_rate >= 50:
            difficulty = "Balanced (Standard)"
        else:
            difficulty = "Rigorous (Challenging)"

        quizzes_analytics.append({
            "id": q["id"],
            "title": q["title"],
            "category": q["category"],
            "joinCode": q["join_code"],
            "teacherName": q["teacher_name"],
            "durationMinutes": q["duration_minutes"],
            "passingScore": q["passing_score"],
            "attemptsCount": q_attempts,
            "passRate": q_pass_rate,
            "avgScore": q_avg_score,
            "highestScore": q_highest,
            "lowestScore": q_lowest,
            "totalViolations": q_violations,
            "difficultyRating": difficulty
        })

    # Recent submissions audit
    cursor.execute("SELECT * FROM attempts ORDER BY submitted_at DESC LIMIT 50")
    sub_rows = cursor.fetchall()
    recent_submissions = []
    for r in sub_rows:
        keys = r.keys()
        total_q = r["total_questions"] or 0
        raw_att = r["attempted_questions"] if "attempted_questions" in keys else None
        attempted_q = total_q if (raw_att is None or (raw_att == 0 and (r["score"] or 0) > 0)) else int(raw_att)
        recent_submissions.append({
            "id": r["id"],
            "quizTitle": r["quiz_title"],
            "joinCode": r["join_code"] if "join_code" in keys else "QZ-1001",
            "teacherName": r["teacher_name"] if "teacher_name" in keys else "Prof. Alan Turing",
            "studentName": r["student_name"] if "student_name" in keys else "Candidate",
            "score": r["score"],
            "totalQuestions": total_q,
            "attemptedQuestions": attempted_q,
            "percentage": r["percentage"],
            "passed": bool(r["passed"]),
            "cheatViolations": r["cheat_violations"] if "cheat_violations" in keys else 0,
            "submittedAt": r["submitted_at"]
        })

    conn.close()

    return {
        "kpis": {
            "totalUsers": total_users,
            "totalStudents": total_students,
            "totalFaculty": total_faculty,
            "totalQuizzes": len(quiz_rows),
            "totalAttempts": total_attempts,
            "overallPassRate": overall_pass_rate,
            "platformAvgScore": platform_avg_score,
            "totalViolations": total_violations
        },
        "quizzesAnalytics": quizzes_analytics,
        "recentSubmissions": recent_submissions
    }

@app.get("/api/admin/export/users.csv")
def export_admin_users_csv():
    users_data = get_admin_all_users()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "User No", "User ID", "Full Name", "Username", "Role", "Department",
        "Total Attempts", "Passed Attempts", "Failed Attempts", "Pass Rate (%)",
        "Average Score (%)", "Highest Score (%)", "Total Violations", "Registered At"
    ])
    for u in users_data:
        writer.writerow([
            u["userNo"], u["id"], u["fullName"], u["username"], u["role"].upper(), u["department"],
            u["totalAttempts"], u["passedAttempts"], u["failedAttempts"], f"{u['passRate']}%",
            f"{u['avgScore']}%", f"{u['highestScore']}%", u["totalViolations"], u["createdAt"]
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=quizsphere_users_roster.csv"}
    )

@app.get("/api/admin/export/submissions.csv")
def export_admin_submissions_csv():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attempts ORDER BY submitted_at DESC")
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Attempt ID", "Candidate Name", "Quiz Title", "Join Code", "Teacher / Examiner",
        "Score", "Total Questions", "Percentage (%)", "Result", "Proctoring Violations", "Submitted At"
    ])
    for r in rows:
        keys = r.keys()
        writer.writerow([
            r["id"],
            r["student_name"] if "student_name" in keys else "Candidate",
            r["quiz_title"],
            r["join_code"] if "join_code" in keys else "QZ-1001",
            r["teacher_name"] if "teacher_name" in keys else "Prof. Alan Turing",
            r["score"],
            r["total_questions"],
            f"{r['percentage']}%",
            "PASSED" if r["passed"] else "FAILED",
            r["cheat_violations"] if "cheat_violations" in keys else 0,
            r["submitted_at"]
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=all_quiz_submissions_audit.csv"}
    )


# WebSocket Real-Time Clock & Proctoring Hub
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        self.active_connections[session_id].append(websocket)

    def disconnect(self, session_id: str, websocket: WebSocket):
        if session_id in self.active_connections:
            self.active_connections[session_id].remove(websocket)

manager = ConnectionManager()

@app.websocket("/ws/exam/{session_id}")
async def exam_websocket_endpoint(websocket: WebSocket, session_id: str):
    await manager.connect(session_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("type") == "HEARTBEAT":
                await websocket.send_json({"type": "PONG", "timestamp": datetime.datetime.now().isoformat()})
    except WebSocketDisconnect:
        manager.disconnect(session_id, websocket)

class GroupCreateSchema(BaseModel):
    name: str
    subject: Optional[str] = "General"
    description: Optional[str] = ""
    teacherId: str
    teacherCode: Optional[str] = "TCH-1001"
    teacherName: str

class GroupJoinSchema(BaseModel):
    inviteCode: str
    userId: str
    memberCode: Optional[str] = ""
    fullName: str
    role: str = "student"

class GroupLeaveSchema(BaseModel):
    userId: str

class GroupMessageSchema(BaseModel):
    senderId: str
    senderCode: Optional[str] = ""
    senderName: str
    senderRole: str = "student"
    msgType: str = "text"
    content: Optional[str] = ""
    quizId: Optional[str] = ""
    quizJoinCode: Optional[str] = ""
    quizTitle: Optional[str] = ""
    pinned: bool = False
    meta: Optional[Dict[str, Any]] = {}

class PollVoteSchema(BaseModel):
    userId: str
    optionIndex: int


@app.get("/api/groups")
def get_user_groups(user_id: Optional[str] = None, role: Optional[str] = None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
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

@app.post("/api/groups")
def create_group(payload: GroupCreateSchema):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Group name is required.")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    group_id = f"grp-{int(datetime.datetime.now().timestamp() * 1000)}"
    invite_code = f"GRP-{random.randint(1000, 9999)}"
    for _ in range(20):
        cursor.execute("SELECT 1 FROM groups WHERE invite_code = ?", (invite_code,))
        if not cursor.fetchone():
            break
        invite_code = f"GRP-{random.randint(1000, 9999)}"

    cursor.execute("""
        INSERT INTO groups (id, name, subject, description, invite_code, teacher_id, teacher_code, teacher_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (group_id, name, (payload.subject or "General").strip(), (payload.description or "").strip(), invite_code, payload.teacherId, payload.teacherCode or "TCH-1001", payload.teacherName))

    gm_id = f"gm-{int(datetime.datetime.now().timestamp() * 1000)}"
    cursor.execute("""
        INSERT OR IGNORE INTO group_members (id, group_id, user_id, member_code, full_name, role)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (gm_id, group_id, payload.teacherId, payload.teacherCode or "TCH-1001", payload.teacherName, "faculty"))

    welcome_id = f"gmsg-{int(datetime.datetime.now().timestamp() * 1000)}"
    cursor.execute("""
        INSERT INTO group_messages (id, group_id, sender_id, sender_code, sender_name, sender_role, msg_type, content, pinned)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (welcome_id, group_id, payload.teacherId, payload.teacherCode or "TCH-1001", payload.teacherName, "faculty", "announcement",
          f"Welcome to {name}! Share invite code {invite_code} with students to join.", 1))
    conn.commit()
    conn.close()
    return {"id": group_id, "name": name, "subject": payload.subject or "General", "description": payload.description or "", "inviteCode": invite_code, "teacherId": payload.teacherId, "teacherCode": payload.teacherCode or "TCH-1001", "teacherName": payload.teacherName}

@app.post("/api/groups/join")
def join_group_by_code(payload: GroupJoinSchema):
    code = payload.inviteCode.strip().upper()
    if not code:
        raise HTTPException(status_code=400, detail="Invite code is required.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM groups WHERE UPPER(invite_code) = UPPER(?)", (code,))
    grp = cursor.fetchone()
    if not grp:
        conn.close()
        raise HTTPException(status_code=404, detail=f"No group found with code '{code}'.")
    gm_id = f"gm-{int(datetime.datetime.now().timestamp() * 1000)}-{random.randint(10, 99)}"
    cursor.execute("""
        INSERT OR IGNORE INTO group_members (id, group_id, user_id, member_code, full_name, role)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (gm_id, grp["id"], payload.userId, payload.memberCode or "", payload.fullName, payload.role.lower()))
    conn.commit()
    conn.close()
    return {"joined": True, "groupId": grp["id"], "groupName": grp["name"], "inviteCode": grp["invite_code"]}

@app.post("/api/groups/{group_id}/leave")
def leave_or_remove_group_member(group_id: str, payload: GroupLeaveSchema):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM group_members WHERE group_id = ? AND user_id = ?", (group_id, payload.userId))
    conn.commit()
    conn.close()
    return {"removed": True, "groupId": group_id, "userId": payload.userId}

@app.get("/api/groups/{group_id}/messages")
def get_group_messages(group_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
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

@app.post("/api/groups/{group_id}/messages")
def post_group_message(group_id: str, payload: GroupMessageSchema):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    msg_id = f"gmsg-{int(datetime.datetime.now().timestamp() * 1000)}-{random.randint(10, 99)}"
    cursor.execute("""
        INSERT INTO group_messages (id, group_id, sender_id, sender_code, sender_name, sender_role, msg_type, content, quiz_id, quiz_join_code, quiz_title, pinned, meta_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        msg_id, group_id, payload.senderId, payload.senderCode or "", payload.senderName,
        payload.senderRole.lower(), payload.msgType, (payload.content or "").strip(),
        payload.quizId or "", payload.quizJoinCode or "", payload.quizTitle or "",
        1 if payload.pinned else 0, json.dumps(payload.meta or {})
    ))
    conn.commit()
    conn.close()
    return {"id": msg_id, "groupId": group_id, "status": "posted"}

@app.post("/api/groups/{group_id}/messages/{msg_id}/pin")
def toggle_pin_group_message(group_id: str, msg_id: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT pinned FROM group_messages WHERE id = ? AND group_id = ?", (msg_id, group_id))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Message not found")
    new_val = 0 if row["pinned"] else 1
    cursor.execute("UPDATE group_messages SET pinned = ? WHERE id = ?", (new_val, msg_id))
    conn.commit()
    conn.close()
    return {"id": msg_id, "pinned": bool(new_val)}

@app.post("/api/groups/{group_id}/messages/{msg_id}/vote")
def vote_group_poll(group_id: str, msg_id: str, payload: PollVoteSchema):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT meta_json FROM group_messages WHERE id = ? AND group_id = ?", (msg_id, group_id))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Poll message not found")
    try:
        meta = json.loads(row["meta_json"] or "{}")
    except Exception:
        meta = {}
    votes = meta.get("votes", {})
    votes[payload.userId] = payload.optionIndex
    meta["votes"] = votes
    cursor.execute("UPDATE group_messages SET meta_json = ? WHERE id = ?", (json.dumps(meta), msg_id))
    conn.commit()
    conn.close()
    return {"id": msg_id, "meta": meta}

# Mount static files for Android/mobile/web access
app.mount("/assets", StaticFiles(directory="assets"), name="assets")
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    print("Starting Online Quiz System Server on http://localhost:8000 ...")
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
