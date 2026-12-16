
import random
import copy
import pandas as pd
import networkx as nx

from collections import namedtuple
from algorithms.games import StochasticGame


ATTACK_PROBABILITY = 0.3
DEPTH_LIMIT = 3

df = pd.read_csv("data/final_sust_dataset.csv")
building_list = df["Short Name"].tolist()

start_loc = "Library"

df2 = pd.read_csv("data/ust_building_edges.csv")

start_edges = {building: {} for building in building_list}

for _, row in df2.iterrows():
    source = row["Source"]
    target = row["Target"]
    cost = row["Distance"]

    if source not in start_edges:
        start_edges[source] = {}

    if target not in start_edges:
        start_edges[target] = {}

    start_edges[source][target] = cost
    start_edges[target][source] = cost


if start_loc not in start_edges:
    raise ValueError(f"Starting location {start_loc} is not in the graph.")


GameState = namedtuple(
    "GameState",
    [
        "to_move",
        "current_loc",
        "unvisited",
        "score",
        "edges",
        "steps",
        "path"
    ]
)


class RouteGame(StochasticGame):

    def __init__(self):
        self.initial = GameState(
            to_move="PLAYER",
            current_loc=start_loc,
            unvisited=set(building_list) - {start_loc},
            score=0,
            edges=copy.deepcopy(start_edges),
            steps=0,
            path=(start_loc,)
        )

        self.max_steps = 2 * (len(building_list) - 1)

    def actions(self, state):
        return [
            neighbor
            for neighbor in state.edges.get(state.current_loc, {})
        ]

    def result(self, state, action):
        if action not in self.actions(state):
            raise ValueError(
                f"Invalid move: {action} is not connected to "
                f"{state.current_loc}"
            )

        travel_cost = state.edges[state.current_loc][action]

        new_unvisited = state.unvisited.copy()
        new_unvisited.discard(action)

        return GameState(
            to_move="CHANCE",
            current_loc=action,
            unvisited=new_unvisited,
            score=state.score + travel_cost,
            edges=state.edges,
            steps=state.steps + 1,
            path=state.path + (action,)
        )

    def terminal_test(self, state):
        return (
            not state.unvisited
            or not self.actions(state)
            or state.steps >= self.max_steps
        )

    def to_move(self, state):
        return state.to_move

    def utility(self, state, player):
        if state.unvisited:
            return -100000 - state.score

        return -state.score

    def can_complete(self, current_loc, unvisited, edges):
        visited = set()
        stack = [current_loc]

        while stack:
            current = stack.pop()

            if current in visited:
                continue

            visited.add(current)

            for neighbor in edges.get(current, {}):
                if neighbor not in visited:
                    stack.append(neighbor)

        return unvisited.issubset(visited)

    def valid_attacks(self, state):
        valid = []

        for source in state.edges:
            for target in state.edges[source]:
                edge = frozenset((source, target))

                if source not in state.unvisited and target not in state.unvisited:
                    continue

                new_edges = copy.deepcopy(state.edges)

                del new_edges[source][target]
                del new_edges[target][source]

                if self.can_complete(
                    state.current_loc,
                    state.unvisited,
                    new_edges
                ):
                    valid.append(edge)

        return valid

    def attack(self, state, edge):
        new_edges = copy.deepcopy(state.edges)

        source, target = tuple(edge)

        del new_edges[source][target]
        del new_edges[target][source]

        return new_edges

    def chances(self, state):
        attacks = self.valid_attacks(state)

        if not attacks:
            return [("NO_ATTACK", None, 1.0)]

        attack_probability = ATTACK_PROBABILITY / len(attacks)

        outcomes = [
            ("ATTACK", edge, attack_probability)
            for edge in attacks
        ]

        outcomes.append(
            ("NO_ATTACK", None, 1 - ATTACK_PROBABILITY)
        )

        return outcomes

    def probability(self, chance):
        return chance[2]

    def outcome(self, state, chance):
        event, edge, probability = chance

        new_edges = state.edges

        if event == "ATTACK":
            new_edges = self.attack(state, edge)

        return GameState(
            to_move="PLAYER",
            current_loc=state.current_loc,
            unvisited=state.unvisited.copy(),
            score=state.score,
            edges=new_edges,
            steps=state.steps,
            path=state.path
        )

    def remaining_cost_estimate(self, state):
        if not state.unvisited:
            return 0

        graph = nx.Graph()

        graph.add_nodes_from(state.edges)

        for source in state.edges:
            for target, cost in state.edges[source].items():
                graph.add_edge(source, target, weight=cost)

        targets = [state.current_loc] + list(state.unvisited)

        distances_graph = nx.Graph()
        distances_graph.add_nodes_from(targets)

        for source in targets:
            distances = nx.single_source_dijkstra_path_length(
                graph,
                source,
                weight="weight"
            )

            for target in targets:
                if target != source and target in distances:
                    distances_graph.add_edge(
                        source,
                        target,
                        weight=distances[target]
                    )

        if not nx.is_connected(distances_graph):
            return 100000

        mst = nx.minimum_spanning_tree(
            distances_graph,
            weight="weight"
        )

        return mst.size(weight="weight")

    def evaluate(self, state):
        if not state.unvisited:
            return -state.score

        estimate = self.remaining_cost_estimate(state)

        return -(state.score + estimate)

    def expectimax(self, state, depth):
        if self.terminal_test(state):
            return self.utility(state, state.to_move)

        if depth <= 0:
            return self.evaluate(state)

        best_value = float("-inf")

        for action in self.actions(state):
            next_state = self.result(state, action)

            if self.terminal_test(next_state):
                value = self.utility(next_state, state.to_move)
            else:
                value = 0

                for chance in self.chances(next_state):
                    probability = self.probability(chance)
                    outcome_state = self.outcome(next_state, chance)

                    value += probability * self.expectimax(
                        outcome_state,
                        depth - 1
                    )

            best_value = max(best_value, value)

        return best_value

    def choose_action(self, state):
        actions = self.actions(state)

        if not actions:
            return None

        best_action = None
        best_value = float("-inf")

        for action in actions:
            next_state = self.result(state, action)

            if self.terminal_test(next_state):
                value = self.utility(next_state, state.to_move)
            else:
                value = 0

                for chance in self.chances(next_state):
                    probability = self.probability(chance)
                    outcome_state = self.outcome(next_state, chance)

                    value += probability * self.expectimax(
                        outcome_state,
                        DEPTH_LIMIT - 1
                    )

            if value > best_value:
                best_value = value
                best_action = action

        return best_action

    def display(self, state):
        print("\n------------------")
        print("Current Location:", state.current_loc)
        print("Current Score:", state.score)
        print("Unvisited:", state.unvisited)
        print("Path:", " -> ".join(state.path))
        print("Available Moves:", self.actions(state))


def main():
    game = RouteGame()
    state = game.initial

    while not game.terminal_test(state):

        print("\n------------------")
        print("\nCurrent Location:", state.current_loc)
        print("Current Score:", state.score)
        print("Unvisited Buildings:", state.unvisited)

        moves = game.actions(state)
        print("Available Moves:", moves)

        move = input("Choose next building: ")

        if move not in moves:
            print("Invalid move.")
            continue

        state = game.result(state, move)

        if game.terminal_test(state):
            break

        chances = game.chances(state)

        chance = random.choices(
            chances,
            weights=[game.probability(c) for c in chances],
            k=1
        )[0]

        state = game.outcome(state, chance)

        if chance[0] == "ATTACK":
            print("An attack blocked the path:", chance[1])
        else:
            print("No attack occurred.")

    print("\nGame Over")
    print("Final Score:", state.score)
    print("Final Path:", " -> ".join(state.path))

    if state.unvisited:
        print("Could not visit every building.")
        print("Remaining Buildings:", state.unvisited)
    else:
        print("All buildings visited!")


if __name__ == "__main__":
    main()