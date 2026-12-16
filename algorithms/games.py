"""Games or Adversarial Search (Chapter 5)"""

import copy
import itertools
import random
from collections import namedtuple

import numpy as np

GameState = namedtuple('GameState', 'to_move, utility, board, moves')
StochasticGameState = namedtuple('StochasticGameState', 'to_move, utility, board, moves, chance')

TRACE = False
TRACE_DEPTH = False


def set_trace(enabled=True, show_depth=False):
    """Enable or disable tracing for adversarial search algorithms.

    Args:
        enabled: Turn tracing on/off.
        show_depth: When True, also show recursive depth indentation.
    """
    global TRACE, TRACE_DEPTH
    TRACE = enabled
    TRACE_DEPTH = show_depth


def trace(*args, **kwargs):
    """Print only when TRACE is enabled."""
    if TRACE:
        print(*args, **kwargs)


def trace_line(depth, message):
    """Indented trace line for recursive algorithms."""
    if TRACE:
        indent = "  " * depth if TRACE_DEPTH else ""
        print(f"{indent}{message}")
        

def vector_add(a, b):
    """Component-wise addition of two vectors."""
    if not (a and b):
        return a or b
    if hasattr(a, '__iter__') and hasattr(b, '__iter__'):
        assert len(a) == len(b)
        return list(map(vector_add, a, b))
    else:
        try:
            return a + b
        except TypeError:
            raise Exception('Inputs must be in the same size!')


class MCT_Node:
    """Node in the Monte Carlo Tree Search tree."""

    def __init__(self, parent=None, state=None, U=0, N=0):
        self.__dict__.update(parent=parent, state=state, U=U, N=N)
        self.children = {}
        self.actions = None


def ucb(n, C=1.4):
    """Upper Confidence Bound used in MCTS selection."""
    return np.inf if n.N == 0 else n.U / n.N + C * np.sqrt(np.log(n.parent.N) / n.N)



GameState = namedtuple('GameState', 'to_move, utility, board, moves')
StochasticGameState = namedtuple('StochasticGameState', 'to_move, utility, board, moves, chance')


# ______________________________________________________________________________
# MinMax Search
def minmax_decision(state, game):
    """Given a state in a game, calculate the best move by searching
    forward all the way to the terminal states. [Figure 5.3]"""

    player = game.to_move(state)
    trace(f"\n=== MINIMAX SEARCH START ===")
    trace(f"Player to move: {player}")
    trace(f"Initial state: {state}")

    def max_value(state, depth=0):
        trace_line(depth, f"MAX node: {state}")
        if game.terminal_test(state):
            utility = game.utility(state, player)
            trace_line(depth, f"Terminal MAX node utility = {utility}")
            return utility

        v = -np.inf
        for a in game.actions(state):
            trace_line(depth, f"MAX considering action {a}")
            child_value = min_value(game.result(state, a), depth + 1)
            v = max(v, child_value)
            trace_line(depth, f"MAX updated value = {v}")
        return v

    def min_value(state, depth=0):
        trace_line(depth, f"MIN node: {state}")
        if game.terminal_test(state):
            utility = game.utility(state, player)
            trace_line(depth, f"Terminal MIN node utility = {utility}")
            return utility

        v = np.inf
        for a in game.actions(state):
            trace_line(depth, f"MIN considering action {a}")
            child_value = max_value(game.result(state, a), depth + 1)
            v = min(v, child_value)
            trace_line(depth, f"MIN updated value = {v}")
        return v

    best_action = max(game.actions(state), key=lambda a: min_value(game.result(state, a), 1))
    trace(f"Best action selected by minimax: {best_action}")
    trace(f"=== MINIMAX SEARCH END ===\n")
    return best_action




# ______________________________________________________________________________
# AlphaBeta Search

