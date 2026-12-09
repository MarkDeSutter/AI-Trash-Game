import matplotlib.pyplot as plt
import math

def euclideanDistance(city_coord, locA, locB):
    a = city_coord[locA]
    b = city_coord[locB]
    dist = math.pow(a[0] - b[0], 2) + math.pow(a[1] - b[1], 2)

    return math.sqrt(dist)


def build_hub_graph(city_coordinates, k):
    HUB_GRAPH={}
    for c in city_coordinates:
        n = {}

        # Find all distances to other cities
        for c2 in city_coordinates:
            if c2 != c:
                dist = euclideanDistance(city_coordinates,c,c2)
                n[c2] = dist

        #Sort by distance ASCEND
        c_neighbors = dict(sorted(n.items(), key=lambda item: item[1])[0:k])
        HUB_GRAPH[c] = list(c_neighbors.keys())
    return HUB_GRAPH


def plot_city_map(city_coordinates, title="UST St. Paul Campus"):
    plt.figure(figsize=(10, 10))

    for city, (x, y) in city_coordinates.items():
        plt.scatter(x, y)
        plt.text(x + 0.4, y + 0.4, city, fontsize=8)

    plt.title(title)
    plt.xlabel("X")
    plt.ylabel("Y")
    plt.grid(True)
    plt.show()


def plot_hub_graph(city_coordinates, hub_graph, title="HUB_GRAPH"):
    plt.figure(figsize=(10, 10))

    # Draw edges
    for city, neighbors in hub_graph.items():
        x1, y1 = city_coordinates[city]
        for neighbor in neighbors:
            x2, y2 = city_coordinates[neighbor]
            plt.plot([x1, x2], [y1, y2], alpha=0.5)

    # Draw nodes
    for city in hub_graph:
        x, y = city_coordinates[city]
        plt.scatter(x, y)
        plt.text(x + 0.4, y + 0.4, city, fontsize=8)

    plt.title(title)
    plt.xlabel("X")
    plt.ylabel("Y")
    plt.grid(True)
    plt.show()


def plot_tsp_route(route, city_coordinates, title="Genetic TSP Route"):
    xs = [city_coordinates[city][0] for city in route] + [city_coordinates[route[0]][0]]
    ys = [city_coordinates[city][1] for city in route] + [city_coordinates[route[0]][1]]

    plt.figure(figsize=(10, 8))
    plt.plot(xs, ys, marker="o")

    for city in route:
        x, y = city_coordinates[city]
        plt.text(x + 0.4, y + 0.4, city, fontsize=8)

    plt.title(title)
    plt.xlabel("X")
    plt.ylabel("Y")
    plt.grid(True)
    plt.show()