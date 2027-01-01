"""Summarize PyCOMPSs benchmark runs using the ordered submitted IDs."""

import argparse
import csv
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import re
import sqlite3
import subprocess
from statistics import median

from contingencies.result_diagnostics import classify, parse_eigenvalues
from contingencies.storage import DEFINITION_COLUMNS, RESULT_COLUMNS, load_definitions


def summarize(database, log, ids):
    definitions = load_definitions(database, ids)
    committed = 0
    process = None
    modal = {}
    for raw in Path(log).read_text(errors='replace').splitlines():
        line = raw.strip()
        if match := re.fullmatch(r'Committed (\d+)/(\d+) contingency results\.', line):
            count, total = map(int, match.groups())
            if total != len(ids) or not committed < count <= total:
                raise ValueError(f'Unexpected commit record in {log}: {line}')
            committed = count
        elif line.startswith('PROCESS_PERFORMANCE '):
            if process is not None:
                raise ValueError(f'Expected the log of a single run: {log}')
            process = json.loads(line.removeprefix('PROCESS_PERFORMANCE '))
        elif line.startswith('DOMINANT_MODE_PERFORMANCE '):
            metrics = json.loads(line.removeprefix('DOMINANT_MODE_PERFORMANCE '))
            cid = metrics.pop('contingency_id')
            if cid not in ids or cid in modal:
                raise ValueError(f'Unexpected modal record for ID {cid} in {log}')
            modal[cid] = metrics

    if process and (process['selected'] != len(ids) or not committed <= process['committed'] <= len(ids)):
        raise ValueError(f'Process summary disagrees with commit records in {log}')
    if process:
        committed = process['committed']
    confirmed = ids[:committed]
    rows = {}
    if confirmed:
        uri = Path(database).resolve().as_uri() + '?mode=ro'
        with sqlite3.connect(uri, uri=True) as db:
            db.row_factory = sqlite3.Row
            columns = ','.join(('contingency_id', *RESULT_COLUMNS))
            for start in range(0, len(confirmed), 900):
                chunk = confirmed[start:start + 900]
                placeholders = ','.join('?' for _ in chunk)
                select = f'SELECT {columns} FROM contingency_results WHERE contingency_id IN ({placeholders})'
                rows.update((row['contingency_id'], dict(row)) for row in db.execute(select, chunk))

    cases = []
    for cid in confirmed:
        row = rows[cid]
        diagnosis, reason = classify(row)
        try:
            modes = parse_eigenvalues(row['eigenvalues']) or []
        except ValueError:
            modes = []
        cases.append({'id': cid, 'status': row['status'], 'diagnosis': diagnosis, 'reason': reason,
                      'seconds': row['execution_time'], 'modes': [[z.real, z.imag] for z in modes],
                      'error': row['error_message'], 'modal_performance': modal.get(cid)})
    diagnosed = sum(case['diagnosis'] != 'unknown' for case in cases)
    measured = [case['seconds'] for case in cases if case['seconds'] is not None]
    return {'db': str(database), 'log': str(log), 'ids': ids,
            'definitions': [tuple(row[key] for key in DEFINITION_COLUMNS) for row in definitions],
            'complete': bool(process and process['completed'] and committed == len(ids)),
            'committed': committed, 'pending_ids': ids[committed:],
            'coverage': diagnosed / len(ids), 'diagnoses': dict(Counter(case['diagnosis'] for case in cases)),
            'median_case_s': median(measured) if measured else None, 'process': process, 'cases': cases}


def compare(reference, candidate):
    if reference['definitions'] != candidate['definitions']:
        raise ValueError('Contingency definitions differ between runs')
    differences = []
    for before, after in zip(reference['cases'], candidate['cases']):
        first = [complex(*z) for z in before['modes']]
        second = [complex(*z) for z in after['modes']]
        distance = None
        if len(first) == len(second) == 1:
            distance = min(abs(first[0] - second[0]), abs(first[0] - second[0].conjugate()))
        differences.append({'id': before['id'], 'diagnosis_matches': before['diagnosis'] == after['diagnosis'],
                            'reason_matches': before['reason'] == after['reason'],
                            'mode_counts': [len(first), len(second)], 'single_mode_distance_per_s': distance})
    return {'reference_log': reference['log'], 'candidate_log': candidate['log'],
            'both_complete': reference['complete'] and candidate['complete'], 'case_comparisons': differences}


def parse_ids(value):
    ids = [int(value) for value in value.split(',')]
    if any(cid < 1 for cid in ids) or len(ids) != len(set(ids)):
        raise ValueError('IDs must be positive and unique')
    return ids


