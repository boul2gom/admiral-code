"""
Visualisation Rich des blocs Hamming, syndromes ajustés, et statistiques ARQ.
"""

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from ..coding.strategy import ShotBlock
from ..coding.hamming import construire_H
from ..coding.field import multiplier_mat_vecteur, add_f2


def afficher_syndrome(block: ShotBlock, responses: list[int], analysis: dict) -> Panel:
    """
    Panneau Rich affichant le décodage complet d'un bloc Ham(3).

    Montre : les 7 tirs, le vecteur attendu, le diff, le syndrome,
    la position d'erreur, et la correction appliquée.
    """
    ordered = block.tirs_ordonnes()

    # Table des 7 positions
    table = Table(title="Bloc Hamming(7,4,3) — Syndrome ajusté", box=box.ROUNDED)
    table.add_column("Pos", style="cyan", justify="center")
    table.add_column("Case", style="white")
    table.add_column("Type", style="dim")
    table.add_column("Reçu", justify="center")
    table.add_column("Attendu", justify="center")
    table.add_column("Diff", justify="center")
    table.add_column("Corrigé", justify="center")

    expected = block.construire_expected(responses)
    diff = [add_f2(responses[i], expected[i]) for i in range(7)]

    for i in range(7):
        pos = i + 1
        is_parity = (pos & (pos - 1)) == 0
        shot_type = "contrôle" if is_parity else "donnée"
        is_error_pos = pos == analysis["position_mensonge"]

        style_row = "bold red" if is_error_pos else ""
        corrected = analysis["reponses_corrigees"][i]

        table.add_row(
            Text(str(pos), style=style_row),
            str(ordered[i]),
            Text(shot_type, style="yellow" if is_parity else "cyan"),
            Text(str(responses[i]), style="bold" if responses[i] else "dim"),
            Text(str(expected[i]), style="bold" if expected[i] else "dim"),
            Text(str(diff[i]), style="bold red" if diff[i] else "dim green"),
            Text(str(corrected), style=style_row if is_error_pos else ""),
        )

    # Syndrome
    H = construire_H(3)
    syndrome = multiplier_mat_vecteur(H, diff)
    position = syndrome[0] * 4 + syndrome[1] * 2 + syndrome[2] * 1

    if analysis["lie_detecte"]:
        status = (
            f"[bold red]MENSONGE détecté en position {analysis['position_mensonge']} "
            f"(case {analysis['coordonnee_mensonge']})[/bold red]"
        )
    else:
        status = "[bold green]Aucun mensonge détecté (syndrome = 0)[/bold green]"

    syndrome_text = (
        f"s = H × diff = ({syndrome[0]}, {syndrome[1]}, {syndrome[2]}) "
        f"→ position = {position}\n{status}"
    )

    return Panel(table, subtitle=syndrome_text, border_style="blue")


def afficher_arq_panel(
    arq_retries: int, arq_corrections: int, arq_queue_size: int
) -> Panel:
    """Panneau affichant l'état du protocole ARQ."""
    content = (
        f"[bold]Re-vérifications :[/bold] {arq_retries}\n"
        f"[bold]Corrections ARQ :[/bold]  {arq_corrections}\n"
        f"[bold]File d'attente :[/bold]   {arq_queue_size}"
    )
    return Panel(content, title="ARQ (Automatic Repeat Request)", border_style="yellow")


def afficher_stats_detection(journal: list[dict], mensonges: int) -> Panel:
    """Panneau de statistiques de détection en temps réel."""
    blocs_completes = len(journal)
    blocs_mentis = sum(1 for j in journal if j["lie_detecte"])

    content = (
        f"[bold]Blocs complétés :[/bold]     {blocs_completes}\n"
        f"[bold]Mensonges détectés :[/bold]  {mensonges}\n"
        f"[bold]Blocs avec alarme :[/bold]   {blocs_mentis}"
    )

    if blocs_completes > 0:
        taux = blocs_mentis / blocs_completes * 100
        content += f"\n[bold]Taux d'alarme :[/bold]       {taux:.1f}%"

    return Panel(content, title="Statistiques Hamming", border_style="green")
