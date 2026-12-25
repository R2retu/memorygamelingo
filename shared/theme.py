import flet as ft

class Theme:
    BG_COLOR = ft.Colors.BLACK
    TITLE_COLOR = ft.Colors.YELLOW
    TEXT_COLOR = ft.Colors.WHITE
    SCORE_COLOR = ft.Colors.YELLOW
    
    # Champagne gold sampled from the "Smart Choices" letters in
    # assets/images/banner.jpg (bright letter cluster, PIL-sampled
    # 2026-12-08; letter average was #C7A676). Used for the selected
    # Language/Difficulty pills and the results Link button, always
    # with dark text on top for contrast.
    GOLD = "#E4C084"
    GOLD_TEXT = ft.Colors.BLACK

    PLAYER_TURN_COLOR = ft.Colors.GREEN
    ROBOKOB_TURN_COLOR = ft.Colors.GREEN
    MATCH_BORDER_COLOR = ft.Colors.GREEN