def slurm_accounting(jobs):
    result = subprocess.run(
        ['sacct', '-nXP', '-j', ','.join(jobs), '-o', 'JobID,State,ElapsedRaw,NNodes,ExitCode'],
        check=True, capture_output=True, text=True,
    )
    accounting = {}
    for line in result.stdout.splitlines():
        job, state, elapsed, nodes, exit_code = line.split('|')
        accounting[job] = (state, int(elapsed or 0), int(nodes or 0), exit_code)
    return accounting


def summarize_manifest(manifest):
    root = manifest.parent
    ids = parse_ids((root / 'ids.txt').read_text())
    with manifest.open(newline='') as source:
        entries = list(csv.DictReader(source, delimiter='\t'))
    jobs = [entry['job_id'] for entry in entries]
    if not jobs or any(not job.isdecimal() for job in jobs) or len(set(jobs)) != len(jobs):
        raise ValueError('Manifest must contain unique Slurm job IDs')
    accounting = slurm_accounting(jobs)

    runs = []
    reference = None
    samples = {}
    max_distance = 0.0
    for entry in entries:
        job = entry['job_id']
        state, elapsed, allocated_nodes, exit_code = accounting.get(job, ('UNAVAILABLE', 0, 0, ''))
        nodes = int(entry['nodes'])
        row = dict(entry, state=state, slurm_elapsed_s=elapsed, exit_code=exit_code,
                   allocated_node_hours=allocated_nodes * elapsed / 3600, accepted=False)
        runs.append(row)
        if state != 'COMPLETED':
            continue
        if exit_code != '0:0' or allocated_nodes != nodes or elapsed <= 0:
            row['validation_error'] = 'Unexpected Slurm exit code, node count or elapsed time'
            continue
        directory = root / entry['run_dir']
        try:
            run = summarize(directory / 'results.db', directory / f'compss-{job}.out', ids)
            row['committed'] = run['committed']
            if not run['complete'] or run['diagnoses'] != {'failure': len(ids)}:
                raise ValueError('Expected a complete run with a growing mode for every case')
            processing_s = run['process']['processing_total_s']
            if not isfinite(processing_s) or processing_s <= 0:
                raise ValueError('Processing time must be finite and positive')
            for case in run['cases']:
                modal = case['modal_performance']
                if (case['reason'] != 'modal_instability' or len(case['modes']) != 1
                        or not modal or not 0 <= modal['relative_residual'] <= 1e-8
                        or not 0 <= modal['cycle_closure'] <= 1e-4):
                    raise ValueError(f"Modal validation failed for case {case['id']}")
            if reference is not None:
                comparisons = compare(reference, run)['case_comparisons']
                for case in comparisons:
                    distance = case['single_mode_distance_per_s']
                    if not case['diagnosis_matches'] or not case['reason_matches'] or not distance <= 1e-6:
                        raise ValueError(f"Modal results disagree for case {case['id']}")
                row['max_exponent_distance_per_s'] = max(
                    case['single_mode_distance_per_s'] for case in comparisons
                )
                max_distance = max(max_distance, row['max_exponent_distance_per_s'])
            else:
                reference = run
        except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
            row['validation_error'] = str(exc)
            continue
        row['processing_s'] = processing_s
        row['accepted'] = True
        samples.setdefault(nodes, []).append(row)

    complete = all(row['accepted'] for row in runs)
    groups = {}
    for nodes, group in sorted(samples.items()):
        groups[nodes] = {'accepted': len(group)}
        for key in ('processing_s', 'slurm_elapsed_s', 'allocated_node_hours'):
            values = [row[key] for row in group]
            groups[nodes][key] = dict(min=min(values), median=median(values), max=max(values))
    if complete and 1 in groups:
        baseline = groups[1]['processing_s']['median']
        for nodes, group in groups.items():
            group['speedup'] = baseline / group['processing_s']['median']
            group['efficiency'] = group['speedup'] / nodes
    return dict(cases_per_run=len(ids), complete=complete, runs=runs,
                groups=groups, max_exponent_distance_per_s=max_distance if complete else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, help='Summarize repeated growing-mode runs using jobs.tsv, ids.txt and Slurm.')
    parser.add_argument('--ids', help='Comma-separated IDs in the original submission order.')
    parser.add_argument('--run', nargs=2, action='append', metavar=('DATABASE', 'LOG'))
    args = parser.parse_args()
    try:
        if args.manifest:
            if args.ids or args.run:
                parser.error('--manifest cannot be combined with --ids or --run')
            print(json.dumps(summarize_manifest(args.manifest), indent=2, allow_nan=False))
            return
        if not args.ids or not args.run:
            parser.error('provide --manifest or both --ids and --run')
        ids = parse_ids(args.ids)
        runs = [summarize(db, log, ids) for db, log in args.run]
        comparisons = [compare(runs[0], candidate) for candidate in runs[1:]]
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        parser.error(exc.stderr.strip() or str(exc))
    for run in runs:
        del run['definitions']
    print(json.dumps({'runs': runs, 'comparisons': comparisons}, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
