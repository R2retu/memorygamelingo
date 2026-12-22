"""Local player registration and statistics.

Arturo approved 2026-12-20: a player may enter first and last
name, or play as Guest. Statistics are kept only for named
players, only on this device/browser (Flet SharedPreferences),
and are never sent to a server. Guest games are not recorded.
"""
from __future__ import annotations

import asyncio
import json
import re

STORAGE_KEY = "memory_game_lingo_player_stats_v1"

# Player codes (Arturo, 2026-12-22): every saved person gets
# an automatic 3-digit code (101, 102, ...) shown next to
# their name, so they can be chosen by typing the code.
# Robokob's code is fixed at 888 and is never given to a
# person. A deleted player's code is never reused.
FIRST_PLAYER_CODE = 101
ROBOKOB_CODE = 888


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
    """Async local storage wrapper; injectable storage for tests."""

    def __init__(self, storage=None):
        self.storage = storage
        self.players: dict[str, dict] = {}
        self.next_code = FIRST_PLAYER_CODE
        self.loaded = False
        self._lock = asyncio.Lock()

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
            players = data.get("players", {}) if isinstance(data, dict) else {}
            self.players = {
                str(key): normalize_player(value)
                for key, value in players.items()
                if isinstance(value, dict)
            } if isinstance(players, dict) else {}
            try:
                stored_next = int(data.get("next_code", FIRST_PLAYER_CODE)) \
                    if isinstance(data, dict) else FIRST_PLAYER_CODE
            except (TypeError, ValueError):
                stored_next = FIRST_PLAYER_CODE
            self.next_code = max(FIRST_PLAYER_CODE, stored_next)
            if self._assign_missing_codes():
                await self._save_locked()
            self.loaded = True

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
        if self.storage is None:
            return
        try:
            await self.storage.set(
                STORAGE_KEY, json.dumps(
                    {"players": self.players, "next_code": self.next_code},
                    ensure_ascii=False))
        except Exception:
            # Statistics must never break the game.
            pass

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
        return self.cached_players()

    async def get_player(self, first_name: str, last_name: str) -> dict:
        await self.load()
        key = player_key(first_name, last_name)
        return dict(self.players.get(key) or empty_player(first_name, last_name))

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
        for player in self.players.values():
            if player.get("code") == code:
                return dict(player)
        return None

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
            self.players[key] = apply_game(current, summary)
            await self._save_locked()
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
