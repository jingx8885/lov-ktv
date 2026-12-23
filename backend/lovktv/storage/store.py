from __future__ import annotations

import hashlib
import json
import shutil
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from lovktv.core.config import DB_PATH, MEDIA_DIR, QR_TTL_MS, SESSION_DAYS
from lovktv.core.db import connect as db_connect
from lovktv.core.db import execute, init_schema
from lovktv.core.schema import SONG_FIELDS
from lovktv.identity.passwords import (
    hash_password,
    normalize_username,
    username_key,
    verify_password,
)
from lovktv.identity.song_admin import is_song_admin
from lovktv.locale.i18n import parse_lang
from lovktv.storage.media import (
    media_flags as _media_flags,
)
from lovktv.storage.media import (
    media_rev as _media_rev,
)
from lovktv.storage.media import (
    with_media_flags as _with_media_flags,
)

READY = "ready"
BUSY = {"fetching", "separating", "aligning", "annotating", "composing"}
LYRIC_MODES = ("ja", "zh", "roma", "all")
DISPLAY_MODES = ("lyrics", "mv")
LYRIC_SIZE_MIN = 10
LYRIC_SIZE_MAX = 250
LYRIC_SIZE_STEP = 10
DEFAULT_LYRIC_SIZE = 30


def normalize_lyric_mode(value: Any) -> str:
    mode = str(value or "").strip().lower()
    return mode if mode in LYRIC_MODES else "all"


def normalize_lyric_size(value: Any) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return DEFAULT_LYRIC_SIZE
    stepped = int(number / LYRIC_SIZE_STEP + 0.5) * LYRIC_SIZE_STEP
    return max(LYRIC_SIZE_MIN, min(LYRIC_SIZE_MAX, stepped))


def normalize_display_mode(value: Any) -> str:
    mode = str(value or "").strip().lower()
    return mode if mode in DISPLAY_MODES else "mv"


_LOCK = threading.Lock()


def connect():
    return db_connect(DB_PATH)


def init_db() -> None:
    with connect() as conn:
        init_schema(conn)


