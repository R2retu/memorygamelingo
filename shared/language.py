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


# Exact durations (seconds, measured with ffprobe) of every spoken clip.
# The game uses them so one sound finishes before the next one starts
# (Robokob waits for the first card's sound before flipping the second).
AUDIO_DURATIONS = {
    "audio/cat.mp3": 1.45,
    "audio/dolphin.mp3": 1.55,
    "audio/duck.mp3": 1.70,
    "audio/eagle.mp3": 1.48,
    "audio/hummingbird.mp3": 1.88,
    "audio/leopard.mp3": 1.48,
    "audio/panda.mp3": 1.68,
    "audio/parrot.mp3": 1.65,
    "audio/rabbit.mp3": 1.44,
    "audio/turtles.mp3": 1.63,
    "audio/es/cat.mp3": 1.51,
    "audio/es/dolphin.mp3": 1.63,
    "audio/es/duck.mp3": 1.54,
    "audio/es/eagle.mp3": 1.58,
    "audio/es/hummingbird.mp3": 1.61,
    "audio/es/leopard.mp3": 1.73,
    "audio/es/panda.mp3": 1.56,
    "audio/es/parrot.mp3": 1.44,
    "audio/es/rabbit.mp3": 1.66,
    "audio/es/turtles.mp3": 1.90,
    "audio/fr/cat.mp3": 1.03,
    "audio/fr/dolphin.mp3": 1.18,
    "audio/fr/duck.mp3": 1.32,
    "audio/fr/eagle.mp3": 1.01,
    "audio/fr/hummingbird.mp3": 1.37,
    "audio/fr/leopard.mp3": 1.46,
    "audio/fr/panda.mp3": 1.15,
    "audio/fr/parrot.mp3": 1.32,
    "audio/fr/rabbit.mp3": 1.13,
    "audio/fr/turtles.mp3": 1.44,
}


def audio_duration(src: str) -> float:
    """Duration in seconds of a spoken clip (2.0 s fallback if unknown)."""
    return AUDIO_DURATIONS.get(src, 2.0)
