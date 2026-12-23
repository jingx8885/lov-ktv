"""Canonical tables. Postgres is the production dialect; SQLite is for local tests."""

from __future__ import annotations

TABLES: dict[str, tuple[str, ...]] = {
    "remote_api_keys": ("id", "user_id", "key_hash", "prefix", "created_at"),
    "remote_reports": ("id", "song_id", "reason", "created_at"),
    "songs": (
        "id",
        "title",
        "artist",
        "language",
        "status",
        "error",
        "audio_source",
        "netease_id",
        "created_at",
    ),
    "rooms": (
        "code",
        "created_at",
        "vocal_mix",
        "volume",
        "mic_gain",
        "lyric_mode",
        "lyric_size",
        "now_index",
        "paused",
        "lan_origin",
        "lan_mic_port",
        "lan_mic_sample_rate",
        "lan_seen_at",
        "key_shift",
        "stage_item",
        "stage_song",
        "stage_at",
    ),
    "room_history": ("id", "room", "song_id", "created_at"),
    "queue": ("id", "room", "song_id", "position", "created_at"),
    "users": (
        "id",
        "wechat_openid",
        "wechat_unionid",
        "device_id",
        "nickname",
        "avatar",
        "username",
        "username_key",
        "password_hash",
        "created_at",
    ),
    "sessions": ("token", "user_id", "created_at", "expires_at"),
    "login_tickets": ("id", "status", "user_id", "created_at", "expires_at"),
    "hosts": ("key", "room", "ua", "created_at", "last_seen"),
    "guest_song_counts": ("guest_key", "day", "used"),
    "point_wallets": ("owner", "balance", "created_at", "updated_at"),
    "point_ledger": ("id", "owner", "kind", "delta", "ref", "created_at"),
    "ad_sessions": (
        "token",
        "owner",
        "placement",
        "ad_id",
        "started_at",
        "completed_at",
        "clicked",
    ),
    "point_claims": ("owner", "kind", "created_at"),
    "learn_progress": ("owner", "song_id", "unit_id", "skill", "status", "score", "attempts", "updated_at"),
    "learn_mastery": ("owner", "song_id", "kind", "item_key", "text", "zh", "correct", "wrong", "streak", "mastered", "updated_at"),
    "learn_mistakes": ("owner", "song_id", "qkind", "item_key", "prompt", "stem", "answer_text", "payload", "wrong_count", "correct_streak", "last_wrong_at", "resolved_at", "stage", "reps", "lapses", "due_at"),
    "learn_cards": ("owner", "card_id", "song_id", "song_title", "item_key", "text", "zh", "romaji", "line_text", "start_ms", "end_ms", "stage", "reps", "lapses", "due_at", "last_at", "created_at", "retired_at"),
    "learn_recite_days": ("owner", "deck", "day", "done", "created_at"),
    "learn_words": ("owner", "word_id", "language", "norm", "text", "zh", "romaji", "stage", "reps", "lapses", "due_at", "last_at", "created_at", "retired_at", "skipped_at"),
    "learn_word_sources": ("owner", "word_id", "song_id", "song_title", "line_text", "start_ms", "end_ms", "created_at"),
    "learn_migrations": ("owner", "kind", "created_at"),
    "playlists": ("id", "owner", "name", "created_at", "updated_at"),
    "playlist_items": ("playlist_id", "song_id", "position", "created_at"),
}

SONG_FIELDS = frozenset(TABLES["songs"]) - {"id", "created_at"}
ROOM_FIELDS = frozenset(
    {"vocal_mix", "volume", "mic_gain", "lyric_mode", "lyric_size", "display_mode", "now_index", "paused", "key_shift"}
)

