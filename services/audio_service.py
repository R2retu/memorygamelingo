import asyncio

import flet as ft
import flet_audio as fta

from shared.language import audio_duration


class AudioService:
    """Plays the spoken clips, one at a time, never overlapping,
    and never silently dropping one.

    TECH_GUIDE §6: an fta.Audio added to page.overlay renders as a
    pink "Unknown control: Audio" box — on mobile AND in the web
    build (verified headless Chromium, 2026-12-16). Never mount it
    there, on any platform. In Flet 0.82 fta.Audio is an
    ft.Service; creating it registers it with the session, and
    the official pattern attaches it to page.services.

    Web history (2026-12-16): on Render/Safari/Chrome Robokob's
    second card flipped in silence, sometimes both. The clips are
    downloaded over the network in the web build, so a clip starts
    sounding late — after the server-side clock thought it was
    done. Timing playback by nominal duration desynchronized and
    the next clip got swallowed. Fix: preload the board's clips
    at game start, queue clips instead of dropping them, wait
    for each clip's real "completed" event, and let Robokob
    await play() so the second card flips only after the first
    clip has really finished. That fixed Chrome on Windows.

    Safari follow-up (2026-12-16, same day): on iPhone Safari
    Robokob's second voice still did not sound, while the
    human's clips and Robokob's first did. That is iOS's gesture
    rule: a media element may only play if it was unlocked by a
    user gesture (or the tap's transient activation is still
    alive). A brand-new player per clip is born locked; by
    Robokob's second flip the human's last tap is seconds old
    and Safari blocks it. Chrome is lenient once the page has
    been interacted with, which is why Windows sounded fine.

    A single reusable player changing src does NOT solve it with
    flet-audio 0.82.2 — verified in headless Chromium: created
    with src=None its play() invoke hangs; changing src makes
    the client build a NEW media element anyway (new element,
    locked again), and src+autoplay updates load but never play.

    What does work, also verified headless: one player per board
    clip, created with its src at game start, attached to
    page.services, ReleaseMode.STOP so its element persists.
    Right after preload — inside the Start tap's activation
    window — every player is unlocked by playing it muted and
    pausing/seeking back to zero. An element that has played
    once may play again at any time on iOS, so Robokob's
    scheduled flips reuse those unlocked elements. Real playback
    sets volume back to 1 and calls play() on the clip's own
    player; the same player replays for the matching card.

    Android keeps the proven one-player-per-clip autoplay
    pattern; it has no gesture restriction and local assets.
    """

    # Fallback allowance beyond the nominal duration when waiting
    # for the "completed" event: covers web download lag. If the
    # event never arrives (platform quirk), playback still moves on.
    _COMPLETION_TIMEOUT_ALLOWANCE = 4.0
    # Guard for play/pause/seek invokes so a platform hang falls
    # back instead of stalling the game.
    _INVOKE_TIMEOUT = 3.0

    def __init__(self, page: ft.Page):
        self.page = page
        # Igual que el original: mantener referencias vivas
        self.active_audios: list[fta.Audio] = []
        # Web only: one unlocked player per board clip, by src.
        self._preloaded: dict[str, fta.Audio] = {}
        # Completion event/src of the clip sounding right now
        # (web pool players share one state-change handler).
        self._current_completed: asyncio.Event | None = None
        self._current_src: str | None = None
        self._unlock_task: asyncio.Task | None = None
        # Serializes play() calls into a queue (never drops one).
        self._queue_lock = asyncio.Lock()
        # Clips queued or sounding right now (wait_idle).
        self._pending = 0
        self._idle = asyncio.Event()
        self._idle.set()

    # -- web pool -------------------------------------------------

    def preload(self, srcs):
        """Create + unlock the board's clip players (web only).

        Called from start_game, inside the Start tap's call
        chain: creating each fta.Audio with its src makes the
        browser fetch the file, and the unlock pass below plays
        each element muted within the tap's activation window so
        iOS lets it play later without a gesture. On Android the
        clips are local assets; this is skipped there.
        """
        if not getattr(self.page, "web", False):
            return
        preloaded = {}
        for src in dict.fromkeys(s for s in srcs if s):
            try:
                preloaded[src] = fta.Audio(
                    src=src,
                    autoplay=False,
                    # Muted until real playback: the unlock pass
                    # must not be heard.
                    volume=0,
                    balance=0,
                    # STOP, not RELEASE: keep the unlocked element
                    # and its buffered data for the real play.
                    release_mode=fta.ReleaseMode.STOP,
                    on_state_change=self._on_web_state_change,
                )
            except Exception as e:
                print(f"Error precargando audio: {e}")
        # Replacing the dict releases the previous game's players.
        self._preloaded = preloaded
        self._attach_web_players()
        # Unlock in the background; the human's first flip is
        # seconds away and the queue keeps order regardless.
        try:
            self._unlock_task = asyncio.get_running_loop().create_task(
                self._unlock_web_players(list(preloaded.values())))
        except RuntimeError:
            pass

    def _attach_web_players(self):
        """Attach pool players to the current view's services.

        page.services belongs to the current view and routes
        replace views (home -> game -> results), so re-attach on
        every use if the view changed under us; an unattached
        player's play() invoke hangs (verified headless).
        """
        services = getattr(self.page, "services", None)
        if services is None:
            return
        changed = False
        for player in self._preloaded.values():
            if player not in services:
                services.append(player)
                changed = True
        if changed:
            self.page.update()

    async def _unlock_web_players(self, players):
        """Play each element muted once so iOS unlocks it."""
        self._attach_web_players()
        for player in players:
            try:
                # Short guards: one slow invoke must not delay
                # the human's first flip (seen headless: a pause
                # invoke hanging the full timeout).
                await asyncio.wait_for(player.play(), timeout=0.8)
                await asyncio.wait_for(player.pause(), timeout=0.8)
                await asyncio.wait_for(player.seek(0), timeout=0.8)
            except Exception as e:
                print(f"Error desbloqueando audio web: {e}")

    def _on_web_state_change(self, e):
        try:
            state = getattr(e, "state", None)
            name = getattr(state, "value", state)
            if str(name).lower().endswith("completed"):
                # Only the clip really sounding counts; unlock
                # passes pause long before completing.
                if self._current_completed is not None:
                    self._current_completed.set()
        except Exception as ex:
            print(f"Error en callback de audio: {ex}")

    async def _play_one_web(self, src: str):
        player = self._preloaded.get(src)
        if player is None:
            # Not on this board (should not happen): fresh
            # autoplay player, the pre-pool web pattern.
            await self._play_one_fresh(src)
            return
        # Never let the muted unlock pass touch a player that is
        # about to sound for real.
        if self._unlock_task is not None and not self._unlock_task.done():
            try:
                await asyncio.wait_for(
                    asyncio.shield(self._unlock_task), timeout=2.0)
            except Exception:
                pass
        completed = asyncio.Event()
        self._current_completed = completed
        self._current_src = src
        try:
            self._attach_web_players()
            player.volume = 1
            self.page.update()
            await asyncio.wait_for(
                player.play(), timeout=self._INVOKE_TIMEOUT)
        except Exception as e:
            # Never regress Chrome: if the pool player fails for
            # any platform reason, fall back to a fresh autoplay
            # player for this clip.
            print(f"Error con reproductor web precargado: {e}")
            self._current_completed = None
            self._current_src = None
            await self._play_one_fresh(src)
            return
        timeout = audio_duration(src) + self._COMPLETION_TIMEOUT_ALLOWANCE
        try:
            await asyncio.wait_for(completed.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            pass
        finally:
            if self._current_completed is completed:
                self._current_completed = None
                self._current_src = None

    # -- shared queue ---------------------------------------------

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
                if getattr(self.page, "web", False):
                    await self._play_one_web(src)
                else:
                    await self._play_one_fresh(src)
        finally:
            self._pending -= 1
            if self._pending <= 0:
                self._pending = 0
                self._idle.set()

    async def _play_one_fresh(self, src: str):
        """One new autoplay player per clip (Android + fallback)."""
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
        # Wait for the clip to really finish (download lag
        # included), not just its nominal duration.
        timeout = audio_duration(src) + self._COMPLETION_TIMEOUT_ALLOWANCE
        try:
            await asyncio.wait_for(completed.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            pass
