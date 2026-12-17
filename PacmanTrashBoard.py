from algorithms.search import (
    Problem,
    bfs_graph_search,
    dfs_graph_search,
    ucs,
    greedy_best_first_search,
    astar_search,
    print_solution
)
import random

class PacmanTrashBoard(Problem):
    def __init__(self, trash_to_pickup, rng=None):
        rng = random if rng is None else rng
        self.GRID_SIZE = 10
        self.GOAL_CELL = self.GRID_SIZE * self.GRID_SIZE - 1
        self.board = [0] * self.GRID_SIZE * self.GRID_SIZE
        self.board[0] = 10
        self.board[self.GOAL_CELL] = self.GOAL_CELL
        trash_locations = set()
        for i in range(0, trash_to_pickup):
            not_placed = True
            while (not_placed):
                placement = rng.randint(1, self.GOAL_CELL - 1)
                if (self.board[placement] == 0):
                    self.board[placement] = 1
                    trash_locations.add(placement)
                    not_placed = False

        self.initial = (0, frozenset(trash_locations))
        self.goal = (self.GOAL_CELL, frozenset())

    def print_board(self):
        for row in range(self.GRID_SIZE - 1, -1, -1):
            print(self.board[row * self.GRID_SIZE : row * self.GRID_SIZE + self.GRID_SIZE])

    def actions(self, state):
        actions = ['UP', 'DOWN', 'LEFT', 'RIGHT']
        if (state[0] > (self.GRID_SIZE * self.GRID_SIZE) - (self.GRID_SIZE + 1)):
            actions.remove('UP')
        if (state[0] < self.GRID_SIZE):
            actions.remove('DOWN')
        if (state[0] % self.GRID_SIZE == 0):
            actions.remove('LEFT')
        if (state[0] % self.GRID_SIZE == self.GRID_SIZE - 1):
            actions.remove('RIGHT')
        return actions
    
    def result(self, state, action):
        new_location = 0
        remaining_trash = state[1]
        match action:
            case 'UP':
                new_location = state[0] + self.GRID_SIZE
            case 'DOWN':
                new_location = state[0] - self.GRID_SIZE
            case 'LEFT':
                new_location = state[0] - 1
            case 'RIGHT':
                new_location = state[0] + 1
            case _:
                print('Not a valid action')
        if new_location in remaining_trash:
            remaining_trash = remaining_trash - {new_location}
        return (new_location, remaining_trash)
    
    def goal_test(self, state):
        if (state == self.goal):
            return True
        return False
    
    def path_cost(self, c, state1, action, state2):
        return c + 1

    def manhattan_distance(self, cell_a, cell_b):
        row_a, col_a = divmod(cell_a, self.GRID_SIZE)
        row_b, col_b = divmod(cell_b, self.GRID_SIZE)
        return abs(row_a - row_b) + abs(col_a - col_b)

    def h(self, node):
        pacman_cell, remaining_trash = node.state

        lower_bound = self.manhattan_distance(pacman_cell, self.GOAL_CELL)

        for trash_cell in remaining_trash:
            distance_via_trash = (
                self.manhattan_distance(pacman_cell, trash_cell)
                + self.manhattan_distance(trash_cell, self.GOAL_CELL)
            )
            lower_bound = max(lower_bound, distance_via_trash)

        return lower_bound

def create_pacman_board(trash_to_pickup=10):
    ptb = PacmanTrashBoard(trash_to_pickup)
    astar_result, _astar_metrics = astar_search(
        ptb,
        return_metrics=True
    )
    optimal_cost = astar_result.path_cost

    return (ptb, optimal_cost)


if __name__ == '__main__':
    ptb = PacmanTrashBoard(10)
    ptb.print_board()
    astar_result, astar_metrics = astar_search(
        ptb,
        return_metrics=True
    )
    print("A*")
    print_solution(astar_result, metrics=astar_metrics)