# Epoch milliseconds overflow 32-bit INTEGER on Postgres.
SQLITE_DDL = """
CREATE TABLE IF NOT EXISTS songs (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  artist TEXT NOT NULL DEFAULT '',
  language TEXT NOT NULL DEFAULT 'zh',
  status TEXT NOT NULL DEFAULT 'queued',
  error TEXT NOT NULL DEFAULT '',
  audio_source TEXT NOT NULL DEFAULT '',
  netease_id TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS rooms (
  code TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL,
  owner_user_id TEXT NOT NULL DEFAULT '',
  vocal_mix REAL NOT NULL DEFAULT 1,
  volume INTEGER NOT NULL DEFAULT 80,
  mic_gain INTEGER NOT NULL DEFAULT 80,
  lyric_mode TEXT NOT NULL DEFAULT 'all',
  lyric_size INTEGER NOT NULL DEFAULT 30,
  display_mode TEXT NOT NULL DEFAULT 'mv',
  now_index INTEGER NOT NULL DEFAULT 0,
  paused INTEGER NOT NULL DEFAULT 0,
  lan_origin TEXT NOT NULL DEFAULT '',
  lan_mic_port INTEGER NOT NULL DEFAULT 0,
  lan_mic_sample_rate INTEGER NOT NULL DEFAULT 48000,
  lan_seen_at INTEGER NOT NULL DEFAULT 0,
  key_shift INTEGER NOT NULL DEFAULT 0,
  stage_item TEXT NOT NULL DEFAULT '',
  stage_song TEXT NOT NULL DEFAULT '',
  stage_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS room_history (
  id TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  song_id TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS room_history_room ON room_history (room, created_at);
CREATE INDEX IF NOT EXISTS room_history_song ON room_history (song_id, created_at);
CREATE TABLE IF NOT EXISTS queue (
  id TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  song_id TEXT NOT NULL,
  position INTEGER NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  wechat_openid TEXT NOT NULL DEFAULT '',
  wechat_unionid TEXT NOT NULL DEFAULT '',
  device_id TEXT NOT NULL DEFAULT '',
  nickname TEXT NOT NULL DEFAULT '',
  avatar TEXT NOT NULL DEFAULT '',
  username TEXT NOT NULL DEFAULT '',
  username_key TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL DEFAULT '',
  language TEXT NOT NULL DEFAULT 'zh',
  google_sub TEXT NOT NULL DEFAULT '',
  lovbrowser_sub TEXT NOT NULL DEFAULT '',
  apple_sub TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT '',
  plan TEXT NOT NULL DEFAULT 'free',
  plan_status TEXT NOT NULL DEFAULT 'active',
  stripe_customer_id TEXT NOT NULL DEFAULT '',
  stripe_subscription_id TEXT NOT NULL DEFAULT '',
  google_play_product_id TEXT NOT NULL DEFAULT '',
  google_play_purchase_token TEXT NOT NULL DEFAULT '',
  plan_expires_at INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS login_tickets (
  id TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  user_id TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS queue_room_pos ON queue (room, position);
CREATE INDEX IF NOT EXISTS queue_song ON queue (song_id);
CREATE TABLE IF NOT EXISTS song_favorites (
  owner TEXT NOT NULL,
  song_id TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (owner, song_id)
);
CREATE INDEX IF NOT EXISTS song_favorites_song ON song_favorites (song_id);
CREATE TABLE IF NOT EXISTS playlists (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  name TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS playlists_owner ON playlists (owner);
CREATE TABLE IF NOT EXISTS playlist_items (
  playlist_id TEXT NOT NULL,
  song_id TEXT NOT NULL,
  position INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (playlist_id, song_id)
);
CREATE INDEX IF NOT EXISTS playlist_items_song ON playlist_items (song_id);
CREATE INDEX IF NOT EXISTS users_wechat ON users (wechat_openid);
CREATE INDEX IF NOT EXISTS users_device ON users (device_id);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions (user_id);
CREATE INDEX IF NOT EXISTS login_tickets_exp ON login_tickets (expires_at);
CREATE TABLE IF NOT EXISTS hosts (
  key TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  ua TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL,
  last_seen INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS hosts_room ON hosts (room);
CREATE TABLE IF NOT EXISTS guest_song_counts (
  guest_key TEXT NOT NULL,
  day TEXT NOT NULL,
  used INTEGER NOT NULL,
  PRIMARY KEY (guest_key, day)
);
CREATE TABLE IF NOT EXISTS point_wallets (
  owner TEXT PRIMARY KEY,
  balance INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS point_ledger (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  kind TEXT NOT NULL,
  delta INTEGER NOT NULL,
  ref TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS point_ledger_owner ON point_ledger (owner, created_at);
CREATE TABLE IF NOT EXISTS ad_sessions (
  token TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  placement TEXT NOT NULL,
  ad_id TEXT NOT NULL,
  started_at INTEGER NOT NULL,
  completed_at INTEGER NOT NULL DEFAULT 0,
  clicked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS point_claims (
  owner TEXT NOT NULL,
  kind TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (owner, kind)
);
CREATE TABLE IF NOT EXISTS learn_progress (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, unit_id TEXT NOT NULL, skill TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ready', score INTEGER NOT NULL DEFAULT 0,
  attempts INTEGER NOT NULL DEFAULT 0, updated_at INTEGER NOT NULL,
  PRIMARY KEY (owner, song_id, unit_id, skill)
);
CREATE TABLE IF NOT EXISTS learn_mastery (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, kind TEXT NOT NULL, item_key TEXT NOT NULL,
  text TEXT NOT NULL DEFAULT '', zh TEXT NOT NULL DEFAULT '', correct INTEGER NOT NULL DEFAULT 0,
  wrong INTEGER NOT NULL DEFAULT 0, streak INTEGER NOT NULL DEFAULT 0, mastered INTEGER NOT NULL DEFAULT 0,
  updated_at INTEGER NOT NULL, PRIMARY KEY (owner, song_id, kind, item_key)
);
CREATE TABLE IF NOT EXISTS learn_mistakes (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, qkind TEXT NOT NULL, item_key TEXT NOT NULL,
  prompt TEXT NOT NULL DEFAULT '', stem TEXT NOT NULL DEFAULT '', answer_text TEXT NOT NULL DEFAULT '',
  payload TEXT NOT NULL DEFAULT '', wrong_count INTEGER NOT NULL DEFAULT 0,
  correct_streak INTEGER NOT NULL DEFAULT 0, last_wrong_at INTEGER NOT NULL DEFAULT 0,
  resolved_at INTEGER NOT NULL DEFAULT 0,
  stage INTEGER NOT NULL DEFAULT 0, reps INTEGER NOT NULL DEFAULT 0,
  lapses INTEGER NOT NULL DEFAULT 0, due_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, song_id, qkind, item_key)
);
CREATE TABLE IF NOT EXISTS learn_submissions (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, attempt_id TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  PRIMARY KEY (owner, song_id, attempt_id)
);
CREATE TABLE IF NOT EXISTS learn_cards (
  owner TEXT NOT NULL, card_id TEXT NOT NULL, song_id TEXT NOT NULL DEFAULT '',
  song_title TEXT NOT NULL DEFAULT '', item_key TEXT NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT '', zh TEXT NOT NULL DEFAULT '', romaji TEXT NOT NULL DEFAULT '',
  line_text TEXT NOT NULL DEFAULT '', start_ms INTEGER NOT NULL DEFAULT 0,
  end_ms INTEGER NOT NULL DEFAULT 0, stage INTEGER NOT NULL DEFAULT 0,
  reps INTEGER NOT NULL DEFAULT 0, lapses INTEGER NOT NULL DEFAULT 0,
  due_at INTEGER NOT NULL DEFAULT 0, last_at INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL DEFAULT 0, retired_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, card_id)
);
CREATE INDEX IF NOT EXISTS learn_cards_due ON learn_cards (owner, retired_at, due_at);
CREATE TABLE IF NOT EXISTS learn_recite_days (
  owner TEXT NOT NULL, deck TEXT NOT NULL, day TEXT NOT NULL,
  done INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, deck, day)
);
CREATE TABLE IF NOT EXISTS learn_words (
  owner TEXT NOT NULL, word_id TEXT NOT NULL, language TEXT NOT NULL DEFAULT '',
  norm TEXT NOT NULL DEFAULT '', text TEXT NOT NULL DEFAULT '',
  zh TEXT NOT NULL DEFAULT '', romaji TEXT NOT NULL DEFAULT '',
  stage INTEGER NOT NULL DEFAULT 0, reps INTEGER NOT NULL DEFAULT 0,
  lapses INTEGER NOT NULL DEFAULT 0, due_at INTEGER NOT NULL DEFAULT 0,
  last_at INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL DEFAULT 0,
  retired_at INTEGER NOT NULL DEFAULT 0, skipped_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, word_id)
);
CREATE INDEX IF NOT EXISTS learn_words_due ON learn_words (owner, skipped_at, retired_at, due_at);
CREATE TABLE IF NOT EXISTS learn_word_sources (
  owner TEXT NOT NULL, word_id TEXT NOT NULL, song_id TEXT NOT NULL,
  song_title TEXT NOT NULL DEFAULT '', line_text TEXT NOT NULL DEFAULT '',
  start_ms INTEGER NOT NULL DEFAULT 0, end_ms INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, word_id, song_id)
);
CREATE INDEX IF NOT EXISTS learn_word_sources_song ON learn_word_sources (owner, song_id);
CREATE TABLE IF NOT EXISTS learn_migrations (
  owner TEXT NOT NULL, kind TEXT NOT NULL, created_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, kind)
);
CREATE TABLE IF NOT EXISTS remote_api_keys (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL UNIQUE,
  key_hash TEXT NOT NULL UNIQUE,
  prefix TEXT NOT NULL,
  created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS remote_reports (
    id TEXT PRIMARY KEY,
    song_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS billing_events (
  event_id TEXT PRIMARY KEY,
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS funnel_events (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  owner TEXT NOT NULL DEFAULT '',
  day TEXT NOT NULL DEFAULT '',
  meta TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS funnel_events_kind_day ON funnel_events (kind, day);
"""

