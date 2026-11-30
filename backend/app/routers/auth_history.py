import os
import json
import uuid
import hashlib
import sqlite3
from datetime import datetime
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel

router = APIRouter(tags=["Auth & Persistent User History"])

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "webforge.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            token TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_records (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            technology TEXT NOT NULL,
            code_snippet TEXT NOT NULL,
            duration_seconds REAL NOT NULL,
            total_combinations INTEGER NOT NULL,
            passed_count INTEGER NOT NULL,
            video_base64 TEXT,
            step_logs_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


init_db()


def hash_password(password: str) -> str:
    return hashlib.sha256(f"webforge_salt_{password}".encode("utf-8")).hexdigest()


class SignupRequest(BaseModel):
    full_name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class SaveRecordRequest(BaseModel):
    technology: str
    code_snippet: str
    duration_seconds: float
    total_combinations: int
    passed_count: int
    video_base64: Optional[str] = None
    step_logs: list


def get_authenticated_user(authorization: Optional[str]) -> sqlite3.Row:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    token = authorization.replace("Bearer ", "").strip()
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE token = ?", (token,)).fetchone()
    conn.close()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired session token.")
    return user


@router.post("/auth/signup")
def signup(payload: SignupRequest):
    email = payload.email.strip().lower()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long.")

    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user_id = f"USR-{uuid.uuid4().hex[:8].upper()}"
    token = uuid.uuid4().hex
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute(
        "INSERT INTO users (id, full_name, email, password_hash, token, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, payload.full_name.strip() or "QA Engineer", email, hash_password(payload.password), token, now)
    )
    conn.commit()
    conn.close()

    return {
        "token": token,
        "user": {
            "id": user_id,
            "full_name": payload.full_name.strip() or "QA Engineer",
            "email": email
        }
    }


@router.post("/auth/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE email = ? AND password_hash = ?",
        (email, hash_password(payload.password))
    ).fetchone()

    if not user:
        conn.close()
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    new_token = uuid.uuid4().hex
    conn.execute("UPDATE users SET token = ? WHERE id = ?", (new_token, user["id"]))
    conn.commit()
    conn.close()

    return {
        "token": new_token,
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
    }


@router.get("/auth/me")
def get_current_user(authorization: Optional[str] = Header(None)):
    user = get_authenticated_user(authorization)
    return {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"]
    }


@router.post("/history/save")
def save_user_record(payload: SaveRecordRequest, authorization: Optional[str] = Header(None)):
    user = get_authenticated_user(authorization)
    record_id = f"REC-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    conn.execute(
        """
        INSERT INTO user_records
        (id, user_id, technology, code_snippet, duration_seconds, total_combinations, passed_count, video_base64, step_logs_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record_id,
            user["id"],
            payload.technology,
            payload.code_snippet,
            payload.duration_seconds,
            payload.total_combinations,
            payload.passed_count,
            payload.video_base64,
            json.dumps(payload.step_logs),
            now
        )
    )
    conn.commit()
    conn.close()

    return {"status": "saved", "record_id": record_id, "created_at": now}


@router.get("/history/my-records")
def list_user_records(authorization: Optional[str] = Header(None)):
    user = get_authenticated_user(authorization)
    conn = get_db()
    rows = conn.execute(
        "SELECT id, technology, code_snippet, duration_seconds, total_combinations, passed_count, video_base64, step_logs_json, created_at FROM user_records WHERE user_id = ? ORDER BY created_at DESC",
        (user["id"],)
    ).fetchall()
    conn.close()

    records = []
    for r in rows:
        records.append({
            "id": r["id"],
            "technology": r["technology"],
            "code_snippet": r["code_snippet"],
            "duration_seconds": r["duration_seconds"],
            "total_combinations": r["total_combinations"],
            "passed_count": r["passed_count"],
            "video_base64": r["video_base64"],
            "step_logs": json.loads(r["step_logs_json"]),
            "created_at": r["created_at"]
        })

    return {"user_id": user["id"], "records": records}