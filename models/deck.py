from __future__ import annotations
import random
from dataclasses import dataclass
from typing import List, Tuple

from models.card import Card
from services.asset_service import AssetItem


@dataclass
class Deck:
    cards: List[Card]

    @staticmethod
    def build_from_items(items: List[AssetItem]) -> "Deck":
        """
        Construye un mazo de 20 cartas a partir de 10 items (pares).
        """
        cards: List[Card] = []
        cid = 0
        for it in items:
            cards.append(Card(id=cid, key=it.key, image_src=it.image_src, audio_src=it.audio_src, label=it.label)); cid += 1
            cards.append(Card(id=cid, key=it.key, image_src=it.image_src, audio_src=it.audio_src, label=it.label)); cid += 1

        random.shuffle(cards)

        # re-asignar ids secuenciales (útil para indexar y click)
        for i, c in enumerate(cards):
            c.id = i

        return Deck(cards=cards)

    @staticmethod
    def build_from_pairs(pairs: List[Tuple[AssetItem, AssetItem]]) -> "Deck":
        """
        Pair topics (Countries, Opposites): 10 pairs (20 cards).
        Both faces share the pair key, so a pair is recognised
        by key exactly like identical pairs.
        """
        # Arturo, 2026-12-25 (Countries) and 2026-12-27
        # (Opposites): the 10 first-side cards sit in the top
        # two rows and the 10 second-side cards in the bottom
        # two rows (5 per row), shuffled within each half.
        # Board order is row-major, so first side first.
        firsts: List[Card] = []
        seconds: List[Card] = []
        for first, second in pairs:
            assert first.key == second.key, (first, second)
            firsts.append(Card(id=0, key=first.key,
                               image_src=first.image_src,
                               audio_src=first.audio_src,
                               label=first.label, face=first.face))
            seconds.append(Card(id=0, key=second.key,
                                image_src=second.image_src,
                                audio_src=second.audio_src,
                                label=second.label, face=second.face))

        random.shuffle(firsts)
        random.shuffle(seconds)
        cards = firsts + seconds

        for i, c in enumerate(cards):
            c.id = i

        return Deck(cards=cards)