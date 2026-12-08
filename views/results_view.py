import flet as ft

from services.app_exit import exit_app
from services.local_results import save_result
from shared.store import STORE_URL


class ResultsView(ft.View):
    def __init__(self, state, on_play_again):
        # Scroll AUTO is only a safety net on very short screens; the
        # compact layout below is meant to fit without scrolling so
        # the Link button is always visible.
        super().__init__(route="/results", bgcolor=ft.Colors.BLACK, scroll=ft.ScrollMode.AUTO)

        self.state = state
        self._on_play_again = on_play_again

        # Determine the winner
        if self.state.human_score > self.state.robokob_score:
            winner = "human"
            winner_text = "You won!"
            title_color = ft.Colors.GREEN
        elif self.state.human_score < self.state.robokob_score:
            winner = "robokob"
            winner_text = "Robokob won"
            title_color = ft.Colors.RED
        else:
            winner = "tie"
            winner_text = "It's a tie"
            title_color = ft.Colors.AMBER
        self._winner = winner

        title_txt = ft.Text("Great job!", size=26, color=title_color, weight=ft.FontWeight.BOLD)
        winner_txt = ft.Text(winner_text, size=17, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)
        score_txt = ft.Text(
            f"Human: {self.state.human_score}  ·  Robokob: {self.state.robokob_score}",
            size=17,
            color=ft.Colors.WHITE,
            weight=ft.FontWeight.BOLD,
        )

        play_again_btn = ft.ElevatedButton(
            "Play again",
            on_click=lambda _: self._on_play_again(),
            bgcolor=ft.Colors.BLUE,
            color=ft.Colors.WHITE,
            width=260,
            height=42,
        )

        # ---- Save with email (optional, local only) ----
        self._email_field = ft.TextField(
            label="Email (optional)",
            width=260,
            keyboard_type=ft.KeyboardType.EMAIL,
        )
        self._save_note = ft.Text("", size=13, color=ft.Colors.GREEN)

        def save_click(_):
            email = (self._email_field.value or "").strip()
            if "@" not in email or "." not in email.split("@")[-1]:
                self._save_note.value = "Enter a valid email to save it (optional)."
                self._save_note.color = ft.Colors.AMBER
            else:
                save_result(
                    self.page,
                    email,
                    self.state.human_score,
                    self.state.robokob_score,
                    self._winner,
                )
                self._save_note.value = "Saved on this device. No email was sent."
                self._save_note.color = ft.Colors.GREEN
            try:
                self.update()
            except Exception:
                pass

        save_inner_btn = ft.ElevatedButton(
            "Save",
            on_click=save_click,
            bgcolor=ft.Colors.GREEN,
            color=ft.Colors.WHITE,
            width=260,
            height=38,
        )

        self._save_area = ft.Column(
            [self._email_field, save_inner_btn, self._save_note],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
            visible=False,
        )

        # ---- "Not now" -> creator store message ----
        self._link_note = ft.Text("", size=13, color=ft.Colors.WHITE70)

        async def link_click(_):
            if STORE_URL:
                await self.page.launch_url(STORE_URL)
            else:
                self._link_note.value = "The store link is coming soon."
                try:
                    self.update()
                except Exception:
                    pass

        self._store_area = ft.Column(
            [
                ft.Container(
                    width=280,
                    padding=10,
                    border_radius=14,
                    bgcolor=ft.Colors.GREY_900,
                    content=ft.Text(
                        "Before you go, discover Olga Lucia's favorites in her "
                        "creator store. They might help with your next challenge.",
                        size=13,
                        color=ft.Colors.WHITE,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ),
                ft.Text("#WalmartPartner", size=12, color=ft.Colors.WHITE70, weight=ft.FontWeight.BOLD),
                ft.OutlinedButton(
                    "Link",
                    on_click=link_click,
                    width=260,
                    height=38,
                ),
                self._link_note,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
            visible=False,
        )

        def show_save(_):
            self._save_area.visible = True
            self._store_area.visible = False
            self.update()

        def show_store(_):
            self._store_area.visible = True
            self._save_area.visible = False
            self.update()

        save_btn = ft.OutlinedButton(
            "Save with email (optional)",
            on_click=show_save,
            width=260,
            height=38,
        )

        not_now_btn = ft.OutlinedButton(
            "Not now",
            on_click=show_store,
            width=260,
            height=38,
        )

        footer = ft.Text(
            "Smart Choices by Olga Lucia",
            size=12,
            color=ft.Colors.WHITE70,
            text_align=ft.TextAlign.CENTER,
        )

        # ---- EXIT circle: closes the application ----
        # Synchronous on purpose (see services/app_exit.py): awaiting
        # window.close() hangs forever on Android because the mobile
        # client never answers it, so the exit goes through
        # exit_app, which ends the process on mobile and asks the
        # window to close on desktop/web.
        def exit_click(_):
            exit_app(self.page)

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

        # Compact vertical rhythm so the whole results screen — even
        # with the store area revealed — fits without scrolling and
        # the Link button stays visible.
        self.controls = [
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Container(height=12),
                        title_txt,
                        ft.Container(height=6),
                        winner_txt,
                        ft.Container(height=4),
                        score_txt,
                        ft.Container(height=14),
                        play_again_btn,
                        ft.Container(height=8),
                        save_btn,
                        ft.Container(height=8),
                        not_now_btn,
                        ft.Container(height=10),
                        self._save_area,
                        self._store_area,
                        ft.Container(height=10),
                        exit_circle,
                        ft.Container(expand=True),
                        footer,
                        ft.Container(height=8),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    expand=True,
                )
            )
        ]

        # (Column spacing is 0 on purpose: the vertical rhythm comes
        # only from the explicit Container spacers above, so the total
        # height stays under one phone screen.)
