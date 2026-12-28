"""Headless UI tests for the 2026-12-08 adjustment round.

Run from the repo root:  .venv/bin/python tests/test_ui_adjustments.py
(also pytest-compatible)
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import flet as ft

from models.game_state import GameState
from shared.store import STORE_URL
from shared.theme import Theme
from views.game_view import GameView
from views.home_view import HomeView
from views.results_view import ResultsView


def walk(control):
    """Yield every control in the tree (controls + content)."""
    yield control
    for child in getattr(control, "controls", None) or []:
        yield from walk(child)
    content = getattr(control, "content", None)
    if content is not None and not isinstance(content, str):
        yield from walk(content)


def visible_texts(view):
    texts = []
    for c in view.controls:
        for node in walk(c):
            if isinstance(node, ft.Text) and node.value:
                texts.append(node.value)
            # Buttons carry their label as string content (Flet 0.80.5)
            label = getattr(node, "content", None)
            if isinstance(label, str) and label:
                texts.append(label)
    return texts


def make_home():
    return HomeView(on_start=lambda d, l, t: None, on_exit=lambda: None)


def make_results(difficulty="1", human=6, robo=4):
    state = GameState()
    state.difficulty = difficulty
    state.human_score = human
    state.robokob_score = robo
    return ResultsView(state=state, on_play_again=lambda: None)


# ---------------- Home ----------------

def test_home_title_is_memory_game():
    home = make_home()
    texts = visible_texts(home)
    # Arturo, 2026-12-20: the home header is his artwork banner
    # ("Memory Game Lingo by Olga Lucia"), so the old text title
    # and byline are gone (no duplication).
    assert "Memory Game Lingo" not in texts
    assert "by Olga Lucia" not in texts
    assert "Language Memory Game" not in texts
    # Arturo, 2026-12-20: no store banner on the home page.
    assert not any("Smart Choices" in t for t in texts), texts
    assert not any("#WalmartPartner" in t for t in texts), texts
    image_srcs = [node.src for c in home.controls for node in walk(c)
                  if isinstance(node, ft.Image)]
    assert "images/banner.jpg" not in image_srcs
    assert "imagesp/banner_home.jpg" in image_srcs


def test_home_no_subtitle():
    assert "Human vs Robokob" not in visible_texts(make_home())


def test_home_language_label_only():
    texts = visible_texts(make_home())
    assert "Language" in texts
    assert "Language you want to learn" not in texts
    assert "Difficulty" in texts


def test_home_topic_selector_pills():
    home = make_home()
    texts = visible_texts(home)
    # Topic selector (Arturo, 2026-12-08): label + 40 pills in a
    # horizontally scrollable row ("que los topics se deslicen")
    assert "Topic" in texts
    for label in ("Animals", "Fruits", "Vehicles", "Nature", "Food",
                  "Home", "School", "Weather", "Music", "Phrases",
                  "Restaurant", "Verbs", "Colors", "Numbers",
                  "Family", "Body", "Clothes", "Shapes",
                  "Supermarket", "Appliances", "Travel",
                  "Doctor", "Kitchen", "Hotel", "Shopping",
                  "Phone Calls", "Countries & Capitals",
                  "Vegetables", "Letters", "Sports", "City", "Places", "Jobs",
                  "Technology", "Past Verbs", "Everyday Expressions",
                  "Opposites", "Emotions", "Arithmetic", "Conversations"):
        assert label in texts, texts
    # Easiest first (Arturo, 2026-12-27): 22 one-star topics,
    # then 10 two-star, then 8 three-star.
    assert list(home._topic_pills) == ["animals", "fruits", "vehicles",
                                       "nature", "food", "home",
                                       "school", "weather", "music",
                                       "colors", "numbers", "family",
                                       "body", "clothes", "shapes",
                                       "supermarket", "appliances",
                                       "kitchen", "vegetables",
                                       "letters", "sports",
                                       "arithmetic",
                                       "technology", "restaurant",
                                       "verbs", "travel", "doctor",
                                       "hotel", "shopping",
                                       "phonecalls", "countries",
                                       "jobs", "expressions",
                                       "phrases", "city", "conversations",
                                       "places", "opposites", "emotions",
                                       "pastverbs"]
    assert home._topic_row.scroll == ft.ScrollMode.AUTO
    assert not home._topic_row.wrap
    # Animals selected by default, gold like Language/Difficulty
    assert home.topic == "animals"
    assert home._topic_pills["animals"][0].bgcolor == Theme.GOLD
    assert home._topic_pills["animals"][1].color == Theme.GOLD_TEXT
    assert home._topic_pills["fruits"][0].bgcolor == ft.Colors.GREY_800
    assert home._topic_pills["vehicles"][0].bgcolor == ft.Colors.GREY_800
    # Tapping another topic moves the gold
    home._topic_pills["fruits"][0].on_click(None)
    assert home.topic == "fruits"
    assert home._topic_pills["fruits"][0].bgcolor == Theme.GOLD
    assert home._topic_pills["animals"][0].bgcolor == ft.Colors.GREY_800


def test_home_topic_arrows_beside_selector():
    # Arrow buttons at both sides of the topic row (Arturo,
    # 2026-12-08: "flechitas para lado y lado"): tapping one
    # scrolls the row by about two pills; swiping still works.
    import asyncio

    home = make_home()
    selector = home._topic_selector
    assert selector.controls[0] is home._topic_arrow_left
    assert selector.controls[1] is home._topic_row
    assert selector.controls[2] is home._topic_arrow_right
    assert home._topic_arrow_left.icon == ft.Icons.CHEVRON_LEFT
    assert home._topic_arrow_right.icon == ft.Icons.CHEVRON_RIGHT
    assert home._topic_arrow_left.width >= 32
    assert home._topic_arrow_right.width >= 32
    # Arrows + row keep the selector's old 330px total width
    assert (home._topic_arrow_left.width + home._topic_row.width
            + home._topic_arrow_right.width + 2 * selector.spacing) == 330
    # Tapping an arrow must not crash headless (row not mounted);
    # on device it awaits scroll_to(delta=+/-188).
    asyncio.run(home._topic_arrow_left.on_click(None))
    asyncio.run(home._topic_arrow_right.on_click(None))
    # The selector (arrows + row) sits in the page column
    column = home.controls[0].content
    assert home._topic_selector in column.controls


def test_home_no_rincon_line():
    texts = visible_texts(make_home())
    assert not any("Rincón" in t or "Rincon" in t for t in texts), texts


def test_home_selected_pills_are_gold():
    home = make_home()
    # Defaults: English + Easy selected
    assert home._lang_pills["en"][0].bgcolor == Theme.GOLD
    assert home._lang_pills["en"][1].color == Theme.GOLD_TEXT
    assert home._diff_pills["1"][0].bgcolor == Theme.GOLD
    # Unselected stay grey with white text
    assert home._lang_pills["fr"][0].bgcolor == ft.Colors.GREY_800
    assert home._diff_pills["3"][0].bgcolor == ft.Colors.GREY_800
    # Clicking another pill moves the gold
    home._lang_pills["es"][0].on_click(None)
    assert home._lang_pills["es"][0].bgcolor == Theme.GOLD
    assert home._lang_pills["en"][0].bgcolor == ft.Colors.GREY_800
    home._diff_pills["2"][0].on_click(None)
    assert home._diff_pills["2"][0].bgcolor == Theme.GOLD
    assert home._diff_pills["1"][0].bgcolor == ft.Colors.GREY_800


ANIMAL_SRCS = {
    "imagesp/cat.jpg", "imagesp/dolphin.jpg", "imagesp/duck.jpg",
    "imagesp/eagle.jpg", "imagesp/hummingbird.jpg",
    "imagesp/leopard.jpg", "imagesp/panda.jpg", "imagesp/parrot.jpg",
    "imagesp/rabbit.jpg", "imagesp/turtles.jpg",
    # Second group (2026-12-09): pool of 20, 10 pairs drawn.
    "imagesp/dog.jpg", "imagesp/horse.jpg", "imagesp/elephant.jpg",
    "imagesp/lion.jpg", "imagesp/monkey.jpg", "imagesp/frog.jpg",
    "imagesp/bear.jpg", "imagesp/fox.jpg", "imagesp/owl.jpg",
    "imagesp/penguin.jpg",
}


def test_home_six_random_animals_between_difficulty_and_start():
    home = make_home()
    # Two rows of three, 6 figures, no repeats, from the 10 animals
    assert len(home._animal_rows) == 2
    assert all(len(row.controls) == 3 for row in home._animal_rows)
    srcs = [img.src for img in home._animal_images]
    assert len(srcs) == 6
    assert len(set(srcs)) == 6, srcs
    assert set(srcs) <= ANIMAL_SRCS, srcs
    # Decorative only: no click handler
    assert all(getattr(img, "on_click", None) is None
               for img in home._animal_images)
    # Rows sit between the difficulty row and the Start button
    column = home.controls[0].content
    assert column.spacing == 0
    items = column.controls
    diff_idx = items.index(home._diff_row)
    start_idx = items.index(home._start_btn)
    for row in home._animal_rows:
        assert diff_idx < items.index(row) < start_idx


def test_home_animals_rerolled_each_time():
    picks = {tuple(sorted(img.src for img in make_home()._animal_images))
             for _ in range(20)}
    assert len(picks) > 1


def test_home_space_between_animals_and_start():
    home = make_home()
    column = home.controls[0].content
    items = column.controls
    # An open space sits between the second animal row and Start
    row_idx = items.index(home._animal_rows[1])
    start_idx = items.index(home._start_btn)
    assert start_idx > row_idx
    fixed = sum((c.height or 0) for c in items[row_idx + 1:start_idx]
                if isinstance(c, ft.Container))
    assert fixed >= 24, fixed


def test_home_exit_is_red_start_style_button():
    calls = []
    home = HomeView(on_start=lambda d, l, t: None,
                    on_exit=lambda: calls.append(True))
    btn = home._exit_btn
    # Same button type, size and style as Start, but red
    assert isinstance(btn, ft.ElevatedButton)
    assert btn.width == home._start_btn.width == 260
    assert btn.height == home._start_btn.height == 40
    assert btn.bgcolor == ft.Colors.RED
    assert btn.color == ft.Colors.WHITE
    # "Exit" label; the ronda-3 EXIT circle is gone from page 1
    assert getattr(home, "_exit_circle", None) is None
    texts = visible_texts(home)
    assert "Exit" in texts
    assert "EXIT" not in texts
    # Tapping it runs the same synchronous exit callback
    assert btn.on_click is not None
    btn.on_click(None)
    assert calls == [True]


# ---------------- Board ----------------

def make_game():
    page = SimpleNamespace(width=400, height=800, update=lambda: None)
    state = GameState()
    controller = SimpleNamespace(on_card_click=lambda cid: None)
    return GameView(page=page, state=state, controller=controller), state


def test_board_turn_asterisk_colors():
    view, state = make_game()
    assert view.turn_asterisk.value == "*"
    assert view.turn_asterisk.size >= 28
    assert view.turn_asterisk.color == ft.Colors.GREEN  # human starts
    state.turn = "robokob"
    view.refresh()
    # Arturo, 2026-12-25: Robokob green on his turn too.
    assert view.turn_asterisk.color == ft.Colors.GREEN
    state.turn = "human"
    view.refresh()
    assert view.turn_asterisk.color == ft.Colors.GREEN


def test_board_no_brand_footer_and_asterisk_kept():
    view, _ = make_game()
    column = view.controls[0].content
    assert column.spacing == 0
    assert view.turn_asterisk in column.controls
    # Arturo, 2026-12-20: no "Smart Choices" footer under the board.
    assert not hasattr(view, "footer_text")
    assert "Smart Choices by Olga Lucia" not in visible_texts(view)


def test_board_cards_show_figure_only_no_text():
    # Arturo, 2026-12-15: flipped cards show NO text sign in any
    # topic (no word, phrase or conjugation); the figure fills
    # the card and the audio still says it.
    from models.deck import Deck
    from services.asset_service import LocalAssetService

    view, state = make_game()
    for topic in ("home", "animals", "phrases", "restaurant", "verbs",
                  "travel", "doctor", "hotel", "shopping", "phonecalls"):
        state.topic = topic
        state.deck = Deck.build_from_items(
            LocalAssetService().get_items(topic, language="es")[:10])
        view.card_controls = []
        view.refresh()
        assert len(view.card_controls) == 20
        for card in state.cards:
            card.is_face_up = True
        view.refresh()
        for container in view.card_controls:
            controls = container.content.controls
            # Figure + hidden red-X overlay (Countries wrong-capital
            # mark); no word/phrase text sign on the card.
            assert len(controls) == 2, (topic, controls)
            image = controls[0]
            assert isinstance(image, ft.Image), (topic, image)
            assert controls[1].visible is False
            assert image.height == int(container.height * 0.94)
            assert image.width == int(container.width * 0.94)


# ---------------- Results ----------------

def test_banner_on_home_and_results_not_board():
    # Arturo, 2026-12-20: artwork banner on home and results;
    # the board (images page) stays banner-free.
    results = make_results()
    srcs = [node.src for c in results.controls for node in walk(c)
            if isinstance(node, ft.Image)]
    assert srcs == ["imagesp/banner_home.jpg"]
    board, _state = make_game()
    board_srcs = [node.src for c in board.controls for node in walk(c)
                  if isinstance(node, ft.Image)]
    assert "imagesp/banner_home.jpg" not in board_srcs


def test_results_level_pill():
    assert "Level: Easy" in visible_texts(make_results("1"))
    assert "Level: Medium" in visible_texts(make_results("2"))
    assert "Level: Hard" in visible_texts(make_results("3"))


def test_results_no_save_or_not_now():
    texts = visible_texts(make_results())
    assert not any("Save" in t for t in texts), texts
    assert "Not now" not in texts


def test_results_store_block_visible_with_gold_link():
    view = make_results()
    texts = visible_texts(view)
    # Store card heading only: the old page footer is gone
    # (Arturo, 2026-12-20), so the name appears exactly once.
    assert texts.count("Smart Choices by Olga Lucia") == 1
    assert not hasattr(view, "_footer")
    assert any("#WalmartPartner" in t for t in texts), texts
    assert "Visit our store" in texts
    # Descriptive storefront button (Walmart Creator compliance);
    # the old generic "Link" label is gone
    assert "Shop my Walmart storefront" in texts
    assert "Link" not in texts
    # Store block is visible right away (no reveal step)
    assert view._store_area.visible in (True, None)
    # Button is gold with dark text, wide enough for its label on
    # one line, and wired to open the store
    assert view._link_btn.bgcolor == Theme.GOLD
    assert view._link_btn.color == Theme.GOLD_TEXT
    assert view._link_btn.width >= 290
    assert view._link_btn.on_click is not None
    assert STORE_URL == "https://walmrt.us/4foTBuE"


def test_results_walmart_compliance_texts():
    view = make_results()
    texts = visible_texts(view)
    # Ad disclosure with the hashtag, right next to the button
    disclosure = "Ad · #WalmartPartner — I may earn a commission"
    assert disclosure in texts
    assert view._disclosure_text.value == disclosure
    # Disclaimer: no implied Walmart sponsorship/endorsement
    disclaimer = "This game is not created or endorsed by Walmart."
    assert disclaimer in texts
    assert view._disclaimer_text.value == disclaimer
    assert view._disclaimer_text.color == ft.Colors.GREY_500
    # Order inside the store block: card, button, disclosure,
    # disclaimer (disclosure pegada al botón, descargo debajo)
    items = view._store_area.controls
    assert items.index(view._link_btn) < items.index(view._disclosure_text)
    assert items.index(view._disclosure_text) < items.index(
        view._disclaimer_text)


def test_results_play_again_and_exit_kept():
    view = make_results()
    texts = visible_texts(view)
    assert "Play again" in texts
    assert "EXIT" in texts
    assert view._exit_circle.on_click is not None


def test_results_visit_our_store_is_red():
    view = make_results()
    assert view._visit_text.value == "Visit our store"
    assert view._visit_text.color == ft.Colors.RED


def _spacer_height_after(items, control):
    nxt = items[items.index(control) + 1]
    assert isinstance(nxt, ft.Container)
    return nxt.height or 0


def test_results_spacing_round2():
    view = make_results()
    column = view.controls[0].content
    assert column.spacing == 0
    items = column.controls
    # A space after Play again and another after the Link/store block
    assert _spacer_height_after(items, view._play_again_btn) >= 20
    assert _spacer_height_after(items, view._store_area) >= 20
    # No brand footer below the EXIT circle (Arturo, 2026-12-20).
    assert view._exit_circle in items
    assert not hasattr(view, "_footer")





# ---------------- Topics (Fruits / Vehicles, 2026-12-08) ----------------

FRUIT_SRCS = {
    "imagesp/fruits/apple.jpg", "imagesp/fruits/banana.jpg",
    "imagesp/fruits/orange.jpg", "imagesp/fruits/grapes.jpg",
    "imagesp/fruits/strawberry.jpg", "imagesp/fruits/pineapple.jpg",
    "imagesp/fruits/watermelon.jpg", "imagesp/fruits/lemon.jpg",
    "imagesp/fruits/pear.jpg", "imagesp/fruits/mango.jpg",
    # Second group (2026-12-09): pool of 20, 10 pairs drawn.
    "imagesp/fruits/peach.jpg", "imagesp/fruits/cherry.jpg",
    "imagesp/fruits/kiwi.jpg", "imagesp/fruits/plum.jpg",
    "imagesp/fruits/coconut.jpg", "imagesp/fruits/avocado.jpg",
    "imagesp/fruits/blueberry.jpg", "imagesp/fruits/raspberry.jpg",
    "imagesp/fruits/fig.jpg", "imagesp/fruits/melon.jpg",
}
VEHICLE_SRCS = {
    "imagesp/vehicles/car.jpg", "imagesp/vehicles/bus.jpg",
    "imagesp/vehicles/train.jpg", "imagesp/vehicles/airplane.jpg",
    "imagesp/vehicles/boat.jpg", "imagesp/vehicles/bicycle.jpg",
    "imagesp/vehicles/motorcycle.jpg", "imagesp/vehicles/truck.jpg",
    "imagesp/vehicles/helicopter.jpg", "imagesp/vehicles/rocket.jpg",
    # Second group (2026-12-09): pool of 20, 10 pairs drawn.
    "imagesp/vehicles/taxi.jpg", "imagesp/vehicles/ambulance.jpg",
    "imagesp/vehicles/firetruck.jpg", "imagesp/vehicles/policecar.jpg",
    "imagesp/vehicles/tractor.jpg", "imagesp/vehicles/scooter.jpg",
    "imagesp/vehicles/metro.jpg", "imagesp/vehicles/balloon.jpg",
    "imagesp/vehicles/tram.jpg", "imagesp/vehicles/submarine.jpg",
}


def test_home_figures_follow_selected_topic():
    home = make_home()
    # Medium activates every topic (Easy/Hard grey some out,
    # Arturo 2026-12-25); this test walks easy and hard topics.
    home._diff_pills["2"][0].on_click(None)
    assert {img.src for img in home._animal_images} <= ANIMAL_SRCS
    home._topic_pills["fruits"][0].on_click(None)
    srcs = [img.src for img in home._animal_images]
    assert len(set(srcs)) == 6, srcs
    assert set(srcs) <= FRUIT_SRCS, srcs
    home._topic_pills["vehicles"][0].on_click(None)
    srcs = [img.src for img in home._animal_images]
    assert len(set(srcs)) == 6, srcs
    assert set(srcs) <= VEHICLE_SRCS, srcs
    for topic in ("nature", "food", "home", "school", "weather",
                  "music", "phrases", "restaurant", "verbs",
                  "colors", "numbers", "family", "body",
                  "clothes", "shapes", "supermarket",
                  "appliances", "travel", "doctor"):
        home._topic_pills[topic][0].on_click(None)
        srcs = [img.src for img in home._animal_images]
        assert len(set(srcs)) == 6, srcs
        assert all(s.startswith(f"imagesp/{topic}/") for s in srcs), srcs
    # Rows sit between the topic selector and the Start button
    column = home.controls[0].content
    items = column.controls
    topic_idx = items.index(home._topic_selector)
    start_idx = items.index(home._start_btn)
    for row in home._animal_rows:
        assert topic_idx < items.index(row) < start_idx


def test_all_topic_assets_resolve():
    # Every item of every topic, in every language: figure and
    # audio files exist under assets/ and the clip duration is
    # registered (Robokob timing depends on it).
    from services.asset_service import LocalAssetService
    from shared.language import AUDIO_DURATIONS, TOPICS

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    service = LocalAssetService()
    assert service.get_categories() == ["animals", "fruits", "vehicles",
                                        "nature", "food", "home",
                                        "school", "weather", "music",
                                        "phrases", "restaurant", "verbs",
                                        "colors", "numbers", "family",
                                        "body", "clothes", "shapes",
                                        "supermarket", "appliances",
                                        "travel", "doctor", "kitchen",
                                        "hotel", "shopping",
                                        "phonecalls", "countries", "vegetables", "letters", "sports", "city", "places", "jobs", "technology", "pastverbs", "expressions", "opposites", "emotions", "arithmetic", "conversations"]
    for topic, data in TOPICS.items():
        # 34 topic pools have 20 items; Letters (2026-12-24) has
        # 27 (A-Z + Ñ). Countries & Capitals
        # (2026-12-20) replaced South America, Central America and
        # Mexico & Caribbean; its capital faces/assets are checked
        # in test_countries_capitals_active.
        expected = 27 if topic == "letters" else 20
        assert len(data["items"]) == expected
        for language in ("en", "es", "fr"):
            items = service.get_items(topic, language=language)
            # Arturo's rule: the Ñ only on the Spanish board.
            pool = expected
            if topic == "letters" and language != "es":
                pool = 26
                assert "enie" not in {it.key for it in items}
            assert len(items) == pool
            assert {it.key for it in items} <= set(data["items"])
            for it in items:
                assert it.label, (topic, it.key, language)
                assert os.path.isfile(os.path.join(assets, it.image_src)), it
                assert os.path.isfile(os.path.join(assets, it.audio_src)), it
                assert it.audio_src in AUDIO_DURATIONS, it


def test_start_game_uses_selected_topic():
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "vehicles")
    assert state.topic == "vehicles"
    assert len(state.cards) == 20
    # Pool of 20 (2026-12-09): 10 distinct pairs drawn at random.
    keys = {c.key for c in state.cards}
    vehicle_pool = {"car", "bus", "train", "airplane", "boat",
                    "bicycle", "motorcycle", "truck", "helicopter",
                    "rocket", "taxi", "ambulance", "firetruck",
                    "policecar", "tractor", "scooter", "metro",
                    "balloon", "tram", "submarine"}
    assert len(keys) == 10 and keys <= vehicle_pool
    # Each key exactly twice (10 pairs), Spanish labels and audios
    for key in keys:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/vehicles/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert labels <= {"Carro", "Autobús", "Tren", "Avión", "Barco",
                      "Bicicleta", "Moto", "Camión", "Helicóptero",
                      "Cohete", "Taxi", "Ambulancia",
                      "Camión de bomberos", "Carro de policía",
                      "Tractor", "Patineta eléctrica", "Metro",
                      "Globo aerostático", "Tranvía", "Submarino"}
    # Home pool grew to 20 (2026-12-09): 10 distinct pairs drawn
    # at random, French labels and audios.
    controller.start_game("3", "fr", "home")
    assert state.topic == "home"
    assert len(state.cards) == 20
    home_pool = {"house", "door", "window", "table", "chair", "bed",
                 "kitchen", "garden", "lamp", "key", "sofa", "mirror",
                 "clock", "television", "refrigerator", "stove",
                 "shower", "stairs", "roof", "fence"}
    home_keys = {c.key for c in state.cards}
    assert len(home_keys) == 10 and home_keys <= home_pool
    for key in home_keys:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/home/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert labels <= {"Maison", "Porte", "Fenêtre", "Table", "Chaise",
                      "Lit", "Cuisine", "Jardin", "Lampe", "Clé",
                      "Canapé", "Miroir", "Horloge", "Télévision",
                      "Réfrigérateur", "Cuisinière", "Douche",
                      "Escalier", "Toit", "Clôture"}
    # Music pool grew to 20 (2026-12-09): 10 distinct pairs drawn
    # at random, Spanish labels and audios.
    controller.start_game("2", "es", "music")
    assert state.topic == "music"
    assert len(state.cards) == 20
    music_pool = {"guitar", "piano", "violin", "drum", "trumpet",
                  "flute", "harp", "accordion", "maracas",
                  "saxophone", "cello", "clarinet", "banjo",
                  "tambourine", "xylophone", "harmonica",
                  "microphone", "headphones", "speaker", "marimba"}
    music_keys = {c.key for c in state.cards}
    assert len(music_keys) == 10 and music_keys <= music_pool
    for key in music_keys:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/music/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert labels <= {"Guitarra", "Piano", "Violín", "Tambor",
                      "Trompeta", "Flauta", "Arpa", "Acordeón",
                      "Maracas", "Saxofón", "Violonchelo",
                      "Clarinete", "Banjo", "Pandereta", "Xilófono",
                      "Armónica", "Micrófono", "Auriculares",
                      "Altavoz", "Marimba"}
    # Phrases pool grew to 20 (2026-12-09): 10 distinct pairs
    # drawn at random, full-sentence labels in the chosen language.
    controller.start_game("1", "fr", "phrases")
    assert state.topic == "phrases"
    assert len(state.cards) == 20
    phrases_pool = {"lake", "park", "library", "market", "coffee",
                    "soccer", "mountains", "letter", "baby", "song",
                    "flowers", "ball", "call", "farm", "birthday",
                    "teeth", "paint", "bride", "save", "birds"}
    phrases_keys = {c.key for c in state.cards}
    assert len(phrases_keys) == 10 and phrases_keys <= phrases_pool
    for key in phrases_keys:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/phrases/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10
    assert labels <= {
        "L'été dernier, nous avons nagé dans le lac.",
        "Je me promène dans le parc chaque matin.",
        "Ma sœur étudie à la bibliothèque.",
        "J'achète des fruits frais au marché.",
        "Je bois du café le matin.",
        "Nous jouons au football le samedi.",
        "Demain, nous irons à la montagne.",
        "Elle écrit une lettre à son amie.",
        "Le bébé rit avec sa maman.",
        "Elle chante une belle chanson.",
        "Nous plantons des fleurs au printemps.",
        "Les enfants jouent avec un ballon.",
        "J'appelle ma mère chaque dimanche.",
        "Le fermier travaille à la ferme.",
        "Nous célébrons son anniversaire aujourd'hui.",
        "Je me brosse les dents avant de dormir.",
        "Elle peint un tableau de la mer.",
        "La mariée porte une robe blanche.",
        "J'économise de l'argent chaque mois.",
        "Les oiseaux chantent le matin."}
    # Restaurant pool grew to 20 (2026-12-09): 10 distinct pairs
    # drawn at random, full-sentence labels in the chosen language.
    controller.start_game("2", "es", "restaurant")
    assert state.topic == "restaurant"
    assert len(state.cards) == 20
    restaurant_pool = {"menu", "table", "water", "special", "steak",
                       "spicy", "dessert", "bill", "delicious",
                       "reservation", "outside", "recommend",
                       "allergy", "onions", "wine", "hotplate",
                       "paycard", "salt", "ready", "thanks"}
    restaurant_keys = {c.key for c in state.cards}
    assert len(restaurant_keys) == 10
    assert restaurant_keys <= restaurant_pool
    for key in restaurant_keys:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/restaurant/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10
    assert labels <= {
        "¿Puedo ver el menú, por favor?",
        "Una mesa para dos, por favor.",
        "Quisiera un vaso de agua.",
        "¿Cuál es el plato del día?",
        "Quiero el bistec, término medio.",
        "¿Este plato es picante?",
        "De postre quiero helado.",
        "La cuenta, por favor.",
        "La comida está deliciosa.",
        "Tengo una reservación para esta noche.",
        "Quisiéramos sentarnos afuera.",
        "¿Qué recomienda usted?",
        "Soy alérgico al maní.",
        "Sin cebolla, por favor.",
        "Una botella de vino tinto, por favor.",
        "Cuidado, el plato está caliente.",
        "Pagaré con tarjeta.",
        "Un poco más de sal, por favor.",
        "Estamos listos para ordenar.",
        "Gracias, todo estuvo excelente."}
    # Verbs deals conjugation labels in the chosen language; its
    # pool grew to 20 (2026-12-09), so a game draws 10 distinct
    # pairs from it.
    controller.start_game("1", "fr", "verbs")
    assert state.topic == "verbs"
    assert len(state.cards) == 20
    verbs_pool = {"be", "do", "get", "eat", "drink", "sleep", "cook",
                  "read", "speak", "listen", "watch", "work", "learn",
                  "teach", "help", "buy", "sell", "close", "swim",
                  "wait"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= verbs_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/verbs/")
               for c in state.cards)
    fr_labels = {
        "Je suis heureuse aujourd'hui.",
        "Je fais mes devoirs.",
        "Elle reçoit un colis.",
        "Elle mange une salade.",
        "Il boit du jus.",
        "Elle dort dans son lit.",
        "Elle cuisine des légumes.",
        "Elle lit un livre.",
        "Il parle avec ses amis.",
        "Elle écoute de la musique.",
        "La famille regarde un film.",
        "Il travaille sur son ordinateur.",
        "Elle apprend dans un livre.",
        "Elle enseigne aux enfants.",
        "Il aide la vieille dame.",
        "Elle achète de la nourriture.",
        "Il vend des fleurs.",
        "Il ferme la porte.",
        "Elle nage dans la piscine.",
        "Il attend patiemment."}
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= fr_labels
    # Animals still the default topic; its pool is 20, so a game
    # draws 10 distinct pairs from it.
    controller.start_game("2", "en")
    assert state.topic == "animals"
    assert len(state.cards) == 20
    pool = {"cat", "dolphin", "duck", "eagle", "hummingbird",
            "leopard", "panda", "parrot", "rabbit", "turtles",
            "dog", "horse", "elephant", "lion", "monkey", "frog",
            "bear", "fox", "owl", "penguin"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= pool


def test_animals_pool_draws_vary_between_games():
    # The draw is random: with fixed seeds, two games deal
    # different sets of 10 pairs from the 20-animal pool.
    import random as _random

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    draws = []
    for seed in (1, 2):
        _random.seed(seed)
        controller.start_game("1", "en", "animals")
        assert len(state.cards) == 20
        keys = {c.key for c in state.cards}
        assert len(keys) == 10
        for key in keys:
            assert sum(1 for c in state.cards if c.key == key) == 2
        draws.append(keys)
    assert draws[0] != draws[1]
    # Fruits pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "en", "fruits")
    fruit_pool = {"apple", "banana", "orange", "grapes", "strawberry",
                  "pineapple", "watermelon", "lemon", "pear", "mango",
                  "peach", "cherry", "kiwi", "plum", "coconut",
                  "avocado", "blueberry", "raspberry", "fig", "melon"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= fruit_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    # Nature pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "en", "nature")
    nature_pool = {"beach", "waterfall", "volcano", "island", "flower",
                   "sun", "moon", "rain", "snow", "tree", "desert",
                   "cave", "star", "leaf", "mountain", "river",
                   "forest", "glacier", "meadow", "cliff"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= nature_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    # Food pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "es", "food")
    food_pool = {"bread", "cheese", "egg", "cake", "pizza", "soup",
                 "rice", "salad", "chicken", "fish", "pasta",
                 "hamburger", "sandwich", "icecream", "chocolate",
                 "honey", "butter", "yogurt", "pancake", "sausage"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= food_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/food/")
               for c in state.cards)
    # Home pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "en", "home")
    home_pool = {"house", "door", "window", "table", "chair", "bed",
                 "kitchen", "garden", "lamp", "key", "sofa", "mirror",
                 "clock", "television", "refrigerator", "stove",
                 "shower", "stairs", "roof", "fence"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= home_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    # School pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "es", "school")
    school_pool = {"book", "pencil", "backpack", "notebook", "ruler",
                   "scissors", "desk", "blackboard", "eraser", "globe",
                   "pen", "crayons", "glue", "map", "calculator",
                   "dictionary", "chalk", "bell", "flag", "teacher"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= school_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/school/")
               for c in state.cards)
    # Weather pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "fr", "weather")
    weather_pool = {"rainbow", "storm", "lightning", "cloud",
                    "wind", "fog", "hail", "frost", "sunrise",
                    "umbrella", "sunset", "thunder", "snowflake",
                    "puddle", "blizzard", "drizzle", "thermometer",
                    "icicle", "aurora", "tornado"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= weather_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/weather/")
               for c in state.cards)
    # Music pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "en", "music")
    music_pool = {"guitar", "piano", "violin", "drum", "trumpet",
                  "flute", "harp", "accordion", "maracas",
                  "saxophone", "cello", "clarinet", "banjo",
                  "tambourine", "xylophone", "harmonica",
                  "microphone", "headphones", "speaker", "marimba"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= music_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/music/")
               for c in state.cards)
    # Phrases pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "en", "phrases")
    phrases_pool = {"lake", "park", "library", "market", "coffee",
                    "soccer", "mountains", "letter", "baby", "song",
                    "flowers", "ball", "call", "farm", "birthday",
                    "teeth", "paint", "bride", "save", "birds"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= phrases_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/phrases/")
               for c in state.cards)
    assert all(c.label.endswith(".") for c in state.cards)
    # Restaurant pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "fr", "restaurant")
    restaurant_pool = {"menu", "table", "water", "special", "steak",
                       "spicy", "dessert", "bill", "delicious",
                       "reservation", "outside", "recommend",
                       "allergy", "onions", "wine", "hotplate",
                       "paycard", "salt", "ready", "thanks"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= restaurant_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/restaurant/")
               for c in state.cards)
    # Verbs pool also grew to 20: 10 distinct pairs drawn.
    controller.start_game("1", "es", "verbs")
    verbs_pool = {"be", "do", "get", "eat", "drink", "sleep", "cook",
                  "read", "speak", "listen", "watch", "work", "learn",
                  "teach", "help", "buy", "sell", "close", "swim",
                  "wait"}
    drawn = {c.key for c in state.cards}
    assert len(state.cards) == 20
    assert len(drawn) == 10 and drawn <= verbs_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/verbs/")
               for c in state.cards)


def test_play_again_asks_same_cards_or_new_mix():
    calls = []
    state = GameState()
    state.human_score = 6
    state.robokob_score = 4
    view = ResultsView(
        state=state,
        on_same_cards=lambda: calls.append("same"),
        on_new_mix=lambda: calls.append("new"),
        on_home=lambda: calls.append("home"),
    )
    assert "Play again" in visible_texts(view)
    assert "What would you like to do?" not in visible_texts(view)
    # Tapping Play again swaps it for the question (store + EXIT stay)
    view._play_again_btn.on_click(None)
    texts = visible_texts(view)
    assert "What would you like to do?" in texts
    assert "Same cards" in texts and "New mix" in texts
    assert "Home" in texts
    assert "Shop my Walmart storefront" in texts
    assert "EXIT" in texts
    # Three big buttons, same size, stacked in this exact order
    # (Arturo, 2026-12-09): Home, Same cards, New mix
    buttons = [c for c in view._ask_area.controls
               if isinstance(c, ft.ElevatedButton)]
    assert [b.content for b in buttons] == ["Home", "Same cards", "New mix"]
    assert len({(b.width, b.height) for b in buttons}) == 1
    view._home_btn.on_click(None)
    view._same_cards_btn.on_click(None)
    view._new_mix_btn.on_click(None)
    assert calls == ["home", "same", "new"]


def test_replay_same_cards_keeps_pairs_new_mix_redraws():
    import random as _random

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    _random.seed(7)
    controller.start_game("2", "es", "animals")
    first = {c.key for c in state.cards}
    assert len(first) == 10
    assert set(state.last_item_keys) == first
    state.human_score = 5
    # Same cards: identical 10 pairs, scores reset, same settings
    controller.play_again(same_cards=True)
    assert {c.key for c in state.cards} == first
    assert len(state.cards) == 20
    assert state.human_score == 0 and state.robokob_score == 0
    assert (state.difficulty, state.language, state.topic) == ("2", "es", "animals")
    assert all(not c.is_matched and not c.is_face_up for c in state.cards)
    # New mix: fresh draw from the pool (seeded to differ)
    _random.seed(99)
    controller.play_again(same_cards=False)
    redrawn = {c.key for c in state.cards}
    assert len(redrawn) == 10
    assert redrawn != first
    assert set(state.last_item_keys) == redrawn


# ---------------- Optional pronunciation practice ----------------

def test_speech_matching_is_tolerant():
    from services.speech_service import matches, normalize

    assert normalize("¡Delfín!") == "delfin"
    # One word: accents/case/punctuation never matter
    assert matches("delfin", "Delfín")
    assert matches("The cat!", "Cat")
    assert not matches("dog", "Cat")
    assert not matches("", "Cat")
    # Phrases: saying the key part counts
    assert matches("ayer estuve en la playa",
                   "Ayer estuve en la playa.")
    assert matches("estuve playa", "Ayer estuve en la playa.")
    assert not matches("manana viajaremos", "Ayer estuve en la playa.")
    # Conjugations (Verbs): infinitive + one form is enough
    assert matches("comer yo como", "comer: yo como, él come")
    assert matches("manger je mange", "manger : je mange, il mange")
    assert not matches("beber yo bebo", "comer: yo como, él come")


def test_say_it_button_only_after_human_pair():
    import asyncio

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    class FakeSpeech:
        def __init__(self, status, heard=""):
            self.status, self.heard = status, heard
            self.calls = []

        async def listen_once(self, target, language):
            self.calls.append((target, language))
            return (self.status, self.heard)

    async def scenario():
        state = GameState()
        fake = FakeSpeech("match", "gato")
        controller = GameController(
            state=state,
            asset_service=LocalAssetService(),
            audio_service=SimpleNamespace(
                play=lambda src: asyncio.sleep(0),
                wait_idle=lambda: asyncio.sleep(0)),
            robokob=RobokobController(),
            navigate=lambda path: None,
            speech_service=fake,
        )
        controller.start_game("2", "es", "animals")
        view, _ = make_game()
        view.state = state
        state.subscribe(view.refresh)
        # No offer before any pair: the button is still there,
        # in the same fixed spot and size, pale red and with
        # no click handler, so the board does not move.
        assert state.practice_label == ""
        view.refresh()
        assert view.practice_area.visible is True
        assert view.practice_area.height == 68
        assert view.say_it_button.width == 200
        assert view.say_it_button.height == 42
        assert view.say_it_button.bgcolor == ft.Colors.RED_200
        assert view.say_it_button.on_click is None
        assert view.say_it_text.value == "🎤 Say it"

        # Human flips a matching pair
        by_key = {}
        for c in state.cards:
            by_key.setdefault(c.key, []).append(c)
        pair = next(iter(by_key.values()))
        controller.on_card_click(pair[0].id)
        controller.on_card_click(pair[1].id)
        await asyncio.sleep(1.0)  # _compare_two resolves
        assert state.human_score == 1
        assert state.turn == "human"  # classic rule untouched
        assert state.practice_label == pair[0].label
        view.refresh()
        # Same spot and size as before, now pale green and
        # clickable; the board never moved.
        assert view.practice_area.visible is True
        assert view.practice_area.height == 68
        assert view.say_it_button.width == 200
        assert view.say_it_button.height == 42
        assert view.say_it_button.bgcolor == ft.Colors.GREEN_200
        assert view.say_it_button.on_click is not None
        assert view.say_it_text.value == "🎤 Say it"

        # Optional: tapping listens once and praises a match
        controller.on_say_it()
        await asyncio.sleep(0.1)
        assert fake.calls == [(pair[0].label, "es")]
        assert state.practice_message == "Great job!"
        assert state.practice_label == ""
        # After the praise the button goes back to pale red,
        # still in the same fixed spot.
        view.refresh()
        assert view.practice_area.height == 68
        assert view.say_it_button.bgcolor == ft.Colors.RED_200
        assert view.say_it_button.on_click is None

        # Playing on dismisses the offer; game never blocks
        other = next(c for c in state.cards if not c.is_matched)
        state.practice_label = "Gato"
        controller.on_card_click(other.id)
        assert state.practice_label == ""

    asyncio.run(scenario())


def test_say_it_unavailable_never_blocks():
    import asyncio

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    class NoMic:
        async def listen_once(self, target, language):
            return ("unavailable", "")

    async def scenario():
        state = GameState()
        controller = GameController(
            state=state,
            asset_service=LocalAssetService(),
            audio_service=SimpleNamespace(
                play=lambda src: asyncio.sleep(0),
                wait_idle=lambda: asyncio.sleep(0)),
            robokob=RobokobController(),
            navigate=lambda path: None,
            speech_service=NoMic(),
        )
        controller.start_game("2", "en", "animals")
        state.practice_label = "Cat"
        controller.on_say_it()
        await asyncio.sleep(0.1)
        assert "not available" in state.practice_message
        assert state.practice_label == ""
        assert state.turn == "human" and not state.locked

    asyncio.run(scenario())



def test_colors_numbers_pools_draw_ten_pairs():
    # Colors and Numbers (2026-12-10): pools of 20, each game
    # draws 10 distinct pairs, labels/audio in the chosen language.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "colors")
    assert state.topic == "colors"
    assert len(state.cards) == 20
    colors_pool = {"red", "blue", "green", "yellow", "orange",
                   "purple", "pink", "brown", "black", "white",
                   "gray", "gold", "silver", "turquoise", "beige",
                   "maroon", "navy", "lime", "coral", "lavender"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= colors_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/colors/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/colors/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Ella lleva un traje de baño rojo.", "Él lleva un traje azul.", "Ella lleva un vestido de noche verde.",
        "Ella lleva un vestido amarillo.", "Ella lleva un traje de baño naranja.", "Ella lleva un vestido de noche morado.",
        "Ella lleva un vestido rosa.", "Él lleva una chaqueta marrón.", "Ella lleva un vestido de noche negro.",
        "Ella lleva un vestido blanco.", "Él lleva un traje gris.", "Ella lleva un vestido de noche dorado.",
        "Ella lleva una cartera plateada.", "Ella lleva un traje de baño turquesa.", "Él lleva un abrigo beige.",
        "Ella lleva un vestido de noche granate.", "Ella lleva un pantalón azul marino.", "Ella lleva un vestido verde lima.",
        "Ella lleva un vestido coral.", "Ella lleva un vestido lavanda.",}
    controller.start_game("1", "fr", "numbers")
    assert state.topic == "numbers"
    assert len(state.cards) == 20
    numbers_pool = {"one", "two", "three", "four", "five", "six",
                    "seven", "eight", "nine", "ten", "eleven",
                    "twelve", "thirteen", "fourteen", "fifteen",
                    "sixteen", "seventeen", "eighteen", "nineteen",
                    "twenty"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= numbers_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/numbers/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/numbers/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Un", "Deux", "Trois", "Quatre", "Cinq", "Six", "Sept",
        "Huit", "Neuf", "Dix", "Onze", "Douze", "Treize",
        "Quatorze", "Quinze", "Seize", "Dix-sept", "Dix-huit",
        "Dix-neuf", "Vingt"}


def test_family_body_pools_draw_ten_pairs():
    # Family and Body (2026-12-10): pools of 20, each game
    # draws 10 distinct pairs, labels/audio in the chosen language.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "family")
    assert state.topic == "family"
    assert len(state.cards) == 20
    family_pool = {"mother", "father", "sister", "brother",
                   "grandmother", "grandfather", "son", "daughter",
                   "aunt", "uncle", "cousin", "husband", "wife",
                   "children", "parents", "twins", "friend",
                   "neighbor", "baby", "family"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= family_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/family/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/family/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Mamá", "Papá", "Hermana", "Hermano", "Abuela", "Abuelo",
        "Hijo", "Hija", "Tía", "Tío", "Primos", "Esposo", "Esposa",
        "Niños", "Padres", "Gemelas", "Amigas", "Vecina", "Bebé",
        "Familia"}
    controller.start_game("1", "fr", "body")
    assert state.topic == "body"
    assert len(state.cards) == 20
    body_pool = {"head", "eye", "nose", "mouth", "ear", "hand",
                 "foot", "arm", "leg", "hair", "tooth", "finger",
                 "shoulder", "knee", "back", "eyebrows", "stomach",
                 "neck", "elbow", "toe"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= body_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/body/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/body/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Tête", "Œil", "Nez", "Bouche", "Oreille", "Main", "Pied",
        "Bras", "Jambe", "Cheveux", "Dent", "Doigt", "Épaule",
        "Genou", "Dos", "Ce sont les sourcils.", "Ventre", "Cou",
        "Coude", "Orteil"}


def test_clothes_shapes_pools_draw_ten_pairs():
    # Clothes and Shapes (2026-12-10): pools of 20, each game
    # draws 10 distinct pairs, labels/audio in the chosen language.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "clothes")
    assert state.topic == "clothes"
    assert len(state.cards) == 20
    clothes_pool = {"shirt", "pants", "dress", "shoes", "hat",
                    "jacket", "skirt", "socks", "gloves", "scarf",
                    "sweater", "jeans", "boots", "pajamas",
                    "swimsuit", "tie", "belt", "coat", "shorts",
                    "blouse"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= clothes_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/clothes/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/clothes/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Camisa", "Pantalón", "Vestido", "Zapatos", "Sombrero",
        "Chaqueta", "Falda", "Medias", "Guantes", "Bufanda",
        "Suéter", "Jeans", "Botas", "Esta es la piyama.", "Traje de baño",
        "Corbata", "Cinturón", "Abrigo", "Pantalón corto", "Blusa"}
    controller.start_game("1", "fr", "shapes")
    assert state.topic == "shapes"
    assert len(state.cards) == 20
    shapes_pool = {"circle", "square", "triangle", "rectangle",
                   "oval", "trapezoid", "diamond", "pentagon",
                   "hexagon", "octagon", "cube", "sphere",
                   "cylinder", "cone", "pyramid", "crescent",
                   "arrow", "cross", "spiral", "starshape"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= shapes_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/shapes/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/shapes/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Cercle", "Carré", "Triangle", "Rectangle", "Ovale",
        "Trapèze", "Losange", "Pentagone", "Hexagone", "Octogone",
        "Cube", "Sphère", "Cylindre", "Cône", "Pyramide",
        "Croissant", "Flèche", "Croix", "Spirale", "Étoile"}


def test_supermarket_appliances_pools_draw_ten_pairs():
    # Supermarket and Appliances (2026-12-10): pools of 20, each
    # game draws 10 distinct pairs, labels/audio in the language.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "supermarket")
    assert state.topic == "supermarket"
    assert len(state.cards) == 20
    supermarket_pool = {"cart", "aisle", "cashier", "receipt", "bag",
                        "shelf", "price", "discount", "coupon",
                        "checkout", "basket", "freezer", "bakery",
                        "butcher", "produce", "dairy", "bottle", "box",
                        "scale", "marketbag"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= supermarket_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/supermarket/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/supermarket/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Carrito", "Pasillo", "Cajera", "Recibo", "Bolsa", "Estante",
        "Precio", "Descuento", "Cupón", "Caja registradora",
        "Canasta", "Congelador", "Panadería", "Carnicero",
        "Frutas y verduras", "Lácteos", "Botella", "Caja", "Balanza",
        "Bolsa de mercado"}
    controller.start_game("1", "fr", "appliances")
    assert state.topic == "appliances"
    assert len(state.cards) == 20
    appliances_pool = {"microwave", "oven", "washer", "dryer",
                       "dishwasher", "vacuum", "blender", "toaster",
                       "coffeemaker", "airconditioner", "fan",
                       "homerobot", "iron", "hairdryer",
                       "sewingmachine", "kettle", "juicer", "mixer",
                       "smartrefrigerator", "waterheater"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= appliances_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/appliances/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/appliances/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Micro-ondes", "Four", "Lave-linge", "Sèche-linge",
        "Lave-vaisselle", "Aspirateur", "Mixeur", "Grille-pain",
        "Cafetière", "Climatiseur", "Ventilateur", "Robot domestique",
        "Fer à repasser", "Sèche-cheveux", "Machine à coudre",
        "Bouilloire", "Presse-agrumes", "Batteur",
        "Réfrigérateur intelligent",
        "Chauffe-eau"}


def test_travel_doctor_pools_draw_ten_pairs():
    # Travel and Doctor (2026-12-10): conversational topics,
    # pools of 20, 10 distinct pairs, sentence labels/audio.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "travel")
    assert state.topic == "travel"
    assert len(state.cards) == 20
    travel_pool = {"ticket", "passport", "checkin", "luggage",
                   "boarding", "gate", "seat", "delayed", "security",
                   "customs", "baggageclaim", "hotel", "taxi", "map",
                   "exchange", "lost", "departure", "arrival",
                   "guide", "souvenir"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= travel_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/travel/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/travel/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Aquí está mi tiquete.", "¿Dónde está mi pasaporte?",
        "Necesito registrarme.", "Este es mi equipaje.",
        "El embarque empieza a las seis.",
        "¿En qué puerta sale mi vuelo?",
        "Quisiera un asiento de ventana.", "El vuelo está retrasado.",
        "Por favor, quítese los zapatos.",
        "No tengo nada que declarar.", "¿Dónde reclamo el equipaje?",
        "Tengo una reservación de hotel.", "Lléveme al aeropuerto.",
        "¿Puede mostrarme en el mapa?", "Necesito cambiar dinero.",
        "Perdí mi pasaporte.", "¿A qué hora es la salida?",
        "Llegamos al mediodía.", "El guía habla español.",
        "Compré un recuerdo."}
    controller.start_game("1", "fr", "doctor")
    assert state.topic == "doctor"
    assert len(state.cards) == 20
    doctor_pool = {"headache", "fever", "cough", "appointment",
                   "pharmacy", "prescription", "stomachache",
                   "toothache", "dizzy", "pressure", "vaccine",
                   "emergency", "sick", "medicine", "nurse",
                   "hospital", "rest", "backache", "throat", "better"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= doctor_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/doctor/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/doctor/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "J'ai mal à la tête.", "J'ai de la fièvre.", "Je tousse.",
        "J'ai besoin d'un rendez-vous.", "Où est la pharmacie ?",
        "Voici mon ordonnance.", "J'ai mal au ventre.",
        "J'ai mal aux dents.", "Je me sens étourdi.",
        "Vérifiez ma tension, s'il vous plaît.",
        "J'ai besoin d'un vaccin.", "C'est une urgence.",
        "Je me sens malade aujourd'hui.",
        "Prenez ce médicament deux fois par jour.",
        "L'infirmière est très gentille.",
        "L'hôpital est près d'ici.", "Vous devez vous reposer.",
        "J'ai mal au dos.", "J'ai mal à la gorge.",
        "Je me sens beaucoup mieux."}


def test_kitchen_hotel_pools_draw_ten_pairs():
    # Kitchen (words) and Hotel (2026-12-11): conversational
    # topic, pools of 20, 10 distinct pairs.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "es", "kitchen")
    assert state.topic == "kitchen"
    assert len(state.cards) == 20
    kitchen_pool = {"sink", "fridge", "stove", "oven", "table",
                    "chair", "spoon", "fork", "knife", "plate",
                    "cup", "pot", "pan", "cabinet", "kettle",
                    "towel", "trashcan", "cuttingboard", "sponge",
                    "dishrack"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= kitchen_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/kitchen/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/kitchen/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Lavaplatos", "Refrigerador", "Estufa", "Horno", "Mesa",
        "Silla", "Cuchara", "Tenedor", "Cuchillo", "Plato", "Taza",
        "Olla", "Sartén", "Gabinete", "Tetera", "Toalla",
        "Basurero", "Tabla de cortar", "Esponja", "Escurridor"}
    controller.start_game("1", "fr", "hotel")
    assert state.topic == "hotel"
    assert len(state.cards) == 20
    hotel_pool = {"reservation", "checkin", "checkout", "key",
                  "towels", "breakfast", "wifi", "elevator",
                  "roomservice", "paynow", "stay", "single",
                  "double", "aircon", "quiet", "view", "luggage",
                  "pool", "reception", "wakeup"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= hotel_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/fr/hotel/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/hotel/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "J'ai une réservation.", "Je voudrais m'enregistrer.",
        "Le départ est à onze heures.",
        "Voici la clé de votre chambre.",
        "J'ai besoin de serviettes propres.",
        "À quelle heure est le petit-déjeuner ?",
        "Quel est le mot de passe du Wi-Fi ?",
        "Où est l'ascenseur ?",
        "Je voudrais le service en chambre.",
        "Je voudrais payer maintenant.",
        "Je resterai trois nuits.",
        "J'ai besoin d'une chambre simple.",
        "Nous avons besoin d'une chambre double.",
        "La climatisation ne fonctionne pas.",
        "Je voudrais une chambre calme.",
        "La chambre a une belle vue.",
        "Veuillez monter mes bagages.", "Où est la piscine ?",
        "La réception est ouverte toute la nuit.",
        "Réveillez-moi à sept heures, s'il vous plaît."}



def test_shopping_phonecalls_pools_draw_ten_pairs():
    # Shopping and Phone Calls (2026-12-12): conversational
    # topics, pools of 20, 10 distinct pairs.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    controller.start_game("1", "en", "shopping")
    assert state.topic == "shopping"
    assert len(state.cards) == 20
    shopping_pool = {"price", "card", "cash", "size", "tryon",
                     "discount", "receipt", "bag", "return", "color",
                     "open", "close", "looking", "help", "expensive",
                     "cheaper", "gift", "sale", "change", "fitting"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= shopping_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/shopping/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/shopping/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "How much is this?", "Can I pay by card?",
        "I will pay in cash.", "Do you have a bigger size?",
        "Can I try it on?", "Is there a discount today?",
        "I need the receipt, please.", "I do not need a bag.",
        "I would like to return this.", "Do you have it in blue?",
        "What time do you open?", "What time do you close?",
        "I am just looking, thank you.",
        "Can you help me, please?", "That is too expensive.",
        "Do you have a cheaper one?",
        "I would like to buy a gift.",
        "Everything is on sale today.", "Keep the change.",
        "Where is the fitting room?"}
    controller.start_game("1", "es", "phonecalls")
    assert state.topic == "phonecalls"
    assert len(state.cards) == 20
    phone_pool = {"hello", "callback", "hear", "voicemail", "number",
                  "calling", "busy", "wrong", "hold", "text",
                  "battery", "silent", "video", "ambulance", "speak",
                  "later", "ringing", "missed", "charger", "goodbye"}
    drawn = {c.key for c in state.cards}
    assert len(drawn) == 10 and drawn <= phone_pool
    for key in drawn:
        assert sum(1 for c in state.cards if c.key == key) == 2
    assert all(c.audio_src.startswith("audio/es/phonecalls/")
               for c in state.cards)
    assert all(c.image_src.startswith("imagesp/phonecalls/")
               for c in state.cards)
    labels = {c.label for c in state.cards}
    assert len(labels) == 10 and labels <= {
        "Hola, ¿quién habla?", "¿Puede devolverme la llamada?",
        "No le escucho bien.", "Por favor, deje un mensaje.",
        "¿Cuál es su número de teléfono?",
        "Estoy llamando desde casa.", "La línea está ocupada.",
        "Perdón, número equivocado.", "Por favor, espere un momento.",
        "Le enviaré un mensaje de texto.",
        "La batería de mi teléfono está baja.",
        "Mi teléfono está en silencio.", "Hagamos una videollamada.",
        "Por favor, llame una ambulancia.",
        "¿Puedo hablar con Olga?", "Te llamaré más tarde.",
        "El teléfono está sonando.", "Tiene una llamada perdida.",
        "Necesito el cargador de mi teléfono.",
        "Adiós, hablamos pronto."}



def test_removed_flag_topics_not_offered():
    # Arturo confirmed 2026-12-20: South America, Central America
    # and Mexico & Caribbean are replaced by Countries & Capitals.
    # Their assets stay in the repo, but they are not offered.
    from services.asset_service import LocalAssetService
    from shared.language import TOPICS

    for topic in ("southamerica", "centralamerica", "mexicocaribbean"):
        assert topic not in TOPICS
        assert topic not in LocalAssetService().get_categories()
    assert TOPICS["countries"]["label"] == "Countries & Capitals"

def test_audio_queue_never_drops_a_clip():
    # Web/Safari bug (2026-12-16): Robokob's second card flipped in
    # silence. Clips must queue, not drop, and play() must wait for
    # the clip's real "completed" event — in the web build the clip
    # downloads first, so the nominal duration on the server clock
    # ends before the sound does and the next clip gets swallowed.
    import asyncio
    import services.audio_service as audio_module

    created = []
    finished = []

    class FakeAudio:
        def __init__(self, **kwargs):
            created.append(kwargs["src"])
            if kwargs.get("autoplay"):
                callback = kwargs["on_state_change"]
                src = kwargs["src"]

                async def complete_later():
                    # Download lag: finishes well after the nominal
                    # 0.05 s duration the server clock expects.
                    await asyncio.sleep(0.2)
                    finished.append(src)
                    callback(SimpleNamespace(state="completed"))

                asyncio.get_running_loop().create_task(complete_later())

    real_audio = audio_module.fta.Audio
    real_duration = audio_module.audio_duration
    audio_module.fta.Audio = FakeAudio
    audio_module.audio_duration = lambda src: 0.05
    try:
        service = audio_module.AudioService(page=None)

        async def two_rapid_plays():
            # Second play arrives while the first is still sounding,
            # exactly like Robokob's second flip on the web. The
            # second player must not even be created until the
            # first clip has really completed.
            await asyncio.gather(
                service.play("audio/cat.mp3"),
                service.play("audio/dog.mp3"),
            )
            await service.wait_idle()

        asyncio.run(two_rapid_plays())
    finally:
        audio_module.fta.Audio = real_audio
        audio_module.audio_duration = real_duration
    assert created == ["audio/cat.mp3", "audio/dog.mp3"], created
    assert finished == ["audio/cat.mp3", "audio/dog.mp3"], finished


def test_audio_preload_web_only():
    # Board clips get one player each at game start in the web
    # build so Robokob's flips play from cache on elements iOS
    # has unlocked; on Android (local assets) preload is a no-op
    # and holds no native players.
    import services.audio_service as audio_module

    created = []

    class FakeAudio:
        def __init__(self, **kwargs):
            created.append((kwargs["src"], kwargs["autoplay"],
                            kwargs["volume"]))

    real_audio = audio_module.fta.Audio
    audio_module.fta.Audio = FakeAudio
    try:
        web_service = audio_module.AudioService(
            page=SimpleNamespace(web=True))
        web_service.preload(
            ["audio/cat.mp3", "audio/cat.mp3", "audio/dog.mp3", ""])
        # One muted player per distinct clip (muted for the
        # unlock pass; volume goes to 1 at real playback).
        assert created == [("audio/cat.mp3", False, 0),
                           ("audio/dog.mp3", False, 0)], created

        created.clear()
        app_service = audio_module.AudioService(
            page=SimpleNamespace(web=False))
        app_service.preload(["audio/cat.mp3"])
        assert created == [], created
    finally:
        audio_module.fta.Audio = real_audio


def test_audio_web_unlocks_and_reuses_board_players():
    # Safari/iOS bug (2026-12-16): Chrome on Windows sounded
    # fine, but on iPhone Safari Robokob's second voice never
    # played. iOS only plays media elements unlocked by a user
    # gesture; a new player per clip is born locked and by
    # Robokob's second flip the last tap is too old. The web
    # build must unlock every board clip's element muted right
    # after preload (Start tap) and reuse those same players
    # for real playback, Robokob included.
    import asyncio
    import services.audio_service as audio_module

    instances = []
    events = []

    class FakeAudio:
        def __init__(self, **kwargs):
            self.src = kwargs.get("src")
            self.autoplay = kwargs.get("autoplay", False)
            self.volume = kwargs.get("volume")
            self.release_mode = kwargs.get("release_mode")
            self.callback = kwargs.get("on_state_change")
            instances.append(self)

        async def play(self, position=0):
            events.append(("play", self.src, self.volume))
            if self.volume:
                callback = self.callback

                async def complete_later():
                    await asyncio.sleep(0.05)
                    callback(SimpleNamespace(state="completed"))

                asyncio.get_running_loop().create_task(complete_later())

        async def pause(self):
            events.append(("pause", self.src, self.volume))

        async def seek(self, position=0):
            events.append(("seek", self.src, self.volume))

    real_audio = audio_module.fta.Audio
    real_duration = audio_module.audio_duration
    audio_module.fta.Audio = FakeAudio
    audio_module.audio_duration = lambda src: 0.05
    try:
        page = SimpleNamespace(web=True, services=[],
                               update=lambda: None)
        service = audio_module.AudioService(page=page)

        async def game():
            # Start tap: preload + muted unlock of both clips.
            service.preload(["audio/cat.mp3", "audio/dog.mp3",
                             "audio/cat.mp3"])
            await asyncio.sleep(0.05)
            # Human flip, then Robokob's two scheduled flips,
            # the second repeating the first clip (a pair).
            await service.play("audio/cat.mp3")
            await service.play("audio/dog.mp3")
            await service.play("audio/dog.mp3")
            await service.wait_idle()

        asyncio.run(game())
    finally:
        audio_module.fta.Audio = real_audio
        audio_module.audio_duration = real_duration
    # One player per distinct clip, attached to page.services
    # (official pattern; never the overlay), STOP so the
    # unlocked element persists.
    assert len(instances) == 2, instances
    assert page.services == instances, page.services
    assert all(str(p.release_mode).lower().endswith("stop")
               for p in instances), instances
    # Unlock pass first: every clip played muted, paused, rewound.
    assert events[:6] == [
        ("play", "audio/cat.mp3", 0), ("pause", "audio/cat.mp3", 0),
        ("seek", "audio/cat.mp3", 0),
        ("play", "audio/dog.mp3", 0), ("pause", "audio/dog.mp3", 0),
        ("seek", "audio/dog.mp3", 0),
    ], events
    # Then real playback at volume 1 on the same players.
    assert events[6:] == [
        ("play", "audio/cat.mp3", 1),
        ("play", "audio/dog.mp3", 1),
        ("play", "audio/dog.mp3", 1),
    ], events


def test_third_tap_ignored_while_pair_resolves():
    # Arturo asked (2026-12-16): once the player flipped his two
    # cards, the board must stay blocked in case he taps a third.
    # The lock must be set synchronously in the second tap, not
    # only inside the scheduled _compare_two task, or a fast
    # third tap could slip in before that task runs.
    import asyncio

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService

    async def scenario():
        state = GameState()
        controller = GameController(
            state=state,
            asset_service=LocalAssetService(),
            audio_service=SimpleNamespace(
                play=lambda src: asyncio.sleep(0),
                wait_idle=lambda: asyncio.sleep(0)),
            robokob=RobokobController(),
            navigate=lambda path: None,
        )
        controller.start_game("2", "en", "animals")
        # Two cards that do NOT match, so the turn passes after.
        first = state.cards[0]
        second = next(c for c in state.cards if c.key != first.key)
        third = next(c for c in state.cards
                     if c.id not in (first.id, second.id))

        controller.on_card_click(first.id)
        assert not state.locked  # one card up: still playable
        controller.on_card_click(second.id)
        # Blocked immediately, before _compare_two gets to run.
        assert state.locked
        # Third tap right away, and again mid-resolution: ignored.
        controller.on_card_click(third.id)
        assert not third.is_face_up
        assert state.flipped_ids == [first.id, second.id]
        await asyncio.sleep(0.4)  # pair still resolving (0.8s)
        controller.on_card_click(third.id)
        assert not third.is_face_up
        assert state.flipped_ids == [first.id, second.id]

        await asyncio.sleep(0.8)  # resolution finishes
        assert not first.is_face_up and not second.is_face_up
        assert state.flipped_ids == []
        # Miss -> Robokob's turn, board blocked for the human.
        assert state.turn == "robokob"
        controller.on_card_click(third.id)
        assert not third.is_face_up

    asyncio.run(scenario())


def test_countries_capitals_active():
    # Approved and activated 2026-12-20: 20 countries with country
    # and capital phrases in EN/ES/FR, offered in the home selector;
    # all 40 figures and 120 audios exist with durations registered.
    import random as _random

    from shared.language import COUNTRIES, TOPICS, choose_country_keys
    from services.asset_service import LocalAssetService

    assert "countries" in TOPICS
    assert LocalAssetService().get_categories()[-14:] == ["countries", "vegetables", "letters", "sports", "city", "places", "jobs", "technology", "pastverbs", "expressions", "opposites", "emotions", "arithmetic", "conversations"]
    assert len(TOPICS) == 40
    for topic in ("southamerica", "centralamerica", "mexicocaribbean"):
        assert topic not in TOPICS
    fixed, rotating, items = (COUNTRIES["fixed"], COUNTRIES["rotating"],
                              COUNTRIES["items"])
    assert fixed == ["colombia", "unitedstates", "mexico", "spain",
                     "france"]
    assert len(rotating) == 15 and len(items) == 20
    assert set(fixed) | set(rotating) == set(items)
    assert not set(fixed) & set(rotating)
    for key, faces in items.items():
        for face in ("country", "capital"):
            assert set(faces[face]) == {"en", "es", "fr"}, (key, face)
            assert all(faces[face].values()), (key, face)
    assert items["peru"]["country"]["es"] == "Este es Perú."
    assert items["peru"]["capital"]["es"] == "Su capital es Lima."
    assert items["spain"]["country"]["es"] == "Esta es España."
    assert items["spain"]["country"]["fr"] == "C'est l'Espagne."

    # Every draw: the 5 fixed + 5 distinct rotating.
    for seed in range(20):
        keys = choose_country_keys(_random.Random(seed))
        assert len(keys) == 10 and len(set(keys)) == 10
        assert set(fixed) <= set(keys)
        assert len(set(keys) & set(rotating)) == 5

    # Pair assets: both faces share the country key; paths relative.
    pairs = LocalAssetService().get_country_pairs(language="es",
                                                  keys=fixed)
    assert len(pairs) == 5
    country, capital = pairs[0]
    assert country.key == capital.key == "colombia"
    assert (country.face, capital.face) == ("country", "capital")
    assert country.image_src == "imagesp/countries/colombia.jpg"
    assert capital.image_src == "imagesp/countries/colombia_capital.jpg"
    assert country.audio_src == "audio/es/countries/colombia.mp3"
    assert capital.audio_src == "audio/es/countries/colombia_capital.mp3"
    assert country.label == "Esta es Colombia."
    assert capital.label == "Su capital es Bogotá."

    from shared.language import AUDIO_DURATIONS

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    for language in ("en", "es", "fr"):
        for country_item, capital_item in (
                LocalAssetService().get_country_pairs(language=language)):
            for item in (country_item, capital_item):
                assert os.path.isfile(os.path.join(assets, item.image_src)), item
                assert os.path.isfile(os.path.join(assets, item.audio_src)), item
                assert item.audio_src in AUDIO_DURATIONS, item


def test_countries_board_pairs_country_with_capital():
    # Board: 20 cards, each country key exactly twice (one country
    # face, one capital face), so key matching pairs country-capital
    # and Robokob's key memory works unchanged.
    import random as _random

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService
    from shared.language import COUNTRIES

    state = GameState()
    controller = GameController(
        state=state,
        asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(),
        robokob=RobokobController(),
        navigate=lambda path: None,
    )
    _random.seed(3)
    controller.start_game("3", "en", "countries")
    assert len(state.cards) == 20
    keys = {c.key for c in state.cards}
    assert len(keys) == 10
    assert set(COUNTRIES["fixed"]) <= keys
    assert set(state.last_item_keys) == keys
    for key in keys:
        faces = sorted(c.face for c in state.cards if c.key == key)
        assert faces == ["capital", "country"], (key, faces)
    # Robokob remembers by key: seeing both faces is a known pair.
    robokob = RobokobController()
    state.difficulty = "3"
    same = [c.id for c in state.cards if c.key == "colombia"]
    for cid in same:
        robokob.remember(cid, "colombia", state)
    assert set(robokob.pick_pair(state)) == set(same)
    # Same cards keeps the 10 countries; New mix keeps the 5 fixed.
    controller.play_again(same_cards=True)
    assert {c.key for c in state.cards} == keys
    _random.seed(11)
    controller.play_again(same_cards=False)
    new_keys = {c.key for c in state.cards}
    assert len(new_keys) == 10
    assert set(COUNTRIES["fixed"]) <= new_keys


def test_countries_wrong_capital_gets_red_x():
    # Arturo, 2026-12-20: country + capital that is not a pair ->
    # small red X on the capital card while both stay visible.
    # Country + country, capital + capital and a correct pair: no X.
    from controllers.game_controller import wrong_capital_card
    from models.card import Card

    def card(key, face):
        return Card(id=0, key=key, image_src="", audio_src="", face=face)

    colombia, bogota = card("colombia", "country"), card("colombia", "capital")
    peru, lima = card("peru", "country"), card("peru", "capital")
    assert wrong_capital_card(colombia, lima) is lima
    assert wrong_capital_card(lima, colombia) is lima
    assert wrong_capital_card(colombia, peru) is None
    assert wrong_capital_card(bogota, lima) is None
    assert wrong_capital_card(colombia, bogota) is None
    assert wrong_capital_card(bogota, colombia) is None
    # Normal topics (face "" on both) never get an X.
    assert wrong_capital_card(card("cat", ""), card("dog", "")) is None

    # On the board the X overlay follows the mark and hides again
    # when the cards flip back.
    from models.deck import Deck
    from services.asset_service import LocalAssetService

    view, state = make_game()
    state.topic = "countries"
    state.deck = Deck.build_from_pairs(
        LocalAssetService().get_country_pairs(language="en"))
    view.card_controls = []
    view.refresh()
    marked = next(c for c in state.cards if c.face == "capital")
    marked.is_face_up = True
    marked.show_wrong_x = True
    view.refresh()
    assert view.card_x_controls[marked.id].visible is True
    assert view.card_x_controls[marked.id].content.value == "✕"
    marked.is_face_up = False
    marked.show_wrong_x = False
    view.refresh()
    assert view.card_x_controls[marked.id].visible is False


# ---------------- Player entry + statistics dashboard ----------------

def test_player_entry_named_and_guest():
    from views.player_views import PlayerEntryView

    calls = []
    view = PlayerEntryView(
        on_named=lambda first, last: calls.append((first, last)),
        on_guest=lambda: calls.append("guest"))
    texts = visible_texts(view)
    assert "Who is playing?" in texts
    assert "Enter with my name" in texts
    assert "Guest" in texts
    # Both first and last name are required for statistics.
    view.first_name.value = "Arturo"
    view._enter_btn.on_click(None)
    assert calls == []
    assert "first and last name" in view._error.value
    view.last_name.value = "Parra"
    view._enter_btn.on_click(None)
    assert calls == [("Arturo", "Parra")]
    view._guest_btn.on_click(None)
    assert calls[-1] == "guest"


def test_home_my_results_only_for_named_player():
    guest = make_home()
    assert "My Results" not in visible_texts(guest)
    assert guest._my_results_btn is None
    calls = []
    named = HomeView(
        on_start=lambda d, l, t: None, on_exit=lambda: None,
        player_name="Arturo Parra",
        on_my_results=lambda: calls.append(True))
    assert "My Results" in visible_texts(named)
    named._my_results_btn.on_click(None)
    assert calls == [True]


def test_player_stats_guest_not_saved_and_dashboard_values():
    import asyncio

    from services.player_stats import PlayerStatsService, dashboard_values

    class FakeStorage:
        def __init__(self):
            self.data = {}
        async def get(self, key):
            return self.data.get(key)
        async def set(self, key, value):
            self.data[key] = value
            return True

    async def scenario():
        storage = FakeStorage()
        service = PlayerStatsService(storage=storage)
        guest_summary = {
            "is_guest": True, "first_name": "", "last_name": "",
            "human_score": 6, "robokob_score": 4,
            "attempts": 8, "hits": 6, "duration_seconds": 180,
            "seen_words": ["animals:cat"], "learned_words": ["animals:cat"],
            "missed_words": {"Owl": 2},
        }
        assert await service.record_game(guest_summary) is False
        assert service.players == {}
        assert storage.data == {}

        await service.register("Arturo", "Parra")
        summary = dict(guest_summary)
        summary.update({
            "is_guest": False, "first_name": "Arturo", "last_name": "Parra",
            "seen_words": ["animals:cat", "animals:owl"],
            "learned_words": ["animals:cat"],
        })
        assert await service.record_game(summary) is True
        player = await service.get_player("arturo", "parra")
        values = dashboard_values(player)
        assert values["games"] == 1
        assert values["wins"] == 1
        assert values["accuracy"] == 75
        assert values["learned_percent"] == 50
        assert values["recent_pairs"] == [6]
        assert values["best_time_seconds"] == 180
        assert values["words_to_practice"] == [("Owl", 2)]
        # A fresh service reads the same local record back.
        service2 = PlayerStatsService(storage=storage)
        assert (await service2.get_player("Arturo", "Parra"))["games"] == 1

    asyncio.run(scenario())


def test_dashboard_circles_bars_and_words():
    from services.player_stats import apply_game, empty_player
    from views.player_views import DashboardView

    player = empty_player("Arturo", "Parra")
    player = apply_game(player, {
        "human_score": 6, "robokob_score": 4, "attempts": 8, "hits": 6,
        "duration_seconds": 204,
        "seen_words": ["animals:cat", "animals:owl"],
        "learned_words": ["animals:cat"],
        "missed_words": {"Owl": 4},
    })
    calls = []
    view = DashboardView(player=player, on_home=lambda: calls.append(True))
    texts = visible_texts(view)
    for expected in ("My Results", "Arturo Parra · 1 games played",
                     "Best time: 3:24", "75%", "1/1", "50%",
                     "Accuracy", "Wins", "Words learned",
                     "Pairs found per game", "Words to practice",
                     "Owl · 4 misses", "Home"):
        assert expected in texts, texts
    rings = [node for c in view.controls for node in walk(c)
             if isinstance(node, ft.ProgressRing)]
    assert len(rings) == 3
    view._home_btn.on_click(None)
    assert calls == [True]


def test_saved_players_can_be_chosen_without_typing():
    import asyncio

    from services.player_stats import PlayerStatsService
    from views.player_views import PlayerEntryView

    class FakeStorage:
        def __init__(self):
            self.data = {}
        async def get(self, key):
            return self.data.get(key)
        async def set(self, key, value):
            self.data[key] = value
            return True

    async def scenario():
        storage = FakeStorage()
        service = PlayerStatsService(storage=storage)
        await service.register("Olga", "Robayo")
        await service.register("Arturo", "Parra")
        # A fresh service (next launch) reads both saved names.
        service2 = PlayerStatsService(storage=storage)
        saved = await service2.saved_players()
        assert [(p["first_name"], p["last_name"]) for p in saved] == [
            ("Arturo", "Parra"), ("Olga", "Robayo")]
        return saved

    saved = asyncio.run(scenario())
    calls = []
    view = PlayerEntryView(
        on_named=lambda first, last: calls.append((first, last)),
        on_guest=lambda: calls.append("guest"),
        saved_players=saved, title="Player 2")
    texts = visible_texts(view)
    assert "Player 2" in texts
    assert "Saved players" in texts
    assert "101 · Olga Robayo" in texts and "102 · Arturo Parra" in texts
    assert len(view._saved_buttons) == 2
    view._saved_buttons[1].on_click(None)
    assert calls == [("Olga", "Robayo")]


def test_home_mode_selector_two_players():
    calls = []
    home = HomeView(
        on_start=lambda d, l, t: None, on_exit=lambda: None,
        on_mode_change=lambda mode: calls.append(mode))
    texts = visible_texts(home)
    assert "Mode" in texts
    assert "Vs Robokob" in texts and "2 Players" in texts
    assert home.game_mode == "robokob"
    assert home._diff_row.visible is True
    home._mode_pills["two_players"][0].on_click(None)
    assert home.game_mode == "two_players"
    assert calls == ["two_players"]
    # Difficulty controls Robokob only, so it hides in 2 Players.
    assert home._diff_row.visible is False
    home._mode_pills["robokob"][0].on_click(None)
    assert home._diff_row.visible is True


def test_two_players_turns_scores_and_stats():
    import asyncio

    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService
    from services.player_stats import PlayerStatsService

    async def scenario():
        state = GameState()
        state.player_first_name = "Arturo"
        state.player_last_name = "Parra"
        state.is_guest = False
        state.player2_first_name = "Olga"
        state.player2_last_name = "Robayo"
        state.player2_is_guest = False
        summaries = []
        routes = []
        controller = GameController(
            state=state,
            asset_service=LocalAssetService(),
            audio_service=SimpleNamespace(
                play=lambda src: asyncio.sleep(0),
                wait_idle=lambda: asyncio.sleep(0)),
            robokob=RobokobController(),
            navigate=lambda path: routes.append(path),
            on_game_finished=lambda summary: summaries.append(summary),
        )
        controller.start_game("1", "en", "animals",
                              game_mode="two_players")
        assert state.is_two_players and state.turn == "human"

        # Player 1 misses -> turn passes to Player 2 (no Robokob).
        first = state.cards[0]
        second = next(c for c in state.cards if c.key != first.key)
        controller.on_card_click(first.id)
        controller.on_card_click(second.id)
        await asyncio.sleep(1.0)
        assert state.turn == "player2"
        assert state.human_attempts == 1 and state.player2_attempts == 0

        # Player 2 makes a pair -> score + repeat turn.
        pair_key = next(
            c.key for c in state.cards if not c.is_matched)
        pair = [c for c in state.cards if c.key == pair_key]
        controller.on_card_click(pair[0].id)
        controller.on_card_click(pair[1].id)
        await asyncio.sleep(1.0)
        assert state.robokob_score == 1  # opponent score = Player 2
        assert state.turn == "player2"
        assert state.player2_attempts == 1 and state.player2_hits == 1

        # Player 2 misses -> back to Player 1.
        rest = [c for c in state.cards if not c.is_matched]
        miss_a = rest[0]
        miss_b = next(c for c in rest if c.key != miss_a.key)
        controller.on_card_click(miss_a.id)
        controller.on_card_click(miss_b.id)
        await asyncio.sleep(1.0)
        assert state.turn == "human"

        # Finish: both named players get their own summary/stats.
        state.human_score = 6
        state.robokob_score = 4
        controller._finish_game()
        assert len(summaries) == 1 and len(summaries[0]) == 2
        service = PlayerStatsService(storage=None)
        assert await service.record_games(summaries[0]) == 2
        arturo = await service.get_player("Arturo", "Parra")
        olga = await service.get_player("Olga", "Robayo")
        assert arturo["games"] == 1 and arturo["wins"] == 1
        assert olga["games"] == 1 and olga["wins"] == 0
        assert arturo["recent_pairs"] == [6]
        assert olga["recent_pairs"] == [4]

        # Board/results name both players.
        view = GameView(
            page=SimpleNamespace(width=850, height=950),
            state=state, controller=controller)
        span_text = "".join(
            span.text for span in view.score_text.spans)
        assert "Arturo: 6" in span_text and "Olga: 4" in span_text
        assert view.turn_text.value == "Turn: Arturo"
        results = ResultsView(state=state, on_play_again=lambda: None)
        texts = visible_texts(results)
        assert "Arturo won!" in texts
        assert "2 Players" in texts
        assert any("Arturo: 6" in t and "Olga: 4" in t for t in texts)

    asyncio.run(scenario())



def test_player_codes_crud_and_robokob_888():
    import asyncio
    import json

    from services.player_stats import ROBOKOB_CODE, PlayerStatsService
    from views.player_views import PlayerEntryView, PlayersManageView

    class FakeStorage:
        def __init__(self):
            self.data = {}
        async def get(self, key):
            return self.data.get(key)
        async def set(self, key, value):
            self.data[key] = value
            return True

    async def scenario():
        storage = FakeStorage()
        # Players saved before codes existed get codes on load,
        # alphabetical, statistics kept.
        storage.data["memory_game_lingo_player_stats_v1"] = json.dumps({
            "players": {
                "tita|jj": {"first_name": "Tita", "last_name": "Jj",
                            "games": 3, "wins": 1},
                "arturo|parra": {"first_name": "Arturo",
                                  "last_name": "Parra", "games": 5},
            }})
        service = PlayerStatsService(storage=storage)
        saved = await service.saved_players()
        assert [(p["code"], p["first_name"]) for p in saved] == [
            (101, "Arturo"), (102, "Tita")]
        assert saved[1]["games"] == 3
        # New player gets the next code; 888 is Robokob only.
        olga = await service.register("Olga", "Robayo")
        assert olga["code"] == 103
        assert (await service.player_by_code(103))["first_name"] == "Olga"
        assert await service.player_by_code(ROBOKOB_CODE) is None
        assert await service.player_by_code(999) is None
        # Edit keeps code and statistics.
        renamed = await service.rename_player("Tita", "Jj", "Tita", "Perez")
        assert renamed["code"] == 102 and renamed["games"] == 3
        assert (await service.player_by_code("102"))["last_name"] == "Perez"
        # Delete removes stats and the code is never reused.
        assert await service.delete_player("Olga", "Robayo") is True
        assert await service.player_by_code(103) is None
        nuevo = await service.register("Nuevo", "Jugador")
        assert nuevo["code"] == 104
        # Codes survive a fresh service (next launch).
        service2 = PlayerStatsService(storage=storage)
        assert (await service2.player_by_code(104))["first_name"] == "Nuevo"

    asyncio.run(scenario())

    # Entry by code + manage view buttons.
    codes = []
    view = PlayerEntryView(
        on_named=lambda f, l: None, on_guest=lambda: None,
        on_code=codes.append)
    view.code_field.value = "888"
    view._code_btn.on_click(None)
    assert codes == ["888"]
    view.code_field.value = "12"
    view._code_btn.on_click(None)
    assert codes == ["888"] and "3-digit" in view._error.value

    calls = []
    manage = PlayersManageView(
        players=[{"first_name": "Tita", "last_name": "Jj",
                  "code": 102, "games": 3}],
        on_add=lambda f, l: calls.append(("add", f, l)),
        on_rename=lambda of, ol, f, l: calls.append(("rename", of, ol, f, l)),
        on_delete=lambda f, l: calls.append(("delete", f, l)),
        on_home=lambda: calls.append("home"))
    texts = visible_texts(manage)
    assert "Players" in texts and "102 · Tita Jj · 3 games" in texts
    manage.first_name.value = "Ana"
    manage.last_name.value = "Diaz"
    manage._save_btn.on_click(None)
    assert calls[-1] == ("add", "Ana", "Diaz")
    manage._edit_buttons[0].on_click(None)
    assert manage._save_btn.text == "Save changes"
    manage.last_name.value = "Perez"
    manage._save_btn.on_click(None)
    assert calls[-1] == ("rename", "Tita", "Jj", "Tita", "Perez")
    manage._delete_buttons[0].on_click(None)
    assert calls[-1][0] == "rename"  # delete asks first
    manage._confirm_delete_btn.on_click(None)
    assert calls[-1] == ("delete", "Tita", "Jj")



def test_sqlite_local_database_migration_crud_and_games():
    import asyncio
    import json
    import sqlite3
    import tempfile
    from pathlib import Path

    from services.player_stats import PlayerStatsService

    class FakeStorage:
        def __init__(self):
            self.data = {}
        async def get(self, key):
            return self.data.get(key)
        async def set(self, key, value):
            self.data[key] = value
            return True

    async def scenario(db_path):
        storage = FakeStorage()
        storage.data["memory_game_lingo_player_stats_v1"] = json.dumps({
            "players": {
                "tita|jj": {
                    "first_name": "Tita", "last_name": "Jj", "code": 102,
                    "games": 3, "wins": 1, "attempts": 20, "hits": 12,
                    "recent_pairs": [4, 6], "best_time_seconds": 190,
                    "seen_words": ["animals:cat"],
                    "learned_words": ["animals:cat"],
                    "missed_words": {"Owl": 2},
                }},
            "next_code": 103,
        })
        service = PlayerStatsService(storage=storage, db_path=db_path)
        tita = await service.player_by_code(102)
        assert tita["games"] == 3 and tita["recent_pairs"] == [4, 6]
        assert tita["missed_words"] == {"Owl": 2}
        # Legacy snapshot is cleared after migration to the file.
        assert json.loads(storage.data[
            "memory_game_lingo_player_stats_v1"])["players"] == {}
        assert await service.record_game({
            "is_guest": False, "first_name": "Tita", "last_name": "Jj",
            "own_score": 7, "opponent_score": 3, "attempts": 9,
            "hits": 7, "duration_seconds": 170,
            "seen_words": ["animals:owl"], "learned_words": [],
            "missed_words": {},
        }) is True
        assert await service.record_game({
            "is_guest": True, "first_name": "", "last_name": ""}) is False
        renamed = await service.rename_player("Tita", "Jj", "Tita", "Perez")
        assert renamed["code"] == 102 and renamed["games"] == 4
        service.close()

        conn = sqlite3.connect(db_path)
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'")}
        assert {"players", "player_statistics", "game_results",
                "player_words", "metadata"} <= tables
        assert conn.execute(
            "SELECT COUNT(*) FROM game_results").fetchone()[0] == 1
        conn.close()

        # A fresh service with no legacy snapshot reads SQLite.
        service2 = PlayerStatsService(storage=FakeStorage(), db_path=db_path)
        assert (await service2.player_by_code("102"))["last_name"] == "Perez"
        assert await service2.delete_player("Tita", "Perez") is True
        nuevo = await service2.register("Nuevo", "Jugador")
        assert nuevo["code"] == 103  # deleted 102 is never reused
        service2.close()

    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(scenario(Path(tmp) / "players.db"))

def test_card_flip_animation_swaps_face_at_midpoint():
    import asyncio

    from models.deck import Deck
    from services.asset_service import LocalAssetService

    scheduled = []
    page = SimpleNamespace(
        width=400, height=800, update=lambda: None,
        run_task=lambda coro, *args: scheduled.append((coro, args)))
    state = GameState()
    state.deck = Deck.build_from_items(
        LocalAssetService().get_items("animals", language="en")[:10])
    controller = SimpleNamespace(on_card_click=lambda cid: None)
    view = GameView(page=page, state=state, controller=controller)
    card = state.cards[0]
    container = view.card_controls[card.id]
    img = container.content.controls[0]
    assert img.src == "imagesp/card_back.jpg"
    assert container.animate_scale.duration == 110

    async def run_scheduled():
        coro, args = scheduled.pop()
        task = asyncio.create_task(coro(*args))
        await asyncio.sleep(0)
        # Narrowing around the vertical axis, old face still shown.
        assert container.scale.scale_x == 0.05
        await task

    async def scenario():
        # Flip up: figure appears at the midpoint, then opens.
        card.is_face_up = True
        view.refresh()
        assert len(scheduled) == 1
        assert img.src == "imagesp/card_back.jpg"
        await run_scheduled()
        assert img.src == card.image_src
        assert container.scale.scale_x == 1
        # Flip back down: same animation in reverse.
        card.is_face_up = False
        view.refresh()
        assert len(scheduled) == 1
        assert img.src == card.image_src
        await run_scheduled()
        assert img.src == "imagesp/card_back.jpg"
        assert container.scale.scale_x == 1

    asyncio.run(scenario())



def test_countries_rows_notice_and_fruits_singular():
    # Arturo, 2026-12-25: avocado/coconut singular in EN/ES/FR;
    # Countries deals countries in the top two rows and capitals
    # in the bottom two, shuffled within each half, after a
    # spoken notice screen that OK/tap dismisses.
    from controllers.game_controller import GameController
    from controllers.robokob_controller import RobokobController
    from services.asset_service import LocalAssetService
    from shared.language import (AUDIO_DURATIONS, COUNTRIES_NOTICE,
                                 TOPICS, countries_notice_audio_path)

    fruits = TOPICS["fruits"]["items"]
    assert fruits["avocado"] == {
        "en": "This is the avocado.", "es": "Este es el aguacate.",
        "fr": "C'est l'avocat."}
    assert fruits["coconut"] == {
        "en": "This is the coconut.", "es": "Este es el coco.",
        "fr": "C'est la noix de coco."}
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for lang in ("en", "es", "fr"):
        notice = countries_notice_audio_path(lang)
        assert os.path.isfile(os.path.join(root, "assets", notice))
        assert notice in AUDIO_DURATIONS
        assert COUNTRIES_NOTICE[lang]

    state = GameState()
    controller = GameController(
        state=state, asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(), robokob=RobokobController(),
        navigate=lambda path: None)
    for seed in range(10):
        import random as _random
        _random.seed(seed)
        controller.start_game("2", "es", "countries")
        assert state.countries_notice_pending is True
        assert [c.face for c in state.cards[:10]] == ["country"] * 10
        assert [c.face for c in state.cards[10:]] == ["capital"] * 10
        assert {c.key for c in state.cards[:10]} == \
            {c.key for c in state.cards[10:]}
    # Card taps are blocked while the notice is up; OK starts.
    controller.on_card_click(0)
    assert not state.cards[0].is_face_up
    controller.dismiss_countries_notice()
    assert state.countries_notice_pending is False
    # Blocking by pick (Arturo, 2026-12-25): first pick country
    # only (bottom blocked), second pick capital only (top
    # blocked). Robokob also plays top first, then below.
    for c in state.cards:
        c.audio_src = ""
    controller.on_card_click(10)
    assert not state.cards[10].is_face_up and not state.flipped_ids
    controller.on_card_click(0)
    assert state.cards[0].is_face_up and state.flipped_ids == [0]
    controller.on_card_click(1)
    assert not state.cards[1].is_face_up and state.flipped_ids == [0]
    robo = RobokobController()
    for seed in range(20):
        import random as _random
        _random.seed(seed)
        a, b = robo.pick_random_two(state)
        assert state.cards[a].face == "country"
        assert state.cards[b].face == "capital"
    robo.memory = {state.cards[10].key: [10, next(
        c.id for c in state.cards[:10] if c.key == state.cards[10].key)]}
    state.difficulty = "3"
    a, b = robo.pick_pair(state)
    assert state.cards[a].face == "country"
    assert state.cards[b].face == "capital"
    # Other topics never show the notice.
    controller.start_game("2", "en", "animals")
    assert state.countries_notice_pending is False

def test_opposites_pairs_rows_notice_blocking_and_red_x():
    # Arturo, 2026-12-27: Opposites (topic 37, Hard) plays like
    # Countries: 10 opposite pairs, first side in the top two
    # rows, second side in the bottom two, spoken notice first,
    # pick blocking for humans and Robokob, red X on a wrong
    # second card. Same cards / New mix keep the same 10 pairs.
    import random as _random

    from controllers.game_controller import GameController, wrong_pair_card
    from controllers.robokob_controller import RobokobController
    from models.card import Card
    from services.asset_service import LocalAssetService
    from shared.language import (AUDIO_DURATIONS, OPPOSITES,
                                 OPPOSITES_NOTICE, TOPICS,
                                 opposites_notice_audio_path, topic_active)

    assert TOPICS["opposites"]["label"] == "Opposites"
    assert len(OPPOSITES["pairs"]) == 10
    assert len(OPPOSITES["items"]) == 20
    assert topic_active("opposites", "3") is True
    assert topic_active("opposites", "1") is True
    assert topic_active("opposites", "2") is True
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    for lang in ("en", "es", "fr"):
        notice = opposites_notice_audio_path(lang)
        assert os.path.isfile(os.path.join(assets, notice))
        assert notice in AUDIO_DURATIONS
        assert OPPOSITES_NOTICE[lang]
        for first, second in LocalAssetService().get_opposite_pairs(
                language=lang):
            assert first.key in {p[0] for p in OPPOSITES["pairs"]}
            assert (first.face, second.face) == ("first", "second")
            for item in (first, second):
                assert os.path.isfile(os.path.join(assets, item.image_src))
                assert os.path.isfile(os.path.join(assets, item.audio_src))
                assert item.audio_src in AUDIO_DURATIONS

    state = GameState()
    controller = GameController(
        state=state, asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(), robokob=RobokobController(),
        navigate=lambda path: None)
    for seed in range(10):
        _random.seed(seed)
        controller.start_game("3", "es", "opposites")
        assert state.countries_notice_pending is True
        assert [c.face for c in state.cards[:10]] == ["first"] * 10
        assert [c.face for c in state.cards[10:]] == ["second"] * 10
        assert {c.key for c in state.cards[:10]} == \
            {c.key for c in state.cards[10:]} == \
            {p[0] for p in OPPOSITES["pairs"]}
        assert set(state.last_item_keys) == {p[0] for p in OPPOSITES["pairs"]}
    # Taps blocked while notice is up; OK dismisses it.
    controller.on_card_click(0)
    assert not state.cards[0].is_face_up
    controller.dismiss_pair_notice()
    assert state.countries_notice_pending is False
    # Blocking: first pick top only, second pick bottom only.
    for c in state.cards:
        c.audio_src = ""
    controller.on_card_click(10)
    assert not state.cards[10].is_face_up and not state.flipped_ids
    controller.on_card_click(0)
    assert state.cards[0].is_face_up and state.flipped_ids == [0]
    controller.on_card_click(1)
    assert not state.cards[1].is_face_up and state.flipped_ids == [0]
    # Robokob: random and remembered pairs play top first.
    robo = RobokobController()
    state.difficulty = "3"
    for seed in range(20):
        _random.seed(seed)
        a, b = robo.pick_random_two(state)
        assert state.cards[a].face == "first"
        assert state.cards[b].face == "second"
    robo.memory = {state.cards[10].key: [10, next(
        c.id for c in state.cards[:10] if c.key == state.cards[10].key)]}
    a, b = robo.pick_pair(state)
    assert state.cards[a].face == "first"
    assert state.cards[b].face == "second"
    # Same cards and New mix both keep the 10 opposite pairs.
    keys = {c.key for c in state.cards}
    controller.play_again(same_cards=True)
    assert {c.key for c in state.cards} == keys
    controller.play_again(same_cards=False)
    assert {c.key for c in state.cards} == keys
    # Red X: wrong second card only.
    def card(key, face):
        return Card(id=0, key=key, image_src="", audio_src="", face=face)
    big, small = card("big", "first"), card("big", "second")
    hot, cold = card("hot", "first"), card("hot", "second")
    assert wrong_pair_card(big, cold) is cold
    assert wrong_pair_card(cold, big) is cold
    assert wrong_pair_card(big, hot) is None
    assert wrong_pair_card(small, cold) is None
    assert wrong_pair_card(big, small) is None


def test_arithmetic_pairs_rows_notice_blocking_and_red_x():
    # Arturo, 2026-12-27: Arithmetic (topic 39, 1 star) plays
    # like Countries/Opposites: 10 sums, operations in the top
    # two rows, results in the bottom two, spoken notice first,
    # pick blocking for humans and Robokob, red X on a wrong
    # second card. Same cards / New mix keep the same 10 pairs.
    import random as _random

    from controllers.game_controller import GameController, wrong_pair_card
    from controllers.robokob_controller import RobokobController
    from models.card import Card
    from services.asset_service import LocalAssetService
    from shared.language import (ARITHMETIC, ARITHMETIC_NOTICE,
                                 AUDIO_DURATIONS, TOPICS, TOPIC_STARS,
                                 arithmetic_notice_audio_path,
                                 topic_active)

    assert TOPICS["arithmetic"]["label"] == "Arithmetic"
    assert TOPIC_STARS["arithmetic"] == 1
    assert ARITHMETIC["pairs"] == [(f"op{n}", f"res{n}")
                                    for n in range(1, 11)]
    assert len(ARITHMETIC["items"]) == 20
    for difficulty in ("1", "2", "3"):
        assert topic_active("arithmetic", difficulty) is True
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    for lang in ("en", "es", "fr"):
        notice = arithmetic_notice_audio_path(lang)
        assert os.path.isfile(os.path.join(assets, notice))
        assert notice in AUDIO_DURATIONS
        assert ARITHMETIC_NOTICE[lang]
        pairs = LocalAssetService().get_arithmetic_pairs(language=lang)
        assert len(pairs) == 10
        for first, second in pairs:
            assert (first.face, second.face) == ("first", "second")
            assert first.key == second.key
            for item in (first, second):
                assert os.path.isfile(os.path.join(assets, item.image_src))
                assert os.path.isfile(os.path.join(assets, item.audio_src))
                assert item.audio_src in AUDIO_DURATIONS

    state = GameState()
    controller = GameController(
        state=state, asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(), robokob=RobokobController(),
        navigate=lambda path: None)
    for seed in range(10):
        _random.seed(seed)
        controller.start_game("1", "es", "arithmetic")
        assert state.countries_notice_pending is True
        assert [c.face for c in state.cards[:10]] == ["first"] * 10
        assert [c.face for c in state.cards[10:]] == ["second"] * 10
        assert {c.key for c in state.cards[:10]} == \
            {c.key for c in state.cards[10:]} == \
            {p[0] for p in ARITHMETIC["pairs"]}
        assert set(state.last_item_keys) == {p[0] for p in ARITHMETIC["pairs"]}
    # Taps blocked while notice is up; OK dismisses it.
    controller.on_card_click(0)
    assert not state.cards[0].is_face_up
    controller.dismiss_pair_notice()
    assert state.countries_notice_pending is False
    # Blocking: first pick top only, second pick bottom only.
    for c in state.cards:
        c.audio_src = ""
    controller.on_card_click(10)
    assert not state.cards[10].is_face_up and not state.flipped_ids
    controller.on_card_click(0)
    assert state.cards[0].is_face_up and state.flipped_ids == [0]
    controller.on_card_click(1)
    assert not state.cards[1].is_face_up and state.flipped_ids == [0]
    # Robokob: random and remembered pairs play top first.
    robo = RobokobController()
    state.difficulty = "3"
    for seed in range(20):
        _random.seed(seed)
        a, b = robo.pick_random_two(state)
        assert state.cards[a].face == "first"
        assert state.cards[b].face == "second"
    robo.memory = {state.cards[10].key: [10, next(
        c.id for c in state.cards[:10] if c.key == state.cards[10].key)]}
    a, b = robo.pick_pair(state)
    assert state.cards[a].face == "first"
    assert state.cards[b].face == "second"
    # Same cards and New mix both keep the 10 sums.
    keys = {c.key for c in state.cards}
    controller.play_again(same_cards=True)
    assert {c.key for c in state.cards} == keys
    controller.play_again(same_cards=False)
    assert {c.key for c in state.cards} == keys
    # Red X: wrong second card only.
    def card(key, face):
        return Card(id=0, key=key, image_src="", audio_src="", face=face)
    op5, res5 = card("op5", "first"), card("op5", "second")
    op6, res6 = card("op6", "first"), card("op6", "second")
    assert wrong_pair_card(op5, res6) is res6
    assert wrong_pair_card(res6, op5) is res6
    assert wrong_pair_card(op5, op6) is None
    assert wrong_pair_card(res5, res6) is None
    assert wrong_pair_card(op5, res5) is None

def test_emotions_normal_identical_pairs():
    # Arturo, 2026-12-27: Emotions (topic 38, Hard) is a normal
    # topic: identical pairs like the others, no contrary pairs,
    # no spoken notice, no row blocking and no red X.
    import random as _random
    from collections import Counter

    from controllers.game_controller import GameController, wrong_pair_card
    from controllers.robokob_controller import RobokobController
    from models.card import Card
    from services.asset_service import LocalAssetService
    from shared.language import (AUDIO_DURATIONS, EMOTIONS, TOPICS,
                                 topic_active)

    assert TOPICS["emotions"]["label"] == "Emotions"
    assert "pairs" not in EMOTIONS
    assert len(EMOTIONS["items"]) == 20
    assert topic_active("emotions", "3") is True
    assert topic_active("emotions", "1") is True
    assert topic_active("emotions", "2") is True
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    for lang in ("en", "es", "fr"):
        items = LocalAssetService().get_items("emotions", language=lang)
        assert [it.key for it in items] == list(EMOTIONS["items"])
        for item in items:
            assert item.face == ""
            assert os.path.isfile(os.path.join(assets, item.image_src))
            assert os.path.isfile(os.path.join(assets, item.audio_src))
            assert item.audio_src in AUDIO_DURATIONS
    for rel in ("audio/emotions/notice.mp3",
                "audio/es/emotions/notice.mp3",
                "audio/fr/emotions/notice.mp3"):
        assert not os.path.exists(os.path.join(assets, rel))
        assert rel not in AUDIO_DURATIONS

    state = GameState()
    controller = GameController(
        state=state, asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(), robokob=RobokobController(),
        navigate=lambda path: None)
    for seed in range(10):
        _random.seed(seed)
        controller.start_game("3", "es", "emotions")
        assert state.countries_notice_pending is False
        assert len(state.cards) == 20
        assert all(c.face == "" for c in state.cards)
        counts = Counter(c.key for c in state.cards)
        assert len(counts) == 10 and set(counts.values()) == {2}
        assert set(state.last_item_keys) == set(counts)
    for c in state.cards:
        c.audio_src = ""
    # No event loop in this test: swallow the compare task.
    import controllers.game_controller as _gc
    _real_create_task = _gc.asyncio.create_task
    _gc.asyncio.create_task = lambda coro: coro.close()
    # No row blocking: a bottom-half card can be picked first,
    # and any second card can follow it.
    controller.on_card_click(19)
    assert state.cards[19].is_face_up and state.flipped_ids == [19]
    controller.on_card_click(0)
    assert state.cards[0].is_face_up and state.flipped_ids == [19, 0]
    _gc.asyncio.create_task = _real_create_task
    # Robokob picks freely too.
    robo = RobokobController()
    state.difficulty = "3"
    for c in state.cards:
        c.is_face_up = False
        c.is_matched = False
    for seed in range(20):
        _random.seed(seed)
        a, b = robo.pick_random_two(state)
        assert a != b
    # Same cards keeps the 10 emotions; New mix redraws 10.
    keys = {c.key for c in state.cards}
    controller.play_again(same_cards=True)
    assert {c.key for c in state.cards} == keys
    assert state.countries_notice_pending is False
    controller.play_again(same_cards=False)
    counts = Counter(c.key for c in state.cards)
    assert len(counts) == 10 and set(counts.values()) == {2}
    # No red X on normal identical-pair cards.
    def card(key):
        return Card(id=0, key=key, image_src="", audio_src="")
    assert wrong_pair_card(card("happy"), card("sad")) is None
    assert wrong_pair_card(card("happy"), card("happy")) is None

def test_conversations_normal_identical_pairs():
    # Arturo, 2026-12-28: Conversations (topic 40, 3 stars)
    # for Olga: normal identical pairs like Emotions, no
    # spoken notice, no row blocking and no red X. Audios
    # generated by Arturo on his PC.
    import random as _random
    from collections import Counter

    from controllers.game_controller import GameController, wrong_pair_card
    from controllers.robokob_controller import RobokobController
    from models.card import Card
    from services.asset_service import LocalAssetService
    from shared.language import (AUDIO_DURATIONS, CONVERSATIONS,
                                 TOPICS, TOPIC_STARS, topic_active)

    assert TOPICS["conversations"]["label"] == "Conversations"
    assert "pairs" not in CONVERSATIONS
    assert len(CONVERSATIONS["items"]) == 20
    assert TOPIC_STARS["conversations"] == 3
    for difficulty in ("1", "2", "3"):
        assert topic_active("conversations", difficulty) is True
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    for lang in ("en", "es", "fr"):
        items = LocalAssetService().get_items("conversations",
                                              language=lang)
        assert [it.key for it in items] == list(CONVERSATIONS["items"])
        for item in items:
            assert item.face == ""
            assert os.path.isfile(os.path.join(assets, item.image_src))
            assert os.path.isfile(os.path.join(assets, item.audio_src))
            assert item.audio_src in AUDIO_DURATIONS
    for rel in ("audio/conversations/notice.mp3",
                "audio/es/conversations/notice.mp3",
                "audio/fr/conversations/notice.mp3"):
        assert not os.path.exists(os.path.join(assets, rel))
        assert rel not in AUDIO_DURATIONS

    state = GameState()
    controller = GameController(
        state=state, asset_service=LocalAssetService(),
        audio_service=SimpleNamespace(), robokob=RobokobController(),
        navigate=lambda path: None)
    for seed in range(10):
        _random.seed(seed)
        controller.start_game("3", "es", "conversations")
        assert state.countries_notice_pending is False
        assert len(state.cards) == 20
        assert all(c.face == "" for c in state.cards)
        counts = Counter(c.key for c in state.cards)
        assert len(counts) == 10 and set(counts.values()) == {2}
        assert set(state.last_item_keys) == set(counts)
    for c in state.cards:
        c.audio_src = ""
    import controllers.game_controller as _gc
    _real_create_task = _gc.asyncio.create_task
    _gc.asyncio.create_task = lambda coro: coro.close()
    controller.on_card_click(19)
    assert state.cards[19].is_face_up and state.flipped_ids == [19]
    controller.on_card_click(0)
    assert state.cards[0].is_face_up and state.flipped_ids == [19, 0]
    _gc.asyncio.create_task = _real_create_task
    keys = {c.key for c in state.cards}
    controller.play_again(same_cards=True)
    assert {c.key for c in state.cards} == keys
    assert state.countries_notice_pending is False
    controller.play_again(same_cards=False)
    counts = Counter(c.key for c in state.cards)
    assert len(counts) == 10 and set(counts.values()) == {2}

    def card(key):
        return Card(id=0, key=key, image_src="", audio_src="")
    assert wrong_pair_card(card("bathroom"), card("coffee")) is None
    assert wrong_pair_card(card("bathroom"), card("bathroom")) is None

def test_difficulty_picks_phrase_complexity():
    # Arturo, 2026-12-27: phrase difficulty is shown with
    # stars (1 short, 2 medium, 3 elaborate) and every topic
    # is playable at every level; Easy/Medium/Hard only
    # changes Robokob's memory. Nothing is greyed out.
    from shared.language import (EASY_TOPICS, HARD_TOPICS, TOPICS,
                                 TOPICS_BY_DIFFICULTY, TOPIC_COVERS,
                                 TOPIC_STARS, first_active_topic,
                                 topic_active)
    assert len(TOPICS) == 40
    assert EASY_TOPICS | HARD_TOPICS == set(TOPICS)
    assert not (EASY_TOPICS & HARD_TOPICS)
    assert len(EASY_TOPICS) == 22 and len(HARD_TOPICS) == 18
    # Stars: the 22 short-phrase topics get 1; the elaborate
    # ones split into 2 (medium) and 3 (most elaborate).
    assert set(TOPIC_STARS) == set(TOPICS)
    assert {t for t, n in TOPIC_STARS.items() if n == 1} == EASY_TOPICS
    assert {t for t, n in TOPIC_STARS.items() if n == 2} == {
        "technology", "restaurant", "verbs", "travel", "doctor",
        "hotel", "shopping", "phonecalls", "countries", "jobs"}
    assert {t for t, n in TOPIC_STARS.items() if n == 3} == {
        "expressions", "phrases", "city", "conversations", "places",
        "opposites", "emotions", "pastverbs"}
    # Easiest first: 1-star, then 2-star, then 3-star.
    assert [TOPIC_STARS[t] for t in TOPICS_BY_DIFFICULTY] == (
        [1] * 22 + [2] * 10 + [3] * 8)
    assert set(TOPICS_BY_DIFFICULTY) == set(TOPICS)
    # Covers with the face Arturo gave (Technology, Everyday
    # Expressions, Past Verbs) spread as far apart as the
    # star order allows.
    # Topic covers mirror the Roku thumbnails; Arturo,
    # 2026-12-27: Opposites cover is the train ("fast").
    assert set(TOPIC_COVERS) == set(TOPICS)
    for topic, cover in TOPIC_COVERS.items():
        assert cover in TOPICS[topic]["items"]
    assert TOPIC_COVERS["opposites"] == "fast"
    assert TOPIC_COVERS["phrases"] == "coffee"
    assert TOPIC_COVERS["arithmetic"] == "op5"
    assert TOPIC_COVERS["conversations"] == "nicetomeetyou"
    pos = {t: i for i, t in enumerate(TOPICS_BY_DIFFICULTY)}
    assert pos["technology"] == 22
    assert pos["expressions"] == 32
    assert pos["conversations"] == pos["city"] + 1
    assert pos["places"] == pos["conversations"] + 1
    assert pos["pastverbs"] == 39
    # Every topic active at every difficulty, with or
    # without Robokob.
    for topic in TOPICS:
        for difficulty in ("1", "2", "3"):
            assert topic_active(topic, difficulty) is True
            assert topic_active(topic, difficulty,
                                vs_robokob=False) is True
    assert first_active_topic("1") == "animals"
    assert first_active_topic("3") == "animals"

    home = make_home()  # Vs Robokob, Easy by default
    assert home.difficulty == "1" and home.topic == "animals"
    # All 40 pills shown, easiest first, none greyed out;
    # a 3-star topic is pickable even on Easy.
    assert len(home._topic_pills) == 40
    assert list(home._topic_pills) == TOPICS_BY_DIFFICULTY
    assert home._topic_pills["city"][0].opacity == 1.0
    home._topic_pills["city"][0].on_click(None)
    assert home.topic == "city"
    # Hard keeps the chosen topic; a 1-star topic is
    # pickable even on Hard.
    home._diff_pills["3"][0].on_click(None)
    assert home.difficulty == "3" and home.topic == "city"
    home._topic_pills["animals"][0].on_click(None)
    assert home.topic == "animals"
    # Medium and 2 Players keep everything pickable too.
    home._diff_pills["2"][0].on_click(None)
    assert home.topic == "animals"
    home._diff_pills["3"][0].on_click(None)
    home._mode_pills["two_players"][0].on_click(None)
    home._topic_pills["pastverbs"][0].on_click(None)
    assert home.topic == "pastverbs"
    home._mode_pills["robokob"][0].on_click(None)
    assert home.topic == "pastverbs"


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as e:
            failed += 1
            print(f"FAIL {name}: {e!r}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
