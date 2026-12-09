"""Avalua topologia, flux equilibrat i límits estàtics dels talls del catàleg."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sqlite3
from time import perf_counter

from contingencies.catalogue import parse_elements
from contingencies.storage import load_definitions

STATUSES = ("islanding", "pf_not_converged", "limits_exceeded",
            "pf_within_checked_limits", "unresolved")
CASE_COLUMNS = ("contingency_id", "level", "elements", "status", "islands",
                "outside_reference_mw", "pf_error", "voltage_violations",
                "new_voltage_violations", "max_voltage_violation_pu", "rated_branches",
                "overloaded_branches", "max_loading_pu", "error", "seconds")


def assess_case(row, engine, resolve_grid_path):
    grid = engine.open_file(resolve_grid_path(row["grid_path"]))
    devices = {"line": grid.lines, "generator": grid.generators,
               "transformer": grid.transformers2w}
    for kind, index in parse_elements(row):
        devices[kind][index].active = False
    return assess_grid(grid, engine)


def assess_grid(grid, engine):
    import numpy as np

    circuit = engine.compile_numerical_circuit_at(grid, t_idx=None)
    islands = circuit.split_into_islands()
    if not islands:
        raise ValueError("No active islands found")
    if len(islands) > 1:
        reference_buses = {
            int(index) for island in islands
            if any(grid.buses[int(i)].is_slack for i in island.bus_data.original_idx)
            for index in island.bus_data.original_idx
        }
        active_buses = {
            grid.buses[int(i)] for island in islands for i in island.bus_data.original_idx
        }
        reference = {grid.buses[i] for i in reference_buses}
        outside_buses = active_buses - reference
        outside = sum(max(float(load.P), 0.0) for load in grid.loads
                      if load.active and load.bus in outside_buses)
        return {"status": "islanding", "islands": len(islands),
                "outside_reference_mw": outside if reference else None}

    pf = engine.power_flow(grid)
    if not pf.converged:
        return {"status": "pf_not_converged", "islands": 1, "pf_error": float(pf.error)}

    branches = grid.get_branches(add_vsc=False, add_hvdc=False, add_switch=True)
    if len(pf.loading) != len(branches) or len(pf.voltage) != len(grid.buses):
        raise ValueError("Power-flow result sizes do not match the grid")
    voltages = [(str(bus.code), abs(v), bus.Vmin, bus.Vmax)
                for bus, v in zip(grid.buses, pf.voltage) if bus.active]
    loadings = [abs(value) for branch, value in zip(branches, pf.loading)
                if branch.active and branch.rate > 0]
    if not all(np.isfinite(v) for _, v, _, _ in voltages) or not np.isfinite(loadings).all():
        raise ValueError("Non-finite power-flow results")
    violated_buses = {code: float(max(low - v, v - high)) for code, v, low, high in voltages
                      if v < low - 1e-6 or v > high + 1e-6}
    overloaded = sum(value > 1 + 1e-6 for value in loadings)
    return {
        "status": "limits_exceeded" if violated_buses or overloaded else "pf_within_checked_limits",
        "islands": 1, "outside_reference_mw": 0.0, "pf_error": float(pf.error),
        "voltage_violations": len(violated_buses), "violated_buses": violated_buses,
        "max_voltage_violation_pu": max(violated_buses.values(), default=0.0),
        "rated_branches": len(loadings), "overloaded_branches": int(overloaded),
        "max_loading_pu": float(max(loadings)) if loadings else None,
    }


def write_elements(out, grouped):
    fields = ("type", "index", "code", "cases", *STATUSES,
              "cases_with_new_voltage_violations", "max_outside_reference_mw",
              "max_voltage_violation_pu", "max_loading_pu")
    for level in (1, 2):
        rows = [r for (k, _), r in grouped.items() if k == level]
        rows.sort(key=lambda r: (-r["islanding"], -r["max_outside_reference_mw"],
                                 -r["pf_not_converged"], -r["cases_with_new_voltage_violations"],
                                 -r["max_voltage_violation_pu"], -r["max_loading_pu"], r["type"], r["index"]))
        with (out / f"elements_n{level}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


def run_census(db_path, out, ids=None):
    """Assess a catalogue in read-only mode and write the static diagnostics."""
    from contingencies.contingency import resolve_grid_path, vge
    from contingencies.storage import load_element_metadata

    with sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True) as db:
        catalogue_ids = [r[0] for r in db.execute(
            "SELECT contingency_id FROM contingency_results WHERE level IN (1, 2) ORDER BY contingency_id")]
    if ids is None:
        ids = catalogue_ids
    rows = load_definitions(db_path, ids)
    grids = {row["grid_path"] for row in rows}
    if not rows or len(grids) != 1:
        raise ValueError("Select contingencies from exactly one network.")
    path = grids.pop()
    metadata = load_element_metadata(db_path, path)
    baseline = assess_grid(vge.open_file(resolve_grid_path(path)), vge)
    baseline_violations = baseline.get("violated_buses")
    out.mkdir(parents=True, exist_ok=True)
    summaries = {1: Counter(), 2: Counter()}
    grouped = {}
    batch_start = perf_counter()
    with (out / "cases.csv").open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CASE_COLUMNS)
        writer.writeheader()
        for position, row in enumerate(rows, 1):
            start = perf_counter()
            elements = parse_elements(row)
            level = row["level"]
            label = lambda e: metadata.get(e, {}).get("code") or f"{e[0]}:{e[1]}"
            try:
                result = assess_case(row, vge, resolve_grid_path)
            except Exception as exc:
                result = {"status": "unresolved", "error": f"{type(exc).__name__}: {exc}"}
            status = result["status"]
            violations = result.pop("violated_buses", None)
            if baseline_violations is not None and violations is not None:
                result["new_voltage_violations"] = len(violations.keys() - baseline_violations.keys())
            writer.writerow(dict(result, contingency_id=row["contingency_id"], level=level,
                                 elements=" + ".join(map(label, elements)), seconds=perf_counter() - start))
            summaries[level][status] += 1
            for element in elements:
                record = grouped.setdefault((level, element), {
                    "type": element[0], "index": element[1], "code": label(element),
                    "cases": 0, "max_outside_reference_mw": 0.0, "max_loading_pu": 0.0,
                    "max_voltage_violation_pu": 0.0, "cases_with_new_voltage_violations": 0,
                    **dict.fromkeys(STATUSES, 0),
                })
                record["cases"] += 1
                record[status] += 1
                record["cases_with_new_voltage_violations"] += bool(result.get("new_voltage_violations"))
                for source, target in (("outside_reference_mw", "max_outside_reference_mw"),
                                       ("max_voltage_violation_pu", "max_voltage_violation_pu"),
                                       ("max_loading_pu", "max_loading_pu")):
                    value = result.get(source)
                    if value is not None:
                        record[target] = max(record[target], value)
            if position % 256 == 0:
                file.flush()
                print(f"{position}/{len(rows)} casos desats", flush=True)
    write_elements(out, grouped)
    summary = {"complete_catalogue": len(ids) == len(catalogue_ids) and set(ids) == set(catalogue_ids),
               "cases": len(rows), "base": baseline, "N-1": dict(summaries[1]), "N-2": dict(summaries[2]),
               "seconds": perf_counter() - batch_start,
               "checks": ["islands", "balanced_power_flow", "voltage_limits", "branch_ratings"]}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--ids", help="Llista separada per comes per fer una prova parcial.")
    args = parser.parse_args()
    try:
        ids = list(map(int, args.ids.split(","))) if args.ids else None
        run_census(args.db, args.out, ids)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
