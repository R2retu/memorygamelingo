from __future__ import annotations
from dataclasses import dataclass
from typing import List

from shared.language import (
    ARITHMETIC, COUNTRIES, OPPOSITES, TOPICS, audio_path_for,
    image_path_for,
    item_name,
)


CARD_BACK = "imagesp/card_back.jpg"


@dataclass(frozen=True)
class AssetItem:
    category: str
    key: str
    label: str
    image_src: str
    audio_src: str
    # Pair topics: Countries "country"/"capital", Opposites
    # "first"/"second" (both faces carry the pair key).
    # "" for normal topics.
    face: str = ""


class AssetService:
    def get_categories(self) -> List[str]:
        raise NotImplementedError

    def get_items(self, category: str, language: str = "en") -> List[AssetItem]:
        raise NotImplementedError

    def get_country_pairs(self, language: str = "en", keys=None):
        raise NotImplementedError

    def get_opposite_pairs(self, language: str = "en", keys=None):
        raise NotImplementedError

    def get_arithmetic_pairs(self, language: str = "en", keys=None):
        raise NotImplementedError

    def get_card_back(self) -> str:
        raise NotImplementedError


class LocalAssetService(AssetService):
    """Topics: animals (original), fruits and vehicles (2026-12-08).

    Item data (names per language) lives in shared.language.TOPICS;
    figure/audio paths follow the layout documented there.
    """

    def __init__(self):
        self._card_back = CARD_BACK

    def get_categories(self) -> List[str]:
        return list(TOPICS)

    def get_items(self, category: str, language: str = "en") -> List[AssetItem]:
        topic = TOPICS.get(category)
        if topic is None:
            return []
        # Arturo's rule (2026-12-24): the Ñ only appears on the
        # board in Spanish; in English and French it is never
        # dealt (Letters pool 27 in es, 26 in en/fr).
        keys = [
            key for key in topic["items"]
            if not (category == "letters" and key == "enie"
                    and language != "es")
        ]
        return [
            AssetItem(
                category=category,
                key=key,
                label=item_name(category, key, language),
                image_src=image_path_for(category, key),
                audio_src=audio_path_for(key, language, category),
            )
            for key in keys
        ]

    def get_country_pairs(self, language: str = "en", keys=None):
        """Countries & Capitals pairs: [(country item, capital item)].

        Both faces carry the country key, so the board matches them
        by key exactly like identical pairs. Asset paths follow the
        layout documented in shared.language.COUNTRIES.
        """
        items = COUNTRIES["items"]
        chosen = list(keys) if keys else list(items)
        pairs = []
        for key in chosen:
            if key not in items:
                continue
            faces = []
            for face in ("country", "capital"):
                asset_key = key if face == "country" else f"{key}_capital"
                phrases = items[key][face]
                faces.append(AssetItem(
                    category="countries",
                    key=key,
                    label=phrases.get(language) or phrases["en"],
                    image_src=image_path_for("countries", asset_key),
                    audio_src=audio_path_for(asset_key, language, "countries"),
                    face=face,
                ))
            pairs.append((faces[0], faces[1]))
        return pairs

    def _get_contrary_pairs(self, topic_key, topic, language, keys):
        """Contrary pairs: [(first item, contrary item)].

        Both faces carry the pair key (the first side's key), so
        the board matches contraries by key like Countries.
        """
        items = topic["items"]
        chosen = [pair for pair in topic["pairs"]
                  if not keys or pair[0] in keys]
        pairs = []
        for first_key, second_key in chosen:
            faces = []
            for face, asset_key in (("first", first_key),
                                    ("second", second_key)):
                phrases = items[asset_key]
                faces.append(AssetItem(
                    category=topic_key,
                    key=first_key,
                    label=phrases.get(language) or phrases["en"],
                    image_src=image_path_for(topic_key, asset_key),
                    audio_src=audio_path_for(asset_key, language,
                                             topic_key),
                    face=face,
                ))
            pairs.append((faces[0], faces[1]))
        return pairs

    def get_opposite_pairs(self, language: str = "en", keys=None):
        """Opposites pairs (Arturo, 2026-12-27)."""
        return self._get_contrary_pairs("opposites", OPPOSITES,
                                        language, keys)

    def get_arithmetic_pairs(self, language: str = "en", keys=None):
        """Arithmetic pairs: operation + result (Arturo, 2026-12-27)."""
        return self._get_contrary_pairs("arithmetic", ARITHMETIC,
                                        language, keys)

    def get_card_back(self) -> str:
        return self._card_back
