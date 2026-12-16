import asyncio
import time

import flet as ft
import flet_audio as fta

from shared.language import audio_duration


class AudioService:
    """Plays the spoken clips, one at a time, never overlapping,
    and never silently dropping one.

    TECH_GUIDE §6: on the mobile app an fta.Audio added to the page or
    to page.overlay renders as a pink "Unknown control: Audio" box.
    The original pattern — create the player, keep a live reference so
    it is not garbage-collected, never add it anywhere — is the one
    that works on device. (In Flet 0.82 fta.Audio is an ft.Service;
    creating it registers it with the session, which is also how it
    plays in the web build. It is still never mounted in the overlay,
    on any platform.)

    History: overlap used to be prevented by SKIPPING a play() that
    arrived while the previous clip was still sounding according to
    the server clock. On Android that was fine, but in the web build
    (Safari, Render free tier) the play() task and the clip download
    lag behind the flip, so Robokob's second card routinely arrived
    a fraction of a second before the first clip's deadline and its
    sound was dropped — the card flipped in silence.

    Now play() calls queue instead of dropping: each one waits its
    turn, then plays in full. Every flipped card is heard, in order,
    with no overlap. A small extra allowance covers the web download
    delay before the clip actually starts sounding.
    """

    # Extra seconds after a clip's nominal duration before the next
    # one may start: covers download/start lag in the web build.
    _START_LAG_ALLOWANCE = 0.35

    def __init__(self, page: ft.Page):
        # Kept for the constructor contract; the page is never touched:
        # mounting the Audio anywhere is what showed the pink box.
        self.page = page
        # Igual que el original: mantener referencias vivas
        self.active_audios: list[fta.Audio] = []
        # Serializes play() calls into a queue (never drops one).
        self._queue_lock = asyncio.Lock()
        # Guards _playing_until reads/writes (wait_idle).
        self._state_lock = asyncio.Lock()
        # Monotonic time when the current clip finishes sounding.
        self._playing_until = 0.0

    async def wait_idle(self):
        """Wait until no clip is sounding or queued to sound.

        Used before Robokob's first flip: the human's last clip may
        still be sounding when the turn passes. Waiting keeps the
        clips in order without overlapping.
        """
        while True:
            async with self._state_lock:
                remaining = self._playing_until - time.monotonic()
            if remaining <= 0:
                return
            await asyncio.sleep(min(remaining, 0.1))

    async def play(self, src: str):
        if not src:
            return
        # Queue behind any clip still sounding instead of skipping:
        # a flipped card must always be heard (web/Safari bug fix).
        async with self._queue_lock:
            await self.wait_idle()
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
                if len(self.active_audios) > 10:
                    self.active_audios.pop(0)
                duration = audio_duration(src)
                async with self._state_lock:
                    self._playing_until = (
                        time.monotonic() + duration
                        + self._START_LAG_ALLOWANCE
                    )
            except Exception as e:
                print(f"Error creando audio: {e}")
                return
            # Hold the queue until this clip has had time to sound in
            # full; the next queued clip starts right after.
            await asyncio.sleep(duration + self._START_LAG_ALLOWANCE)

    def _on_audio_state_changed(self, e):
        # callback vacío como el original (evita errores)
        try:
            pass
        except Exception as ex:
            print(f"Error en callback de audio: {ex}")
