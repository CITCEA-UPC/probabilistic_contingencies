"""Accés SQLite del mestre. Els workers reben definicions i retornen resultats."""

import json
import sqlite3
from pathlib import Path

DB_TIMEOUT = 60
DEFINITION_COLUMNS = ("contingency_id", "grid_name", "grid_path", "lines",
                      "generators", "transformers", "level")
RESULT_COLUMNS = ("errors", "powerflow_converged", "stable", "islands",
                  "execution_time", "calculated", "isolated_buses", "n_islands",
                  "status", "error_message", "eigenvalues", "opf_needed", "opf_converged")


def save_element_metadata(conn, grid_path, metadata):
    conn.execute("""CREATE TABLE IF NOT EXISTS contingency_elements (
        grid_path TEXT NOT NULL, kind TEXT NOT NULL, element_index INTEGER NOT NULL,
        name TEXT NOT NULL, code TEXT NOT NULL,
        PRIMARY KEY (grid_path, kind, element_index)
    )""")
    conn.execute("DELETE FROM contingency_elements WHERE grid_path = ?", (grid_path,))
    conn.executemany("INSERT INTO contingency_elements VALUES (?, ?, ?, ?, ?)",
                     [(grid_path, kind, index, info['name'], info['code'])
                      for (kind, index), info in metadata.items()])


def load_element_metadata(db_file, grid_path):
    uri = Path(db_file).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=DB_TIMEOUT) as conn:
        present = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                               "AND name='contingency_elements'").fetchone()
        if not present:
            return {}
        return {(kind, index): {"name": name, "code": code}
                for kind, index, name, code in conn.execute(
                    "SELECT kind, element_index, name, code FROM contingency_elements WHERE grid_path = ?",
                    (grid_path,))}


def load_n1_results(db_file):
    uri = Path(db_file).resolve().as_uri() + "?mode=ro"
    columns = ','.join(DEFINITION_COLUMNS + RESULT_COLUMNS)
    with sqlite3.connect(uri, uri=True, timeout=DB_TIMEOUT) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(
            f"SELECT {columns} FROM contingency_results WHERE level = 1")]


def load_definitions(db_file, ids):
    """Carrega definicions en l'ordre demanat i valida tots els IDs abans de calcular.

    Només llegeix les columnes de definició. Fragmenta les consultes per no
    superar el límit de paràmetres SQLite amb desenes de milers d'IDs.
    """
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate contingency IDs")
    definitions = {}
    uri = Path(db_file).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True, timeout=DB_TIMEOUT) as conn:
        conn.row_factory = sqlite3.Row
        for start in range(0, len(ids), 900):
            chunk = ids[start:start + 900]
            placeholders = ','.join('?' for _ in chunk)
            query = f"SELECT {','.join(DEFINITION_COLUMNS)} FROM contingency_results WHERE contingency_id IN ({placeholders})"
            definitions.update((row['contingency_id'], dict(row)) for row in conn.execute(query, chunk))
    missing = [cid for cid in ids if cid not in definitions]
    if missing:
        raise ValueError(f"Contingencies not found: {missing[:20]}")
    return [definitions[cid] for cid in ids]


def save_results(db_file, results, expected_ids):
    """Desa un lot complet en una transacció, validant la correspondència dels IDs.

    Si falta un resultat, hi ha IDs inesperats/duplicats o falla una escriptura,
    no es desa cap fila del lot. Els lots anteriors ja confirmats es conserven.
    """
    ids = [item['contingency_id'] for item in results]
    if (len(ids) != len(expected_ids) or len(set(ids)) != len(ids)
            or set(ids) != set(expected_ids)):
        raise ValueError("Result IDs do not match the submitted batch")
    if not results:
        return
    values = []
    for item in results:
        result = item['result']
        # Valida també les claus opcionals abans d'obrir la transacció:
        # un resultat incomplet no ha de deixar dades antigues barrejades.
        row = [result[column] for column in RESULT_COLUMNS]
        row[RESULT_COLUMNS.index('isolated_buses')] = json.dumps(result['isolated_buses'] or [])
        values.append((*row, item['contingency_id']))
    assignments = ','.join(f'{name}=?' for name in RESULT_COLUMNS)
    uri = Path(db_file).resolve().as_uri() + "?mode=rw"
    with sqlite3.connect(uri, uri=True, timeout=DB_TIMEOUT) as conn:
        cursor = conn.executemany(
            f"UPDATE contingency_results SET {assignments} WHERE contingency_id=?", values)
        if cursor.rowcount != len(results):
            raise ValueError("Some contingency rows disappeared before saving the batch")
