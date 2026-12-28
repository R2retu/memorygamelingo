from __future__ import annotations
import asyncio
import random
import time
from typing import Callable, Optional

from models.deck import Deck
from models.game_state import GameState
from services.asset_service import AssetService
from services.audio_service import AudioService
from controllers.robokob_controller import RobokobController
from services.speech_service import SpeechPracticeService
from shared.language import (ARITHMETIC, COUNTRIES, OPPOSITES,
                             arithmetic_notice_audio_path,
                             choose_country_keys,
                             countries_notice_audio_path,
                             opposites_notice_audio_path)


def wrong_pair_card(a, b):
    """Second-side card to mark with a red X, or None.

    Arturo, 2026-12-20 (Countries) and 2026-12-27 (Opposites):
    when the two flipped cards are one first-side and one
    second-side card but not a pair, the second-side card gets
    a small red X. Same-side picks and a correct pair get no X.
    Normal topics have face "" on both cards, so never either.
    """
    if a.key == b.key:
        return None
    if {a.face, b.face} == {"country", "capital"}:
        return a if a.face == "capital" else b
    if {a.face, b.face} == {"first", "second"}:
        return a if a.face == "second" else b
    return None


# Backwards-compatible name (Countries came first).
wrong_capital_card = wrong_pair_card


