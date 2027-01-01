"""Draw the balanced IEEE 118 REE topology and its maximum-exposure pair."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx
import numpy as np

from validation.balanced_118.case_builder import vge
from validation.static_census import assess_grid

PAIR = ("77_78_1", "79_80_1")
BRANCH_COLOR = "#a3adb7"
BUS_COLOR = "#364452"
ISLAND_COLOR = "#006b75"
OUTAGE_COLOR = "#a84622"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--out", type=Path, default=Path("paper/figures"))
    args = parser.parse_args()
    grid = vge.open_file(str(args.raw))
    active_buses = [bus for bus in grid.buses if bus.active]
    references = [bus.code for bus in active_buses if bus.is_slack]
    if references != ["65"]:
        raise ValueError(f"Unexpected reference buses: {references}")
    reference = references[0]
    buses = [bus.code for bus in active_buses]
    branches = [branch for branch in (*grid.lines, *grid.transformers2w) if branch.active]
    graph = nx.MultiGraph()
    graph.add_nodes_from(buses)
    cuts = {}
    for branch in branches:
        edge = (branch.bus_from.code, branch.bus_to.code)
        key = graph.add_edge(*edge)
        if branch.code in PAIR:
            cuts[branch.code] = (branch, edge, key)
    if (len(buses), graph.number_of_nodes(), graph.number_of_edges()) != (118, 118, 186):
        raise ValueError("Unexpected IEEE 118 topology")
    if len(cuts) != 2 or not nx.is_connected(graph):
        raise ValueError("The input must be connected and contain both outage circuits")

    post = graph.copy()
    for branch, edge, key in cuts.values():
        post.remove_edge(*edge, key)
        branch.active = False
    result = assess_grid(grid, vge)
    outside = set(buses) - nx.node_connected_component(post, reference)
    if (nx.number_connected_components(post) != 2 or result["status"] != "islanding"
            or result["islands"] != 2 or not np.isclose(result["outside_reference_mw"], 110.0)):
        raise ValueError(f"Unexpected islanding result: {result}")

    layout = nx.kamada_kawai_layout(nx.Graph(graph))
    coordinates = np.array([layout[code] for code in buses])
    _, _, axes = np.linalg.svd(coordinates, full_matrices=False)
    coordinates = coordinates @ axes.T
    outside_mean = np.mean([coordinates[i, 0] for i, code in enumerate(buses) if code in outside])
    if outside_mean < coordinates[buses.index(reference), 0]:
        coordinates[:, 0] *= -1
    positions = dict(zip(buses, coordinates))

    fig, ax = plt.subplots(figsize=(6.55, 3.2), layout="constrained")
    nx.draw_networkx_edges(post, positions, edge_color=BRANCH_COLOR, width=0.65, arrows=False, ax=ax)
    outside_edges = [(u, v) for u, v in post.edges() if u in outside and v in outside]
    nx.draw_networkx_edges(post, positions, edgelist=outside_edges,
                           edge_color=ISLAND_COLOR, width=1.1, arrows=False, ax=ax)
    nx.draw_networkx_edges(graph, positions, edgelist=[edge for _, edge, _ in cuts.values()],
                           edge_color=OUTAGE_COLOR, width=1.5, style="dashed", arrows=False, ax=ax)
    nx.draw_networkx_nodes(graph, positions, node_size=7, node_color=BUS_COLOR,
                           linewidths=0, ax=ax)
    nx.draw_networkx_nodes(graph, positions, nodelist=sorted(outside), node_size=18,
                           node_color=ISLAND_COLOR, linewidths=0, ax=ax)
    nx.draw_networkx_nodes(graph, positions, nodelist=[reference], node_shape="s",
                           node_size=25, node_color=BUS_COLOR, linewidths=0, ax=ax)

    endpoints = {code for _, edge, _ in cuts.values() for code in edge}
    for code in sorted(endpoints | {reference}):
        ax.annotate(code, positions[code], xytext=(3, 5), textcoords="offset points",
                    fontsize=7, color=BUS_COLOR,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.4, "alpha": 0.85})
    handles = [
        Line2D([], [], linestyle="none", marker="s", markersize=4, color=BUS_COLOR,
               label="Reference bus"),
        Line2D([], [], linestyle="--", linewidth=1.5, color=OUTAGE_COLOR, label="Outaged line"),
        Line2D([], [], marker="o", markersize=3, color=ISLAND_COLOR,
               label="Separated island (110 MW nominal demand)"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.02),
              frameon=False, ncol=3, fontsize=8)
    ax.set_axis_off()
    ax.set_aspect("equal")
    args.out.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out / "ieee118_ree_topology.svg", metadata={"Date": None})
    fig.savefig(args.out / "ieee118_ree_topology.pdf")
    plt.close(fig)
    print(f"Reference: {reference}; separated buses: {', '.join(sorted(outside, key=int))}; "
          f"nominal demand: {result['outside_reference_mw']:g} MW")


if __name__ == "__main__":
    main()
