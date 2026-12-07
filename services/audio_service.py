import asyncio

import flet as ft
import flet_audio as fta


class AudioService:
    """Plays the spoken animal clips, one at a time, never overlapping.

    Rule: a new sound always stops the previous one first (TECH_GUIDE §6:
    "stop previous before play"). The Robokob gap is duration-aware, so in
    normal play each clip finishes before the next one starts; the stop
    below is the safety net for fast human flips.

    Like the original, live references are kept so the player is not
    garbage-collected while it sounds. New players are also added to
    page.overlay, which is the standard Flet mount point for Audio and
    lets pause()/release() reach the player.
    """

    def __init__(self, page: ft.Page):
        self.page = page
        # Igual que el original: mantener referencias vivas
        self.active_audios: list[fta.Audio] = []
        self._lock = asyncio.Lock()

    async def stop_all(self):
        """Stop every sound that is still playing and drop its reference."""
        for audio in self.active_audios:
            try:
                await audio.pause()
            except Exception:
                pass
            try:
                await audio.release()
            except Exception:
                pass
            try:
                if audio in self.page.overlay:
                    self.page.overlay.remove(audio)
            except Exception:
                pass
        self.active_audios.clear()
        try:
            self.page.update()
        except Exception:
            pass

    async def play(self, src: str):
        if not src:
            return
        # Serialize: two concurrent play() calls can never both pass the
        # stop step and then overlap.
        async with self._lock:
            try:
                await self.stop_all()
            except Exception as e:
                print(f"Error deteniendo audio: {e}")

            try:
                audio = fta.Audio(
                    src=src,
                    autoplay=True,
                    volume=1,
                    balance=0,
                    on_state_change=self._on_audio_state_changed,
                )

                # Mantener vivo (igual al original)
                self.active_audios.append(audio)
                try:
                    self.page.overlay.append(audio)
                    self.page.update()
                except Exception:
                    pass
            except Exception as e:
                print(f"Error creando audio: {e}")

    def _on_audio_state_changed(self, e):
        # callback vacío como el original (evita errores)
        try:
            pass
        except Exception as ex:
            print(f"Error en callback de audio: {ex}")
