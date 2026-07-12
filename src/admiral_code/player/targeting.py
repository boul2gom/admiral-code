"""
Système de ciblage intelligent (hunt/target) partagé entre SmartPlayer et DetectorPlayer.

Stratégie classique de bataille navale en deux modes :

  HUNT (recherche) — Quand aucun bateau n'est partiellement touché :
    Maintient une carte de probabilité : pour chaque case inconnue, compte
    combien de placements valides de bateaux restants la couvrent. Tire en
    priorité sur la case à plus haute probabilité. Utilise un bonus damier
    (les bateaux de taille ≥ 2 touchent forcément une case de chaque couleur).

  TARGET (poursuite) — Quand un touché non coulé existe :
    Explore les cases adjacentes au touché. Quand un 2ᵉ touché est obtenu,
    détermine l'axe du bateau et continue dans cet axe. Revient en HUNT
    quand le bateau est coulé.
"""

import random

from ..model.board import Board
from ..model.coordinate import Coordinate
from ..model.ship import Ship, ShipType, Orientation


# Types de bateaux standard de la bataille navale
TYPES_BATEAUX_STANDARD: list[ShipType] = [
    ShipType.CARRIER,
    ShipType.BATTLESHIP,
    ShipType.CRUISER,
    ShipType.SUBMARINE,
    ShipType.DESTROYER,
]


