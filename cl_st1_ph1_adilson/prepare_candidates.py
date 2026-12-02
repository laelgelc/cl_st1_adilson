#!/usr/bin/env python3
"""Prepare provisional candidate copies and editable review registers."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell

from inventory_dialogs import source_files
from prepare_inspection import ROOT, SOURCE, INVENTORY, GROUPS, no_symlinks


OUTPUT = Path('cl_st1_ph1_adilson/candidates')
REJECT = {'invalid_utf8', 'unusual_characters', 'whitespace_only'}
SERIOUS = {'empty_file', 'unreadable_file', 'unexpected_source_group'}
COLUMNS = ('original_path', 'copy_path', 'source_group', 'sha256', 'normalized_sha256',
           'flags', 'placement', 'placement_reason', 'duplicate_representative',
           'review_status', 'eligibility', 'decision_reason', 'notes')


def classify(records):
    """Return placement, reason and representative for each path."""
    paths = sorted(records)
    parent = {path: path for path in paths}

    def find(path):
        while parent[path] != path:
            parent[path] = parent[parent[path]]
            path = parent[path]
        return path

    for key in ('sha256', 'normalized_sha256'):
        seen = {}
        for path in paths:
            digest = records[path].get(key)
            if digest is not None:
                if digest in seen:
                    parent[find(path)] = find(seen[digest])
                else:
                    seen[digest] = path
    components = defaultdict(list)
    for path in paths:
        components[find(path)].append(path)
    result = {}
    for members in components.values():
        representative = min(members, key=lambda p: (bool(REJECT.intersection(records[p]['flags'])), p))
        for path in members:
            reasons = sorted(REJECT.intersection(records[path]['flags']))
            if reasons:
                placement, reason = 'for_rejection', ', '.join(reasons)
            elif path != representative:
                placement, reason = 'for_rejection', 'duplicate'
            else:
                placement, reason = 'for_eligibility', 'provisional'
            result[path] = (placement, reason, representative if len(members) > 1 else '')
    return result


def prepare(root=ROOT, inventory=INVENTORY, output=OUTPUT):
    root = Path(root).resolve()
    inventory, output = Path(inventory), Path(output)
    for path in (inventory, output):
        if path.is_absolute() or '..' in path.parts or not path.parts:
            raise ValueError('Inventory and output must be root-relative paths')
    inventory, output, source = root / inventory, root / output, root / SOURCE
    for path in (inventory, output, source, inventory / 'manifest.jsonl'):
        no_symlinks(root, path)
    if output == root or output.is_relative_to(source) or source.is_relative_to(output) or inventory.is_relative_to(output) or output.is_relative_to(inventory):
        raise ValueError('Output must be separate from sources and inventory')
    if os.path.lexists(output):
        raise FileExistsError(f'Candidate output already exists: {output}')
    if not source.is_dir():
        raise ValueError(f'Source directory missing: {source}')

    records = {}
    manifest = inventory / 'manifest.jsonl'
    with manifest.open(encoding='utf-8') as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
                path, group, flags = row['path'], row['source_group'], row['flags']
                if not isinstance(path, str) or not isinstance(group, str) or not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags):
                    raise ValueError('Invalid record fields')
                if SERIOUS.intersection(flags):
                    raise ValueError(f'Unhandled serious flags for {path}: {sorted(SERIOUS.intersection(flags))}')
                relative = PurePosixPath(path)
                if relative.is_absolute() or str(relative) != path or '..' in relative.parts or '\\' in path:
                    raise ValueError('Invalid source path')
                remainder = Path(path).relative_to(SOURCE)
                if len(remainder.parts) < 2 or group not in GROUPS or remainder.parts[0] != group:
                    raise ValueError('Invalid source group')
                for key in ('sha256', 'normalized_sha256'):
                    digest = row[key]
                    if (key == 'sha256' or digest is not None) and (not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest)):
                        raise ValueError(f'Invalid {key}')
                if path in records:
                    raise ValueError(f'Duplicate manifest path: {path}')
                records[path] = row
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f'{manifest}:{line_number}: {exc}') from exc

    actual = {p.relative_to(root).as_posix() for p in source_files(source)}
    if actual != records.keys():
        raise ValueError(f'Manifest incomplete or stale: missing={sorted(actual - records.keys())}, extra={sorted(records.keys() - actual)}')
    data = {}
    for path, row in sorted(records.items()):
        original = root / path
        no_symlinks(root, original)
        if not original.is_file():
            raise ValueError(f'Not a regular source file: {path}')
        data[path] = original.read_bytes()
        if hashlib.sha256(data[path]).hexdigest() != row['sha256']:
            raise ValueError(f'Checksum mismatch: {path}')

    placements = classify(records)
    output.mkdir(parents=True, exist_ok=False)
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet('Review')
    sheet.append(COLUMNS)
    with (output / 'review.tsv').open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(COLUMNS)
        for path, row in sorted(records.items()):
            placement, reason, representative = placements[path]
            copy = output / placement / Path(path).relative_to(SOURCE)
            copy.parent.mkdir(parents=True, exist_ok=True)
            with copy.open('xb') as target:
                target.write(data[path])
            values = (path, copy.relative_to(root).as_posix(), row['source_group'], row['sha256'],
                      row['normalized_sha256'] or '', json.dumps(row['flags'], ensure_ascii=False),
                      placement, reason, representative, 'undecided', 'undecided', '', '')
            writer.writerow(values)
            cells = []
            for value in values:
                cell = WriteOnlyCell(sheet, value=value)
                if isinstance(value, str):
                    cell.data_type = 's'
                cells.append(cell)
            sheet.append(cells)
    with (output / 'review.xlsx').open('xb') as stream:
        workbook.save(stream)
    return Counter(placement for placement, _, _ in placements.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, default=INVENTORY)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    counts = prepare(inventory=args.inventory, output=args.output)
    print(f"Prepared {sum(counts.values())} files: {counts['for_eligibility']} for eligibility, {counts['for_rejection']} for rejection in {args.output}")


if __name__ == '__main__':
    main()