"""Rànquing de criticitat estàtica a partir d’un cens directe complet."""

import argparse
from collections import Counter
import csv
from itertools import combinations
import json
from pathlib import Path


def static_outcome(row):
    """Diagnòstic relatiu al cas base, incloses les violacions noves de tensió."""
    status = row["status"]
    if status in {"islanding", "pf_not_converged", "unresolved"}:
        return status
    if status not in {"limits_exceeded", "pf_within_checked_limits"}:
        raise ValueError(f"Unknown status: {status}")
    if not row["new_voltage_violations"]:
        return "unresolved"
    return "new_voltage" if int(row["new_voltage_violations"]) else "passes"


def load_catalogue(directory):
    summary = json.loads((directory / "summary.json").read_text())
    if not summary["complete_catalogue"]:
        raise ValueError("Cal un cens complet per construir el rànquing.")
    with (directory / "cases.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    singles = {r["elements"]: r for r in rows if r["level"] == "1"}
    doubles = {tuple(sorted(r["elements"].split(" + "))): r for r in rows if r["level"] == "2"}
    if (len(rows) != len(singles) + len(doubles) or len(rows) != summary["cases"]
            or set(doubles) != set(combinations(sorted(singles), 2))):
        raise ValueError("El cens no conté exactament els talls simples i les parelles úniques.")
    return singles, doubles


def summarize(directory):
    singles, doubles = load_catalogue(directory)
    separated = sorted(
        ((code, float(row["outside_reference_mw"])) for code, row in singles.items()
         if row["status"] == "islanding" and row["outside_reference_mw"]),
        key=lambda item: (-item[1], item[0]),
    )
    separated = [(code, mw) for code, mw in separated if mw > 0]
    eligible = {code for code, row in singles.items() if static_outcome(row) == "passes"}
    impacts = {code: Counter() for code in eligible}
    for a, b in combinations(sorted(eligible), 2):
        result = static_outcome(doubles[a, b])
        impacts[a][result] += 1
        impacts[b][result] += 1
    return separated, impacts


def component_labels(directory):
    prefixes = {"line": "L", "generator": "G", "transformer": "T"}
    with (directory / "elements_n1.csv").open(newline="", encoding="utf-8") as file:
        return {row["code"]: f'{prefixes[row["type"]]}-{row["code"]}'
                for row in csv.DictReader(file)}


def plot(directory, output, top, *, component_prefixes=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    separated, impacts = summarize(directory)
    labels = component_labels(directory) if component_prefixes else {}
    severity = (
        ("islanding", "Islanding", "#006eaa"),
        ("pf_not_converged", "Power flow nonconvergence", "#a63412"),
        ("new_voltage", "New voltage violation", "#6860a6"),
        ("unresolved", "Unresolved", "#828282"),
    )
    ranked = sorted(impacts, key=lambda code: (
        -sum(impacts[code][key] for key, _, _ in severity[:3]), code))
    notable = [code for code in ranked if any(impacts[code][key] for key, _, _ in severity)]
    denominator = len(impacts) - 1
    fig, (n1, n2) = plt.subplots(1, 2, figsize=(7.1, 2.9), layout="constrained")
    fig.set_constrained_layout_pads(w_pad=0.07)
    selected = separated[:top]
    if selected:
        codes, values = zip(*selected)
        bars = n1.barh([labels.get(code, code) for code in codes], values, height=.54, color="#006eaa")
        n1.bar_label(bars, labels=[f"{v:g}" for v in values], padding=3, fontsize=8)
        n1.set_xlim(0, max(values) * 1.21)
        n1.invert_yaxis()
    else:
        n1.text(.5, .5, "No separated demand", ha="center", transform=n1.transAxes)
    n1.set(title="(a) Single outages", xlabel="Nominal demand outside reference island (MW)")

    if notable and denominator > 0:
        codes = notable[:top]
        tick_labels = [labels.get(code, code) for code in codes]
        left = [0.0] * len(codes)
        for key, label, color in severity:
            widths = [impacts[code][key] / denominator for code in codes]
            if any(widths):
                n2.barh(tick_labels, widths, height=.60, left=left, label=label, color=color,
                        hatch="///" if key == "unresolved" else None)
                left = [x + width for x, width in zip(left, widths)]
        n2.set_xlim(0, min(1.0, max(left) * 1.15))
        n2.invert_yaxis()
        n2.legend(loc="upper left", bbox_to_anchor=(0, -.25), frameon=False, fontsize=7)
    else:
        n2.text(.5, .5, "No additional outcomes in eligible pairs",
                ha="center", va="center", transform=n2.transAxes, fontsize=8, wrap=True)
        n2.set_xlim(0, 1)
    n2.xaxis.set_major_formatter(PercentFormatter(1))
    n2.set(title="(b) Double outages after two passing N−1 checks",
           xlabel=f"Share of {max(denominator, 0)} possible companions")
    for ax in (n1, n2):
        ax.title.set_fontsize(9)
        ax.xaxis.label.set_fontsize(8)
        ax.tick_params(labelsize=8, length=0)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dddddd", linewidth=.5)
        ax.spines[["top", "right", "left"]].set_visible(False)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


PROBLEMS = ("islanding", "pf_not_converged", "new_voltage")
OUTCOME_LABELS = {
    "islanding": "Islanding",
    "pf_not_converged": "PF nonconvergence",
    "new_voltage": "New voltage violation",
    "passes": "Passes checks",
    "unresolved": "Unresolved",
}


def pair_impact(row, outcome):
    if outcome == "islanding":
        value = row["outside_reference_mw"]
        return (3, float(value) if value else -1), value, "MW outside reference island"
    if outcome == "pf_not_converged":
        return (2, 0), "", ""
    if outcome == "new_voltage":
        value = int(row["new_voltage_violations"])
        return (1, value), value, "buses with new voltage violations"
    return (0, 0), "", ""


def total_ranking(directory):
    singles, doubles = load_catalogue(directory)
    n1 = {code: static_outcome(row) for code, row in singles.items()}
    counters = {code: Counter() for code in singles}
    worst = {}
    ties = Counter()
    for (a, b), row in doubles.items():
        outcome = static_outcome(row)
        priority, value, unit = pair_impact(row, outcome)
        both_pass = n1[a] == n1[b] == "passes"
        for code, partner in ((a, b), (b, a)):
            counters[code][outcome] += 1
            if outcome not in PROBLEMS:
                continue
            current = worst.get(code)
            candidate = (priority, both_pass, partner, outcome, row["contingency_id"], value, unit)
            if current is None or priority > current[0]:
                worst[code] = candidate
                ties[code] = 1
            elif priority == current[0]:
                ties[code] += 1
                if (both_pass and not current[1]) or (both_pass == current[1] and partner < current[2]):
                    worst[code] = candidate

    rows = []
    for code, counts in counters.items():
        problems = sum(counts[status] for status in PROBLEMS)
        n2_cases = sum(counts.values())
        confirmed = problems + int(n1[code] in PROBLEMS)
        unresolved = counts["unresolved"] + int(n1[code] == "unresolved")
        _, both_pass, partner, outcome, case_id, value, unit = worst.get(
            code, (None, None, "", "", "", "", "")
        )
        rows.append({
            "element": code, "index_lower": confirmed / (1 + n2_cases),
            "index_upper": (confirmed + unresolved) / (1 + n2_cases),
            "cases": n2_cases + 1, "confirmed_problems": confirmed, "unresolved": unresolved,
            "n1": n1[code], "n1_nominal_mw_outside_reference": singles[code]["outside_reference_mw"],
            "n2_cases": n2_cases, "n2_problems": problems, "n2_unresolved": counts["unresolved"],
            "worst_partner": partner, "worst_case_id": case_id, "worst_outcome": outcome,
            "worst_impact": value, "worst_impact_unit": unit,
            "both_n1_pass": both_pass, "partners_tied_for_worst": ties[code],
        })
    return sorted(rows, key=lambda row: (-row["index_lower"], -row["index_upper"], row["element"]))


def plot_total(rows, output, top):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    selected = rows[:top]
    fig, (ax, n1) = plt.subplots(1, 2, sharey=True, width_ratios=(4, 1.4),
                                figsize=(6.8, 2.95), layout="constrained")
    y = range(len(selected))
    lower = [r["index_lower"] for r in selected]
    unknown = [r["index_upper"] - r["index_lower"] for r in selected]
    ax.barh(y, lower, color="#006eaa", height=.56, label="Observed issues")
    if any(unknown):
        ax.barh(y, unknown, left=lower, color="white", edgecolor="#626262", hatch="///",
                height=.56, label="Unresolved")
    ax.set_yticks(y, [r["element"] for r in selected])
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xlabel(f"Share of the {selected[0]['cases']} cases involving the component", fontsize=9)
    ax.set_title("Static vulnerability index", loc="left", fontsize=10)
    ax.invert_yaxis()
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dddddd", linewidth=.5)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(labelsize=8, length=0)
    ax.legend(loc="upper left", bbox_to_anchor=(0, -.26), frameon=False, ncol=2, fontsize=8)
    n1.set_axis_off()
    n1.set_title("Single outage", loc="left", fontsize=10)
    for position, row in zip(y, selected):
        outcome = row["n1"]
        marker = {"islanding": "s", "pf_not_converged": "X", "new_voltage": "D",
                  "passes": "o", "unresolved": "v"}[outcome]
        n1.plot(.06, position, marker, color="#a63412" if outcome in PROBLEMS else "#626262",
                markersize=4, transform=n1.get_yaxis_transform(), clip_on=False)
        n1.text(.15, position, OUTCOME_LABELS[outcome], fontsize=8, va="center",
                transform=n1.get_yaxis_transform(), clip_on=False)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


def plot_frequency_impact(rows, output, labels):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    points = {}
    for row in rows:
        code = row["element"]
        demand = float(row["worst_impact"] or 0) if row["worst_outcome"] == "islanding" else 0
        points[labels.get(code, code)] = (row["index_lower"], demand)
    if not points:
        raise ValueError("El cens no conté elements.")

    fig, ax = plt.subplots(figsize=(7.1, 3.15), layout="constrained")
    x, y = zip(*points.values())
    ax.scatter(x, y, s=12, color="#7b8490", alpha=.52, linewidths=0, zorder=2)
    max_mw = max(y)
    ax.set(xlim=(-.035, 1.035), ylim=(-.045 * max(1, max_mw), max(1, max_mw * 1.10)),
           xlabel="Static vulnerability index",
           ylabel="Maximum N−2 demand separated (MW)")
    if max_mw == 0:
        ax.set_yticks([0])
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_axisbelow(True)
    ax.grid(color="#e0e4e9", linewidth=.65)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#637080")
    ax.tick_params(labelsize=8, length=3, colors="#293747")

    by_label = {labels.get(row["element"], row["element"]): row for row in rows}
    line = "L-110_112_1"
    generator = "G-10_1"
    pair = ("L-77_78_1", "L-79_80_1")
    if all(code in points for code in (*pair, line, generator)):
        annotate_frequency_impact(ax, points, by_label, labels, line, generator, pair)

    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


def annotate_frequency_impact(ax, points, by_label, labels, line, generator, pair):
    first, second = pair
    if (points[first] != points[second] or points[first][1] <= 0
            or by_label[first]["worst_case_id"] != by_label[second]["worst_case_id"]
            or by_label[line]["n1"] != "islanding" or by_label[generator]["n1"] != "new_voltage"):
        return

    def callout(code, text, offset, color, marker):
        x, y = points[code]
        ax.scatter([x], [y], s=40, marker=marker, color=color, edgecolors="white",
                   linewidths=.7, zorder=5)
        ax.annotate(text, (x, y), xytext=offset, textcoords="offset points",
                    ha="left" if offset[0] > 0 else "right", va="center",
                    fontsize=8.5, color=color, zorder=6,
                    arrowprops={"arrowstyle": "-", "color": color, "lw": .8})

    pair_x, pair_mw = points[first]
    callout(first, f"{first} + {second}\n{pair_x:.1%} each · {pair_mw:g} MW together",
            (19, -10), "#00628d", "D")

    line_x, line_mw = points[line]
    single_mw = float(by_label[line]["n1_nominal_mw_outside_reference"])
    partner_code = by_label[line]["worst_partner"]
    partner = labels.get(partner_code, partner_code)
    ax.plot([line_x, line_x], [single_mw, line_mw], color="#89511b", lw=1.5, zorder=4)
    callout(line, f"{line}\nN−1: {single_mw:g} MW · N−2 with {partner}: {line_mw:g} MW",
            (-20, 13), "#89511b", "o")
    ax.scatter([line_x], [single_mw], s=28, marker="s", facecolors="white",
               edgecolors="#89511b", linewidths=1.1, zorder=7)

    generator_x, generator_mw = points[generator]
    ax.scatter([generator_x], [generator_mw], s=78, marker="o", facecolors="none",
               edgecolors="#773269", linewidths=1.05, zorder=6)
    ax.annotate(f"{generator} · {generator_x:.0%}\nN−1: new voltage violation",
                (generator_x, generator_mw), xytext=(-20, -13), textcoords="offset points",
                ha="right", va="center", fontsize=8.5, color="#773269",
                arrowprops={"arrowstyle": "-", "color": "#773269", "lw": .8})


def write_total_ranking(census, output, top=8, table=None, *, impact=None):
    rows = total_ranking(census)
    if not rows:
        raise ValueError("El cens no conté elements.")
    table = table or output.with_suffix(".csv")
    if table.resolve() == output.resolve():
        raise ValueError("Calen sortides diferents per a la taula i el gràfic.")
    plot_total(rows, output, top)
    if impact is not None:
        plot_frequency_impact(rows, impact, component_labels(census))
    with table.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--census", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--top", type=int, default=8)
    parser.add_argument("--view", choices=("total", "interactions", "frequency-impact"), default="total")
    parser.add_argument("--table", type=Path, help="CSV complet del rànquing total.")
    parser.add_argument("--component-prefixes", action="store_true",
                        help="Afegeix L-, G- o T- a les etiquetes del gràfic d'interaccions.")
    args = parser.parse_args()
    if args.component_prefixes and args.view != "interactions":
        parser.error("--component-prefixes requereix --view interactions.")
    if args.top < 1:
        parser.error("--top ha de ser positiu")
    if args.table and args.view != "total":
        parser.error("--table requereix --view total")
    try:
        if args.view == "interactions":
            plot(args.census, args.out, args.top, component_prefixes=args.component_prefixes)
        elif args.view == "frequency-impact":
            plot_frequency_impact(total_ranking(args.census), args.out, component_labels(args.census))
        else:
            write_total_ranking(args.census, args.out, args.top, args.table)
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
