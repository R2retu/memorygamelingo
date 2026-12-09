import flet as ft

from models.game_state import GameState
from services.app_exit import exit_app
from services.asset_service import LocalAssetService
from services.audio_service import AudioService

from controllers.robokob_controller import RobokobController
from controllers.game_controller import GameController

from views.home_view import HomeView
from views.game_view import GameView
from views.results_view import ResultsView


def main(page: ft.Page):
    page.title = "El Rincón de Olga Lucia"
    page.bgcolor = ft.Colors.BLACK
    page.window_width = 850
    page.window_height = 950

    asset_service = LocalAssetService()
    audio_service = AudioService(page)

    state = GameState()
    robokob = RobokobController()
    controller = GameController(
        state=state,
        asset_service=asset_service,
        audio_service=audio_service,
        robokob=robokob,
        navigate=lambda path: page.go(path),
    )

    # Both Exit buttons (home + results circle) close the app through
    # the same handler: synchronous on purpose (see services/app_exit)
    # so nothing can hang waiting for the client.
    def do_exit():
        exit_app(page)

    def render_route(route: str):
        r = route or "/"
        page.views.clear()

        if r == "/":
            page.views.append(
                HomeView(
                    on_start=lambda difficulty, language, topic: (controller.start_game(difficulty, language, topic), page.go("/game")),
                    on_exit=do_exit,
                )
            )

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