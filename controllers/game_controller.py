from __future__ import annotations
import asyncio
import random
from typing import Callable, Optional

from models.deck import Deck
from models.game_state import GameState
from services.asset_service import AssetService
from services.audio_service import AudioService
from controllers.robokob_controller import RobokobController
from services.speech_service import SpeechPracticeService
from shared.language import audio_duration


class GameController:
    def __init__(
        self,
        state: GameState,
        asset_service: AssetService,
        audio_service: AudioService,
        robokob: RobokobController,
        navigate: Callable[[str], None],
        speech_service=None,
    ):
        self.state = state
        self.assets = asset_service
        self.audio = audio_service
        self.robokob = robokob
        self.navigate = navigate
        # Optional pronunciation practice; injectable for tests.
        self.speech = speech_service or SpeechPracticeService()

        self._task: Optional[asyncio.Task] = None

    def start_game(self, difficulty: str, language: str = "en", topic: str = "animals",
                   item_keys: Optional[list] = None):
        self.state.difficulty = str(difficulty)
        self.state.language = str(language)
        self.state.topic = str(topic)
        self.state.reset_scores()
        self.state.turn = "human"
        self.state.locked = False
        self.state.clear_flips()
        self.state.practice_label = ""
        self.state.practice_message = ""
        self.robokob.reset()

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
        self.state.deck = Deck.build_from_items(items)

        for c in self.state.cards:
            c.is_face_up = False
            c.is_matched = False

        self.state.notify()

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

    def on_card_click(self, card_id: int):
        if self.state.locked or not self.state.deck:
            return
        if self.state.turn != "human":
            return

        card = self.state.cards[card_id]
        if card.is_matched or card.is_face_up:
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

    async def _compare_two(self):
        if not self.state.deck:
            return

        self.state.locked = True
        self.state.notify()

        a_id, b_id = self.state.flipped_ids[0], self.state.flipped_ids[1]
        a = self.state.cards[a_id]
        b = self.state.cards[b_id]

        await asyncio.sleep(0.8)

        matched = (a.key == b.key)

        if matched:
            a.is_matched = True
            b.is_matched = True
            if self.state.turn == "human":
                self.state.human_score += 1
                # Optional pronunciation practice for this pair;
                # the button is an offer, never a gate.
                self.state.practice_label = a.label
                self.state.practice_message = ""
            else:
                self.state.robokob_score += 1
        else:
            a.is_face_up = False
            b.is_face_up = False

        self.state.clear_flips()

        # fin del juego
        if self.state.all_matched():
            self.state.locked = False
            self.state.notify()
            self.navigate("/results")
            return

        # Regla clásica:
        # - si haces pareja, repites turno
        # - si fallas, cambias turno
        if matched:
            # mantiene turno
            pass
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

        # 1) primera carta
        self._flip_for_robokob(a_id)
        # Esperar a que termine el sonido de la primera carta antes de
        # voltear la segunda: los clips duran 1.2-2.6 s y el hueco fijo
        # de 1.0 s montaba los sonidos. +0.3 s de respiro.
        await asyncio.sleep(audio_duration(self.state.cards[a_id].audio_src) + 0.3)

        # 2) segunda carta
        self._flip_for_robokob(b_id)
        await asyncio.sleep(2.0)

        # preparar comparación
        self.state.flipped_ids = [a_id, b_id]
        self.state.notify()

        await asyncio.sleep(1.2)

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

        self.state.clear_flips()

        # fin del juego
        if self.state.all_matched():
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

    def _flip_for_robokob(self, card_id: int):
        card = self.state.cards[card_id]
        if card.is_matched:
            return
        if card.is_face_up:
            return

        card.is_face_up = True
        self.robokob.remember(card_id, card.key, self.state)
        self.state.notify()

        if card.audio_src:
            asyncio.create_task(self.audio.play(card.audio_src))