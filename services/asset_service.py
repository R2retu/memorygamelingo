from __future__ import annotations
from dataclasses import dataclass
from typing import List

from shared.language import animal_name, audio_path_for


IMAGES = [
    "imagesp/parrot.jpg", "imagesp/dolphin.jpg", "imagesp/panda.jpg",
    "imagesp/turtles.jpg", "imagesp/hummingbird.jpg", "imagesp/rabbit.jpg",
    "imagesp/duck.jpg", "imagesp/eagle.jpg", "imagesp/cat.jpg",
    "imagesp/leopard.jpg",
]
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
    def __init__(self):
        self._card_back = CARD_BACK
        self._animals = self._build_animals("en")

    def _build_animals(self, language: str = "en") -> List[AssetItem]:
        items: List[AssetItem] = []
        for path in IMAGES:
            key = path.split("/")[-1].replace(".jpg", "")
            items.append(
                AssetItem(
                    category="animals",
                    key=key,
                    label=animal_name(key, language),
                    image_src=path,
                    audio_src=audio_path_for(key, language),
                )
            )
        return items

    def get_categories(self) -> List[str]:
        return ["animals"]  # listo para agregar "body_parts" luego

    def get_items(self, category: str, language: str = "en") -> List[AssetItem]:
        if category == "animals":
            return list(self._build_animals(language))
        return []

    def get_card_back(self) -> str:
        return self._card_back