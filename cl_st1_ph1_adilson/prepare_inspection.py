#!/usr/bin/env python3
"""Prepare immutable source copies and editable inspection registers."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell


ROOT = Path(__file__).resolve().parent.parent
SOURCE = Path('cl_st1_ph1_adilson/corpus/00_sources')
INVENTORY = Path('cl_st1_ph1_adilson/inventory_output')
OUTPUT = Path('cl_st1_ph1_adilson/inspection')
GROUPS = {'dialogos_didacticos', 'dialogos_espontaneos'}
COLUMNS = ('original_path', 'copy_path', 'source_group', 'flags', 'sampled',
           'sha256', 'review_status', 'eligibility', 'decision_reason', 'notes')


def no_symlinks(root, path):
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f'Symlink not allowed: {current}')


def prepare(root=ROOT, inventory=INVENTORY, output=OUTPUT):
    root = Path(root).resolve()
    inventory, output = Path(inventory), Path(output)
    for path in (inventory, output):
        if path.is_absolute() or '..' in path.parts or not path.parts:
            raise ValueError('Inventory and output must be root-relative paths')
    inventory, output = root / inventory, root / output
    source = root / SOURCE
    no_symlinks(root, inventory)
    no_symlinks(root, output)
    if output == root or output.is_relative_to(source) or source.is_relative_to(output) or inventory.is_relative_to(output) or output.is_relative_to(inventory):
        raise ValueError('Output must be separate from sources and inventory')
    if os.path.lexists(output):
        raise FileExistsError(f'Inspection output already exists: {output}')

    records = {}
    sampled = set()
    for name in ('flagged.jsonl', 'review_sample.jsonl'):
        input_path = inventory / name
        no_symlinks(root, input_path)
        with input_path.open(encoding='utf-8') as stream:
            for line_number, line in enumerate(stream, 1):
                try:
                    row = json.loads(line)
                    path = row['path']
                    group = row['source_group']
                    digest = row['sha256']
                    flags = row['flags']
                    if not isinstance(path, str) or not isinstance(group, str) or not isinstance(digest, str) or not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags):
                        raise ValueError('Invalid record fields')
                    relative = PurePosixPath(path)
                    if relative.is_absolute() or str(relative) != path or '..' in relative.parts or '\\' in path:
                        raise ValueError('Invalid source path')
                    remainder = Path(path).relative_to(SOURCE)
                    if len(remainder.parts) < 2 or group not in GROUPS or remainder.parts[0] != group:
                        raise ValueError('Invalid source group')
                    if not re.fullmatch(r'[0-9a-f]{64}', digest):
                        raise ValueError('Missing or invalid checksum')
                    if path in records and records[path] != row:
                        raise ValueError('Conflicting records for path')
                    records[path] = row
                    if name == 'review_sample.jsonl':
                        sampled.add(path)
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f'{input_path}:{line_number}: {exc}') from exc

    rows = []
    for path, record in sorted(records.items()):
        original = root / path
        no_symlinks(root, original)
        if not original.is_file():
            raise ValueError(f'Not a regular source file: {path}')
        data = original.read_bytes()
        if hashlib.sha256(data).hexdigest() != record['sha256']:
            raise ValueError(f'Checksum mismatch: {path}')
        copy = output / Path(path).relative_to(SOURCE)
        rows.append((path, copy, data, record))

    output.mkdir(parents=True, exist_ok=False)
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet('Review')
    sheet.append(COLUMNS)
    with (output / 'review.tsv').open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(COLUMNS)
        for path, copy, data, record in rows:
            copy.parent.mkdir(parents=True, exist_ok=True)
            with copy.open('xb') as target:
                target.write(data)
            values = (path, copy.relative_to(root).as_posix(), record['source_group'],
                      json.dumps(record['flags'], ensure_ascii=False), path in sampled,
                      record['sha256'], 'undecided', 'undecided', '', '')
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
    return len(rows), len(sampled)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, default=INVENTORY, help='Inventory directory relative to repository root')
    parser.add_argument('--output', type=Path, default=OUTPUT, help='New inspection directory relative to repository root')
    args = parser.parse_args()
    count, sample_count = prepare(inventory=args.inventory, output=args.output)
    print(f'Prepared {count} files, including {sample_count} sampled files, in {args.output}')


if __name__ == '__main__':
    main()