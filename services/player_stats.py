"""Local player registration and statistics.

Arturo approved 2026-12-20: a player may enter first and last
name, or play as Guest. Statistics are kept only for named
players and are never sent to a cloud database. Guest games
are not recorded.

Local database version (Arturo, 2026-12-22): players, codes
and statistics live in SQLite. On Android/desktop the SQLite
file is in the app's local data storage. In web mode the
Python process is shared by visitors, so each browser session
gets its own in-memory SQLite database; the browser's
SharedPreferences only carries that session database snapshot
between visits. Render's disk is never used for players, so
visitors cannot see each other's players.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sqlite3
from pathlib import Path

STORAGE_KEY = "memory_game_lingo_player_stats_v1"

# Player codes (Arturo, 2026-12-22): every saved person gets
# an automatic 3-digit code (101, 102, ...) shown next to
# their name, so they can be chosen by typing the code.
# Robokob's code is fixed at 888 and is never given to a
# person. A deleted player's code is never reused.
FIRST_PLAYER_CODE = 101
ROBOKOB_CODE = 888
DATABASE_FILENAME = "memory_game_lingo.db"
DATABASE_SCHEMA_VERSION = 1


def default_database_path() -> Path:
    """SQLite file inside the packaged app's local storage."""
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    if base:
        return Path(base) / DATABASE_FILENAME
    return Path.home() / ".memory_game_lingo" / DATABASE_FILENAME


def clean_name_part(value: str) -> str:
    """Trim/collapse spaces in one name field."""
    return re.sub(r"\s+", " ", str(value or "")).strip()


def player_key(first_name: str, last_name: str) -> str:
    return f"{clean_name_part(first_name).casefold()}|{clean_name_part(last_name).casefold()}"


def empty_player(first_name: str, last_name: str) -> dict:
    return {
        "first_name": clean_name_part(first_name),
        "last_name": clean_name_part(last_name),
        "code": 0,
        "games": 0,
        "wins": 0,
        "attempts": 0,
        "hits": 0,
        "recent_pairs": [],
        "best_time_seconds": None,
        "seen_words": [],
        "learned_words": [],
        "missed_words": {},
    }


def _unique(values) -> list:
    out = []
    for value in values or []:
        if value and value not in out:
            out.append(value)
    return out


def normalize_player(raw: dict, first_name: str = "", last_name: str = "") -> dict:
    player = empty_player(
        raw.get("first_name", first_name) if isinstance(raw, dict) else first_name,
        raw.get("last_name", last_name) if isinstance(raw, dict) else last_name,
    )
    if not isinstance(raw, dict):
        return player
    try:
        code = int(raw.get("code", 0))
    except (TypeError, ValueError):
        code = 0
    # 888 belongs to Robokob; a person never keeps it.
    player["code"] = code if code >= FIRST_PLAYER_CODE and code != ROBOKOB_CODE else 0
    for field in ("games", "wins", "attempts", "hits"):
        try:
            player[field] = max(0, int(raw.get(field, 0)))
        except (TypeError, ValueError):
            player[field] = 0
    player["recent_pairs"] = [
        max(0, min(10, int(v))) for v in raw.get("recent_pairs", [])
        if isinstance(v, (int, float))
    ][-20:]
    best = raw.get("best_time_seconds")
    player["best_time_seconds"] = float(best) if isinstance(best, (int, float)) and best > 0 else None
    player["seen_words"] = _unique(raw.get("seen_words", []))
    player["learned_words"] = _unique(raw.get("learned_words", []))
    missed = raw.get("missed_words", {})
    if isinstance(missed, dict):
        player["missed_words"] = {
            str(label): max(0, int(count))
            for label, count in missed.items()
            if label and isinstance(count, (int, float)) and count > 0
        }
    return player


