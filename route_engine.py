"""
Web-friendly integration of RouteGame rules (v1)
Route scores are intentionally independent of Pacman penalties.
"""
from dataclasses import dataclass, replace
import random
import pandas as pd
import networkx as nx
from bayesian import BayesNet, F, T

ATTACK_INTENT_PROBABILITY = 0.30
ATTACK_SUCCESS_GIVEN_INTENT = 0.90
ATTACK_SUCCESS_WITHOUT_INTENT = 0.10
ATTACK_PROBABILITY = (
    ATTACK_INTENT_PROBABILITY * ATTACK_SUCCESS_GIVEN_INTENT
    + (1 - ATTACK_INTENT_PROBABILITY) * ATTACK_SUCCESS_WITHOUT_INTENT
)
DEPTH_LIMIT = 3
ATTACK_NETWORK = BayesNet().add(
    'AttackIntent',
    [],
    {(): {T: ATTACK_INTENT_PROBABILITY, F: 1 - ATTACK_INTENT_PROBABILITY}},
).add(
    'AttackOccurred',
    ['AttackIntent'],
    {
        (T,): {
            T: ATTACK_SUCCESS_GIVEN_INTENT,
            F: 1 - ATTACK_SUCCESS_GIVEN_INTENT,
        },
        (F,): {
            T: ATTACK_SUCCESS_WITHOUT_INTENT,
            F: 1 - ATTACK_SUCCESS_WITHOUT_INTENT,
        },
    },
)


def load_buildings(path):
    df = pd.read_csv(path)
    required = {'Short Name', 'Full Name', 'Latitude', 'Longitude'}
    if not required.issubset(df.columns):
        raise ValueError('Buildings CSV must contain Short Name, Full Name, Latitude, Longitude')
    if df['Short Name'].duplicated().any() or df[['Latitude', 'Longitude']].isna().any().any():
        raise ValueError('Duplicate building names or missing coordinates')
    return {
        str(row['Short Name']): {
            'name': str(row['Full Name']),
            'lat': float(row['Latitude']),
            'lng': float(row['Longitude']),
        }
        for _, row in df.iterrows()
    }


def generate_graph(buildings, probability=0.27798, rng=None):
    """Generate a fresh connected Erdos-Renyi graph with min degree >= 2."""
    rng = random if rng is None else rng
    names = list(buildings)
    if len(names) < 3:
        raise ValueError('At least 3 buildings are required')
    for _ in range(100000):
        graph = nx.erdos_renyi_graph(
            len(names), probability, seed=None if rng is random else rng
        )
        if nx.is_connected(graph) and min(dict(graph.degree()).values()) >= 2:
            break
    else:
        raise RuntimeError('Could not generate a valid campus graph')
    edges = {name: {} for name in names}
    for i, j in graph.edges:
        cost = rng.randint(2, 10)
        source, target = names[i], names[j]
        edges[source][target] = cost
        edges[target][source] = cost
    return edges


def canonical_edge(a, b):
    return tuple(sorted((a, b)))


@dataclass(frozen=True)
class GameState:
    current_loc: str
    unvisited: frozenset
    score: int
    edges: dict
    steps: int
    path: tuple


