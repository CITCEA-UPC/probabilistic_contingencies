"""Write the balanced IEEE 118-bus NREL cases to their own files and check them.

Creates in ``cases/``:

* ``IEEE118busNREL_balanced_REE.raw`` / ``.veragrid``: REE parent dispatch,
  added units at 0 MW, all generator buses PV, slack 65.
* ``IEEE118busNREL_balanced_prorata.raw`` / ``.veragrid``: every unit at the
  same P/MBASE, all generator buses PV, slack 69.

Each written RAW file is reloaded and solved to confirm it reproduces the
in-memory operating point.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

from case_builder import build_pf_options, load_case, summarize_power_flow
import VeraGridEngine.api as vge
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults

CASES_DIR: Path = Path(__file__).resolve().parent / "cases"
EXPORTS: Dict[str, str] = {
    "nrel_ree_dispatch": "IEEE118busNREL_balanced_REE",
    "nrel_rebalanced": "IEEE118busNREL_balanced_prorata",
}


def export_case(case_name: str, stem: str) -> None:
    """Save one case as RAW and VeraGrid files, then reload the RAW and solve it.

    :param case_name: Case name understood by ``load_case``.
    :param stem: Output file name without extension.
    :return: None.
    """
    grid: MultiCircuit = load_case(case_name)
    before: PowerFlowResults = vge.power_flow(grid, build_pf_options(control_q=True))
    print(summarize_power_flow(f"{stem} (in memory)", grid, before).to_text())
    for suffix in (".raw", ".veragrid"):
        vge.save_file(grid, str(CASES_DIR / f"{stem}{suffix}"))
    reloaded: MultiCircuit = vge.open_file(str(CASES_DIR / f"{stem}.raw"))
    after: PowerFlowResults = vge.power_flow(reloaded, build_pf_options(control_q=True))
    print(summarize_power_flow(f"{stem}.raw (reloaded), fBase={reloaded.fBase}", reloaded, after).to_text())


def main() -> None:
    """Export every balanced case.

    :return: None.
    """
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    for case_name, stem in EXPORTS.items():
        export_case(case_name, stem)


if __name__ == "__main__":
    main()
