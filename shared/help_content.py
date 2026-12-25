"""Talking Help (Arturo, 2026-12-22): 8 short steps, spoken by a
female voice in the chosen language, with a big figure and short
on-screen text per step. Same steps in Flet/web and Roku; the
Roku copy of the texts lives in MainScene.brs (helpSteps()).
No medical promises, no store in the Help.
"""

# (image asset relative to assets/, {lang: on-screen text})
HELP_STEPS = [
    ("imagesp/banner_home.jpg", {
        "en": "Welcome! This is Memory Game Lingo. Match the cards and learn English, Spanish and French.",
        "es": "¡Bienvenido! Este es Memory Game Lingo. Haz parejas con las cartas y aprende inglés, español y francés.",
        "fr": "Bienvenue ! Voici Memory Game Lingo. Trouve les paires et apprends l'anglais, l'espagnol et le français.",
    }),
    ("imagesp/fruits/strawberry.jpg", {
        "en": "Choose a topic you like, for example Animals or Fruits. Then press Play.",
        "es": "Escoge un tema que te guste, por ejemplo Animals o Fruits. Después aprieta Play.",
        "fr": "Choisis un thème que tu aimes, par exemple Animals ou Fruits. Puis appuie sur Play.",
    }),
    ("imagesp/card_back.jpg", {
        "en": "Turn over two cards. Look at the pictures and remember where they are.",
        "es": "Voltea dos cartas. Mira las figuras y recuerda dónde están.",
        "fr": "Retourne deux cartes. Regarde les images et souviens-toi où elles sont.",
    }),
    ("imagesp/lion.jpg", {
        "en": "Listen to the word. Every card speaks in the language you chose.",
        "es": "Escucha la palabra. Cada carta habla en el idioma que escogiste.",
        "fr": "Écoute le mot. Chaque carte parle dans la langue que tu as choisie.",
    }),
    ("imagesp/family/family.jpg", {
        "en": "If the two cards match, you win the pair and you play again.",
        "es": "Si las dos cartas son pareja, ganas la pareja y juegas otra vez.",
        "fr": "Si les deux cartes forment une paire, tu gagnes la paire et tu joues encore.",
    }),
    ("imagesp/shapes/trapezoid.jpg", {
        "en": "The player with the most pairs wins the game.",
        "es": "Gana la partida quien haga más parejas.",
        "fr": "Le joueur qui trouve le plus de paires gagne la partie.",
    }),
    ("imagesp/countries/colombia.jpg", {
        "en": "Play against Robokob, or play with a friend in 2 Players.",
        "es": "Juega contra Robokob, o juega con un amigo en 2 Players.",
        "fr": "Joue contre Robokob, ou joue avec un ami en 2 Players.",
    }),
    ("imagesp/school/backpack.jpg", {
        "en": "In Statistics you can see your progress and the group progress. Have fun!",
        "es": "En Statistics puedes ver tu progreso y el progreso del grupo. ¡A jugar!",
        "fr": "Dans Statistics, tu peux voir tes progrès et ceux du groupe. Bon jeu !",
    }),
]

HELP_UI = {
    "en": {"title": "Help", "next": "Next", "back": "Back",
           "again": "Listen again", "done": "Play now"},
    "es": {"title": "Ayuda", "next": "Siguiente", "back": "Atrás",
           "again": "Escuchar otra vez", "done": "A jugar"},
    "fr": {"title": "Aide", "next": "Suivant", "back": "Retour",
           "again": "Écouter encore", "done": "Jouer"},
}


def help_audio_path(language: str, step: int) -> str:
    """Spoken clip for a 0-based Help step, relative to assets/."""
    lang = language if language in ("en", "es", "fr") else "en"
    return f"audio/help/{lang}/step{step + 1}.mp3"
