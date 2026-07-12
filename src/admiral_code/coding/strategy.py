from dataclasses import dataclass

from .hamming import construire_H, extraire_donnees
from .field import multiplier_mat_vecteur, add_f2
from ..model.coordinate import Coordinate


@dataclass
class ShotBlock:
    """
    Bloc de n=7 tirs structurés selon le code de Hamming Ham(3).

    Dans Ham(3), les positions 1 à 7 se répartissent en :
    - Positions de parité (puissances de 2) : 1=p₁, 2=p₂, 4=p₃
    - Positions de données (non-puissances de 2) : 3=d₁, 5=d₂, 6=d₃, 7=d₄

    Un bloc associe 4 cases de données (vraies valeurs inconnues) à 3 cases de
    contrôle dont on connaît la vraie valeur, tirées parmi les cases confirmées.

    Détection par syndrome ajusté :
      On construit le vecteur « attendu » : valeurs de contrôle connues aux
      positions de parité, réponses reçues aux positions de données. Le diff
      (reçu ⊕ attendu) n'est non-nul qu'aux positions de contrôle où l'adversaire
      a menti. Le syndrome H × diff localise le mensonge sur un contrôle.
      Les mensonges sur les données sont invisibles dans le bloc courant mais
      seront détectés quand ces données deviendront contrôles (chaîne de confiance).

    Précondition : len(data_shots) == 4, len(control_shots) == 3, len(control_values) == 3.
    """

    data_shots: list[Coordinate]  # Les 4 cases à explorer, vraies valeurs inconnues
    control_shots: list[Coordinate]  # Les 3 cases de contrôle, vraies valeurs connues
    control_values: list[int]  # Vraies valeurs des cases de contrôle, ∈ {0, 1}

    def __post_init__(self) -> None:
        assert len(self.data_shots) == 4, (
            f"Un bloc Ham(3) requiert exactement 4 cases de données, "
            f"reçu {len(self.data_shots)}"
        )
        assert len(self.control_shots) == 3, (
            f"Un bloc Ham(3) requiert exactement 3 cases de contrôle, "
            f"reçu {len(self.control_shots)}"
        )
        assert len(self.control_values) == 3, (
            f"Doit fournir exactement 3 valeurs de contrôle, "
            f"reçu {len(self.control_values)}"
        )
        for i in range(3):
            assert self.control_values[i] in (0, 1), (
                f"Valeur de contrôle {i} hors de F₂ : {self.control_values[i]}"
            )

    def tirs_ordonnes(self) -> list[Coordinate]:
        """
        Retourne les 7 cases dans l'ordre des positions Hamming 1..7.

        L'ordre est dicté par la numérotation Hamming (1-indexed) :
          pos 1 = p₁ → control_shots[0]
          pos 2 = p₂ → control_shots[1]
          pos 3 = d₁ → data_shots[0]
          pos 4 = p₃ → control_shots[2]
          pos 5 = d₂ → data_shots[1]
          pos 6 = d₃ → data_shots[2]
          pos 7 = d₄ → data_shots[3]

        L'ordre est fondamental : le décodeur Ham(3) interprète le i-ème bit
        du mot reçu comme la réponse à la case à la position i dans cette liste.
        La position 1-based retournée par decoder() s'indexe directement dans
        tirs_ordonnes() (via pos - 1 en 0-based).
        """
        # Correspondance position Hamming → case (construction explicite, position par position)
        ordre = []
        ordre.append(self.control_shots[0])  # pos 1 = p₁ (parité, puissance de 2)
        ordre.append(self.control_shots[1])  # pos 2 = p₂ (parité, puissance de 2)
        ordre.append(self.data_shots[0])  # pos 3 = d₁ (données)
        ordre.append(self.control_shots[2])  # pos 4 = p₃ (parité, puissance de 2)
        ordre.append(self.data_shots[1])  # pos 5 = d₂ (données)
        ordre.append(self.data_shots[2])  # pos 6 = d₃ (données)
        ordre.append(self.data_shots[3])  # pos 7 = d₄ (données)
        return ordre

    def construire_expected(self, reponses: list[int]) -> list[int]:
        """
        Construit le vecteur « attendu » pour le calcul du syndrome ajusté.

        Le vecteur attendu combine :
        - Les VRAIES valeurs connues aux positions de contrôle (1, 2, 4)
        - Les réponses REÇUES aux positions de données (3, 5, 6, 7)

        Ainsi, diff = reponses ⊕ expected n'est non-nul qu'aux positions de
        contrôle où l'adversaire a menti (réponse ≠ valeur connue).

        Précondition : len(reponses) == 7.
        """
        assert len(reponses) == 7, f"Attendu 7 réponses, reçu {len(reponses)}"
        expected = [0] * 7
        expected[0] = self.control_values[0]  # pos 1 = p₁
        expected[1] = self.control_values[1]  # pos 2 = p₂
        expected[2] = reponses[2]  # pos 3 = d₁ (donnée reçue)
        expected[3] = self.control_values[2]  # pos 4 = p₃
        expected[4] = reponses[4]  # pos 5 = d₂ (donnée reçue)
        expected[5] = reponses[5]  # pos 6 = d₃ (donnée reçue)
        expected[6] = reponses[6]  # pos 7 = d₄ (donnée reçue)
        return expected


