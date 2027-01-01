"""Validate the balanced IEEE 118 scaling runs and summarize their measured times."""

import argparse
from collections import Counter
import csv
from itertools import combinations
import json
from math import comb, isclose, isfinite
from pathlib import Path
import subprocess

from validation.benchmark_report import slurm_accounting

NODE_COUNTS = (1, 2, 4, 8, 16)
ELEMENT_COUNT = 239
MODE_TOLERANCE = 1e-6
RESOLVED = {"growing_mode", "no_growing_mode_in_reported_spectrum"}
TIMES = ("slurm_elapsed_s", "study_s", "n1_s", "n2_s")
SETTINGS = ("case", "frequency_hz", "steps_per_period", "machine_base", "solver",
            "growth_limit_per_s", "eigenpair_residual_limit")


def read_cases(directory, level, summary):
    cases = {}
    static_counts, modal_counts = Counter(), Counter()
    with (directory / f"n{level}.jsonl").open() as source:
        for line in source:
            record = json.loads(line)
            key = tuple(sorted(tuple(element) for element in record["elements"]))
            if len(key) != level or len(set(key)) != level or key in cases:
                raise ValueError(f"Invalid or duplicate N-{level} case: {key}")
            static = record["static"]
            modal = record.get("modal", {})
            modal_status = modal.get("status", "not_run")
            eligible = static["status"] in {"limits_exceeded", "pf_within_checked_limits"}
            if bool(modal) != (level == 1 and eligible):
                raise ValueError(f"Unexpected modal coverage for {key}")
            if modal_status in RESOLVED:
                residuals = modal["residuals"]
                exponents = modal["exponents"]
                if (not modal["periodic"] or not 0 <= modal["closure"] <= 1e-4
                        or len(residuals) != 6 or len(exponents) != 6
                        or not all(0 <= r <= summary["eigenpair_residual_limit"] for r in residuals)
                        or not all(isfinite(x) for exponent in exponents for x in exponent)):
                    raise ValueError(f"Invalid modal solution for {key}")
            static_counts[static["status"]] += 1
            modal_counts[modal_status] += 1
            cases[key] = record
    phase = summary[f"n{level}"]
    if (len(cases) != comb(ELEMENT_COUNT, level) or phase["cases"] != len(cases)
            or phase["static"] != static_counts or phase["modal"] != modal_counts):
        raise ValueError(f"N-{level} case counts disagree with the expected total or summary")
    return cases


def same_modes(first, second):
    """Match the reported spectrum within tolerance, allowing conjugate choices."""
    if not first:
        return not second
    real, imag = first[0]
    return any(
        abs(complex(real - other_real, abs(imag) - abs(other_imag))) <= MODE_TOLERANCE
        and same_modes(first[1:], second[:index] + second[index + 1:])
        for index, (other_real, other_imag) in enumerate(second)
    )


def matches(first, second):
    """Compare diagnoses and physical quantities independently of timings."""
    exclusions = {"pf_error", "violated_buses", "max_loading_pu", "max_voltage_violation_pu"}
    for key in first.keys() | second.keys():
        if key == "pf_error":
            continue
        a, b = first.get(key), second.get(key)
        if key == "violated_buses":
            if a is None or b is None:
                if a != b:
                    return False
            elif a.keys() != b.keys() or any(
                not isclose(value, b[bus], rel_tol=0, abs_tol=1e-6) for bus, value in a.items()
            ):
                return False
        elif key in exclusions and a is not None and b is not None:
            if not isclose(a, b, rel_tol=0, abs_tol=1e-6):
                return False
        elif a != b:
            return False
    return True


def compare(reference, candidate):
    for before, after in zip(reference, candidate):
        if before.keys() != after.keys():
            raise ValueError("Contingency catalogues differ")
        for key, first in before.items():
            second = after[key]
            if not matches(first["static"], second["static"]):
                raise ValueError(f"Static diagnoses or measurements differ for {key}")
            a, b = first.get("modal", {}), second.get("modal", {})
            if a.get("status") != b.get("status"):
                raise ValueError(f"Modal diagnoses differ for {key}")
            if a.get("status") in RESOLVED and not same_modes(a["exponents"], b["exponents"]):
                raise ValueError(f"Modal spectra differ by more than {MODE_TOLERANCE:g} s^-1 for {key}")


def summarize(manifest):
    with manifest.open(newline="") as stream:
        entries = [row for row in csv.DictReader(stream, delimiter="\t") if row["scope"] == "scaling"]
    entries.sort(key=lambda row: int(row["nodes"]))
    jobs = [row["job_id"] for row in entries]
    if (tuple(int(row["nodes"]) for row in entries) != NODE_COUNTS
            or len(set(jobs)) != len(jobs) or not all(job.isdecimal() for job in jobs)):
        raise ValueError("Expected a distinct job for each of 1, 2, 4, 8 and 16 nodes")
    accounting = slurm_accounting(jobs)
    runs, reference, reference_summary = [], None, None
    for entry in entries:
        job, nodes = entry["job_id"], int(entry["nodes"])
        state, elapsed, allocated, exit_code = accounting.get(job, ("UNAVAILABLE", 0, 0, ""))
        row = dict(job_id=job, nodes=nodes, state=state, exit_code=exit_code,
                   slurm_elapsed_s=elapsed, node_hours=allocated * elapsed / 3600, verified=False)
        runs.append(row)
        if state != "COMPLETED":
            continue
        try:
            if exit_code != "0:0" or allocated != nodes or elapsed <= 0:
                raise ValueError("Unexpected Slurm exit code, node count or elapsed time")
            directory = manifest.parent / entry["output"]
            summary = json.loads((directory / "summary.json").read_text())
            n1, n2 = (read_cases(directory, level, summary) for level in (1, 2))
            if n2.keys() != set(combinations(sorted(key[0] for key in n1), 2)):
                raise ValueError("N-2 rows are not the complete set of pairs from the N-1 catalogue")
            row.update(study_s=summary["seconds"], n1_s=summary["n1"]["seconds"],
                       n2_s=summary["n2"]["seconds"])
            if not all(isfinite(row[key]) and row[key] > 0 for key in TIMES):
                raise ValueError("Missing or invalid measured duration")
            if reference is not None:
                if (any(summary[key] != reference_summary[key] for key in SETTINGS)
                        or not matches(reference_summary["baseline"], summary["baseline"])):
                    raise ValueError("Study settings or base-case results differ")
                compare(reference, (n1, n2))
            else:
                reference, reference_summary = (n1, n2), summary
            row.update(verified=True, n1_static=summary["n1"]["static"],
                       n1_modal=summary["n1"]["modal"], n2_static=summary["n2"]["static"])
        except (KeyError, OSError, TypeError, ValueError) as exc:
            row["validation_error"] = str(exc)
    if runs[0]["verified"]:
        for row in runs:
            if row["verified"]:
                row["speedup_vs_one_node"] = {key: runs[0][key] / row[key] for key in TIMES}
                row["efficiency_vs_one_node"] = {
                    key: speedup / row["nodes"] for key, speedup in row["speedup_vs_one_node"].items()
                }
    return {"complete": all(row["verified"] for row in runs), "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(summarize(args.manifest), indent=2, allow_nan=False))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(getattr(exc, "stderr", None) or str(exc))


if __name__ == "__main__":
    main()
