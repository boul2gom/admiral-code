"""
Simulation de parties DetectorPlayer vs LyingPlayer.

Deux niveaux d'analyse :
  IDEAL      — ≤ 1 mensonge par fenêtre de 7 tirs → correction garantie
  INTELLIGENT — mensonges stratégiques sans contrainte → collision possible
"""

from dataclasses import dataclass

from ..player.lying_player import LyingPlayer, LyingMode
from ..player.detector_player import DetectorPlayer
from ..engine.game import GameEngine


@dataclass
class SimulationResult:
    """
    Résultats agrégés d'une simulation de N parties.

    Distinction importante pour les détections :
      - lies_detected : mensonges détectés dans le MÊME bloc (contrôle menteur)
      - detections_chaine : détections par chaîne de confiance (mensonge différé
        sur une donnée du bloc N, détecté au bloc N+1 quand cette donnée
        devient contrôle). Ce n'est PAS un faux positif — le syndrome ajusté
        ne peut mathématiquement pas produire de faux positif.
    """

    n_games: int
    lie_probability: float
    blocks_total: int
    blocs_avec_mensonges: int
    lies_injected: int
    lies_detected: int
    lies_corrected: int
    detections_chaine: int
    arq_retries: int
    arq_corrections: int
    turns_total: int
    games_won: int

    @property
    def taux_detection(self) -> float:
        """Taux de détection total (immédiate + chaîne de confiance)."""
        total_detections = self.lies_detected + self.detections_chaine
        if self.lies_injected == 0:
            return 1.0
        return min(total_detections / self.lies_injected, 1.0)

    @property
    def taux_detection_immediate(self) -> float:
        """Taux de détection immédiate : blocs avec mensonges détectés / blocs avec mensonges."""
        if self.blocs_avec_mensonges == 0:
            return 1.0
        return self.lies_detected / self.blocs_avec_mensonges

    @property
    def taux_correction(self) -> float:
        if self.lies_injected == 0:
            return 1.0
        return self.lies_corrected / self.lies_injected

    @property
    def tours_moyens(self) -> float:
        if self.n_games == 0:
            return 0.0
        return self.turns_total / self.n_games

    def __str__(self) -> str:
        return (
            f"SimulationResult("
            f"games={self.n_games}, "
            f"lie_prob={self.lie_probability:.1%}, "
            f"blocks={self.blocks_total}, "
            f"blocs_mentis={self.blocs_avec_mensonges}, "
            f"injectés={self.lies_injected}, "
            f"détectés={self.taux_detection:.1%}, "
            f"corrigés={self.taux_correction:.1%}, "
            f"chaîne={self.detections_chaine}, "
            f"ARQ={self.arq_retries}, "
            f"tours_moy={self.tours_moyens:.0f}, "
            f"victoires={self.games_won}/{self.n_games})"
        )


def simuler_detection(
    n_games: int = 100,
    lie_probability: float = 0.1,
    mode: LyingMode = LyingMode.INTELLIGENT,
    max_turns: int = 200,
) -> SimulationResult:
    """
    Lance n_games VRAIES parties : DetectorPlayer (attaquant) vs LyingPlayer (défenseur).

    Chaque partie est un vrai jeu de bataille navale avec bateaux placés.
    Le défenseur ment selon le mode choisi, l'attaquant utilise Ham(3) + ARQ.
    La partie se termine quand tous les bateaux du défenseur sont coulés
    ou quand max_turns tours sont atteints.
    """
    stats = SimulationResult(
        n_games=n_games,
        lie_probability=lie_probability,
        blocks_total=0,
        blocs_avec_mensonges=0,
        lies_injected=0,
        lies_detected=0,
        lies_corrected=0,
        detections_chaine=0,
        arq_retries=0,
        arq_corrections=0,
        turns_total=0,
        games_won=0,
    )

    max_lies = int(lie_probability * max_turns)

    for _ in range(n_games):
        attacker = DetectorPlayer("Detector")
        defender = LyingPlayer(
            "Liar",
            max_lies=max_lies,
            total_tours=max_turns,
            mode=mode,
        )

        engine = GameEngine(attacker, defender, attacker_only=True)

        engine.setup_game()

        while not engine.game_over and engine.turn_count < max_turns:
            engine.play_turn()

        stats.turns_total += engine.turn_count
        if engine.winner == attacker:
            stats.games_won += 1

        # Collecter les stats ARQ
        stats.arq_retries += attacker.arq_retries
        stats.arq_corrections += attacker.arq_corrections

        # Collecter les statistiques post-mortem de chaque bloc
        for block_result in attacker.journal_detection:
            stats.blocks_total += 1
            bloc = block_result["bloc"]
            reponses_recues = block_result["reponses_recues"]
            reponses_corrigees = block_result["reponses_corrigees"]
            lie_detecte = block_result["lie_detecte"]

            # Calculer les VRAIES réponses en interrogeant le plateau adverse
            tirs = bloc.tirs_ordonnes()
            true_responses = []
            for coord in tirs:
                is_hit = False
                for ship in defender.board.ships:
                    if coord in ship.coordinates:
                        is_hit = True
                        break
                true_responses.append(1 if is_hit else 0)

            # Dénombrer les mensonges DANS ce bloc
            nb_mensonges = sum(
                1 for i in range(7) if reponses_recues[i] != true_responses[i]
            )
            stats.lies_injected += nb_mensonges

            # Mettre à jour les statistiques
            if nb_mensonges > 0:
                stats.blocs_avec_mensonges += 1
                if lie_detecte:
                    # Le syndrome détecte UN événement par bloc (pas nb_mensonges)
                    stats.lies_detected += 1
                    if reponses_corrigees == true_responses:
                        stats.lies_corrected += nb_mensonges
            else:
                if lie_detecte:
                    # Détection par chaîne de confiance : un mensonge différé
                    # d'un bloc précédent est révélé par l'incohérence du contrôle.
                    # Ce n'est PAS un faux positif (impossible mathématiquement).
                    stats.detections_chaine += 1

    return stats


def analyser_deux_niveaux(n_games: int = 500) -> dict:
    """
    Analyse à deux niveaux :
      Niveau 1 : IDEAL (≤ 1 mensonge/fenêtre → correction garantie)
      Niveau 2 : INTELLIGENT (mensonges stratégiques → correction non garantie)
    """
    res_ideal = simuler_detection(
        n_games=n_games, lie_probability=0.1, mode=LyingMode.IDEAL
    )
    res_intelligent = simuler_detection(
        n_games=n_games, lie_probability=0.1, mode=LyingMode.INTELLIGENT
    )

    return {
        "IDEAL": res_ideal,
        "INTELLIGENT": res_intelligent,
    }


if __name__ == "__main__":
    print("Démarrage de la simulation (50 parties par défaut)...")
    resultats = analyser_deux_niveaux(n_games=50)
    print("\n--- NIVEAU 1 : Adversaire IDEAL (≤ 1 mensonge/fenêtre) ---")
    print("Théorie : Taux de correction attendu = 100%")
    print(f"Pratique : {resultats['IDEAL']}")

    print("\n--- NIVEAU 2 : Adversaire INTELLIGENT (Probabilité 10%) ---")
    print("Théorie : Taux de correction attendu < 100% (collision probable)")
    print(f"Pratique : {resultats['INTELLIGENT']}")