POSTGRES_DDL = """
CREATE TABLE IF NOT EXISTS songs (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  artist TEXT NOT NULL DEFAULT '',
  language TEXT NOT NULL DEFAULT 'zh',
  status TEXT NOT NULL DEFAULT 'queued',
  error TEXT NOT NULL DEFAULT '',
  audio_source TEXT NOT NULL DEFAULT '',
  netease_id TEXT NOT NULL DEFAULT '',
  created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS rooms (
  code TEXT PRIMARY KEY,
  created_at BIGINT NOT NULL,
  owner_user_id TEXT NOT NULL DEFAULT '',
  vocal_mix DOUBLE PRECISION NOT NULL DEFAULT 1,
  volume INTEGER NOT NULL DEFAULT 80,
  mic_gain INTEGER NOT NULL DEFAULT 80,
  lyric_mode TEXT NOT NULL DEFAULT 'all',
  lyric_size INTEGER NOT NULL DEFAULT 30,
  display_mode TEXT NOT NULL DEFAULT 'mv',
  now_index INTEGER NOT NULL DEFAULT 0,
  paused INTEGER NOT NULL DEFAULT 0,
  lan_origin TEXT NOT NULL DEFAULT '',
  lan_mic_port INTEGER NOT NULL DEFAULT 0,
  lan_mic_sample_rate INTEGER NOT NULL DEFAULT 48000,
  lan_seen_at BIGINT NOT NULL DEFAULT 0,
  key_shift INTEGER NOT NULL DEFAULT 0,
  stage_item TEXT NOT NULL DEFAULT '',
  stage_song TEXT NOT NULL DEFAULT '',
  stage_at BIGINT NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS room_history (
  id TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  song_id TEXT NOT NULL,
  created_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS room_history_room ON room_history (room, created_at);
CREATE INDEX IF NOT EXISTS room_history_song ON room_history (song_id, created_at);
CREATE TABLE IF NOT EXISTS queue (
  id TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  song_id TEXT NOT NULL,
  position INTEGER NOT NULL,
  created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  wechat_openid TEXT NOT NULL DEFAULT '',
  wechat_unionid TEXT NOT NULL DEFAULT '',
  device_id TEXT NOT NULL DEFAULT '',
  nickname TEXT NOT NULL DEFAULT '',
  avatar TEXT NOT NULL DEFAULT '',
  username TEXT NOT NULL DEFAULT '',
  username_key TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL DEFAULT '',
  language TEXT NOT NULL DEFAULT 'zh',
  google_sub TEXT NOT NULL DEFAULT '',
  lovbrowser_sub TEXT NOT NULL DEFAULT '',
  apple_sub TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL DEFAULT '',
  plan TEXT NOT NULL DEFAULT 'free',
  plan_status TEXT NOT NULL DEFAULT 'active',
  stripe_customer_id TEXT NOT NULL DEFAULT '',
  stripe_subscription_id TEXT NOT NULL DEFAULT '',
  google_play_product_id TEXT NOT NULL DEFAULT '',
  google_play_purchase_token TEXT NOT NULL DEFAULT '',
  plan_expires_at BIGINT NOT NULL DEFAULT 0,
  created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  created_at BIGINT NOT NULL,
  expires_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS login_tickets (
  id TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  user_id TEXT NOT NULL DEFAULT '',
  created_at BIGINT NOT NULL,
  expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS queue_room_pos ON queue (room, position);
CREATE INDEX IF NOT EXISTS queue_song ON queue (song_id);
CREATE TABLE IF NOT EXISTS song_favorites (
  owner TEXT NOT NULL,
  song_id TEXT NOT NULL,
  created_at BIGINT NOT NULL,
  PRIMARY KEY (owner, song_id)
);
CREATE INDEX IF NOT EXISTS song_favorites_song ON song_favorites (song_id);
CREATE TABLE IF NOT EXISTS playlists (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  name TEXT NOT NULL,
  created_at BIGINT NOT NULL,
  updated_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS playlists_owner ON playlists (owner);
CREATE TABLE IF NOT EXISTS playlist_items (
  playlist_id TEXT NOT NULL,
  song_id TEXT NOT NULL,
  position INTEGER NOT NULL DEFAULT 0,
  created_at BIGINT NOT NULL,
  PRIMARY KEY (playlist_id, song_id)
);
CREATE INDEX IF NOT EXISTS playlist_items_song ON playlist_items (song_id);
CREATE INDEX IF NOT EXISTS users_wechat ON users (wechat_openid);
CREATE INDEX IF NOT EXISTS users_device ON users (device_id);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions (user_id);
CREATE INDEX IF NOT EXISTS login_tickets_exp ON login_tickets (expires_at);
CREATE TABLE IF NOT EXISTS hosts (
  key TEXT PRIMARY KEY,
  room TEXT NOT NULL,
  ua TEXT NOT NULL DEFAULT '',
  created_at BIGINT NOT NULL,
  last_seen BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS hosts_room ON hosts (room);
CREATE TABLE IF NOT EXISTS guest_song_counts (
  guest_key TEXT NOT NULL,
  day TEXT NOT NULL,
  used INTEGER NOT NULL,
  PRIMARY KEY (guest_key, day)
);
CREATE TABLE IF NOT EXISTS point_wallets (
  owner TEXT PRIMARY KEY,
  balance INTEGER NOT NULL DEFAULT 0,
  created_at BIGINT NOT NULL,
  updated_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS point_ledger (
  id TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  kind TEXT NOT NULL,
  delta INTEGER NOT NULL,
  ref TEXT NOT NULL DEFAULT '',
  created_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS point_ledger_owner ON point_ledger (owner, created_at);
CREATE TABLE IF NOT EXISTS ad_sessions (
  token TEXT PRIMARY KEY,
  owner TEXT NOT NULL,
  placement TEXT NOT NULL,
  ad_id TEXT NOT NULL,
  started_at BIGINT NOT NULL,
  completed_at BIGINT NOT NULL DEFAULT 0,
  clicked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS point_claims (
  owner TEXT NOT NULL,
  kind TEXT NOT NULL,
  created_at BIGINT NOT NULL,
  PRIMARY KEY (owner, kind)
);
CREATE TABLE IF NOT EXISTS learn_progress (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, unit_id TEXT NOT NULL, skill TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ready', score INTEGER NOT NULL DEFAULT 0,
  attempts INTEGER NOT NULL DEFAULT 0, updated_at BIGINT NOT NULL,
  PRIMARY KEY (owner, song_id, unit_id, skill)
);
CREATE TABLE IF NOT EXISTS learn_mastery (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, kind TEXT NOT NULL, item_key TEXT NOT NULL,
  text TEXT NOT NULL DEFAULT '', zh TEXT NOT NULL DEFAULT '', correct INTEGER NOT NULL DEFAULT 0,
  wrong INTEGER NOT NULL DEFAULT 0, streak INTEGER NOT NULL DEFAULT 0, mastered INTEGER NOT NULL DEFAULT 0,
  updated_at BIGINT NOT NULL, PRIMARY KEY (owner, song_id, kind, item_key)
);
CREATE TABLE IF NOT EXISTS learn_mistakes (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, qkind TEXT NOT NULL, item_key TEXT NOT NULL,
  prompt TEXT NOT NULL DEFAULT '', stem TEXT NOT NULL DEFAULT '', answer_text TEXT NOT NULL DEFAULT '',
  payload TEXT NOT NULL DEFAULT '', wrong_count INTEGER NOT NULL DEFAULT 0,
  correct_streak INTEGER NOT NULL DEFAULT 0, last_wrong_at BIGINT NOT NULL DEFAULT 0,
  resolved_at BIGINT NOT NULL DEFAULT 0,
  stage INTEGER NOT NULL DEFAULT 0, reps INTEGER NOT NULL DEFAULT 0,
  lapses INTEGER NOT NULL DEFAULT 0, due_at BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, song_id, qkind, item_key)
);
CREATE TABLE IF NOT EXISTS learn_submissions (
  owner TEXT NOT NULL, song_id TEXT NOT NULL, attempt_id TEXT NOT NULL,
  created_at BIGINT NOT NULL,
  PRIMARY KEY (owner, song_id, attempt_id)
);
CREATE TABLE IF NOT EXISTS learn_cards (
  owner TEXT NOT NULL, card_id TEXT NOT NULL, song_id TEXT NOT NULL DEFAULT '',
  song_title TEXT NOT NULL DEFAULT '', item_key TEXT NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT '', zh TEXT NOT NULL DEFAULT '', romaji TEXT NOT NULL DEFAULT '',
  line_text TEXT NOT NULL DEFAULT '', start_ms BIGINT NOT NULL DEFAULT 0,
  end_ms BIGINT NOT NULL DEFAULT 0, stage INTEGER NOT NULL DEFAULT 0,
  reps INTEGER NOT NULL DEFAULT 0, lapses INTEGER NOT NULL DEFAULT 0,
  due_at BIGINT NOT NULL DEFAULT 0, last_at BIGINT NOT NULL DEFAULT 0,
  created_at BIGINT NOT NULL DEFAULT 0, retired_at BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, card_id)
);
CREATE INDEX IF NOT EXISTS learn_cards_due ON learn_cards (owner, retired_at, due_at);
CREATE TABLE IF NOT EXISTS learn_recite_days (
  owner TEXT NOT NULL, deck TEXT NOT NULL, day TEXT NOT NULL,
  done INTEGER NOT NULL DEFAULT 0, created_at BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, deck, day)
);
CREATE TABLE IF NOT EXISTS learn_words (
  owner TEXT NOT NULL, word_id TEXT NOT NULL, language TEXT NOT NULL DEFAULT '',
  norm TEXT NOT NULL DEFAULT '', text TEXT NOT NULL DEFAULT '',
  zh TEXT NOT NULL DEFAULT '', romaji TEXT NOT NULL DEFAULT '',
  stage INTEGER NOT NULL DEFAULT 0, reps INTEGER NOT NULL DEFAULT 0,
  lapses INTEGER NOT NULL DEFAULT 0, due_at BIGINT NOT NULL DEFAULT 0,
  last_at BIGINT NOT NULL DEFAULT 0, created_at BIGINT NOT NULL DEFAULT 0,
  retired_at BIGINT NOT NULL DEFAULT 0, skipped_at BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, word_id)
);
CREATE INDEX IF NOT EXISTS learn_words_due ON learn_words (owner, skipped_at, retired_at, due_at);
CREATE TABLE IF NOT EXISTS learn_word_sources (
  owner TEXT NOT NULL, word_id TEXT NOT NULL, song_id TEXT NOT NULL,
  song_title TEXT NOT NULL DEFAULT '', line_text TEXT NOT NULL DEFAULT '',
  start_ms BIGINT NOT NULL DEFAULT 0, end_ms BIGINT NOT NULL DEFAULT 0,
  created_at BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, word_id, song_id)
);
CREATE INDEX IF NOT EXISTS learn_word_sources_song ON learn_word_sources (owner, song_id);
CREATE TABLE IF NOT EXISTS learn_migrations (
  owner TEXT NOT NULL, kind TEXT NOT NULL, created_at BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (owner, kind)
);
CREATE TABLE IF NOT EXISTS remote_api_keys (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL UNIQUE,
  key_hash TEXT NOT NULL UNIQUE,
  prefix TEXT NOT NULL,
  created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS remote_reports (
    id TEXT PRIMARY KEY,
    song_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS billing_events (
  event_id TEXT PRIMARY KEY,
  created_at BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS funnel_events (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  owner TEXT NOT NULL DEFAULT '',
  day TEXT NOT NULL DEFAULT '',
  meta TEXT NOT NULL DEFAULT '',
  created_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS funnel_events_kind_day ON funnel_events (kind, day);
"""