def now_ms() -> int:
    return int(time.time() * 1000)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def _row(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def create_song(
    title: str, artist: str = "", language: str = "zh", netease_id: str = ""
) -> dict[str, Any]:
    song_id = new_id()
    with _LOCK, connect() as conn:
        execute(
            conn,
            "INSERT INTO songs (id, title, artist, language, status, netease_id, created_at) VALUES (?,?,?,?,?,?,?)",
            (song_id, title, artist, language, "queued", netease_id, now_ms()),
        )
    (MEDIA_DIR / song_id).mkdir(parents=True, exist_ok=True)
    return get_song(song_id)


def update_song(song_id: str, **fields: Any) -> None:
    allowed = {key: value for key, value in fields.items() if key in SONG_FIELDS}
    if not allowed:
        return
    assignments = ", ".join(f"{key}=?" for key in allowed)
    with _LOCK, connect() as conn:
        execute(
            conn,
            f"UPDATE songs SET {assignments} WHERE id=?",
            (*allowed.values(), song_id),
        )


def get_song(song_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = execute(conn, "SELECT * FROM songs WHERE id=?", (song_id,)).fetchone()
    return _row(row)


def find_song_by_source(source_id: str) -> dict[str, Any] | None:
    """Find the newest library copy for a provider/source id."""
    source_id = str(source_id or "").strip()
    if not source_id:
        return None
    with connect() as conn:
        row = execute(
            conn,
            "SELECT * FROM songs WHERE netease_id=? ORDER BY created_at DESC, id DESC LIMIT 1",
            (source_id,),
        ).fetchone()
    return _row(row)


def media_rev(song_id: str) -> str:
    return _media_rev(song_id, MEDIA_DIR)


def media_flags(song_id: str) -> dict[str, Any]:
    return _media_flags(song_id, MEDIA_DIR)


def with_media_flags(song: dict[str, Any] | None) -> dict[str, Any] | None:
    return _with_media_flags(song, MEDIA_DIR)


def list_songs() -> list[dict[str, Any]]:
    with connect() as conn:
        rows = execute(
            conn, "SELECT * FROM songs ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def _count_value(row: Any) -> int:
    if row is None:
        return 0
    if isinstance(row, dict):
        return int(next(iter(row.values())))
    return int(row[0])


def _clamp_room_indexes(conn: Any) -> None:
    rooms = execute(conn, "SELECT code, now_index FROM rooms").fetchall()
    for room in rooms:
        count = _count_value(
            execute(
                conn, "SELECT COUNT(*) FROM queue WHERE room=?", (room["code"],)
            ).fetchone()
        )
        if count <= 0:
            execute(conn, "UPDATE rooms SET now_index=0 WHERE code=?", (room["code"],))
        elif int(room["now_index"]) < 0:
            execute(conn, "UPDATE rooms SET now_index=0 WHERE code=?", (room["code"],))
        elif int(room["now_index"]) >= count:
            execute(
                conn,
                "UPDATE rooms SET now_index=? WHERE code=?",
                (count - 1, room["code"]),
            )


def delete_song(song_id: str) -> bool:
    song = get_song(song_id)
    if not song:
        return False
    with _LOCK, connect() as conn:
        execute(conn, "DELETE FROM queue WHERE song_id=?", (song_id,))
        execute(conn, "DELETE FROM song_favorites WHERE song_id=?", (song_id,))
        execute(conn, "DELETE FROM playlist_items WHERE song_id=?", (song_id,))
        execute(conn, "DELETE FROM room_history WHERE song_id=?", (song_id,))
        execute(conn, "DELETE FROM songs WHERE id=?", (song_id,))
        _clamp_room_indexes(conn)
    folder = MEDIA_DIR / song_id
    if folder.exists():
        shutil.rmtree(folder, ignore_errors=True)
    return True


def retry_query(song: dict[str, Any]) -> str:
    title = str(song.get("title") or "").strip()
    artist = str(song.get("artist") or "").strip()
    if " · " in title:
        title = title.split(" · ", 1)[0].strip()
    return " ".join(part for part in (title, artist) if part)


def host_keys(machine: str = "", ua: str = "", ip: str = "") -> list[str]:
    keys: list[str] = []
    mid = "".join(ch for ch in str(machine or "") if ch.isalnum() or ch in "-_")[:64]
    if len(mid) >= 8:
        keys.append("m:" + mid)
    ua_n = " ".join(str(ua or "").split())[:240]
    ip_n = str(ip or "").split("%")[0].strip()
    if ua_n or ip_n:
        digest = hashlib.sha256(f"{ua_n}|{ip_n}".encode()).hexdigest()[:32]
        keys.append("u:" + digest)
    return keys


def write_json(path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _user_row(row: Any) -> dict[str, Any] | None:
    if not row:
        return None
    data = dict(row)
    user_id = str(data["id"])
    username = str(data.get("username") or "")
    wechat = bool(data.get("wechat_openid"))
    google = bool(data.get("google_sub"))
    lovbrowser = bool(data.get("lovbrowser_sub"))
    return {
        "id": user_id,
        "sid": user_id[:6].upper(),
        "nickname": data.get("nickname") or username or f"ID {user_id[:6].upper()}",
        "avatar": data.get("avatar") or "",
        "wechat": wechat,
        "google": google,
        "lovbrowser": lovbrowser,
        "email": data.get("email") or "",
        "plan": data.get("plan") or "free",
        "plan_status": data.get("plan_status") or "active",
        "plan_expires_at": int(data.get("plan_expires_at") or 0),
        "username": username,
        "language": normalize_user_language(data.get("language")),
        "account": bool(username or wechat or google or lovbrowser),
        "admin": is_song_admin({"username": username, "email": data.get("email") or ""}),
        "created_at": int(data.get("created_at") or 0),
    }


def normalize_user_language(value: Any) -> str:
    """Return one of the UI locale codes persisted for an account."""
    return parse_lang(str(value or "")) or "zh"


def get_user(user_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = execute(conn, "SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return _user_row(row)


def list_users(query: str = "", limit: int = 80) -> list[dict[str, Any]]:
    needle = str(query or "").strip()
    limit = max(1, min(int(limit or 80), 200))
    with connect() as conn:
        rows = execute(
            conn, "SELECT * FROM users ORDER BY created_at DESC, id DESC"
        ).fetchall()
    out: list[dict[str, Any]] = []
    key = needle.casefold()
    for row in rows:
        user = _user_row(row)
        if not user:
            continue
        if key:
            blob = " ".join(
                [
                    user.get("id") or "",
                    user.get("sid") or "",
                    user.get("username") or "",
                    user.get("nickname") or "",
                ]
            ).casefold()
            if key not in blob and f"u:{user['id']}".casefold() != key:
                continue
        out.append(user)
        if len(out) >= limit:
            break
    return out


def upsert_wechat_user(
    openid: str,
    unionid: str = "",
    nickname: str = "",
    avatar: str = "",
    language: str | None = None,
) -> dict[str, Any]:
    openid = (openid or "").strip()
    if not openid:
        raise ValueError("微信未返回账号")
    now = now_ms()
    with _LOCK, connect() as conn:
        row = execute(
            conn, "SELECT * FROM users WHERE wechat_openid=?", (openid,)
        ).fetchone()
        if row:
            user_id = row["id"]
            execute(
                conn,
                "UPDATE users SET wechat_unionid=?, nickname=?, avatar=?, language=? WHERE id=?",
                (
                    unionid or row["wechat_unionid"],
                    nickname or row["nickname"],
                    avatar or row["avatar"],
                    normalize_user_language(language) if language else normalize_user_language(row["language"]),
                    user_id,
                ),
            )
        else:
            user_id = new_id()
            execute(
                conn,
                "INSERT INTO users (id, wechat_openid, wechat_unionid, nickname, avatar, language, created_at) VALUES (?,?,?,?,?,?,?)",
                (
                    user_id,
                    openid,
                    unionid,
                    nickname or f"ID {user_id[:6].upper()}",
                    avatar,
                    normalize_user_language(language),
                    now,
                ),
            )
    user = get_user(user_id)
    if not user:
        raise RuntimeError("创建用户失败")
    return user


def upsert_device_user(
    device_id: str, nickname: str = "", language: str | None = None
) -> dict[str, Any]:
    device_id = (device_id or "").strip()[:64]
    if len(device_id) < 8:
        raise ValueError("无效的设备")
    now = now_ms()
    with _LOCK, connect() as conn:
        row = execute(
            conn, "SELECT * FROM users WHERE device_id=?", (device_id,)
        ).fetchone()
        if row:
            user_id = row["id"]
            if nickname and nickname != row["nickname"]:
                execute(
                    conn, "UPDATE users SET nickname=? WHERE id=?", (nickname, user_id)
                )
            if language:
                execute(
                    conn,
                    "UPDATE users SET language=? WHERE id=?",
                    (normalize_user_language(language), user_id),
                )
        else:
            user_id = new_id()
            execute(
                conn,
                "INSERT INTO users (id, device_id, nickname, language, created_at) VALUES (?,?,?,?,?)",
                (user_id, device_id, nickname or f"ID {user_id[:6].upper()}", normalize_user_language(language), now),
            )
    user = get_user(user_id)
    if not user:
        raise RuntimeError("创建用户失败")
    return user


def create_session(user_id: str, days: int | None = None) -> str:
    days = SESSION_DAYS if days is None else days
    token = uuid.uuid4().hex + uuid.uuid4().hex
    now = now_ms()
    with _LOCK, connect() as conn:
        execute(
            conn,
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?,?,?,?)",
            (token, user_id, now, now + days * 86400_000),
        )
    return token


def user_from_session(token: str) -> dict[str, Any] | None:
    if not token:
        return None
    now = now_ms()
    with connect() as conn:
        row = execute(
            conn,
            "SELECT users.* FROM sessions JOIN users ON users.id=sessions.user_id WHERE sessions.token=? AND sessions.expires_at>?",
            (token, now),
        ).fetchone()
    return _user_row(row)


def refresh_session(token: str, days: int | None = None) -> int:
    """Slide a live session's expiry forward.

    Returns the new expiry when it actually moved, else 0. Only writes once the
    session is past its half-life, so an app that polls /api/auth/me on every
    boot does not turn every boot into a DB write — and the caller can re-stamp
    the cookie exactly when the stored row changed, keeping the two in step.
    """
    if not token:
        return 0
    days = SESSION_DAYS if days is None else days
    window = days * 86400_000
    now = now_ms()
    with _LOCK, connect() as conn:
        row = execute(
            conn, "SELECT expires_at FROM sessions WHERE token=?", (token,)
        ).fetchone()
        if not row:
            return 0
        expires_at = int(row["expires_at"])
        if expires_at <= now or expires_at - now > window // 2:
            return 0
        expires_at = now + window
        execute(
            conn,
            "UPDATE sessions SET expires_at=? WHERE token=?",
            (expires_at, token),
        )
    return expires_at


def delete_session(token: str) -> None:
    if not token:
        return
    with _LOCK, connect() as conn:
        execute(conn, "DELETE FROM sessions WHERE token=?", (token,))


def get_user_by_username(name: str) -> dict[str, Any] | None:
    try:
        key = username_key(name)
    except ValueError:
        return None
    with connect() as conn:
        row = execute(
            conn, "SELECT * FROM users WHERE username_key=?", (key,)
        ).fetchone()
    return dict(row) if row else None


def register_password_user(
    name: str,
    password: str,
    attach_user_id: str = "",
    language: str | None = None,
) -> dict[str, Any]:
    username = normalize_username(name)
    key = username_key(username)
    hashed = hash_password(password)
    now = now_ms()
    user_language = normalize_user_language(language)
    with _LOCK, connect() as conn:
        taken = execute(
            conn, "SELECT id FROM users WHERE username_key=?", (key,)
        ).fetchone()
        if taken:
            raise ValueError("这个用户名已经被用了")
        attached = None
        if attach_user_id:
            row = execute(
                conn, "SELECT * FROM users WHERE id=?", (attach_user_id,)
            ).fetchone()
            attached = dict(row) if row else None
        if attached and not str(attached.get("username") or ""):
            execute(
                conn,
                "UPDATE users SET username=?, username_key=?, password_hash=?, nickname=?, language=? WHERE id=?",
                (
                    username,
                    key,
                    hashed,
                    username,
                    user_language,
                    attach_user_id,
                ),
            )
            user_id = attach_user_id
        else:
            user_id = new_id()
            execute(
                conn,
                "INSERT INTO users (id, username, username_key, password_hash, nickname, language, created_at) VALUES (?,?,?,?,?,?,?)",
                (user_id, username, key, hashed, username, user_language, now),
            )
    user = get_user(user_id)
    if not user:
        raise RuntimeError("创建用户失败")
    return user


def update_password_user(
    user_id: str, nickname: str = "", password: str = ""
) -> dict[str, Any]:
    user = get_user(user_id)
    if not user:
        raise ValueError("管理找不到这个账号")
    nick = str(nickname or "").strip()[:32]
    hashed = hash_password(password) if str(password or "") else ""
    with _LOCK, connect() as conn:
        if nick:
            execute(conn, "UPDATE users SET nickname=? WHERE id=?", (nick, user_id))
        if hashed:
            execute(
                conn, "UPDATE users SET password_hash=? WHERE id=?", (hashed, user_id)
            )
    updated = get_user(user_id)
    if not updated:
        raise RuntimeError("创建用户失败")
    return updated


def login_password_user(name: str, password: str) -> dict[str, Any]:
    row = get_user_by_username(name)
    if not row or not verify_password(password, str(row.get("password_hash") or "")):
        raise ValueError("用户名或密码不对")
    user = get_user(str(row["id"]))
    if not user:
        raise ValueError("用户名或密码不对")
    return user


def guest_song_used(key: str, day: str) -> int:
    if not key or not day:
        return 0
    with connect() as conn:
        row = execute(
            conn,
            "SELECT used FROM guest_song_counts WHERE guest_key=? AND day=?",
            (key, day),
        ).fetchone()
    if not row:
        return 0
    data = dict(row)
    return int(data.get("used") or 0)


def increment_guest_song(key: str, day: str) -> int:
    if not key or not day:
        return 0
    with _LOCK, connect() as conn:
        row = execute(
            conn,
            "SELECT used FROM guest_song_counts WHERE guest_key=? AND day=?",
            (key, day),
        ).fetchone()
        used = int(dict(row).get("used") or 0) if row else 0
        nxt = used + 1
        if row:
            execute(
                conn,
                "UPDATE guest_song_counts SET used=? WHERE guest_key=? AND day=?",
                (nxt, key, day),
            )
        else:
            execute(
                conn,
                "INSERT INTO guest_song_counts (guest_key, day, used) VALUES (?,?,?)",
                (key, day, nxt),
            )
    return nxt


def consume_song_quota(key: str, period: str, limit: int) -> bool:
    """Atomically consume one monthly/daily unit, enforcing the limit in SQL."""
    if not key or not period or limit <= 0:
        return False
    with _LOCK, connect() as conn:
        result = execute(
            conn,
            """INSERT INTO guest_song_counts (guest_key, day, used) VALUES (?,?,1)
               ON CONFLICT(guest_key, day) DO UPDATE SET used=guest_song_counts.used+1
               WHERE guest_song_counts.used < ?""",
            (key, period, int(limit)),
        )
    return bool(result.rowcount)


def create_login_ticket(ttl_ms: int | None = None) -> dict[str, Any]:
    ttl_ms = QR_TTL_MS if ttl_ms is None else ttl_ms
    ticket = uuid.uuid4().hex[:10]
    now = now_ms()
    with _LOCK, connect() as conn:
        execute(
            conn,
            "INSERT INTO login_tickets (id, status, created_at, expires_at) VALUES (?,?,?,?)",
            (ticket, "pending", now, now + ttl_ms),
        )
    return {"ticket": ticket, "expires_at": now + ttl_ms}


def get_login_ticket(ticket: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = execute(
            conn, "SELECT * FROM login_tickets WHERE id=?", (ticket,)
        ).fetchone()
    if not row:
        return None
    data = dict(row)
    if data["status"] == "pending" and int(data["expires_at"]) <= now_ms():
        with _LOCK, connect() as conn:
            execute(
                conn,
                "UPDATE login_tickets SET status='expired' WHERE id=? AND status='pending'",
                (ticket,),
            )
        data["status"] = "expired"
    return data


def confirm_login_ticket(ticket: str, user_id: str) -> dict[str, Any]:
    row = get_login_ticket(ticket)
    if not row or row["status"] != "pending":
        raise ValueError("二维码已过期，请刷新")
    with _LOCK, connect() as conn:
        execute(
            conn,
            "UPDATE login_tickets SET status='confirmed', user_id=? WHERE id=? AND status='pending'",
            (user_id, ticket),
        )
    return get_login_ticket(ticket) or row


def consume_confirmed_ticket(ticket: str) -> dict[str, Any] | None:
    row = get_login_ticket(ticket)
    if not row or row["status"] != "confirmed" or not row.get("user_id"):
        return None
    user = get_user(str(row["user_id"]))
    if not user:
        return None
    with _LOCK, connect() as conn:
        cur = execute(
            conn,
            "UPDATE login_tickets SET status='used' WHERE id=? AND status='confirmed'",
            (ticket,),
        )
        if cur.rowcount != 1:
            return None
    return user


def upsert_songs(rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    keys = (
        "id",
        "title",
        "artist",
        "language",
        "status",
        "error",
        "audio_source",
        "netease_id",
        "created_at",
    )
    init_db()
    with _LOCK, connect() as conn:
        for row in rows:
            values = [row.get(key, "") for key in keys]
            execute(
                conn,
                """
                INSERT INTO songs (id, title, artist, language, status, error, audio_source, netease_id, created_at)
                VALUES (?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                  title=excluded.title,
                  artist=excluded.artist,
                  language=excluded.language,
                  status=excluded.status,
                  error=excluded.error,
                  audio_source=excluded.audio_source,
                  netease_id=excluded.netease_id
                """,
                values,
            )
    return len(rows)


def upsert_google_user(
    sub: str, email: str, name: str = "", avatar: str = ""
) -> dict[str, Any]:
    sub, email = str(sub).strip(), str(email).strip().lower()
    if not sub or not email:
        raise ValueError("Google 账号资料不完整")
    with _LOCK, connect() as conn:
        row = execute(
            conn,
            "SELECT * FROM users WHERE google_sub=? OR email=? LIMIT 1",
            (sub, email),
        ).fetchone()
        now = now_ms()
        if row:
            uid = row["id"]
            execute(
                conn,
                "UPDATE users SET google_sub=?, email=?, nickname=?, avatar=? WHERE id=?",
                (sub, email, name or row["nickname"], avatar or row["avatar"], uid),
            )
        else:
            uid = new_id()
            execute(
                conn,
                "INSERT INTO users (id,google_sub,email,nickname,avatar,created_at) VALUES (?,?,?,?,?,?)",
                (uid, sub, email, name or email.split("@")[0], avatar, now),
            )
    return get_user(uid) or {}


def upsert_apple_user(
    sub: str, email: str = "", name: str = "", avatar: str = ""
) -> dict[str, Any]:
    """Link an Apple `sub` to a local user. Mirrors upsert_google_user's
    subject-first matching; a verified email may claim a row only when it
    is not already bound to another Apple identity."""
    sub, email = str(sub).strip(), str(email).strip().lower()
    if not sub:
        raise ValueError("Apple 账号缺少 subject")
    with _LOCK, connect() as conn:
        row = execute(
            conn, "SELECT * FROM users WHERE apple_sub=? LIMIT 1", (sub,)
        ).fetchone()
        if not row and email:
            row = execute(
                conn,
                "SELECT * FROM users WHERE email=? AND email<>'' LIMIT 1",
                (email,),
            ).fetchone()
            if row and str(row["apple_sub"] or ""):
                raise ValueError("邮箱已绑定其他 Apple 账号")
        now = now_ms()
        if row:
            uid = row["id"]
            execute(
                conn,
                "UPDATE users SET apple_sub=?, email=?, nickname=?, avatar=? WHERE id=?",
                (sub, email or row["email"], name or row["nickname"], avatar or row["avatar"], uid),
            )
        else:
            uid = new_id()
            execute(
                conn,
                "INSERT INTO users (id,apple_sub,email,nickname,avatar,created_at) VALUES (?,?,?,?,?,?)",
                (uid, sub, email, name or (email.split("@")[0] if email else "Apple 用户"), avatar, now),
            )
    return get_user(uid) or {}


def user_exists_by_apple(sub: str, email: str = "") -> bool:
    sub, email = str(sub).strip(), str(email).strip().lower()
    if not sub:
        return False
    with connect() as conn:
        return bool(
            execute(
                conn,
                "SELECT 1 FROM users WHERE apple_sub=? OR (email<>'' AND email=?) LIMIT 1",
                (sub, email),
            ).fetchone()
        )


def upsert_lovbrowser_user(
    sub: str, email: str = "", name: str = "", avatar: str = ""
) -> dict[str, Any]:
    """Link an OIDC subject to a local user without importing LovBrowser tables."""
    sub = str(sub or "").strip()
    email = str(email or "").strip().lower()
    if not sub:
        raise ValueError("LovBrowser 账号缺少 subject")
    with _LOCK, connect() as conn:
        # Subject is the identity key.  Only an unlinked local row may be
        # claimed by a verified email; never let an email refresh rebind a
        # subject to another OIDC identity.
        row = execute(
            conn,
            "SELECT * FROM users WHERE lovbrowser_sub=? LIMIT 1",
            (sub,),
        ).fetchone()
        if not row and email:
            row = execute(
                conn, "SELECT * FROM users WHERE email=? AND email<>'' LIMIT 1", (email,)
            ).fetchone()
            if row and str(row["lovbrowser_sub"] or ""):
                raise ValueError("邮箱已绑定其他 LovBrowser 账号")
        now = now_ms()
        if row:
            uid = row["id"]
            if email:
                conflict = execute(
                    conn,
                    "SELECT id, lovbrowser_sub FROM users WHERE email=? AND id<>? LIMIT 1",
                    (email, uid),
                ).fetchone()
                if conflict:
                    raise ValueError("邮箱已绑定其他账号")
            execute(
                conn,
                "UPDATE users SET lovbrowser_sub=?, email=?, nickname=?, avatar=? WHERE id=?",
                (sub, email or row["email"], name or row["nickname"], avatar or row["avatar"], uid),
            )
        else:
            uid = new_id()
            execute(
                conn,
                "INSERT INTO users (id,lovbrowser_sub,email,nickname,avatar,created_at) VALUES (?,?,?,?,?,?)",
                (uid, sub, email, name or (email.split("@")[0] if email else f"ID {uid[:6].upper()}"), avatar, now),
            )
    return get_user(uid) or {}


def update_billing_user(user_id: str, **fields: Any) -> dict[str, Any] | None:
    allowed = {
        k: v
        for k, v in fields.items()
        if k
        in {
            "plan",
            "plan_status",
            "stripe_customer_id",
            "stripe_subscription_id",
            "google_play_product_id",
            "google_play_purchase_token",
            "plan_expires_at",
        }
    }
    if allowed:
        with _LOCK, connect() as conn:
            execute(
                conn,
                f"UPDATE users SET {', '.join(k + '=?' for k in allowed)} WHERE id=?",
                (*allowed.values(), user_id),
            )
    return get_user(user_id)


def claim_billing_event(event_id: str) -> bool:
    """Atomically claim a Stripe event so webhook retries are harmless."""
    if not event_id:
        return False
    with _LOCK, connect() as conn:
        try:
            execute(
                conn,
                "INSERT INTO billing_events (event_id, created_at) VALUES (?,?)",
                (event_id, now_ms()),
            )
            return True
        except Exception:
            return False

_FUNNEL_TZ = timezone(timedelta(hours=8))


def track_funnel_event(kind: str, owner: str = "", meta: str = "") -> None:
    """Insert one funnel event. Caller decides privacy-safe payloads."""
    now = now_ms()
    day = datetime.fromtimestamp(now / 1000, tz=_FUNNEL_TZ).strftime("%Y-%m-%d")
    with _LOCK, connect() as conn:
        execute(
            conn,
            "INSERT INTO funnel_events (id, kind, owner, day, meta, created_at) VALUES (?,?,?,?,?,?)",
            (new_id(), str(kind)[:32], str(owner or "")[:80], day, str(meta or "")[:800], now),
        )


def funnel_summary(days: int = 30) -> dict:
    """Counts by kind plus per-day breakdown for the admin dashboard."""
    days = max(1, min(int(days), 365))
    start = datetime.fromtimestamp(now_ms() / 1000, tz=_FUNNEL_TZ) - timedelta(days=days - 1)
    since = start.strftime("%Y-%m-%d")
    with connect() as conn:
        rows = execute(
            conn,
            "SELECT kind, COUNT(*) AS n FROM funnel_events WHERE day >= ? GROUP BY kind",
            (since,),
        ).fetchall()
        daily_rows = execute(
            conn,
            "SELECT day, kind, COUNT(*) AS n FROM funnel_events WHERE day >= ? GROUP BY day, kind ORDER BY day",
            (since,),
        ).fetchall()
    by_kind = {str(row["kind"]): int(row["n"]) for row in rows}
    daily: dict = {}
    for row in daily_rows:
        daily.setdefault(str(row["day"]), {})[str(row["kind"])] = int(row["n"])
    return {"since": since, "days": days, "by_kind": by_kind, "daily": daily}


def user_exists_by_google(sub: str, email: str) -> bool:
    with connect() as conn:
        row = execute(
            conn,
            "SELECT id FROM users WHERE google_sub=? OR email=? LIMIT 1",
            (str(sub or ""), str(email or "").strip().lower()),
        ).fetchone()
    return bool(row)


def user_exists_by_lovbrowser(sub: str, email: str) -> bool:
    with connect() as conn:
        row = execute(
            conn,
            "SELECT id FROM users WHERE lovbrowser_sub=? OR email=? LIMIT 1",
            (str(sub or ""), str(email or "").strip().lower()),
        ).fetchone()
    return bool(row)
