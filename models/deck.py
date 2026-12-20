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
        Countries & Capitals: 10 parejas país-capital (20 cartas).
        Las dos caras comparten key (el país), así que la pareja se
        reconoce por key igual que en los temas normales.
        """
        cards: List[Card] = []
        for country, capital in pairs:
            assert country.key == capital.key, (country, capital)
            for it in (country, capital):
                cards.append(Card(id=len(cards), key=it.key,
                                  image_src=it.image_src,
                                  audio_src=it.audio_src,
                                  label=it.label, face=it.face))

        random.shuffle(cards)

        for i, c in enumerate(cards):
            c.id = i

        return Deck(cards=cards)