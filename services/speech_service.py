"""Optional pronunciation practice (Arturo, 2026-12-09).

After the human makes a pair, the board offers a big "Say it"
button: the player repeats the card's word/phrase in the language
being learned and the phone's own speech recognizer (flet-stt,
wrapping Flutter speech_to_text: Google Speech Services on
Android, SFSpeechRecognizer on iOS) checks it. Free, no paid APIs.

It is OPTIONAL always: it never blocks the game, never gates a
card flip, and a miss only earns a friendly "Try again". If there
is no microphone, permission or recognizer (e.g. the Emuly
virtual phone, or web), the practice quietly reports itself
unavailable and the game goes on exactly as before.

FletStt is a service, not a visual control: it registers itself
and must NEVER be added to page.overlay/page.controls (red crash
screen on Android, per flet-stt docs — same family of trap as
"Unknown control: Audio", TECH_GUIDE §6). We only keep a live
reference here.
"""
from __future__ import annotations

import asyncio
import re
import unicodedata

# Language being learned -> recognition locale.
LOCALES = {"en": "en_US", "es": "es_ES", "fr": "fr_FR"}

# Words that carry no pronunciation signal in a phrase; the
# comparison keys on the meaningful words only.
_STOPWORDS = {
    # en
    "the", "a", "an", "is", "are", "i", "you", "he", "she", "we",
    "they", "it", "this", "that", "to", "of", "in", "on", "at",
    "for", "with", "my", "your", "his", "her", "our", "me", "do",
    "does", "can", "will", "would", "please",
    # es
    "el", "la", "los", "las", "un", "una", "unos", "unas", "es",
    "son", "yo", "tu", "él", "ella", "nosotros", "ellos", "este",
    "esta", "esto", "de", "en", "a", "con", "mi", "su", "por",
    "para", "que", "se", "lo", "al", "del", "favor",
    # fr
    "le", "les", "des", "du", "est", "sont", "je", "tu", "il",
    "elle", "nous", "vous", "ils", "ce", "cette", "de", "à", "au",
    "aux", "avec", "mon", "ma", "mes", "son", "sa", "ses", "pour",
    "que", "se", "s", "l", "d", "j", "plaît",
}


def normalize(text: str) -> str:
    """Lowercase, strip accents and punctuation, collapse spaces."""
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9ñ ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _keywords(text: str) -> list[str]:
    return [w for w in normalize(text).split()
            if w not in _STOPWORDS and len(w) > 1]


def matches(recognized: str, target: str) -> bool:
    """Tolerant check of what was heard against the card text.

    One-word cards: the word must be among the recognized words.
    Phrases/conjugations: at least half of the meaningful target
    words (rounded up, minimum one) must be heard — saying the
    key part of the sentence counts, accents never matter.
    """
    heard = set(normalize(recognized).split())
    if not heard:
        return False
    keys = _keywords(target)
    if not keys:
        keys = normalize(target).split()
    if not keys:
        return False
    hits = sum(1 for k in keys if k in heard)
    needed = max(1, (len(keys) + 1) // 2)
    return hits >= needed


class SpeechPracticeService:
    """One optional listen-and-check round at a time.

    listen_once() returns (status, heard_text):
      ("match", text)       heard and it matches the target
      ("miss", text)        heard something else
      ("unavailable", "")   no recognizer/mic/permission (Emuly…)
    It never raises into the game.
    """

    def __init__(self):
        self._stt = None
        self._ready = None  # None=unknown, True/False after init
        self._listening = False

    def _ensure_service(self):
        if self._stt is None:
            from flet_stt import FletStt

            self._stt = FletStt()  # never added to the page tree
        return self._stt

    async def listen_once(self, target: str, language: str,
                          timeout: float = 12.0):
        if self._listening:
            return ("unavailable", "")
        try:
            stt = self._ensure_service()
        except Exception:
            return ("unavailable", "")

        loop = asyncio.get_event_loop()
        done: asyncio.Future = loop.create_future()

        def finish(status, text=""):
            if not done.done():
                done.set_result((status, text))

        def on_result(e):
            try:
                from flet_stt import SttResult

                r = SttResult(e)
            except Exception:
                return
            if r.final:
                finish("match" if matches(r.text, target) else "miss",
                       r.text)

        def on_error(e):
            # Timeout/no-match errors are just a friendly miss;
            # permanent ones mean no recognizer on this device.
            try:
                from flet_stt import SttErrorData

                err = SttErrorData(e)
                finish("unavailable" if err.permanent else "miss", "")
            except Exception:
                finish("miss", "")

        stt.on_result = on_result
        stt.on_error = on_error
        self._listening = True
        try:
            if self._ready is not True:
                self._ready = bool(await stt.initialize())
                if not self._ready:
                    return ("unavailable", "")
            await stt.listen(
                locale_id=LOCALES.get(language, "en_US"),
                listen_for_seconds=8,
                pause_for_seconds=3,
                listen_mode="dictation",
            )
            return await asyncio.wait_for(done, timeout=timeout)
        except Exception:
            # Permission denied, no recognizer, extension missing:
            # practice is optional, the game must not notice.
            self._ready = False
            return ("unavailable", "")
        finally:
            self._listening = False
            try:
                await stt.cancel()
            except Exception:
                pass
