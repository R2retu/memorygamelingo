import flet as ft

from services.app_exit import exit_app
from shared.store import STORE_URL
from shared.theme import Theme

# Difficulty value stored in the game state -> label shown on results
LEVEL_LABELS = {"1": "Easy", "2": "Medium", "3": "Hard"}


class ResultsView(ft.View):
    def __init__(self, state, on_play_again=None, on_same_cards=None,
                 on_new_mix=None, on_home=None):
        # Scroll AUTO is only a safety net on very short screens; the
        # compact layout below is meant to fit without scrolling so
        # the storefront button is always visible.
        super().__init__(route="/results", bgcolor=ft.Colors.BLACK, scroll=ft.ScrollMode.AUTO)

        self.state = state
        self._on_play_again = on_play_again
        # "What would you like to do?" (Arturo, 2026-12-09): Play again
        # asks first; Home returns to page 1 without playing.
        # Fallbacks keep the old single-callback contract working.
        self._on_same_cards = on_same_cards or on_play_again
        self._on_new_mix = on_new_mix or on_play_again
        self._on_home = on_home or on_play_again

        # Determine the winner. 2 Players names the winning
        # player; solo keeps the familiar You/Robokob wording.
        two_players = bool(getattr(self.state, "is_two_players", False))
        if self.state.human_score > self.state.robokob_score:
            winner = "human"
            winner_text = (
                f"{self.state.player_display_name('human')} won!"
                if two_players else "You won!")
            title_color = ft.Colors.GREEN
        elif self.state.human_score < self.state.robokob_score:
            winner = "player2" if two_players else "robokob"
            winner_text = (
                f"{self.state.player_display_name('player2')} won!"
                if two_players else "Robokob won")
            title_color = ft.Colors.BLUE_300 if two_players else ft.Colors.RED
        else:
            winner = "tie"
            winner_text = "It's a tie"
            title_color = ft.Colors.AMBER
        self._winner = winner
        self._winner_text = winner_text

        # Arturo, 2026-12-20: his artwork banner also heads the
        # results page (home + results only; the board stays
        # banner-free so the cards keep the whole screen).
        # 260x112 keeps the banner's balanced aspect and leaves
        # room for Play again, the store card and EXIT.
        self._banner = ft.Image(
            src="imagesp/banner_home.jpg",
            width=260,
            height=112,
            fit=ft.BoxFit.CONTAIN,
        )

        title_txt = ft.Text("Great job!", size=26, color=title_color, weight=ft.FontWeight.BOLD)
        winner_txt = ft.Text(winner_text, size=17, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)

        # Level played, as a small pill under the winner message
        level_label = (
            "2 Players" if two_players else
            LEVEL_LABELS.get(str(getattr(self.state, "difficulty", "1")), "Easy"))
        level_pill = ft.Container(
            padding=ft.padding.symmetric(horizontal=14, vertical=4),
            border_radius=12,
            bgcolor=ft.Colors.GREY_900,
            border=ft.border.all(1, Theme.GOLD),
            content=ft.Text(
                level_label if two_players else f"Level: {level_label}",
                size=13,
                color=ft.Colors.WHITE,
                weight=ft.FontWeight.BOLD,
            ),
        )
        self._level_pill = level_pill

        score_label = (
            f"{self.state.player_display_name('human')}: {self.state.human_score}"
            f"  ·  {self.state.player_display_name('player2')}: "
            f"{self.state.robokob_score}"
            if two_players else
            f"Human: {self.state.human_score}  ·  Robokob: {self.state.robokob_score}")
        score_txt = ft.Text(
            score_label,
            size=17,
            color=ft.Colors.WHITE,
            weight=ft.FontWeight.BOLD,
        )

        play_again_btn = ft.ElevatedButton(
            "Play again",
            on_click=lambda _: self._ask_same_or_new(),
            bgcolor=ft.Colors.BLUE,
            color=ft.Colors.WHITE,
            width=260,
            height=42,
        )
        self._play_again_btn = play_again_btn

        # Question shown in place of Play again when tapped.
        self._ask_text = ft.Text(
            "What would you like to do?",
            size=16,
            color=ft.Colors.WHITE,
            weight=ft.FontWeight.BOLD,
            text_align=ft.TextAlign.CENTER,
        )
        # Three big buttons, same size, stacked (Arturo,
        # 2026-12-09): Home first so the player can always return
        # to page 1 and choose another topic/language/level, then
        # Same cards and New mix.
        self._home_btn = ft.ElevatedButton(
            "Home",
            on_click=lambda _: self._on_home(),
            bgcolor=ft.Colors.GREY_700,
            color=ft.Colors.WHITE,
            width=260,
            height=42,
        )
        self._same_cards_btn = ft.ElevatedButton(
            "Same cards",
            on_click=lambda _: self._on_same_cards(),
            bgcolor=ft.Colors.BLUE,
            color=ft.Colors.WHITE,
            width=260,
            height=42,
        )
        self._new_mix_btn = ft.ElevatedButton(
            "New mix",
            on_click=lambda _: self._on_new_mix(),
            bgcolor=ft.Colors.GREEN_700,
            color=ft.Colors.WHITE,
            width=260,
            height=42,
        )
        self._ask_area = ft.Column(
            [
                self._ask_text,
                ft.Container(height=8),
                self._home_btn,
                ft.Container(height=8),
                self._same_cards_btn,
                ft.Container(height=8),
                self._new_mix_btn,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0,
        )

        # ---- Creator store block (always visible) ----
        # The old "Save with email" / "Not now" step was removed on
        # 2026-12-08: the store sign and the gold storefront button
        # now show directly, below Play again and above the EXIT
        # circle. Walmart Creator compliance (2026-12-08): the
        # button says where it leads, the Ad disclosure sits right
        # next to it, and a disclaimer states Walmart does not
        # create or endorse the game.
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

        self._visit_text = ft.Text(
            "Visit our store",
            size=13,
            color=ft.Colors.RED,
            text_align=ft.TextAlign.CENTER,
        )

        store_card = ft.Container(
            width=280,
            padding=12,
            border_radius=14,
            bgcolor=ft.Colors.GREY_900,
            content=ft.Column(
                [
                    ft.Text(
                        "Smart Choices by Olga Lucia",
                        size=15,
                        color=Theme.GOLD,
                        weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    self._visit_text,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
            ),
        )

        # Descriptive label so the button does not obscure where it
        # leads (Walmart Creator terms); widened so the text fits
        # on one line.
        link_btn = ft.ElevatedButton(
            "Shop my Walmart storefront",
            on_click=link_click,
            bgcolor=Theme.GOLD,
            color=Theme.GOLD_TEXT,
            width=300,
            height=42,
        )
        self._link_btn = link_btn

        # Ad disclosure right next to the button; carries the
        # #WalmartPartner hashtag (the loose hashtag line that used
        # to sit in the card was replaced by this full line).
        self._disclosure_text = ft.Text(
            "Ad · #WalmartPartner — I may earn a commission",
            size=12,
            color=ft.Colors.WHITE70,
            text_align=ft.TextAlign.CENTER,
        )

        # Disclaimer under the store block: no implied Walmart
        # sponsorship or endorsement of the game.
        self._disclaimer_text = ft.Text(
            "This game is not created or endorsed by Walmart.",
            size=11,
            color=ft.Colors.GREY_500,
            text_align=ft.TextAlign.CENTER,
        )

        self._store_area = ft.Column(
            [
                store_card,
                link_btn,
                self._disclosure_text,
                self._disclaimer_text,
                self._link_note,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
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

        # Compact vertical rhythm so the whole results screen fits
        # without scrolling and the storefront button stays visible.
        # (Column spacing is 0 on purpose: the vertical rhythm comes
        # only from the explicit Container spacers below.)
        self._after_play_spacer = ft.Container(height=24)
        self._after_store_spacer = ft.Container(height=24)
        self._column = ft.Column(
                    [
                        ft.Container(height=6),
                        self._banner,
                        ft.Container(height=4),
                        title_txt,
                        ft.Container(height=4),
                        winner_txt,
                        ft.Container(height=6),
                        level_pill,
                        ft.Container(height=8),
                        score_txt,
                        ft.Container(height=10),
                        play_again_btn,
                        # Air after Play again (Arturo, 2026-12-08)
                        self._after_play_spacer,
                        self._store_area,
                        # Air after the storefront button
                        self._after_store_spacer,
                        exit_circle,
                        ft.Container(expand=True),
                        ft.Container(height=8),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    expand=True,
                )
        self.controls = [ft.SafeArea(self._column)]

    def _ask_same_or_new(self):
        """Play again tapped: swap the button for the question.

        The ask block is taller than the button, so the spacer
        below it shrinks to keep the screen fitting without
        scrolling (store block and EXIT stay visible).
        """
        items = self._column.controls
        if self._play_again_btn in items:
            items[items.index(self._play_again_btn)] = self._ask_area
            # The three stacked buttons are taller than Play again:
            # shrink the air spacers so everything still fits
            # without scrolling.
            self._after_play_spacer.height = 8
            self._after_store_spacer.height = 12
            try:
                self.update()
            except Exception:
                pass
