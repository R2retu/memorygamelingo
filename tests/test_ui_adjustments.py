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
    return HomeView(on_start=lambda d, l: None, on_exit=lambda: None)


def make_results(difficulty="1", human=6, robo=4):
    state = GameState()
    state.difficulty = difficulty
    state.human_score = human
    state.robokob_score = robo
    return ResultsView(state=state, on_play_again=lambda: None)


# ---------------- Home ----------------

def test_home_title_is_memory_game():
    texts = visible_texts(make_home())
    assert "Memory Game" in texts
    assert "Language Memory Game" not in texts


def test_home_no_subtitle():
    assert "Human vs Robokob" not in visible_texts(make_home())


def test_home_language_label_only():
    texts = visible_texts(make_home())
    assert "Language" in texts
    assert "Language you want to learn" not in texts
    assert "Difficulty" in texts


def test_home_no_topic_selector():
    texts = visible_texts(make_home())
    assert not any("topic" in t.lower() for t in texts), texts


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
    assert view.turn_asterisk.color == ft.Colors.RED
    state.turn = "human"
    view.refresh()
    assert view.turn_asterisk.color == ft.Colors.GREEN


def test_board_footer_kept_and_asterisk_below_it():
    view, _ = make_game()
    column = view.controls[0].content
    assert column.spacing == 0
    items = column.controls
    footer_idx = items.index(view.footer_text)
    asterisk_idx = items.index(view.turn_asterisk)
    assert asterisk_idx > footer_idx
    assert view.footer_text.value == "Smart Choices by Olga Lucia"


# ---------------- Results ----------------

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
    assert "Smart Choices by Olga Lucia" in texts
    assert "#WalmartPartner" in texts
    assert "Visit our store" in texts
    assert "Link" in texts
    # Store block is visible right away (no reveal step)
    assert view._store_area.visible in (True, None)
    # Link button is gold with dark text and wired to open the store
    assert view._link_btn.bgcolor == Theme.GOLD
    assert view._link_btn.color == Theme.GOLD_TEXT
    assert view._link_btn.on_click is not None
    assert STORE_URL == "https://walmrt.us/4foTBuE"


def test_results_play_again_and_exit_kept():
    view = make_results()
    texts = visible_texts(view)
    assert "Play again" in texts
    assert "EXIT" in texts
    assert view._exit_circle.on_click is not None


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
