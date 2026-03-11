import time
from rich.console import Console
from ..player.ai_player import RandomPlayer
from ..engine.game import GameEngine
from ..interface.terminal import Terminal

def run_simulation() -> None:
    """
    Simule une partie de Bataille Navale entre deux joueurs aléatoires.
    """
    print("\nStarting Battleship Simulation...")
    console = Console()
    
    player = RandomPlayer("First Admiral")
    opponent = RandomPlayer("Second Admiral")
    
    game = GameEngine(player, opponent)
    game.setup_game()
    
    terminal = Terminal(game, console)
    
    # Initial display
    terminal.afficher_interface_principale()
    time.sleep(1)
    
    while not game.game_over:
        game.play_turn()
        terminal.afficher_interface_principale()
        time.sleep(0.1) # Petit délai pour voir l'animation
            
    print("\nSimulation Finished.")
    print(f"The winner is: {game.winner.name}")
