'''
Game in which user chooses cheapest path, but environment is allowed to act as adversary occasionally
Graph consists of data/final_sust_dataset.csv building locations

Use Expectimax - Chance is if Adversary gets to attack

Playthrough:
    1. Player chooses first node (where to start)
    2. See if Adversary gets to attack
    3. Player chooses neighbor node
    4. See if Adversary gets to attack
    5+. Repeat...
    Finish: Player visits all nodes (finishs with final score)

Type:
    - Zero Sum
    - Adversarial Algo
    - Stochastic Environment
    - Fully Viewable Environment
'''

import random
import copy
import pandas as pd
from collections import namedtuple
from algorithms.games import (
    Game,
    StochasticGame, 
    expect_minmax, 
    query_player,
    expect_min_max_player
)

'''
Lowkey think we could work on this w/ a gamma or something? - TBD
    - Like less likely near the end
    - More likely to attack if haven't attacked yet?
'''
ATTACK_PROBABILITY = 0.3
DEPTH_LIMIT = 3
df = pd.read_csv("data/final_sust_dataset.csv")
building_list = df["Short Name"].tolist()
start_loc = "Library" # Default starting at library

df2 = pd.read_csv("data/ust_building_edges.csv")
start_edges = {}
#Make adjacency List (should probably move this into ust_campus_map_plot.py)
for _, row in df2.iterrows():
    source = row["Source"]
    target = row["Target"]
    cost = row["Distance"]

    if source not in start_edges:
        start_edges[source] = {}

    if target not in start_edges:
        start_edges[target] = {}

    start_edges[source][target] = cost
    start_edges[target][source] = cost   #undirected


GameState = namedtuple("GameState",
    [
        "to_move",
        "current_loc",
        "unvisited",
        "score",
        "edges"
    ]
)


class RouteGame(StochasticGame):

    def __init__(self):
        self.disable_attacks = False
        self.initial = GameState(
            to_move="PLAYER",
            current_loc=start_loc,
            unvisited=set(building_list) - {start_loc},
            score=0,
            edges=start_edges
        )

    #NOTE: Right now, only removing cheapest neighbor edge, not doing any algorithms
    def attack(self, state):
        # Remove best next move using minmax? algo
        neighbors = [n for n in state.edges[state.current_loc] if n in state.unvisited]
        if len(neighbors)<=1:
            return state.edges

        self.disable_attacks = True
        best_neighbor = expect_minmax(state, self)
        self.disable_attacks = False

        new_edges = copy.deepcopy(state.edges)

        del new_edges[state.current_loc][best_neighbor]
        del new_edges[best_neighbor][state.current_loc]

        return new_edges


    '''
    Actions:
    - Unvisited neighbor nodes
    '''
    def actions(self, state):
        """Return a list of the allowable moves at this point."""
        actions = []

        # Use state's edges & unvisited buildings?
        for neighbor in state.edges[state.current_loc]:
            if neighbor in state.unvisited:
                actions.append(neighbor)
        
        return actions 

    '''
    Result:
    - update current location
    - Add travel cost
    - remove old location from remaining list
    '''
    def result(self, state, action):
        """Return the state that results from making a move from a state."""
        if action not in state.edges[state.current_loc]:
            raise ValueError(f"Invalid move: {action} is not connected to {state.current_loc}")

        travel_cost = state.edges[state.current_loc][action]
        new_unvisited = state.unvisited.copy()
        new_unvisited.remove(action)

        return GameState(
            to_move="CHANCE",
            current_loc=action,
            unvisited=new_unvisited,
            score=state.score + travel_cost,
            edges=state.edges
        )


    '''
    Goal Test:
    - Is remaining locations empty?
    - Is user trapped (ends game)
    '''
    def terminal_test(self, state):
        """Return True if this is a final state for the game."""
        return (not state.unvisited or not self.actions(state))

    '''
    Ply:
    - Player moves first
    - After every player move, try random attack, go back to player
    - No chance attack at last node
    '''
    def to_move(self, state):
        """Return the player whose move it is in this state."""
        return state.to_move

    '''
    Score:
    - For now, sum of all travel costs
    '''
    def utility(self, state, player):
        """Return the value of this final state to player."""

        #Dissaude expectimax from user getting trapped
        if state.unvisited:
            return -100000

        return -state.score

    '''
    Chance:
    '''
    def chances(self, state):
        """Return possible random events for this state."""
        if self.terminal_test(state):
            return []
        if self.disable_attacks:
            return ["NO_ATTACK"]
        
        return ["ATTACK", "NO_ATTACK"]

    def probability(self, chance):
        """Return the probability of a random event."""
        if chance == "ATTACK":
            return ATTACK_PROBABILITY
        if chance == "NO_ATTACK":
            return 1 - ATTACK_PROBABILITY
    
    def outcome(self, state, chance):
        """Apply one random event and return the resulting state."""
        new_edges = state.edges
        if chance == "ATTACK" and not self.disable_attacks:
            new_edges = self.attack(state)

        return GameState(
            to_move="PLAYER",
            current_loc=state.current_loc,
            score=state.score,
            unvisited=state.unvisited,
            edges = new_edges
        )


def main():
    game = RouteGame()
    state = game.initial

    while not game.terminal_test(state):

        print("\n------------------")
        print("Current Location:", state.current_loc)
        print("Current Score:", state.score)
        print("Unvisited:", state.unvisited)

        moves = game.actions(state)
        print("Available Moves:", moves)

        move = input("Choose next building: ")

        if move not in moves:
            print("Invalid move.")
            continue

        state = game.result(state, move)

        chance = random.choices(
            ["ATTACK", "NO_ATTACK"],
            weights=[ATTACK_PROBABILITY, 1 - ATTACK_PROBABILITY]
        )[0]

        print("Chance Result:", chance)

        state = game.outcome(state, chance)

    print("\nGAME OVER")

    if state.unvisited:
        print("Player got trapped!")
        print("Final Score: 0")
    else:
        print("All buildings visited!")
        print("Final Score:", state.score)


if __name__ == "__main__":
    main()