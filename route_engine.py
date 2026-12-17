"""Standalone web adaptation of the supplied adversarial route rules."""
from dataclasses import dataclass, replace
from functools import lru_cache
import random
import csv
import networkx as nx

ATTACK_PROBABILITY = 0.3
DEPTH_LIMIT = 3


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


def generate_edges(buildings):
    names=list(buildings)
    for i in range(100000):
        g=nx.erdos_renyi_graph(len(names),0.27798)
        if nx.is_connected(g) and min(dict(g.degree()).values()) >= 2:
            break
    else: raise RuntimeError('Could not generate connected graph')
    edges={key:{} for key in names}
    for u,v in g.edges:
        a,b=names[u],names[v]
        cost=random.randint(2,10)
        edges[a][b]=cost;edges[b][a]=cost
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
    def __init__(self,buildings):
        self.buildings=buildings
        self.all_edges=generate_edges(buildings)
        self.initial=State('Library',frozenset(set(buildings)-{'Library'}),0,self.all_edges,0,('Library',))
        self.max_steps=2*(len(buildings)-1)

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

    def choose_attack(self,s):
        options=self.valid_attacks(s)
        if not options:return None
        return min(options,key=lambda edge:self.expectimax(replace(s,edges=self.attack(s,edge)),DEPTH_LIMIT))
    def determine_attack(self,s):
        if self.terminal_test(s) or random.random()>=ATTACK_PROBABILITY:return s,None
        edge=self.choose_attack(s)
        return (replace(s,edges=self.attack(s,edge)),edge) if edge else (s,None)