def alpha_beta_search(state, game):
    """Search game to determine best action; use alpha-beta pruning.
    As in [Figure 5.7], this version searches all the way to the leaves."""

    player = game.to_move(state)
    trace(f"\n=== ALPHA-BETA SEARCH START ===")
    trace(f"Player to move: {player}")
    trace(f"Initial state: {state}")

    def max_value(state, alpha, beta, depth=0):
        trace_line(depth, f"MAX node: {state}, alpha={alpha}, beta={beta}")
        if game.terminal_test(state):
            utility = game.utility(state, player)
            trace_line(depth, f"Terminal MAX utility = {utility}")
            return utility

        v = -np.inf
        for a in game.actions(state):
            trace_line(depth, f"MAX considering action {a}")
            v = max(v, min_value(game.result(state, a), alpha, beta, depth + 1))
            trace_line(depth, f"MAX updated value = {v}")
            if v >= beta:
                trace_line(depth, f"PRUNE at MAX: v={v} >= beta={beta}")
                return v
            alpha = max(alpha, v)
        return v

    def min_value(state, alpha, beta, depth=0):
        trace_line(depth, f"MIN node: {state}, alpha={alpha}, beta={beta}")
        if game.terminal_test(state):
            utility = game.utility(state, player)
            trace_line(depth, f"Terminal MIN utility = {utility}")
            return utility

        v = np.inf
        for a in game.actions(state):
            trace_line(depth, f"MIN considering action {a}")
            v = min(v, max_value(game.result(state, a), alpha, beta, depth + 1))
            trace_line(depth, f"MIN updated value = {v}")
            if v <= alpha:
                trace_line(depth, f"PRUNE at MIN: v={v} <= alpha={alpha}")
                return v
            beta = min(beta, v)
        return v

    best_score = -np.inf
    beta = np.inf
    best_action = None

    for a in game.actions(state):
        trace(f"Root considering action {a}")
        v = min_value(game.result(state, a), best_score, beta, 1)
        trace(f"Action {a} has value {v}")
        if v >= best_score:
            best_score = v
            best_action = a
            trace(f"New best action = {best_action}, best_score = {best_score}")

    trace(f"Best action selected by alpha-beta: {best_action}")
    trace(f"=== ALPHA-BETA SEARCH END ===\n")
    return best_action


# ______________________________________________________________________________
# AlphaBeta CutOff Search

def alpha_beta_cutoff_search(state, game, d=4, cutoff_test=None, eval_fn=None):
    """Search game to determine best action; use alpha-beta pruning.
    This version cuts off search and uses an evaluation function."""

    player = game.to_move(state)
    trace(f"\n=== ALPHA-BETA CUTOFF SEARCH START ===")
    trace(f"Depth limit: {d}")
    trace(f"Initial state: {state}")

    def max_value(state, alpha, beta, depth):
        trace_line(depth, f"MAX node: {state}, alpha={alpha}, beta={beta}, depth={depth}")
        if cutoff_test(state, depth):
            value = eval_fn(state)
            trace_line(depth, f"CUTOFF at MAX, eval = {value}")
            return value

        v = -np.inf
        for a in game.actions(state):
            trace_line(depth, f"MAX considering action {a}")
            v = max(v, min_value(game.result(state, a), alpha, beta, depth + 1))
            if v >= beta:
                trace_line(depth, f"PRUNE at MAX: v={v} >= beta={beta}")
                return v
            alpha = max(alpha, v)
        return v

    def min_value(state, alpha, beta, depth):
        trace_line(depth, f"MIN node: {state}, alpha={alpha}, beta={beta}, depth={depth}")
        if cutoff_test(state, depth):
            value = eval_fn(state)
            trace_line(depth, f"CUTOFF at MIN, eval = {value}")
            return value

        v = np.inf
        for a in game.actions(state):
            trace_line(depth, f"MIN considering action {a}")
            v = min(v, max_value(game.result(state, a), alpha, beta, depth + 1))
            if v <= alpha:
                trace_line(depth, f"PRUNE at MIN: v={v} <= alpha={alpha}")
                return v
            beta = min(beta, v)
        return v

    cutoff_test = (cutoff_test or (lambda state, depth: depth >= d or game.terminal_test(state)))
    eval_fn = eval_fn or (lambda state: game.utility(state, player))

    best_score = -np.inf
    beta = np.inf
    best_action = None

    for a in game.actions(state):
        trace(f"Root considering action {a}")
        v = min_value(game.result(state, a), best_score, beta, 1)
        trace(f"Action {a} has value {v}")
        if v >= best_score:
            best_score = v
            best_action = a

    trace(f"Best action selected by alpha-beta cutoff: {best_action}")
    trace(f"=== ALPHA-BETA CUTOFF SEARCH END ===\n")
    return best_action

