from enum import Enum
from typing import Dict, List, Optional
from .coordinate import Coordinate
from .ship import Ship, Orientation, ShipType

class CellState(Enum):
    EMPTY = "~"
    SHIP = "S"
    HIT = "X"
    MISS = "O"
    SUNK = "#"
    PARITY = "🛡️"

class Board:
    """
    Représente le plateau de jeu.
    """
    def __init__(self, size: int = 10):
        self.size = size
        self.ships: List[Ship] = []
        self.shots: Dict[Coordinate, bool] = {} # Coordinate -> is_hit (True if it hit a ship)

    def place_ship(self, ship: Ship) -> bool:
        """
        Place un navire sur le plateau.
        Retourne True si le placement est valide, False sinon.
        """
        if not self.is_valid_placement(ship):
            return False
        self.ships.append(ship)
        return True

    def is_valid_placement(self, ship: Ship) -> bool:
        """
        Vérifie si un placement de navire est valide (dans les limites et sans chevauchement).
        """
        ship_coords = ship.coordinates
        
        # Check bounds
        for coord in ship_coords:
            if not (0 <= coord.row < self.size and 0 <= coord.col < self.size):
                return False
        
        # Check overlap
        for existing_ship in self.ships:
            if not ship_coords.isdisjoint(existing_ship.coordinates):
                return False
                
        return True

    def receive_shot(self, coordinate: Coordinate) -> tuple[bool, Optional[Ship]]:
        """
        Traite un coup à la coordonnée donnée.
        Retourne un tuple (is_hit, sunk_ship).
        is_hit: True si un navire a été touché.
        sunk_ship: Le navire qui a été coulé, ou None si aucun navire n'a été coulé (ou juste touché).
        """
        if not (0 <= coordinate.row < self.size and 0 <= coordinate.col < self.size):
             raise ValueError(f"Shot out of bounds: {coordinate}")
        
        if coordinate in self.shots:
            # Si le joueur tire à un endroit déjà visé, c'est tant pis pour lui :
            # le coup est considéré comme manqué (pas de nouveau hit) et son tour sera passé.
            return False, None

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
        """
        Vérifie si tous les navires sur le plateau sont coulés.
        """
        return all(ship.is_sunk() for ship in self.ships)

    def get_cell_state(self, coordinate: Coordinate, hide_ships: bool = True) -> CellState:
        """
        Renvoie l'état d'une case pour l'afficher.
        """
        if coordinate in self.shots:
            if self.shots[coordinate]:
                # Vérifie si le navire à cette position est coulé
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
