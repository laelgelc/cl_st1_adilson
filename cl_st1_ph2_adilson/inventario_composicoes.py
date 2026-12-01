#!/usr/bin/env python3
"""Inventory source compositions without modifying them."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from openpyxl import Workbook


ROOT = Path(__file__).resolve().parent.parent
PHASE = Path(__file__).resolve().parent
DEFAULT_SOURCE = PHASE / "corpus/00_fontes/transc_txt_ fiel_ao_original"
DEFAULT_OUTPUT = PHASE / "corpus/00_fontes/composicoes_de_admissao_universitaria"
NAME = re.compile(r"^(\d+)[ _]+(?:\((\d{4}-\d{3})\)|(\d{4}-\d{3}))(.*)$")
FIELDS = ("filename", "filepath", "candidate_id", "process_id", "word_count",
          "filename_suffix", "file_size_bytes", "sha256", "validation_flags")


def build_inventory(source, root=ROOT):
    source, root = Path(source).resolve(), Path(root).resolve()
    if not source.is_dir():
        raise ValueError(f"Source directory does not exist: {source}")
    try:
        source.relative_to(root)
    except ValueError as exc:
        raise ValueError("Source directory must be inside the repository root") from exc

    rows = []
    for path in sorted((p for p in source.rglob("*") if p.is_file() and p.suffix.lower() == ".txt"),
                       key=lambda p: p.relative_to(root).as_posix()):
        match = NAME.fullmatch(path.stem)
        flags = []
        candidate, process, suffix = (match.group(1), match.group(2) or match.group(3), match.group(4)) if match else (None, None, None)
        if not match or re.search(r"\d{4}-\d{3}", suffix or ""):
            flags.append("unrecognized_filename")
            candidate, process, suffix = None, None, None
        size = digest = word_count = None
        try:
            data = path.read_bytes()
            size = len(data)
            digest = hashlib.sha256(data).hexdigest()
            if not data:
                flags.append("empty_file")
            try:
                text = data.decode("utf-8-sig")
                word_count = len(text.split())
                if data and not word_count:
                    flags.append("whitespace_only")
            except UnicodeDecodeError:
                flags.append("invalid_utf8")
        except OSError:
            flags.append("unreadable_file")
        rows.append(dict(filename=path.name, filepath=path.relative_to(root).as_posix(),
                         candidate_id=candidate, process_id=process, word_count=word_count,
                         filename_suffix=suffix, file_size_bytes=size, sha256=digest,
                         validation_flags=flags))

    candidates = Counter(row["candidate_id"] for row in rows if row["candidate_id"] is not None)
    processes = Counter(row["process_id"] for row in rows if row["process_id"] is not None)
    hashes = Counter(row["sha256"] for row in rows if row["sha256"] is not None)
    for row in rows:
        if row["candidate_id"] is not None and candidates[row["candidate_id"]] > 1:
            row["validation_flags"].append("duplicate_candidate_id")
        if row["process_id"] is not None and processes[row["process_id"]] > 1:
            row["validation_flags"].append("duplicate_process_id")
        if row["sha256"] is not None and hashes[row["sha256"]] > 1:
            row["validation_flags"].append("duplicate_sha256")
        row["validation_flags"] = ";".join(row["validation_flags"])
    return rows


def write_exports(rows, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_suffix(".ndjson").open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    with output.with_suffix(".tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "manifest"
    sheet.append(FIELDS)
    for row_number, row in enumerate(rows, start=2):
        sheet.append([row[field] for field in FIELDS])
        for cell in sheet[row_number]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
    workbook.save(output.with_suffix(".xlsx"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output path without extension")
    args = parser.parse_args()
    rows = build_inventory(args.source)
    write_exports(rows, args.output)
    flags = Counter(flag for row in rows for flag in row["validation_flags"].split(";") if flag)
    print(f"Files: {len(rows)}; flagged for review: {sum(bool(r['validation_flags']) for r in rows)}")
    for flag, count in sorted(flags.items()):
        print(f"  {flag}: {count}")
    print("Review list (filepath and flags):")
    for row in rows:
        if row["validation_flags"]:
            print(f"  {row['filepath']}\t{row['validation_flags']}")


if __name__ == "__main__":
    main()