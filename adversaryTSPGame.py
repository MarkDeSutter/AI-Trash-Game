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
import pandas as pd
from games import (
    Game,
    StochasticGame, 
    expect_minimax, 
    query_player,
    expect_min_max_player
)

'''
Lowkey think we could work on this w/ a gamma or something? - TBD
    - Like less likely near the end
    - More likely to attack if haven't attacked yet?
'''
ATTACK_PROBABILITY = 0.3
df = pd.read_csv("data/final_sust_dataset.csv")
building_list = df["Short Name"].tolist()
edges_list = None #TODO


class Opponent():

    def attack(state, probability):
        if random.random() > probability:
            pass
        pass


class RouteGame(StochasticGame):

    def __init__(self):
        self.op = Opponent()
        self.edges = {}
        self.buildings = building_list
        self.initial = None
        pass

    '''
    State:
    - Next to play = 0/1
    - Current location = ""
    - Remaining locations = ["", ""]
    - remaining edges 
    - Track score?
    '''
    def state():
        pass

    '''
    Actions:
    - Unvisited neighbor nodes
    '''
    def actions(self, state):
        """Return a list of the allowable moves at this point."""
        raise NotImplementedError  

    '''
    Result:
    - update current location
    - Add travel cost
    - remove old location from remaining list
    '''
    def result(self, state, move):
        """Return the state that results from making a move from a state."""
        raise NotImplementedError


    '''
    Goal Test:
    - Is remaining locations empty?
    '''
    def terminal_test(self, state):
        """Return True if this is a final state for the game."""
        return not self.actions(state)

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
        raise NotImplementedError

    '''
    Chance:
    '''
    def chances(self, state):
        """Return possible random events for this state."""
        return ["ATTACK", "NO_ATTACK"]

    def probability(self, chance):
        """Return the probability of a random event."""
        if chance == "ATTACK":
            return ATTACK_PROBABILITY
        if chance == "NO_ATTACK":
            return 1 - ATTACK_PROBABILITY
    
    def outcome(self, state, chance):
        """Apply one random event and return the resulting state."""
        if chance == "NO_ATTACK":
            #op.attack()?
            return
        else:
            pass #TODO




def main():
    game = RouteGame()

    #TODO