class HammingStrategy:
    """
    Stratégie de jeu utilisant Ham(3) pour détecter les mensonges adverses.

    Principe — syndrome ajusté (THEORIE.md § 11) :
      On tire par blocs de n=7 cases : k=4 cases de données (inconnues) aux
      positions Hamming 3, 5, 6, 7, et m=3 cases de contrôle (valeurs connues)
      aux positions Hamming 1, 2, 4.

      Après réception des 7 réponses r, on construit le vecteur attendu :
        expected = (ctrl₁, ctrl₂, r₃, ctrl₃, r₅, r₆, r₇)
      puis le diff :
        diff = r ⊕ expected

      Le diff n'est non-nul qu'aux positions de contrôle où la réponse reçue
      diffère de la valeur connue → mensonge sur un contrôle.

      Le syndrome s = H × diff localise le mensonge :
        s = 0 → aucune incohérence (pas de faux positif, même avec bateaux)
        s ≠ 0 → pos = valeur binaire de s (MSB-first, 1-based)

    Chaîne de confiance :
      Les mensonges sur les données sont invisibles dans le bloc courant
      (diff = 0 aux positions de données par construction). Ils seront détectés
      dans les blocs suivants quand ces données deviendront des contrôles :
      si l'adversaire ment à nouveau, la valeur différera de notre « confirmée »
      (même si celle-ci était fausse), créant une incohérence détectable.

    Le joueur maintient un dictionnaire de cases confirmées (valeurs sûres ou
    tentatives). Toute case confirmée (valeur 0 ou 1) peut servir de contrôle.
    """

    def __init__(self, taille_plateau: int = 10) -> None:
        """
        Initialise la stratégie pour un plateau de taille_plateau × taille_plateau.

        Précondition : taille_plateau ≥ 1.
        """
        assert taille_plateau >= 1, f"Taille de plateau invalide : {taille_plateau}"

        self._taille = taille_plateau
        self._confirmees: dict[Coordinate, int] = {}  # Cases dont la valeur est sûre
        self._compteur_mensonges: int = 0  # Nombre total de mensonges détectés
        self._historique: list[dict] = []  # Résultats de tous les blocs traités

        # Chaîne de confiance : données du bloc N → contrôles du bloc N+1
        self._prochains_controles: list[tuple[Coordinate, int]] = []

    def ajouter_confirme(self, coord: Coordinate, valeur: int) -> None:
        """
        Marque une case comme confirmée avec la valeur donnée.

        Une case confirmée est une case dont la vraie réponse est connue avec
        certitude (par vérification Hamming, tir répété, ou déduction). Elle
        peut ensuite servir de case de contrôle dans un bloc futur.

        valeur = 0 → manqué confirmé  (la case est vide)
        valeur = 1 → touché confirmé  (la case contient un bateau)

        Précondition : valeur ∈ {0, 1}.
        """
        assert valeur in (0, 1), (
            f"Valeur hors de F₂ : {valeur} — doit être 0 (manqué) ou 1 (touché)"
        )

        self._confirmees[coord] = valeur

    def enregistrer_donnees_bloc(
        self, data_shots: list[Coordinate], valeurs: list[int]
    ) -> None:
        """
        Enfile les données corrigées d'un bloc pour servir de contrôles au suivant.

        C'est le mécanisme de la chaîne de confiance : les données du bloc N
        deviennent les contrôles du bloc N+1. Si un mensonge invisible a faussé
        une donnée, la valeur stockée sera incohérente avec la réponse future
        de l'adversaire → le syndrome la détectera.
        """
        for coord, val in zip(data_shots, valeurs):
            self._prochains_controles.append((coord, val))

    def construire_bloc(self, candidats_donnees: list[Coordinate]) -> ShotBlock | None:
        """
        Tente de construire un bloc de vérification Ham(3) à partir de candidats.

        Sélection des contrôles par priorité (chaîne de confiance) :
          1. Données du bloc précédent (file _prochains_controles)
          2. Cases confirmées les plus récentes (fin du dict _confirmees)

        Retourne None si ressources insuffisantes (< 3 confirmées ou < 4 candidats).
        """
        if len(self._confirmees) < 3 or len(candidats_donnees) < 4:
            return None

        donnees = candidats_donnees[:4]
        donnees_set = set(donnees)

        # Priorité 1 : chaîne de confiance (données du bloc précédent)
        controles: list[tuple[Coordinate, int]] = []
        restants: list[tuple[Coordinate, int]] = []
        for coord, val in self._prochains_controles:
            if coord not in donnees_set and len(controles) < 3:
                # Utiliser la valeur corrigée par ARQ si disponible
                val_courante = self._confirmees.get(coord, val)
                controles.append((coord, val_courante))
            else:
                restants.append((coord, val))
        self._prochains_controles = restants

        # Priorité 2 : compléter depuis les confirmées (les plus récentes d'abord)
        if len(controles) < 3:
            controles_set = {c for c, _ in controles}
            for coord in reversed(list(self._confirmees.keys())):
                if coord not in donnees_set and coord not in controles_set:
                    controles.append((coord, self._confirmees[coord]))
                    controles_set.add(coord)
                    if len(controles) == 3:
                        break

        if len(controles) < 3:
            return None

        return ShotBlock(
            data_shots=donnees,
            control_shots=[c for c, v in controles],
            control_values=[v for c, v in controles],
        )

    def traiter_reponses(self, bloc: ShotBlock, reponses: list[int]) -> dict:
        """
        Traite les 7 réponses d'un bloc Ham(3) par syndrome ajusté.

        Algorithme :
          1. Construire expected = (ctrl₁, ctrl₂, r₃, ctrl₃, r₅, r₆, r₇)
          2. Calculer diff = reponses ⊕ expected
             → diff[i] ≠ 0 uniquement aux contrôles où l'adversaire a menti
          3. Calculer le syndrome s = H × diff (H matrice de contrôle Ham(3))
          4. pos = valeur binaire de s (MSB-first, 1-based)
             pos = 0 → aucun mensonge détecté (pas de faux positif)
             pos ≠ 0 → mensonge détecté à la position pos dans le bloc
          5. Corriger : flipper le bit en position pos-1 dans reponses
          6. Extraire les 4 bits de données (positions 3, 5, 6, 7)

        Propriété fondamentale du syndrome ajusté :
          - Mensonge sur contrôle j → diff[j-1] = 1, s = colonne j de H → détection
          - Mensonge sur donnée j → diff[j-1] = 0 (reçu = reçu), s = 0 → invisible
          - Aucun mensonge → diff = 0, s = 0 → pas de faux positif (même avec bateaux)

        Retourne un dictionnaire avec :
          'lie_detecte'         : bool            — True si syndrome non nul
          'position_mensonge'   : int             — position 1-based (0 si aucun)
          'coordonnee_mensonge' : Coordinate|None — case concernée
          'reponses_corrigees'  : list[int]       — 7 bits après correction
          'valeurs_donnees'     : list[int]       — 4 bits de données extraits

        Précondition : len(reponses) == 7, reponses[i] ∈ {0, 1}.
        """
        assert len(reponses) == 7, (
            f"Un bloc Ham(3) attend 7 réponses, reçu {len(reponses)}"
        )
        for i in range(7):
            assert reponses[i] in (0, 1), f"Réponse {i} hors de F₂ : {reponses[i]}"

        # 1. Construire le vecteur attendu (contrôles connus + données reçues)
        expected = bloc.construire_expected(reponses)

        # 2. Calculer diff = reponses ⊕ expected
        diff = [add_f2(reponses[i], expected[i]) for i in range(7)]

        # 3. Calculer le syndrome s = H × diff
        matrice_h = construire_H(3)
        syndrome = multiplier_mat_vecteur(matrice_h, diff)

        # 4. Interpréter le syndrome (MSB-first → position 1-based)
        m = 3
        position = 0
        for r in range(m):
            position += syndrome[r] * (2 ** (m - 1 - r))

        mensonge_detecte = position != 0

        # 5. Corriger le bit en position pos-1 si mensonge détecté
        reponses_corrigees = list(reponses)
        coordonnee_mensonge = None
        if mensonge_detecte:
            self._compteur_mensonges += 1
            reponses_corrigees[position - 1] = add_f2(
                reponses_corrigees[position - 1], 1
            )
            tirs = bloc.tirs_ordonnes()
            coordonnee_mensonge = tirs[position - 1]

        # 6. Extraire les 4 bits de données (positions Ham 3, 5, 6, 7)
        valeurs_donnees = extraire_donnees(3, reponses_corrigees)

        resultat = {
            "lie_detecte": mensonge_detecte,
            "position_mensonge": position,
            "coordonnee_mensonge": coordonnee_mensonge,
            "reponses_corrigees": reponses_corrigees,
            "valeurs_donnees": valeurs_donnees,
        }
        self._historique.append(resultat)
        return resultat

    def get_confirme(self, coord: Coordinate) -> int | None:
        """Retourne la valeur confirmée d'une case, ou None si inconnue."""
        return self._confirmees.get(coord)

    @property
    def nombre_mensonges(self) -> int:
        """Nombre total de mensonges détectés depuis la création de la stratégie."""
        return self._compteur_mensonges

    @property
    def historique_blocs(self) -> list[dict]:
        """Liste des résultats de tous les blocs traités (dans l'ordre d'appel)."""
        return self._historique

    def __str__(self) -> str:
        return (
            f"HammingStrategy("
            f"confirmees={len(self._confirmees)}, "
            f"mensonges_detectes={self._compteur_mensonges})"
        )
