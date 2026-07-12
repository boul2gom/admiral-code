"""
Joueur attaquant utilisant Ham(3) + ciblage intelligent + ARQ.

Stratégie en trois couches :

  1. Ciblage intelligent (TargetingSystem) :
     Carte de probabilité + hunt/target pour choisir les meilleures cases.

  2. Vérification Hamming :
     Tir par blocs de 7 cases (3 contrôles + 4 données). Le syndrome ajusté
     détecte et corrige les mensonges sur les contrôles.

  3. Protocole ARQ (Automatic Repeat Request) :
     Quand un mensonge est détecté, les cases du bloc suspect sont ajoutées
     à une file de re-vérification. La re-vérification permet de corriger
     les valeurs potentiellement faussées par la chaîne de confiance.
"""

from .player import Player
from .targeting import TargetingSystem, placer_bateaux_intelligemment
from ..model.coordinate import Coordinate
from ..coding.strategy import HammingStrategy, ShotBlock


class DetectorPlayer(Player):
    """
    Joueur attaquant utilisant Ham(3) + hunt/target + ARQ.

    Priorité des tirs :
      1. File ARQ (re-vérification de cases suspectes)
      2. Bloc Hamming en cours (compléter les 7 réponses)
      3. Nouveau bloc Hamming (si assez de contrôles et de candidats)
      4. Ciblage intelligent (hunt/target)
    """

    def __init__(self, name: str, hamming_m: int = 3) -> None:
        assert hamming_m >= 2, f"hamming_m doit être ≥ 2, reçu {hamming_m}"

        super().__init__(name)

        self._m = hamming_m
        self._strategy = HammingStrategy(taille_plateau=self.board.size)
        self._targeting = TargetingSystem(board_size=self.board.size)

        # Bloc Hamming en cours
        self._bloc_en_cours: ShotBlock | None = None
        self._bloc_reponses: list[int] = []

        # Carte de confiance : Coordinate → 1.0 (confirmée) ou 0.5 (tentative)
        self._confiance: dict[Coordinate, float] = {}

        # Journal de toutes les analyses de blocs
        self._journal_detection: list[dict] = []

        # Cases déjà ciblées
        self._cases_tirees: set[Coordinate] = set()

        # File ARQ : cases à re-vérifier après détection de mensonge
        self._arq_queue: list[Coordinate] = []
        self._arq_retries: int = 0
        self._arq_corrections: int = 0

    def place_ships(self) -> None:
        """Place les navires via la stratégie partagée (zone intérieure prioritaire)."""
        placer_bateaux_intelligemment(self.board)

    def get_shot_coordinate(self) -> Coordinate:
        """
        Choisit la prochaine case à tirer selon la priorité :
          1. File ARQ (re-vérification)
          2. Bloc Hamming en cours
          3. Nouveau bloc Hamming
          4. Ciblage intelligent (hunt/target)
        """
        # Priorité 1 : ARQ — re-vérification de cases suspectes
        while self._arq_queue:
            coord = self._arq_queue.pop(0)
            # Ne pas re-tirer si déjà dans le bloc en cours
            if coord not in self._cases_tirees or self._confiance.get(coord, 0) < 1.0:
                self._cases_tirees.add(coord)
                self._arq_retries += 1
                return coord

        # Priorité 2 : Bloc Hamming en cours
        if self._bloc_en_cours is not None:
            cases_ordonnees = self._bloc_en_cours.tirs_ordonnes()
            coord = cases_ordonnees[len(self._bloc_reponses)]
            self._cases_tirees.add(coord)
            return coord

        # Priorité 3 : Tenter un nouveau bloc Hamming
        candidats = self._candidats_donnees()
        bloc = self._strategy.construire_bloc(candidats)

        if bloc is not None:
            self._bloc_en_cours = bloc
            self._bloc_reponses = []
            coord = bloc.tirs_ordonnes()[0]
            self._cases_tirees.add(coord)
            return coord

        # Priorité 4 : Ciblage intelligent (hunt/target)
        coord = self._targeting.prochain_tir(exclus=self._cases_tirees)
        self._cases_tirees.add(coord)
        return coord

    def receive_shot_result(
        self, coordinate: Coordinate, is_hit: bool, sunk_ship: bool
    ) -> None:
        """
        Traite la réponse (potentiellement mensongère) de l'adversaire.

        Hors bloc : exploration libre → confirme directement + met à jour targeting.
        Dans un bloc : accumule la réponse ; à 7 réponses, analyse le syndrome.

        Si mensonge détecté → déclenche ARQ sur les données du bloc.
        """
        valeur = 1 if is_hit else 0
        self._cases_tirees.add(coordinate)

        # Mettre à jour le système de ciblage avec le résultat (même potentiellement faux)
        self._targeting.enregistrer_tir(coordinate, is_hit, sunk_ship)

        if self._bloc_en_cours is None:
            # Exploration libre ou ARQ : on confirme la réponse
            ancienne_valeur = self._strategy.get_confirme(coordinate)

            # Si c'est une re-vérification ARQ
            if ancienne_valeur is not None and ancienne_valeur != valeur:
                # La nouvelle réponse diffère → corriger
                self._arq_corrections += 1

            self._strategy.ajouter_confirme(coordinate, valeur)
            self._confiance[coordinate] = 1.0
            return

        # Bloc en cours : accumuler la réponse
        self._bloc_reponses.append(valeur)

        if len(self._bloc_reponses) == 7:
            self._finaliser_bloc()

    def _finaliser_bloc(self) -> None:
        """Analyse le syndrome du bloc complet et met à jour l'état."""
        analyse = self._strategy.traiter_reponses(
            self._bloc_en_cours, self._bloc_reponses
        )
        analyse["bloc"] = self._bloc_en_cours
        analyse["reponses_recues"] = list(self._bloc_reponses)
        self._journal_detection.append(analyse)

        # Mettre à jour la confiance, les confirmées et le targeting avec les valeurs corrigées
        cases_donnees = self._bloc_en_cours.data_shots
        for i in range(len(cases_donnees)):
            case = cases_donnees[i]
            valeur_corrigee = analyse["valeurs_donnees"][i]
            self._strategy.ajouter_confirme(case, valeur_corrigee)
            self._targeting.corriger_tir(case, valeur_corrigee == 1)
            self._confiance[case] = 1.0

        # Chaîne de confiance : ces données deviennent contrôles du prochain bloc
        self._strategy.enregistrer_donnees_bloc(
            cases_donnees, analyse["valeurs_donnees"]
        )

        # ARQ : si mensonge détecté, re-vérifier la case suspecte + les données
        if analyse["lie_detecte"]:
            # Re-vérifier la coordonnée identifiée par le syndrome
            # (peut être un contrôle en cas de chaîne de confiance)
            coord_mensonge = analyse["coordonnee_mensonge"]
            if coord_mensonge is not None:
                # Corriger le targeting pour le contrôle menti
                valeur_ctrl = self._strategy.get_confirme(coord_mensonge)
                if valeur_ctrl is not None:
                    self._targeting.corriger_tir(coord_mensonge, valeur_ctrl == 1)
                self._confiance[coord_mensonge] = 0.5
                if coord_mensonge not in self._arq_queue:
                    self._arq_queue.append(coord_mensonge)

            # Re-vérifier les données du bloc
            for case in cases_donnees:
                self._confiance[case] = 0.5
                if case not in self._arq_queue:
                    self._arq_queue.append(case)

        # Réinitialiser le bloc
        self._bloc_en_cours = None
        self._bloc_reponses = []

    def _candidats_donnees(self) -> list[Coordinate]:
        """
        Retourne les meilleures cases candidates pour les données d'un bloc Hamming.

        Utilise le système de ciblage pour prioriser les cases à haute probabilité.
        """
        inconnues = set()
        for r in range(self.board.size):
            for c in range(self.board.size):
                coord = Coordinate(r, c)
                if coord not in self._cases_tirees:
                    inconnues.add(coord)

        if not inconnues:
            return []

        # Demander les meilleurs candidats au système de ciblage
        candidats = self._targeting.candidats_prioritaires(
            n=max(4, len(inconnues)), exclus=self._cases_tirees
        )

        # Filtrer les candidats qui sont réellement inconnus
        return [c for c in candidats if c in inconnues]

    # --- Propriétés publiques ---

    @property
    def journal_detection(self) -> list[dict]:
        """Journal de toutes les analyses de blocs Hamming."""
        return self._journal_detection

    @property
    def confiance(self) -> dict[Coordinate, float]:
        """Carte de confiance : Coordinate → niveau de confiance."""
        return self._confiance

    @property
    def mensonges_detectes(self) -> int:
        """Nombre total de mensonges détectés."""
        return self._strategy.nombre_mensonges

    @property
    def bloc_en_cours(self) -> ShotBlock | None:
        """Bloc Hamming en cours de collecte."""
        return self._bloc_en_cours

    @property
    def arq_retries(self) -> int:
        """Nombre de re-vérifications ARQ effectuées."""
        return self._arq_retries

    @property
    def arq_corrections(self) -> int:
        """Nombre de valeurs corrigées par ARQ."""
        return self._arq_corrections

    @property
    def arq_queue_size(self) -> int:
        """Taille actuelle de la file ARQ."""
        return len(self._arq_queue)

    def __str__(self) -> str:
        return (
            f"DetectorPlayer("
            f"name={self.name}, "
            f"blocs={len(self._journal_detection)}, "
            f"mensonges={self.mensonges_detectes}, "
            f"arq={self._arq_retries})"
        )
