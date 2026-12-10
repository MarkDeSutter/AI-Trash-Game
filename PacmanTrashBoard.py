from search import (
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
    def __init__(self, trash_to_pickup):
        self.board = [0] * 100
        self.board[0] = 10
        self.board[99] = 99
        trash_locations = set()
        for i in range(0, trash_to_pickup):
            not_placed = True
            while (not_placed):
                placement = random.randint(1, 98)
                if (self.board[placement] == 0):
                    self.board[placement] = 1
                    trash_locations.add(placement)
                    not_placed = False

        self.print_board()

        self.initial = (0, frozenset(trash_locations))
        self.goal = (99, frozenset())

    def print_board(self):
        for row in range(9, -1, -1):
            print(self.board[row * 10 : row * 10 + 10])

    def actions(self, state):
        actions = ['UP', 'DOWN', 'LEFT', 'RIGHT']
        if (state[0] > 89):
            actions.remove('UP')
        if (state[0] < 10):
            actions.remove('DOWN')
        if (state[0] % 10 == 0):
            actions.remove('LEFT')
        if (state[0] % 10 == 9):
            actions.remove('RIGHT')
        return actions
    
    def result(self, state, action):
        new_location = 0
        remaining_trash = state[1]
        match action:
            case 'UP':
                new_location = state[0] + 10
            case 'DOWN':
                new_location = state[0] - 10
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

    def h(self, node):
        return abs(node.state[0] // 10 - self.goal[0] // 10) + abs(node.state[0])

ptb = PacmanTrashBoard(10)
astar_result, astar_metrics = astar_search(
    ptb,
    return_metrics=True
)
print("A*")
print_solution(astar_result, metrics=astar_metrics)