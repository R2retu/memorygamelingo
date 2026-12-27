import random

import flet as ft

from shared.language import (
    LANGUAGES,
    TOPICS,
    TOPICS_BY_DIFFICULTY,
    TOPIC_STARS,
    first_active_topic,
    image_path_for,
    topic_active,
)
from shared.theme import Theme

# Decorative figures per topic (6 of the topic's pool, picked at
# random each time page 1 is shown or the topic changes).
TOPIC_IMAGES = {
    topic: [(key, image_path_for(topic, key)) for key in data["items"]]
    for topic, data in TOPICS.items()
}

DIFFICULTIES = [
    ("Easy", "1"),
    ("Medium", "2"),
    ("Hard", "3"),
]


class HomeView(ft.View):
    def __init__(self, on_start, on_exit, player_name="", on_my_results=None,
                 game_mode="robokob", on_mode_change=None, on_help=None,
                 on_players=None):
        super().__init__(route="/", bgcolor=ft.Colors.BLACK, scroll=ft.ScrollMode.AUTO)

        self._on_start = on_start
        self._on_exit = on_exit
        self.player_name = player_name
        self._on_my_results = on_my_results
        self._on_mode_change = on_mode_change
        self.game_mode = game_mode if game_mode in ("robokob", "two_players") else "robokob"

        self.difficulty = "1"
        self.language = "en"
        self.topic = "animals"

        # --------- helpers ----------
        def start_click(_):
            self._on_start(self.difficulty, self.language, self.topic)

        def _set_dialog_open(v: bool):
            try:
                if self.page.dialog:
                    self.page.dialog.open = v
                    self.page.update()
            except Exception:
                pass

        def help_click(_):
            # Talking Help (2026-12-22): voice + big figure per
            # step, in the language chosen on this page.
            if on_help is not None:
                on_help(self.language)
                return
            self.page.dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Help", weight=ft.FontWeight.BOLD),
                content=ft.Text(
                    "• Choose a topic, language and difficulty\n"
                    "• Find the pairs\n"
                    "• If you miss, Robokob plays\n"
                    "• 2 Players: take turns on this device"
                ),
                actions=[ft.TextButton("Close", on_click=lambda __: _set_dialog_open(False))],
            )
            self.page.dialog.open = True
            self.page.update()

        # --------- pill selectors (language + difficulty) ----------
        # Compact pills (30 px high) so the whole home fits on one
        # phone screen without scrolling.
        def pill(label: str, value: str, active: bool, on_pick, width: int = 86,
                 stars: int = 0):
            # 2026-12-11 (Arturo): the "Home" topic pill is always light
            # green, distinct from the gold of a selected pill.
            is_home = (value == "home")
            txt = ft.Text(
                label,
                color=ft.Colors.GREEN_900 if is_home else (Theme.GOLD_TEXT if active else ft.Colors.WHITE),
                size=12,
                weight=ft.FontWeight.BOLD,
            )
            content = txt
            if stars:
                # Phrase-difficulty stars (Arturo, 2026-12-27):
                # small gold stars on a dark translucent badge
                # in the pill's top-left corner.
                badge = ft.Container(
                    left=3,
                    top=3,
                    bgcolor=ft.Colors.with_opacity(0.55, ft.Colors.BLACK),
                    border_radius=8,
                    padding=ft.padding.symmetric(horizontal=4, vertical=1),
                    content=ft.Text(
                        "★" * stars, color=Theme.GOLD, size=8,
                        weight=ft.FontWeight.BOLD,
                    ),
                )
                content = ft.Stack(
                    [
                        ft.Container(
                            content=txt, width=width, height=30,
                            alignment=ft.Alignment(0, 0),
                        ),
                        badge,
                    ],
                    width=width,
                    height=30,
                )
            box = ft.Container(
                width=width,
                height=30,
                alignment=ft.Alignment(0, 0),
                border_radius=15,
                # Selected pill: gold like the "Smart Choices" letters
                bgcolor=ft.Colors.GREEN_200 if is_home else (Theme.GOLD if active else ft.Colors.GREY_800),
                border=ft.border.all(1, ft.Colors.WHITE24),
                content=content,
                on_click=lambda _: on_pick(value),
            )
            return box, txt

        self._lang_pills = {}
        self._mode_pills = {}
        self._diff_pills = {}
        self._topic_pills = {}

        def refresh_pills(pills, current):
            for value, (box, txt) in pills.items():
                if value == "home":
                    box.bgcolor = ft.Colors.GREEN_200
                    txt.color = ft.Colors.GREEN_900
                    continue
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

        def refresh_topic_pills():
            # Every topic is playable at every level (Arturo,
            # 2026-12-27): difficulty only changes Robokob's
            # memory, and phrase difficulty is shown with
            # stars on each pill. Nothing is greyed out.
            for value, (box, txt) in self._topic_pills.items():
                box.opacity = 1.0
                if value == "home":
                    box.bgcolor = ft.Colors.GREEN_200
                    txt.color = ft.Colors.GREEN_900
                    continue
                active = (value == self.topic)
                box.bgcolor = Theme.GOLD if active else ft.Colors.GREY_800
                txt.color = Theme.GOLD_TEXT if active else ft.Colors.WHITE

        def ensure_valid_topic():
            # All topics stay valid at every difficulty; this
            # only refreshes the pills after a mode change.
            vs_robokob = (self.game_mode == "robokob")
            if not topic_active(self.topic, self.difficulty, vs_robokob):
                self.topic = first_active_topic(self.difficulty, vs_robokob)
                try:
                    refresh_figures()
                except Exception:
                    pass
            refresh_topic_pills()

        def set_mode(v: str, notify=True):
            self.game_mode = v
            refresh_pills(self._mode_pills, v)
            ensure_valid_topic()
            # Difficulty only controls Robokob; hide it in
            # 2-player mode so the choice is not confusing.
            self._diff_title.visible = (v == "robokob")
            self._diff_row.visible = (v == "robokob")
            if notify and self._on_mode_change is not None:
                self._on_mode_change(v)
            try:
                self.update()
            except Exception:
                pass

        def set_difficulty(v: str):
            self.difficulty = v
            refresh_pills(self._diff_pills, v)
            ensure_valid_topic()
            try:
                self.update()
            except Exception:
                pass

        def set_topic(v: str):
            self.topic = v
            refresh_topic_pills()
            refresh_figures()
            try:
                self.update()
            except Exception:
                pass

        for code, label in LANGUAGES:
            self._lang_pills[code] = pill(label, code, code == self.language, set_language)
        for label, value in (("Vs Robokob", "robokob"),
                             ("2 Players", "two_players")):
            self._mode_pills[value] = pill(
                label, value, value == self.game_mode, set_mode, width=132)
        for label, value in DIFFICULTIES:
            self._diff_pills[value] = pill(label, value, value == self.difficulty, set_difficulty)
        # Easiest topics first (Arturo, 2026-12-27): 1-star
        # pills, then 2-star, then 3-star, each with its
        # gold stars in the corner.
        for topic_key in TOPICS_BY_DIFFICULTY:
            data = TOPICS[topic_key]
            self._topic_pills[topic_key] = pill(
                data["label"], topic_key, topic_key == self.topic,
                set_topic, stars=TOPIC_STARS[topic_key])

        lang_row = ft.Row(
            [box for box, _ in self._lang_pills.values()],
            alignment=ft.MainAxisAlignment.CENTER, spacing=8, wrap=True,
        )
        mode_row = ft.Row(
            [box for box, _ in self._mode_pills.values()],
            alignment=ft.MainAxisAlignment.CENTER, spacing=8, wrap=True,
        )
        self._mode_row = mode_row
        diff_row = ft.Row(
            [box for box, _ in self._diff_pills.values()],
            alignment=ft.MainAxisAlignment.CENTER, spacing=8, wrap=True,
        )
        self._diff_row = diff_row
        # Topic selector: horizontally scrollable row (Arturo,
        # 2026-12-08: "que los topics se deslicen"). Pills are 86px
        # + 8 spacing; the 262px row shows two full pills and the
        # third peeking cut off at the right edge as a scroll hint.
        topic_row = ft.Row(
            [box for box, _ in self._topic_pills.values()],
            alignment=ft.MainAxisAlignment.START, spacing=8,
            scroll=ft.ScrollMode.AUTO, width=262,
        )
        self._topic_row = topic_row

        # Arrow buttons at both sides of the topic row (Arturo,
        # 2026-12-08: "flechitas para lado y lado") so the topics
        # can also be slid by tapping, not only by swiping. Each
        # tap scrolls about two pills (2 x 94px). scroll_to is a
        # coroutine in Flet 0.80.5, hence the async handlers (same
        # pattern as the store link in results_view).
        def scroll_topics(delta):
            async def _scroll(_):
                try:
                    await topic_row.scroll_to(delta=delta, duration=300)
                except Exception:
                    pass
            return _scroll

        self._topic_arrow_left = ft.IconButton(
            icon=ft.Icons.CHEVRON_LEFT,
            icon_color=Theme.GOLD,
            icon_size=28,
            width=32,
            height=36,
            tooltip="Previous topics",
            on_click=scroll_topics(-188),
        )
        self._topic_arrow_right = ft.IconButton(
            icon=ft.Icons.CHEVRON_RIGHT,
            icon_color=Theme.GOLD,
            icon_size=28,
            width=32,
            height=36,
            tooltip="More topics",
            on_click=scroll_topics(188),
        )
        # Arrows + row keep the selector's old 330px total width
        # (32 + 2 + 262 + 2 + 32), so the page layout is unchanged.
        self._topic_selector = ft.Row(
            [self._topic_arrow_left, topic_row, self._topic_arrow_right],
            alignment=ft.MainAxisAlignment.CENTER, spacing=2,
        )

        # --------- decorative figures (Arturo, 2026-12-08) ----------
        # Two rows of three figures between the topic selector and
        # Start: 6 picked at random (no repeats) from the chosen
        # topic's 10 figures. Purely decorative (no on_click).
        # HomeView is rebuilt on every route render, so the pick is
        # re-rolled each time page 1 is shown, and again whenever
        # the topic changes.
        self._animal_images = [
            ft.Image(src="", width=48, height=48, fit="contain")
            for _ in range(6)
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

        def refresh_figures():
            picked = random.sample(TOPIC_IMAGES[self.topic], 6)
            for img, (_key, src) in zip(self._animal_images, picked):
                img.src = src

        refresh_figures()

        # --------- UI ----------
        # Arturo, 2026-12-20: no store banner on the home page;
        # the Walmart store card remains only at the end of a
        # game (results_view). The home header is his artwork
        # banner ("Memory Game Lingo by Olga Lucia" with Olga
        # and Robokob), which replaces the old text title.
        # 320x138 matches the balanced banner's aspect (equal
        # space above "Memory" and below the circles) and keeps
        # the whole home on one phone screen, no scroll.
        banner = ft.Image(
            src="imagesp/banner_home.jpg",
            width=320,
            height=138,
            fit=ft.BoxFit.CONTAIN,
        )

        lang_title = ft.Text("Language", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)
        mode_title = ft.Text("Mode", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)
        self._mode_title = mode_title
        diff_title = ft.Text("Difficulty", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)
        self._diff_title = diff_title
        topic_title = ft.Text("Topic", size=12, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)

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

        # Exit button just like Start (same size and style) but red
        # (Arturo, 2026-12-08: he did not like the round EXIT circle
        # from ronda 3 on this page; the results page keeps its
        # circle).
        exit_btn = ft.ElevatedButton(
            "Exit",
            on_click=exit_click,
            bgcolor=ft.Colors.RED,
            color=ft.Colors.WHITE,
            width=260,
            height=40,
        )
        self._exit_btn = exit_btn

        # Help, plus My Results only for a named player (Guest
        # has no saved statistics or dashboard).
        self._my_results_btn = None
        footer_controls = []
        if player_name and on_my_results is not None:
            self._my_results_btn = ft.ElevatedButton(
                "My Results",
                on_click=lambda _: on_my_results(),
                bgcolor=Theme.GOLD,
                color=Theme.GOLD_TEXT,
                width=190,
                height=42,
            )
            footer_controls.append(self._my_results_btn)
        self._help_btn = ft.ElevatedButton(
            "🔊 Help",
            on_click=help_click,
            bgcolor=ft.Colors.GREY_800,
            color=ft.Colors.WHITE,
            width=130,
            height=42,
        )
        footer_controls.append(self._help_btn)
        # Players CRUD (Arturo, 2026-12-22): add/edit/delete
        # saved players and see their 3-digit codes.
        self._players_btn = None
        if on_players is not None:
            self._players_btn = ft.ElevatedButton(
                "Players",
                on_click=lambda _: on_players(),
                bgcolor=ft.Colors.GREY_800,
                color=ft.Colors.WHITE,
                width=130,
                height=42,
            )
            footer_controls.append(self._players_btn)
        footer = ft.Row(
            footer_controls,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=10,
            wrap=True,
        )

        # Compact vertical rhythm (small spacers) so the whole home
        # fits in one phone screen with no scroll.
        # Banner, language, difficulty, topic, decorative
        # figures of the chosen topic, Start, Exit and help. The
        # topic selector came back on 2026-12-08 (Animals / Fruits /
        # Vehicles, later Nature/Food/Home in a scrollable row);
        # and the decorative figures 56 -> 48px. The expanding
        # spacer absorbs leftover space and keeps Exit + help at
        # the bottom.
        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Container(height=8),
                        banner,

                        ft.Container(height=8),
                        lang_title,
                        ft.Container(height=4),
                        lang_row,

                        ft.Container(height=8),
                        mode_title,
                        ft.Container(height=4),
                        mode_row,

                        # Air between the mode and difficulty sections
                        ft.Container(height=8),
                        diff_title,
                        ft.Container(height=4),
                        diff_row,

                        # Topic selector (9 topics, scrollable row
                        # with arrow buttons at both sides)
                        ft.Container(height=8),
                        topic_title,
                        ft.Container(height=4),
                        self._topic_selector,

                        # Decorative figures of the chosen topic:
                        # two rows of three, between Topic and Start
                        ft.Container(height=8),
                        self._animal_rows[0],
                        ft.Container(height=6),
                        self._animal_rows[1],
                        # Open space between the figures and Start
                        # (Arturo, 2026-12-08 ronda 3)
                        ft.Container(height=24),
                        start_btn,

                        # Air between Start and Exit
                        # (guaranteed even when the expanding spacer
                        # below collapses).
                        ft.Container(height=10),

                        ft.Container(expand=True),

                        exit_btn,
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
        set_mode(self.game_mode, notify=False)
