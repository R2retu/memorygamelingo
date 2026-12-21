import flet as ft

from models.game_state import GameState
from services.app_exit import exit_app
from services.asset_service import LocalAssetService
from services.audio_service import AudioService
from services.player_stats import PlayerStatsService

from controllers.robokob_controller import RobokobController
from controllers.game_controller import GameController

from views.home_view import HomeView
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
        # Guest summaries are ignored inside the service.
        schedule(player_stats.record_game, summary)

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

    def render_route(route: str):
        r = route or "/"
        page.views.clear()

        if r == "/" and not state.entered:
            page.views.append(PlayerEntryView(
                on_named=enter_named, on_guest=enter_guest))

        elif r == "/":
            player_name = (
                f"{state.player_first_name} {state.player_last_name}".strip()
                if not state.is_guest else "")
            page.views.append(
                HomeView(
                    on_start=lambda difficulty, language, topic: (controller.start_game(difficulty, language, topic), page.go("/game")),
                    on_exit=do_exit,
                    player_name=player_name,
                    on_my_results=(
                        (lambda: schedule(open_dashboard))
                        if player_name else None),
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
    # Warm the local stats cache; entry remains usable meanwhile.
    schedule(player_stats.load)