# ______________________________________________________________________________
# expectimax
def expect_minmax(state, game):
    """
    [Figure 5.11]
    Return the best move for a player after chance outcomes are considered.
    """
    player = game.to_move(state)
    trace(f"\n=== EXPECTIMAX SEARCH START ===")
    trace(f"Player to move: {player}")
    trace(f"Initial state: {state}")

    def max_value(state, depth=0):
        trace_line(depth, f"MAX node: {state}")

        if game.terminal_test(state):
            utility = game.utility(state, player)
            trace_line(depth, f"Terminal MAX utility = {utility}")
            return utility

        actions = game.actions(state)
        if not actions:
            utility = game.utility(state, player)
            trace_line(depth, f"No actions at MAX, utility = {utility}")
            return utility

        v = -np.inf
        for a in actions:
            trace_line(depth, f"MAX considering action {a}")
            v = max(v, chance_node(state, a, depth + 1))
            trace_line(depth, f"MAX updated value = {v}")
        return v

    def min_value(state, depth=0):
        trace_line(depth, f"MIN node: {state}")

        if game.terminal_test(state):
            utility = game.utility(state, player)
            trace_line(depth, f"Terminal MIN utility = {utility}")
            return utility

        actions = game.actions(state)
        if not actions:
            utility = game.utility(state, player)
            trace_line(depth, f"No actions at MIN, utility = {utility}")
            return utility

        v = np.inf
        for a in actions:
            trace_line(depth, f"MIN considering action {a}")
            v = min(v, chance_node(state, a, depth + 1))
            trace_line(depth, f"MIN updated value = {v}")
        return v

    def chance_node(state, action, depth=0):
        trace_line(depth, f"CHANCE node after action {action}")
        res_state = game.result(state, action)

        if game.terminal_test(res_state):
            utility = game.utility(res_state, player)
            trace_line(depth, f"Terminal chance node utility = {utility}")
            return utility

        chances = game.chances(res_state)
        if not chances:
            utility = game.utility(res_state, player)
            trace_line(depth, f"No chance events, utility = {utility}")
            return utility

        total = 0
        for chance in chances:
            outcome_state = game.outcome(res_state, chance)

            if game.terminal_test(outcome_state):
                util = game.utility(outcome_state, player)
            elif outcome_state.to_move == player:
                util = max_value(outcome_state, depth + 1)
            else:
                util = min_value(outcome_state, depth + 1)

            prob = game.probability(chance)
            trace_line(depth, f"Chance {chance} with p={prob:.3f}, util={util}")
            total += util * prob

        expected = total
        trace_line(depth, f"Expected value = {expected}")
        return expected

    actions = game.actions(state)
    if not actions:
        trace("No legal actions at root.")
        trace("=== EXPECTIMAX SEARCH END ===\n")
        return None

    best_action = actions[0]
    best_value = chance_node(state, best_action, 1)
    trace(f"ROOT considering action {best_action} -> expected value {best_value}")

    for a in actions[1:]:
        value = chance_node(state, a, 1)
        trace(f"ROOT considering action {a} -> expected value {value}")
        if value >= best_value:
            best_value = value
            best_action = a

    trace(f"Best action selected by expectimax: {best_action}")
    trace("=== EXPECTIMAX SEARCH END ===\n")
    return best_action



# ______________________________________________________________________________
# Monte Carlo Tree Search

