#!/usr/bin/env python3
"""
Generate whole-corpus Markdown examples for each factor pole.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd


# =============================================================================
# DEFAULTS
# =============================================================================

DEFAULT_PROJECT = Path.cwd().name
DEFAULT_CORPUS_DIR = Path("corpus") / "01_composicoes"
DEFAULT_OUTPUT_DIR = Path("examples_md")
DEFAULT_LOADTABLE_FILENAME = "loadtable_for_interpretation.csv"
DEFAULT_REVIEWED_FILE = Path("corpus/00_fontes/composicoes_de_admissao_universitaria_revisado.ndjson")

SUPPORTED_TEXT_SUFFIXES = (".txt", ".md", ".markdown")
MARKDOWN_COMPOSITION_HEADING = "Redação"


# =============================================================================
# ARGUMENTS
# =============================================================================

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate Markdown example files for Phase 3 TMDA factor poles."
    )

    parser.add_argument(
        "--project",
        default=DEFAULT_PROJECT,
        help="Project name. Default: current directory name.",
    )
    parser.add_argument(
        "--sas-output-dir",
        default=None,
        help="Directory containing SAS outputs. Default: sas/output_<project>.",
    )
    parser.add_argument(
        "--scores-file",
        default=None,
        help="Scores CSV file. Default: <sas-output-dir>/<project>_scores_only.csv.",
    )
    parser.add_argument(
        "--corpus-dir",
        default=str(DEFAULT_CORPUS_DIR),
        help="Directory containing working compositions. Default: corpus/01_composicoes.",
    )
    parser.add_argument(
        "--loadtable-file",
        default=None,
        help=(
            "CSV file containing factor-pole loading features. "
            "Default: <sas-output-dir>/loadtable_for_interpretation.csv."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory where example Markdown files will be written. Default: examples_md.",
    )
    parser.add_argument(
        "--examples-per-pole",
        type=int,
        default=20,
        help="Maximum number of examples per pole (default: 20).",
    )
    parser.add_argument(
        "--reviewed-file",
        default=str(DEFAULT_REVIEWED_FILE),
        help="Reviewed NDJSON inventory mapping document IDs to original paths.",
    )
    parser.add_argument(
        "--include-secondary-loadings",
        action="store_true",
        help="Include both primary and secondary loadings from the loadtable.",
    )

    return parser.parse_args()


def resolve_sas_output_dir(project: str, sas_output_dir_arg: str | None) -> Path:
    """Resolve the SAS output directory."""
    if sas_output_dir_arg is None:
        return Path("sas") / f"output_{project}"
    return Path(sas_output_dir_arg)


def resolve_scores_file(
        project: str,
        sas_output_dir: Path,
        scores_file_arg: str | None,
) -> Path:
    """Resolve the factor-scores file path."""
    if scores_file_arg is None:
        return sas_output_dir / f"{project}_scores_only.csv"
    return Path(scores_file_arg)


def resolve_loadtable_file(
        sas_output_dir: Path,
        loadtable_file_arg: str | None,
) -> Path:
    """Resolve the factor loadtable CSV path."""
    if loadtable_file_arg is None:
        return sas_output_dir / DEFAULT_LOADTABLE_FILENAME
    return Path(loadtable_file_arg)


# =============================================================================
# HELPERS
# =============================================================================

def natural_sort_key(value: str) -> list[Any]:
    """Return a natural-sort key that treats digit runs as integers."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", value)
    ]