def apply_game(player: dict, summary: dict) -> dict:
    """Return updated stats for one completed named-player game."""
    updated = normalize_player(player, player.get("first_name", ""), player.get("last_name", ""))
    updated["games"] += 1
    own_score = summary.get("own_score", summary.get("human_score", 0))
    opponent_score = summary.get(
        "opponent_score", summary.get("robokob_score", 0))
    if int(own_score) > int(opponent_score):
        updated["wins"] += 1
    updated["attempts"] += max(0, int(summary.get("attempts", 0)))
    updated["hits"] += max(0, int(summary.get("hits", 0)))
    updated["recent_pairs"] = (
        updated["recent_pairs"] + [max(0, min(10, int(own_score)))]
    )[-20:]
    duration = summary.get("duration_seconds")
    if isinstance(duration, (int, float)) and duration > 0:
        if updated["best_time_seconds"] is None or duration < updated["best_time_seconds"]:
            updated["best_time_seconds"] = float(duration)
    updated["seen_words"] = _unique(updated["seen_words"] + list(summary.get("seen_words", [])))
    updated["learned_words"] = _unique(
        updated["learned_words"] + list(summary.get("learned_words", [])))
    for label, count in (summary.get("missed_words") or {}).items():
        if label:
            updated["missed_words"][str(label)] = (
                updated["missed_words"].get(str(label), 0) + max(0, int(count)))
    return updated


def dashboard_values(player: dict) -> dict:
    """Derived values shown by the dashboard (percentages 0-100)."""
    p = normalize_player(player, player.get("first_name", ""), player.get("last_name", ""))
    accuracy = round(100 * p["hits"] / p["attempts"]) if p["attempts"] else 0
    seen = set(p["seen_words"])
    learned = len(seen.intersection(p["learned_words"])) if seen else len(p["learned_words"])
    learned_pct = round(100 * learned / len(seen)) if seen else 0
    words = sorted(p["missed_words"].items(), key=lambda item: (-item[1], item[0].casefold()))
    return {
        "code": p.get("code", 0),
        "accuracy": accuracy,
        "wins": p["wins"],
        "games": p["games"],
        "learned_percent": learned_pct,
        "recent_pairs": p["recent_pairs"][-7:],
        "best_time_seconds": p["best_time_seconds"],
        "words_to_practice": words[:5],
    }