def monte_carlo_tree_search(state, game, N=1000):
    trace(f"\n=== MCTS START ===")
    trace(f"Iterations: {N}")
    trace(f"Initial state: {state}")

    def select(n):
        if n.children:
            chosen = max(n.children.keys(), key=ucb)
            trace(f"Selecting child with UCB: {chosen.state}")
            return select(chosen)
        else:
            return n

    def expand(n):
        if not n.children and not game.terminal_test(n.state):
            n.children = {MCT_Node(state=game.result(n.state, action), parent=n): action
                          for action in game.actions(n.state)}
            trace(f"Expanded node: {n.state}")
        return select(n)

    def simulate(game, state):
        player = game.to_move(state)
        while not game.terminal_test(state):
            action = random.choice(list(game.actions(state)))
            state = game.result(state, action)
        v = game.utility(state, player)
        return -v

    def backprop(n, utility):
        n.N += 1
        if utility > 0:
            n.U += utility
        if n.parent:
            backprop(n.parent, -utility)

    root = MCT_Node(state=state)

    for i in range(N):
        leaf = select(root)
        child = expand(leaf)
        result = simulate(game, child.state)
        backprop(child, result)
        if TRACE and (i + 1) % 100 == 0:
            trace(f"Completed {i + 1} iterations")

    max_state = max(root.children, key=lambda p: p.N)
    action = root.children.get(max_state)
    trace(f"Best action selected by MCTS: {action}")
    trace(f"=== MCTS END ===\n")
    return action


# ______________________________________________________________________________
# Players for Games

def query_player(game, state):
    """Make a move by querying standard input."""
    print("current state:")
    game.display(state)
    print("available moves: {}".format(game.actions(state)))
    print("")
    move = None
    if game.actions(state):
        move_string = input('Your move? ')
        try:
            move = eval(move_string)
        except NameError:
            move = move_string
    else:
        print('no legal moves: passing turn to next player')
    return move


def random_player(game, state):
    """A player that chooses a legal move at random."""
    return random.choice(game.actions(state)) if game.actions(state) else None


def alpha_beta_player(game, state):
    return alpha_beta_search(state, game)


def expect_min_max_player(game, state):
    return expect_minmax(state, game)


def mcts_player(game, state):
    return monte_carlo_tree_search(state, game)


# ______________________________________________________________________________
# Some Sample Games

class Game:
    """A game is similar to a problem, but it has a utility for each
    state and a terminal test instead of a path cost and a goal
    test. To create a game, subclass this class and implement actions,
    result, utility, and terminal_test. You may override display and
    successors or you can inherit their default methods. You will also
    need to set the .initial attribute to the initial state; this can
    be done in the constructor."""

    def actions(self, state):
        """Return a list of the allowable moves at this point."""
        raise NotImplementedError

    def result(self, state, move):
        """Return the state that results from making a move from a state."""
        raise NotImplementedError

    def utility(self, state, player):
        """Return the value of this final state to player."""
        raise NotImplementedError

    def terminal_test(self, state):
        """Return True if this is a final state for the game."""
        return not self.actions(state)

    def to_move(self, state):
        """Return the player whose move it is in this state."""
        return state.to_move

    def display(self, state):
        """Print or otherwise display the state."""
        print(state)

    def __repr__(self):
        return '<{}>'.format(self.__class__.__name__)

    def play_game(self, *players):
        """Play an n-person, move-alternating game."""
        state = self.initial
        while True:
            for player in players:
                move = player(self, state)
                state = self.result(state, move)
                if self.terminal_test(state):
                    self.display(state)
                    return self.utility(state, self.to_move(self.initial))


