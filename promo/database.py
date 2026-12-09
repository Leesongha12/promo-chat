import os
import sqlite3
from contextlib import closing

from .config import ROOT

DB = ROOT / os.getenv("DB_PATH", "data/promo.sqlite3")


def connect():
    db = sqlite3.connect(DB, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db
# 연결마다 외래 키 검사를 활성화하고 컬럼 이름으로 값을 읽을 수 있게 한다.


def initialize():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                salt TEXT NOT NULL, password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                created_at TEXT NOT NULL, channel TEXT NOT NULL,
                question TEXT NOT NULL, answer TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS chats_user ON chats(user_id, id);
            CREATE TABLE IF NOT EXISTS works (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                title TEXT NOT NULL, synopsis TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS works_user ON works(user_id, id);
        """)
# 기존 DB를 유지하면서 필요한 테이블과 인덱스를 준비한다.


def list_works(user_id):
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, title, synopsis FROM works WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        return [dict(row) for row in rows]


def create_work(user_id, title, synopsis):
    with closing(connect()) as db, db:
        cursor = db.execute(
            "INSERT INTO works (user_id, title, synopsis) VALUES (?, ?, ?)",
            (user_id, title, synopsis),
        )
        return {"id": cursor.lastrowid, "title": title, "synopsis": synopsis}


def create_user(username, salt, password_digest):
    with closing(connect()) as db, db:
        db.execute(
            "INSERT INTO users(username, salt, password_hash) VALUES (?, ?, ?)",
            (username, salt, password_digest),
        )
# 비밀번호 해시와 salt를 새 계정에 저장한다.


def find_user(username):
    with closing(connect()) as db:
        return db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
# 로그인에서 비교할 계정 정보를 조회한다.


def create_session(digest, user_id, now, lifetime):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        db.execute(
            "INSERT INTO sessions(token_hash, user_id, expires_at) VALUES (?, ?, ?)",
            (digest, user_id, now + lifetime),
        )
# 만료 세션 정리와 새 세션 저장을 한 트랜잭션에서 처리한다.


def find_session_user(digest, now):
    with closing(connect()) as db:
        return db.execute(
            "SELECT users.id, username FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE token_hash = ? AND expires_at > ?",
            (digest, now),
        ).fetchone()
# 만료되지 않은 세션의 소유자를 찾는다.


def delete_session(digest):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (digest,))


# 로그아웃한 세션의 서버 기록을 삭제한다.

def history(user_id, limit, *, drafts_only=False):
    channel_filter = " AND channel <> 'report'" if drafts_only else ""
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, created_at, channel, question, answer FROM chats "
            f"WHERE user_id = ?{channel_filter} ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]
# 최근 기록을 조회하고 오래된 항목부터 반환한다.


def save_chat(user_id, created_at, channel, question, answer):
    with closing(connect()) as db, db:
        row = db.execute(
            "INSERT INTO chats(user_id, created_at, channel, question, answer) VALUES (?, ?, ?, ?, ?)",
            (user_id, created_at, channel, question, answer),
        )
        return row.lastrowid


# 질문·답변을 저장하고 운영 로그에 사용할 대화 ID를 반환한다.
