from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Card:
    id: int
    key: str
    image_src: str
    audio_src: str
    label: str = ""  # animal name in the language being learned
    # Countries & Capitals: "country" or "capital". Both faces of a
    # pair share the same key (the country), so matching by key and
    # Robokob's memory need no special case. "" for normal topics.
    face: str = ""
    # Countries & Capitals (Arturo, 2026-12-20): small red X on the
    # capital card when the two flipped cards are country + capital
    # but not a pair, confirming that is not that country's capital.
    show_wrong_x: bool = False
    is_face_up: bool = False
    is_matched: bool = False