"""User accounts: registration, sign-in sessions and password resets.

    POST /api/auth/register          create an account and sign in
    POST /api/auth/login             sign in with username or email
    POST /api/auth/logout            end this session
    GET  /api/auth/me                the signed-in user
    POST /api/auth/forgot-password   start a password reset (always answers 200)
    POST /api/auth/reset-password    finish a reset with the token from the link
    POST /api/auth/change-password   change password while signed in

Design notes
- Passwords are hashed with scrypt (standard library, memory-hard), with a per-user salt.
- A session is a random token kept in an HttpOnly, SameSite=Lax cookie, so page scripts
  cannot read it and other sites cannot send it with a cross-site POST. The database keeps
  only the token's SHA-256, so a leaked database does not leak live sessions.
- Reset tokens are single-use, expire after 30 minutes and are also stored hashed.
  No email service is wired in: the reset link is written to the server log.
- Failed sign-ins and reset requests are rate-limited in memory per client.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
import sqlite3
import threading
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

from .config import Settings

log = logging.getLogger(__name__)

COOKIE_NAME = "ll_session"
SESSION_DAYS_REMEMBER = 30
SESSION_HOURS_DEFAULT = 24
RESET_MINUTES = 30

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id             TEXT PRIMARY KEY,
    username       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash  TEXT NOT NULL,
    created_at     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash  TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions (user_id);
CREATE TABLE IF NOT EXISTS password_resets (
    token_hash  TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at  REAL NOT NULL
);
"""


# ---------------------------------------------------------------- passwords

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, dklen=32, **_SCRYPT)
    return f"scrypt${_SCRYPT['n']}${_SCRYPT['r']}${_SCRYPT['p']}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), dklen=32,
                                   n=int(n), r=int(r), p=int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate.hex(), digest)


# A real hash to check against when the user does not exist, so a wrong username
# takes as long as a wrong password and response times do not reveal which accounts exist.
_DUMMY_HASH = hash_password(secrets.token_hex(8))


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------- storage

class User(BaseModel):
    id: str
    username: str
    email: str
    created_at: str


class UserStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._tx() as cur:
            cur.execute("PRAGMA foreign_keys = ON")
            cur.executescript(SCHEMA)

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Cursor]:
        with self._lock:
            cur = self._conn.cursor()
            try:
                yield cur
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
            finally:
                cur.close()

    @staticmethod
    def _user(row: sqlite3.Row | None) -> User | None:
        return User(id=row["id"], username=row["username"], email=row["email"],
                    created_at=row["created_at"]) if row else None

    def count(self) -> int:
        with self._tx() as cur:
            return cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def create(self, username: str, email: str, password: str) -> User:
        user = User(id=uuid.uuid4().hex, username=username, email=email,
                    created_at=datetime.now(UTC).isoformat(timespec="seconds"))
        with self._tx() as cur:
            cur.execute("INSERT INTO users (id, username, email, password_hash, created_at) VALUES (?, ?, ?, ?, ?)",
                        (user.id, username, email, hash_password(password), user.created_at))
        return user

    def exists(self, username: str, email: str) -> tuple[bool, bool]:
        with self._tx() as cur:
            u = cur.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
            e = cur.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone()
        return bool(u), bool(e)

    def authenticate(self, identifier: str, password: str) -> User | None:
        with self._tx() as cur:
            row = cur.execute("SELECT * FROM users WHERE username = ? OR email = ?",
                              (identifier, identifier)).fetchone()
        if row is None:
            verify_password(password, _DUMMY_HASH)
            return None
        return self._user(row) if verify_password(password, row["password_hash"]) else None

    def check_password(self, user_id: str, password: str) -> bool:
        with self._tx() as cur:
            row = cur.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        return bool(row) and verify_password(password, row["password_hash"])

    def set_password(self, user_id: str, password: str, keep_session: str | None = None) -> None:
        """Change the password and sign out every other session and pending reset."""
        with self._tx() as cur:
            cur.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), user_id))
            cur.execute("DELETE FROM sessions WHERE user_id = ? AND token_hash != ?",
                        (user_id, _token_hash(keep_session) if keep_session else ""))
            cur.execute("DELETE FROM password_resets WHERE user_id = ?", (user_id,))

    def by_email(self, email: str) -> User | None:
        with self._tx() as cur:
            return self._user(cur.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone())

    # sessions
    def create_session(self, user_id: str, ttl_seconds: float) -> str:
        token = secrets.token_urlsafe(32)
        with self._tx() as cur:
            cur.execute("DELETE FROM sessions WHERE expires_at < ?", (time.time(),))
            cur.execute("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                        (_token_hash(token), user_id, time.time() + ttl_seconds))
        return token

    def session_user(self, token: str) -> User | None:
        with self._tx() as cur:
            row = cur.execute(
                "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = ? AND s.expires_at > ?", (_token_hash(token), time.time())).fetchone()
        return self._user(row)

    def delete_session(self, token: str) -> None:
        with self._tx() as cur:
            cur.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))

    # password resets
    def create_reset(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        with self._tx() as cur:
            cur.execute("DELETE FROM password_resets WHERE user_id = ? OR expires_at < ?", (user_id, time.time()))
            cur.execute("INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                        (_token_hash(token), user_id, time.time() + RESET_MINUTES * 60))
        return token

    def use_reset(self, token: str) -> str | None:
        """Consume a reset token; returns the user id if it was valid."""
        with self._tx() as cur:
            row = cur.execute("SELECT user_id, expires_at FROM password_resets WHERE token_hash = ?",
                              (_token_hash(token),)).fetchone()
            if row is None:
                return None
            cur.execute("DELETE FROM password_resets WHERE token_hash = ?", (_token_hash(token),))
        return row["user_id"] if row["expires_at"] > time.time() else None

    def close(self) -> None:
        self._conn.close()


# ---------------------------------------------------------------- rate limiting

class RateLimiter:
    """At most `limit` events per key in a sliding `window` of seconds (in memory, per process)."""

    def __init__(self, limit: int, window: float):
        self.limit, self.window = limit, window
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, key: str, now: float) -> deque[float]:
        q = self._events[key]
        while q and q[0] <= now - self.window:
            q.popleft()
        return q

    def blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._trim(key, time.monotonic())) >= self.limit

    def hit(self, key: str) -> None:
        with self._lock:
            now = time.monotonic()
            self._trim(key, now).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)


