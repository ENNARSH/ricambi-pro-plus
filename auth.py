"""Authentication and session management for RicambiPro Plus."""

from datetime import datetime, timedelta
from http.cookies import SimpleCookie
import secrets

from db import get_connection, verify_password

SESSION_COOKIE = "rpm_session"


def authenticate_user(username: str, password: str):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
        if not row:
            return None, "Credenziali non valide."
        if not row["is_active"]:
            return None, "Utente bloccato. Contatta l'amministratore."
        if not verify_password(password, row["password_hash"]):
            return None, "Credenziali non valide."

        token = secrets.token_urlsafe(32)
        now = datetime.now()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")
        exp_str = (now + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, row["id"], now_str, exp_str),
        )
        conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now_str, row["id"]))
        conn.commit()
        return token, None
    finally:
        conn.close()


def get_session_user(headers):
    cookie_header = headers.get("Cookie", "")
    if not cookie_header:
        return None
    cookie = SimpleCookie()
    try:
        cookie.load(cookie_header)
    except Exception:
        return None
    morsel = cookie.get(SESSION_COOKIE)
    if not morsel:
        return None
    token = morsel.value
    conn = get_connection()
    try:
        row = conn.execute(
            """SELECT u.* FROM sessions s
               JOIN users u ON u.id = s.user_id
               WHERE s.token = ? AND s.expires_at > ? AND u.is_active = 1""",
            (token, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def destroy_session(headers):
    cookie_header = headers.get("Cookie", "")
    if not cookie_header:
        return
    cookie = SimpleCookie()
    try:
        cookie.load(cookie_header)
    except Exception:
        return
    morsel = cookie.get(SESSION_COOKIE)
    if not morsel:
        return
    conn = get_connection()
    try:
        conn.execute("DELETE FROM sessions WHERE token = ?", (morsel.value,))
        conn.commit()
    finally:
        conn.close()
