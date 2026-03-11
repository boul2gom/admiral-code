import random
from typing import List, Set
from .player import Player
from ..model.coordinate import Coordinate
from ..model.ship import Ship, ShipType, Orientation
from ..model.board import Board

class RandomPlayer(Player):
    """
    Un joueur qui place les navires de manière aléatoire et qui tire de manière aléatoire.
    """
    def __init__(self, name: str):
        super().__init__(name)
        self.shots_fired: Set[Coordinate] = set()

    def place_ships(self) -> None:
        """
        Place les navires de manière aléatoire sur le plateau.
        """
        ships_to_place = [
            ShipType.CARRIER,
            ShipType.BATTLESHIP,
            ShipType.CRUISER,
            ShipType.SUBMARINE,
            ShipType.DESTROYER
        ]

        for ship_type in ships_to_place:
            placed = False
            while not placed:
                row = random.randint(0, self.board.size - 1)
                col = random.randint(0, self.board.size - 1)
                orientation = random.choice(list(Orientation))
                
                try:
                    bow = Coordinate(row, col)
                    ship = Ship(ship_type, bow, orientation)
                    if self.board.place_ship(ship):
                        placed = True
                except ValueError:
                    # Si le placement est invalide, on essaie à nouveau
                    continue

    def get_shot_coordinate(self) -> Coordinate:
        """
        Retourne une coordonnée aléatoire qui n'a pas encore été tirée.
        """
        while True:
            row = random.randint(0, self.board.size - 1)
            col = random.randint(0, self.board.size - 1)
            coord = Coordinate(row, col)
            
            if coord not in self.shots_fired:
                self.shots_fired.add(coord)
                return coord

    def receive_shot_result(self, coordinate: Coordinate, is_hit: bool, sunk_ship: bool) -> None:
        """
        Met à jour le plateau de l'adversaire en fonction du résultat d'un coup.
        """
        pass
