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

class Terminal:
    def __init__(self, game_engine: GameEngine, console: Console):
        self.engine = game_engine
        self.console = console

    def afficher_interface_principale(self) -> None:
        """Affiche l'interface principale du jeu"""
        self.console.clear()

        # En-tête
        self.afficher_en_tete()

        # Layout principal
        layout = Layout()
        layout.split_row(
            Layout(name="gauche", ratio=2),
            Layout(name="droite", ratio=1)
        )

        layout["gauche"].split_row(
            Layout(self.creer_grille_joueur(), name="joueur"),
            Layout(self.creer_grille_adversaire(), name="adversaire")
        )

        layout["droite"].split_column(
            Layout(self.creer_panel_info(), name="info"),
            Layout(self.creer_panel_controles(), name="controles"),
            Layout(self.creer_panel_historique(), name="historique")
        )

        self.console.print(layout)

    def afficher_en_tete(self) -> None:
        """Affiche l'en-tête de l'application"""
        titre = Panel(
            Align.center("🎯 [bold blue]ADMIRAL CODE[/bold blue] - Bataille Navale Intelligente\n"
                         "📡 [dim]Stratégie avec codes correcteurs - TIPE MP[/dim]"),
            style="bold white",
            padding=(1, 2)
        )
        self.console.print(titre)

    def creer_grille_joueur(self) -> Panel:
        """Crée le panel de la grille du joueur (Player 1)"""
        table = Table(show_header=True, header_style="bold green", box=box.ROUNDED)
        table.add_column("P1 FLOTTE", style="dim", width=3)

        # En-têtes de colonnes
        for col in range(self.engine.player.board.size):
            table.add_column(chr(65 + col), justify="center", width=3)

        # Remplissage de la grille
        for row in range(self.engine.player.board.size):
            cells = [str(row + 1)]
            for col in range(self.engine.player.board.size):
                coord = Coordinate(row, col)
                # On affiche tout pour le joueur 1 (ses bateaux et les tirs reçus)
                cell_state = self.engine.player.board.get_cell_state(coord, hide_ships=False)
                cells.append(self.formater_case(cell_state))
            table.add_row(*cells)

        return Panel(table, title=f"🛡️ {self.engine.player.name}", border_style="green")

    def creer_grille_adversaire(self) -> Panel:
        """Crée le panel de la grille adverse (Player 2)"""
        table = Table(show_header=True, header_style="bold red", box=box.ROUNDED)
        table.add_column("P2 FLOTTE", style="dim", width=3)

        for col in range(self.engine.opponent.board.size):
            table.add_column(chr(65 + col), justify="center", width=3)

        # Remplissage de la grille (partiellement masquée si on jouait vraiment, mais ici simulation)
        # Pour la simulation, on peut tout montrer ou masquer selon ce qu'on veut voir.
        # Montrons tout pour voir ce qui se passe.
        for row in range(self.engine.opponent.board.size):
            cells = [str(row + 1)]
            for col in range(self.engine.opponent.board.size):
                coord = Coordinate(row, col)
                cell_state = self.engine.opponent.board.get_cell_state(coord, hide_ships=False)
                cells.append(self.formater_case(cell_state))
            table.add_row(*cells)

        return Panel(table, title=f"🎯 {self.engine.opponent.name}", border_style="red")

    def formater_case(self, etat: CellState) -> Text:
        """Formate une case avec la couleur appropriée"""
        if etat == CellState.SHIP:
            return Text("█", style="bold blue")
        elif etat == CellState.HIT:
            return Text("X", style="bold red")
        elif etat == CellState.MISS:
            return Text("O", style="yellow")
        elif etat == CellState.SUNK:
            return Text("#", style="bold white on red")
        elif etat == CellState.PARITY:
            return Text("🛡️", style="magenta")
        else:  # EMPTY
            return Text("~", style="cyan")

    def creer_panel_info(self) -> Panel:
        """Crée le panel d'information"""
        info_text = (
            f"🎮 [bold]Tour:[/bold] {self.engine.turn_count}\n"
            f"⚔️ [bold]Joueur Actuel:[/bold] {self.engine.current_player.name}\n"
        )
        
        if self.engine.game_over:
             info_text += f"\n🏆 [bold green]GAGNANT:[/bold green] {self.engine.winner.name if self.engine.winner else 'Personne'}"

        return Panel(
            info_text,
            title="📊 Statistiques",
            border_style="yellow"
        )

    def creer_panel_controles(self) -> Panel:
        """Crée le panel des contrôles (Légende pour la simulation)"""
        controles = (
            "[bold]Légende:[/bold]\n"
            "• [blue]█[/blue] Bateau  • [red]X[/red] Touché\n"
            "• [white on red]#[/white on red] Coulé   • [yellow]O[/yellow] Manqué\n"
            "• [cyan]~[/cyan] Eau     • [magenta]🛡️[/magenta] Parité"
        )

        return Panel(controles, title="ℹ️ Légende", border_style="blue")

    def creer_panel_historique(self) -> Panel:
        """Crée le panel d'historique des tirs"""
        historique = self.engine.history[-5:]  # 4 derniers tirs
        if not historique:
            contenu = "Aucun tir effectué"
        else:
            contenu = ""
            for record in reversed(historique): # Plus récent en haut
                coord_str = str(record.coordinate)
                
                icon = "❓"
                style = "white"
                result_text = record.result.name
                
                if record.result == ShotResult.HIT:
                    icon = "💥"
                    style = "red"
                elif record.result == ShotResult.MISS:
                    icon = "💧"
                    style = "blue"
                elif record.result == ShotResult.SUNK:
                    icon = "💀"
                    style = "bold red"
                
                line = f"T{record.turn_number} [{style}]{record.attacker_name}[/{style}] -> {coord_str} : {icon} {result_text}"
                if record.sunk_ship_type:
                    line += f" ({record.sunk_ship_type})"
                
                contenu += line + "\n"

        return Panel(contenu, title="📜 Historique (Derniers coups)", border_style="cyan")
