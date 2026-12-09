"""Fracció de fallades entre els casos del catàleg que inclouen cada element.

Ús: python risk_analysis.py [--db results.db] [--out carpeta]
     python risk_analysis.py --n2-counting rows  # comparació per files

Per defecte, cada conjunt de desconnexions N−2 es compta una sola vegada.
Els límits assignen severitat 0 i 1 als casos sense diagnòstic.
"""

import argparse
import csv
import json
import math
import sqlite3
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from unicodedata import normalize

from contingencies.catalogue import element_key, element_metadata, parse_elements
from contingencies.storage import load_element_metadata
from contingencies.result_diagnostics import INHERITED_FAILURES, STABLE_MAX_REAL_PART, classify

from contingencies.paths import PLOTS_DIR
TYPE_LABEL = {"line": "Line", "transformer": "Trafo", "generator": "Gen"}
REPORT_TEMPLATE = Path(__file__).parent / "contingencies" / "risk_report.tex"
INHERITED_REASONS = frozenset(INHERITED_FAILURES.values())
REASON_LABELS = {
    "islanding": "Islanding",
    "islanding_inferred": "Islanding in a single outage",
    "pf_not_converged": "Power flow nonconvergence",
    "n2_inherited_pf_not_converged": "Power flow nonconvergence in a single outage",
    "n2_inherited_pf3_not_converged": "Three-phase power flow nonconvergence in a single outage",
    "modal_instability": "Growing Floquet mode",
    "n2_inherited_modal_instability": "Growing Floquet mode in a single outage",
    "n2_n1_unresolved": "Unresolved single outage",
    "modal_dominant_unresolved": "Inconclusive dominant mode",
    "emt_health_unresolved": "Unresolved EMT validation",
    "small_signal_error": "Small-signal analysis error",
}


def element_label(element, metadata=None):
    label = f"{TYPE_LABEL[element[0]]} {element[1]}"
    info = (metadata or {}).get(element, {})
    name = info.get('name') or info.get('code')
    return f"{name} ({label})" if name else label


def load_failure_rates(path):
    """Load optional overrides keyed by the zero-based type and index in the report."""
    rates = {}
    with Path(path).expanduser().open(newline='', encoding='utf-8-sig') as file:
        rows = csv.DictReader(file)
        if not {'type', 'index', 'failure_rate'}.issubset(rows.fieldnames or []):
            raise ValueError(f'{path}: expected CSV columns type,index,failure_rate')
        for row in rows:
            try:
                kind = (row['type'] or '').strip()
                index = int(row['index'])
                rate = float(row['failure_rate'])
            except (TypeError, ValueError) as exc:
                raise ValueError(f'{path}:{rows.line_num}: invalid failure-rate entry') from exc
            element = (kind, index)
            if kind not in TYPE_LABEL or index < 0 or not math.isfinite(rate) or rate < 0:
                raise ValueError(f'{path}:{rows.line_num}: invalid element or failure rate')
            if element in rates:
                raise ValueError(f'{path}:{rows.line_num}: duplicate element {kind} {index}')
            rates[element] = rate
    return rates


def resolve_failure_rates(elements, overrides):
    overrides = overrides or {}
    unknown = overrides.keys() - set(elements)
    if unknown:
        raise ValueError(f'Failure rates supplied for elements outside this catalogue: {sorted(unknown)}')
    if any(not math.isfinite(rate) or rate < 0 for rate in overrides.values()):
        raise ValueError('Failure rates must be finite and nonnegative')
    weights = {element: overrides.get(element, 1.0) for element in elements}
    scale = max(weights.values(), default=1.0) or 1.0
    return {element: weight / scale for element, weight in weights.items()}


def load_rows(db_file):
    """Obre només en lectura: un camí erroni no crea una BD buida."""
    with sqlite3.connect(Path(db_file).resolve().as_uri() + "?mode=ro", uri=True) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute("SELECT * FROM contingency_results ORDER BY contingency_id")]


