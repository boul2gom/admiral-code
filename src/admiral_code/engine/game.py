from typing import Optional, List
from dataclasses import dataclass
from enum import Enum, auto

from ..player.player import Player
from ..model.board import Board
from ..model.coordinate import Coordinate

class ShotResult(Enum):
    MISS = auto()
    HIT = auto()
    SUNK = auto()

@dataclass
class TurnRecord:
    turn_number: int
    attacker_name: str
    coordinate: Coordinate
    result: ShotResult
    sunk_ship_type: Optional[str] = None

class GameEngine:
    """
    Contrôle l'éxécution du jeu.
    """
    def __init__(self, player: Player, opponent: Player):
        self.player = player
        self.opponent = opponent
        self.current_player = player

        self.game_over = False
        self.winner: Optional[Player] = None
        self.history: List[TurnRecord] = []
        self.turn_count = 0

    def setup_game(self) -> None:
        """
        Prépare le jeu en demandant aux joueurs de placer leurs navires.
        """
        print(f"Setting up game for {self.player.name} and {self.opponent.name}...")
        self.player.place_ships()
        self.opponent.place_ships()
        print("Ships placed.")

    def play_turn(self) -> None:
        """
        Exécute un tour pour le joueur actuel.
        """
        if self.game_over:
            return

        self.turn_count += 1
        attacker = self.current_player
        defender = self.other_player(attacker)

        shot_coord = attacker.get_shot_coordinate()
        is_hit, sunk_ship = defender.board.receive_shot(shot_coord)
        reported_hit = defender.repondre_au_tir(shot_coord, is_hit)

        # Exécute le callback de l'attaquant avec la réponse (potentiellement mensongère) du défenseur
        attacker.receive_shot_result(shot_coord, reported_hit, sunk_ship is not None)
        
        result = ShotResult.MISS
        if is_hit:
            result = ShotResult.HIT
        
        sunk_ship_name = None
        if sunk_ship:
            result = ShotResult.SUNK
            sunk_ship_name = sunk_ship.type.name
        
        # Record history
        record = TurnRecord(
            turn_number=self.turn_count,
            attacker_name=attacker.name,
            coordinate=shot_coord,
            result=result,
            sunk_ship_type=sunk_ship_name
        )
        self.history.append(record)
        
        # On vérifie si le joueur a perdu
        if defender.board.is_all_sunk():
            self.game_over = True
            self.winner = attacker
        else:
            self.switch_turn()

    def switch_turn(self) -> None:
        """
        Echange le joueur actuel et l'adversaire
        """
        self.current_player = self.other_player(self.current_player)

    def other_player(self, player: Player) -> Player:
        """
        Récupère l'autre joueur
        """
        return self.player if player == self.opponent else self.opponent

    def run_game(self) -> Player:
        """
        Exécute la boucle de jeu jusqu'à ce que le jeu soit terminé.
        Retourne le gagnant.
        """
        self.setup_game()
        
        while not self.game_over:
            self.play_turn()
            
        return self.winner
