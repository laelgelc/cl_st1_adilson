#!/usr/bin/env python3
"""Inventory Phase 1 sources without changing them; paths are relative to the repository root."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import unicodedata

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = Path('cl_st1_ph1_adilson/corpus/00_sources')
DEFAULT_OUTPUT = Path('cl_st1_ph1_adilson/inventory_output')
NAME = re.compile(r'^([A-Za-z]+)_([A-Za-z]+)_([A-Za-z]\d+)_([A-Za-z]\d+)$')
EXPECTED = {'dialogos_didacticos': 4004, 'dialogos_espontaneos': 2017}
SHORT_WORD_THRESHOLD = 10
FLAGGED_COLUMNS = ('path', 'filename', 'source_group', 'filename_identifiers_unverified',
                   'eligibility', 'size_bytes', 'sha256', 'utf8_valid', 'utf8_error', 'bom',
                   'character_count', 'word_count', 'line_count', 'whitespace',
                   'unusual_characters', 'normalized_sha256', 'flags', 'read_error',
                   'exact_duplicate_paths', 'normalized_duplicate_paths')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def source_files(source):
    def fail(error):
        raise error

    for directory, dirs, files in os.walk(source, followlinks=False, onerror=fail):
        dirs.sort()
        for name in dirs:
            if (Path(directory) / name).is_symlink():
                raise ValueError(f'Symlinked source directory: {Path(directory) / name}')
        for name in sorted(files):
            path = Path(directory) / name
            if path.is_symlink():
                raise ValueError(f'Symlinked source file: {path}')
            yield path


def build_inventory(source, root=ROOT):
    root, source = Path(root).resolve(), Path(source).resolve()
    if not source.is_dir() or not source.is_relative_to(root):
        raise ValueError('Source must be an existing directory inside the root')
    rows = []
    for path in sorted(source_files(source), key=lambda p: p.relative_to(root).as_posix()):
        match = NAME.fullmatch(path.stem)
        flags = []
        parts = path.relative_to(source).parts
        group = parts[0] if len(parts) > 1 and parts[0] in EXPECTED else 'unexpected'
        if group == 'unexpected':
            flags.append('unexpected_source_group')
        if not match:
            flags.append('unrecognized_filename')
        row = dict(path=path.relative_to(root).as_posix(), filename=path.name, source_group=group,
                   filename_identifiers_unverified=list(match.groups()) if match else None,
                   eligibility='undecided', size_bytes=None, sha256=None,
                   utf8_valid=None, utf8_error=None, bom=None, character_count=None,
                   word_count=None, line_count=None, whitespace=None,
                   unusual_characters=None, normalized_sha256=None, flags=flags)
        try:
            data = path.read_bytes()
        except OSError as exc:
            flags.append('unreadable_file')
            row['read_error'] = type(exc).__name__
            rows.append(row)
            continue
        row.update(size_bytes=len(data), sha256=sha256(data), bom=data.startswith(b'\xef\xbb\xbf'))
        if not data:
            flags.append('empty_file')
        try:
            text = data.decode('utf-8', errors='strict')
        except UnicodeDecodeError as exc:
            row.update(utf8_valid=False, utf8_error={'start': exc.start, 'end': exc.end, 'reason': exc.reason})
            flags.append('invalid_utf8')
            rows.append(row)
            continue
        row['utf8_valid'] = True
        text = text.removeprefix('\ufeff')
        lines = text.splitlines()
        whitespace = dict(leading=bool(text and text[0].isspace()),
                          trailing=bool(text and text[-1].isspace()),
                          whitespace_only=bool(text and not text.strip()),
                          tabs=text.count('\t'), cr=text.count('\r'),
                          blank_lines=sum(not line.strip() for line in lines),
                          trailing_space_lines=sum(bool(line) and line[-1] in ' \t' for line in lines))
        unusual = Counter(f'U+{ord(ch):04X}' for ch in text
                          if (unicodedata.category(ch).startswith('C') and ch not in '\n\r\t')
                          or ch in '\ufffd\u00a0')
        normalized = ' '.join(unicodedata.normalize('NFC', text).casefold().split())
        row.update(character_count=len(text), word_count=len(text.split()), line_count=len(lines),
                   whitespace=whitespace, unusual_characters=dict(sorted(unusual.items())),
                   normalized_sha256=sha256(normalized.encode('utf-8')))
        if whitespace['whitespace_only']:
            flags.append('whitespace_only')
        if row['word_count'] < SHORT_WORD_THRESHOLD:
            flags.append('short_text')
        if unusual:
            flags.append('unusual_characters')
        rows.append(row)
    for key, flag in [('sha256', 'exact_duplicate'), ('normalized_sha256', 'normalized_duplicate')]:
        groups = defaultdict(list)
        for row in rows:
            if row[key] is not None:
                groups[row[key]].append(row['path'])
        for row in rows:
            members = groups.get(row[key], [])
            if len(members) > 1:
                row[flag + '_paths'] = members
                row['flags'].append(flag)
    return rows


def export_flagged_tables(rows, output):
    output = Path(output)
    if any(os.path.lexists(output / name) for name in ('flagged.tsv', 'flagged.xlsx')):
        raise ValueError('Flagged table files already exist')
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet('flagged')
    sheet.append(FLAGGED_COLUMNS)
    with (output / 'flagged.tsv').open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(FLAGGED_COLUMNS)
        for row in rows:
            values = [json.dumps(row[column], ensure_ascii=False, sort_keys=True)
                      if isinstance(row.get(column), (list, dict)) else row.get(column)
                      for column in FLAGGED_COLUMNS]
            writer.writerow(values)
            cells = []
            for value in values:
                cell = WriteOnlyCell(sheet, value=value)
                if isinstance(value, str):
                    cell.data_type = 's'
                cells.append(cell)
            sheet.append(cells)
    with (output / 'flagged.xlsx').open('xb') as stream:
        workbook.save(stream)


def export(rows, output, sample_size=100, seed='phase1', root=ROOT):
    if sample_size < 0:
        raise ValueError('Sample size must be nonnegative')
    output = Path(output).resolve()
    if not output.is_relative_to(Path(root).resolve()) or output == Path(root).resolve():
        raise ValueError('Output must be inside the repository root')
    output.mkdir(parents=True, exist_ok=True)
    names = ('manifest.jsonl', 'report.json', 'review_sample.jsonl', 'flagged.jsonl',
             'flagged.tsv', 'flagged.xlsx')
    if any(os.path.lexists(output / name) for name in names):
        raise ValueError('Output files already exist; choose an empty output directory')
    flags = Counter(flag for row in rows for flag in row['flags'])
    groups = {group: [row for row in rows if row['source_group'] == group]
              for group in (*EXPECTED, 'unexpected')}
    sources = {}
    sample = []
    for group, members in groups.items():
        distributions = {}
        for metric in ('character_count', 'word_count', 'line_count'):
            counts = Counter(row[metric] for row in members if row[metric] is not None)
            distributions[metric] = {str(value): counts[value] for value in sorted(counts)}
        selected = sorted(members, key=lambda row: (sha256((seed + '\0' + row['path']).encode('utf-8')), row['path']))[:sample_size]
        sample.extend(selected)
        sources[group] = dict(file_count=len(members), expected_count=EXPECTED.get(group),
                              count_difference=len(members) - EXPECTED[group] if group in EXPECTED else None,
                              length_distributions=distributions, sample_size=len(selected))
    observations = {'bom_files': sum(row['bom'] is True for row in rows)}
    for key in ('leading', 'trailing', 'whitespace_only', 'tabs', 'cr', 'blank_lines', 'trailing_space_lines'):
        observations[key + '_whitespace_files' if key in ('leading', 'trailing') else key + '_files'] = sum(
            bool(row['whitespace'] and row['whitespace'][key]) for row in rows)
    report = dict(file_count=len(rows), total_bytes=sum(row['size_bytes'] or 0 for row in rows),
                  flagged_count=sum(bool(row['flags']) for row in rows),
                  flags=dict(sorted(flags.items())), eligibility='undecided',
                  sources=sources, observations=observations,
                  short_text_rule=f'Fewer than {SHORT_WORD_THRESHOLD} whitespace-separated words, including empty texts; review only',
                  normalization='Remove initial UTF-8 BOM, NFC, casefold, collapse Unicode whitespace and trim',
                  unusual_character_rule='Unicode category C except tab, CR, LF; plus U+FFFD and U+00A0',
                  sample_method='Per source group, sort by SHA-256 of UTF-8 seed, NUL, root-relative path; take first N',
                  sample_seed=seed, sample_size_per_source=sample_size)
    def write_json(name, value):
        with (output / name).open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n')
    def write_lines(name, values):
        with (output / name).open('x', encoding='utf-8', newline='\n') as stream:
            for value in values:
                stream.write(json.dumps(value, ensure_ascii=False, sort_keys=True) + '\n')
    write_lines('manifest.jsonl', rows)
    write_json('report.json', report)
    write_lines('review_sample.jsonl', sample)
    flagged = [row for row in rows if row['flags']]
    write_lines('flagged.jsonl', flagged)
    export_flagged_tables(flagged, output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE, help='Source path relative to repository root')
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT, help='Output directory relative to repository root')
    parser.add_argument('--sample-size', type=int, default=100)
    parser.add_argument('--seed', default='phase1')
    args = parser.parse_args()
    if args.source.is_absolute() or args.output.is_absolute():
        parser.error('Paths must be relative to the repository root')
    source, output = (ROOT / args.source).resolve(), (ROOT / args.output).resolve()
    if not output.is_relative_to(ROOT) or output == ROOT:
        parser.error('Output must be inside the repository root')
    if output.is_relative_to(source) or source.is_relative_to(output):
        parser.error('Output must not overlap the source tree')
    try:
        rows = build_inventory(source)
        report = export(rows, output, args.sample_size, args.seed)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Files: {report['file_count']}; flagged: {report['flagged_count']}; output: {output}")


if __name__ == '__main__':
    main()