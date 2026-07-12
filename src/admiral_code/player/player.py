"""
Classe abstraite définissant l'interface commune à tous les joueurs.

Le polymorphisme des joueurs est au cœur de l'architecture : le moteur de
jeu (GameEngine) interagit avec n'importe quel joueur via cette interface,
qu'il soit humain, IA intelligente, détecteur Hamming, ou adversaire menteur.

Sous-classes implémentées :
  SmartPlayer    — IA hunt/target (placement + tir intelligents)
  LyingPlayer    — Adversaire menteur (hérite de SmartPlayer)
  DetectorPlayer — Attaquant avec Ham(3) + ARQ
  HumanPlayer    — Joueur humain interactif (Rich)
"""

from abc import ABC, abstractmethod
from ..model.board import Board
from ..model.coordinate import Coordinate


class Player(ABC):
    """
    Joueur abstrait de bataille navale.

    Chaque joueur possède son propre plateau (board) sur lequel ses navires
    sont placés, et un plateau de vue adversaire (opponent_board_view) pour
    suivre les tirs effectués.

    Méthodes à implémenter par les sous-classes :
      place_ships()        — placer les navires sur le plateau
      get_shot_coordinate() — choisir la prochaine case à tirer

    Méthodes optionnelles à surcharger :
      repondre_au_tir()    — répondre honnêtement ou mentir (défaut : honnête)
      receive_shot_result() — traiter le résultat d'un tir (défaut : rien)
    """

    def __init__(self, name: str) -> None:
        """
        Initialise un joueur avec un nom et deux plateaux vierges.

        Paramètre :
          name : identifiant du joueur (affiché dans l'interface et les logs)
        """
        self.name = name
        self.board = Board()
        self.opponent_board_view = Board()

    @abstractmethod
    def place_ships(self) -> None:
        """
        Place tous les navires sur le plateau du joueur.

        Doit placer les 5 navires standard (CARRIER, BATTLESHIP, CRUISER,
        SUBMARINE, DESTROYER) via self.board.place_ship().
        """
        pass

    @abstractmethod
    def get_shot_coordinate(self) -> Coordinate:
        """
        Détermine la prochaine coordonnée à cibler.

        Retourne une Coordinate valide dans les limites du plateau adverse.
        L'implémentation dépend de la stratégie du joueur (aléatoire,
        hunt/target, bloc Hamming, saisie humaine, etc.).
        """
        pass

    def repondre_au_tir(self, coordinate: Coordinate, true_result: bool) -> bool:
        """
        Répond à un tir adverse — possibilité de mentir.

        Par défaut, retourne le résultat réel (comportement honnête).
        LyingPlayer surcharge cette méthode pour inverser le résultat
        selon sa stratégie de mensonge.

        Paramètres :
          coordinate  : case ciblée par l'adversaire
          true_result : True si un navire est réellement touché, False sinon

        Retourne : le résultat rapporté (peut différer de true_result).
        """
        return true_result

    def receive_shot_result(
        self, coordinate: Coordinate, is_hit: bool, sunk_ship: bool
    ) -> None:
        """
        Traite le résultat d'un tir effectué par ce joueur.

        Appelé après chaque tir avec la réponse du défenseur (potentiellement
        mensongère). Permet au joueur de mettre à jour sa stratégie.

        Paramètres :
          coordinate : case qui a été tirée
          is_hit     : True si le défenseur a rapporté un touché
          sunk_ship  : True si un navire a été coulé
        """
        pass
