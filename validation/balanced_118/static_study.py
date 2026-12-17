"""Balanced power flow and static N-1 census for the IEEE 118-bus study cases.

Usage::

    python static_study.py                       # base-case PF of every case
    python static_study.py --n1 nrel_ree_dispatch  # plus a static N-1 census

Outputs go to ``results/``: ``base_cases.txt`` and ``n1_static_<case>.csv``.
No EMT is run here.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from case_builder import (
    CASE_NAMES,
    PowerFlowSummary,
    build_pf_options,
    load_case,
    summarize_power_flow,
)
import VeraGridEngine.api as vge
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults

RESULTS_DIR: Path = Path(__file__).resolve().parent / "results"
VOLTAGE_LOW: float = 0.94
VOLTAGE_HIGH: float = 1.06


def element_catalogue(grid: MultiCircuit) -> List[Tuple[str, int, str]]:
    """List every outage candidate as (kind, index, name).

    :param grid: Circuit.
    :return: Lines, transformers and generators, in that order.
    """
    catalogue: List[Tuple[str, int, str]] = list()
    for index, line in enumerate(grid.lines):
        catalogue.append(("line", index, line.name))
    for index, transformer in enumerate(grid.transformers2w):
        catalogue.append(("transformer", index, transformer.name))
    for index, generator in enumerate(grid.generators):
        catalogue.append(("generator", index, generator.name))
    return catalogue


def set_element_active(grid: MultiCircuit, kind: str, index: int, active: bool) -> None:
    """Switch one catalogue element in or out of service.

    :param grid: Circuit to modify in place.
    :param kind: ``line``, ``transformer`` or ``generator``.
    :param index: Position in its device list.
    :param active: New state.
    :return: None.
    """
    if kind == "line":
        grid.lines[index].active = active
    elif kind == "transformer":
        grid.transformers2w[index].active = active
    elif kind == "generator":
        grid.generators[index].active = active
    else:
        raise ValueError(f"Unknown element kind {kind}")


def island_count(grid: MultiCircuit) -> int:
    """Return the number of electrical islands.

    :param grid: Circuit.
    :return: Island count.
    """
    numerical_circuit = vge.compile_numerical_circuit_at(grid, t_idx=None)
    islands = numerical_circuit.split_into_islands()
    return len(islands)


def run_base_cases() -> Dict[str, PowerFlowSummary]:
    """Solve the balanced PF of every case, with and without Q limits.

    :return: Summary per case label.
    """
    summaries: Dict[str, PowerFlowSummary] = dict()
    for case_name in CASE_NAMES:
        for control_q in (False, True):
            grid: MultiCircuit = load_case(case_name)
            results: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=control_q))
            label: str = f"{case_name} (Q limits {'on' if control_q else 'off'})"
            summary: PowerFlowSummary = summarize_power_flow(label, grid, results)
            summaries[label] = summary
            print(summary.to_text(), flush=True)
    return summaries


def run_static_n1(case_name: str) -> Path:
    """Static N-1 census: islanding, PF convergence, voltages, loading, slack Q.

    Q limits are off, as in the paper's census, so that reactive overload of
    the slack shows up as a number instead of a PV/PQ switch.

    :param case_name: One of ``CASE_NAMES``.
    :return: Path of the written CSV.
    """
    grid: MultiCircuit = load_case(case_name)
    catalogue: List[Tuple[str, int, str]] = element_catalogue(grid)
    output: Path = RESULTS_DIR / f"n1_static_{case_name}.csv"
    header: List[str] = ["kind", "index", "name", "islands", "converged", "vm_min", "vm_max",
                         "n_voltage_violations", "max_flow_mva",
                         "slack_p_mw", "slack_q_mvar", "slack_qmax_mvar", "n_q_violations"]
    with output.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for kind, index, name in catalogue:
            set_element_active(grid, kind, index, False)
            islands: int = island_count(grid)
            row: List[object] = [kind, index, name, islands]
            if islands > 1:
                row.extend([False] + [""] * (len(header) - 5))
            else:
                results: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=False))
                converged: bool = bool(results.converged)
                if converged:
                    summary: PowerFlowSummary = summarize_power_flow(name, grid, results)
                    vm: np.ndarray = np.abs(np.asarray(results.voltage))
                    n_voltage: int = int(np.count_nonzero((vm < VOLTAGE_LOW) | (vm > VOLTAGE_HIGH)))
                    row.extend([True, f"{summary.vm_min:.4f}", f"{summary.vm_max:.4f}", n_voltage,
                                f"{summary.max_loading:.1f}",
                                f"{summary.slack_p_mw:.1f}", f"{summary.slack_q_mvar:.1f}",
                                f"{summary.slack_qmax_mvar:.1f}", len(summary.q_violations)])
                else:
                    row.extend([False] + [""] * (len(header) - 5))
            writer.writerow(row)
            set_element_active(grid, kind, index, True)
    print(f"Static N-1 for {case_name}: {len(catalogue)} outages -> {output}", flush=True)
    return output


def main() -> None:
    """Parse arguments and run the requested static studies.

    :return: None.
    """
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n1", nargs="*", default=list(), choices=CASE_NAMES,
                        help="Cases for which to run the static N-1 census")
    args = parser.parse_args()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    summaries: Dict[str, PowerFlowSummary] = run_base_cases()
    text_path: Path = RESULTS_DIR / "base_cases.txt"
    with text_path.open("w") as handle:
        for summary in summaries.values():
            handle.write(summary.to_text() + "\n")
            if summary.q_violations:
                handle.write(f"  Q violations: {summary.q_violations}\n")
            else:
                pass
    for case_name in args.n1:
        run_static_n1(case_name)


if __name__ == "__main__":
    main()
