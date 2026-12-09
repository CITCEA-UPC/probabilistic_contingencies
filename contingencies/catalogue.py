"""Catàleg de desconnexions N−1/N−2 úniques, sense modificar cap xarxa."""
import ast
from itertools import combinations


TYPE_ORDER = {"line": 0, "transformer": 1, "generator": 2}


def element_key(element):
    return TYPE_ORDER[element[0]], element[1]


def element_metadata(grid):
    """Use the same zero-based device positions as the contingency catalogue."""
    return {(kind, index): {"name": getattr(device, "name", "") or "",
                            "code": getattr(device, "code", "") or ""}
            for kind, devices in (("line", grid.lines), ("generator", grid.generators),
                                  ("transformer", grid.transformers2w))
            for index, device in enumerate(devices)}


def parse_elements(row):
    elements = []
    for column, kind in (("lines", "line"), ("generators", "generator"),
                         ("transformers", "transformer")):
        ids = ast.literal_eval(row[column])
        if not isinstance(ids, list) or any(type(i) is not int or i < 0 for i in ids):
            raise ValueError(f"IDs invàlids: contingència {row['contingency_id']}, {column}")
        elements.extend((kind, i) for i in ids)
    if row["level"] not in (1, 2) or len(elements) != row["level"] or len(set(elements)) != len(elements):
        raise ValueError(f"Definició invàlida: contingència {row['contingency_id']}")
    return tuple(sorted(elements, key=element_key))


def iter_contingencies(n_lines, n_generators, n_transformers):
    """N−1 primer, després N−2 sense ordre; retorna (línies, generadors, trafos, nivell)."""
    counts=(n_lines,n_generators,n_transformers)
    if any(type(n) is not int or n<0 for n in counts):
        raise ValueError('Device counts must be nonnegative integers')
    elements=[(kind,i) for kind,count in enumerate(counts) for i in range(count)]
    for level in (1,2):
        for selected in combinations(elements,level):
            groups=[[],[],[]]
            for kind,i in selected:
                groups[kind].append(i)
            yield (*groups,level)
