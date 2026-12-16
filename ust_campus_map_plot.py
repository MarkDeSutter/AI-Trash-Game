'''
- Needs to be one connected component
- Should enforce 2+ connections for every node
- Saves node edges & edge costs for game to pick up
'''
import pandas as pd
import math
import matplotlib.pyplot as plt
import networkx as nx
import random


df = pd.read_csv("data/final_sust_dataset.csv")
df = df.set_index("Short Name")
building_list = df.index.tolist()
threshold = 0.00115
G = nx.erdos_renyi_graph(8, 0.27798)
while not nx.is_connected(G) or min(d for _, d in G.degree) < 2:
    G = nx.erdos_renyi_graph(8, 0.27798)
for u, v in G.edges:
    G[u][v]["weight"] = random.randint(2, 10)

G = nx.relabel_nodes(G, dict(enumerate(building_list)))
edges = G.edges(data="weight")

connected = set()
edge_lengths = {}
for source, target, length in edges:
    connected.add(source)
    connected.add(target)
    edge_lengths[(source, target)] = length
#    
#for i in range(len(df)):
#    b = df.index[i]
#    if b not in connected:
#        best_j = None
#        best_dist = None
#        for j in range(len(df)):
#            if i == j:
#                continue
#            lat1, lon1 = df.iloc[i]["Latitude"], df.iloc[i]["Longitude"]
#            lat2, lon2 = df.iloc[j]["Latitude"], df.iloc[j]["Longitude"]
#            dist = math.sqrt((lat1 - lat2) ** 2 + (lon1 - lon2) ** 2)
#            if best_dist is None or dist < best_dist:
#                best_dist = dist
#                best_j = j
#       s = df.index[i]
#       t = df.index[best_j]
#        pair = tuple(sorted((s, t)))
#        already = any(tuple(sorted((e["Source"], e["Target"]))) == pair for e in edges)
#        if not already:
#            edges.append({
#                "Source": s,
#                "Target": t,
#               "Distance": round(best_dist, 6)
#            })

edges_df = pd.DataFrame(edges, columns=["Source", "Target", "Distance"]).sort_values(["Source", "Target"]).reset_index(drop=True)
edges_df.to_csv("data/ust_building_edges.csv", index=False)

fig, ax = plt.subplots(figsize=(10, 8))

for val in df["Latitude"]:
    print(repr(val))

for _, row in edges_df.iterrows():
    s = df.loc[row["Source"]]
    t = df.loc[row["Target"]]
    ax.plot([s["Longitude"], t["Longitude"]], [s["Latitude"], t["Latitude"]], linewidth=1)
    ax.annotate(
        str(row["Distance"]),
        ((s["Longitude"] + t["Longitude"]) / 2, (s["Latitude"] + t["Latitude"]) / 2),
        ha="center",
        fontsize=8,
        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8),
    )
    
ax.scatter(df["Longitude"], df["Latitude"], s=40)

for short_name, row in df.iterrows():
    ax.annotate(
        short_name,
        (row["Longitude"], row["Latitude"]),
        xytext=(4, 4),
        textcoords="offset points",
        fontsize=8
    )

ax.set_title("Approximate UST Sustainability Campus Graph (7 Buildings)")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
ax.grid(True)

plt.tight_layout()
plt.savefig("ust_campus_map_plot.png", dpi=200, bbox_inches="tight")
plt.show()
