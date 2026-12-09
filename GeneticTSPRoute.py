import re
import math
import pandas as pd
from tsp_plot import plot_city_map, plot_hub_graph, plot_tsp_route, euclideanDistance, build_hub_graph
from search import Problem
import search
import random


#######################
#       SETUP         #      
#######################
COORDINATES_FILE = r"data\test_locations.csv"
df = pd.read_csv(COORDINATES_FILE)
GRID_LENGTH = 10

city_coordinates = {}
for _, row in df.iterrows():
    city_coordinates[row["Location"]] = (row["X"], row["Y"])

hub_graph = build_hub_graph(city_coordinates, 3)
buildings = df["Location"]
initial_route = sorted(buildings)


#######################
#  Create Population  #      
#######################
def initialize_population(buildings, pop_size=30):
    population = []

    for _ in range(pop_size):
        route = random.sample(buildings, len(buildings))
        population.append(route)

    return population


#######################
#      Crossover      #      
#######################
def ordered_crossover(parent1, parent2):
    #Find Cuts
    cuts = sorted(random.sample(range(len(parent1)), 2))
    left, right = cuts

    child = [None] * len(parent1)

    # Copy Parent 1 segment
    child[left:right+1] = parent1[left:right+1]

    # Cities from Parent 2 in circular order
    remainder = []
    for k in range(len(parent2)):
        idx = (right + 1 + k) % len(parent2)
        city = parent2[idx]

        if city not in child:
            remainder.append(city)

    # Fill only empty slots
    rem_idx = 0
    for k in range(len(child)):
        idx = (right + 1 + k) % len(child)

        if child[idx] is None:
            child[idx] = remainder[rem_idx]
            rem_idx += 1

    return child


#######################
#       Mutation      #      
#######################
def swap_mutation(route, pmut):
    # Implement swap mutation
    route = route.copy()

    if random.random() < pmut:
        indices = random.sample(range(len(route)), 2)

        route[indices[0]], route[indices[1]] = (
            route[indices[1]], route[indices[0]]
        )

    return route



#######################
#      Algorithm      #      
#######################
def route_length(state):
    dist = 0
    for i in range(len(state)):
        locA = state[i]
        locB = state[(i+1) % len(state)]
        dist += euclideanDistance(city_coordinates, locA, locB)

    return round(dist,3)

def fitness(route):
    return -route_length(route)


def tsp_genetic_algorithm(problem, pop_size=30, generations=100, pmut=0.2, seed=42):
    random.seed(seed)

    # Initialize a population of valid routes
    init = initialize_population(problem, pop_size)

    population = init

    best_route = min(population, key=route_length).copy()
    best_distance = route_length(best_route)

    for generation in range(generations):
        print("Running gen ", generation)

        # Evaluate fitness and prepare selection weights
        fitness_values = [fitness(route) for route in population]
        lowest = min(fitness_values)
        weights = [f - lowest + 1 for f in fitness_values]

        next_population = []

        for _ in range(pop_size):

            # Select parents using roulette-wheel selection
            parent1, parent2 = random.choices(
                population, weights=weights, k=2
            )

            # Apply Ordered Crossover and swap mutation
            child = ordered_crossover(parent1, parent2)
            child = swap_mutation(child, pmut)

            # Create the next generation
            next_population.append(child)

        population = next_population

        # Track the best route across all generations
        current_best = min(population, key=route_length)
        current_distance = route_length(current_best)

        if current_distance < best_distance:
            best_route = current_best.copy()
            best_distance = current_distance

    return best_route


#######################
#      RUN ALGO       #      
#######################

# Generate 30 random routes
initial_population = initialize_population(initial_route, 30)

print("Population Size:", len(initial_population))
print("First Route:", initial_population[0])
print("Cities in Route:", len(initial_population[0]))

best_ga_route = tsp_genetic_algorithm(initial_route, pop_size=30, generations=100, pmut=0.2, seed=42)


#######################
#   PRINT SOLUTION    #      
#######################
plot_hub_graph(city_coordinates, hub_graph)

print("\nGenetic Algorithm")
print("-----------------")
print("Best Route:", best_ga_route)
print("Best Distance:", round(route_length(best_ga_route), 3))
print("Fitness of inital route:", fitness(initial_route))
print("Fitness of best route:", fitness(best_ga_route))

plot_tsp_route(best_ga_route, city_coordinates)