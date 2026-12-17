"""Reusable discrete Bayesian-network toolkit for CISC440.

Students define their own networks in a separate notebook. No case-study data
is hard-coded here. Toggle tracing with ``net.set_trace(True/False)`` or
``net.trace = True/False``. All inference is exact enumeration.
"""
from collections import Counter, defaultdict
from itertools import product
import math
import random

T, F = True, False


class Factor(dict):
    """Unnormalized mapping of outcomes to nonnegative weights."""


class ProbDist(Factor):
    """Normalized discrete distribution. Float p denotes {True:p, False:1-p}."""

    def __init__(self, mapping=(), **kwargs):
        if isinstance(mapping, (float, int)) and not isinstance(mapping, bool):
            p = float(mapping)
            if not 0 <= p <= 1:
                raise ValueError('Boolean probability must be in [0, 1]')
            mapping = {T: p, F: 1-p}
        super().__init__()
        self.update(mapping, **kwargs)
        normalize(self)


class Evidence(dict):
    """Mapping from variable objects or names to observed values."""


class CPTable(dict):
    """Maps tuples of parent outcomes to normalized distributions."""

    def __init__(self, mapping, parents=()):
        super().__init__()
        if not parents and not (isinstance(mapping, dict) and set(mapping) == {()}):
            mapping = {(): mapping}
        if not isinstance(mapping, dict):
            raise TypeError('Conditional probability table must be a dictionary')
        for row, dist in mapping.items():
            if len(parents) == 1 and not isinstance(row, tuple):
                row = (row,)
            if not isinstance(row, tuple) or len(row) != len(parents):
                raise ValueError(f'Parent assignment {row!r} has wrong length')
            self[row] = ProbDist(dist)
        if not self:
            raise ValueError('A CPT must contain at least one row')


class Variable:
    """Discrete random variable with an ordered list of parent variables."""

    def __init__(self, name, cpt, parents=()):
        self.name = name
        self.parents = tuple(parents)
        self.cpt = CPTable(cpt, self.parents)
        self.domain = tuple(dict.fromkeys(value for dist in self.cpt.values() for value in dist))
        if not self.domain:
            raise ValueError('Variable must have a nonempty domain')
        if not self.parents:
            expected = {()}
        else:
            expected = set(product(*(parent.domain for parent in self.parents)))
        if set(self.cpt) != expected:
            raise ValueError(f'Incomplete CPT for {name}: expected {expected}, got {set(self.cpt)}')
        if any(set(dist) != set(self.domain) for dist in self.cpt.values()):
            raise ValueError(f'Every CPT row for {name} must use the same outcomes')

    def __repr__(self):
        return self.name