def relpath(path: Path, base_dir: Path = Path.cwd()) -> str:
    """Return a path relative to base_dir when possible."""
    try:
        return path.resolve().relative_to(base_dir.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def detect_factor_columns(scores_df: pd.DataFrame) -> list[str]:
    """Detect factor-score columns named f1, f2, etc."""
    factor_columns = [
        str(column)
        for column in scores_df.columns
        if re.fullmatch(r"f\d+", str(column))
    ]

    if not factor_columns:
        raise RuntimeError("No f<n> columns found in scores CSV file.")

    return sorted(factor_columns, key=natural_sort_key)


def table_label_to_factor_pole(table_value: str) -> str | None:
    """
    Convert SAS loadtable labels such as f1pos or f1neg to f1_pos or f1_neg.
    """
    match = re.fullmatch(r"(f\d+)(pos|neg)", str(table_value).strip().lower())
    if not match:
        return None

    return f"{match.group(1)}_{match.group(2)}"


def load_tagset_features(tagset_file: Path | None) -> dict[str, str]:
    """
    Optionally parse tagset feature descriptions.

    This is intentionally optional. If the tagset file is absent, the programme
    still writes feature codes from the SAS loadtable.
    """
    if tagset_file is None or not tagset_file.exists():
        return {}

    feature_lookup: dict[str, str] = {}
    pattern = re.compile(r"^\s*(\d+(?:\.\d+)?)\.\s+(.+?)\s*$")

    for line in tagset_file.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if not match:
            continue

        raw_code = match.group(1)
        description = match.group(2).strip()
        if "." in raw_code:
            code = f"v{raw_code.replace('.', '_')}"
        else:
            code = f"v{int(raw_code):03d}"

        feature_lookup[code] = description

    return feature_lookup


def parse_loadtable(
        loadtable_file: Path,
        *,
        include_secondary: bool,
        feature_descriptions: dict[str, str],
) -> dict[str, list[str]]:
    """
    Parse loadtable_for_interpretation.csv into a factor-pole feature lookup.

    Expected columns:
        type,_NAME_,loading,table

    The table column uses labels such as:
        f1pos
        f1neg

    These are converted to:
        f1_pos
        f1_neg
    """
    if not loadtable_file.exists():
        raise FileNotFoundError(f"Loadtable CSV file not found: {loadtable_file}")

    loadings_df = pd.read_csv(loadtable_file)

    required_columns = {"type", "_NAME_", "loading", "table"}
    missing_columns = required_columns - set(loadings_df.columns)
    if missing_columns:
        raise ValueError(
            f"{loadtable_file} is missing required columns: "
            f"{', '.join(sorted(missing_columns))}"
        )

    if not include_secondary:
        loadings_df = loadings_df[loadings_df["type"].astype(str).str.lower() == "primary"]

    features_lookup: dict[str, list[str]] = {}

    for _, row in loadings_df.iterrows():
        label = table_label_to_factor_pole(str(row["table"]))
        if label is None:
            continue

        feature_code = str(row["_NAME_"]).strip()
        loading = float(row["loading"])
        description = feature_descriptions.get(feature_code)

        if description:
            feature_label = f"{feature_code} ({loading:.3f}; {description})"
        else:
            feature_label = f"{feature_code} ({loading:.3f})"

        features_lookup.setdefault(label, []).append(feature_label)

    return features_lookup


def extract_markdown_section(markdown_text: str, heading: str) -> str:
    """
    Extract contents under a level-2 Markdown heading until the next level-2 heading.

    For generated compositions, this extracts the actual essay under:

        ## Redação
    """
    heading_pattern = re.compile(
        rf"^##[ \t]+{re.escape(heading)}[ \t]*#*[ \t]*$",
        flags=re.MULTILINE,
    )

    match = heading_pattern.search(markdown_text)
    if not match:
        return markdown_text.strip()

    section_start = match.end()

    next_heading_pattern = re.compile(
        r"^##[ \t]+.+$",
        flags=re.MULTILINE,
    )
    next_match = next_heading_pattern.search(markdown_text, section_start)

    if next_match:
        return markdown_text[section_start:next_match.start()].strip()

    return markdown_text[section_start:].strip()


def read_source_text(path: Path) -> str:
    """Read a source composition, extracting only ## Redação from Markdown files."""
    raw_text = path.read_text(encoding="utf-8", errors="ignore")

    if path.suffix.lower() in {".md", ".markdown"}:
        return extract_markdown_section(raw_text, MARKDOWN_COMPOSITION_HEADING)

    return raw_text.strip()


def write_md_example(
        out_file: Path,
        *,
        filename: str,
        filepath: str,
        document_id: str,
        score: float,
        label: str,
        features: list[str],
        raw_text: str,
) -> None:
    """Write one Markdown example file."""
    features_str = ", ".join(features)

    content = (
        f"**Document ID:** {document_id}  \n"
        f"**Filename:** {filename}  \n"
        f"**Filepath:** {filepath}  \n"
        f"**Score ({label}):** {score:.2f}  \n"
        f"**Loading features ({label}), N={len(features)}:** {features_str}  \n\n"
        f"---\n\n"
        f"{raw_text.rstrip()}\n"
    )

    out_file.write_text(content, encoding="utf-8")


def load_reviewed(file: Path) -> dict[str, list[dict]]:
    """Index only kept records; duplicate IDs remain ambiguous."""
    records: dict[str, list[dict]] = {}
    with file.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("decision") == "keep" and row.get("document_id"):
                records.setdefault(row["document_id"], []).append(row)
    return records


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    """Generate Markdown example extracts for all factors and poles."""
    args = parse_args()
    if args.examples_per_pole < 0:
        raise ValueError("--examples-per-pole must be nonnegative")
    project = args.project
    sas_output_dir = resolve_sas_output_dir(project, args.sas_output_dir)
    scores_file = resolve_scores_file(project, sas_output_dir, args.scores_file)
    corpus_dir = Path(args.corpus_dir)
    loadtable_file = resolve_loadtable_file(sas_output_dir, args.loadtable_file)
    output_dir = Path(args.output_dir)
    reviewed = load_reviewed(Path(args.reviewed_file))
    if not corpus_dir.is_dir():
        raise FileNotFoundError(f"Corpus directory not found: {corpus_dir}")
    scores_df = pd.read_csv(scores_file, dtype={"filename": str})
    missing_columns = {"filename"} - set(scores_df.columns)
    if missing_columns:
        raise ValueError(f"{scores_file} is missing required columns: {', '.join(sorted(missing_columns))}")
    factor_columns = detect_factor_columns(scores_df)
    features = parse_loadtable(
        loadtable_file, include_secondary=args.include_secondary_loadings,
        feature_descriptions=load_tagset_features(Path("gelc_llm_taggers") / "tagset_ptbr.md"),
    )

    # A manifest establishes ownership, and hashes protect subsequently edited files.
    manifest_path = output_dir / ".examples_md_manifest.json"
    if manifest_path.is_symlink():
        raise RuntimeError(f"Refusing symlink manifest: {manifest_path}")
    previous = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    if not isinstance(previous, dict):
        raise ValueError("Invalid examples manifest")
    for name, digest in previous.items():
        path = Path(name)
        if (path.is_absolute() or len(path.parts) != 2 or
                not re.fullmatch(r"f[0-9]+_(pos|neg)", path.parts[0]) or
                not re.fullmatch(rf"{path.parts[0]}_[0-9]+\.md", path.name) or
                not isinstance(digest, str)):
            raise ValueError(f"Invalid examples manifest entry: {name}")
        target = output_dir / path
        if target.parent.is_symlink():
            raise RuntimeError(f"Refusing symlink output directory: {target.parent}")
        if target.is_symlink() or (target.exists() and (not target.is_file() or file_hash(target) != digest)):
            raise RuntimeError(f"Generated file was modified; refusing to overwrite or delete: {target}")

    planned = []
    issues: set[str] = set()
    for factor in factor_columns:
        numeric = pd.to_numeric(scores_df[factor], errors="coerce")
        valid = numeric.map(lambda value: pd.notna(value) and math.isfinite(value))
        for idx in scores_df.index[~valid]:
            issues.add(f"Invalid score {factor} for {scores_df.at[idx, 'filename']}: {scores_df.at[idx, factor]}")
        eligible = scores_df.loc[valid & (numeric != 0)].copy()
        eligible[factor] = numeric[valid & (numeric != 0)]
        for pole, ascending in (("pos", False), ("neg", True)):
            label = f"{factor}_{pole}"
            count = 0
            for _, row in eligible.sort_values(factor, ascending=ascending, kind="stable").iterrows():
                if count >= args.examples_per_pole:
                    break
                filename = row["filename"]
                if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith(".txt"):
                    issues.add(f"Invalid working filename: {filename}")
                    continue
                document_id = Path(filename).stem
                matches = reviewed.get(document_id, [])
                if len(matches) != 1:
                    issues.add(f"{'Missing' if not matches else 'Ambiguous'} mapping for {document_id}")
                    continue
                record = matches[0]
                original_name, original_path = record.get("filename"), record.get("filepath")
                if not isinstance(original_name, str) or not original_name.strip() or not isinstance(original_path, str) or not original_path.strip() or Path(original_path).is_absolute() or ".." in Path(original_path).parts:
                    issues.add(f"Invalid mapping for {document_id}")
                    continue
                source = corpus_dir / filename
                try:
                    text = read_source_text(source)
                except OSError as exc:
                    issues.add(f"Missing or unreadable working file {source}: {exc}")
                    continue
                if not text.strip():
                    issues.add(f"Empty working file: {source}")
                    continue
                count += 1
                name = f"{label}/{label}_{count:03d}.md"
                planned.append((name, row, record, document_id, text, label, factor))
            print(f"{label}: {count} examples")

    # Refuse to overwrite anything not explicitly owned by the previous run.
    for name, *_ in planned:
        target = output_dir / name
        if target.parent.is_symlink():
            raise RuntimeError(f"Refusing symlink output directory: {target.parent}")
        if target.is_symlink() or (target.exists() and name not in previous):
            raise FileExistsError(f"Refusing to overwrite user file: {target}")
    for name in previous:
        target = output_dir / name
        if target.exists():
            target.unlink()
    output_dir.mkdir(parents=True, exist_ok=True)
    generated = {}
    for name, row, record, document_id, text, label, factor in planned:
        target = output_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        write_md_example(target, filename=record["filename"],
                         filepath=record["filepath"], document_id=document_id,
                         score=float(row[factor]), label=label, features=features.get(label, []), raw_text=text)
        generated[name] = file_hash(target)
    manifest_path.write_text(json.dumps(generated, indent=2) + "\n", encoding="utf-8")
    for issue in sorted(issues):
        print(f"Warning: {issue}")


if __name__ == "__main__":
    main()
