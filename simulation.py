"""Seeded Monte Carlo comparison for the campus route game."""

import csv
import random
import statistics
from pathlib import Path

from algorithms.search import astar_search
from PacmanTrashBoard import PacmanTrashBoard
from route_engine import DEPTH_LIMIT, RouteGame, load_buildings


ROOT = Path(__file__).resolve().parent
BUILDINGS_PATH = ROOT / "data" / "final_sust_dataset.csv"
STRATEGIES = ("random", "expectimax")
SIMULATION_RUNS = 200
SIMULATION_SEED = 20261216
RESULTS_PATH = ROOT / "simulation_results.csv"
DEFAULT_TRASH_COUNT = 10


def build_pacman_scenarios(seed, locations, trash_count=DEFAULT_TRASH_COUNT):
    """Create the same seeded Pacman board for a location in both strategies."""
    rng = random.Random(seed)
    scenarios = {}
    for location in sorted(set(locations) - {"Library"}):
        board = PacmanTrashBoard(trash_count, rng=rng)
        solution = astar_search(board)
        if solution is None:
            raise RuntimeError(f"A* could not solve the board for {location}")
        actions = tuple(solution.solution())
        scenarios[location] = (board, actions, int(solution.path_cost))
    return scenarios


def _play_pacman_scenario(scenario):
    board, actions, optimal_cost = scenario
    state = board.initial
    for action in actions:
        if action not in board.actions(state):
            raise RuntimeError(f"A* returned illegal Pacman action: {action}")
        state = board.result(state, action)
    if not board.goal_test(state):
        raise RuntimeError("A* solution did not complete the Pacman board")
    return len(actions) - optimal_cost


def _choose_route_action(strategy, game, state, policy_rng):
    actions = game.actions(state)
    if not actions:
        return None
    if strategy == "random":
        return policy_rng.choice(actions)
    return max(
        actions,
        key=lambda action: game.expectimax(
            game.result(state, action),
            DEPTH_LIMIT
        ),
    )


def run_trial(strategy, game, seeds, pacman_scenarios):
    """Play one route game, including first-visit Pacman and sampled attacks."""
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy {strategy!r}; expected one of {STRATEGIES}")

    policy_rng = random.Random(seeds["policy"])
    state = game.initial
    pacman_penalty = 0

    while not game.terminal_test(state):
        action = _choose_route_action(strategy, game, state, policy_rng)
        if action is None or action not in game.actions(state):
            raise RuntimeError(f"{strategy} selected an illegal route action")

        first_visit = action in state.unvisited
        state = game.result(state, action)

        if first_visit and action != "Library":
            scenario = pacman_scenarios.get(action)
            if scenario is None:
                raise ValueError(f"No Pacman board configured for {action!r}")
            pacman_penalty += _play_pacman_scenario(scenario)

        state, _ = game.determine_attack(state)

    return {
        "success": not bool(state.unvisited),
        "total_score": state.score + pacman_penalty,
    }


def _trial_seed_bundle(master_rng):
    scenario_seed = master_rng.getrandbits(64)
    stream_rng = random.Random(scenario_seed)
    return {
        "scenario": scenario_seed,
        "route": stream_rng.getrandbits(64),
        "board": stream_rng.getrandbits(64),
        "policy": stream_rng.getrandbits(64),
    }


def run_simulation(
    runs=SIMULATION_RUNS,
    seed=SIMULATION_SEED,
    buildings=None,
    trash_count=DEFAULT_TRASH_COUNT,
):
    """Run matched seeded trials with the current RouteGame rules."""
    if runs < 1:
        raise ValueError("runs must be at least 1")
    if buildings is None:
        buildings = load_buildings(BUILDINGS_PATH)
    if "Library" not in buildings:
        raise ValueError("The building data must contain Library")

    master_rng = random.Random(seed)
    records = []
    for trial in range(1, runs + 1):
        seeds = _trial_seed_bundle(master_rng)
        pacman_scenarios = build_pacman_scenarios(
            seeds["board"],
            buildings,
            trash_count=trash_count,
        )
        for strategy in STRATEGIES:
            game = RouteGame(buildings, rng=random.Random(seeds["route"]))

            result = run_trial(strategy, game, seeds, pacman_scenarios)
            records.append({
                "trial": trial,
                "strategy": strategy,
                "scenario_seed": seeds["scenario"],
                "route_seed": seeds["route"],
                "board_seed": seeds["board"],
                "policy_seed": seeds["policy"],
                **result,
            })

    return records, summarize_results(records)


def _stats(values):
    if not values:
        return {"average": None, "best": None, "worst": None, "stdev": None}
    return {
        "average": statistics.mean(values),
        "best": min(values),
        "worst": max(values),
        "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
    }


def summarize_results(records):
    summaries = {}
    for strategy in STRATEGIES:
        strategy_records = [row for row in records if row["strategy"] == strategy]
        successes = [row for row in strategy_records if row["success"]]
        summaries[strategy] = {
            "runs": len(strategy_records),
            "success_rate": (
                sum(row["success"] for row in strategy_records) / len(strategy_records)
                if strategy_records else 0.0
            ),
            "successful_total_score": _stats(
                [row["total_score"] for row in successes]
            ),
        }
    return summaries


def write_results_csv(records):
    fieldnames = (
        "trial", "strategy", "scenario_seed", "route_seed", "board_seed",
        "policy_seed", "success", "total_score",
    )
    with RESULTS_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(record)


