import sqlite3
import os
from typing import Optional
DB_PATH = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'users_db')
def get_connection():
    return sqlite3.connect(DB_PATH)
def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            language TEXT DEFAULT 'uk',
            city TEXT,
            time_format TEXT DEFAULT '24h',
            currency TEXT DEFAULT 'USD'
            )
        """)
    conn.commit()
    conn.execute("""
              CREATE TABLE IF NOT EXISTS reminders (
                  id          INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id     INTEGER NOT NULL,
                  remind_at   TEXT NOT NULL,
                  text        TEXT NOT NULL,
                  sent        INTEGER DEFAULT 0,
                  FOREIGN KEY (user_id) REFERENCES users(user_id)
              )
          """)
    conn.commit()
def get_user(user_id:int) -> Optional[dict]:
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None
def create_user(user_id: int, username:str) -> dict:
    with get_connection() as conn:
        conn.execute("INSERT OR IGNORE INTO  users (user_id, username) VALUES (?,?)",
        (user_id, username))
    conn.commit()
    return get_user(user_id)
def update_setting(user_id:int, key:str, value:str) -> bool:
    allowed ={"language", "city", "time_format", "currency"}
    if key not in allowed:
        return False
    with get_connection() as conn:
        conn.execute(f"UPDATE users SET {key}=? Where user_id=?", (value, user_id))
        conn.commit()
    return True
def get_or_create_user(user_id:int, username:str) -> dict:
    user = get_user(user_id)
    if not user:
        user = create_user(user_id, username)
    return user



# --- Reminder CRUD ---

def add_reminder(user_id: int, remind_at: str, text: str) -> int:
    """Повертає id створеного нагадування."""
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO reminders (user_id, remind_at, text) VALUES (?, ?, ?)",
            (user_id, remind_at, text)
        )
        conn.commit()
        return cursor.lastrowid

def get_pending_reminders() -> list[dict]:
    """Всі нагадування які ще не надіслані."""
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM reminders WHERE sent = 0 ORDER BY remind_at"
        ).fetchall()
        return [dict(r) for r in rows]

def get_user_reminders(user_id: int) -> list[dict]:
    """Нагадування конкретного користувача (не надіслані)."""
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM reminders WHERE user_id = ? AND sent = 0 ORDER BY remind_at",
            (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]

def mark_sent(reminder_id: int):
    with get_connection() as conn:
        conn.execute(
            "UPDATE reminders SET sent = 1 WHERE id = ?",
            (reminder_id,)
        )
        conn.commit()

def delete_reminder(reminder_id: int, user_id: int) -> bool:
    """Видаляє нагадування тільки якщо воно належить цьому user_id."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM reminders WHERE id = ? AND user_id = ?",
            (reminder_id, user_id)
        )
        conn.commit()
