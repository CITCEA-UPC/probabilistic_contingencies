"""
main.py — punt d'entrada del pipeline de contingències amb PyCOMPSs.

Modes d'ús:

  1. PIPELINE COMPLET (sense flags, comportament per defecte): genera la base
     de dades (preprocess) i tot seguit processa totes les contingències
     'pending' en paral·lel. Si ``config.CLEAR_DB_ON_START`` és True, esborra
     la BD existent abans de regenerar-la.

  2. PREPROCESS (flag ``--preprocess``): NOMÉS genera la base de dades i surt
     (no llança cap tasca). Útil per generar-la en un pas separat.

  3. PROCESS (flags ``--ids`` / ``--all`` / ``--pending``): processa una
     selecció de contingències sense regenerar la base de dades (assumeix que
     ja existeix).

El mestre carrega les definicions i les envia a les ``@task``. Els workers
només calculen: no llegeixen ni escriuen SQLite. El mestre espera els
resultats (``compss_wait_on``) per lots i els desa en transaccions amb
``contingencies.storage``. ``--batch-size`` controla quants resultats es
desen a cada lot (per defecte 256), sense limitar la concurrència de tasques.
Els lots confirmats es conserven si l'execució s'interromp. Després del
càlcul, imprimeix un resum i genera els informes de risc
de tota la BD (CSV, JSON i gràfics, amb N−2 úniques). ``--skip-risk`` omet
aquests informes; ``--preprocess`` continua generant només la BD.
Amb ``--ids``, l’informe inclou també la resta de la BD i la seva cobertura.
Si no queden tasques pendents, es regeneren igualment els informes.

Selecció de contingències per al PROCESS (per ordre de prioritat):

    --ids 1,2,3   →  només les contingències indicades
    --all         →  TOTES (reprocessa també les ja calculades)
    --pending     →  només les que tenen status='pending'

Ús:
    python main.py                     # pipeline complet: genera la BD + processa tot
    python main.py --preprocess        # només genera la BD
    python main.py --pending           # només processa les 'pending'
    python main.py --all               # reprocessa TOTES (sense regenerar)
    python main.py --ids 1,2,3         # calcula aquests IDs i informa de tota la BD
    python main.py --ids 13 --skip-risk # depura un cas sense generar informes
    python main.py --pending --risk-out outputs/plots/prova # selecciona la carpeta d’informes

En local (sense PyCOMPSs instal·lat) s'importa el paquet ``contingencies.pycompss_dummies``,
que executa les ``@task`` en sèrie; al BSC es fa servir PyCOMPSs real i les
tasques es distribueixen en paral·lel pels nodes/cores.
"""

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import mkdtemp
from time import perf_counter

# local_exec.sh força els dummies per depurar en un únic procés, fins i tot
# si PyCOMPSs està instal·lat. Al BSC es mantenen els imports del runtime real.
if os.environ.get("CONTINGENCIES_LOCAL") == "1":
    from contingencies.pycompss_dummies.task import task
    from contingencies.pycompss_dummies.api import compss_wait_on, compss_delete_object
    from contingencies.pycompss_dummies.constraint import constraint
else:
    try:
        from pycompss.api.task import task
        from pycompss.api.api import compss_wait_on, compss_delete_object
        from pycompss.api.constraint import constraint
    except ImportError:
        from contingencies.pycompss_dummies.task import task
        from contingencies.pycompss_dummies.api import compss_wait_on, compss_delete_object
        from contingencies.pycompss_dummies.constraint import constraint

import config
from contingencies import contingency, storage
from contingencies.catalogue import element_metadata, iter_contingencies, parse_elements
from contingencies.result_diagnostics import INFERRED_ISLANDING, INHERITED_FAILURES, UNRESOLVED_N1, classify

# config.py ja injecta VeraGrid_TenSyGrid/src a sys.path.
import VeraGridEngine.api as vge


# =============================================================================
# PREPROCESS — generació de la base de dades de contingències
# =============================================================================

