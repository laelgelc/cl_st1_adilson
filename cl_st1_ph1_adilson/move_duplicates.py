#!/usr/bin/env python3
"""Move duplicates from the inventoried sources, keeping the first path per source."""

from collections import Counter, defaultdict
import csv
import json
import os
from pathlib import Path

if __package__:
    from . import inventory_dialogs as inventory
else:
    import inventory_dialogs as inventory


def plan(rows):
    groups = defaultdict(list)
    for row in rows:
        if row['source_group'] not in inventory.EXPECTED or not row['utf8_valid']:
            raise ValueError(f"Unexpected or invalid source: {row['path']}")
        groups[(row['source_group'], row['normalized_sha256'])].append(row)
    moves = []
    for (group, _), members in groups.items():
        members.sort(key=lambda row: row['path'])
        first = members[0]
        seen = {first['sha256']: first['path']}
        for row in members[1:]:
            exact = row['sha256'] in seen
            kind = 'exact_duplicate' if exact else 'normalized_duplicate'
            match = seen.get(row['sha256'], first['path'])
            source = Path(row['path'])
            relative = source.relative_to(inventory.DEFAULT_SOURCE / group)
            destination = inventory.DEFAULT_SOURCE.parent / f'{group}_{kind}' / relative
            moves.append(dict(source=row['path'], destination=destination.as_posix(),
                              representative=first['path'], matching_path=match,
                              kind=kind, sha256=row['sha256']))
            seen.setdefault(row['sha256'], row['path'])
    return sorted(moves, key=lambda move: move['source'])


def main():
    root = inventory.ROOT
    manifest = root / 'cl_st1_ph1_adilson/inventory_output/manifest.jsonl'
    with manifest.open(encoding='utf-8') as stream:
        saved = {row['path']: row for row in map(json.loads, stream)}
    rows = inventory.build_inventory(root / inventory.DEFAULT_SOURCE)
    current = {row['path']: row for row in rows}
    if set(saved) != set(current) or any(saved[p]['sha256'] != current[p]['sha256'] for p in saved):
        raise ValueError('Sources differ from the saved inventory; no files moved')
    moves = plan(rows)
    log = root / 'cl_st1_ph1_adilson/duplicate_moves.tsv'
    if log.exists():
        raise FileExistsError(log)
    for move in moves:
        destination = root / move['destination']
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        parent = destination.parent
        while parent != root:
            if parent.is_symlink():
                raise ValueError(f'Symlinked destination: {parent}')
            parent = parent.parent
    with log.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['source', 'destination', 'representative',
                                                    'matching_path', 'kind', 'sha256'], delimiter='\t')
        writer.writeheader()
        writer.writerows(moves)
    for group in inventory.EXPECTED:
        for kind in ('exact_duplicate', 'normalized_duplicate'):
            (root / inventory.DEFAULT_SOURCE.parent / f'{group}_{kind}').mkdir(exist_ok=True)
    for move in moves:
        source, destination = root / move['source'], root / move['destination']
        destination.parent.mkdir(parents=True, exist_ok=True)
        os.link(source, destination)
        source.unlink()
    print(Counter((Path(move['source']).parts[3], move['kind']) for move in moves))
    print(f'Move plan: {log.relative_to(root)}')


if __name__ == '__main__':
    main()