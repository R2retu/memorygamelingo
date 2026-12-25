from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from models.card import Card
from models.deck import Deck


@dataclass
class GameState:
    # routing/game meta
    route: str = "/"
    difficulty: str = "1"  # 1=random, 2=memory partial, 3=memory full
    language: str = "en"  # language being learned: "en" | "fr" | "es"
    topic: str = "animals"  # "animals" | "fruits" | "vehicles"

    # gameplay
    deck: Optional[Deck] = None
    locked: bool = False
    turn: str = "human"  # "human" | "robokob"
    human_score: int = 0
    robokob_score: int = 0
    flipped_ids: List[int] = field(default_factory=list)
    # Item keys dealt in the current/last game, so results can
    # offer "Same cards" (replay the same 10 pairs) vs "New mix".
    last_item_keys: List[str] = field(default_factory=list)
    # Optional pronunciation practice: label of the pair the human
    # just made ("" = the "Say it" button is pale red / disabled)
    # and the friendly feedback line under it. Never blocks play.
    practice_label: str = ""
    practice_message: str = ""
    # Countries & Capitals spoken notice (Arturo, 2026-12-25):
    # True while the short "countries on top, capitals below"
    # screen is up before the board; tapping OK clears it.
    countries_notice_pending: bool = False

    # Player entry (Arturo, 2026-12-20): named players get local
    # statistics/dashboard; Guest plays without saving anything.
    player_first_name: str = ""
    player_last_name: str = ""
    is_guest: bool = True
    entered: bool = False
    # Arturo, 2026-12-21: saved names + optional local 2-player
    # mode. Player 1 is the entered player above; Player 2 is
    # chosen from saved names, a new name, or Guest. The legacy
    # human/robokob score fields are Player 1 / opponent scores.
    game_mode: str = "robokob"  # "robokob" | "two_players"
    player2_first_name: str = ""
    player2_last_name: str = ""
    player2_is_guest: bool = True
    game_started_at: float = 0.0
    human_attempts: int = 0
    human_hits: int = 0
    current_missed_words: dict = field(default_factory=dict)
    current_seen_words: List[str] = field(default_factory=list)
    current_learned_words: List[str] = field(default_factory=list)
    player2_attempts: int = 0
    player2_hits: int = 0
    player2_missed_words: dict = field(default_factory=dict)
    player2_learned_words: List[str] = field(default_factory=list)
    stats_recorded: bool = False

    # observers (views subscribe)
    _listeners: List[Callable[[], None]] = field(default_factory=list, repr=False)

    def subscribe(self, fn: Callable[[], None]) -> None:
        self._listeners.append(fn)

    def notify(self) -> None:
        for fn in list(self._listeners):
            try:
                fn()
            except Exception:
                pass

    @property
    def is_two_players(self) -> bool:
        return self.game_mode == "two_players"

    def player_display_name(self, side: str) -> str:
        """Short board/results name for human, player2 or robokob."""
        if side == "robokob":
            return "Robokob"
        if side == "player2":
            if self.player2_is_guest or not self.player2_first_name:
                return "Player 2"
            return self.player2_first_name
        if self.is_guest or not self.player_first_name:
            return "Player 1" if self.is_two_players else "You"
        return self.player_first_name

    @property
    def cards(self) -> List[Card]:
        return self.deck.cards if self.deck else []

    def reset_scores(self):
        self.human_score = 0
        self.robokob_score = 0

    def clear_flips(self):
        self.flipped_ids.clear()

    def all_matched(self) -> bool:
        return bool(self.deck) and all(c.is_matched for c in self.deck.cards)