def merge_scenario(elements, rows):
    diagnoses = [classify(row) for row in rows]
    known = {diagnosis for diagnosis, _ in diagnoses if diagnosis != "unknown"}
    if len(known) > 1:
        diagnosis, reason = "unknown", "conflicting_results"
    elif known:
        diagnosis = next(iter(known))
        reason = "+".join(sorted({r for d, r in diagnoses if d == diagnosis}))
    else:
        diagnosis = "unknown"
        reason = "+".join(sorted({r for _, r in diagnoses})) or "missing_scenario"
    return {"elements": elements, "level": len(elements), "diagnosis": diagnosis,
            "reason": reason, "source_ids": [row["contingency_id"] for row in rows]}


def prepare_scenarios(rows, n2_counting="unique"):
    """Agrupa duplicats i inclou com a desconegudes les combinacions absents.

    L'univers d'elements és el que apareix a la BD. No es poden detectar
    dispositius que no apareguin en cap definició de contingència.
    """
    if n2_counting not in ("unique", "rows"):
        raise ValueError("n2_counting ha de ser unique o rows")
    grids = {(row.get("grid_name"), row.get("grid_path")) for row in rows}
    if len(grids) > 1:
        raise ValueError("La BD conté diverses xarxes; analitza-les per separat.")
    groups = defaultdict(list)
    for row in rows:
        groups[parse_elements(row)].append(row)
    elements = sorted({e for group in groups for e in group}, key=element_key)
    scenarios = []
    for i, a in enumerate(elements):
        scenarios.append(merge_scenario((a,), groups.get((a,), [])))
        for b in elements[i + 1:]:
            pair = (a, b)
            members = groups.get(pair, [])
            if n2_counting == "unique":
                scenarios.append(merge_scenario(pair, members))
            else:
                # Mode històric: cada fila N−2 contribueix per separat.
                scenarios.extend(merge_scenario(pair, [row]) for row in members)
                scenarios.extend(merge_scenario(pair, []) for _ in range(max(0, 2 - len(members))))
    return elements, scenarios


def compute_risk_index(rows, n2_counting="unique", failure_rates=None):
    elements, scenarios = prepare_scenarios(rows, n2_counting)
    weights = resolve_failure_rates(elements, failure_rates) if failure_rates else {}
    counts = {element: {1: Counter(), 2: Counter()} for element in elements}
    weighted_n2 = {element: Counter() for element in elements} if weights else {}
    for scenario in scenarios:
        level = scenario["level"]
        diagnosis = scenario["diagnosis"]
        for element in scenario["elements"]:
            counts[element][level][diagnosis] += 1
        if weights and level == 2:
            a, b = scenario["elements"]
            weighted_n2[a][diagnosis] += weights[b]
            weighted_n2[b][diagnosis] += weights[a]

    results = {}
    for element, by_level in counts.items():
        result = {}
        for level, outcomes in by_level.items():
            total = sum(outcomes.values())
            failure = outcomes["failure"]
            unknown = outcomes["unknown"]
            known = total - unknown
            result.update({
                f"n{level}_total": total,
                f"n{level}_known": known,
                f"n{level}_failed": failure,
                f"R{level}_lower": failure / total if total else None,
                f"R{level}_upper": (failure + unknown) / total if total else None,
                f"coverage_n{level}": known / total if total else None,
            })
        total = result["n1_total"] + result["n2_total"]
        known = result["n1_known"] + result["n2_known"]
        failure = result["n1_failed"] + result["n2_failed"]
        unknown = total - known
        result.update(total=total, known=known, unknown=unknown,
                      R_lower=failure / total, R_upper=(failure + unknown) / total,
                      coverage=known / total)
        if weights:
            outcomes = weighted_n2[element]
            denominator = sum(outcomes.values())
            result["R2_weighted_lower"] = outcomes["failure"] / denominator if denominator else None
            result["R2_weighted_upper"] = (
                (outcomes["failure"] + outcomes["unknown"]) / denominator if denominator else None
            )
        results[element] = result
    return elements, results, scenarios


