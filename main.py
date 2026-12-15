from pacman_js import run_game

# run_game will be used when the play clicks on a node to play the game.
if __name__ == '__main__':
    moves, optimal_cost = run_game()
    print(f'Moves: {moves}, optimal: {optimal_cost}')