class StochasticGame(Game):
    """Game with random outcomes.

    By default, chance is resolved AFTER a player chooses an action:
        state -> result(state, action) -> outcome(pending, chance).
    This matches ``expect_minmax`` and the stochastic Nim assignment.

    Set ``chance_order = 'before'`` in subclasses where chance precedes
    the player's choice (e.g. Backgammon dice rolls).

    Subclasses implement ``chances``, ``outcome`` and ``probability``.
    The probabilities returned for the available chance events must sum to 1.
    """

    chance_order = 'after'

    def chances(self, state):
        """Return possible random events for this state."""
        raise NotImplementedError

    def outcome(self, state, chance):
        """Apply one random event and return the resulting state."""
        raise NotImplementedError

    def probability(self, chance):
        """Return the probability of a random event."""
        raise NotImplementedError

    def _sample_chance(self, state):
        """Draw one chance event using its probability, not uniformly."""
        events = list(self.chances(state))
        if not events:
            raise ValueError('No chance events available at the chance stage')
        weights = [self.probability(event) for event in events]
        if any(w < 0 for w in weights) or not 0.999999 <= sum(weights) <= 1.000001:
            raise ValueError('Chance probabilities must be nonnegative and sum to 1')
        return random.choices(events, weights=weights, k=1)[0]

    def play_game(self, *players):
        """Play a stochastic game, sampling chance at the configured stage.

        ``chance_order='after'``: action -> chance -> next turn (Nim).
        ``chance_order='before'``: chance -> action -> next turn (Backgammon).
        Returns the terminal utility for the player who moved initially.
        """
        if not players:
            raise ValueError('Provide at least one player function')
        if self.chance_order not in ('before', 'after'):
            raise ValueError("chance_order must be 'before' or 'after'")

        state = self.initial
        initial_player = self.to_move(state)
        while True:
            for player in players:
                if self.terminal_test(state):
                    self.display(state)
                    return self.utility(state, initial_player)

                if self.chance_order == 'before':
                    state = self.outcome(state, self._sample_chance(state))
                    if self.terminal_test(state):
                        self.display(state)
                        return self.utility(state, initial_player)

                move = player(self, state)
                if move not in self.actions(state):
                    raise ValueError(f'Player returned illegal move: {move!r}')
                state = self.result(state, move)

                if self.chance_order == 'after':
                    # For post-action games, result() may hold a pending move;
                    # outcome() resolves it and advances to the next turn.
                    state = self.outcome(state, self._sample_chance(state))

                if self.terminal_test(state):
                    self.display(state)
                    return self.utility(state, initial_player)



class TicTacToe(Game):
    """Play TicTacToe on an h x v board, with Max (first player) playing 'X'.
    A state has the player to move, a cached utility, a list of moves in
    the form of a list of (x, y) positions, and a board, in the form of
    a dict of {(x, y): Player} entries, where Player is 'X' or 'O'."""

    def __init__(self, h=3, v=3, k=3):
        self.h = h
        self.v = v
        self.k = k
        moves = [(x, y) for x in range(1, h + 1)
                 for y in range(1, v + 1)]
        self.initial = GameState(to_move='X', utility=0, board={}, moves=moves)

    def actions(self, state):
        """Legal moves are any square not yet taken."""
        return state.moves

    def result(self, state, move):
        if move not in state.moves:
            return state  # Illegal move has no effect
        board = state.board.copy()
        board[move] = state.to_move
        moves = list(state.moves)
        moves.remove(move)
        return GameState(to_move=('O' if state.to_move == 'X' else 'X'),
                         utility=self.compute_utility(board, move, state.to_move),
                         board=board, moves=moves)

    def utility(self, state, player):
        """Return the value to player; 1 for win, -1 for loss, 0 otherwise."""
        return state.utility if player == 'X' else -state.utility

    def terminal_test(self, state):
        """A state is terminal if it is won or there are no empty squares."""
        return state.utility != 0 or len(state.moves) == 0

    def display(self, state):
        board = state.board
        for x in range(1, self.h + 1):
            for y in range(1, self.v + 1):
                print(board.get((x, y), '.'), end=' ')
            print()

    def compute_utility(self, board, move, player):
        """If 'X' wins with this move, return 1; if 'O' wins return -1; else return 0."""
        if (self.k_in_row(board, move, player, (0, 1)) or
                self.k_in_row(board, move, player, (1, 0)) or
                self.k_in_row(board, move, player, (1, -1)) or
                self.k_in_row(board, move, player, (1, 1))):
            return +1 if player == 'X' else -1
        else:
            return 0

    def k_in_row(self, board, move, player, delta_x_y):
        """Return true if there is a line through move on board for player."""
        (delta_x, delta_y) = delta_x_y
        x, y = move
        n = 0  # n is number of moves in row
        while board.get((x, y)) == player:
            n += 1
            x, y = x + delta_x, y + delta_y
        x, y = move
        while board.get((x, y)) == player:
            n += 1
            x, y = x - delta_x, y - delta_y
        n -= 1  # Because we counted move itself twice
        return n >= self.k




