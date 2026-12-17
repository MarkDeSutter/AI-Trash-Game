"""Standalone web adaptation of the supplied adversarial route rules."""
from dataclasses import dataclass, replace
import random
import csv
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
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    result = {}
    for row in rows:
        key = row['Short Name'].strip()
        if not key or key in result:
            raise ValueError('Duplicate or empty building identifier')
        result[key] = dict(name=row['Full Name'],lat=float(row['Latitude']),lng=float(row['Longitude']),
                           role=row.get('asset_role') or '',feature=row.get('designation_or_feature') or '',
                           year=(row.get('year_or_opening') or '').replace('.0',''))
    if 'Library' not in result or len(result)<3:
        raise ValueError('Requires Library and at least 3 buildings')
    return result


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


def canon(a,b): return tuple(sorted((a,b)))


@dataclass(frozen=True)
class State:
    current_loc:str
    unvisited:frozenset
    score:int
    edges:dict
    steps:int
    path:tuple


class RouteGame:
    def __init__(self, buildings, rng=None):
        self.buildings = buildings
        self.rng = random if rng is None else rng
        self.all_edges = generate_graph(buildings, rng=self.rng)
        self.initial = State(
            current_loc='Library',
            unvisited=frozenset(set(buildings) - {'Library'}),
            score=0,
            edges=self.all_edges,
            steps=0,
            path=('Library',),
        )
        self.max_steps = 2 * (len(buildings) - 1)

    def actions(self,s):return list(s.edges.get(s.current_loc,{}))
    def result(self,s,action):
        if action not in self.actions(s):raise ValueError('Not a connected building')
        return replace(s,current_loc=action,unvisited=s.unvisited-{action},
                       score=s.score+s.edges[s.current_loc][action],steps=s.steps+1,path=s.path+(action,))
    def terminal_test(self,s):return not s.unvisited or not self.actions(s) or s.steps>=self.max_steps
    def utility(self,s):return (-100000-s.score) if s.unvisited else -s.score
    def can_complete(self,s,edges):
        seen=set();todo=[s.current_loc]
        while todo:
            n=todo.pop()
            if n in seen:continue
            seen.add(n);todo.extend(x for x in edges[n] if x not in seen)
        return s.unvisited.issubset(seen)
    def attack(self,s,edge):
        a,b=edge;copy={n:adj.copy() for n,adj in s.edges.items()}
        del copy[a][b];del copy[b][a]
        return copy
    def valid_attacks(self,s):
        return [c for n in self.actions(s) if (c:=canon(s.current_loc,n)) and
                self.can_complete(s,self.attack(s,c))]
    def evaluate(self,s):
        if not s.unvisited:return -s.score
        graph=nx.Graph()
        graph.add_nodes_from(s.edges)
        for a,adj in s.edges.items():
            for b,w in adj.items():graph.add_edge(a,b,weight=w)
        targets=[s.current_loc]+sorted(s.unvisited)
        closure=nx.Graph();closure.add_nodes_from(targets)
        for a in targets:
            dist=nx.single_source_dijkstra_path_length(graph,a,weight='weight')
            for b in targets:
                if b!=a and b in dist:closure.add_edge(a,b,weight=dist[b])
        if not nx.is_connected(closure):return -(100000+s.score)
        return -(s.score+nx.minimum_spanning_tree(closure,weight='weight').size(weight='weight'))

    def expectimax(self,s,depth):
        """Route-only, depth-limited expected utility. Later attack choice uses a heuristic."""
        cache={}
        def recurse(x,d):
            key=(x.current_loc,tuple(sorted(x.unvisited)),x.steps,d,
                 tuple(sorted((a,b,w) for a,adj in x.edges.items() for b,w in adj.items() if a<b)))
            if key in cache:return cache[key]-x.score
            if self.terminal_test(x): v=self.utility(x)
            elif d<=0:v=self.evaluate(x)
            else:
                values=[]
                for a in self.actions(x):
                    nxt=self.result(x,a)
                    if self.terminal_test(nxt):values.append(self.utility(nxt));continue
                    ordinary=recurse(nxt,d-1)
                    candidates=self.valid_attacks(nxt)
                    if not candidates:values.append(ordinary);continue
                    edge=min(candidates,key=lambda k:self.evaluate(replace(nxt,edges=self.attack(nxt,k))))
                    attacked=recurse(replace(nxt,edges=self.attack(nxt,edge)),d-1)
                    values.append((1-ATTACK_PROBABILITY)*ordinary+ATTACK_PROBABILITY*attacked)
                v=max(values)
            cache[key]=v+x.score
            return v
        return recurse(s,depth)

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