# ---------------------------------------------------------------- request bodies

def _check_password(v: str) -> str:
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if v.isdigit() or v.isalpha():
        raise ValueError("Password must mix letters with numbers or symbols.")
    return v


class RegisterBody(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)

    @field_validator("username")
    @classmethod
    def _username(cls, v: str) -> str:
        v = v.strip()
        if not USERNAME_RE.match(v):
            raise ValueError("Username can use letters, numbers, dots, dashes and underscores (3-32 characters).")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address.")
        return v

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return _check_password(v)


class LoginBody(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    remember: bool = False


class ForgotBody(BaseModel):
    email: str = Field(min_length=1, max_length=254)


class ResetBody(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(max_length=128)

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return _check_password(v)


class ChangePasswordBody(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(max_length=128)

    @field_validator("new_password")
    @classmethod
    def _password(cls, v: str) -> str:
        return _check_password(v)


# ---------------------------------------------------------------- routes

def build_auth(settings: Settings, users: UserStore,
               on_first_user: Callable[[User], None] | None = None) -> tuple[APIRouter, Callable[..., User]]:
    """Return the /api/auth router and a `current_user` dependency for protected routes."""
    router = APIRouter(prefix="/api/auth", tags=["auth"])
    login_limiter = RateLimiter(limit=8, window=15 * 60)
    reset_limiter = RateLimiter(limit=5, window=15 * 60)

    def client_key(request: Request) -> str:
        return request.client.host if request.client else "unknown"

    def start_session(response: Response, user: User, remember: bool) -> None:
        ttl = SESSION_DAYS_REMEMBER * 86400 if remember else SESSION_HOURS_DEFAULT * 3600
        token = users.create_session(user.id, ttl)
        response.set_cookie(COOKIE_NAME, token, max_age=int(ttl) if remember else None, httponly=True,
                            samesite="lax", secure=settings.cookie_secure, path="/")

    def current_user(request: Request) -> User:
        token = request.cookies.get(COOKIE_NAME)
        user = users.session_user(token) if token else None
        if user is None:
            raise HTTPException(401, "Please sign in to continue.")
        return user

    @router.post("/register", response_model=User, status_code=201)
    def register(body: RegisterBody, response: Response) -> User:
        taken_user, taken_email = users.exists(body.username, body.email)
        if taken_user:
            raise HTTPException(409, "That username is already taken.")
        if taken_email:
            raise HTTPException(409, "An account with that email already exists. Try signing in.")
        first = users.count() == 0
        try:
            user = users.create(body.username, body.email, body.password)
        except sqlite3.IntegrityError as exc:  # lost a race with an identical sign-up
            raise HTTPException(409, "That username or email is already registered.") from exc
        if first and on_first_user:
            on_first_user(user)
        start_session(response, user, remember=True)
        return user

    @router.post("/login", response_model=User)
    def login(body: LoginBody, request: Request, response: Response) -> User:
        key = f"{client_key(request)}|{body.identifier.strip().lower()}"
        if login_limiter.blocked(key):
            raise HTTPException(429, "Too many sign-in attempts. Please wait 15 minutes and try again.")
        user = users.authenticate(body.identifier.strip(), body.password)
        if user is None:
            login_limiter.hit(key)
            raise HTTPException(401, "Incorrect username or password.")
        login_limiter.reset(key)
        start_session(response, user, body.remember)
        return user

    @router.post("/logout", status_code=204)
    def logout(request: Request, response: Response) -> None:
        token = request.cookies.get(COOKIE_NAME)
        if token:
            users.delete_session(token)
        response.delete_cookie(COOKIE_NAME, path="/")

    @router.get("/me", response_model=User)
    def me(user: User = Depends(current_user)) -> User:
        return user

    @router.post("/forgot-password")
    def forgot_password(body: ForgotBody, request: Request) -> dict:
        key = client_key(request)
        if reset_limiter.blocked(key):
            raise HTTPException(429, "Too many reset requests. Please wait a few minutes and try again.")
        reset_limiter.hit(key)
        answer: dict = {"message": "If an account uses that email, a reset link is on its way. "
                                   "The link works for 30 minutes."}
        user = users.by_email(body.email.strip().lower())
        if user:
            url = f"{settings.app_url}/reset-password?token={users.create_reset(user.id)}"
            log.warning("Password reset link for %s (valid %d min): %s", user.username, RESET_MINUTES, url)
            if settings.auth_dev_reset_links:
                answer["dev_reset_url"] = url
        return answer

    @router.post("/reset-password", status_code=204)
    def reset_password(body: ResetBody) -> None:
        user_id = users.use_reset(body.token)
        if user_id is None:
            raise HTTPException(400, "This reset link is invalid or has expired. Please request a new one.")
        users.set_password(user_id, body.password)

    @router.post("/change-password", status_code=204)
    def change_password(body: ChangePasswordBody, request: Request, user: User = Depends(current_user)) -> None:
        if not users.check_password(user.id, body.current_password):
            raise HTTPException(400, "Your current password is incorrect.")
        users.set_password(user.id, body.new_password, keep_session=request.cookies.get(COOKIE_NAME))

    return router, current_user
