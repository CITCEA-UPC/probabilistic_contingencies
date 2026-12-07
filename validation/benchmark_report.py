"""Summarize PyCOMPSs benchmark runs using the ordered submitted IDs."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sqlite3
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ids', required=True, help='Comma-separated IDs in the original submission order.')
    parser.add_argument('--run', nargs=2, action='append', required=True, metavar=('DATABASE', 'LOG'))
    args = parser.parse_args()
    try:
        ids = [int(value) for value in args.ids.split(',')]
        if any(cid < 1 for cid in ids) or len(ids) != len(set(ids)):
            raise ValueError('IDs must be positive and unique')
        runs = [summarize(db, log, ids) for db, log in args.run]
        comparisons = [compare(runs[0], candidate) for candidate in runs[1:]]
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
    for run in runs:
        del run['definitions']
    print(json.dumps({'runs': runs, 'comparisons': comparisons}, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
