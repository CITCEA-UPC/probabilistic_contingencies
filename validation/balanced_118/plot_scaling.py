"""Generate measured strong- and weak-scaling figures for the balanced IEEE 118 case."""

import argparse
import csv
import json
from math import isfinite
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, StrMethodFormatter

from validation.balanced_118.scaling_report import NODE_COUNTS, matches, summarize
from validation.benchmark_report import slurm_accounting

COLORS = ("#174A7E", "#9A3D14", "#246B59")
plt.rcParams.update({"font.size": 9, "svg.fonttype": "path", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.labelpad": 3})


def static_results(file):
    cases = {}
    with file.open() as stream:
        for line in stream:
            record = json.loads(line)
            key = tuple(sorted(tuple(element) for element in record["elements"]))
            if len(key) != 2 or key in cases or "modal" in record:
                raise ValueError(f"Unexpected N-2 row in {file}: {key}")
            cases[key] = record["static"]
    return cases


def weak_results(manifest, full_census):
    """Check every weak-scaling row against the verified full static census."""
    with manifest.open(newline="") as stream:
        entries = [row for row in csv.DictReader(stream, delimiter="\t") if row["scope"] == "weak"]
    entries.sort(key=lambda row: int(row["nodes"]))
    if tuple(int(row["nodes"]) for row in entries) != NODE_COUNTS:
        raise ValueError("Weak-scaling manifest must contain all five node counts")
    accounting = slurm_accounting([row["job_id"] for row in entries])
    reference = static_results(full_census)
    previous = set()
    rows = []
    for entry in entries:
        job = entry["job_id"]
        state, _, allocated, exit_code = accounting.get(job, ("UNAVAILABLE", 0, 0, ""))
        if state != "COMPLETED":
            continue
        nodes = int(entry["nodes"])
        directory = manifest.parent / entry["output"]
        data = json.loads((directory / "summary.json").read_text())
        cases = static_results(directory / "n2.jsonl")
        if (allocated != nodes or exit_code != "0:0" or data["nodes"] != nodes
                or data["cases_per_node"] != 1536 or data["batch_size"] != 32
                or data["seed"] != 42 or data["case"] != "nrel_ree_dispatch"
                or len(cases) != data["cases"] or len(cases) != 1536 * nodes
                or not isfinite(data["seconds"]) or data["seconds"] <= 0):
            raise ValueError(f"Weak-scaling validation failed for job {job}")
        if not previous.issubset(cases) or any(
            key not in reference or not matches(reference[key], result) for key, result in cases.items()
        ):
            raise ValueError(f"Weak-scaling scenarios or static diagnoses differ for job {job}")
        previous = set(cases)
        rows.append(data)
    return rows


def format_axes(axes):
    for axis in axes:
        axis.set_xscale("log", base=2)
        axis.set_xticks(NODE_COUNTS, labels=NODE_COUNTS)
        axis.set_xlim(.91, 17.5)
        axis.set_xlabel("Compute nodes")
        axis.grid(axis="y", alpha=.22)
        axis.set_axisbelow(True)


def strong_figure(runs, out):
    if not runs:
        return
    base = runs[0]
    nodes = [row["nodes"] for row in runs]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.45), layout="constrained")
    format_axes(axes)
    for (key, label), color, style in zip(
        (("slurm_elapsed_s", "Job elapsed"), ("n1_s", "N−1 stage"), ("n2_s", "N−2 static stage")),
        COLORS, ("o-", "s--", "^-"),
    ):
        seconds = [row[key] for row in runs]
        axes[0].plot(nodes, [value / 60 for value in seconds], style, color=color, label=label, markersize=4)
        axes[1].plot(nodes, [base[key] / value for value in seconds], style, color=color, markersize=4)
    axes[0].set_ylabel("Duration (min)")
    axes[0].set_yscale("log")
    axes[0].yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20, 50, 100, 200]))
    axes[0].yaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
    axes[0].legend(frameon=False, loc="best", fontsize=8)
    axes[1].plot(nodes, [node / base["nodes"] for node in nodes], "--", color="#6B7280", label="Ideal")
    axes[1].set_ylabel(f"Speedup vs. {base['nodes']}-node run")
    axes[1].set_ylim(bottom=0)
    axes[1].legend(frameon=False, loc="upper left", fontsize=8)
    fig.savefig(out / "ieee118_balanced_strong_scaling.svg")
    fig.savefig(out / "ieee118_balanced_strong_scaling.pdf")
    plt.close(fig)


def weak_figure(runs, out):
    base = next((row for row in runs if row["nodes"] == 1), None)
    if base is None or len(runs) != len(NODE_COUNTS):
        return
    nodes = [row["nodes"] for row in runs]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.45), layout="constrained")
    format_axes(axes)
    axes[0].plot(nodes, [row["seconds"] for row in runs], "o-", color=COLORS[2], label="Measured")
    axes[0].axhline(base["seconds"], linestyle="--", color="#6B7280", label="Ideal")
    axes[0].set_ylabel("N−2 static stage (s)")
    axes[0].set_ylim(bottom=0)
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].plot(nodes, [100 * base["seconds"] / row["seconds"] for row in runs],
                 "o-", color=COLORS[2])
    axes[1].axhline(100, linestyle="--", color="#6B7280")
    axes[1].set_ylim(bottom=0)
    axes[1].set_ylabel("Weak-scaling efficiency (%)")
    fig.savefig(out / "ieee118_balanced_weak_scaling.svg")
    fig.savefig(out / "ieee118_balanced_weak_scaling.pdf")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strong", type=Path, required=True)
    parser.add_argument("--weak", type=Path)
    parser.add_argument("--out", type=Path, default=Path("paper/figures"))
    args = parser.parse_args()
    strong = summarize(args.strong)["runs"]
    accepted = [row for row in strong if row["verified"]]
    for row in strong:
        if row.get("validation_error"):
            parser.error(f"Job {row['job_id']}: {row['validation_error']}")
    if not accepted:
        parser.error("No verified strong-scaling results are available")

    args.out.mkdir(parents=True, exist_ok=True)
    strong_figure(accepted, args.out)
    if args.weak:
        with args.strong.open(newline="") as stream:
            entry = next(row for row in csv.DictReader(stream, delimiter="\t")
                         if row["job_id"] == accepted[0]["job_id"])
        full_census = args.strong.parent / entry["output"] / "n2.jsonl"
        weak_figure(weak_results(args.weak, full_census), args.out)


if __name__ == "__main__":
    main()
