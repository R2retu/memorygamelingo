import asyncio
import time

import flet as ft
import flet_audio as fta

from shared.language import audio_duration


class AudioService:
    """Plays the spoken animal clips, one at a time, never overlapping.

    TECH_GUIDE §6: on the mobile app an fta.Audio added to the page or
    to page.overlay renders as a pink "Unknown control: Audio" box.
    The original pattern — create the player, keep a live reference so
    it is not garbage-collected, never add it anywhere — is the one
    that works on device (sounds played fine with it; they only
    overlapped). This service goes back to that pattern: no overlay,
    no page.update(), no pause()/release() (those need a mounted
    control).

    Overlap is prevented with timing instead: each play() records when
    its clip started and how long it lasts (AUDIO_DURATIONS). A new
    play() that arrives while a clip is still sounding is skipped, so
    two sounds never play at once. Robokob already waits for the
    first card's clip (duration + 0.3 s) before flipping the second
    one, so in normal play every clip is heard in full; the skip is
    only the safety net for fast human flips.
    """

    def __init__(self, page: ft.Page):
        # Kept for the constructor contract; the page is never touched:
        # mounting the Audio anywhere is what showed the pink box.
        self.page = page
        # Igual que el original: mantener referencias vivas
        self.active_audios: list[fta.Audio] = []
        self._lock = asyncio.Lock()
        # Monotonic time when the current clip finishes sounding.
        self._playing_until = 0.0

    async def wait_idle(self):
        """Wait until no clip is sounding.

        Used before Robokob's first flip: the human's last clip may
        still be sounding when the turn passes, and without this wait
        Robokob's first card would be silent (its sound would be
        skipped by play()). Waiting keeps every clip audible while
        still never overlapping.
        """
        while True:
            async with self._lock:
                remaining = self._playing_until - time.monotonic()
            if remaining <= 0:
                return
            await asyncio.sleep(min(remaining, 0.1))

    async def play(self, src: str):
        if not src:
            return
        # Serialize the check-and-record so two concurrent play() calls
        # can never both pass and overlap.
        async with self._lock:
            now = time.monotonic()
            if now < self._playing_until:
                # A clip is still sounding; skip instead of overlapping.
                return
            try:
                audio = fta.Audio(
                    src=src,
                    autoplay=True,
                    volume=1,
                    balance=0,
                    on_state_change=self._on_audio_state_changed,
                )

                # Mantener vivo (igual al original); nunca se monta.
                self.active_audios.append(audio)
                if len(self.active_audios) > 5:
                    self.active_audios.pop(0)
                self._playing_until = time.monotonic() + audio_duration(src)
            except Exception as e:
                print(f"Error creando audio: {e}")

    def _on_audio_state_changed(self, e):
        # callback vacío como el original (evita errores)
        try:
            pass
        except Exception as ex:
            print(f"Error en callback de audio: {ex}")
