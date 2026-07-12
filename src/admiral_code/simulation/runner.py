"""
Lanceur de parties : simulation automatique, mode interactif humain, et IA vs IA.

Fonctions disponibles :
  run_simulation()   — DetectorPlayer (Ham(3) + ARQ) vs LyingPlayer (INTELLIGENT)
  run_interactive()  — HumanPlayer vs LyingPlayer (mode joueur humain)
  run_smart_vs_smart() — SmartPlayer vs SmartPlayer (sans mensonges)
"""

import time
from rich.console import Console
from ..player.smart_player import SmartPlayer
from ..player.lying_player import LyingPlayer, LyingMode
from ..player.detector_player import DetectorPlayer
from ..player.human_player import HumanPlayer
from ..engine.game import GameEngine
from ..interface.terminal import Terminal


def run_simulation() -> None:
    """
    Simule une partie DetectorPlayer vs LyingPlayer (INTELLIGENT).

    Affiche l'interface Rich après chaque tour avec un court délai.
    À la fin, affiche le vainqueur et les statistiques Hamming/ARQ.
    """
    console = Console()
    console.print(
        "[bold]Simulation : DetectorPlayer vs LyingPlayer (INTELLIGENT)[/bold]\n"
    )

    player = DetectorPlayer("Detector")
    opponent = LyingPlayer(
        "Liar", max_lies=10, total_tours=100, mode=LyingMode.INTELLIGENT
    )

    game = GameEngine(player, opponent)
    game.setup_game()

    terminal = Terminal(game, console, detector=player)
    terminal.afficher()
    time.sleep(0.5)

    while not game.game_over:
        game.play_turn()
        terminal.afficher()
        time.sleep(0.05)

    console.print(
        f"\n[bold green]Partie terminée ! Vainqueur : {game.winner.name}[/bold green]"
    )
    console.print(f"Tours : {game.turn_count}")
    console.print(f"Mensonges détectés : {player.mensonges_detectes}")
    console.print(f"Re-vérifications ARQ : {player.arq_retries}")


def run_interactive() -> None:
    """
    Partie interactive : joueur humain vs LyingPlayer intelligent.

    Utilise HumanPlayer pour le placement et le tir via saisie Rich.
    L'interface Terminal affiche les grilles avant chaque tour.
    """
    console = Console()
    console.print("[bold]Mode interactif : Vous vs LyingPlayer[/bold]\n")

    player = HumanPlayer("Vous")
    opponent = LyingPlayer(
        "Adversaire", max_lies=5, total_tours=50, mode=LyingMode.INTELLIGENT
    )

    game = GameEngine(player, opponent)
    game.setup_game()

    terminal = Terminal(game, console)

    while not game.game_over:
        terminal.afficher()
        game.play_turn()

    terminal.afficher()
    console.print(
        f"\n[bold green]Partie terminée ! Vainqueur : {game.winner.name}[/bold green]"
    )


def run_smart_vs_smart() -> None:
    """
    Partie entre deux SmartPlayers (sans mensonges).

    Utile pour tester la stratégie hunt/target et mesurer le nombre
    de tours nécessaires pour gagner sans interférence de mensonges.
    """
    console = Console()
    console.print("[bold]Simulation : SmartPlayer vs SmartPlayer[/bold]\n")

    player = SmartPlayer("Alpha")
    opponent = SmartPlayer("Beta")

    game = GameEngine(player, opponent)
    game.setup_game()

    terminal = Terminal(game, console)

    while not game.game_over:
        game.play_turn()

    terminal.afficher()
    console.print(
        f"\n[bold green]Vainqueur : {game.winner.name} en {game.turn_count} tours[/bold green]"
    )