class RouteGame:
    def __init__(self, buildings, rng=None):
        self.buildings = buildings
        self.rng = random if rng is None else rng
        self.all_edges = generate_graph(buildings, rng=self.rng)
        self.initial = GameState(
            current_loc='Library', unvisited=frozenset(buildings.keys() - {'Library'}),
            score=0, edges=self.all_edges, steps=0, path=('Library',)
        )
        self.max_steps = 2 * (len(buildings) - 1)

    def actions(self, state):
        return list(state.edges.get(state.current_loc, {}))

    def result(self, state, action):
        if action not in self.actions(state):
            raise ValueError(f'{action} is not connected to {state.current_loc}')
        return replace(
            state, current_loc=action,
            unvisited=state.unvisited - {action},
            score=state.score + state.edges[state.current_loc][action],
            steps=state.steps + 1, path=state.path + (action,)
        )

    def terminal_test(self, state):
        return not state.unvisited or not self.actions(state) or state.steps >= self.max_steps

    def utility(self, state):
        return (-100000 - state.score) if state.unvisited else -state.score

    @staticmethod
    def can_complete(current, unvisited, edges):
        seen, stack = set(), [current]
        while stack:
            source = stack.pop()
            if source in seen:
                continue
            seen.add(source)
            stack.extend(target for target in edges[source] if target not in seen)
        return unvisited.issubset(seen)

    def valid_attacks(self, state):
        """ONLY edges incident to the current location; preserve reachability."""
        source = state.current_loc
        valid = []
        for target in self.actions(state):
            new_edges = self.attack(state, canonical_edge(source, target))
            if self.can_complete(source, state.unvisited, new_edges):
                valid.append(canonical_edge(source, target))
        return valid

    @staticmethod
    def attack(state, edge):
        a, b = edge
        new_edges = {node: neighbors.copy() for node, neighbors in state.edges.items()}
        new_edges[a].pop(b)
        new_edges[b].pop(a)
        return new_edges

    def remaining_cost_estimate(self, state):
        if not state.unvisited:
            return 0.0
        graph = nx.Graph()
        graph.add_nodes_from(state.edges)
        for source, neighbors in state.edges.items():
            for target, cost in neighbors.items():
                graph.add_edge(source, target, weight=cost)
        targets = [state.current_loc] + sorted(state.unvisited)
        metric = nx.Graph()
        metric.add_nodes_from(targets)
        for source in targets:
            distances = nx.single_source_dijkstra_path_length(graph, source, weight='weight')
            for target in targets:
                if target != source and target in distances:
                    metric.add_edge(source, target, weight=distances[target])
        if not nx.is_connected(metric):
            return 100000.0
        return float(nx.minimum_spanning_tree(metric, weight='weight').size(weight='weight'))

    def evaluate(self, state):
        return -(state.score + self.remaining_cost_estimate(state))

    def expectimax(self, state, depth):
        """Route-only player MAX, then stochastic 30% locally strategic attack.

        Future attack choices are approximated by a one-step route evaluation to
        keep runtime bounded; the actual attack at the current turn is selected by
        full depth-limited expectimax over candidate edge removals.
        """
        cache = {}

        def recurse(s, d):
            key = (s.current_loc, tuple(sorted(s.unvisited)), s.steps,
                   tuple(sorted((canonical_edge(a, b), cost)
                           for a, neighbors in s.edges.items()
                           for b, cost in neighbors.items() if a < b)), d)
            if key in cache:
                return cache[key] - s.score
            if self.terminal_test(s):
                value = self.utility(s)
            elif d <= 0:
                value = self.evaluate(s)
            else:
                values = []
                for action in self.actions(s):
                    nxt = self.result(s, action)
                    if self.terminal_test(nxt):
                        values.append(self.utility(nxt))
                        continue
                    ordinary = recurse(nxt, d - 1)
                    candidates = self.valid_attacks(nxt)
                    if candidates:
                        # Strategic adversary for simulated future turns:
                        # choose the incident edge yielding worst route-only heuristic.
                        selected = min(candidates, key=lambda edge: self.evaluate(
                            replace(nxt, edges=self.attack(nxt, edge))))
                        attacked = replace(nxt, edges=self.attack(nxt, selected))
                        attacked_value = recurse(attacked, d - 1)
                        values.append((1 - ATTACK_PROBABILITY) * ordinary
                                      + ATTACK_PROBABILITY * attacked_value)
                    else:
                        values.append(ordinary)
                value = max(values)
            cache[key] = value + s.score
            return value
        return recurse(state, depth)

    def choose_attack(self, state):
        """Minimize player's expectimax utility over valid CURRENT outgoing edges."""
        candidates = self.valid_attacks(state)
        if not candidates:
            return None
        return min(candidates, key=lambda edge: self.expectimax(
            replace(state, edges=self.attack(state, edge)), DEPTH_LIMIT))

    def determine_attack(self, state):
        if self.terminal_test(state):
            return state, None
        if not ATTACK_NETWORK.sample(rng=self.rng)['AttackOccurred']:
            return state, None
        edge = self.choose_attack(state)
        if edge is None:
            return state, None
        return replace(state, edges=self.attack(state, edge)), edge
