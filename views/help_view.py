"""Talking Help view (Arturo, 2026-12-22).

One step at a time: big figure, short text, and a female voice
explaining how to play in the chosen language. Tap Next to
advance (the voice speaks each step), Back/Close to leave at
any moment. No store, no medical promises.
"""

import flet as ft

from shared.help_content import HELP_STEPS, HELP_UI, help_audio_path
from shared.theme import Theme


class HelpView(ft.View):
    def __init__(self, language="en", on_play=None, on_home=None):
        super().__init__(route="/help", bgcolor=ft.Colors.BLACK,
                         scroll=ft.ScrollMode.AUTO)
        self.language = language if language in HELP_UI else "en"
        self._on_play = on_play
        self._on_home = on_home
        self.step = 0
        ui = HELP_UI[self.language]

        self._image = ft.Image(src="", width=320, height=240,
                               fit=ft.BoxFit.CONTAIN)
        self._text = ft.Text("", size=20, color=ft.Colors.WHITE,
                             text_align=ft.TextAlign.CENTER, width=340)
        self._counter = ft.Text("", size=14, color=Theme.GOLD,
                                weight=ft.FontWeight.BOLD)

        def speak():
            if self._on_play is not None:
                self._on_play(help_audio_path(self.language, self.step))

        def show(step):
            self.step = max(0, min(step, len(HELP_STEPS) - 1))
            image, texts = HELP_STEPS[self.step]
            self._image.src = image
            self._text.value = texts[self.language]
            self._counter.value = f"{self.step + 1} / {len(HELP_STEPS)}"
            self._back_btn.visible = self.step > 0
            self._next_btn.text = (
                ui["done"] if self.step == len(HELP_STEPS) - 1
                else ui["next"])
            try:
                self.update()
            except Exception:
                pass
            speak()

        def next_click(_):
            if self.step >= len(HELP_STEPS) - 1:
                if self._on_home is not None:
                    self._on_home()
                return
            show(self.step + 1)

        def back_click(_):
            show(self.step - 1)

        def close_click(_):
            if self._on_home is not None:
                self._on_home()

        self._back_btn = ft.ElevatedButton(
            ui["back"], on_click=back_click,
            bgcolor=ft.Colors.GREY_800, color=ft.Colors.WHITE,
            width=130, height=48)
        self._next_btn = ft.ElevatedButton(
            ui["next"], on_click=next_click,
            bgcolor=ft.Colors.BLUE, color=ft.Colors.WHITE,
            width=170, height=48)
        again_btn = ft.ElevatedButton(
            "🔊 " + ui["again"], on_click=lambda _: speak(),
            bgcolor=Theme.GOLD, color=Theme.GOLD_TEXT,
            width=220, height=44)

        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Row(
                            [ft.Text(ui["title"], size=28,
                                     color=ft.Colors.WHITE,
                                     weight=ft.FontWeight.BOLD),
                             ft.IconButton(
                                 icon=ft.Icons.CLOSE,
                                 icon_color=ft.Colors.WHITE,
                                 tooltip="Close",
                                 on_click=close_click)],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            width=360,
                        ),
                        self._counter,
                        ft.Container(height=10),
                        self._image,
                        ft.Container(height=16),
                        self._text,
                        ft.Container(height=20),
                        again_btn,
                        ft.Container(height=14),
                        ft.Row([self._back_btn, self._next_btn],
                               alignment=ft.MainAxisAlignment.CENTER,
                               spacing=14),
                        ft.Container(height=16),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                )
            )
        ]
        # Fill step 1 without speaking yet: app.py speaks it
        # inside the Help tap's activation window.
        image, texts = HELP_STEPS[0]
        self._image.src = image
        self._text.value = texts[self.language]
        self._counter.value = f"1 / {len(HELP_STEPS)}"
        self._back_btn.visible = False