# Esquema de la taula de resultats: les columnes de definició les omple el
# preprocess; les de resultat les omple contingency.py en processar cada
# contingència. Vegeu docs/buses_aislados_emt.md.
RESULT_COLUMNS = [
    ("contingency_id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
    ("grid_name", "TEXT"),
    ("grid_path", "TEXT NOT NULL"),
    ("lines", "TEXT"),
    ("generators", "TEXT"),
    ("transformers", "TEXT"),
    ("level", "INTEGER"),
    ("errors", "BOOLEAN"),
    ("powerflow_converged", "BOOLEAN"),
    ("stable", "BOOLEAN"),
    ("islands", "BOOLEAN"),
    ("execution_time", "REAL"),
    ("calculated", "BOOLEAN DEFAULT FALSE"),
    ("isolated_buses", "TEXT"),
    ("n_islands", "INTEGER"),
    ("status", "TEXT"),
    ("error_message", "TEXT"),
    ("eigenvalues", "TEXT"),
    ("opf_needed", "BOOLEAN"),
    ("opf_converged", "BOOLEAN"),
]


def ensure_schema(conn):
    """
    Crea la taula 'contingency_results' si no existeix i hi afegeix les
    columnes que faltin (migració lleugera per a bases de dades antigues).
    """
    columns_sql = ",\n".join(f"    {name} {decl}" for name, decl in RESULT_COLUMNS)
    conn.execute(f"CREATE TABLE IF NOT EXISTS contingency_results (\n{columns_sql}\n)")

    existing = {row[1] for row in conn.execute("PRAGMA table_info(contingency_results)")}
    for name, decl in RESULT_COLUMNS:
        if name not in existing and "PRIMARY KEY" not in decl:
            conn.execute(f"ALTER TABLE contingency_results ADD COLUMN {name} {decl}")
    conn.commit()


def check_database_and_tables():
    """
    Crea la base de dades i la taula 'contingency_results' si no existeixen.

    Returns:
        sqlite3.Connection: Connexió oberta sobre la base de dades.
    """
    os.makedirs(os.path.dirname(config.DB_FILE), exist_ok=True)
    if not os.path.exists(config.DB_FILE):
        print("Creating results.db...")
        with open(config.DB_FILE, "w") as f:
            f.write("")

    conn = sqlite3.connect(config.DB_FILE)
    ensure_schema(conn)
    return conn


def save_contingency(conn, name, path, lines, generators, transformers, level):
    """
    Desa la definició d'una contingència a la base de dades.

    Només insereix la definició (elements desconnectats i nivell) amb
    'status= 'pending''; les columnes de resultat les omple
    contingency.process_contingency en processar-la.
    """
    print(
        f"Saving contingency: {name} - Level {level} - Lines: {lines} - "
        f"Generators: {generators} - Transformers: {transformers}"
    )
    # Desa el camí RELATIU al ROOT del repo, perquè la BD sigui portable entre
    # màquines (local, BSC, etc.). contingency.resolve_grid_path el reconverteix.
    relative_path = os.path.relpath(path, config.ROOT)
    conn.execute(
        """
        INSERT INTO contingency_results
            (grid_name, grid_path, lines, generators, transformers, level, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, relative_path, str(lines), str(generators), str(transformers), level,
         "pending"),
    )


def run_preprocess():
    """
    Genera (o regenera) la base de dades de contingències.

    Enumera les contingències N-1 i N-2 úniques del grid de config.py i les
    insereix amb status='pending'. Si config.CLEAR_DB_ON_START és True, esborra
    la BD existent abans de començar.
    """
    if getattr(config, "CLEAR_DB_ON_START", False) and os.path.exists(config.DB_FILE):
        os.remove(config.DB_FILE)
        print("Deleted existing database (CLEAR_DB_ON_START = True).")

    conn = check_database_and_tables()
    grid = vge.open_file(config.GRID_PATH)
    storage.save_element_metadata(conn, os.path.relpath(config.GRID_PATH, config.ROOT), element_metadata(grid))
    print(f"Number of lines: {len(grid.lines)}")
    print(f"Number of generators: {len(grid.generators)}")
    print(f"Number of transformers: {len(grid.transformers2w) + len(grid.transformers3w)}")
    print(f"Number of loads: {len(grid.loads)}")

    def save(lines, generators, transformers, level):
        save_contingency(conn, config.GRID_NAME, config.GRID_PATH,
                         lines, generators, transformers, level)

    # Cada desconnexió final es genera una sola vegada. Els IDs pertanyen
    # a aquesta BD: les BD anteriors es poden reprendre sense regenerar-les.
    for lines, generators, transformers, level in iter_contingencies(
        len(grid.lines), len(grid.generators), len(grid.transformers2w)
    ):
        save(lines, generators, transformers, level)

    conn.commit()
    conn.close()

    with sqlite3.connect(config.DB_FILE) as summary_conn:
        total = summary_conn.execute(
            "SELECT COUNT(*) FROM contingency_results"
        ).fetchone()[0]
    print(f"Total contingencies: {total}")


# =============================================================================
# PROCESS — les @task
# =============================================================================

# Cores que ocupa cada @task. Es pot sobreescriure amb la variable d'entorn
# COMPUTING_UNITS (p. ex. COMPUTING_UNITS=8). El càlcul de VeraGrid és
# monofil, així que 1 és el valor "natural" (màxima concurrència: tantes
# tasques com cores per node). Si les tasques consumeixen molta memòria i vols
# limitar quantes corren alhora per node, puja aquest valor: amb
# computing_units=8 i 112 cores/node corren ~14 tasques per node en lloc de 112.
COMPUTING_UNITS = os.environ.get("COMPUTING_UNITS", "1")


@constraint(computing_units=COMPUTING_UNITS)
@task(returns=1)
def process_contingency_task(definition):
    """Worker sense accés a SQLite; retorna l'ID juntament amb el resultat."""
    return {
        "contingency_id": definition["contingency_id"],
        "result": contingency.process_contingency(definition),
    }


@contextmanager
def _measure_stage(metrics, name):
    """Temps de paret al mestre; conserva també el temps d'un intent fallit."""
    started = perf_counter()
    try:
        yield
    finally:
        metrics[name] += perf_counter() - started


def process_selected_contingencies(ids, batch_size, pilot_dominant=False):
    """Envia tasques, desa lots i imprimeix mesures del mestre sense tocar la BD."""
    started = perf_counter()
    metrics = dict(selected=len(ids), submitted=0, committed=0, committed_batches=0,
                   batch_size=batch_size, completed=False,
                   load_definitions_s=0.0, submit_s=0.0,
                   wait_results_s=0.0, persist_results_s=0.0)
    try:
        with _measure_stage(metrics, "load_definitions_s"):
            definitions = storage.load_definitions(config.DB_FILE, ids)
        futures = []
        with _measure_stage(metrics, "submit_s"):
            for definition in definitions:
                payload = dict(definition, pilot_dominant=True) if pilot_dominant else definition
                futures.append(process_contingency_task(payload))
                metrics["submitted"] += 1
        n_ok = 0
        for start in range(0, len(ids), batch_size):
            end = start + batch_size
            batch = futures[start:end]
            with _measure_stage(metrics, "wait_results_s"):
                results = compss_wait_on(batch)
            with _measure_stage(metrics, "persist_results_s"):
                storage.save_results(config.DB_FILE, results, expected_ids=ids[start:end])
            metrics["committed"] += len(batch)
            metrics["committed_batches"] += 1
            for item in results:
                modal_metrics = item['result'].get('dominant_mode_performance')
                if modal_metrics is not None:
                    print('DOMINANT_MODE_PERFORMANCE ' + json.dumps({
                        'contingency_id': item['contingency_id'], **modal_metrics,
                    }, sort_keys=True), flush=True)
            n_ok += sum(item["result"].get("status") == contingency.STATUS_OK for item in results)
            compss_delete_object(*batch)
            futures[start:end] = [None] * len(batch)
            print(f"Committed {min(end, len(ids))}/{len(ids)} contingency results.")
        metrics["completed"] = True
        return n_ok, len(ids) - n_ok
    finally:
        # Inclou alliberament de futures i logs; exclou preprocess, selecció
        # d'IDs, informes i arrencada/tancament del runtime COMPSs.
        metrics["processing_total_s"] = perf_counter() - started
        print("PROCESS_PERFORMANCE " + json.dumps(metrics, sort_keys=True), flush=True)


def positive_int(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def process_conditioned_contingencies(ids, batch_size, pilot_dominant=False):
    """Complete N−1 before deciding which N−2 need simulation."""
    definitions = storage.load_definitions(config.DB_FILE, ids)
    singles = [row['contingency_id'] for row in definitions if row['level'] == 1]
    doubles = [row for row in definitions if row['level'] == 2]
    n_ok, n_other = (0, 0)
    if singles:
        n_ok, n_other = process_selected_contingencies(singles, batch_size, pilot_dominant)
    if not doubles:
        return n_ok, n_other

    blockers = defaultdict(list)
    known = set()
    for row in storage.load_n1_results(config.DB_FILE):
        element, = parse_elements(row)
        key = (row['grid_path'], element)
        known.add(key)
        diagnosis, reason = classify(row)
        if diagnosis == 'stable' and row['powerflow_converged'] == 1:
            continue
        if diagnosis == 'stable':
            reason = 'powerflow_unverified'
        blockers[key].append((reason, f"N-1 #{row['contingency_id']}: {reason}"))

    eligible, skipped = [], []
    skipped_statuses = Counter()
    for row in doubles:
        cid = row['contingency_id']
        sources = []
        for element in parse_elements(row):
            key = (row['grid_path'], element)
            if key in known:
                sources.extend(blockers.get(key, ()))
            else:
                sources.append(('missing_n1', f"Missing N-1 for {element[0]} {element[1]}"))
        if not sources:
            eligible.append(cid)
            continue
        reasons = {reason for reason, _ in sources}
        status = next((derived for reason, derived in INHERITED_FAILURES.items() if reason in reasons),
                      UNRESOLVED_N1)
        skipped_statuses[status] += 1
        skipped.append({'contingency_id': cid, 'result': dict(
            status=status, islands=True if status == INFERRED_ISLANDING else None,
            n_islands=None, isolated_buses=[],
            powerflow_converged=None, stable=False, errors=False, calculated=False,
            execution_time=None, error_message='; '.join(message for _, message in sources), eigenvalues=None,
            opf_needed=False, opf_converged=None,
        )})

    for start in range(0, len(skipped), batch_size):
        batch = skipped[start:start + batch_size]
        storage.save_results(config.DB_FILE, batch, expected_ids=[row['contingency_id'] for row in batch])
    print('CONDITIONED_N2 ' + json.dumps(dict(
        selected=len(doubles), eligible=len(eligible), skipped_by_status=skipped_statuses,
    ), sort_keys=True), flush=True)
    if eligible:
        n2_ok, n2_other = process_selected_contingencies(eligible, batch_size)
        n_ok += n2_ok
        n_other += n2_other
    return n_ok, n_other + len(skipped)


def select_contingency_ids(args):
    """
    Determina els IDs a processar segons --ids / --all / --pending.

    Prioritat: --ids > --all > --pending (que és també el comportament per
    defecte quan no es passa cap flag).
    """
    if args.ids:
        return list(dict.fromkeys(int(i) for i in args.ids.split(",")))

    statuses = ['pending']
    if getattr(args, 'n2_conditioned', False):
        statuses.extend((*INHERITED_FAILURES.values(), UNRESOLVED_N1, 'n2_no_stable_n1'))
    placeholders = ','.join('?' for _ in statuses)
    where = '' if args.all else f'WHERE status IN ({placeholders})'
    with sqlite3.connect(config.DB_FILE) as conn:
        rows = conn.execute(
            f"SELECT contingency_id FROM contingency_results {where} ORDER BY contingency_id",
            () if args.all else statuses,
        )
        return [row[0] for row in rows]


def main():
    parser = argparse.ArgumentParser(
        description="Probabilistic contingency analysis with PyCOMPSs."
    )
    parser.add_argument(
        "--preprocess",
        action="store_true",
        help="Generate the contingencies database and exit (no tasks launched).",
    )
    parser.add_argument(
        "--ids",
        type=str,
        default=None,
        help="Comma-separated list of contingency IDs to process (e.g. '1,2,3').",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Reprocess ALL contingencies (including already calculated ones).",
    )
    parser.add_argument(
        "--pending",
        action="store_true",
        help="Process only 'pending' contingencies (skip the preprocess).",
    )
    parser.add_argument(
        "--skip-risk",
        action="store_true",
        help="Skip risk reports after processing (useful for debugging one case).",
    )
    parser.add_argument('--pilot-dominant', action='store_true',
                        help='Use one-period EMT and one Floquet mode for selected IDs or the N-1 stage of a conditioned run.')
    parser.add_argument('--n2-conditioned', action='store_true',
                        help='Complete N-1 first and skip N-2 extensions of failed or unresolved results.')
    parser.add_argument(
        "--risk-out",
        default=None,
        help="Risk report folder (default: outputs/plots/risk_analysis/<database name>).",
    )
    census_options = parser.add_mutually_exclusive_group()
    census_options.add_argument(
        "--static-census-out",
        type=Path,
        help="Also evaluate the complete catalogue directly with static checks and write the rankings to this folder.",
    )
    census_options.add_argument(
        "--skip-static-census",
        action="store_true",
        help="Skip the direct static census and rankings in a full local run.",
    )
    parser.add_argument('--failure-rates', help='Optional element weights for an additional weighted N-2 report.')
    parser.add_argument(
        "--db",
        default=None,
        help="Use a separate SQLite database instead of config.DB_FILE (also applies to preprocess).",
    )
    parser.add_argument(
        "--grid",
        help="Grid file for preprocessing/full pipeline (overrides config.py; derives the database name unless --db is supplied).",
    )
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Delete the selected database before preprocessing, regardless of CLEAR_DB_ON_START.",
    )
    parser.add_argument(
        "--batch-size",
        type=positive_int,
        default=256,
        help="Results per SQLite transaction on the master (default: 256; does not limit task concurrency).",
    )
    args = parser.parse_args()
    if args.static_census_out is not None:
        if args.preprocess:
            parser.error("--static-census-out requires a run beyond preprocessing")
        if (args.static_census_out / "cases.csv").exists():
            parser.error("--static-census-out already contains a census; choose a fresh folder")
    failure_rates = None
    if args.failure_rates:
        if args.skip_risk or args.preprocess:
            parser.error('--failure-rates requires a run that generates the risk report')
        from risk_analysis import load_failure_rates

        try:
            failure_rates = load_failure_rates(args.failure_rates)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    if args.n2_conditioned and (args.ids or args.preprocess):
        parser.error('--n2-conditioned is for a catalogue run, without --ids or --preprocess')
    if args.pilot_dominant and not (args.n2_conditioned or (args.ids and args.skip_risk and not args.preprocess)):
        parser.error('--pilot-dominant requires --n2-conditioned or both --ids and --skip-risk')
    if (args.grid or args.reset_db) and (args.ids or args.all or args.pending):
        parser.error("--grid and --reset-db require preprocessing/full pipeline; omit --ids, --all and --pending")
    if args.grid:
        grid_path = Path(args.grid).expanduser().resolve()
        if not grid_path.is_file():
            parser.error(f"Grid file not found: {grid_path}")
        config.GRID_PATH = str(grid_path)
        config.GRID_NAME = grid_path.name
        stem = grid_path.stem.replace(" ", "_")
        config.DB_FILE = str(Path(config.DB_FILE).parent / f"results_{stem}.db")
    if args.db is not None:
        config.DB_FILE = os.path.abspath(os.path.expanduser(args.db))
    if args.reset_db:
        config.CLEAR_DB_ON_START = True

    if not (args.preprocess or args.skip_risk):
        from risk_analysis import check_report_latex

        try:
            check_report_latex()
        except RuntimeError as exc:
            parser.error(str(exc))

    # --preprocess: NOMÉS genera la BD i surt.
    if args.preprocess:
        run_preprocess()
        return

    # Pipeline complet per defecte (sense cap flag de selecció): genera la BD
    # i després processa les contingències.
    fresh_run = not (args.ids or args.all or args.pending)
    if fresh_run:
        run_preprocess()

    if not os.path.exists(config.DB_FILE):
        print(f"Database not found: {config.DB_FILE}", file=sys.stderr)
        print("Run with --preprocess first to generate it.", file=sys.stderr)
        return

    if failure_rates:
        from risk_analysis import load_rows, resolve_failure_rates

        elements = {parse_elements(row)[0] for row in storage.load_n1_results(config.DB_FILE)}
        if failure_rates.keys() - elements:
            # Older partial catalogues can contain an element only in an N−2 definition.
            elements.update(element for row in load_rows(config.DB_FILE) for element in parse_elements(row))
        try:
            resolve_failure_rates(elements, failure_rates)
        except ValueError as exc:
            parser.error(str(exc))

    ids = select_contingency_ids(args)
    if ids:
        if args.n2_conditioned:
            print(f"Selected {len(ids)} contingencies for N-1-conditioned processing.")
            n_ok, n_fail = process_conditioned_contingencies(ids, args.batch_size, args.pilot_dominant)
        else:
            print(f"Launching {len(ids)} contingency task(s)...")
            n_ok, n_fail = process_selected_contingencies(ids, args.batch_size, args.pilot_dominant)
        print(f"Done: {len(ids)} contingency(ies) processed "
              f"({n_ok} ok, {n_fail} other).")
    else:
        print("No contingencies to process.")

    if not args.skip_risk:
        from risk_analysis import run_analysis

        print("Generating risk reports from the entire database (unique N-2 pairs)...")
        report_metrics = dict(completed=False, risk_reports_s=0.0)
        report_options = {'failure_rates': failure_rates} if failure_rates is not None else {}
        try:
            with _measure_stage(report_metrics, "risk_reports_s"):
                run_analysis(config.DB_FILE, out_dir=args.risk_out, **report_options)
            report_metrics["completed"] = True
        except Exception:
            print("Risk report generation failed; simulation results remain saved in the database.",
                  file=sys.stderr)
            raise
        finally:
            print("RISK_PERFORMANCE " + json.dumps(report_metrics, sort_keys=True), flush=True)

    census = args.static_census_out
    if (census is None and fresh_run and not (args.skip_risk or args.skip_static_census)
            and os.environ.get("CONTINGENCIES_LOCAL") == "1"):
        from risk_analysis import report_directory

        report_out = report_directory(config.DB_FILE, args.risk_out)
        census = report_out / "static_census"
        if census.exists():
            census = Path(mkdtemp(prefix="static_census_", dir=report_out))

    if census is not None:
        from validation.plot_criticality import plot, write_total_ranking
        from validation.static_census import run_census

        print(f"Running direct static census for the complete catalogue in {census}.", flush=True)
        run_census(config.DB_FILE, census)
        write_total_ranking(census, census / "ranking.svg")
        plot(census, census / "interactions.svg", top=8)


if __name__ == "__main__":
    main()
