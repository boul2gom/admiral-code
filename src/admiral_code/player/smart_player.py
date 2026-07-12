"""
Joueur IA intelligent utilisant la stratégie hunt/target.

SmartPlayer est le joueur de base « humainement intelligent » :
- Placement aléatoire des bateaux (évite les bords si possible)
- Tir guidé par la carte de probabilité (hunt) et la poursuite (target)
- Sert de classe parente pour SmartLyingPlayer
"""

from .player import Player
from .targeting import TargetingSystem, placer_bateaux_intelligemment
from ..model.coordinate import Coordinate


class SmartPlayer(Player):
    """
    Joueur IA utilisant le système de ciblage hunt/target.

    Stratégie offensive :
      - HUNT : tire sur la case à plus haute probabilité (carte de probabilité
        basée sur les placements possibles des bateaux restants + bonus damier)
      - TARGET : après un touché, explore les adjacentes, détecte l'axe du bateau,
        continue dans l'axe jusqu'à ce que le bateau soit coulé

    Stratégie de placement :
      - Place les bateaux aléatoirement, avec préférence pour les positions
        éloignées des bords (plus difficiles à trouver pour l'adversaire)
    """

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._targeting = TargetingSystem(board_size=self.board.size)

    def place_ships(self) -> None:
        """
        Place les navires avec une stratégie de placement améliorée.

        Délègue à placer_bateaux_intelligemment() qui privilégie la zone
        intérieure du plateau pour réduire la surface d'attaque.
        """
        placer_bateaux_intelligemment(self.board)

    def get_shot_coordinate(self) -> Coordinate:
        """Retourne la meilleure case à tirer selon le système hunt/target."""
        return self._targeting.prochain_tir()

    def receive_shot_result(
        self, coordinate: Coordinate, is_hit: bool, sunk_ship: bool
    ) -> None:
        """Met à jour le système de ciblage avec le résultat du tir."""
        self._targeting.enregistrer_tir(coordinate, is_hit, sunk_ship)

    @property
    def targeting(self) -> TargetingSystem:
        """Accès au système de ciblage (pour sous-classes et tests)."""
        return self._targeting

    def __str__(self) -> str:
        return (
            f"SmartPlayer("
            f"name={self.name}, "
            f"mode={self._targeting.mode}, "
            f"restants={self._targeting.bateaux_restants})"
        )
