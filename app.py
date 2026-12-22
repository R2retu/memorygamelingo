import flet as ft

from models.game_state import GameState
from services.app_exit import exit_app
from services.asset_service import LocalAssetService
from services.audio_service import AudioService
from services.player_stats import PlayerStatsService

from controllers.robokob_controller import RobokobController
from controllers.game_controller import GameController

from views.home_view import HomeView
from views.help_view import HelpView
from shared.help_content import help_audio_path
from views.game_view import GameView
from views.player_views import DashboardView, PlayerEntryView
from views.results_view import ResultsView


def main(page: ft.Page):
    page.title = "El Rincón de Olga Lucia"
    page.bgcolor = ft.Colors.BLACK
    page.window_width = 850
    page.window_height = 950

    asset_service = LocalAssetService()
    audio_service = AudioService(page)
    # Local-only named-player statistics. SharedPreferences is a
    # Flet service and must be attached to the current view.
    player_stats = PlayerStatsService(storage=ft.SharedPreferences())

    state = GameState()
    robokob = RobokobController()

    def schedule(handler, *args):
        page.run_task(handler, *args)

    def on_game_finished(summary):
        # One summary solo, two in 2-player mode. Guest summaries
        # are ignored inside the service; each named player is
        # saved under their own name.
        schedule(player_stats.record_games, summary)

    controller = GameController(
        state=state,
        asset_service=asset_service,
        audio_service=audio_service,
        robokob=robokob,
        navigate=lambda path: page.go(path),
        on_game_finished=on_game_finished,
    )

    # Both Exit buttons (home + results circle) close the app through
    # the same handler: synchronous on purpose (see services/app_exit)
    # so nothing can hang waiting for the client.
    def do_exit():
        exit_app(page)

    def enter_named(first_name, last_name):
        state.player_first_name = first_name
        state.player_last_name = last_name
        state.is_guest = False
        state.entered = True
        schedule(player_stats.register, first_name, last_name)
        render_route("/")

    def enter_guest():
        state.player_first_name = ""
        state.player_last_name = ""
        state.is_guest = True
        state.entered = True
        render_route("/")

    pending_game = {}
    player2_error = ""

    def start_from_home(difficulty, language, topic):
        if state.is_two_players:
            # Choose Player 2 (saved, new or Guest) before dealing.
            pending_game.update(
                difficulty=difficulty, language=language, topic=topic)
            render_route("/player2")
            return
        controller.start_game(difficulty, language, topic)
        page.go("/game")

    def begin_two_player_game():
        controller.start_game(
            pending_game.get("difficulty", state.difficulty),
            pending_game.get("language", state.language),
            pending_game.get("topic", state.topic),
            game_mode="two_players")
        page.go("/game")

    def enter_player2_named(first_name, last_name):
        nonlocal player2_error
        if (not state.is_guest
                and first_name.casefold() == state.player_first_name.casefold()
                and last_name.casefold() == state.player_last_name.casefold()):
            player2_error = "Player 2 must be a different person."
            render_route("/player2")
            return
        player2_error = ""
        state.player2_first_name = first_name
        state.player2_last_name = last_name
        state.player2_is_guest = False
        schedule(player_stats.register, first_name, last_name)
        begin_two_player_game()

    def enter_player2_guest():
        state.player2_first_name = ""
        state.player2_last_name = ""
        state.player2_is_guest = True
        begin_two_player_game()

    async def open_dashboard():
        if state.is_guest or not state.player_first_name:
            render_route("/")
            return
        player = await player_stats.get_player(
            state.player_first_name, state.player_last_name)
        page.views.clear()
        page.views.append(DashboardView(
            player=player, on_home=lambda: page.go("/")))
        player_stats.attach(page)
        page.update()

    def open_help(language):
        # Inside the Help tap: preload + unlock the step clips
        # (web/Safari gesture rule, see AudioService), show the
        # view and speak step 1 right away.
        audio_service.preload(
            [help_audio_path(language, i) for i in range(8)])
        page.views.clear()
        page.views.append(HelpView(
            language=language,
            on_play=lambda src: schedule(audio_service.play, src),
            on_home=lambda: render_route("/")))
        player_stats.attach(page)
        page.update()
        schedule(audio_service.play, help_audio_path(language, 0))

    def render_route(route: str):
        r = route or "/"
        page.views.clear()

        if r == "/" and not state.entered:
            page.views.append(PlayerEntryView(
                on_named=enter_named, on_guest=enter_guest,
                saved_players=player_stats.cached_players()))

        elif r == "/player2":
            page.views.append(PlayerEntryView(
                on_named=enter_player2_named,
                on_guest=enter_player2_guest,
                saved_players=[
                    player for player in player_stats.cached_players()
                    if state.is_guest or (
                        player.get("first_name", "").casefold()
                        != state.player_first_name.casefold()
                        or player.get("last_name", "").casefold()
                        != state.player_last_name.casefold())],
                title="Player 2",
                route="/player2",
                on_back=lambda: render_route("/"),
                initial_error=player2_error))

        elif r == "/":
            player_name = (
                f"{state.player_first_name} {state.player_last_name}".strip()
                if not state.is_guest else "")
            page.views.append(
                HomeView(
                    on_start=start_from_home,
                    on_exit=do_exit,
                    player_name=player_name,
                    on_my_results=(
                        (lambda: schedule(open_dashboard))
                        if player_name else None),
                    game_mode=state.game_mode,
                    on_mode_change=lambda mode: setattr(
                        state, "game_mode", mode),
                    on_help=open_help,
                )
            )

        elif r == "/my-results":
            if state.is_guest or not state.player_first_name:
                render_route("/")
                return
            schedule(open_dashboard)
            return

        elif r == "/game":
            page.views.append(
                GameView(
                    page=page,  # ✅ needed for the responsive board layout (as original)
                    state=state,
                    controller=controller,
                )
            )

        elif r == "/results":
            page.views.append(
                ResultsView(
                    state=state,
                    # "Play again" asks "Same cards or new mix?":
                    # both start an immediate rematch (same topic,
                    # language and difficulty); Home returns to
                    # page 1 to pick again.
                    on_same_cards=lambda: (controller.play_again(same_cards=True), page.go("/game")),
                    on_new_mix=lambda: (controller.play_again(same_cards=False), page.go("/game")),
                    on_home=lambda: page.go("/"),
                )
            )

        else:
            page.views.append(
                ft.View(
                    route=r,
                    controls=[ft.Text("Ruta no encontrada", color=ft.Colors.WHITE)],
                    bgcolor=ft.Colors.BLACK,
                )
            )

        player_stats.attach(page)
        page.update()

    def route_change(e: ft.RouteChangeEvent):
        render_route(e.route)

    def view_pop(e: ft.ViewPopEvent):
        if page.views:
            page.views.pop()
        if page.views:
            top = page.views[-1]
            page.go(top.route)
        else:
            page.go("/")

    page.on_route_change = route_change
    page.on_view_pop = view_pop

    # Fuerza render inicial
    if not page.route:
        page.route = "/"
    render_route(page.route)

    async def load_saved_players():
        # Warm the local stats cache, then refresh the entry
        # screen so saved-name buttons appear without typing.
        await player_stats.load()
        if (not state.entered and (page.route or "/") == "/") or \
                page.route == "/player2":
            render_route(page.route or "/")

    schedule(load_saved_players)