class BayesNet:
    """Directed acyclic Bayesian network with exact enumeration and optional trace."""

    def __init__(self, trace=False):
        self.variables = []
        self.lookup = {}
        self.trace = bool(trace)

    def set_trace(self, enabled=True):
        self.trace = bool(enabled)
        return self

    def _log(self, message):
        if self.trace:
            print('[TRACE]', message)

    def add(self, name, parentnames, cpt):
        """Add variable; parents must already exist. Returns self for chaining."""
        if name in self.lookup:
            raise ValueError(f'Duplicate variable name: {name}')
        missing = [p for p in parentnames if p not in self.lookup]
        if missing:
            raise ValueError(f'Add parents before {name}: {missing}')
        parents = [self.lookup[p] for p in parentnames]
        var = Variable(name, cpt, parents)
        self.variables.append(var)
        self.lookup[name] = var
        self._log(f'Added {name}; parents={list(parentnames)}; outcomes={var.domain}')
        return self

    def variable(self, name_or_variable):
        if isinstance(name_or_variable, Variable):
            if self.lookup.get(name_or_variable.name) is not name_or_variable:
                raise ValueError('Variable does not belong to this network')
            return name_or_variable
        return self.lookup[name_or_variable]

    def _evidence(self, evidence):
        result = {}
        for key, value in dict(evidence).items():
            var = self.variable(key)
            if value not in var.domain:
                raise ValueError(f'Invalid value {value!r} for {var.name}; valid: {var.domain}')
            result[var] = value
        return result

    def probability(self, variable, evidence=None):
        """Local CPT lookup, requiring all parent values."""
        var = self.variable(variable)
        observed = self._evidence(evidence or {})
        row = tuple(observed[parent] for parent in var.parents)
        dist = var.cpt[row]
        self._log(f'CPT lookup P({var.name} | {row}) = {dict(dist)}')
        return ProbDist(dist)

    def joint_probability(self, assignment):
        """Probability of a complete assignment of all network variables."""
        observed = self._evidence(assignment)
        if len(observed) != len(self.variables):
            raise ValueError('Joint probability requires an assignment for every variable')
        result = 1.0
        for var in self.variables:
            row = tuple(observed[p] for p in var.parents)
            p = var.cpt[row][observed[var]]
            result *= p
            self._log(f'Joint factor P({var.name}={observed[var]!r} | {row})={p:.8g}')
        self._log(f'Joint probability = {result:.10g}')
        return result

    def joint_distribution(self):
        """Full joint distribution (small networks only; exponential size)."""
        self._log('Generating full joint distribution')
        return ProbDist({row: self.joint_probability(dict(zip(self.variables, row)))
                         for row in product(*(v.domain for v in self.variables))})

    def ask(self, query, evidence=None):
        """Return exact P(query | evidence) using recursive enumeration."""
        query = self.variable(query)
        observed = self._evidence(evidence or {})
        if query in observed:
            raise ValueError('Query variable must not already be fixed in evidence')
        self._log(f'Query P({query.name} | { {v.name: x for v, x in observed.items()} })')
        weights = {}
        for value in query.domain:
            extended = {**observed, query: value}
            weights[value] = self._enumerate_all(self.variables, extended)
            self._log(f'Unnormalized weight for {query.name}={value!r}: {weights[value]:.10g}')
        total = sum(weights.values())
        if total <= 0:
            raise ValueError('Evidence has zero probability; conditional distribution undefined')
        answer = ProbDist(weights)
        self._log(f'Normalized posterior: {dict(answer)}')
        return answer

    def _enumerate_all(self, variables, evidence):
        if not variables:
            return 1.0
        first, rest = variables[0], variables[1:]
        parent_row = tuple(evidence[p] for p in first.parents)
        dist = first.cpt[parent_row]
        if first in evidence:
            return dist[evidence[first]] * self._enumerate_all(rest, evidence)
        return sum(dist[value] * self._enumerate_all(rest, {**evidence, first: value})
                   for value in first.domain)

    def sample(self, rng=None):
        """Generate one prior sample, in parent-first order."""
        rng = rng or random
        outcome = {}
        for var in self.variables:
            row = tuple(outcome[parent] for parent in var.parents)
            dist = var.cpt[row]
            r, running = rng.random(), 0.0
            for value, p in dist.items():
                running += p
                if r <= running:
                    outcome[var] = value
                    break
            self._log(f'Sampled {var.name}={outcome[var]!r}')
        return {var.name: value for var, value in outcome.items()}


def normalize(dist):
    """Normalize a mapping in place; raise for invalid weights."""
    if any(not math.isfinite(float(v)) or v < 0 for v in dist.values()):
        raise ValueError('Weights must be finite and nonnegative')
    total = sum(dist.values())
    if total <= 0:
        raise ValueError('Cannot normalize zero-total distribution')
    for key in dist:
        dist[key] /= total
    return dist


def P(variable, evidence=None):
    """Original notebook-style local CPT lookup using Variable objects."""
    evidence = evidence or {}
    row = tuple(evidence[parent] for parent in variable.parents)
    return variable.cpt[row]


def enumeration_ask(query, evidence, net):
    """Original notebook-compatible query interface."""
    return net.ask(query, evidence)


def joint_distribution(net):
    return net.joint_distribution()


def sample(probdist, rng=None):
    rng = rng or random
    r, running = rng.random(), 0.0
    for value, p in probdist.items():
        running += p
        if r <= running:
            return value
    return next(reversed(probdist))


def entropy(probdist):
    return -sum(p * math.log2(p) for p in probdist.values() if p > 0)


__all__ = ['T', 'F', 'Factor', 'ProbDist', 'Evidence', 'CPTable', 'Variable',
           'BayesNet', 'P', 'normalize', 'sample', 'enumeration_ask',
           'joint_distribution', 'entropy']
