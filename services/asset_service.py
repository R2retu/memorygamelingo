from __future__ import annotations
from dataclasses import dataclass
from typing import List

from shared.language import TOPICS, audio_path_for, image_path_for, item_name


CARD_BACK = "imagesp/card_back.jpg"


@dataclass(frozen=True)
class AssetItem:
    category: str
    key: str
    label: str
    image_src: str
    audio_src: str


class AssetService:
    def get_categories(self) -> List[str]:
        raise NotImplementedError

    def get_items(self, category: str, language: str = "en") -> List[AssetItem]:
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
        return [
            AssetItem(
                category=category,
                key=key,
                label=item_name(category, key, language),
                image_src=image_path_for(category, key),
                audio_src=audio_path_for(key, language, category),
            )
            for key in topic["items"]
        ]

    def get_card_back(self) -> str:
        return self._card_back
