import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import streamlit as st
from networkx.algorithms import community

st.title("Friendship Network in a College Class")
st.write("Social network analysis of 10 students and their friendships, using NetworkX.")

# ---------- Data ----------
EDGES = [
    ("Alice", "Bob"), ("Alice", "Charlie"), ("Bob", "Charlie"), ("Charlie", "Diana"),
    ("Diana", "Eve"), ("Bob", "Diana"), ("Frank", "Eve"), ("Eve", "Ian"),
    ("Diana", "Ian"), ("Ian", "Grace"), ("Grace", "Hannah"), ("Hannah", "Jack"),
    ("Grace", "Jack"), ("Charlie", "Frank"), ("Alice", "Eve"), ("Bob", "Jack"),
]
G = nx.Graph(EDGES)
pos = nx.spring_layout(G, seed=7)  # fixed layout so every figure matches

st.caption(
    f"Note: the assignment says 10 connections but lists {len(EDGES)}. "
    f"All {G.number_of_edges()} listed friendships are used here."
)


def draw(colors, legend=None, title=""):
    fig, ax = plt.subplots(figsize=(7, 5))
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#B0B0B0", width=1.5)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=colors, node_size=900,
                           edgecolors="#333333")
    nx.draw_networkx_labels(G, pos, ax=ax, font_size=9, font_weight="bold")
    if legend:
        ax.legend(handles=legend, loc="best", fontsize=8)
    ax.set_title(title)
    ax.axis("off")
    return fig


# ---------- Measures ----------
degree = dict(G.degree())
betw = nx.betweenness_centrality(G)
close = nx.closeness_centrality(G)
eigen = nx.eigenvector_centrality(G, max_iter=1000)
comms = [sorted(c) for c in community.greedy_modularity_communities(G)]
comm_of = {n: i for i, c in enumerate(comms) for n in c}
modularity = community.modularity(G, comms)

# Influence = average of the four measures, each scaled so the top person = 1
measures = {"degree": degree, "betweenness": betw, "closeness": close, "eigenvector": eigen}
influence = {n: sum(m[n] / max(m.values()) for m in measures.values()) / 4 for n in G}
top = max(influence, key=influence.get)

# ---------- 1. Visualize ----------
st.header("1. The network")
st.pyplot(draw("#8FB8DE", title="Friendships (nodes = students, edges = friendships)"))
st.write(
    f"The network has {G.number_of_nodes()} students and {G.number_of_edges()} friendships. "
    f"Density is {nx.density(G):.2f}, the average shortest path is "
    f"{nx.average_shortest_path_length(G):.2f} steps, and the longest path between any "
    f"two students is {nx.diameter(G)} steps. Everyone is connected to everyone else "
    "through some chain of friends."
)

# ---------- 2. Degree ----------
st.header("2. Degree analysis")
deg_df = pd.Series(degree, name="Degree").sort_values(ascending=False)
st.bar_chart(deg_df)
top_deg = [n for n, d in degree.items() if d == max(degree.values())]
st.write(
    f"**Finding:** {', '.join(top_deg)} are tied for most connected with "
    f"{max(degree.values())} friends each, so degree alone cannot pick one person. "
    f"The least connected are {', '.join(n for n, d in degree.items() if d == min(degree.values()))} "
    f"with {min(degree.values())} friends."
)

# ---------- 3. Centrality ----------
st.header("3. Betweenness and closeness centrality")
cent = pd.DataFrame({"Degree": degree, "Betweenness": betw, "Closeness": close}).round(3)
cent = cent.sort_values("Betweenness", ascending=False)
st.dataframe(cent)
c1, c2 = st.columns(2)
c1.write("Betweenness")
c1.bar_chart(cent["Betweenness"])
c2.write("Closeness")
c2.bar_chart(cent["Closeness"].sort_values(ascending=False))
top_b = max(betw, key=betw.get)
top_c = max(close, key=close.get)
st.write(
    f"**Finding:** {top_b} has the highest betweenness ({betw[top_b]:.3f}): the most shortest "
    f"paths between other students pass through {top_b}. {top_c} has the highest closeness "
    f"({close[top_c]:.3f}), so {top_c} is the fewest steps from everyone else on average. "
    f"Hannah is lowest on both ({betw['Hannah']:.3f} and {close['Hannah']:.3f}) and sits on "
    "the edge of the class."
)

# ---------- 4. Communities ----------
st.header("4. Community detection")
palette = ["#F4A261", "#8FB8DE", "#9BD38B", "#C9A0DC"]
colors = [palette[comm_of[n] % len(palette)] for n in G]
legend = [mpatches.Patch(color=palette[i % len(palette)], label=f"Group {i + 1}: {', '.join(c)}")
          for i, c in enumerate(comms)]
st.pyplot(draw(colors, legend, "Friendship groups (greedy modularity)"))
st.write(
    f"**Finding:** the greedy modularity algorithm finds {len(comms)} groups "
    f"(modularity {modularity:.2f}, where higher means more friendships stay inside groups). "
    + "; ".join(f"Group {i + 1} is {', '.join(c)}" for i, c in enumerate(comms))
    + ". The people who link the groups (for example Bob, Diana and Eve) are the ones who "
    "have friends outside their own group."
)

# ---------- 5. Influence ----------
st.header("5. Most influential person")
colors = ["#E4572E" if n == top else "#A9B7C6" for n in G]
legend = [mpatches.Patch(color="#E4572E", label=f"Most influential: {top}"),
          mpatches.Patch(color="#A9B7C6", label="Everyone else")]
st.pyplot(draw(colors, legend, f"Most influential person: {top}"))
groups_reached = {n: len({comm_of[n]} | {comm_of[m] for m in G[n]}) for n in G}
inf_df = pd.DataFrame({
    "Influence score": influence, "Degree": degree, "Betweenness": betw,
    "Closeness": close, "Eigenvector": eigen, "Groups reached": groups_reached,
}).sort_values("Influence score", ascending=False).round(3)
st.dataframe(inf_df)
nxt = inf_df.index[1:3]
st.write(
    f"**Finding:** {top} is the most influential person for spreading information. "
    f"The score averages four measures (degree, betweenness, closeness and eigenvector "
    f"centrality, each scaled so the best person is 1). {top} ties for the most friends, has the "
    f"highest betweenness and closeness, and is friends with someone in all "
    f"{groups_reached[top]} groups, so a message reaches everyone in the fewest steps. "
    f"{nxt[0]} and {nxt[1]} are next ({inf_df.loc[nxt[0], 'Influence score']:.2f} and "
    f"{inf_df.loc[nxt[1], 'Influence score']:.2f} vs {inf_df.loc[top, 'Influence score']:.2f}), "
    "with many friends but fewer shortest paths running through them."
)
st.caption(
    "Limits: ten people and no friendship strengths or directions. A different "
    "definition of influence (for example eigenvector only) could pick a different person."
)
