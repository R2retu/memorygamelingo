"""Player entry and My Results dashboard views.

Approved 2026-12-20: first + last name, or Guest. The dashboard
(circles + bars + words to practice) is only for named players.
"""
from __future__ import annotations

import flet as ft

from services.player_stats import clean_name_part, dashboard_values
from shared.theme import Theme


class PlayerEntryView(ft.View):
    def __init__(self, on_named, on_guest, saved_players=None,
                 title="Who is playing?", route="/", on_back=None,
                 initial_error=""):
        super().__init__(route=route, bgcolor=ft.Colors.BLACK, scroll=ft.ScrollMode.AUTO)
        self._on_named = on_named
        self._on_guest = on_guest
        self.saved_players = list(saved_players or [])
        self._title = title
        self._on_back = on_back

        self._banner = ft.Image(
            src="imagesp/banner_home.jpg", width=320, height=138,
            fit=ft.BoxFit.CONTAIN)
        self.first_name = ft.TextField(
            label="First name", width=300, height=64, text_size=20,
            capitalization=ft.TextCapitalization.WORDS,
            color=ft.Colors.WHITE, bgcolor=ft.Colors.GREY_900,
            border_color=Theme.GOLD, focused_border_color=Theme.GOLD)
        self.last_name = ft.TextField(
            label="Last name", width=300, height=64, text_size=20,
            capitalization=ft.TextCapitalization.WORDS,
            color=ft.Colors.WHITE, bgcolor=ft.Colors.GREY_900,
            border_color=Theme.GOLD, focused_border_color=Theme.GOLD)
        self._error = ft.Text(
            initial_error, size=15, color=ft.Colors.RED_200,
            text_align=ft.TextAlign.CENTER)
        self._enter_btn = ft.ElevatedButton(
            "Enter with my name", on_click=lambda _: self._enter(),
            bgcolor=ft.Colors.BLUE, color=ft.Colors.WHITE,
            width=300, height=56)
        self._guest_btn = ft.ElevatedButton(
            "Guest", on_click=lambda _: self._on_guest(),
            bgcolor=ft.Colors.GREY_700, color=ft.Colors.WHITE,
            width=300, height=56)
        # Saved names (Arturo, 2026-12-21): one big button per
        # named player already stored on this device, so nobody
        # has to type their name again.
        self._saved_buttons = []
        for player in self.saved_players:
            first = clean_name_part(player.get("first_name", ""))
            last = clean_name_part(player.get("last_name", ""))
            if not first or not last:
                continue
            self._saved_buttons.append(ft.ElevatedButton(
                f"{first} {last}",
                on_click=(lambda f, l: lambda _: self._on_named(f, l))(first, last),
                bgcolor=Theme.GOLD, color=Theme.GOLD_TEXT,
                width=300, height=56))
        self._back_btn = None
        if on_back is not None:
            self._back_btn = ft.ElevatedButton(
                "Back", on_click=lambda _: on_back(),
                bgcolor=ft.Colors.GREY_800, color=ft.Colors.WHITE,
                width=300, height=52)

        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Container(height=18),
                        self._banner,
                        ft.Container(height=24),
                        ft.Text(self._title, size=28,
                                color=ft.Colors.WHITE,
                                weight=ft.FontWeight.BOLD),
                        ft.Container(height=8),
                        ft.Text(
                            "Choose a saved name, enter a new name to "
                            "save your results.\n"
                            "Guest plays without saving results.",
                            size=16, color=ft.Colors.WHITE70,
                            text_align=ft.TextAlign.CENTER),
                        ft.Container(height=18),
                        *([ft.Text("Saved players", size=18,
                                   color=Theme.GOLD,
                                   weight=ft.FontWeight.BOLD),
                           ft.Container(height=10)]
                          if self._saved_buttons else []),
                        *[control for button in self._saved_buttons
                          for control in (button, ft.Container(height=12))],
                        *([ft.Text("New player", size=18,
                                   color=Theme.GOLD,
                                   weight=ft.FontWeight.BOLD),
                           ft.Container(height=10)]
                          if self._saved_buttons else []),
                        self.first_name,
                        ft.Container(height=14),
                        self.last_name,
                        ft.Container(height=8),
                        self._error,
                        ft.Container(height=10),
                        self._enter_btn,
                        ft.Container(height=14),
                        self._guest_btn,
                        *([ft.Container(height=14), self._back_btn]
                          if self._back_btn is not None else []),
                        ft.Container(height=24),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    expand=True,
                )
            )
        ]

    def _enter(self):
        first = clean_name_part(self.first_name.value)
        last = clean_name_part(self.last_name.value)
        if not first or not last:
            self._error.value = "Please enter your first and last name."
            try:
                self.update()
            except Exception:
                pass
            return
        self._error.value = ""
        self._on_named(first, last)


def _format_time(seconds) -> str:
    if not seconds:
        return "--:--"
    total = int(round(seconds))
    return f"{total // 60}:{total % 60:02d}"


