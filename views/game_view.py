import asyncio

import flet as ft

from shared.language import (ARITHMETIC_NOTICE, COUNTRIES_NOTICE,
                             OPPOSITES_NOTICE)


class GameView(ft.View):
    def __init__(self, page: ft.Page, state, controller):
        super().__init__(route="/game", bgcolor=ft.Colors.BLACK)

        self.page_ref = page
        self.state = state
        self.controller = controller

        # UI texts (English, like the mockup)
        self.score_text = ft.Text("", size=28, color=ft.Colors.YELLOW, weight=ft.FontWeight.BOLD)
        self.turn_text = ft.Text("", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
        # Turn asterisk under the board: GREEN on the human's turn,
        # RED on Robokob's (updated in refresh(), together with the
        # score/turn colors).
        self.turn_asterisk = ft.Text(
            "*",
            size=30,
            color=ft.Colors.GREEN,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )

        # Optional pronunciation practice (Arturo, 2026-12-09):
        # after the human makes a pair, a big "Say it" button
        # offers to repeat the word/phrase aloud. It never blocks
        # play. The button is ALWAYS in the same fixed spot at
        # the same size (2026-12-10: Arturo found the board
        # jumping when the button appeared and disappeared):
        # pale red and disabled while there is no fresh human
        # pair to say, pale green and enabled right after one.
        # The reserved area never collapses, so the board never
        # moves. A Container is used instead of ElevatedButton
        # so the pale disabled/enabled colors are exactly the
        # ones set here (Flet greys out a disabled button).
        self.say_it_text = ft.Text(
            "🎤 Say it",
            size=16,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.RED_900,
            text_align=ft.TextAlign.CENTER,
        )
        self.say_it_button = ft.Container(
            content=self.say_it_text,
            width=200,
            height=42,
            bgcolor=ft.Colors.RED_200,
            border_radius=21,
            alignment=ft.Alignment(0, 0),
            on_click=None,
        )
        self.practice_message = ft.Text(
            "", size=14, color=ft.Colors.WHITE,
            text_align=ft.TextAlign.CENTER,
        )
        self.practice_area = ft.Container(
            content=ft.Column(
                [
                    ft.Row([self.say_it_button],
                           alignment=ft.MainAxisAlignment.CENTER),
                    self.practice_message,
                ],
                spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            height=68,
            visible=True,
        )

        # Grid + cards
        self.grid: ft.GridView | None = None
        self.card_controls: list[ft.Container] = []
        # Small red X overlay per card (Countries & Capitals wrong
        # capital mark); hidden except while that rule applies.
        self.card_x_controls: list[ft.Container] = []
        # Card flip animation (Arturo, 2026-12-21): the card
        # narrows around its vertical axis, swaps back/figure at
        # the midpoint, then opens again. Visual only: game
        # state, audio timing, locks and turns are unchanged.
        self._displayed_face_up: dict[int, bool] = {}
        self._flip_target: dict[int, bool] = {}
        self._flip_generation: dict[int, int] = {}

        # Responsive (same as original)
        self.page_ref.on_resized = self._on_page_resized

        # Countries & Capitals spoken notice (Arturo, 2026-12-25):
        # short screen before the board -- countries in the top
        # two rows, capitals in the bottom two -- with text and
        # voice in the chosen language. OK/tap starts the game.
        self._notice_spoken = False
        self.notice_title = ft.Text(
            "Countries & Capitals", size=30, weight=ft.FontWeight.BOLD,
            color=ft.Colors.YELLOW, text_align=ft.TextAlign.CENTER)
        self.notice_text = ft.Text(
            "", size=24, color=ft.Colors.WHITE,
            text_align=ft.TextAlign.CENTER)
        self.notice_ok = ft.Container(
            content=ft.Text("OK", size=24, weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                            text_align=ft.TextAlign.CENTER),
            width=220, height=64, bgcolor=ft.Colors.GREEN_700,
            border_radius=32, alignment=ft.Alignment(0, 0),
            on_click=lambda e: self._dismiss_notice(),
        )
        self.notice_area = ft.Container(
            content=ft.Column(
                [self.notice_title, ft.Container(height=24),
                 self.notice_text, ft.Container(height=36),
                 ft.Row([self.notice_ok],
                        alignment=ft.MainAxisAlignment.CENTER)],
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.padding.symmetric(horizontal=28, vertical=36),
            visible=False,
            on_click=lambda e: self._dismiss_notice(),
        )
        self.grid_row = ft.Row([], alignment=ft.MainAxisAlignment.CENTER)

        # Centered layout (clean board, no back button)
        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        self.score_text,
                        ft.Container(height=4),
                        self.turn_text,
                        ft.Container(height=8),
                        self.practice_area,
                        self.notice_area,
                        self.grid_row,  # grid goes here
                        # Air around the turn asterisk so it never
                        # sticks to the board or to the bottom edge.
                        ft.Container(height=18),
                        self.turn_asterisk,
                        ft.Container(height=10),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    # spacing=0 on purpose: the rhythm comes only
                    # from the explicit spacers (the 10 px default
                    # would inflate the column and push the
                    # asterisk off short screens).
                    spacing=0,
                )
            )
        ]

        # Subscribe to state
        self.state.subscribe(self.refresh)
        self.refresh()

    # ---------- Optional pronunciation practice ----------
    def _on_say_it(self, e=None):
        # Guard: the button is only clickable while an offer
        # is live; the controller guards again.
        if not getattr(self.state, "practice_label", ""):
            return
        handler = getattr(self.controller, "on_say_it", None)
        if handler is not None:
            handler()

    def _dismiss_notice(self):
        handler = getattr(self.controller, "dismiss_pair_notice", None)
        if handler is not None:
            handler()

    # ---------- RESPONSIVE LAYOUT (copied from the original) ----------
    def _on_page_resized(self, e):
        self.apply_responsive_layout()

    def apply_responsive_layout(self):
        """
        Adjusts card and grid size to page.width/page.height.
        Keeps 4 columns x 5 rows, except Countries & Capitals:
        5 columns x 4 rows, so the 10 country cards fill the
        top two rows and the 10 capitals the bottom two
        (Arturo, 2026-12-25).
        """
        if not self.grid or not self.card_controls:
            return

        w = self.page_ref.width or 850
        h = self.page_ref.height or 950

        if getattr(self.state, "topic", "") in ("countries", "opposites", "arithmetic"):
            cols = 5
            rows = 4
        else:
            cols = 4
            rows = 5

        side_padding = 16
        # The "Say it" area is always reserved (68 px), so the
        # top estimate is fixed too and the board never moves.
        top_area_estimate = 150 + 68
        # Turn asterisk under the board needs ~80 px
        bottom_area_estimate = 80

        spacing = int(max(6, min(14, w * 0.02)))
        available_w = max(200, w - (side_padding * 2))
        available_h = max(200, h - top_area_estimate - bottom_area_estimate)

        card_size = int((available_w - spacing * (cols - 1)) / cols)

        # limits
        card_size = max(55, min(130, card_size))

        grid_h = card_size * rows + spacing * (rows - 1)
        if grid_h > available_h:
            scale = available_h / grid_h
            card_size = int(card_size * scale)
            card_size = max(45, card_size)

        grid_w = card_size * cols + spacing * (cols - 1)
        grid_h = card_size * rows + spacing * (rows - 1)

        self.grid.runs_count = cols
        self.grid.max_extent = card_size
        self.grid.spacing = spacing
        self.grid.run_spacing = spacing
        self.grid.width = grid_w
        self.grid.height = grid_h

        radius = max(10, int(card_size * 0.12))
        # No text on flipped cards (Arturo, 2026-12-15): the
        # figure alone fills the card in every topic; the audio
        # still says the word/phrase.
        for c in self.card_controls:
            c.width = card_size
            c.height = card_size
            c.border_radius = radius
            # content is Stack([Image, red-X overlay]) — figure
            # only, no word text; the X stays small in the corner.
            stack = c.content
            if isinstance(stack, ft.Stack) and stack.controls:
                stack.width = card_size
                stack.height = card_size
                img = stack.controls[0]
                if isinstance(img, ft.Image):
                    img.fit = ft.BoxFit.CONTAIN
                    img.width = int(card_size * 0.94)
                    img.height = int(card_size * 0.94)
                    img.left = int(card_size * 0.03)
                    img.top = int(card_size * 0.03)
                if len(stack.controls) > 1:
                    x_box = stack.controls[1]
                    x_text = x_box.content
                    if isinstance(x_text, ft.Text):
                        x_text.size = max(14, int(card_size * 0.2))

        try:
            self.page_ref.update()
        except Exception:
            pass

    # ---------- UI refresh ----------
    def refresh(self):
        # Score with turn colors. Solo keeps Human/Robokob;
        # whoever has the turn is green (Robokob too, Arturo
        # 2026-12-25), the other back to normal white. 2 Players shows both names: Player 1 green,
        # Player 2 blue, inactive name muted; turn line names the
        # player who must tap next.
        human_turn = self.state.turn == "human"
        two_players = bool(getattr(self.state, "is_two_players", False))
        if two_players:
            p1_name = self.state.player_display_name("human")
            p2_name = self.state.player_display_name("player2")
            human_color = ft.Colors.GREEN if human_turn else ft.Colors.WHITE70
            robo_color = ft.Colors.BLUE_300 if not human_turn else ft.Colors.WHITE70
            score_size = 24
            left_label = f"{p1_name}: {self.state.human_score}"
            right_label = f"{p2_name}: {self.state.robokob_score}"
            turn_name = p1_name if human_turn else p2_name
            turn_color = ft.Colors.GREEN if human_turn else ft.Colors.BLUE_300
        else:
            human_color = ft.Colors.GREEN if human_turn else ft.Colors.WHITE
            robo_color = ft.Colors.WHITE if human_turn else ft.Colors.GREEN
            score_size = 28
            left_label = f"Human: {self.state.human_score}"
            right_label = f"Robokob: {self.state.robokob_score}"
            turn_name = "Player" if human_turn else "Robokob"
            turn_color = ft.Colors.GREEN
        self.score_text.spans = [
            ft.TextSpan(
                left_label,
                ft.TextStyle(color=human_color, size=score_size, weight=ft.FontWeight.BOLD),
            ),
            ft.TextSpan("    "),
            ft.TextSpan(
                right_label,
                ft.TextStyle(color=robo_color, size=score_size, weight=ft.FontWeight.BOLD),
            ),
        ]
        self.turn_text.value = f"Turn: {turn_name}"
        self.turn_text.color = turn_color
        # Optional practice: the button is always in the same
        # fixed spot. Pale red + no click while there is no
        # fresh human pair to say; pale green + clickable right
        # after one. Feedback text shows under it either way.
        practice_label = getattr(self.state, "practice_label", "")
        practice_msg = getattr(self.state, "practice_message", "")
        usable = bool(practice_label)
        self.say_it_button.bgcolor = (
            ft.Colors.GREEN_200 if usable else ft.Colors.RED_200)
        self.say_it_text.color = (
            ft.Colors.GREEN_900 if usable else ft.Colors.RED_900)
        self.say_it_button.on_click = (
            (lambda e: self._on_say_it()) if usable else None)
        self.practice_message.value = practice_msg
        self.practice_area.visible = True
        self.practice_area.height = 68
        # Turn asterisk: green = whoever has the turn (human or
        # Robokob), blue = Player 2.
        if human_turn:
            self.turn_asterisk.color = ft.Colors.GREEN
        elif two_players:
            self.turn_asterisk.color = ft.Colors.BLUE_300
        else:
            self.turn_asterisk.color = ft.Colors.GREEN

        # Pair-topic notice screen instead of the board until OK.
        notice_pending = bool(
            getattr(self.state, "countries_notice_pending", False))
        self.notice_area.visible = notice_pending
        self.grid_row.visible = not notice_pending
        if notice_pending:
            lang = getattr(self.state, "language", "en")
            if getattr(self.state, "topic", "") == "opposites":
                self.notice_title.value = "Opposites"
                notice = OPPOSITES_NOTICE
            elif getattr(self.state, "topic", "") == "arithmetic":
                self.notice_title.value = "Arithmetic"
                notice = ARITHMETIC_NOTICE
            else:
                self.notice_title.value = "Countries & Capitals"
                notice = COUNTRIES_NOTICE
            self.notice_text.value = notice.get(lang, notice["en"])
            self.practice_area.visible = False
            if not self._notice_spoken:
                self._notice_spoken = True
                play = getattr(
                    self.controller, "play_pair_notice", None)
                if play is not None:
                    try:
                        play()
                    except Exception:
                        pass
        else:
            self._notice_spoken = False

        # build grid if it does not exist yet or the deck changed
        if self.state.deck and (self.grid is None or len(self.card_controls) != len(self.state.cards)):
            self._build_grid()

        # update cards (front/back figure only, no text)
        if self.state.deck and self.card_controls:
            for card in self.state.cards:
                container = self.card_controls[card.id]
                stack: ft.Stack = container.content  # type: ignore
                img: ft.Image = stack.controls[0]  # type: ignore
                face_up = card.is_face_up or card.is_matched
                self._sync_card_face(card, container, img, face_up)

                # green border if matched (as original)
                if card.is_matched:
                    container.border = ft.border.all(3, ft.Colors.GREEN)
                else:
                    container.border = ft.border.all(1, ft.Colors.WHITE24)

        # make sure the grid is inserted centered
        if self.grid and (len(self.grid_row.controls) == 0
                          or self.grid_row.controls[0] is not self.grid):
            self.grid_row.controls = [self.grid]

        try:
            self.update()
        except Exception:
            pass

        self.apply_responsive_layout()

    def _sync_card_face(self, card, container, img, face_up: bool):
        displayed = self._displayed_face_up.get(card.id)
        if displayed is None:
            self._displayed_face_up[card.id] = face_up
            self._flip_target[card.id] = face_up
            img.src = card.image_src if face_up else "imagesp/card_back.jpg"
            self._sync_wrong_x(card, face_up)
            return
        if face_up == displayed:
            self._flip_target[card.id] = face_up
            self._flip_generation[card.id] = (
                self._flip_generation.get(card.id, 0) + 1)
            img.src = card.image_src if face_up else "imagesp/card_back.jpg"
            container.scale = ft.Scale(scale_x=1)
            self._sync_wrong_x(card, face_up)
            return
        if self._flip_target.get(card.id) == face_up:
            # Animation already heading to this face.
            self._sync_wrong_x(card, displayed)
            return
        self._flip_target[card.id] = face_up
        run_task = getattr(self.page_ref, "run_task", None)
        if run_task is None:
            # Headless/tests: swap immediately, no animation host.
            self._displayed_face_up[card.id] = face_up
            img.src = card.image_src if face_up else "imagesp/card_back.jpg"
            container.scale = ft.Scale(scale_x=1)
            self._sync_wrong_x(card, face_up)
            return
        generation = self._flip_generation.get(card.id, 0) + 1
        self._flip_generation[card.id] = generation
        self._sync_wrong_x(card, displayed)
        run_task(self._animate_card_flip, card, container, img,
                 face_up, generation)

    def _sync_wrong_x(self, card, displayed_face_up: bool):
        # Red X only while the wrong capital stays visible.
        if card.id < len(self.card_x_controls):
            self.card_x_controls[card.id].visible = bool(
                displayed_face_up
                and getattr(card, "show_wrong_x", False))

    async def _animate_card_flip(self, card, container, img,
                                 face_up: bool, generation: int):
        # Narrow to the vertical axis, swap the face, open again.
        # ~220 ms total; the controller/audio do not wait for it.
        container.scale = ft.Scale(scale_x=0.05)
        self._update_card(container)
        await asyncio.sleep(0.115)
        if self._flip_generation.get(card.id) != generation:
            return
        self._displayed_face_up[card.id] = face_up
        img.src = card.image_src if face_up else "imagesp/card_back.jpg"
        self._sync_wrong_x(card, face_up)
        container.scale = ft.Scale(scale_x=1)
        self._update_card(container)

    def _update_card(self, container):
        try:
            container.update()
        except Exception:
            try:
                self.page_ref.update()
            except Exception:
                pass

    def _build_grid(self):
        # Grid as the original
        self.grid = ft.GridView(
            expand=False,
            runs_count=5 if getattr(self.state, "topic", "") in ("countries", "opposites", "arithmetic") else 4,
            max_extent=110,
            spacing=10,
            run_spacing=10,
            width=500,
            height=500,
        )

        self.card_controls.clear()
        self.card_x_controls.clear()
        self._displayed_face_up.clear()
        self._flip_target.clear()
        self._flip_generation.clear()
        self.grid.controls.clear()

        # Create card containers (110x110, fit contain). Figure
        # only: no word/phrase text on the card (Arturo, 2026-12-15).
        for card in self.state.cards:
            def make_on_click(card_id: int):
                return lambda e: self.controller.on_card_click(card_id)

            img = ft.Image(src="imagesp/card_back.jpg", fit=ft.BoxFit.CONTAIN,
                           width=103, height=103, left=3, top=3)
            # Small red X in the top-right corner, on a pale disc so
            # it reads over any photo. No on_click of its own: taps
            # still land on the card container, and the board lock
            # is unchanged. Hidden unless the controller marks this
            # capital card as the wrong capital for the flipped
            # country (Arturo, 2026-12-20).
            x_mark = ft.Container(
                content=ft.Text(
                    "✕", size=22, color=ft.Colors.RED,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER),
                top=4, right=4, visible=False,
                bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.WHITE),
                border_radius=14,
                padding=ft.padding.symmetric(horizontal=5, vertical=0),
            )
            face = ft.Stack([img, x_mark], width=110, height=110)
            c = ft.Container(
                content=face,
                width=110,
                height=110,
                bgcolor=ft.Colors.GREY_900,
                border_radius=12,
                border=ft.border.all(1, ft.Colors.WHITE24),
                on_click=make_on_click(card.id),
                animate_scale=ft.Animation(
                    110, ft.AnimationCurve.EASE_IN_OUT),
                scale=ft.Scale(scale_x=1),
            )
            self.card_controls.append(c)
            self.card_x_controls.append(x_mark)
            self.grid.controls.append(c)
