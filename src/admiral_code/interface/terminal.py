"""
Interface Rich unifiée pour la simulation de bataille navale.

Affiche deux grilles côte à côte (joueur et adversaire) avec la carte de
confiance Hamming superposée sur la grille adversaire quand un DetectorPlayer
est fourni. Panneaux latéraux : légende, statistiques, ARQ.

Architecture :
  Terminal(engine, console, detector=None)
    .afficher()           — affiche l'interface complète
    .afficher_syndrome()  — affiche le détail du dernier bloc Hamming
"""

from __future__ import annotations

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text
from rich import box
from rich.align import Align

from ..engine.game import GameEngine, ShotResult
from ..model.board import CellState
from ..model.coordinate import Coordinate
from ..player.detector_player import DetectorPlayer
from .syndrome_view import (
    afficher_syndrome,
    afficher_arq_panel,
    afficher_stats_detection,
)


class Terminal:
    """
    Interface Rich unifiée pour la bataille navale avec visualisation Hamming.

    Si un DetectorPlayer est fourni, la grille adversaire superpose la carte
    de confiance Hamming :
      ✓ (vert)   — case confirmée (confiance 1.0)
      ? (jaune)  — case tentative (confiance 0.5)
      ! (rouge)  — case suspecte (en attente ARQ)
      ~ (dim)    — case inconnue

    Les panneaux latéraux affichent la légende, les statistiques Hamming,
    et l'état du protocole ARQ.
    """

    def __init__(
        self,
        engine: GameEngine,
        console: Console,
        detector: DetectorPlayer | None = None,
    ) -> None:
        """
        Initialise l'interface.

        Paramètres :
          engine   : moteur de jeu contenant les deux joueurs et l'état
          console  : console Rich pour l'affichage
          detector : DetectorPlayer optionnel — active la superposition Hamming
        """
        self.engine = engine
        self.console = console
        self.detector = detector
        self._dernier_bloc_id: int = -1

    def afficher(self) -> None:
        """Affiche l'interface complète : en-tête, grilles, panneaux latéraux."""
        self.console.clear()
        self._afficher_en_tete()

        # Layout principal : grilles à gauche, panneaux à droite
        layout = Layout()
        layout.split_row(
            Layout(name="grilles", ratio=2),
            Layout(name="panneaux", ratio=1),
        )

        layout["grilles"].split_row(
            Layout(self._creer_grille_joueur(), name="joueur"),
            Layout(self._creer_grille_adversaire(), name="adversaire"),
        )

        # Panneaux latéraux
        panneau_legende = self._creer_panel_legende()
        panneau_info = self._creer_panel_info()

        if self.detector is not None:
            panneau_stats = afficher_stats_detection(
                self.detector.journal_detection, self.detector.mensonges_detectes
            )
            panneau_arq = afficher_arq_panel(
                self.detector.arq_retries,
                self.detector.arq_corrections,
                self.detector.arq_queue_size,
            )
            layout["panneaux"].split_column(
                Layout(panneau_info, name="info"),
                Layout(panneau_legende, name="legende"),
                Layout(panneau_stats, name="stats"),
                Layout(panneau_arq, name="arq"),
            )
        else:
            panneau_historique = self._creer_panel_historique()
            layout["panneaux"].split_column(
                Layout(panneau_info, name="info"),
                Layout(panneau_legende, name="legende"),
                Layout(panneau_historique, name="historique"),
            )

        self.console.print(layout)

        # Syndrome du dernier bloc (si nouveau)
        if self.detector is not None and self.detector.journal_detection:
            nb_blocs = len(self.detector.journal_detection)
            if nb_blocs > self._dernier_bloc_id:
                self._dernier_bloc_id = nb_blocs
                dernier = self.detector.journal_detection[-1]
                self.console.print(
                    afficher_syndrome(
                        dernier["bloc"],
                        dernier["reponses_recues"],
                        dernier,
                    )
                )

    # --- Grilles ---

    def _creer_grille_joueur(self) -> Panel:
        """Grille du joueur (attaquant) : bateaux visibles + tirs reçus."""
        table = self._creer_table_grille("bold green")
        board = self.engine.player.board

        for row in range(board.size):
            cells: list[str | Text] = [chr(65 + row)]
            for col in range(board.size):
                coord = Coordinate(row, col)
                state = board.get_cell_state(coord, hide_ships=False)
                cells.append(self._formater_case_jeu(state))
            table.add_row(*cells)

        return Panel(table, title=f"{self.engine.player.name}", border_style="green")

    def _creer_grille_adversaire(self) -> Panel:
        """
        Grille adverse avec superposition de la confiance Hamming.

        Si un detector est fourni, les cases non tirées affichent leur
        niveau de confiance Hamming. Sinon, affichage classique.
        """
        table = self._creer_table_grille("bold red")
        board = self.engine.opponent.board

        for row in range(board.size):
            cells: list[str | Text] = [chr(65 + row)]
            for col in range(board.size):
                coord = Coordinate(row, col)
                state = board.get_cell_state(coord, hide_ships=False)
                cells.append(self._formater_case_adversaire(coord, state))
            table.add_row(*cells)

        return Panel(table, title=f"{self.engine.opponent.name}", border_style="red")

    def _creer_table_grille(self, header_style: str) -> Table:
        """Crée une table Rich pour une grille de jeu avec en-têtes de colonnes."""
        board_size = self.engine.player.board.size
        table = Table(show_header=True, header_style=header_style, box=box.SIMPLE)
        table.add_column("", style="dim", width=2)
        for col in range(board_size):
            table.add_column(str(col + 1), justify="center", width=2)
        return table

    # --- Formatage des cases ---

    def _formater_case_jeu(self, state: CellState) -> Text:
        """Formate une case selon son état de jeu (sans superposition)."""
        if state == CellState.SHIP:
            return Text("■", style="bold blue")
        elif state == CellState.HIT:
            return Text("X", style="bold red")
        elif state == CellState.MISS:
            return Text("O", style="yellow")
        elif state == CellState.SUNK:
            return Text("#", style="bold white on red")
        else:
            return Text("~", style="cyan")

    def _formater_case_adversaire(self, coord: Coordinate, state: CellState) -> Text:
        """
        Formate une case adverse avec superposition de la confiance Hamming.

        Priorité : état de jeu (tir effectué) > confiance Hamming > inconnu.
        Les cases du bloc en cours sont surlignées si applicable.
        """
        # Cases tirées : afficher l'état de jeu
        if state in (CellState.HIT, CellState.SUNK, CellState.MISS):
            return self._formater_case_jeu(state)

        # Bateaux visibles (mode debug)
        if state == CellState.SHIP and self.detector is None:
            return Text("■", style="bold blue")

        # Superposition Hamming (si detector)
        if self.detector is not None:
            # Case dans le bloc en cours ?
            bloc = self.detector.bloc_en_cours
            if bloc is not None:
                tirs = bloc.tirs_ordonnes()
                if coord in tirs:
                    idx = tirs.index(coord)
                    pos = idx + 1
                    is_parity = (pos & (pos - 1)) == 0
                    label = (
                        f"P{[1, 2, 0, 3][idx] if is_parity else 0}"
                        if is_parity
                        else f"D{self._data_index(idx)}"
                    )
                    return Text(label, style="bold cyan on dark_blue")

            # Confiance Hamming
            conf = self.detector.confiance.get(coord)
            if conf is not None:
                if conf >= 1.0:
                    return Text("✓", style="bold green")
                elif conf >= 0.5:
                    return Text("?", style="bold yellow")
                else:
                    return Text("!", style="bold red")

        # Case avec bateau visible mais pas de detector
        if state == CellState.SHIP:
            return Text("■", style="dim blue")

        return Text("~", style="dim")

    @staticmethod
    def _data_index(hamming_idx: int) -> int:
        """Convertit un index Hamming 0-based en numéro de donnée (1-4)."""
        # Positions données Hamming : 2→D1, 4→D2, 5→D3, 6→D4
        mapping = {2: 1, 4: 2, 5: 3, 6: 4}
        return mapping.get(hamming_idx, 0)

    # --- Panneaux latéraux ---

    def _afficher_en_tete(self) -> None:
        """Affiche l'en-tête de l'application."""
        titre = Panel(
            Align.center(
                "[bold blue]ADMIRAL CODE[/bold blue] — Bataille Navale Intelligente\n"
                "[dim]Stratégie avec codes correcteurs — TIPE MP[/dim]"
            ),
            style="bold white",
            padding=(0, 2),
        )
        self.console.print(titre)

    def _creer_panel_info(self) -> Panel:
        """Panneau d'information : tour, joueur actuel, vainqueur."""
        info = f"[bold]Tour :[/bold] {self.engine.turn_count}\n"
        info += f"[bold]Joueur :[/bold] {self.engine.current_player.name}\n"

        if self.engine.game_over and self.engine.winner:
            info += f"\n[bold green]Vainqueur : {self.engine.winner.name}[/bold green]"

        # Infos menteur si disponibles
        defender = self.engine.opponent
        if hasattr(defender, "total_lies") and hasattr(defender, "max_lies"):
            info += (
                f"\n[bold]Mensonges :[/bold] {defender.total_lies}/{defender.max_lies}"
            )

        return Panel(info, title="Statistiques", border_style="yellow")

    def _creer_panel_legende(self) -> Panel:
        """Panneau de légende avec symboles de jeu et de confiance Hamming."""
        legende = (
            "[bold]Jeu :[/bold]\n"
            "  [blue]■[/blue] Bateau  [red]X[/red] Touché\n"
            "  [white on red]#[/white on red] Coulé   [yellow]O[/yellow] Manqué\n"
        )

        if self.detector is not None:
            legende += (
                "\n[bold]Confiance Hamming :[/bold]\n"
                "  [green]✓[/green] Confirmée   [yellow]?[/yellow] Tentative\n"
                "  [red]![/red] Suspecte     [dim]~[/dim] Inconnue\n"
                "\n[bold]Bloc en cours :[/bold]\n"
                "  [cyan]P1-P3[/cyan] Contrôles  [cyan]D1-D4[/cyan] Données"
            )

        return Panel(legende, title="Légende", border_style="blue")

    def _creer_panel_historique(self) -> Panel:
        """Panneau d'historique des 5 derniers tirs (mode sans detector)."""
        historique = self.engine.history[-5:]
        if not historique:
            contenu = "Aucun tir effectué"
        else:
            contenu = ""
            for record in reversed(historique):
                if record.result == ShotResult.HIT:
                    icon, style = "X", "red"
                elif record.result == ShotResult.SUNK:
                    icon, style = "#", "bold red"
                else:
                    icon, style = "O", "blue"

                line = (
                    f"T{record.turn_number} [{style}]{record.attacker_name}[/{style}]"
                    f" → {record.coordinate} : {icon} {record.result.name}"
                )
                if record.sunk_ship_type:
                    line += f" ({record.sunk_ship_type})"
                contenu += line + "\n"

        return Panel(contenu, title="Historique", border_style="cyan")