class Backgammon(StochasticGame):
    chance_order = 'before'  # Dice are rolled before selecting a move.
    """A two player game where the goal of each player is to move all the
	checkers off the board. The moves for each state are determined by
	rolling a pair of dice."""

    def __init__(self):
        """Initial state of the game"""
        point = {'W': 0, 'B': 0}
        board = [point.copy() for index in range(24)]
        board[0]['B'] = board[23]['W'] = 2
        board[5]['W'] = board[18]['B'] = 5
        board[7]['W'] = board[16]['B'] = 3
        board[11]['B'] = board[12]['W'] = 5
        self.allow_bear_off = {'W': False, 'B': False}
        self.direction = {'W': -1, 'B': 1}
        self.initial = StochasticGameState(to_move='W',
                                           utility=0,
                                           board=board,
                                           moves=self.get_all_moves(board, 'W'), chance=None)

    def actions(self, state):
        """Return a list of legal moves for a state."""
        player = state.to_move
        moves = state.moves
        if len(moves) == 1 and len(moves[0]) == 1:
            return moves
        legal_moves = []
        for move in moves:
            board = copy.deepcopy(state.board)
            if self.is_legal_move(board, move, state.chance, player):
                legal_moves.append(move)
        return legal_moves

    def result(self, state, move):
        board = copy.deepcopy(state.board)
        player = state.to_move
        self.move_checker(board, move[0], state.chance[0], player)
        if len(move) == 2:
            self.move_checker(board, move[1], state.chance[1], player)
        to_move = ('W' if player == 'B' else 'B')
        return StochasticGameState(to_move=to_move,
                                   utility=self.compute_utility(board, move, player),
                                   board=board,
                                   moves=self.get_all_moves(board, to_move), chance=None)

    def utility(self, state, player):
        """Return the value to player; 1 for win, -1 for loss, 0 otherwise."""
        return state.utility if player == 'W' else -state.utility

    def terminal_test(self, state):
        """A state is terminal if one player wins."""
        return state.utility != 0

    def get_all_moves(self, board, player):
        """All possible moves for a player i.e. all possible ways of
        choosing two checkers of a player from the board for a move
        at a given state."""
        all_points = board
        taken_points = [index for index, point in enumerate(all_points)
                        if point[player] > 0]
        if self.checkers_at_home(board, player) == 1:
            return [(taken_points[0],)]
        moves = list(itertools.permutations(taken_points, 2))
        moves = moves + [(index, index) for index, point in enumerate(all_points)
                         if point[player] >= 2]
        return moves

    def display(self, state):
        """Display state of the game."""
        board = state.board
        player = state.to_move
        print("current state : ")
        for index, point in enumerate(board):
            print("point : ", index, "	W : ", point['W'], "    B : ", point['B'])
        print("to play : ", player)

    def compute_utility(self, board, move, player):
        """If 'W' wins with this move, return 1; if 'B' wins return -1; else return 0."""
        util = {'W': 1, 'B': -1}
        for idx in range(0, 24):
            if board[idx][player] > 0:
                return 0
        return util[player]

    def checkers_at_home(self, board, player):
        """Return the no. of checkers at home for a player."""
        sum_range = range(0, 7) if player == 'W' else range(17, 24)
        count = 0
        for idx in sum_range:
            count = count + board[idx][player]
        return count

    def is_legal_move(self, board, start, steps, player):
        """Move is a tuple which contains starting points of checkers to be
		moved during a player's turn. An on-board move is legal if both the destinations
		are open. A bear-off move is the one where a checker is moved off-board.
        It is legal only after a player has moved all his checkers to his home."""
        dest1, dest2 = vector_add(start, steps)
        dest_range = range(0, 24)
        move1_legal = move2_legal = False
        if dest1 in dest_range:
            if self.is_point_open(player, board[dest1]):
                self.move_checker(board, start[0], steps[0], player)
                move1_legal = True
        else:
            if self.allow_bear_off[player]:
                self.move_checker(board, start[0], steps[0], player)
                move1_legal = True
        if not move1_legal:
            return False
        if dest2 in dest_range:
            if self.is_point_open(player, board[dest2]):
                move2_legal = True
        else:
            if self.allow_bear_off[player]:
                move2_legal = True
        return move1_legal and move2_legal

    def move_checker(self, board, start, steps, player):
        """Move a checker from starting point by a given number of steps"""
        dest = start + steps
        dest_range = range(0, 24)
        board[start][player] -= 1
        if dest in dest_range:
            board[dest][player] += 1
            if self.checkers_at_home(board, player) == 15:
                self.allow_bear_off[player] = True

    def is_point_open(self, player, point):
        """A point is open for a player if the no. of opponent's
        checkers already present on it is 0 or 1. A player can
        move a checker to a point only if it is open."""
        opponent = 'B' if player == 'W' else 'W'
        return point[opponent] <= 1

    def chances(self, state):
        """Return a list of all possible dice rolls at a state."""
        dice_rolls = list(itertools.combinations_with_replacement([1, 2, 3, 4, 5, 6], 2))
        return dice_rolls

    def outcome(self, state, chance):
        """Return the state which is the outcome of a dice roll."""
        dice = tuple(map((self.direction[state.to_move]).__mul__, chance))
        return StochasticGameState(to_move=state.to_move,
                                   utility=state.utility,
                                   board=state.board,
                                   moves=state.moves, chance=dice)

    def probability(self, chance):
        """Return the probability of occurrence of a dice roll."""
        return 1 / 36 if chance[0] == chance[1] else 1 / 18


