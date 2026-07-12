"""
Navires de bataille navale : types, orientations et gestion des touches.

Chaque navire est défini par son type (qui détermine sa taille), sa position
de proue (bow) et son orientation. Le navire maintient l'ensemble des cases
touchées et peut déterminer s'il est coulé (toutes ses cases sont touchées).

Types standard :
  CARRIER    (5 cases)  — Porte-avions
  BATTLESHIP (4 cases)  — Cuirassé
  CRUISER    (3 cases)  — Croiseur
  SUBMARINE  (3 cases)  — Sous-marin
  DESTROYER  (2 cases)  — Destroyer
"""

from enum import Enum
from .coordinate import Coordinate


class ShipType(Enum):
    """
    Type de navire avec sa taille associée.

    La valeur de chaque membre est la taille du navire en nombre de cases.
    Deux types partagent la même taille (CRUISER et SUBMARINE = 3), ce qui
    est conforme aux règles classiques de la bataille navale.
    """

    CARRIER = 5
    BATTLESHIP = 4
    CRUISER = 3
    SUBMARINE = 3
    DESTROYER = 2


class Orientation(Enum):
    """Orientation d'un navire sur le plateau : horizontal ou vertical."""

    HORIZONTAL = "HORIZONTAL"
    VERTICAL = "VERTICAL"


class Ship:
    """
    Navire sur le plateau de bataille navale.

    Un navire occupe un ensemble contigu de cases déterminé par sa proue
    (bow_coordinate), son orientation et sa taille. Il maintient l'ensemble
    des cases touchées par des tirs adverses.

    Invariant : le navire est coulé ssi toutes ses cases ont été touchées.
    """

    def __init__(
        self, ship_type: ShipType, bow_coordinate: Coordinate, orientation: Orientation
    ) -> None:
        """
        Initialise un navire.

        Paramètres :
          ship_type      : type du navire (détermine la taille)
          bow_coordinate : position de la proue (case d'ancrage)
          orientation    : HORIZONTAL (s'étend vers la droite) ou VERTICAL (s'étend vers le bas)
        """
        self.type = ship_type
        self.bow_coordinate = bow_coordinate
        self.orientation = orientation
        self.hits: set[Coordinate] = set()

    @property
    def size(self) -> int:
        """Taille du navire en nombre de cases (déterminée par le type)."""
        return self.type.value

    @property
    def coordinates(self) -> set[Coordinate]:
        """
        Ensemble des coordonnées occupées par ce navire.

        Calculé à partir de la proue, de l'orientation et de la taille.
        Pour un navire horizontal de taille 3 en (2, 1) :
          {(2,1), (2,2), (2,3)}
        Pour un navire vertical de taille 3 en (2, 1) :
          {(2,1), (3,1), (4,1)}
        """
        coords = set()
        for i in range(self.size):
            if self.orientation == Orientation.HORIZONTAL:
                coords.add(
                    Coordinate(self.bow_coordinate.row, self.bow_coordinate.col + i)
                )
            else:
                coords.add(
                    Coordinate(self.bow_coordinate.row + i, self.bow_coordinate.col)
                )
        return coords

    def is_sunk(self) -> bool:
        """
        Vérifie si le navire est coulé.

        Un navire est coulé lorsque toutes ses cases ont été touchées,
        c'est-à-dire quand self.hits ⊇ self.coordinates.
        """
        return self.coordinates.issubset(self.hits)

    def receive_hit(self, coordinate: Coordinate) -> bool:
        """
        Enregistre un tir sur le navire.

        Si la coordonnée fait partie du navire, elle est ajoutée à l'ensemble
        des touches. Retourne True si le navire a été touché, False sinon.
        """
        if coordinate in self.coordinates:
            self.hits.add(coordinate)
            return True
        return False

    def __str__(self) -> str:
        """Représentation textuelle : type, taille, position et orientation."""
        return f"{self.type.name} ({self.size}) at {self.bow_coordinate} {self.orientation.name}"