class TargetingSystem:
    """
    Système de ciblage intelligent pour la bataille navale.

    Utilisé comme composant par SmartPlayer et DetectorPlayer pour fournir
    des recommandations de tir basées sur les informations accumulées.
    """

    def __init__(self, board_size: int = 10) -> None:
        self._size = board_size

        # Cases déjà tirées et leurs résultats
        self._tirs: set[Coordinate] = set()
        self._resultats: dict[Coordinate, bool] = {}  # coord → is_hit

        # Touches non encore attribués à un bateau coulé
        self._touches_actifs: list[Coordinate] = []

        # Bateaux restants à couler (par taille)
        self._bateaux_restants: list[int] = [st.value for st in TYPES_BATEAUX_STANDARD]

    def enregistrer_tir(self, coord: Coordinate, is_hit: bool, sunk: bool) -> None:
        """
        Enregistre le résultat d'un tir et met à jour l'état interne.

        Si sunk=True, retire le bateau coulé des restants et nettoie les
        touches actifs correspondants.
        """
        self._tirs.add(coord)
        self._resultats[coord] = is_hit

        if is_hit:
            self._touches_actifs.append(coord)

        if sunk:
            self._retirer_bateau_coule()

    def corriger_tir(self, coord: Coordinate, is_hit: bool) -> None:
        """
        Corrige le résultat d'un tir après vérification Hamming.

        Appelé par DetectorPlayer._finaliser_bloc() quand le syndrome ajusté
        identifie un mensonge et corrige la valeur. Met à jour _resultats et
        nettoie _touches_actifs pour maintenir la cohérence du targeting.
        """
        if coord not in self._tirs:
            return
        ancienne_valeur = self._resultats.get(coord)
        self._resultats[coord] = is_hit
        # Correction touché → manqué : retirer des touches actifs
        if ancienne_valeur and not is_hit and coord in self._touches_actifs:
            self._touches_actifs.remove(coord)
        # Correction manqué → touché : ajouter aux touches actifs
        if not ancienne_valeur and is_hit and coord not in self._touches_actifs:
            self._touches_actifs.append(coord)

    def prochain_tir(self, exclus: set[Coordinate] | None = None) -> Coordinate:
        """
        Retourne la meilleure case à tirer.

        Paramètre exclus : cases à ne pas considérer (utilisé par DetectorPlayer
        pour exclure les cases déjà assignées à un bloc Hamming en cours).

        Mode TARGET si des touches actifs existent, sinon mode HUNT.
        """
        exclus = exclus or set()
        interdites = self._tirs | exclus

        if self._touches_actifs:
            cible = self._target(interdites)
            if cible is not None:
                return cible

        return self._hunt(interdites)

    def candidats_prioritaires(
        self, n: int, exclus: set[Coordinate] | None = None
    ) -> list[Coordinate]:
        """
        Retourne les n meilleures cases à explorer, triées par probabilité décroissante.

        Utile pour DetectorPlayer qui a besoin de 4 candidats de données pour
        un bloc Hamming.
        """
        exclus = exclus or set()
        interdites = self._tirs | exclus
        probas = self._calculer_probabilites(interdites)

        # Trier par probabilité décroissante
        triees = sorted(probas.keys(), key=lambda c: probas[c], reverse=True)
        return triees[:n]

    @property
    def mode(self) -> str:
        """Retourne le mode courant : 'target' ou 'hunt'."""
        return "target" if self._touches_actifs else "hunt"

    @property
    def bateaux_restants(self) -> list[int]:
        """Tailles des bateaux restants à couler."""
        return list(self._bateaux_restants)

    # --- Méthodes internes ---

    def _hunt(self, interdites: set[Coordinate]) -> Coordinate:
        """
        Mode HUNT : tir basé sur la carte de probabilité.

        Sélectionne la case non tirée avec la plus haute probabilité d'abriter
        un bateau. En cas d'égalité, préfère les cases du damier (bonus).
        """
        probas = self._calculer_probabilites(interdites)

        if not probas:
            # Fallback : toute case non tirée
            for r in range(self._size):
                for c in range(self._size):
                    coord = Coordinate(r, c)
                    if coord not in interdites:
                        return coord
            raise RuntimeError("Plus aucune case disponible")

        return max(probas.keys(), key=lambda c: probas[c])

    def _target(self, interdites: set[Coordinate]) -> Coordinate | None:
        """
        Mode TARGET : poursuite d'un bateau partiellement touché.

        Stratégie :
        1. S'il y a ≥ 2 touches alignés → continuer dans l'axe détecté
        2. Sinon → explorer les 4 cases adjacentes au dernier touché
        """
        if not self._touches_actifs:
            return None

        # Chercher un axe parmi les touches actifs
        axe = self._detecter_axe()

        if axe is not None:
            candidats = self._candidats_axe(axe, interdites)
            if candidats:
                return candidats[0]

        # Pas d'axe clair : explorer les adjacentes de chaque touché actif
        for touche in reversed(self._touches_actifs):
            adjacentes = self._cases_adjacentes(touche)
            for adj in adjacentes:
                if adj not in interdites:
                    return adj

        return None

    def _detecter_axe(self) -> str | None:
        """
        Détecte l'axe d'alignement des touches actifs.

        Retourne 'horizontal' si ≥ 2 touches sur la même ligne,
        'vertical' si ≥ 2 touches sur la même colonne, None sinon.
        """
        if len(self._touches_actifs) < 2:
            return None

        # Vérifier alignement horizontal (même ligne)
        lignes = [c.row for c in self._touches_actifs]
        if len(set(lignes)) == 1:
            return "horizontal"

        # Vérifier alignement vertical (même colonne)
        colonnes = [c.col for c in self._touches_actifs]
        if len(set(colonnes)) == 1:
            return "vertical"

        return None

    def _candidats_axe(self, axe: str, interdites: set[Coordinate]) -> list[Coordinate]:
        """
        Retourne les cases à explorer aux extrémités de l'axe détecté.

        Trie les touches par position, puis propose les cases juste avant le
        premier et juste après le dernier sur l'axe.
        """
        candidats = []

        if axe == "horizontal":
            ligne = self._touches_actifs[0].row
            cols = sorted(c.col for c in self._touches_actifs)
            # Étendre à gauche
            gauche = Coordinate(ligne, cols[0] - 1)
            if self._valide(gauche) and gauche not in interdites:
                candidats.append(gauche)
            # Étendre à droite
            droite = Coordinate(ligne, cols[-1] + 1)
            if self._valide(droite) and droite not in interdites:
                candidats.append(droite)
        else:  # vertical
            colonne = self._touches_actifs[0].col
            rows = sorted(c.row for c in self._touches_actifs)
            # Étendre en haut
            haut = Coordinate(rows[0] - 1, colonne)
            if self._valide(haut) and haut not in interdites:
                candidats.append(haut)
            # Étendre en bas
            bas = Coordinate(rows[-1] + 1, colonne)
            if self._valide(bas) and bas not in interdites:
                candidats.append(bas)

        return candidats

    def _cases_adjacentes(self, coord: Coordinate) -> list[Coordinate]:
        """Retourne les 4 cases adjacentes (haut, bas, gauche, droite) valides."""
        deltas = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        adjacentes = []
        for dr, dc in deltas:
            voisin = Coordinate(coord.row + dr, coord.col + dc)
            if self._valide(voisin):
                adjacentes.append(voisin)
        return adjacentes

    def _calculer_probabilites(
        self, interdites: set[Coordinate]
    ) -> dict[Coordinate, float]:
        """
        Calcule la carte de probabilité pour le mode HUNT.

        Pour chaque case libre, compte combien de placements valides de bateaux
        restants la couvrent. Ajoute un bonus damier (cases (r+c) % 2 == 0)
        car les bateaux de taille ≥ 2 couvrent au moins une case de chaque couleur.
        """
        probas: dict[Coordinate, float] = {}

        # Initialiser toutes les cases libres
        for r in range(self._size):
            for c in range(self._size):
                coord = Coordinate(r, c)
                if coord not in interdites:
                    probas[coord] = 0.0

        if not probas:
            return probas

        # Pour chaque taille de bateau restante
        for taille in self._bateaux_restants:
            for r in range(self._size):
                for c in range(self._size):
                    # Essayer horizontal
                    coords_h = [Coordinate(r, c + i) for i in range(taille)]
                    if self._placement_valide(coords_h, interdites):
                        for coord in coords_h:
                            if coord in probas:
                                probas[coord] += 1.0

                    # Essayer vertical
                    coords_v = [Coordinate(r + i, c) for i in range(taille)]
                    if self._placement_valide(coords_v, interdites):
                        for coord in coords_v:
                            if coord in probas:
                                probas[coord] += 1.0

        # Bonus damier : les cases du damier primaire sont plus probables
        taille_min = min(self._bateaux_restants) if self._bateaux_restants else 2
        if taille_min >= 2:
            for coord in probas:
                if (coord.row + coord.col) % 2 == 0:
                    probas[coord] += 0.5

        return probas

    def _placement_valide(
        self, coords: list[Coordinate], interdites: set[Coordinate]
    ) -> bool:
        """
        Vérifie qu'un placement hypothétique de bateau est valide.

        Un placement est invalide si une case est hors limites, déjà tirée
        (et manquée), ou interdite. Les cases touchées (hit) sont acceptées
        car un bateau non coulé passe par des cases déjà touchées.
        """
        for coord in coords:
            if not self._valide(coord):
                return False
            if coord in interdites and coord not in self._touches_actifs:
                return False
            # Case tirée et manquée → pas de bateau ici
            if coord in self._resultats and not self._resultats[coord]:
                return False
        return True

    def _retirer_bateau_coule(self) -> None:
        """
        Retire le bateau le plus probable des restants et nettoie les touches actifs.

        Quand un bateau est coulé, on cherche la taille de bateau restante
        qui correspond au nombre de touches actifs alignés. Si aucune
        correspondance exacte, on retire la taille la plus proche du nombre
        de touches (minimise l'écart entre le tracking et la réalité).
        """
        nb_touches = len(self._touches_actifs)

        # Chercher une taille correspondante exacte
        if nb_touches in self._bateaux_restants:
            self._bateaux_restants.remove(nb_touches)
        elif self._bateaux_restants:
            # Fallback : retirer la taille la plus proche du nombre de touches
            plus_proche = min(self._bateaux_restants, key=lambda t: abs(t - nb_touches))
            self._bateaux_restants.remove(plus_proche)

        # Nettoyer les touches actifs (le bateau est coulé)
        self._touches_actifs.clear()

    def _valide(self, coord: Coordinate) -> bool:
        """Vérifie que la coordonnée est dans les limites du plateau."""
        return 0 <= coord.row < self._size and 0 <= coord.col < self._size


def placer_bateaux_intelligemment(board: Board) -> None:
    """
    Place les 5 navires standard sur le plateau avec une stratégie améliorée.

    Tente en priorité de placer les bateaux dans la zone intérieure du plateau
    (marge de 1 case depuis les bords) pour réduire la surface d'attaque.
    Se rabat sur un placement aléatoire sans restriction après 20 tentatives.

    Utilisée par SmartPlayer et DetectorPlayer pour éviter la duplication de code.
    """
    for ship_type in TYPES_BATEAUX_STANDARD:
        place = False
        tentatives = 0
        while not place:
            tentatives += 1
            if tentatives <= 20:
                marge = 1
                ligne = random.randint(marge, board.size - 1 - marge)
                colonne = random.randint(marge, board.size - 1 - marge)
            else:
                ligne = random.randint(0, board.size - 1)
                colonne = random.randint(0, board.size - 1)

            orientation = random.choice(list(Orientation))
            try:
                proue = Coordinate(ligne, colonne)
                navire = Ship(ship_type, proue, orientation)
                if board.place_ship(navire):
                    place = True
            except ValueError:
                continue
