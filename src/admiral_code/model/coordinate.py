from dataclasses import dataclass

@dataclass(frozen=True)
class Coordinate:
    """
    Représente une position sur le plateau de jeu.
    Les coordonnées sont indexées à partir de 0, mais sont affichées à partir de 1.
    """
    row: int
    col: int

    def __str__(self) -> str:
        """
        Retourne la représentation sous forme de chaîne de caractères (par exemple, 'A1').
        """
        row_char = chr(ord('A') + self.row)
        return f"{row_char}{self.col + 1}"

    @staticmethod
    def from_string(coord_str: str) -> 'Coordinate':
        """
        Crée une coordonnée à partir d'une chaîne de caractères.
        """
        if len(coord_str) < 2:
            raise ValueError(f"Invalid coordinate string: {coord_str}")
        
        row_char = coord_str[0].upper()
        col_str = coord_str[1:]
        
        if not row_char.isalpha() or not col_str.isdigit():
             raise ValueError(f"Invalid coordinate string: {coord_str}")

        row = ord(row_char) - ord('A')
        col = int(col_str) - 1
        
        return Coordinate(row, col)
