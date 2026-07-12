#!/usr/bin/env python3
"""
Démonstration interactive d'une partie de bataille navale avec
détection de mensonges par codes de Hamming Ham(3).

Affiche en temps réel via Rich :
- Les grilles des deux joueurs (avec confiance Hamming superposée)
- Les blocs Hamming avec syndrome ajusté
- Les statistiques de détection et ARQ
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from rich.console import Console
from rich.panel import Panel
from rich.align import Align

from admiral_code.player.detector_player import DetectorPlayer
from admiral_code.player.lying_player import LyingPlayer, LyingMode
from admiral_code.engine.game import GameEngine
from admiral_code.interface.terminal import Terminal


console = Console()


def run_demo(
    mode: LyingMode = LyingMode.INTELLIGENT,
    delay: float = 0.1,
    max_turns: int = 200,
) -> None:
    """Lance une partie avec affichage Rich en temps réel."""

    attacker = DetectorPlayer("Detector")
    defender = LyingPlayer("Liar", max_lies=10, total_tours=max_turns, mode=mode)

    engine = GameEngine(attacker, defender)
    engine.setup_game()

    terminal = Terminal(engine, console, detector=attacker)

    console.print(
        Panel(
            Align.center(
                f"[bold blue]ADMIRAL CODE[/bold blue] — Démonstration\n"
                f"[dim]DetectorPlayer (Ham(3) + ARQ) vs LyingPlayer ({mode.value})[/dim]\n"
                f"[dim]Capital mensonges : {defender.max_lies} | Delay : {delay}s[/dim]"
            ),
            style="bold",
        )
    )
    console.print()

    while not engine.game_over and engine.turn_count < max_turns:
        engine.play_turn()

        # Afficher périodiquement (tous les 7 tours ou à la fin)
        if engine.turn_count % 7 == 0 or engine.game_over:
            terminal.afficher()
            time.sleep(delay)

    # Résumé final
    console.print()
    console.print(
        Panel(
            f"[bold green]Partie terminée en {engine.turn_count} tours[/bold green]\n"
            f"Vainqueur : [bold]{engine.winner.name if engine.winner else 'Personne'}[/bold]\n"
            f"Mensonges injectés : {defender.total_lies}\n"
            f"Mensonges détectés : {attacker.mensonges_detectes}\n"
            f"Blocs Hamming : {len(attacker.journal_detection)}\n"
            f"Re-vérifications ARQ : {attacker.arq_retries}\n"
            f"Corrections ARQ : {attacker.arq_corrections}",
            title="Résumé",
            border_style="green",
        )
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Démonstration Admiral Code")
    parser.add_argument(
        "--mode",
        choices=["ideal", "intelligent"],
        default="intelligent",
        help="Mode de mensonge (default: intelligent)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.3,
        help="Délai entre les affichages (default: 0.3)",
    )
    parser.add_argument(
        "--max-turns", type=int, default=200, help="Nombre max de tours (default: 200)"
    )

    args = parser.parse_args()
    mode = LyingMode.IDEAL if args.mode == "ideal" else LyingMode.INTELLIGENT
    run_demo(mode=mode, delay=args.delay, max_turns=args.max_turns)
