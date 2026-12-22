"""Player entry and My Results dashboard views.

Approved 2026-12-20: first + last name, or Guest. The dashboard
(circles + bars + words to practice) is only for named players.
"""
from __future__ import annotations

import flet as ft

from services.player_stats import ROBOKOB_CODE, clean_name_part, dashboard_values
from shared.theme import Theme


class PlayerEntryView(ft.View):
    def __init__(self, on_named, on_guest, saved_players=None,
                 title="Who is playing?", route="/", on_back=None,
                 initial_error="", on_code=None):
        super().__init__(route=route, bgcolor=ft.Colors.BLACK, scroll=ft.ScrollMode.AUTO)
        self._on_named = on_named
        self._on_guest = on_guest
        self._on_code = on_code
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
        # Player code (Arturo, 2026-12-22): type the 3-digit
        # code instead of picking from the list. Robokob is 888.
        self.code_field = ft.TextField(
            label="Player code (3 digits)", width=300, height=64,
            text_size=20, keyboard_type=ft.KeyboardType.NUMBER,
            max_length=3,
            color=ft.Colors.WHITE, bgcolor=ft.Colors.GREY_900,
            border_color=Theme.GOLD, focused_border_color=Theme.GOLD)
        self._code_btn = ft.ElevatedButton(
            "Enter code", on_click=lambda _: self._enter_code(),
            bgcolor=Theme.GOLD, color=Theme.GOLD_TEXT,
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
            code = player.get("code") or 0
            label = f"{code} · {first} {last}" if code else f"{first} {last}"
            self._saved_buttons.append(ft.ElevatedButton(
                label,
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
                            "Enter your 3-digit code, choose a saved "
                            "name, or enter a new name to save your "
                            f"results. Robokob is {ROBOKOB_CODE}.\n"
                            "Guest plays without saving results.",
                            size=16, color=ft.Colors.WHITE70,
                            text_align=ft.TextAlign.CENTER),
                        ft.Container(height=18),
                        self.code_field,
                        ft.Container(height=10),
                        self._code_btn,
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

    def _enter_code(self):
        code = str(self.code_field.value or "").strip()
        if len(code) != 3 or not code.isdigit():
            self._error.value = "Enter the 3-digit player code."
            try:
                self.update()
            except Exception:
                pass
            return
        self._error.value = ""
        if self._on_code is not None:
            self._on_code(code)

class PlayersManageView(ft.View):
    """Players CRUD (Arturo, 2026-12-22).

    Create, see, edit and delete saved players. Each person
    has an automatic 3-digit code (101, 102, ...); Robokob
    is 888 and never appears here. Editing keeps the code
    and statistics; deleting asks for confirmation and
    removes the statistics too.
    """

    def __init__(self, players=None, on_add=None, on_rename=None,
                 on_delete=None, on_home=None, message=""):
        super().__init__(route="/players", bgcolor=ft.Colors.BLACK,
                         scroll=ft.ScrollMode.AUTO)
        self.players = list(players or [])
        self._on_add = on_add
        self._on_rename = on_rename
        self._on_delete = on_delete
        self._on_home = on_home
        self._message = message
        self._editing = None        # (first, last, code)
        self._confirm_delete = None  # (first, last, code)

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
            "", size=15, color=ft.Colors.RED_200,
            text_align=ft.TextAlign.CENTER)
        self._save_btn = ft.ElevatedButton(
            "Add player", on_click=lambda _: self._save(),
            bgcolor=ft.Colors.BLUE, color=ft.Colors.WHITE,
            width=300, height=56)
        self._cancel_edit_btn = ft.ElevatedButton(
            "Cancel edit", on_click=lambda _: self._cancel_edit(),
            bgcolor=ft.Colors.GREY_700, color=ft.Colors.WHITE,
            width=300, height=52)
        self._home_btn = ft.ElevatedButton(
            "Back", on_click=lambda _: self._on_home and self._on_home(),
            bgcolor=ft.Colors.GREY_800, color=ft.Colors.WHITE,
            width=300, height=52)
        self._refresh()

    def _player_rows(self):
        rows = []
        self._edit_buttons = []
        self._delete_buttons = []
        if not self.players:
            rows.append(ft.Text(
                "No saved players yet. Add the first one above.",
                size=16, color=ft.Colors.WHITE70,
                text_align=ft.TextAlign.CENTER))
            return rows
        for player in self.players:
            first = clean_name_part(player.get("first_name", ""))
            last = clean_name_part(player.get("last_name", ""))
            if not first or not last:
                continue
            code = player.get("code") or 0
            games = player.get("games", 0)
            edit_btn = ft.ElevatedButton(
                "Edit",
                on_click=(lambda f, l, c: lambda _: self._start_edit(f, l, c))(
                    first, last, code),
                bgcolor=Theme.GOLD, color=Theme.GOLD_TEXT,
                width=92, height=48)
            delete_btn = ft.ElevatedButton(
                "Delete",
                on_click=(lambda f, l, c: lambda _: self._ask_delete(f, l, c))(
                    first, last, code),
                bgcolor=ft.Colors.RED, color=ft.Colors.WHITE,
                width=92, height=48)
            self._edit_buttons.append(edit_btn)
            self._delete_buttons.append(delete_btn)
            rows.append(ft.Column(
                [
                    ft.Text(
                        f"{code} · {first} {last} · {games} games",
                        size=18, color=ft.Colors.WHITE,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER),
                    ft.Container(height=6),
                    ft.Row([edit_btn, delete_btn],
                           alignment=ft.MainAxisAlignment.CENTER,
                           spacing=10),
                    ft.Container(height=16),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0))
        return rows

    def _refresh(self):
        controls = [
            ft.Container(height=18),
            ft.Image(src="imagesp/banner_home.jpg", width=320,
                     height=138, fit=ft.BoxFit.CONTAIN),
            ft.Container(height=16),
            ft.Text("Players", size=28, color=ft.Colors.WHITE,
                    weight=ft.FontWeight.BOLD),
            ft.Container(height=8),
            ft.Text(
                "Add, edit or delete saved players. Each player "
                f"gets a 3-digit code. Robokob is {ROBOKOB_CODE}.",
                size=16, color=ft.Colors.WHITE70,
                text_align=ft.TextAlign.CENTER),
            ft.Container(height=14),
        ]
        if self._message:
            controls += [
                ft.Text(self._message, size=16, color=Theme.GOLD,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER),
                ft.Container(height=12),
            ]
        if self._editing:
            first, last, code = self._editing
            controls += [
                ft.Text(f"Editing {code} · {first} {last}",
                        size=18, color=Theme.GOLD,
                        weight=ft.FontWeight.BOLD),
                ft.Container(height=10),
            ]
            self._save_btn.text = "Save changes"
        else:
            self._save_btn.text = "Add player"
        controls += [
            self.first_name,
            ft.Container(height=12),
            self.last_name,
            ft.Container(height=8),
            self._error,
            ft.Container(height=10),
            self._save_btn,
        ]
        if self._editing:
            controls += [ft.Container(height=10), self._cancel_edit_btn]
        controls += [
            ft.Container(height=22),
            ft.Text("Saved players", size=18, color=Theme.GOLD,
                    weight=ft.FontWeight.BOLD),
            ft.Container(height=12),
        ]
        if self._confirm_delete:
            first, last, code = self._confirm_delete
            self._confirm_delete_btn = ft.ElevatedButton(
                "Yes, delete",
                on_click=lambda _: self._do_delete(),
                bgcolor=ft.Colors.RED, color=ft.Colors.WHITE,
                width=190, height=52)
            self._cancel_delete_btn = ft.ElevatedButton(
                "Cancel",
                on_click=lambda _: self._cancel_delete(),
                bgcolor=ft.Colors.GREY_700, color=ft.Colors.WHITE,
                width=130, height=52)
            controls += [
                ft.Text(
                    f"Delete {code} · {first} {last} and their "
                    "statistics?",
                    size=17, color=ft.Colors.RED_200,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER),
                ft.Container(height=10),
                ft.Row([self._confirm_delete_btn,
                        self._cancel_delete_btn],
                       alignment=ft.MainAxisAlignment.CENTER,
                       spacing=10),
                ft.Container(height=18),
            ]
        controls += self._player_rows()
        controls += [
            ft.Container(height=8),
            self._home_btn,
            ft.Container(height=24),
        ]
        self.controls = [
            ft.SafeArea(ft.Column(
                controls,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0, expand=True))]

    def _update(self):
        self._refresh()
        try:
            self.update()
        except Exception:
            pass

    def _save(self):
        first = clean_name_part(self.first_name.value)
        last = clean_name_part(self.last_name.value)
        if not first or not last:
            self._error.value = "Please enter the first and last name."
            self._update()
            return
        self._error.value = ""
        if self._editing:
            old_first, old_last, _code = self._editing
            if self._on_rename is not None:
                self._on_rename(old_first, old_last, first, last)
        elif self._on_add is not None:
            self._on_add(first, last)

    def _start_edit(self, first, last, code):
        self._editing = (first, last, code)
        self._confirm_delete = None
        self.first_name.value = first
        self.last_name.value = last
        self._error.value = ""
        self._update()

    def _cancel_edit(self):
        self._editing = None
        self.first_name.value = ""
        self.last_name.value = ""
        self._error.value = ""
        self._update()

    def _ask_delete(self, first, last, code):
        self._confirm_delete = (first, last, code)
        self._update()

    def _cancel_delete(self):
        self._confirm_delete = None
        self._update()

    def _do_delete(self):
        if not self._confirm_delete:
            return
        first, last, _code = self._confirm_delete
        self._confirm_delete = None
        if self._on_delete is not None:
            self._on_delete(first, last)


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