class GameController:
    def __init__(
        self,
        state: GameState,
        asset_service: AssetService,
        audio_service: AudioService,
        robokob: RobokobController,
        navigate: Callable[[str], None],
        speech_service=None,
        on_game_finished=None,
    ):
        self.state = state
        self.assets = asset_service
        self.audio = audio_service
        self.robokob = robokob
        self.navigate = navigate
        # Optional pronunciation practice; injectable for tests.
        self.speech = speech_service or SpeechPracticeService()
        # Named-player statistics callback (app.py); Guest games
        # are ignored by the stats service.
        self.on_game_finished = on_game_finished

        self._task: Optional[asyncio.Task] = None

    def start_game(self, difficulty: str, language: str = "en", topic: str = "animals",
                   item_keys: Optional[list] = None, game_mode: Optional[str] = None):
        if game_mode in ("robokob", "two_players"):
            self.state.game_mode = game_mode
        self.state.difficulty = str(difficulty)
        self.state.language = str(language)
        self.state.topic = str(topic)
        self.state.reset_scores()
        self.state.turn = "human"
        self.state.locked = False
        self.state.clear_flips()
        self.state.practice_label = ""
        self.state.practice_message = ""
        self.state.game_started_at = time.monotonic()
        self.state.human_attempts = 0
        self.state.human_hits = 0
        self.state.current_missed_words = {}
        self.state.current_seen_words = []
        self.state.current_learned_words = []
        self.state.player2_attempts = 0
        self.state.player2_hits = 0
        self.state.player2_missed_words = {}
        self.state.player2_learned_words = []
        self.state.stats_recorded = False
        self.robokob.reset()

        if self.state.topic in ("countries", "opposites", "arithmetic"):
            # Pair topics: Countries (2026-12-20) deals 5 fixed +
            # 5 rotating countries; Opposites (2026-12-27) deals
            # its 10 opposite pairs. "Same cards" redeals the same
            # 10 pairs; "New mix" redraws (Countries) or reshuffles
            # (Opposites). Match = repeat turn, unchanged.
            if self.state.topic == "countries":
                known = COUNTRIES["items"]
                if item_keys and len(item_keys) == 10 and \
                        len(set(item_keys)) == 10 and \
                        all(k in known for k in item_keys):
                    keys = list(item_keys)
                else:
                    keys = choose_country_keys()
                pairs = self.assets.get_country_pairs(
                    language=self.state.language, keys=keys)
            elif self.state.topic == "opposites":
                keys = [pair[0] for pair in OPPOSITES["pairs"]]
                pairs = self.assets.get_opposite_pairs(
                    language=self.state.language, keys=keys)
            else:
                keys = [pair[0] for pair in ARITHMETIC["pairs"]]
                pairs = self.assets.get_arithmetic_pairs(
                    language=self.state.language, keys=keys)
            self.state.last_item_keys = keys
            self._reset_seen_words()
            self.state.deck = Deck.build_from_pairs(pairs)
            # Spoken notice first (Arturo, 2026-12-25/27): first
            # side on top, second below; OK/tap starts the game.
            self.state.countries_notice_pending = True
            for c in self.state.cards:
                c.is_face_up = False
                c.is_matched = False
            preload = getattr(self.audio, "preload", None)
            if preload is not None:
                preload([c.audio_src for c in self.state.cards])
            self.state.notify()
            return

        self.state.countries_notice_pending = False
        items = self.assets.get_items(self.state.topic, language=self.state.language)
        if item_keys:
            # "Same cards": redeal exactly the pairs of the game
            # that just ended (positions reshuffle in the deck).
            by_key = {it.key: it for it in items}
            chosen = [by_key[k] for k in item_keys if k in by_key]
            if len(chosen) == 10:
                items = chosen
            elif len(items) > 10:
                items = random.sample(items, 10)
        elif len(items) > 10:
            # Topics hold a pool of 20 items; each game draws 10
            # pairs at random. A pool of exactly 10 deals all.
            items = random.sample(items, 10)
        self.state.last_item_keys = [it.key for it in items]
        self._reset_seen_words()
        self.state.deck = Deck.build_from_items(items)

        for c in self.state.cards:
            c.is_face_up = False
            c.is_matched = False

        # Web build: fetch the board's clips now so flipping a card
        # (above all Robokob's scheduled flips) plays from cache
        # instead of downloading mid-turn and losing the sound.
        preload = getattr(self.audio, "preload", None)
        if preload is not None:
            preload([c.audio_src for c in self.state.cards])

        self.state.notify()

    def _reset_seen_words(self):
        self.state.current_seen_words = [
            f"{self.state.topic}:{key}" for key in self.state.last_item_keys
        ]

    def _record_human_attempt(self, a, b, matched: bool):
        """Record the current human player's attempt.

        In 2-player mode Player 2 has separate counters/words so
        each named player gets their own dashboard statistics.
        Robokob attempts are never recorded as a human's.
        """
        if self.state.turn == "human":
            self.state.human_attempts += 1
            learned = self.state.current_learned_words
            missed = self.state.current_missed_words
            if matched:
                self.state.human_hits += 1
        elif self.state.is_two_players and self.state.turn == "player2":
            self.state.player2_attempts += 1
            learned = self.state.player2_learned_words
            missed = self.state.player2_missed_words
            if matched:
                self.state.player2_hits += 1
        else:
            return
        if matched:
            word = f"{self.state.topic}:{a.key}"
            if word not in learned:
                learned.append(word)
            return
        # Both flipped words are useful practice targets. Labels
        # are what the player heard in the chosen language.
        for card in (a, b):
            label = card.label or card.key
            missed[label] = missed.get(label, 0) + 1

    def _finish_game(self):
        if self.state.stats_recorded:
            return
        self.state.stats_recorded = True
        if self.on_game_finished is None:
            return
        duration = 0.0
        if self.state.game_started_at:
            duration = max(0.0, time.monotonic() - self.state.game_started_at)
        summaries = [{
            "first_name": self.state.player_first_name,
            "last_name": self.state.player_last_name,
            "is_guest": self.state.is_guest,
            "human_score": self.state.human_score,
            "robokob_score": self.state.robokob_score,
            "own_score": self.state.human_score,
            "opponent_score": self.state.robokob_score,
            "attempts": self.state.human_attempts,
            "hits": self.state.human_hits,
            "duration_seconds": duration,
            "seen_words": list(self.state.current_seen_words),
            "learned_words": list(self.state.current_learned_words),
            "missed_words": dict(self.state.current_missed_words),
        }]
        if self.state.is_two_players:
            summaries.append({
                "first_name": self.state.player2_first_name,
                "last_name": self.state.player2_last_name,
                "is_guest": self.state.player2_is_guest,
                "human_score": self.state.robokob_score,
                "robokob_score": self.state.human_score,
                "own_score": self.state.robokob_score,
                "opponent_score": self.state.human_score,
                "attempts": self.state.player2_attempts,
                "hits": self.state.player2_hits,
                "duration_seconds": duration,
                "seen_words": list(self.state.current_seen_words),
                "learned_words": list(self.state.player2_learned_words),
                "missed_words": dict(self.state.player2_missed_words),
            })
            self.on_game_finished(summaries)
        else:
            self.on_game_finished(summaries[0])

    def play_again(self, same_cards: bool):
        """Immediate rematch: same topic/language/difficulty.

        same_cards=True redeals the 10 pairs of the finished game;
        False draws a new mix from the topic pool.
        """
        keys = list(self.state.last_item_keys) if same_cards else None
        self.start_game(self.state.difficulty, self.state.language,
                        self.state.topic, item_keys=keys)

    def reset_game(self):
        self.start_game(self.state.difficulty, self.state.language, self.state.topic)
        self.navigate("/")

    def play_pair_notice(self):
        """Speak the pair-topic notice in the chosen language."""
        if not self.state.countries_notice_pending:
            return
        if self.state.topic == "opposites":
            path = opposites_notice_audio_path(self.state.language)
        elif self.state.topic == "arithmetic":
            path = arithmetic_notice_audio_path(self.state.language)
        else:
            path = countries_notice_audio_path(self.state.language)
        asyncio.create_task(self.audio.play(path))

    def dismiss_pair_notice(self):
        """OK/tap on the notice: the pair-topic game starts."""
        if not self.state.countries_notice_pending:
            return
        self.state.countries_notice_pending = False
        self.state.notify()

    # Backwards-compatible names (Countries came first).
    play_countries_notice = play_pair_notice
    dismiss_countries_notice = dismiss_pair_notice

    def on_card_click(self, card_id: int):
        if self.state.locked or not self.state.deck:
            return
        if getattr(self.state, "countries_notice_pending", False):
            return
        # Solo: only the human taps. 2 players: whoever's turn it
        # is taps on the same device; Robokob never taps here.
        if self.state.turn not in ("human", "player2"):
            return
        if self.state.turn == "player2" and not self.state.is_two_players:
            return
        if len(self.state.flipped_ids) >= 2:
            # Two cards already up: board stays blocked until the
            # pair resolves, a third tap is ignored.
            return

        card = self.state.cards[card_id]
        if card.is_matched or card.is_face_up:
            return
        if self.state.topic in ("countries", "opposites", "arithmetic"):
            # Arturo, 2026-12-25/27: first pick from the top two
            # rows (bottom blocked); second pick from the bottom
            # two rows (top blocked).
            faces = (("country", "capital")
                     if self.state.topic == "countries"
                     else ("first", "second"))
            want = faces[0] if len(self.state.flipped_ids) == 0 else faces[1]
            if card.face != want:
                return

        # Playing on dismisses the optional practice offer.
        self.state.practice_label = ""
        self.state.practice_message = ""
        card.is_face_up = True
        self.state.flipped_ids.append(card_id)
        self.state.notify()

        # Robokob memoriza lo que ve (según dificultad)
        self.robokob.remember(card_id, card.key, self.state)

        if card.audio_src:
            asyncio.create_task(self.audio.play(card.audio_src))

        if len(self.state.flipped_ids) == 2:
            # Lock NOW, in the tap handler itself: _compare_two is
            # a scheduled task, and a fast third tap could reach
            # this handler before that task runs and sets locked.
            self.state.locked = True
            self.state.notify()
            asyncio.create_task(self._compare_two())

    def on_say_it(self):
        """Optional practice tap: listen once, answer kindly.

        Fire-and-forget from the button; the game stays playable
        whatever happens (no mic in Emuly -> one friendly line).
        """
        if not self.state.practice_label:
            return
        asyncio.create_task(self._practice_once())

    async def _practice_once(self):
        target = self.state.practice_label
        if not target:
            return
        self.state.practice_message = "Listening… say it now"
        self.state.notify()
        status, heard = await self.speech.listen_once(
            target, self.state.language)
        if self.state.practice_label != target:
            return  # player moved on while listening
        if status == "match":
            self.state.practice_message = "Great job!"
            self.state.practice_label = ""
        elif status == "miss":
            self.state.practice_message = (
                f'I heard "{heard}". Try again!' if heard
                else "Try again!")
        else:
            self.state.practice_message = (
                "Voice practice is not available on this device.")
            self.state.practice_label = ""
        self.state.notify()

    def _mark_wrong_capital(self, a, b):
        # Red X on the second-side card only (see wrong_pair_card);
        # shown while both cards stay visible, cleared on flip back.
        marked = wrong_pair_card(a, b)
        a.show_wrong_x = marked is a
        b.show_wrong_x = marked is b
        if marked is not None:
            self.state.notify()

    async def _compare_two(self):
        if not self.state.deck:
            return

        self.state.locked = True
        self.state.notify()

        a_id, b_id = self.state.flipped_ids[0], self.state.flipped_ids[1]
        a = self.state.cards[a_id]
        b = self.state.cards[b_id]
        self._mark_wrong_capital(a, b)

        await asyncio.sleep(0.8)

        # Let the second clip really finish sounding before the
        # cards flip back / the turn passes (web download lag).
        wait_idle = getattr(self.audio, "wait_idle", None)
        if wait_idle is not None:
            await wait_idle()

        matched = (a.key == b.key)
        self._record_human_attempt(a, b, matched)

        if matched:
            a.is_matched = True
            b.is_matched = True
            if self.state.turn == "human":
                self.state.human_score += 1
            else:
                self.state.robokob_score += 1
            if self.state.turn in ("human", "player2"):
                # Optional pronunciation practice for this pair;
                # the button is an offer, never a gate.
                self.state.practice_label = a.label
                self.state.practice_message = ""
        else:
            a.is_face_up = False
            b.is_face_up = False
            a.show_wrong_x = False
            b.show_wrong_x = False

        self.state.clear_flips()

        # fin del juego
        if self.state.all_matched():
            self._finish_game()
            self.state.locked = False
            self.state.notify()
            self.navigate("/results")
            return

        # Regla clásica:
        # - si haces pareja, repites turno
        # - si fallas, cambias turno
        if matched:
            # mantiene turno (match = repeat turn, both modes)
            pass
        elif self.state.is_two_players:
            self.state.turn = (
                "player2" if self.state.turn == "human" else "human")
        else:
            self.state.turn = "robokob" if self.state.turn == "human" else "human"

        self.state.locked = False
        self.state.notify()

        # si ahora es turno robokob, juega
        if self.state.turn == "robokob":
            asyncio.create_task(self._robokob_turn())

    async def _robokob_turn(self):
        """
        Robokob con tiempos del main.py original:
        - 1.0s entre primera y segunda carta
        - 2.0s con ambas visibles
        - 1.2s antes de resolver

        Regla clásica aplicada (FIJA):
        - si Robokob hace pareja, juega otra vez
        - si falla, pasa al humano
        """
        if not self.state.deck:
            return

        self.state.locked = True
        self.state.notify()

        await asyncio.sleep(0.2)

        # Esperar a que termine el sonido anterior (el de la última
        # carta del humano): sin esto, el sonido de la primera carta
        # de Robokob se saltaría por la regla de no solapar.
        await self.audio.wait_idle()

        pair = self.robokob.pick_pair(self.state)
        if pair is None:
            a_id, b_id = self.robokob.pick_random_two(self.state)
        else:
            a_id, b_id = pair

        # 1) primera carta: voltear y esperar a que su sonido
        # termine DE VERDAD antes de voltear la segunda. En web el
        # clip se descarga y empieza tarde; con el reloj nominal la
        # segunda carta volteaba (y su sonido se perdía) mientras la
        # primera aún sonaba. play() espera el fin real del clip.
        self._flip_for_robokob(a_id, play=False)
        await self.audio.play(self.state.cards[a_id].audio_src)
        await asyncio.sleep(0.3)

        # 2) segunda carta: igual, resolver solo tras oírla completa.
        self._flip_for_robokob(b_id, play=False)
        self._mark_wrong_capital(self.state.cards[a_id],
                                 self.state.cards[b_id])
        await self.audio.play(self.state.cards[b_id].audio_src)

        # preparar comparación
        self.state.flipped_ids = [a_id, b_id]
        self.state.notify()

        await asyncio.sleep(0.8)

        a = self.state.cards[a_id]
        b = self.state.cards[b_id]
        matched = (a.key == b.key)

        if matched:
            a.is_matched = True
            b.is_matched = True
            self.state.robokob_score += 1
        else:
            a.is_face_up = False
            b.is_face_up = False
            a.show_wrong_x = False
            b.show_wrong_x = False

        self.state.clear_flips()

        # fin del juego
        if self.state.all_matched():
            self._finish_game()
            self.state.locked = False
            self.state.notify()
            self.navigate("/results")
            return

        if matched:
            # ✅ Regla clásica: repite turno
            self.state.turn = "robokob"
            self.state.locked = False
            self.state.notify()

            await asyncio.sleep(0.6)
            await self._robokob_turn()
            return
        else:
            # falla -> turno humano
            self.state.turn = "human"
            self.state.locked = False
            self.state.notify()
            return

    def _flip_for_robokob(self, card_id: int, play: bool = True):
        card = self.state.cards[card_id]
        if card.is_matched:
            return
        if card.is_face_up:
            return

        card.is_face_up = True
        self.robokob.remember(card_id, card.key, self.state)
        self.state.notify()

        if play and card.audio_src:
            asyncio.create_task(self.audio.play(card.audio_src))