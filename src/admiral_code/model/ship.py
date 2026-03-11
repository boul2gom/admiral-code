from enum import Enum
from typing import Set
from .coordinate import Coordinate

class ShipType(Enum):
    CARRIER = 5
    BATTLESHIP = 4
    CRUISER = 3
    SUBMARINE = 3
    DESTROYER = 2

class Orientation(Enum):
    HORIZONTAL = "HORIZONTAL"
    VERTICAL = "VERTICAL"

class Ship:
    """
    Représente un navire sur le plateau.
    """
    def __init__(self, ship_type: ShipType, bow_coordinate: Coordinate, orientation: Orientation):
        self.type = ship_type
        self.bow_coordinate = bow_coordinate
        self.orientation = orientation
        self.hits: Set[Coordinate] = set()

    @property
    def size(self) -> int:
        """
        Retourne la taille du navire.
        """
        return self.type.value

    @property
    def coordinates(self) -> Set[Coordinate]:
        """
        Retourne l'ensemble des coordonnées occupées par ce navire.
        """
        coords = set()
        for i in range(self.size):
            if self.orientation == Orientation.HORIZONTAL:
                coords.add(Coordinate(self.bow_coordinate.row, self.bow_coordinate.col + i))
            else:
                coords.add(Coordinate(self.bow_coordinate.row + i, self.bow_coordinate.col))
        return coords

    def is_sunk(self) -> bool:
        """
        Retourne True si toutes les coordonnées du navire ont été touchées.
        """
        return self.coordinates.issubset(self.hits)

    def receive_hit(self, coordinate: Coordinate) -> bool:
        """
        Enregistre un coup sur le navire si la coordonnée fait partie du navire.
        Retourne True si le navire a été touché, False sinon.
        """
        if coordinate in self.coordinates:
            self.hits.add(coordinate)
            return True
        return False
    
    def __str__(self) -> str:
        """
        Retourne une représentation sous forme de chaîne de caractères du navire.
        """
        return f"{self.type.name} ({self.size}) at {self.bow_coordinate} {self.orientation.name}"