class Fig52Game(Game):
    """The game represented in [Figure 5.2]. Serves as a simple test case."""

    succs = dict(A=dict(a1='B', a2='C', a3='D'),
                 B=dict(b1='B1', b2='B2', b3='B3'),
                 C=dict(c1='C1', c2='C2', c3='C3'),
                 D=dict(d1='D1', d2='D2', d3='D3'))
    utils = dict(B1=3, B2=12, B3=8, C1=2, C2=4, C3=6, D1=14, D2=5, D3=2)
    initial = 'A'

    def actions(self, state):
        return list(self.succs.get(state, {}).keys())

    def result(self, state, move):
        return self.succs[state][move]

    def utility(self, state, player):
        if player == 'MAX':
            return self.utils[state]
        else:
            return -self.utils[state]

    def terminal_test(self, state):
        return state not in ('A', 'B', 'C', 'D')

    def to_move(self, state):
        return 'MIN' if state in 'BCD' else 'MAX'


class Fig52Extended(Game):
    """Similar to Fig52Game but bigger. Useful for visualisation"""

    succs = {i: dict(l=i * 3 + 1, m=i * 3 + 2, r=i * 3 + 3) for i in range(13)}
    utils = dict()

    def actions(self, state):
        return sorted(list(self.succs.get(state, {}).keys()))

    def result(self, state, move):
        return self.succs[state][move]

    def utility(self, state, player):
        if player == 'MAX':
            return self.utils[state]
        else:
            return -self.utils[state]

    def terminal_test(self, state):
        return state not in range(13)

    def to_move(self, state):
        return 'MIN' if state in {1, 2, 3} else 'MAX'


minimax_decision = minmax_decision
alphabeta_search = alpha_beta_search
alphabeta_cutoff_search = alpha_beta_cutoff_search
expectimax_search = expect_minmax
