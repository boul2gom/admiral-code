"""
Plateau de bataille navale : placement des navires, réception des tirs, état des cases.

Le plateau est une grille carrée de taille configurable (10×10 par défaut).
Il gère le placement des navires (avec validation : limites et chevauchement),
l'enregistrement des tirs reçus, et l'interrogation de l'état de chaque case
pour l'affichage.
"""

from enum import Enum
from .coordinate import Coordinate
from .ship import Ship


class CellState(Enum):
    """
    État visuel d'une case du plateau, utilisé pour l'affichage.

    EMPTY : case vide (eau), aucun navire ni tir
    SHIP  : navire présent mais non touché (visible uniquement pour le propriétaire)
    HIT   : navire touché par un tir
    MISS  : tir manqué (eau touchée)
    SUNK  : navire coulé (toutes ses cases touchées)
    """

    EMPTY = "~"
    SHIP = "S"
    HIT = "X"
    MISS = "O"
    SUNK = "#"


class Board:
    """
    Plateau de jeu de bataille navale.

    Gère la grille, les navires placés, et les tirs reçus. Fournit les
    méthodes pour placer des navires, recevoir des tirs, et interroger
    l'état des cases.

    Attributs publics :
      size  : int              — taille du plateau (côté du carré)
      ships : list[Ship]       — navires placés sur le plateau
      shots : dict[Coord, bool] — historique des tirs (coord → touché ?)
    """

    def __init__(self, size: int = 10) -> None:
        """
        Initialise un plateau vide.

        Paramètre :
          size : taille du côté du carré (défaut 10, soit 100 cases)
        """
        self.size = size
        self.ships: list[Ship] = []
        self.shots: dict[Coordinate, bool] = {}  # Coordinate → is_hit

    def place_ship(self, ship: Ship) -> bool:
        """
        Place un navire sur le plateau.

        Vérifie que le placement est valide (dans les limites et sans
        chevauchement avec les navires existants) avant d'ajouter le navire.

        Retourne True si le placement est valide et effectué, False sinon.
        """
        if not self.is_valid_placement(ship):
            return False
        self.ships.append(ship)
        return True

    def is_valid_placement(self, ship: Ship) -> bool:
        """
        Vérifie si un placement de navire est valide.

        Un placement est valide si :
        1. Toutes les cases du navire sont dans les limites du plateau
        2. Aucune case ne chevauche un navire déjà placé
        3. Aucune case n'est adjacente (8 directions) à un navire déjà placé
        """
        ship_coords = ship.coordinates

        for coord in ship_coords:
            if not (0 <= coord.row < self.size and 0 <= coord.col < self.size):
                return False

        all_existing: set[Coordinate] = set()
        for existing_ship in self.ships:
            all_existing |= existing_ship.coordinates

        for coord in ship_coords:
            # Chevauchement direct
            if coord in all_existing:
                return False
            # Adjacence (8 directions)
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    neighbor = Coordinate(coord.row + dr, coord.col + dc)
                    if neighbor in all_existing:
                        return False

        return True

    def receive_shot(self, coordinate: Coordinate) -> tuple[bool, Ship | None]:
        """
        Traite un tir à la coordonnée donnée.

        Si la case a déjà été tirée, retourne le résultat mis en cache (sans re-couler).
        Sinon, vérifie si un navire occupe cette case et l'enregistre.

        Retourne un tuple (is_hit, sunk_ship) :
          is_hit    : True si un navire a été touché
          sunk_ship : le Ship coulé par ce tir, ou None

        Lève ValueError si la coordonnée est hors limites.
        """
        if not (0 <= coordinate.row < self.size and 0 <= coordinate.col < self.size):
            raise ValueError(f"Tir hors limites : {coordinate}")

        if coordinate in self.shots:
            return self.shots[coordinate], None

        hit_ship = None
        is_hit = False

        for ship in self.ships:
            if ship.receive_hit(coordinate):
                hit_ship = ship
                is_hit = True
                break

        self.shots[coordinate] = is_hit

        sunk_ship = hit_ship if (hit_ship and hit_ship.is_sunk()) else None
        return is_hit, sunk_ship

    def is_all_sunk(self) -> bool:
        """Vérifie si tous les navires du plateau sont coulés."""
        return len(self.ships) > 0 and all(ship.is_sunk() for ship in self.ships)

    def get_cell_state(
        self, coordinate: Coordinate, hide_ships: bool = True
    ) -> CellState:
        """
        Retourne l'état visuel d'une case pour l'affichage.

        Paramètre hide_ships :
          True  → les navires non touchés sont invisibles (vue adversaire)
          False → tous les navires sont visibles (vue propriétaire / debug)

        Priorité d'affichage : SUNK > HIT > MISS > SHIP > EMPTY.
        """
        if coordinate in self.shots:
            if self.shots[coordinate]:
                for ship in self.ships:
                    if coordinate in ship.coordinates and ship.is_sunk():
                        return CellState.SUNK
                return CellState.HIT
            else:
                return CellState.MISS

        if not hide_ships:
            for ship in self.ships:
                if coordinate in ship.coordinates:
                    return CellState.SHIP

        return CellState.EMPTY
