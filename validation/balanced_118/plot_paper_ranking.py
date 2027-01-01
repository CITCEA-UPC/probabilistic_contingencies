"""Plot the IEEE 118 REE vulnerability and demand exposure for the manuscript."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from contingencies.catalogue import element_key

GROUPS = (("line", "L", "Lines"), ("generator", "G", "Generators"),
          ("transformer", "T", "Transformers"))
PREFIXES = {kind: prefix for kind, prefix, _ in GROUPS}


def display_label(kind, code):
    return f"{PREFIXES[kind]}-{code.removesuffix('_1')}"


def save_figure(fig, stem):
    fig.savefig(stem.with_suffix(".svg"), metadata={"Date": None})
    fig.savefig(stem.with_suffix(".pdf"))
    plt.close(fig)


def plot_ranking(rows, out):
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 3.1), sharex=True, layout="constrained")
    for ax, (kind, _, title) in zip(axes, GROUPS):
        top = sorted(
            (row for row in rows if row["type"] == kind),
            key=lambda row: (-float(row["R_lower"]), -float(row["R_upper"]),
                             element_key((kind, int(row["index"]))))
        )[:10]
        positions = range(len(top))
        lower = [float(row["R_lower"]) for row in top]
        width = [float(row["R_upper"]) - start for row, start in zip(top, lower)]
        ax.barh(positions, lower, color="#174A7E")
        ax.barh(positions, width, left=lower, facecolor="none", edgecolor="#626870",
                hatch="///", linewidth=0.65)
        ax.set_yticks(positions, [display_label(kind, row["code"]) for row in top])
        ax.invert_yaxis()
        ax.set_title(title, fontsize=9)
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.5, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(axis="x", alpha=0.25)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.supxlabel("Share of cases involving the component", fontsize=9)
    save_figure(fig, out / "ieee118_ree_vulnerability")


def plot_frequency_impact(rows, census, out):
    """Use direct census islanding exposure and the final reported index."""
    index = {(row["type"], row["code"]): float(row["R_lower"]) for row in rows}
    exposure = dict.fromkeys(index, 0.0)
    largest_pair = ()
    largest_demand = 0.0
    with census.open() as stream:
        for record in map(json.loads, stream):
            static = record["static"]
            if static["status"] != "islanding":
                continue
            demand = float(static["outside_reference_mw"])
            pair = tuple((kind, code) for kind, _, code in record["elements"])
            for component in pair:
                exposure[component] = max(exposure[component], demand)
            if demand > largest_demand:
                largest_pair, largest_demand = pair, demand

    fig, ax = plt.subplots(figsize=(3.45, 2.25), layout="constrained")
    ax.scatter(list(index.values()), list(exposure.values()), s=11, color="#637080",
               alpha=0.48, linewidths=0)
    if largest_pair:
        ax.scatter([index[component] for component in largest_pair],
                   [largest_demand] * len(largest_pair), s=24, marker="D", color="#174A7E")
        label = " + ".join(display_label(*component) for component in largest_pair)
        ax.annotate(f"{label}\n{largest_demand:g} MW",
                    (max(index[component] for component in largest_pair), largest_demand),
                    xytext=(12, -2), textcoords="offset points", va="center", fontsize=7)
    contrast = ("line", "110_112_1")
    if contrast in index:
        fraction, demand = index[contrast], exposure[contrast]
        ax.scatter([fraction], [demand], s=23, marker="s", color="#a84622")
        ax.annotate(f"{display_label(*contrast)}\n{fraction:.0%}, {demand:.1f} MW",
                    (fraction, demand), xytext=(-10, 4), textcoords="offset points",
                    ha="right", va="bottom", fontsize=7)
    ax.set(xlim=(-0.03, 1.03), ylim=(-0.05 * largest_demand, max(1, 1.10 * largest_demand)),
           xlabel="Observed failure fraction", ylabel="Max. N−2 demand separated (MW)")
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    save_figure(fig, out / "ieee118_ree_frequency_impact")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index_csv", type=Path)
    parser.add_argument("--n2-census", type=Path, help="N-2 JSONL census for the exposure figure")
    parser.add_argument("--out", type=Path, default=Path("paper/figures"))
    args = parser.parse_args()
    with args.index_csv.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    labels = {display_label(row["type"], row["code"]) for row in rows}
    if len(labels) != len(rows):
        raise ValueError("Simplified component labels must be unique")

    plt.rcParams.update({"font.size": 8, "svg.fonttype": "path"})
    args.out.mkdir(parents=True, exist_ok=True)
    plot_ranking(rows, args.out)
    if args.n2_census:
        plot_frequency_impact(rows, args.n2_census, args.out)


if __name__ == "__main__":
    main()
