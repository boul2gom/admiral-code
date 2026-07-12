"""
Graphiques matplotlib pour l'analyse des résultats de simulation.

Génère des visualisations PNG pour la présentation TIPE :
  - plot_detection_rates()       : barres comparatives IDEAL vs INTELLIGENT
  - plot_lie_probability_sweep() : courbe performance vs probabilité de mensonge
  - plot_arq_efficiency()        : efficacité du protocole ARQ
  - plot_turns_to_win()          : tours moyens et taux de victoire

Toutes les fonctions sauvegardent en PNG via le backend Agg (non-interactif).
"""

import matplotlib

matplotlib.use("Agg")  # Backend non-interactif
import matplotlib.pyplot as plt

from .lie_simulation import SimulationResult


def plot_detection_rates(
    ideal: SimulationResult,
    intelligent: SimulationResult,
    output_path: str = "detection_rates.png",
) -> None:
    """
    Barres comparatives : taux de détection, correction et faux positifs.

    Compare les résultats IDEAL vs INTELLIGENT sur trois métriques.
    Sauvegarde le graphique en PNG à output_path.
    """
    labels = ["Détection totale", "Détection immédiate", "Correction"]
    ideal_vals = [
        ideal.taux_detection,
        ideal.taux_detection_immediate,
        ideal.taux_correction,
    ]
    intel_vals = [
        intelligent.taux_detection,
        intelligent.taux_detection_immediate,
        intelligent.taux_correction,
    ]

    x = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    bars1 = ax.bar(
        [i - width / 2 for i in x], ideal_vals, width, label="IDEAL", color="#2196F3"
    )
    bars2 = ax.bar(
        [i + width / 2 for i in x],
        intel_vals,
        width,
        label="INTELLIGENT",
        color="#FF5722",
    )

    ax.set_ylabel("Taux")
    ax.set_title("Taux de détection et correction — IDEAL vs INTELLIGENT")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.legend()
    ax.set_ylim(0, 1.1)

    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1%}",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()


def plot_lie_probability_sweep(
    probs: list[float],
    results: list[SimulationResult],
    output_path: str = "probability_sweep.png",
) -> None:
    """
    Courbe : performance de Ham(3) en fonction de la probabilité de mensonge.

    Trace trois courbes (détection, correction, faux positifs) pour une
    série de probabilités en mode INTELLIGENT. Sauvegarde en PNG.

    Paramètres :
      probs   : liste des probabilités testées (ex : [0.05, 0.10, ..., 0.50])
      results : SimulationResult correspondant à chaque probabilité
    """
    detections = [r.taux_detection for r in results]
    detections_imm = [r.taux_detection_immediate for r in results]
    corrections = [r.taux_correction for r in results]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(probs, detections, "b-o", label="Détection totale", linewidth=2)
    ax.plot(probs, detections_imm, "c-d", label="Détection immédiate", linewidth=2)
    ax.plot(probs, corrections, "g-s", label="Correction", linewidth=2)

    ax.set_xlabel("Probabilité de mensonge")
    ax.set_ylabel("Taux")
    ax.set_title("Performance Ham(3) vs probabilité de mensonge (mode INTELLIGENT)")
    ax.legend()
    ax.set_ylim(-0.05, 1.1)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()


def plot_arq_efficiency(
    probs: list[float],
    results: list[SimulationResult],
    output_path: str = "arq_efficiency.png",
) -> None:
    """
    Efficacité du protocole ARQ en fonction de la probabilité de mensonge.

    Affiche le nombre moyen de re-vérifications et de corrections ARQ
    par partie, en barres groupées. Sauvegarde en PNG.
    """
    arq_avg = [r.arq_retries / max(r.n_games, 1) for r in results]
    arq_corr_avg = [r.arq_corrections / max(r.n_games, 1) for r in results]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(
        [p - 0.01 for p in probs],
        arq_avg,
        width=0.02,
        label="Re-vérifications",
        color="#FFC107",
    )
    ax.bar(
        [p + 0.01 for p in probs],
        arq_corr_avg,
        width=0.02,
        label="Corrections ARQ",
        color="#4CAF50",
    )

    ax.set_xlabel("Probabilité de mensonge")
    ax.set_ylabel("Nombre moyen par partie")
    ax.set_title("Efficacité du protocole ARQ")
    ax.legend()
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()


def plot_turns_to_win(
    ideal: SimulationResult,
    intelligent: SimulationResult,
    output_path: str = "turns_to_win.png",
) -> None:
    """
    Comparaison IDEAL vs INTELLIGENT : tours moyens et taux de victoire.

    Deux sous-graphiques côte à côte :
      - Nombre moyen de tours par partie
      - Pourcentage de victoires du DetectorPlayer
    Sauvegarde en PNG.
    """
    labels = ["IDEAL", "INTELLIGENT"]
    tours = [ideal.tours_moyens, intelligent.tours_moyens]
    victoires = [
        ideal.games_won / max(ideal.n_games, 1) * 100,
        intelligent.games_won / max(intelligent.n_games, 1) * 100,
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))

    ax1.bar(labels, tours, color=["#2196F3", "#FF5722"])
    ax1.set_ylabel("Tours moyens")
    ax1.set_title("Nombre moyen de tours par partie")
    for i, v in enumerate(tours):
        ax1.text(i, v + 1, f"{v:.0f}", ha="center")

    ax2.bar(labels, victoires, color=["#2196F3", "#FF5722"])
    ax2.set_ylabel("% de victoires")
    ax2.set_title("Taux de victoire du Detector")
    ax2.set_ylim(0, 110)
    for i, v in enumerate(victoires):
        ax2.text(i, v + 1, f"{v:.0f}%", ha="center")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()
