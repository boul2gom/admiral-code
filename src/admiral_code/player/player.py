from abc import ABC, abstractmethod
from ..model.board import Board
from ..model.coordinate import Coordinate
from ..model.ship import Ship

class Player(ABC):
    """
    Représente un joueur dans le jeu de bataille navale.
    """
    def __init__(self, name: str):
        self.name = name
        self.board = Board()
        self.opponent_board_view = Board() # Tracks shots fired at opponent

    @abstractmethod
    def place_ships(self) -> None:
        """
        Place tous les navires sur le plateau du joueur.
        """
        pass

    @abstractmethod
    def get_shot_coordinate(self) -> Coordinate:
        """
        Détermine la coordonnée à cibler.
        """
        pass
    
    def repondre_au_tir(self, coordinate: Coordinate, true_result: bool) -> bool:
        return true_result

    def receive_shot_result(self, coordinate: Coordinate, is_hit: bool, sunk_ship: bool) -> None:
        """
        Met à jour le plateau de l'adversaire en fonction du résultat d'un coup.

        Pour la simulation, on marque simplement le plateau de l'adversaire.
        Pour l'IA, c'est crucial pour la prise de décision.
        """
        pass
