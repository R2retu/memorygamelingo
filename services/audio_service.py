import asyncio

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

    Web history (2026-12-16): on Render/Safari/Chrome Robokob's
    second card flipped in silence, sometimes both. The clips are
    downloaded over the network in the web build, so a clip starts
    sounding late — after the server-side clock thought it was done.
    Timing playback by nominal duration therefore desynchronized:
    the next player was created while the previous clip was still
    downloading/sounding, and browsers (Safari especially) drop or
    swallow that second playback. Human flips sounded fine because
    the player taps slowly; Robokob flips on a fixed schedule.

    Root fix, three parts:
    1. preload(): in the web build, the board's clips are fetched
       when the game starts, so flipping a card plays from cache.
    2. play() waits for the player's real "completed" state event
       (with a generous timeout as fallback), not just the nominal
       duration on the server clock. The queue therefore serializes
       actual playback, download lag included.
    3. Callers that flip on a schedule (Robokob) await play(), so
       the second card flips only after the first clip has really
       finished sounding, and cards flip back only after the second
       clip has been heard.
    """

    # Fallback allowance beyond the nominal duration when waiting
    # for the "completed" event: covers web download lag. If the
    # event never arrives (platform quirk), playback still moves on.
    _COMPLETION_TIMEOUT_ALLOWANCE = 4.0

    def __init__(self, page: ft.Page):
        # Kept for the constructor contract; the page is only read
        # (page.web), never touched: mounting the Audio anywhere is
        # what showed the pink box.
        self.page = page
        # Igual que el original: mantener referencias vivas
        self.active_audios: list[fta.Audio] = []
        # Preloaded players (web only), keyed by src.
        self._preloaded: dict[str, fta.Audio] = {}
        # Serializes play() calls into a queue (never drops one).
        self._queue_lock = asyncio.Lock()
        # Clips queued or sounding right now (wait_idle).
        self._pending = 0
        self._idle = asyncio.Event()
        self._idle.set()

    def preload(self, srcs):
        """Fetch the board's clips ahead of time (web build only).

        Creating an fta.Audio with autoplay=False makes the browser
        load the file (setSourceUrl), so the real playback later
        starts from cache instead of downloading mid-turn — the lag
        that swallowed Robokob's second clip on Render. On Android
        the clips are local assets; preloading is unnecessary and
        would only hold native players, so it is skipped there.
        """
        if not getattr(self.page, "web", False):
            return
        preloaded = {}
        for src in dict.fromkeys(s for s in srcs if s):
            try:
                preloaded[src] = fta.Audio(
                    src=src,
                    autoplay=False,
                    volume=1,
                    balance=0,
                )
            except Exception as e:
                print(f"Error precargando audio: {e}")
        # Replacing the dict releases the previous game's players.
        self._preloaded = preloaded

    async def wait_idle(self):
        """Wait until no clip is queued or sounding.

        Used before Robokob's first flip and before resolving a
        pair: the previous clip may still be downloading/sounding
        in the web build when the turn passes.
        """
        await self._idle.wait()

    async def play(self, src: str):
        if not src:
            return
        self._pending += 1
        self._idle.clear()
        try:
            # Queue behind any clip still sounding instead of
            # skipping: a flipped card must always be heard.
            async with self._queue_lock:
                await self._play_one(src)
        finally:
            self._pending -= 1
            if self._pending <= 0:
                self._pending = 0
                self._idle.set()

    async def _play_one(self, src: str):
        completed = asyncio.Event()

        def on_state_change(e):
            try:
                state = getattr(e, "state", None)
                name = getattr(state, "value", state)
                if str(name).lower().endswith("completed"):
                    completed.set()
            except Exception as ex:
                print(f"Error en callback de audio: {ex}")

        try:
            audio = fta.Audio(
                src=src,
                autoplay=True,
                volume=1,
                balance=0,
                on_state_change=on_state_change,
            )
            # Mantener vivo (igual al original); nunca se monta.
            self.active_audios.append(audio)
            if len(self.active_audios) > 10:
                self.active_audios.pop(0)
        except Exception as e:
            print(f"Error creando audio: {e}")
            return
        # Wait for the clip to really finish (download lag included),
        # not just its nominal duration on the server clock.
        timeout = audio_duration(src) + self._COMPLETION_TIMEOUT_ALLOWANCE
        try:
            await asyncio.wait_for(completed.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            pass