ROOM_MIGRATIONS = (
    ("owner_user_id", "TEXT NOT NULL DEFAULT ''"),
    ("mic_gain", "INTEGER NOT NULL DEFAULT 80"),
    ("lyric_mode", "TEXT NOT NULL DEFAULT 'all'"),
    ("lyric_size", "INTEGER NOT NULL DEFAULT 30"),
    ("display_mode", "TEXT NOT NULL DEFAULT 'mv'"),
    ("paused", "INTEGER NOT NULL DEFAULT 0"),
    ("lan_origin", "TEXT NOT NULL DEFAULT ''"),
    ("lan_mic_port", "INTEGER NOT NULL DEFAULT 0"),
    ("lan_mic_sample_rate", "INTEGER NOT NULL DEFAULT 48000"),
    ("lan_seen_at", "BIGINT NOT NULL DEFAULT 0"),
    ("key_shift", "INTEGER NOT NULL DEFAULT 0"),
    ("stage_item", "TEXT NOT NULL DEFAULT ''"),
    ("stage_song", "TEXT NOT NULL DEFAULT ''"),
    ("stage_at", "BIGINT NOT NULL DEFAULT 0"),
)

USER_MIGRATIONS = (
    ("username", "TEXT NOT NULL DEFAULT ''"),
    ("username_key", "TEXT NOT NULL DEFAULT ''"),
    ("password_hash", "TEXT NOT NULL DEFAULT ''"),
    ("language", "TEXT NOT NULL DEFAULT 'zh'"),
    ("google_sub", "TEXT NOT NULL DEFAULT ''"),
    ("lovbrowser_sub", "TEXT NOT NULL DEFAULT ''"),
    ("apple_sub", "TEXT NOT NULL DEFAULT ''"),
    ("email", "TEXT NOT NULL DEFAULT ''"),
    ("plan", "TEXT NOT NULL DEFAULT 'free'"),
    ("plan_status", "TEXT NOT NULL DEFAULT 'active'"),
    ("stripe_customer_id", "TEXT NOT NULL DEFAULT ''"),
    ("stripe_subscription_id", "TEXT NOT NULL DEFAULT ''"),
    ("google_play_product_id", "TEXT NOT NULL DEFAULT ''"),
    ("google_play_purchase_token", "TEXT NOT NULL DEFAULT ''"),
    ("plan_expires_at", "BIGINT NOT NULL DEFAULT 0"),
)

# The mistake notebook predates spaced repetition; the deck reads these columns
# straight off `learn_mistakes` rather than mirroring rows into `learn_cards`,
# so the in-song review path (`note_correct`) keeps writing the same row.
MISTAKE_MIGRATIONS = (
    ("stage", "INTEGER NOT NULL DEFAULT 0"),
    ("reps", "INTEGER NOT NULL DEFAULT 0"),
    ("lapses", "INTEGER NOT NULL DEFAULT 0"),
    ("due_at", "BIGINT NOT NULL DEFAULT 0"),
)