def save_csv(elements, results, path, metadata=None):
    metadata = metadata or {}
    columns = list(next(iter(results.values()))) if results else []
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "index", "label", "name", "code", *columns])
        writer.writeheader()
        for element in elements:
            writer.writerow(dict(results[element], type=element[0], index=element[1],
                                 label=element_label(element, metadata), **metadata.get(element, {})))


def plot_risk(elements, results, title, path, metadata=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    ordered = sorted(elements, key=lambda e: (-results[e]["R_lower"], -results[e]["R_upper"], element_key(e)))
    y = list(range(len(ordered)))
    lower1 = [results[e]["n1_failed"] / results[e]["total"] for e in ordered]
    lower2 = [results[e]["n2_failed"] / results[e]["total"] for e in ordered]
    lower = [results[e]["R_lower"] for e in ordered]
    gap = [results[e]["R_upper"] - results[e]["R_lower"] for e in ordered]
    fig, ax = plt.subplots(figsize=(11, max(3.5, 0.4 * len(ordered))))
    ax.barh(y, lower1, label="N−1 failures", color="tab:blue")
    ax.barh(y, lower2, left=lower1, label="N−2 failures", color="tab:orange")
    ax.barh(y, gap, left=lower, facecolor="none", edgecolor="gray", hatch="///",
            label="Unresolved contribution")
    ax.set_yticks(y, [f"{element_label(e, metadata)} ({results[e]['coverage']:.0%})" for e in ordered])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xlabel("Share of cases involving the component outage")
    ax.set_ylabel("Component (diagnostic coverage)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=1)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def coverage_by_level(scenarios):
    """Compta escenaris, amb precedència de l'avaluació directa sobre l'herència."""
    coverage = {}
    for level in (1, 2):
        cases = [case for case in scenarios if case["level"] == level]
        diagnoses = Counter(case["diagnosis"] for case in cases)
        failure_reasons = Counter(case["reason"] for case in cases if case["diagnosis"] == "failure")
        inherited = sum(count for reason, count in failure_reasons.items()
                        if set(reason.split("+")) <= INHERITED_REASONS)
        coverage[f"N-{level}"] = {
            "total": len(cases),
            "direct_failures": diagnoses["failure"] - inherited,
            "inherited_failures": inherited,
            "stable": diagnoses["stable"],
            "unresolved": diagnoses["unknown"],
            "missing": sum(not case["source_ids"] for case in cases),
            "coverage": (len(cases) - diagnoses["unknown"]) / len(cases) if cases else None,
            "failure_reasons": dict(failure_reasons),
            "unresolved_reasons": dict(Counter(case["reason"] for case in cases if case["diagnosis"] == "unknown")),
        }
    return coverage



def latex_text(value):
    """Escape data fields before substituting them into the LaTeX document."""
    special = {
        "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "&": r"\&",
        "_": r"\_", "$": r"\$", "#": r"\#", "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    text = normalize("NFC", " ".join(str(value).split()))
    return "".join(
        special.get(char, char) if char.isascii() or "\u00c0" <= char <= "\u00ff"
        else r"\texttt{[U+" + f"{ord(char):04X}" + "]}"
        for char in text
    )


def latex_rows(rows):
    return "\n".join(" & ".join(row) + r" \\" for row in rows)


def risk_interval(lower, upper):
    if lower is None:
        return "---"
    if lower == upper:
        return latex_text(f"{lower:.1%}")
    return latex_text(f"{lower:.1%}") + "--" + latex_text(f"{upper:.1%}")


def compile_latex(source):
    try:
        completed = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", source.name],
            cwd=source.parent, capture_output=True, text=True, errors="replace", check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Install pdfLaTeX to build the contingency risk report.") from exc
    if completed.returncode:
        error = "\n".join((completed.stdout + completed.stderr).splitlines()[-18:])
        raise RuntimeError(f"Could not compile the LaTeX risk report:\n{error}")


def check_report_latex():
    """Test the report's LaTeX packages and fonts before starting calculations."""
    preamble = REPORT_TEMPLATE.read_text(encoding="utf-8").split(r"\begin{document}", 1)[0]
    with TemporaryDirectory(prefix="risk_report_preflight_") as temp:
        source = Path(temp) / "risk_report_check.tex"
        source.write_text(preamble + r"""
\begin{document}
\textbf{Contingency risk report}\par
\texttt{risk\_report.pdf}
\end{document}
""", encoding="utf-8")
        compile_latex(source)


def save_risk_report(path, grid_name, summary, results, metadata, data_files):
    """Build the English PDF and keep its self-contained LaTeX source."""
    levels = summary["coverage_by_level"]
    outcomes = []
    grouped_reasons = defaultdict(Counter)
    for level, record in levels.items():
        counts = [f"{record[key]:,}" for key in
                  ("total", "direct_failures", "inherited_failures", "stable", "unresolved", "missing")]
        coverage = f"{record['coverage']:.1%}" if record["coverage"] is not None else "---"
        outcomes.append([level.replace("-", "--"), *counts, latex_text(coverage)])
        for reason, count in record["failure_reasons"].items():
            category = "Screened failure" if set(reason.split("+")) <= INHERITED_REASONS else "Direct failure"
            grouped_reasons[category, reason][level] += count
        for reason, count in record["unresolved_reasons"].items():
            grouped_reasons["Unresolved", reason][level] += count

    reason_rows = []
    for (category, reason), counts in sorted(grouped_reasons.items(),
                                            key=lambda item: (item[0][0], -item[1].total(), item[0][1])):
        label = " / ".join(REASON_LABELS.get(code, code.replace("_", " ").capitalize())
                           for code in reason.split("+"))
        reason_rows.append([category, latex_text(label), f"{counts['N-1']:,}", f"{counts['N-2']:,}"])
    reasons = latex_rows(reason_rows) if reason_rows else r"\multicolumn{4}{@{}l}{No failed or unresolved cases.}\\"

    ranked = sorted(results, key=lambda e: (-results[e]["R_lower"], -results[e]["R_upper"], element_key(e)))
    ranking_rows = []
    for element in ranked[:10]:
        r = results[element]
        ranking_rows.append([latex_text(element_label(element, metadata)),
                             risk_interval(r["R_lower"], r["R_upper"]),
                             risk_interval(r["R1_lower"], r["R1_upper"]),
                             risk_interval(r["R2_lower"], r["R2_upper"]),
                             latex_text(f"{r['coverage']:.1%}")])

    attention = sorted((e for e in results if results[e]["unknown"]),
                       key=lambda e: (-results[e]["unknown"], element_key(e)))
    unresolved_rows = []
    for element in attention[:5]:
        r = results[element]
        unresolved_rows.append([latex_text(element_label(element, metadata)),
                                f"{r['n1_total'] - r['n1_known']:,}",
                                f"{r['n2_total'] - r['n2_known']:,}",
                                f"{r['unknown']:,}", latex_text(f"{r['coverage']:.1%}")])
    unresolved_components = (latex_rows(unresolved_rows) if unresolved_rows else
                             r"\multicolumn{5}{@{}l}{Every component has complete diagnostic coverage.}\\")

    total = summary["assessed_cases"]
    ranking_note = f"Showing {min(10, len(ranked)):,} of {len(ranked):,} components."
    leading = results[ranked[0]]
    leaders = sum((r["R_lower"], r["R_upper"]) == (leading["R_lower"], leading["R_upper"])
                  for r in results.values())
    if leaders > 1:
        ranking_note += f" {leaders:,} components share the highest overall interval."
    screening_note = ""
    n2 = levels["N-2"]
    if n2["total"] and n2["inherited_failures"] == n2["total"]:
        screening_note = (r"\par Screening assigned all N--2 outcomes in this report. "
                          "The reported N--2 coverage reflects those inherited classifications.")
    weighting = ""
    if "weighted_n2" in summary:
        count = len(summary["weighted_n2"]["overrides"])
        weighting = (f"The CSV also includes a weighted N--2 index using {count:,} supplied component "
                     "weight overrides. Other companion outages use unit weight.")
    counting = ("each simultaneous N--2 pair once" if summary["n2_counting"] == "unique" else
                "N--2 rows in the historical row-counting mode")
    template = Template(REPORT_TEMPLATE.read_text(encoding="utf-8"))
    report = template.substitute(
        network=latex_text(grid_name), total=f"{total:,}",
        resolved=f"{total - summary['diagnoses'].get('unknown', 0):,}", components=f"{len(results):,}",
        outcomes=latex_rows(outcomes), reasons=reasons, database=latex_text(Path(summary["database"]).name),
        screening_note=screening_note,
        counting=counting, ranking=latex_rows(ranking_rows), ranking_note=ranking_note,
        unresolved_components=unresolved_components, weighting=weighting,
        **{name: latex_text(file.name) for name, file in data_files.items()},
    )

    with TemporaryDirectory(prefix="risk_report_", dir=path.parent) as temp:
        build = Path(temp)
        source = build / "risk_report.tex"
        source.write_text(report, encoding="utf-8")
        compile_latex(source)
        source.replace(path.with_suffix(".tex"))
        (build / path.name).replace(path)


def report_directory(db_file, out_dir=None):
    return Path(out_dir) if out_dir else PLOTS_DIR / "risk_analysis" / Path(db_file).resolve().stem


def run_analysis(db_file, out_dir=None, n2_counting="unique", *, failure_rates=None, grid_path=None):
    """Genera CSV, resum i gràfics de tota la BD; retorna el resum.

    Es crida al mestre després d'esperar totes les tasques. La BD s'obre
    només en lectura; els casos encara pendents es mantenen desconeguts.
    """
    db = Path(db_file).resolve()
    rows = load_rows(db)
    elements, results, scenarios = compute_risk_index(rows, n2_counting, failure_rates)
    if not rows:
        print(f"No s’han trobat contingències a {db}")
        return
    catalogue_grid = Path(rows[0]["grid_path"])
    metadata = load_element_metadata(db, rows[0]["grid_path"])
    if grid_path is not None:
        import config  # Configure the bundled engine's import path for legacy reports.
        import VeraGridEngine.api as vge

        metadata = element_metadata(vge.open_file(str(Path(grid_path).expanduser().resolve(strict=True))))
        if set(elements) - metadata.keys():
            raise ValueError('The supplied grid does not contain every element in the catalogue')
    out = report_directory(db, out_dir)
    out.mkdir(parents=True, exist_ok=True)
    prefix = "_".join(catalogue_grid.stem.split())
    data_files = {
        "index_csv": out / f"{prefix}_risk_index.csv",
        "scenarios_csv": out / f"{prefix}_scenarios.csv",
        "summary_json": out / f"{prefix}_summary.json",
    }
    save_csv(elements, results, data_files["index_csv"], metadata)
    with data_files["scenarios_csv"].open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["elements", "level", "diagnosis", "reason", "source_ids"])
        writer.writeheader()
        for scenario in scenarios:
            writer.writerow(dict(scenario, elements=" + ".join(element_label(e, metadata) for e in scenario["elements"]),
                                 source_ids=json.dumps(scenario["source_ids"])))
    counts = Counter(s["diagnosis"] for s in scenarios)
    summary = {"database": str(db), "n2_counting": n2_counting, "source_rows": len(rows),
               "row_statuses": dict(Counter(row["status"] for row in rows)),
               "row_diagnoses": dict(Counter(classify(row)[0] for row in rows)),
               "assessed_cases": len(scenarios), "diagnoses": dict(counts),
               "unknown_reasons": dict(Counter(s["reason"] for s in scenarios if s["diagnosis"] == "unknown")),
               "coverage": 1 - counts["unknown"] / len(scenarios),
               "coverage_by_level": coverage_by_level(scenarios),
               "missing_cases": sum(not s["source_ids"] for s in scenarios),
               "index": "failure_fraction_with_component_out", "stable_max_real_part": STABLE_MAX_REAL_PART,
               "elements_with_names_or_codes": sum(bool(metadata.get(e, {}).get('name') or
                                                         metadata.get(e, {}).get('code')) for e in elements),
               "scope": "Components observed in the database; missing combinations are unresolved.",
               "duplicate_policy": "N−1 cases are grouped; N−2 cases follow n2_counting. Conflicting conclusive diagnoses are unresolved. A consistent conclusive diagnosis takes precedence over unevaluated duplicates.",
               "interpretation": "Failure fraction among cases involving the component outage. Unresolved cases contribute zero to the lower bound and one to the upper bound."}
    if failure_rates:
        summary["weighted_n2"] = {
            "default_partner_weight": 1.0,
            "overrides": [{"type": e[0], "index": e[1], "failure_rate": rate}
                          for e, rate in sorted(failure_rates.items())],
        }
    data_files["summary_json"].write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    save_risk_report(out / "risk_report.pdf", catalogue_grid.name, summary, results, metadata, data_files)
    for kind, filename in (("line", "risk_lines.svg"), ("transformer", "risk_transformers.svg"),
                           ("generator", "risk_generators.svg"), (None, "risk_group.svg")):
        group = [e for e in elements if kind is None or e[0] == kind]
        if group:
            plot_risk(group, results, f"Component vulnerability and coverage (N−2: {n2_counting})",
                      out / filename, metadata)
    print(f"Files de la BD: {len(rows)}; casos analitzats (N−2: {n2_counting}): {len(scenarios)}")
    print(f"Fallada: {counts['failure']}; estables: {counts['stable']}; desconeguts: {counts['unknown']}")
    print(f"Cobertura global: {summary['coverage']:.1%}; casos absents: {summary['missing_cases']}")
    print("Fracció de fallades per element:")
    for e in elements:
        r = results[e]
        print(f"  {element_label(e, metadata):>8}: [{r['R_lower']:.2%}, {r['R_upper']:.2%}]  cobertura={r['coverage']:.1%}")
    print(f"CSV, resum i gràfics desats a {out}")

    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", help="BD de resultats (per defecte config.DB_FILE)")
    parser.add_argument("--out", help="Carpeta de sortida (per defecte outputs/plots/risk_analysis/<nom BD>)")
    parser.add_argument('--grid', help='Fitxer original de xarxa per recuperar noms i codis en BD antigues.')
    parser.add_argument('--failure-rates', help='CSV opcional de pesos relatius per al resum ponderat N−2.')
    parser.add_argument("--n2-counting", choices=("unique", "rows"), default="unique",
                        help="unique: una vegada per parella; rows: comptatge històric per files")
    args = parser.parse_args()
    if args.db is None:
        import config
        args.db = config.DB_FILE
    try:
        rates = load_failure_rates(args.failure_rates) if args.failure_rates else None
        run_analysis(args.db, args.out, args.n2_counting, failure_rates=rates, grid_path=args.grid)
    except (sqlite3.Error, ValueError, KeyError, SyntaxError, OSError) as exc:
        parser.exit(1, f"No s’ha pogut generar l’anàlisi de risc: {exc}\n")


if __name__ == "__main__":
    main()