class PlayerStatsService:
    """SQLite-backed local players/statistics service.

    ``storage`` is the legacy/browser SharedPreferences bridge.
    ``db_path`` is a filesystem path on Android/desktop, or
    ``":memory:"`` for one web session. The default is memory
    so tests and web sessions stay isolated; app.py passes the
    persistent local path for packaged apps.
    """

    def __init__(self, storage=None, db_path=None):
        self.storage = storage
        self.database_path = str(db_path) if db_path is not None else ":memory:"
        self.db_is_persistent = self.database_path != ":memory:"
        self._db: sqlite3.Connection | None = None
        self.players: dict[str, dict] = {}
        self.next_code = FIRST_PLAYER_CODE
        self.loaded = False
        self._lock = asyncio.Lock()

    # ---------- SQLite local database ----------

    def _connect(self) -> sqlite3.Connection:
        if self._db is not None:
            return self._db
        try:
            if self.db_is_persistent:
                Path(self.database_path).expanduser().parent.mkdir(
                    parents=True, exist_ok=True)
            conn = sqlite3.connect(
                self.database_path, check_same_thread=False)
        except (OSError, sqlite3.Error):
            # Statistics must never break the game. If the local
            # file cannot be opened, this session still gets a
            # real SQLite database in memory.
            self.database_path = ":memory:"
            self.db_is_persistent = False
            conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS players (
                code INTEGER PRIMARY KEY
                    CHECK (code >= 101 AND code <> 888),
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                name_key TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS player_statistics (
                player_code INTEGER PRIMARY KEY
                    REFERENCES players(code) ON DELETE CASCADE,
                games INTEGER NOT NULL DEFAULT 0,
                wins INTEGER NOT NULL DEFAULT 0,
                attempts INTEGER NOT NULL DEFAULT 0,
                hits INTEGER NOT NULL DEFAULT 0,
                best_time_seconds REAL
            );
            CREATE TABLE IF NOT EXISTS game_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_code INTEGER NOT NULL
                    REFERENCES players(code) ON DELETE CASCADE,
                own_score INTEGER NOT NULL,
                opponent_score INTEGER NOT NULL,
                attempts INTEGER NOT NULL,
                hits INTEGER NOT NULL,
                duration_seconds REAL,
                played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS player_words (
                player_code INTEGER NOT NULL
                    REFERENCES players(code) ON DELETE CASCADE,
                word TEXT NOT NULL,
                seen INTEGER NOT NULL DEFAULT 0,
                learned INTEGER NOT NULL DEFAULT 0,
                missed_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (player_code, word)
            );
            CREATE TABLE IF NOT EXISTS player_recent_pairs (
                player_code INTEGER NOT NULL
                    REFERENCES players(code) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                pairs INTEGER NOT NULL,
                PRIMARY KEY (player_code, position)
            );
        """)
        conn.execute(
            "INSERT OR IGNORE INTO metadata(key, value) VALUES (?, ?)",
            ("schema_version", str(DATABASE_SCHEMA_VERSION)))
        conn.commit()
        self._db = conn
        return conn

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    def _read_database(self) -> tuple[dict[str, dict], int, bool]:
        conn = self._connect()
        metadata = {
            row["key"]: row["value"]
            for row in conn.execute("SELECT key, value FROM metadata")
        }
        try:
            next_code = int(metadata.get("next_code", FIRST_PLAYER_CODE))
        except (TypeError, ValueError):
            next_code = FIRST_PLAYER_CODE
        players: dict[str, dict] = {}
        rows = conn.execute("""
            SELECT p.code, p.first_name, p.last_name, p.name_key,
                   s.games, s.wins, s.attempts, s.hits,
                   s.best_time_seconds
            FROM players p
            LEFT JOIN player_statistics s ON s.player_code = p.code
            ORDER BY p.code
        """).fetchall()
        for row in rows:
            player = empty_player(row["first_name"], row["last_name"])
            player.update({
                "code": int(row["code"]),
                "games": int(row["games"] or 0),
                "wins": int(row["wins"] or 0),
                "attempts": int(row["attempts"] or 0),
                "hits": int(row["hits"] or 0),
                "best_time_seconds": row["best_time_seconds"],
            })
            for word in conn.execute(
                    "SELECT word, seen, learned, missed_count "
                    "FROM player_words WHERE player_code = ?",
                    (player["code"],)):
                if word["seen"]:
                    player["seen_words"].append(word["word"])
                if word["learned"]:
                    player["learned_words"].append(word["word"])
                if word["missed_count"]:
                    player["missed_words"][word["word"]] = int(
                        word["missed_count"])
            player["recent_pairs"] = [
                int(item["pairs"]) for item in conn.execute(
                    "SELECT pairs FROM player_recent_pairs "
                    "WHERE player_code = ? ORDER BY position",
                    (player["code"],))
            ]
            players[row["name_key"]] = normalize_player(player)
        return players, max(FIRST_PLAYER_CODE, next_code), \
            metadata.get("legacy_migrated") == "1"

    def _sync_database_locked(self) -> None:
        """Write the current players/statistics into SQLite."""
        conn = self._connect()
        current_codes = {
            int(player["code"]) for player in self.players.values()
            if player.get("code")
        }
        with conn:
            existing_codes = {
                int(row[0]) for row in conn.execute(
                    "SELECT code FROM players")
            }
            for code in existing_codes - current_codes:
                conn.execute("DELETE FROM players WHERE code = ?", (code,))
            for key, raw_player in self.players.items():
                player = normalize_player(raw_player)
                if not player["first_name"] or not player["last_name"]:
                    continue
                if not player["code"]:
                    continue
                conn.execute("""
                    INSERT INTO players(code, first_name, last_name, name_key)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(code) DO UPDATE SET
                        first_name = excluded.first_name,
                        last_name = excluded.last_name,
                        name_key = excluded.name_key
                """, (player["code"], player["first_name"],
                      player["last_name"], key))
                conn.execute("""
                    INSERT INTO player_statistics(
                        player_code, games, wins, attempts, hits,
                        best_time_seconds)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(player_code) DO UPDATE SET
                        games = excluded.games,
                        wins = excluded.wins,
                        attempts = excluded.attempts,
                        hits = excluded.hits,
                        best_time_seconds = excluded.best_time_seconds
                """, (player["code"], player["games"], player["wins"],
                      player["attempts"], player["hits"],
                      player["best_time_seconds"]))
                conn.execute(
                    "DELETE FROM player_words WHERE player_code = ?",
                    (player["code"],))
                words = (
                    set(player["seen_words"])
                    | set(player["learned_words"])
                    | set(player["missed_words"]))
                conn.executemany("""
                    INSERT INTO player_words(
                        player_code, word, seen, learned, missed_count)
                    VALUES (?, ?, ?, ?, ?)
                """, [
                    (player["code"], word,
                     int(word in player["seen_words"]),
                     int(word in player["learned_words"]),
                     int(player["missed_words"].get(word, 0)))
                    for word in sorted(words)
                ])
                conn.execute(
                    "DELETE FROM player_recent_pairs WHERE player_code = ?",
                    (player["code"],))
                conn.executemany("""
                    INSERT INTO player_recent_pairs(
                        player_code, position, pairs)
                    VALUES (?, ?, ?)
                """, [
                    (player["code"], position, pairs)
                    for position, pairs in enumerate(player["recent_pairs"])
                ])
            conn.execute("""
                INSERT INTO metadata(key, value) VALUES ('next_code', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """, (str(self.next_code),))
            conn.execute("""
                INSERT INTO metadata(key, value)
                VALUES ('legacy_migrated', '1')
                ON CONFLICT(key) DO UPDATE SET value = '1'
            """)

    def attach(self, page) -> None:
        """Attach SharedPreferences to the current Flet view.

        Flet services belong to the current view, and routing
        replaces views, so app.py calls this after every render.
        """
        if self.storage is None:
            return
        services = getattr(page, "services", None)
        if services is not None and self.storage not in services:
            services.append(self.storage)

    async def load(self) -> None:
        if self.loaded:
            return
        async with self._lock:
            if self.loaded:
                return
            raw = None
            if self.storage is not None:
                try:
                    raw = await self.storage.get(STORAGE_KEY)
                except Exception:
                    raw = None
            try:
                data = json.loads(raw) if isinstance(raw, str) and raw else raw
            except (TypeError, ValueError):
                data = {}
            legacy_players = data.get("players", {}) \
                if isinstance(data, dict) else {}
            legacy_players = {
                player_key(
                    normalize_player(value).get("first_name", ""),
                    normalize_player(value).get("last_name", "")):
                normalize_player(value)
                for value in legacy_players.values()
                if isinstance(value, dict)
                and normalize_player(value).get("first_name")
                and normalize_player(value).get("last_name")
            } if isinstance(legacy_players, dict) else {}
            try:
                legacy_next = int(data.get("next_code", FIRST_PLAYER_CODE)) \
                    if isinstance(data, dict) else FIRST_PLAYER_CODE
            except (TypeError, ValueError):
                legacy_next = FIRST_PLAYER_CODE

            db_players, db_next, migrated = self._read_database()
            if db_players or migrated:
                # SQLite is authoritative after migration. A stale
                # legacy snapshot must not resurrect deleted players.
                self.players = db_players
                self.next_code = max(FIRST_PLAYER_CODE, db_next)
                changed = self._assign_missing_codes()
                if changed:
                    self._sync_database_locked()
                if self.db_is_persistent and raw:
                    await self._clear_legacy_locked()
                elif not self.db_is_persistent and changed:
                    await self._export_snapshot_locked()
            else:
                # First launch of the DB version: migrate every
                # player/statistic from the old local snapshot.
                self.players = legacy_players
                self.next_code = max(FIRST_PLAYER_CODE, legacy_next)
                self._assign_missing_codes()
                self._sync_database_locked()
                if self.db_is_persistent:
                    if raw:
                        await self._clear_legacy_locked()
                elif self.players or self.next_code > FIRST_PLAYER_CODE or raw:
                    await self._export_snapshot_locked()
            self.loaded = True

    async def _export_snapshot_locked(self) -> None:
        """Carry a web-session SQLite snapshot in this browser."""
        if self.storage is None:
            return
        try:
            await self.storage.set(
                STORAGE_KEY, json.dumps(
                    {"players": self.players, "next_code": self.next_code},
                    ensure_ascii=False))
        except Exception:
            pass

    async def _clear_legacy_locked(self) -> None:
        if self.storage is None:
            return
        try:
            await self.storage.set(STORAGE_KEY, json.dumps(
                {"players": {}, "next_code": self.next_code,
                 "migrated_to_sqlite": True}, ensure_ascii=False))
        except Exception:
            pass

    def _code_in_use(self, code: int) -> bool:
        return any(p.get("code") == code for p in self.players.values())

    def _allocate_code(self) -> int:
        code = max(FIRST_PLAYER_CODE, self.next_code)
        while code == ROBOKOB_CODE or self._code_in_use(code):
            code += 1
        self.next_code = code + 1
        if self.next_code == ROBOKOB_CODE:
            self.next_code += 1
        return code

    def _assign_missing_codes(self) -> bool:
        """Give codes to players saved before codes existed.

        Alphabetical order, statistics untouched. Duplicate or
        888 codes are replaced. Returns True if anything changed.
        """
        changed = False
        seen = set()
        missing = []
        for player in self.players.values():
            code = player.get("code", 0)
            if code and code not in seen:
                seen.add(code)
            else:
                if code:
                    player["code"] = 0
                    changed = True
                missing.append(player)
        if seen:
            floor = max(seen) + 1
            if floor == ROBOKOB_CODE:
                floor += 1
            if self.next_code < floor:
                self.next_code = floor
                changed = True
        missing.sort(key=lambda p: (
            p.get("first_name", "").casefold(),
            p.get("last_name", "").casefold()))
        for player in missing:
            if player.get("first_name") and player.get("last_name"):
                player["code"] = self._allocate_code()
                changed = True
        return changed

    async def _save_locked(self) -> None:
        """Persist CRUD/statistics in SQLite.

        Packaged apps keep the SQLite file locally and clear the
        old snapshot. Web sessions export only their own snapshot
        back to that browser; no shared server database is used.
        """
        try:
            self._sync_database_locked()
        except sqlite3.Error:
            # Statistics must never break the game.
            return
        if self.db_is_persistent:
            await self._clear_legacy_locked()
        else:
            await self._export_snapshot_locked()

    async def register(self, first_name: str, last_name: str) -> dict:
        first = clean_name_part(first_name)
        last = clean_name_part(last_name)
        if not first or not last:
            raise ValueError("First and last name are required")
        await self.load()
        async with self._lock:
            key = player_key(first, last)
            player = self.players.get(key) or empty_player(first, last)
            # Keep the newest spelling/capitalization the player typed.
            player["first_name"] = first
            player["last_name"] = last
            if not player.get("code"):
                player["code"] = self._allocate_code()
            self.players[key] = normalize_player(player, first, last)
            await self._save_locked()
            return dict(self.players[key])

    def cached_players(self) -> list[dict]:
        """Saved named players already loaded, sorted for choosing."""
        players = [dict(player) for player in self.players.values()
                   if player.get("first_name") and player.get("last_name")]
        return sorted(
            players,
            key=lambda p: (
                p["first_name"].casefold(), p["last_name"].casefold()))

    async def saved_players(self) -> list[dict]:
        await self.load()
        async with self._lock:
            self.players, db_next, _ = self._read_database()
            self.next_code = max(self.next_code, db_next)
            return self.cached_players()

    async def get_player(self, first_name: str, last_name: str) -> dict:
        await self.load()
        async with self._lock:
            self.players, db_next, _ = self._read_database()
            self.next_code = max(self.next_code, db_next)
            key = player_key(first_name, last_name)
            return dict(self.players.get(key)
                        or empty_player(first_name, last_name))

    async def player_by_code(self, code) -> dict | None:
        """Saved person with this 3-digit code, or None.

        888 is Robokob, not a person, so it returns None here;
        the interface treats 888 as choosing Robokob.
        """
        try:
            code = int(str(code).strip())
        except (TypeError, ValueError):
            return None
        if code == ROBOKOB_CODE:
            return None
        await self.load()
        async with self._lock:
            row = self._connect().execute(
                "SELECT name_key FROM players WHERE code = ?",
                (code,)).fetchone()
            if row is None:
                return None
            self.players, db_next, _ = self._read_database()
            self.next_code = max(self.next_code, db_next)
            player = self.players.get(row["name_key"])
            return dict(player) if player else None

    def cached_player_by_code(self, code) -> dict | None:
        try:
            code = int(str(code).strip())
        except (TypeError, ValueError):
            return None
        if code == ROBOKOB_CODE:
            return None
        for player in self.players.values():
            if player.get("code") == code:
                return dict(player)
        return None

    async def rename_player(self, first_name: str, last_name: str,
                            new_first_name: str, new_last_name: str) -> dict:
        """Edit a player's name, keeping code and statistics."""
        first = clean_name_part(new_first_name)
        last = clean_name_part(new_last_name)
        if not first or not last:
            raise ValueError("First and last name are required")
        await self.load()
        async with self._lock:
            old_key = player_key(first_name, last_name)
            player = self.players.get(old_key)
            if player is None:
                raise ValueError("Player not found")
            new_key = player_key(first, last)
            if new_key != old_key and new_key in self.players:
                raise ValueError("That name already exists")
            player = normalize_player(player, first, last)
            player["first_name"] = first
            player["last_name"] = last
            if not player.get("code"):
                player["code"] = self._allocate_code()
            if new_key != old_key:
                del self.players[old_key]
            self.players[new_key] = player
            await self._save_locked()
            return dict(player)

    async def delete_player(self, first_name: str, last_name: str) -> bool:
        """Delete a player and their statistics.

        Their code is retired: next_code never goes back, so
        the code is not given to anyone else.
        """
        await self.load()
        async with self._lock:
            key = player_key(first_name, last_name)
            if key not in self.players:
                return False
            del self.players[key]
            await self._save_locked()
            return True

    async def record_game(self, summary: dict) -> bool:
        """Record a completed game; Guest/no-name games are ignored."""
        if summary.get("is_guest"):
            return False
        first = clean_name_part(summary.get("first_name", ""))
        last = clean_name_part(summary.get("last_name", ""))
        if not first or not last:
            return False
        await self.load()
        async with self._lock:
            key = player_key(first, last)
            current = self.players.get(key) or empty_player(first, last)
            if not current.get("code"):
                current["code"] = self._allocate_code()
            updated = apply_game(current, summary)
            self.players[key] = updated
            await self._save_locked()
            try:
                conn = self._connect()
                with conn:
                    conn.execute("""
                        INSERT INTO game_results(
                            player_code, own_score, opponent_score,
                            attempts, hits, duration_seconds)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        updated["code"],
                        max(0, int(summary.get(
                            "own_score", summary.get("human_score", 0)))),
                        max(0, int(summary.get(
                            "opponent_score",
                            summary.get("robokob_score", 0)))),
                        max(0, int(summary.get("attempts", 0))),
                        max(0, int(summary.get("hits", 0))),
                        summary.get("duration_seconds")
                        if isinstance(summary.get("duration_seconds"),
                                      (int, float)) else None,
                    ))
            except (sqlite3.Error, TypeError, ValueError):
                pass
            return True

    async def record_games(self, summaries) -> int:
        """Record one summary or several (2-player mode).

        Each named player is saved under their own name; Guest
        summaries are ignored by record_game.
        """
        if isinstance(summaries, dict):
            summaries = [summaries]
        recorded = 0
        for summary in summaries or []:
            if await self.record_game(summary):
                recorded += 1
        return recorded
