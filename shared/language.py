"""Language data for Memory Game Lingo.

The whole app UI is in English (see the mockup). The "language to learn"
selector only changes the animal words that are shown and spoken when a
card is flipped: the word on the card face and the audio that plays.

English keeps using the original MP3s in assets/audio/<animal>.mp3.
Spanish and French use assets/audio/es/<animal>.mp3 and
assets/audio/fr/<animal>.mp3.
"""

# (code, label shown in the home selector)
LANGUAGES = [
    ("en", "English"),
    ("fr", "French"),
    ("es", "Spanish"),
]

ANIMAL_NAMES = {
    "cat": {"en": "Cat", "fr": "Chat", "es": "Gato"},
    "dolphin": {"en": "Dolphin", "fr": "Dauphin", "es": "Delfín"},
    "duck": {"en": "Duck", "fr": "Canard", "es": "Pato"},
    "eagle": {"en": "Eagle", "fr": "Aigle", "es": "Águila"},
    "hummingbird": {"en": "Hummingbird", "fr": "Colibri", "es": "Colibrí"},
    "leopard": {"en": "Leopard", "fr": "Léopard", "es": "Leopardo"},
    "panda": {"en": "Panda", "fr": "Panda", "es": "Panda"},
    "parrot": {"en": "Parrot", "fr": "Perroquet", "es": "Loro"},
    "rabbit": {"en": "Rabbit", "fr": "Lapin", "es": "Conejo"},
    "turtles": {"en": "Turtles", "fr": "Tortues", "es": "Tortugas"},
}


def animal_name(key: str, language: str) -> str:
    """Animal name in the chosen language (falls back to English)."""
    names = ANIMAL_NAMES.get(key, {})
    return names.get(language) or names.get("en") or key.capitalize()


def audio_path_for(key: str, language: str) -> str:
    """Audio asset path (relative to assets/) for an animal in a language."""
    if language in ("es", "fr"):
        return f"audio/{language}/{key}.mp3"
    return f"audio/{key}.mp3"
