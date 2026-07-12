"""
Moteur de jeu de bataille navale avec support des mensonges.

Gère les tours alternés entre deux joueurs. À chaque tour :
  1. L'attaquant choisit une coordonnée (get_shot_coordinate)
  2. Le plateau du défenseur reçoit le tir (receive_shot → vrai résultat)
  3. Le défenseur peut mentir sur sa réponse (repondre_au_tir)
  4. L'attaquant reçoit la réponse (potentiellement mensongère)
  5. Vérification de fin de partie (tous les navires du défenseur coulés)

Le moteur enregistre un historique complet des tirs pour la visualisation.
"""

from dataclasses import dataclass
from enum import Enum, auto

from ..player.player import Player
from ..model.coordinate import Coordinate


class ShotResult(Enum):
    """Résultat d'un tir, utilisé pour l'historique et l'affichage."""

    MISS = auto()
    HIT = auto()
    SUNK = auto()


@dataclass
class TurnRecord:
    """
    Enregistrement d'un tour de jeu dans l'historique.

    Attributs :
      turn_number    : numéro du tour (1-indexé)
      attacker_name  : nom du joueur qui a tiré
      coordinate     : case ciblée
      result         : résultat réel du tir (MISS, HIT, SUNK)
      sunk_ship_type : nom du type de navire coulé, ou None
    """

    turn_number: int
    attacker_name: str
    coordinate: Coordinate
    result: ShotResult
    sunk_ship_type: str | None = None


class GameEngine:
    """
    Contrôle l'exécution d'une partie de bataille navale.

    Gère deux joueurs en tours alternés. Le moteur est agnostique quant
    au type des joueurs (humain, IA, détecteur Hamming, menteur) — il
    ne fait qu'orchestrer les appels via l'interface abstraite Player.

    Attributs publics :
      player         : Player          — premier joueur (attaque en premier)
      opponent       : Player          — second joueur
      current_player : Player          — joueur dont c'est le tour
      game_over      : bool            — True si la partie est terminée
      winner         : Player | None   — vainqueur, ou None si en cours
      history        : list[TurnRecord] — historique complet des tirs
      turn_count     : int             — nombre de tours joués
    """

    def __init__(
        self, player: Player, opponent: Player, attacker_only: bool = False
    ) -> None:
        """
        Initialise le moteur de jeu avec deux joueurs.

        Le premier joueur (player) attaque en premier. Les plateaux
        sont ceux portés par chaque joueur (player.board, opponent.board).

        Si attacker_only=True, seul le premier joueur attaque. Le second
        joueur ne fait que défendre (recevoir les tirs et répondre).
        Utile pour la simulation de détection Hamming.
        """
        self.player = player
        self.opponent = opponent
        self.current_player = player
        self.attacker_only = attacker_only

        self.game_over = False
        self.winner: Player | None = None
        self.history: list[TurnRecord] = []
        self.turn_count = 0

    def setup_game(self) -> None:
        """
        Prépare la partie en demandant aux deux joueurs de placer leurs navires.

        Chaque joueur appelle sa méthode place_ships() qui est polymorphe :
        placement aléatoire (SmartPlayer), interactif (HumanPlayer), etc.
        """
        self.player.place_ships()
        self.opponent.place_ships()

    def play_turn(self) -> None:
        """
        Exécute un tour complet pour le joueur courant.

        Flux d'un tour :
          1. L'attaquant choisit sa cible via get_shot_coordinate()
          2. Le plateau du défenseur reçoit le tir → résultat réel (is_hit, sunk)
          3. Le défenseur répond via repondre_au_tir() → réponse potentiellement mensongère
          4. L'attaquant traite la réponse via receive_shot_result()
          5. L'historique enregistre le résultat réel
          6. Si tous les navires du défenseur sont coulés → fin de partie
        """
        if self.game_over:
            return

        self.turn_count += 1
        attacker = self.current_player
        defender = self.other_player(attacker)

        shot_coord = attacker.get_shot_coordinate()
        is_hit, sunk_ship = defender.board.receive_shot(shot_coord)
        reported_hit = defender.repondre_au_tir(shot_coord, is_hit)

        # Défense en profondeur : ne signaler un naufrage que si le tir est rapporté touché
        sunk_reported = sunk_ship is not None and reported_hit
        attacker.receive_shot_result(shot_coord, reported_hit, sunk_reported)

        result = ShotResult.MISS
        if is_hit:
            result = ShotResult.HIT

        sunk_ship_name = None
        if sunk_ship:
            result = ShotResult.SUNK
            sunk_ship_name = sunk_ship.type.name

        record = TurnRecord(
            turn_number=self.turn_count,
            attacker_name=attacker.name,
            coordinate=shot_coord,
            result=result,
            sunk_ship_type=sunk_ship_name,
        )
        self.history.append(record)

        if defender.board.is_all_sunk():
            self.game_over = True
            self.winner = attacker
        elif not self.attacker_only:
            self.switch_turn()

    def switch_turn(self) -> None:
        """Passe le tour au joueur suivant."""
        self.current_player = self.other_player(self.current_player)

    def other_player(self, player: Player) -> Player:
        """Retourne l'adversaire du joueur donné."""
        return self.player if player == self.opponent else self.opponent

    def run_game(self) -> Player | None:
        """
        Exécute la boucle de jeu complète jusqu'à la fin de partie.

        Appelle setup_game() puis joue les tours en alternance jusqu'à
        ce qu'un joueur ait tous ses navires coulés.

        Retourne le vainqueur.
        """
        self.setup_game()

        while not self.game_over:
            self.play_turn()

        return self.winner
