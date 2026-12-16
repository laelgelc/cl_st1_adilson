#!/usr/bin/env python3
"""Prepare reviewable, strictly reversible encoding repairs without modifying sources."""

import argparse
import difflib
import hashlib
import json
from pathlib import Path

if __package__:
    from .inventory_dialogs import ROOT, DEFAULT_SOURCE, DEFAULT_OUTPUT, EXPECTED
else:
    from inventory_dialogs import ROOT, DEFAULT_SOURCE, DEFAULT_OUTPUT, EXPECTED


BOM = b'\xef\xbb\xbf'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def repair_text(text):
    candidates = []
    for codec in ('latin-1', 'cp1252'):
        try:
            candidates.append((codec, text.encode(codec).decode('utf-8')))
        except UnicodeError:
            continue
    if not candidates or len({value for _, value in candidates}) != 1:
        raise ValueError('No unambiguous strict encoding reversal')
    return candidates[0]


def prepare(rows, source, output, root=ROOT):
    root, source, output = Path(root).resolve(), Path(source).resolve(), Path(output).resolve()
    if not source.is_dir() or not source.is_relative_to(root):
        raise ValueError('Source must be inside root')
    if not output.is_relative_to(root) or output == root or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError('Output must be inside root and separate from source')
    if output.exists():
        raise ValueError('Output already exists; choose a new directory')
    prepared, seen = [], set()
    for row in rows:
        if 'unusual_characters' not in row['flags']:
            continue
        rel = Path(row['path'])
        path = root / rel
        resolved = path.resolve()
        group = row['source_group']
        if (rel.is_absolute() or '..' in rel.parts or group not in EXPECTED or
                not resolved.is_relative_to(source / group) or path != resolved or not path.is_file()):
            raise ValueError(f'Unsafe source path: {rel}')
        if rel in seen:
            raise ValueError(f'Duplicate source record: {rel}')
        seen.add(rel)
        data = path.read_bytes()
        if sha256(data) != row['sha256']:
            raise ValueError(f'Source checksum mismatch: {rel}')
        bom = data.startswith(BOM)
        text = (data[len(BOM):] if bom else data).decode('utf-8')
        try:
            method, fixed = repair_text(text)
        except ValueError as exc:
            raise ValueError(f'{rel}: {exc}') from exc
        if fixed == text:
            raise ValueError(f'{rel}: reversal did not change text')
        fixed_data = (BOM if bom else b'') + fixed.encode('utf-8')
        copy_path = Path('copies') / path.relative_to(source)
        record = dict(source_path=rel.as_posix(), copy_path=copy_path.as_posix(),
                      source_sha256=sha256(data), repaired_sha256=sha256(fixed_data),
                      method=method, bom_preserved=bom, original_flags=row['flags'],
                      review_status='pending', eligibility='undecided')
        diff = ''.join(difflib.unified_diff(text.splitlines(keepends=True), fixed.splitlines(keepends=True),
                                            fromfile=rel.as_posix(), tofile=copy_path.as_posix()))
        prepared.append((record, fixed_data, diff))
    output.mkdir(parents=True)
    for record, data, _ in prepared:
        dest = output / record['copy_path']
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    with (output / 'repairs.jsonl').open('w', encoding='utf-8', newline='\n') as stream:
        for record, _, _ in prepared:
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + '\n')
    (output / 'changes.diff').write_text('\n'.join(diff for _, _, diff in prepared), encoding='utf-8')
    return [record for record, _, _ in prepared]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--flagged', type=Path, default=DEFAULT_OUTPUT / 'flagged.jsonl')
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--output', type=Path, default=Path('cl_st1_ph1_adilson/encoding_repairs'))
    args = parser.parse_args()
    flagged = (ROOT / args.flagged).resolve()
    if not flagged.is_relative_to(ROOT):
        parser.error('Flagged input must be inside root')
    with flagged.open(encoding='utf-8') as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    result = prepare(rows, ROOT / args.source, ROOT / args.output)
    print(f'Prepared {len(result)} repair proposals for review.')


if __name__ == '__main__':
    main()