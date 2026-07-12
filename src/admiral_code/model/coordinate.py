"""
Coordonnées sur le plateau de bataille navale.

Représente une position (ligne, colonne) sur la grille de jeu. Les coordonnées
sont indexées à partir de 0 en interne, mais affichées en notation classique
(lettre + chiffre, par exemple « A1 » pour la case (0, 0)).

Convention d'affichage :
  - Ligne : lettre majuscule (A = 0, B = 1, ..., J = 9)
  - Colonne : chiffre 1-indexé (1 = 0, 2 = 1, ..., 10 = 9)
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Coordinate:
    """
    Position immuable sur le plateau de jeu.

    Attributs :
      row : int — numéro de ligne (0-indexé, 0 = première ligne)
      col : int — numéro de colonne (0-indexé, 0 = première colonne)

    Immuable (frozen) pour pouvoir servir de clé de dictionnaire et d'élément
    de set — essentiel pour les structures de données du jeu (shots, confiance).
    """

    row: int
    col: int

    def __str__(self) -> str:
        """
        Représentation en notation classique de bataille navale.

        Exemples :
          Coordinate(0, 0) → « A1 »
          Coordinate(2, 4) → « C5 »
          Coordinate(9, 9) → « J10 »
        """
        row_char = chr(ord("A") + self.row)
        return f"{row_char}{self.col + 1}"

    @staticmethod
    def from_string(coord_str: str) -> "Coordinate":
        """
        Crée une coordonnée à partir d'une chaîne en notation classique.

        Exemples :
          Coordinate.from_string("A1")  → Coordinate(0, 0)
          Coordinate.from_string("C5")  → Coordinate(2, 4)

        Lève ValueError si le format est invalide.
        """
        if len(coord_str) < 2:
            raise ValueError(f"Chaîne de coordonnée invalide : {coord_str}")

        row_char = coord_str[0].upper()
        col_str = coord_str[1:]

        if not row_char.isalpha() or not col_str.isdigit():
            raise ValueError(f"Chaîne de coordonnée invalide : {coord_str}")

        row = ord(row_char) - ord("A")
        col = int(col_str) - 1

        return Coordinate(row, col)
