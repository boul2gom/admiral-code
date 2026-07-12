#!/usr/bin/env python3
"""
Script d'analyse complète : exécute les simulations et génère les graphiques.

Usage :
  python run_analysis.py [--games 100] [--output-dir charts/]
"""

import os
import sys
import csv
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from admiral_code.simulation.lie_simulation import simuler_detection, LyingMode
from admiral_code.simulation.charts import (
    plot_detection_rates,
    plot_lie_probability_sweep,
    plot_arq_efficiency,
    plot_turns_to_win,
)


console = Console()


def run_analysis(n_games: int = 100, output_dir: str = "charts") -> None:
    """Exécute toutes les simulations et génère les graphiques."""
    os.makedirs(output_dir, exist_ok=True)

    console.print(
        Panel(
            f"[bold]Analyse complète[/bold]\n"
            f"Parties par configuration : {n_games}\n"
            f"Dossier de sortie : {output_dir}/",
            title="Admiral Code — Analyse",
            border_style="blue",
        )
    )

    # 1. Simulation IDEAL vs INTELLIGENT
    console.print("\n[bold]1/3[/bold] Simulation IDEAL vs INTELLIGENT...")
    t0 = time.time()
    res_ideal = simuler_detection(
        n_games=n_games, lie_probability=0.1, mode=LyingMode.IDEAL
    )
    res_intel = simuler_detection(
        n_games=n_games, lie_probability=0.1, mode=LyingMode.INTELLIGENT
    )
    console.print(f"  Terminé en {time.time() - t0:.1f}s")

    # 2. Sweep probabilité de mensonge
    console.print("\n[bold]2/3[/bold] Sweep probabilités de mensonge...")
    t0 = time.time()
    probs = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
    sweep_results = []
    for p in probs:
        res = simuler_detection(
            n_games=n_games, lie_probability=p, mode=LyingMode.INTELLIGENT
        )
        sweep_results.append(res)
        console.print(
            f"  p={p:.0%} → détection={res.taux_detection:.1%}, correction={res.taux_correction:.1%}"
        )
    console.print(f"  Terminé en {time.time() - t0:.1f}s")

    # 3. Générer les graphiques
    console.print("\n[bold]3/3[/bold] Génération des graphiques...")
    plot_detection_rates(
        res_ideal, res_intel, os.path.join(output_dir, "detection_rates.png")
    )
    plot_lie_probability_sweep(
        probs, sweep_results, os.path.join(output_dir, "probability_sweep.png")
    )
    plot_arq_efficiency(
        probs, sweep_results, os.path.join(output_dir, "arq_efficiency.png")
    )
    plot_turns_to_win(
        res_ideal, res_intel, os.path.join(output_dir, "turns_to_win.png")
    )

    # 4. Export CSV
    csv_path = os.path.join(output_dir, "results.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "mode",
                "lie_prob",
                "n_games",
                "blocks",
                "blocs_avec_mensonges",
                "injected",
                "detected",
                "corrected",
                "chaine_confiance",
                "arq_retries",
                "arq_corrections",
                "turns_total",
                "games_won",
                "taux_detection",
                "taux_detection_immediate",
                "taux_correction",
            ]
        )
        for res in [res_ideal, res_intel] + sweep_results:
            mode_name = "IDEAL" if res == res_ideal else "INTELLIGENT"
            writer.writerow(
                [
                    mode_name,
                    res.lie_probability,
                    res.n_games,
                    res.blocks_total,
                    res.blocs_avec_mensonges,
                    res.lies_injected,
                    res.lies_detected,
                    res.lies_corrected,
                    res.detections_chaine,
                    res.arq_retries,
                    res.arq_corrections,
                    res.turns_total,
                    res.games_won,
                    f"{res.taux_detection:.4f}",
                    f"{res.taux_detection_immediate:.4f}",
                    f"{res.taux_correction:.4f}",
                ]
            )

    # 5. Résumé Rich
    console.print()
    table = Table(title="Résumé des résultats", box=box.ROUNDED)
    table.add_column("Métrique", style="bold")
    table.add_column("IDEAL", style="cyan")
    table.add_column("INTELLIGENT", style="red")

    table.add_row("Parties", str(n_games), str(n_games))
    table.add_row("Blocs", str(res_ideal.blocks_total), str(res_intel.blocks_total))
    table.add_row(
        "Blocs avec mensonges",
        str(res_ideal.blocs_avec_mensonges),
        str(res_intel.blocs_avec_mensonges),
    )
    table.add_row(
        "Mensonges injectés", str(res_ideal.lies_injected), str(res_intel.lies_injected)
    )
    table.add_row(
        "Détection totale",
        f"{res_ideal.taux_detection:.1%}",
        f"{res_intel.taux_detection:.1%}",
    )
    table.add_row(
        "Détection immédiate",
        f"{res_ideal.taux_detection_immediate:.1%}",
        f"{res_intel.taux_detection_immediate:.1%}",
    )
    table.add_row(
        "Taux correction",
        f"{res_ideal.taux_correction:.1%}",
        f"{res_intel.taux_correction:.1%}",
    )
    table.add_row(
        "Chaîne de confiance",
        str(res_ideal.detections_chaine),
        str(res_intel.detections_chaine),
    )
    table.add_row(
        "ARQ re-vérif", str(res_ideal.arq_retries), str(res_intel.arq_retries)
    )
    table.add_row(
        "ARQ corrections",
        str(res_ideal.arq_corrections),
        str(res_intel.arq_corrections),
    )
    table.add_row(
        "Tours moyens", f"{res_ideal.tours_moyens:.0f}", f"{res_intel.tours_moyens:.0f}"
    )
    table.add_row(
        "Victoires",
        f"{res_ideal.games_won}/{n_games}",
        f"{res_intel.games_won}/{n_games}",
    )

    console.print(table)
    console.print(f"\n[green]Graphiques sauvegardés dans {output_dir}/[/green]")
    console.print(f"[green]CSV exporté : {csv_path}[/green]")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Analyse Admiral Code")
    parser.add_argument(
        "--games", type=int, default=100, help="Nombre de parties (default: 100)"
    )
    parser.add_argument(
        "--output-dir", type=str, default="charts", help="Dossier de sortie"
    )

    args = parser.parse_args()
    run_analysis(n_games=args.games, output_dir=args.output_dir)