def _circle(value_text: str, percent: int, label: str):
    ring = ft.ProgressRing(
        value=max(0, min(100, percent)) / 100,
        width=104, height=104, stroke_width=11,
        color=Theme.GOLD, bgcolor=ft.Colors.GREY_800)
    center = ft.Container(
        width=104, height=104, alignment=ft.Alignment(0, 0),
        content=ft.Text(value_text, size=21, color=ft.Colors.WHITE,
                        weight=ft.FontWeight.BOLD))
    return ft.Column(
        [
            ft.Stack([ring, center], width=104, height=104),
            ft.Container(height=6),
            ft.Text(label, size=14, color=ft.Colors.WHITE70,
                    text_align=ft.TextAlign.CENTER, width=112),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=0,
    )


class DashboardView(ft.View):
    def __init__(self, player: dict, on_home):
        super().__init__(
            route="/my-results", bgcolor=ft.Colors.BLACK,
            scroll=ft.ScrollMode.AUTO)
        self.player = player
        values = dashboard_values(player)
        self._values = values
        full_name = (
            f"{player.get('first_name', '')} {player.get('last_name', '')}"
        ).strip()

        circles = ft.Row(
            [
                _circle(f"{values['accuracy']}%", values["accuracy"], "Accuracy"),
                _circle(
                    f"{values['wins']}/{values['games']}",
                    round(100 * values["wins"] / values["games"]) if values["games"] else 0,
                    "Wins"),
                _circle(
                    f"{values['learned_percent']}%",
                    values["learned_percent"], "Words learned"),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=10,
            wrap=True,
        )
        self._circles = circles

        recent = values["recent_pairs"]
        if recent:
            bars = []
            labels = []
            for index, pairs in enumerate(recent, start=1):
                height = max(8, round(100 * pairs / 10))
                bars.append(ft.Column(
                    [
                        ft.Text(str(pairs), size=13, color=ft.Colors.WHITE,
                                weight=ft.FontWeight.BOLD),
                        ft.Container(width=34, height=height,
                                     bgcolor=Theme.GOLD, border_radius=5),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    alignment=ft.MainAxisAlignment.END,
                    spacing=3,
                    height=132,
                ))
                labels.append(ft.Text(
                    str(index), size=12, color=ft.Colors.WHITE70,
                    width=34, text_align=ft.TextAlign.CENTER))
            bars_area = ft.Column(
                [
                    ft.Row(bars, alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row(labels, alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
            )
        else:
            bars_area = ft.Text(
                "Play your first game to see your progress.",
                size=16, color=ft.Colors.WHITE70,
                text_align=ft.TextAlign.CENTER)
        self._bars_area = bars_area

        words = values["words_to_practice"]
        if words:
            word_controls = [
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=14, vertical=8),
                    border_radius=999,
                    bgcolor=ft.Colors.GREY_900,
                    border=ft.border.all(1, Theme.GOLD),
                    content=ft.Text(
                        f"{label} · {count} miss{'es' if count != 1 else ''}",
                        size=15, color=ft.Colors.WHITE),
                )
                for label, count in words
            ]
        else:
            word_controls = [ft.Text(
                "No words to practice yet.", size=16,
                color=ft.Colors.WHITE70)]
        self._words_area = ft.Row(
            word_controls, alignment=ft.MainAxisAlignment.CENTER,
            spacing=8, wrap=True)

        self._home_btn = ft.ElevatedButton(
            "Home", on_click=lambda _: on_home(),
            bgcolor=ft.Colors.BLUE, color=ft.Colors.WHITE,
            width=280, height=52)

        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Container(height=14),
                        ft.Image(src="imagesp/banner_home.jpg",
                                 width=280, height=121,
                                 fit=ft.BoxFit.CONTAIN),
                        ft.Container(height=12),
                        ft.Text("My Results", size=30,
                                color=ft.Colors.WHITE,
                                weight=ft.FontWeight.BOLD),
                        ft.Text(
                            f"{full_name} · {values['games']} games played",
                            size=16, color=ft.Colors.WHITE70,
                            text_align=ft.TextAlign.CENTER),
                        ft.Text(
                            f"Best time: {_format_time(values['best_time_seconds'])}",
                            size=16, color=Theme.GOLD,
                            weight=ft.FontWeight.BOLD),
                        ft.Container(height=20),
                        circles,
                        ft.Container(height=24),
                        ft.Text("Pairs found per game", size=19,
                                color=ft.Colors.WHITE,
                                weight=ft.FontWeight.BOLD),
                        ft.Container(height=8),
                        bars_area,
                        ft.Container(height=24),
                        ft.Text("Words to practice", size=19,
                                color=ft.Colors.WHITE,
                                weight=ft.FontWeight.BOLD),
                        ft.Container(height=10),
                        self._words_area,
                        ft.Container(height=28),
                        self._home_btn,
                        ft.Container(height=24),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    expand=True,
                )
            )
        ]
