"""
Joueur adversaire menteur — hérite de SmartPlayer pour le tir intelligent.

Deux modes de mensonge :

  IDEAL (Niveau 1 — garantie mathématique) :
    Au plus 1 mensonge par fenêtre glissante de 7 tirs consécutifs.
    Probabilité de base p = max_lies / total_tours, mais sous contrainte
    de fenêtre. Garantit que chaque bloc Hamming reçoit ≤ 1 erreur.
    Ham(3) corrige toujours → taux de correction 100%.

  INTELLIGENT (Niveau 2 — mensonge stratégique) :
    Ment de préférence sur les TOUCHÉS (dire « manqué » quand c'est touché)
    pour empêcher l'attaquant de passer en mode target. Garde des mensonges
    en réserve pour les moments critiques. Pas de contrainte de fenêtre →
    un bloc peut recevoir 0, 1, ou 2+ mensonges.
"""

import random
from enum import Enum

from .smart_player import SmartPlayer
from ..model.coordinate import Coordinate


class LyingMode(Enum):
    """
    Mode de mensonge du LyingPlayer.

    INTELLIGENT — Niveau 2 (analyse statistique) :
      Le défenseur ment stratégiquement : il privilégie les mensonges sur les
      touchés pour empêcher l'adversaire de passer en mode target. Un bloc
      Hamming peut recevoir plusieurs mensonges ; la correction n'est pas garantie.

    IDEAL — Niveau 1 (garantie mathématique) :
      Le défenseur respecte au plus 1 mensonge par fenêtre de 7 tirs consécutifs.
      Garantie de correction à 100% car d(Ham(3)) = 3 → correction d'1 erreur/bloc.
    """

    INTELLIGENT = "intelligent"  # Niveau 2 : mensonges stratégiques
    IDEAL = "ideal"  # Niveau 1 : ≤ 1 mensonge/fenêtre


class LyingPlayer(SmartPlayer):
    """
    Joueur adversaire (défenseur) intelligent qui ment stratégiquement.

    Hérite de SmartPlayer pour le tir intelligent (hunt/target) et le
    placement amélioré des bateaux. Ajoute la logique de mensonge dans
    repondre_au_tir().

    Le capital de mensonges est global : une fois max_lies mensonges émis,
    le joueur répond honnêtement jusqu'à la fin de la partie.
    """

    def __init__(
        self,
        name: str,
        max_lies: int = 3,
        total_tours: int = 50,
        mode: LyingMode = LyingMode.INTELLIGENT,
    ) -> None:
        """
        Initialise le LyingPlayer.

        Paramètres :
          name        : nom du joueur
          max_lies    : capital total de mensonges sur toute la partie
          total_tours : nombre estimé de tirs reçus (calibre la probabilité)
          mode        : LyingMode.INTELLIGENT ou LyingMode.IDEAL
        """
        assert max_lies >= 0, f"max_lies doit être ≥ 0, reçu {max_lies}"
        assert total_tours >= 1, f"total_tours doit être ≥ 1, reçu {total_tours}"

        super().__init__(name)

        self._max_lies = max_lies
        self._mode = mode
        self._lie_prob = max_lies / total_tours
        self._total_lies = 0
        self._total_shots = 0

        # Fenêtre glissante des 7 derniers tirs (True = mensonge)
        self._recent_lies: list[bool] = []

    def repondre_au_tir(self, coordinate: Coordinate, true_result: bool) -> bool:
        """
        Décide de répondre honnêtement ou de mentir.

        Mode IDEAL :
          Ment avec probabilité p, mais seulement si aucun mensonge dans la
          fenêtre glissante de 7 tirs (≤ 1 mensonge/fenêtre).

        Mode INTELLIGENT :
          - Si c'est un touché : probabilité de mentir = 2 × p (ment plus souvent
            sur les touchés pour cacher les bateaux)
          - Si c'est un manqué : probabilité de mentir = p / 2 (peu d'intérêt à
            mentir sur un manqué — gaspille le capital)
          - Pas de contrainte de fenêtre
        """
        self._total_shots += 1

        # Maintenir la fenêtre glissante
        self._recent_lies.append(False)
        if len(self._recent_lies) > 7:
            self._recent_lies.pop(0)

        # Règle : ne jamais mentir sur un tir qui coule un navire
        # (en bataille navale, le naufrage doit être annoncé)
        if true_result:
            for ship in self.board.ships:
                if coordinate in ship.coordinates and ship.is_sunk():
                    return true_result

        # Capital épuisé
        if self._total_lies >= self._max_lies:
            return true_result

        # Décision selon le mode
        if self._mode == LyingMode.IDEAL:
            mensonges_dans_fenetre = sum(self._recent_lies)
            va_mentir = random.random() < self._lie_prob and mensonges_dans_fenetre == 0
        else:
            # INTELLIGENT : ment plus sur les touchés
            if true_result:
                # C'est un touché → forte envie de mentir (dire "manqué")
                va_mentir = random.random() < min(2 * self._lie_prob, 0.8)
            else:
                # C'est un manqué → faible intérêt de mentir
                va_mentir = random.random() < (self._lie_prob / 2)

        if va_mentir:
            self._total_lies += 1
            self._recent_lies[-1] = True
            return not true_result

        return true_result

    @property
    def total_lies(self) -> int:
        """Nombre total de mensonges émis."""
        return self._total_lies

    @property
    def total_shots(self) -> int:
        """Nombre total de tirs reçus."""
        return self._total_shots

    @property
    def lying_mode(self) -> LyingMode:
        """Mode de mensonge (INTELLIGENT ou IDEAL)."""
        return self._mode

    @property
    def max_lies(self) -> int:
        """Capital maximum de mensonges."""
        return self._max_lies

    @property
    def capital_restant(self) -> int:
        """Mensonges encore disponibles."""
        return self._max_lies - self._total_lies

    def __str__(self) -> str:
        return (
            f"LyingPlayer("
            f"name={self.name}, "
            f"mode={self._mode.value}, "
            f"lies={self._total_lies}/{self._max_lies})"
        )
