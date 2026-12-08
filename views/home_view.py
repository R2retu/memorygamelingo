import random

import flet as ft

from shared.language import LANGUAGES
from shared.theme import Theme

TOPIC_IMAGES = [
    ("parrot", "imagesp/parrot.png"),
    ("dolphin", "imagesp/dolphin.png"),
    ("panda", "imagesp/panda.png"),
    ("turtles", "imagesp/turtles.png"),
    ("hummingbird", "imagesp/hummingbird.png"),
    ("rabbit", "imagesp/rabbit.png"),
    ("duck", "imagesp/duck.png"),
    ("eagle", "imagesp/eagle.png"),
    ("cat", "imagesp/cat.png"),
    ("leopard", "imagesp/leopard.png"),
]

DIFFICULTIES = [
    ("Easy", "1"),
    ("Medium", "2"),
    ("Hard", "3"),
]


class HomeView(ft.View):
    def __init__(self, on_start, on_exit):
        super().__init__(route="/", bgcolor=ft.Colors.BLACK, scroll=ft.ScrollMode.AUTO)

        self._on_start = on_start
        self._on_exit = on_exit

        self.difficulty = "1"
        self.language = "en"

        # topic pagination (4 per page)
        self.page_start = 0
        self.page_size = 4

        self.selected_index = 0
        self.selected_topic_key = TOPIC_IMAGES[self.selected_index][0]

        # --------- helpers ----------
        def start_click(_):
            self._on_start(self.difficulty, self.language)

        def _set_dialog_open(v: bool):
            try:
                if self.page.dialog:
                    self.page.dialog.open = v
                    self.page.update()
            except Exception:
                pass

        def help_click(_):
            self.page.dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Help", weight=ft.FontWeight.BOLD),
                content=ft.Text(
                    "• Choose a language and difficulty\n"
                    "• Find the pairs\n"
                    "• If you miss, Robokob plays"
                ),
                actions=[ft.TextButton("Close", on_click=lambda __: _set_dialog_open(False))],
            )
            self.page.dialog.open = True
            self.page.update()

        # --------- pill selectors (language + difficulty) ----------
        # Compact pills (30 px high) so the whole home fits on one
        # phone screen without scrolling.
        def pill(label: str, value: str, active: bool, on_pick, width: int = 86):
            txt = ft.Text(
                label,
                color=Theme.GOLD_TEXT if active else ft.Colors.WHITE,
                size=12,
                weight=ft.FontWeight.BOLD,
            )
            box = ft.Container(
                width=width,
                height=30,
                alignment=ft.Alignment(0, 0),
                border_radius=15,
                # Selected pill: gold like the "Smart Choices" letters
                bgcolor=Theme.GOLD if active else ft.Colors.GREY_800,
                border=ft.border.all(1, ft.Colors.WHITE24),
                content=txt,
                on_click=lambda _: on_pick(value),
            )
            return box, txt

        self._lang_pills = {}
        self._diff_pills = {}

        def refresh_pills(pills, current):
            for value, (box, txt) in pills.items():
                active = (value == current)
                box.bgcolor = Theme.GOLD if active else ft.Colors.GREY_800
                txt.color = Theme.GOLD_TEXT if active else ft.Colors.WHITE

        def set_language(v: str):
            self.language = v
            refresh_pills(self._lang_pills, v)
            try:
                self.update()
            except Exception:
                pass

        def set_difficulty(v: str):
            self.difficulty = v
            refresh_pills(self._diff_pills, v)
            try:
                self.update()
            except Exception:
                pass

        for code, label in LANGUAGES:
            self._lang_pills[code] = pill(label, code, code == self.language, set_language)
        for label, value in DIFFICULTIES:
            self._diff_pills[value] = pill(label, value, value == self.difficulty, set_difficulty)

        lang_row = ft.Row(
            [box for box, _ in self._lang_pills.values()],
            alignment=ft.MainAxisAlignment.CENTER, spacing=8, wrap=True,
        )
        diff_row = ft.Row(
            [box for box, _ in self._diff_pills.values()],
            alignment=ft.MainAxisAlignment.CENTER, spacing=8, wrap=True,
        )
        self._diff_row = diff_row

        # --------- decorative animals (Arturo, 2026-12-08) ----------
        # Two rows of three animal figures between the difficulty
        # buttons and Start: 6 picked at random (no repeats) from
        # the 10 animals in assets/imagesp/. Purely decorative (no
        # on_click). HomeView is rebuilt on every route render, so
        # the pick is re-rolled each time page 1 is shown.
        picked = random.sample(TOPIC_IMAGES, 6)
        self._animal_images = [
            ft.Image(src=src, width=56, height=56, fit="contain")
            for _key, src in picked
        ]
        self._animal_rows = [
            ft.Row(
                self._animal_images[0:3],
                alignment=ft.MainAxisAlignment.CENTER, spacing=10,
            ),
            ft.Row(
                self._animal_images[3:6],
                alignment=ft.MainAxisAlignment.CENTER, spacing=10,
            ),
        ]

        # --------- topics (4 per page) ----------
        selected_text = ft.Text(
            f"Selected topic: {self.selected_topic_key.capitalize()}",
            color=ft.Colors.WHITE70,
            size=11,
        )

        topics_row = ft.Row(spacing=6, alignment=ft.MainAxisAlignment.CENTER)

        def make_topic_tile(idx: int, key: str, img_src: str):
            label = ft.Text(key.capitalize(), color=ft.Colors.WHITE70, size=9)
            img = ft.Image(src=img_src, width=30, height=30, fit="contain")
            selected = (idx == self.selected_index)

            return ft.Container(
                width=54,
                padding=4,
                border_radius=12,
                bgcolor=ft.Colors.GREY_900,
                border=ft.border.all(2, ft.Colors.GREEN if selected else ft.Colors.WHITE24),
                content=ft.Column([img, label], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=3),
                on_click=lambda _: select_topic(idx),
            )

        def rebuild_topics_page():
            topics_row.controls.clear()
            end = min(len(TOPIC_IMAGES), self.page_start + self.page_size)
            for i in range(self.page_start, end):
                k, src = TOPIC_IMAGES[i]
                topics_row.controls.append(make_topic_tile(i, k, src))

            while len(topics_row.controls) < self.page_size:
                topics_row.controls.append(ft.Container(width=54, height=54))

        def select_topic(i: int):
            self.selected_index = i
            self.selected_topic_key = TOPIC_IMAGES[i][0]
            selected_text.value = f"Selected topic: {self.selected_topic_key.capitalize()}"
            rebuild_topics_page()
            try:
                self.update()
            except Exception:
                pass

        def prev_page(_):
            self.page_start = max(0, self.page_start - self.page_size)
            if not (self.page_start <= self.selected_index < self.page_start + self.page_size):
                select_topic(self.page_start)
            else:
                rebuild_topics_page()
                self.update()

        def next_page(_):
            max_start = max(0, len(TOPIC_IMAGES) - self.page_size)
            self.page_start = min(max_start, self.page_start + self.page_size)
            if not (self.page_start <= self.selected_index < self.page_start + self.page_size):
                select_topic(self.page_start)
            else:
                rebuild_topics_page()
                self.update()

        arrow_left = ft.IconButton(
            icon=ft.Icons.CHEVRON_LEFT,
            icon_size=20,
            icon_color=ft.Colors.WHITE,
            tooltip="Previous",
            on_click=prev_page,
        )
        arrow_right = ft.IconButton(
            icon=ft.Icons.CHEVRON_RIGHT,
            icon_size=20,
            icon_color=ft.Colors.WHITE,
            tooltip="Next",
            on_click=next_page,
        )

        rebuild_topics_page()

        carousel = ft.Row(
            [arrow_left, topics_row, arrow_right],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0,
        )

        # --------- UI ----------
        # Real banner image sent by Arturo ("Smart Choices by Olga Lucia",
        # #WalmartPartner). 1892x635 (~3:1). Shown at 288x96 (same
        # ratio) so the home stays compact and fits without scrolling
        # even with the EXIT circle below (2026-12-08, ronda 3).
        banner = ft.Image(
            src="images/banner.jpg",
            width=288,
            height=96,
            fit="cover",
            border_radius=ft.border_radius.all(16),
        )

        title = ft.Text(
            "Memory Game",
            size=18,
            color=ft.Colors.WHITE,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )

        lang_title = ft.Text("Language", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)
        diff_title = ft.Text("Difficulty", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)
        # NOTE: the topic selector (tiles, pagination, selected_text
        # above) is kept in code for a future version, but it is no
        # longer shown on the home screen (Arturo, 2026-12-08). The
        # game plays with the default topic as before.

        start_btn = ft.ElevatedButton(
            "Start",
            on_click=start_click,
            bgcolor=ft.Colors.BLUE,
            color=ft.Colors.WHITE,
            width=260,
            height=40,
        )
        self._start_btn = start_btn

        # on_exit is the synchronous services.app_exit.exit_app
        # (see app.py: do_exit). It must stay synchronous: an async
        # handler here would await page.window.close(), which hangs
        # forever on Android because the mobile client never answers
        # it, and the app would never close.
        def exit_click(_):
            self._on_exit()

        # EXIT circle, same as the results page (Arturo, 2026-12-08
        # ronda 3): round, soft red, white bold EXIT, centered.
        exit_circle = ft.Container(
            width=72,
            height=72,
            border_radius=36,
            bgcolor=ft.Colors.RED_300,  # soft red
            alignment=ft.Alignment(0, 0),
            content=ft.Text(
                "EXIT",
                size=16,
                color=ft.Colors.WHITE,
                weight=ft.FontWeight.BOLD,
            ),
            on_click=exit_click,
        )
        self._exit_circle = exit_circle

        # Help button only (the "El Rincón de Olga Lucia" line was
        # removed from this screen on 2026-12-08).
        footer = ft.Row(
            [
                ft.IconButton(
                    icon=ft.Icons.HELP_OUTLINE,
                    icon_color=ft.Colors.WHITE,
                    tooltip="Help",
                    on_click=help_click,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=10,
        )

        # Compact vertical rhythm (small spacers) so the whole home
        # fits in one phone screen with no scroll (~590px fixed).
        # Banner, title, language, difficulty, decorative animals,
        # Start, EXIT circle and help. (Subtitle, topic selector and
        # the "El Rincón de Olga Lucia" line were removed on
        # 2026-12-08; the expanding spacer below absorbs the freed
        # space and keeps the EXIT circle + help at the bottom. The
        # animals shrank 64->56px and the banner 300x100->288x96 in
        # ronda 3 to make room for the EXIT circle and the space
        # before Start.)
        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Container(height=6),
                        banner,
                        ft.Container(height=6),
                        title,

                        ft.Container(height=10),
                        lang_title,
                        ft.Container(height=4),
                        lang_row,

                        # Air between the language and difficulty sections
                        ft.Container(height=12),
                        diff_title,
                        ft.Container(height=4),
                        diff_row,

                        # Decorative animals: two rows of three,
                        # between Difficulty and Start
                        ft.Container(height=10),
                        self._animal_rows[0],
                        ft.Container(height=6),
                        self._animal_rows[1],
                        # Open space between the figures and Start
                        # (Arturo, 2026-12-08 ronda 3)
                        ft.Container(height=30),
                        start_btn,

                        # Air between Start and the EXIT circle
                        # (guaranteed even when the expanding spacer
                        # below collapses).
                        ft.Container(height=10),

                        ft.Container(expand=True),

                        exit_circle,
                        ft.Container(height=6),
                        footer,
                        ft.Container(height=6),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    alignment=ft.MainAxisAlignment.START,
                    spacing=0,
                    expand=True,
                )
            )
        ]

        set_language("en")
        set_difficulty("1")
