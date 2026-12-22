#!/usr/bin/env python3
"""Generate stratified Markdown examples for the Spanish dialogue factor poles."""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd


# =============================================================================
# DEFAULTS
# =============================================================================

DEFAULT_PROJECT = "cl_st1_ph2_adilson"
DEFAULT_CORPUS_DIR = Path("corpus") / "03_dialogues_tagged_gpt"
DEFAULT_ORIGINAL_CORPUS_DIR = Path("corpus") / "01_dialogues"
DEFAULT_OUTPUT_DIR = Path("examples_md")
DEFAULT_LOADTABLE_FILENAME = "loadtable_for_interpretation.csv"
DEFAULT_TAGSET_FILE = Path("gelc_llm_taggers") / "tagset_es.md"
DEFAULT_SUBCORPORA = ("didactic_1", "didactic_2", "spontaneous")

SUPPORTED_TEXT_SUFFIXES = (".txt", ".md", ".markdown")


# =============================================================================
# ARGUMENTS
# =============================================================================

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate Spanish dialogue examples for Phase 2 TMDA factor poles."
    )

    parser.add_argument(
        "--project",
        default=DEFAULT_PROJECT,
        help=f"Project name used to resolve default SAS files. Default: {DEFAULT_PROJECT}.",
    )
    parser.add_argument(
        "--sas-output-dir",
        default=None,
        help="Directory containing SAS outputs. Defaults to the local additive Section 3 output folder.",
    )
    parser.add_argument(
        "--scores-file",
        default=None,
        help="Scores CSV file. Default: <sas-output-dir>/additive_scores_all_subcorpora.csv.",
    )
    parser.add_argument(
        "--corpus-dir",
        default=str(DEFAULT_CORPUS_DIR),
        help="Root containing the three tagged dialogue subcorpora. Default: corpus/03_dialogues_tagged_gpt.",
    )
    parser.add_argument(
        "--original-corpus-dir",
        default=str(DEFAULT_ORIGINAL_CORPUS_DIR),
        help="Root containing the three untagged dialogue subcorpora. Default: corpus/01_dialogues.",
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
        "--top-subcorpus-examples",
        type=int,
        default=20,
        help="Examples for the highest-ranked subcorpus for each factor pole (default: 20).",
    )
    parser.add_argument(
        "--other-subcorpus-examples",
        type=int,
        default=10,
        help="Examples for each other subcorpus for each factor pole (default: 10).",
    )
    parser.add_argument(
        "--tagset-file",
        default=str(DEFAULT_TAGSET_FILE),
        help="Spanish tagset Markdown file used to label loading features.",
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
        return (
            Path("sas")
            / f"{project}_additive_step3"
            / f"output_{project}_additive_step3"
        )
    return Path(sas_output_dir_arg)


def resolve_scores_file(
        sas_output_dir: Path,
        scores_file_arg: str | None,
) -> Path:
    """Resolve the factor-scores file path."""
    if scores_file_arg is None:
        return sas_output_dir / "additive_scores_all_subcorpora.csv"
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
    Parse Spanish tagset feature descriptions.

    Feature codes remain available in the output if a description is absent.
    """
    if tagset_file is None or not tagset_file.is_file():
        raise FileNotFoundError(f"Spanish tagset file not found: {tagset_file}")

    feature_lookup: dict[str, str] = {}
    pattern = re.compile(r"^\s*(\d+(?:\.\d+)?)\.\s+(.+?)\s*$")

    for line in tagset_file.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if not match:
            continue

        raw_code = match.group(1)
        description = match.group(2).strip()
        if "." in raw_code:
            major, minor = raw_code.split(".", maxsplit=1)
            code = f"v{int(major):03d}_{minor}"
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
        loading = pd.to_numeric(row["loading"], errors="coerce")
        if pd.isna(loading) or not math.isfinite(float(loading)):
            raise ValueError(f"Invalid loading for feature {feature_code}: {row['loading']}")
        description = feature_descriptions.get(feature_code)

        if description:
            feature_label = f"{feature_code} ({loading:.3f}; {description})"
        else:
            feature_label = f"{feature_code} ({loading:.3f})"

        features_lookup.setdefault(label, []).append(feature_label)

    return features_lookup


def validate_filename(filename: Any) -> str:
    """Validate a score-export filename as a single supported path component."""
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError(f"Invalid dialogue filename: {filename!r}")
    filename = filename.strip()
    path = Path(filename)
    if (
            path.is_absolute()
            or path.name != filename
            or "/" in filename
            or "\\" in filename
            or path.suffix.lower() not in SUPPORTED_TEXT_SUFFIXES
    ):
        raise ValueError(f"Unsafe or unsupported dialogue filename: {filename!r}")
    return filename


def validate_scores(scores_file: Path) -> tuple[pd.DataFrame, list[str]]:
    """Load and validate the three-subcorpus additive score export."""
    if not scores_file.is_file():
        raise FileNotFoundError(f"Scores CSV file not found: {scores_file}")

    scores_df = pd.read_csv(scores_file, dtype={"filename": str, "subcorpus": str})
    required_columns = {"filename", "subcorpus"}
    missing_columns = required_columns - set(scores_df.columns)
    if missing_columns:
        raise ValueError(
            f"{scores_file} is missing required columns: "
            f"{', '.join(sorted(missing_columns))}"
        )

    factor_columns = detect_factor_columns(scores_df)
    if scores_df.empty:
        raise ValueError(f"Scores CSV file is empty: {scores_file}")

    scores_df["filename"] = scores_df["filename"].map(validate_filename)
    if scores_df["filename"].duplicated().any():
        duplicate = scores_df.loc[scores_df["filename"].duplicated(), "filename"].iloc[0]
        raise ValueError(f"Duplicate filename in scores CSV file: {duplicate}")

    if scores_df["subcorpus"].isna().any():
        raise ValueError("Scores CSV contains a missing subcorpus label")
    scores_df["subcorpus"] = scores_df["subcorpus"].str.strip()
    observed_subcorpora = set(scores_df["subcorpus"])
    if observed_subcorpora != set(DEFAULT_SUBCORPORA):
        raise ValueError(
            "Scores CSV must contain exactly these subcorpora: "
            f"{', '.join(DEFAULT_SUBCORPORA)}; found: "
            f"{', '.join(sorted(observed_subcorpora))}"
        )

    for factor in factor_columns:
        numeric = pd.to_numeric(scores_df[factor], errors="coerce")
        valid = numeric.map(lambda value: pd.notna(value) and math.isfinite(value))
        if not valid.all():
            row = int(valid[~valid].index[0]) + 2
            raise ValueError(f"Invalid or missing {factor} score in CSV row {row}")
        scores_df[factor] = numeric.astype(float)

    return scores_df, factor_columns


def resolve_source_text_path(corpus_dir: Path, subcorpus: str, filename: str) -> Path | None:
    """Resolve a dialogue under its subcorpus without following paths outside it."""
    if subcorpus not in DEFAULT_SUBCORPORA:
        raise ValueError(f"Unknown subcorpus: {subcorpus}")

    corpus_root = corpus_dir.resolve(strict=True)
    subcorpus_dir = (corpus_root / subcorpus).resolve(strict=True)
    try:
        subcorpus_dir.relative_to(corpus_root)
    except ValueError as exc:
        raise ValueError(f"Subcorpus directory escapes corpus root: {subcorpus}") from exc

    candidate = subcorpus_dir / validate_filename(filename)
    try:
        resolved = candidate.resolve(strict=True)
    except (FileNotFoundError, OSError):
        return None

    try:
        resolved.relative_to(subcorpus_dir)
    except ValueError as exc:
        raise ValueError(f"Dialogue path escapes its subcorpus: {filename}") from exc

    return resolved if resolved.is_file() else None


def write_md_example(
        out_file: Path,
        *,
        subcorpus: str,
        filename: str,
        tagged_filepath: str,
        original_filepath: str,
        original_text: str | None,
        score: float,
        label: str,
        features: list[str],
        tagged_text: str,
) -> None:
    """Write one Markdown example file."""
    features_str = ", ".join(features)
    original_section = (
        "\n\n".join(
            line for line in original_text.rstrip().splitlines() if line.strip()
        )
        if original_text is not None
        else "> Original untagged dialogue unavailable (missing, empty or unreadable source)."
    )
    tagged_section = "\n\n".join(
        line for line in tagged_text.rstrip().splitlines() if line.strip()
    )

    content = (
        f"**Subcorpus:** {subcorpus}  \n"
        f"**Filename:** {filename}  \n"
        f"**Tagged filepath:** {tagged_filepath}  \n"
        f"**Original filepath:** {original_filepath}  \n"
        f"**Score ({label}):** {score:.2f}  \n"
        f"**Loading features ({label}), N={len(features)}:** {features_str}  \n\n"
        f"---\n\n"
        f"## Original untagged text\n\n"
        f"{original_section}\n\n"
        f"## Tagged text\n\n"
        f"{tagged_section}\n"
    )

    out_file.write_text(content, encoding="utf-8")


def relative_path(path: Path) -> str:
    """Return a project-relative source path when possible."""
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def ensure_new_output_directory(output_dir: Path) -> None:
    """Refuse existing directories, files and symbolic links as output targets."""
    if output_dir.is_symlink() or output_dir.exists():
        raise FileExistsError(
            f"Output path already exists; choose a new path to avoid overwriting: {output_dir}"
        )


def main() -> None:
    """Generate Markdown examples ranked within each factor pole and subcorpus."""
    args = parse_args()
    if args.top_subcorpus_examples < 0 or args.other_subcorpus_examples < 0:
        raise ValueError("Example quotas must be nonnegative")

    project = args.project
    sas_output_dir = resolve_sas_output_dir(project, args.sas_output_dir)
    scores_file = resolve_scores_file(sas_output_dir, args.scores_file)
    corpus_dir = Path(args.corpus_dir)
    original_corpus_dir = Path(args.original_corpus_dir)
    loadtable_file = resolve_loadtable_file(sas_output_dir, args.loadtable_file)
    output_dir = Path(args.output_dir)

    ensure_new_output_directory(output_dir)
    if not corpus_dir.is_dir():
        raise FileNotFoundError(f"Tagged dialogue corpus directory not found: {corpus_dir}")
    if not original_corpus_dir.is_dir():
        raise FileNotFoundError(
            f"Original dialogue corpus directory not found: {original_corpus_dir}"
        )
    for subcorpus in DEFAULT_SUBCORPORA:
        if not (corpus_dir / subcorpus).is_dir():
            raise FileNotFoundError(f"Subcorpus directory not found: {corpus_dir / subcorpus}")
        if not (original_corpus_dir / subcorpus).is_dir():
            raise FileNotFoundError(
                f"Original subcorpus directory not found: {original_corpus_dir / subcorpus}"
            )

    scores_df, factor_columns = validate_scores(scores_file)
    feature_descriptions = load_tagset_features(Path(args.tagset_file))
    features = parse_loadtable(
        loadtable_file, include_secondary=args.include_secondary_loadings,
        feature_descriptions=feature_descriptions,
    )

    print(f"Scores: {scores_file}")
    print(f"Tagged dialogue corpus: {corpus_dir}")
    print(f"Original dialogue corpus: {original_corpus_dir}")
    print(f"Loadtable: {loadtable_file}")
    print(f"Spanish tagset: {args.tagset_file}")
    print(f"Factors: {', '.join(factor_columns)}")

    planned: list[dict[str, Any]] = []
    warnings: set[str] = set()
    group_means = scores_df.groupby("subcorpus")[factor_columns].mean()

    for factor in factor_columns:
        for pole, ascending in (("pos", False), ("neg", True)):
            label = f"{factor}_{pole}"
            ranked_subcorpora = sorted(
                DEFAULT_SUBCORPORA,
                key=lambda group: (
                    float(group_means.at[group, factor]) * (-1 if not ascending else 1),
                    group,
                ),
            )
            print(f"{label} subcorpus ranking: {', '.join(ranked_subcorpora)}")

            example_number = 1
            for rank, subcorpus in enumerate(ranked_subcorpora):
                quota = (
                    args.top_subcorpus_examples
                    if rank == 0
                    else args.other_subcorpus_examples
                )
                group_rows = scores_df.loc[
                    (scores_df["subcorpus"] == subcorpus)
                    & (scores_df[factor] != 0)
                ].sort_values(
                    by=[factor, "filename"],
                    ascending=[ascending, True],
                    kind="stable",
                )
                selected = 0

                for _, row in group_rows.iterrows():
                    if selected >= quota:
                        break
                    filename = row["filename"]
                    try:
                        source_path = resolve_source_text_path(
                            corpus_dir, subcorpus, filename
                        )
                    except (OSError, ValueError) as exc:
                        raise ValueError(
                            f"Unsafe source path for {subcorpus}/{filename}: {exc}"
                        ) from exc

                    if source_path is None:
                        warnings.add(
                            f"Missing dialogue file: {subcorpus}/{filename}"
                        )
                        continue
                    try:
                        text = source_path.read_text(encoding="utf-8")
                    except (OSError, UnicodeError) as exc:
                        warnings.add(
                            f"Unreadable dialogue file {subcorpus}/{filename}: {exc}"
                        )
                        continue
                    if not text.strip():
                        warnings.add(
                            f"Empty dialogue file: {subcorpus}/{filename}"
                        )
                        continue

                    try:
                        original_path = resolve_source_text_path(
                            original_corpus_dir, subcorpus, filename
                        )
                    except (OSError, ValueError) as exc:
                        raise ValueError(
                            f"Unsafe original dialogue path for {subcorpus}/{filename}: {exc}"
                        ) from exc

                    original_text = None
                    original_filepath = "unavailable"
                    if original_path is None:
                        warnings.add(
                            f"Missing original dialogue file: {subcorpus}/{filename}"
                        )
                    else:
                        original_filepath = relative_path(original_path)
                        try:
                            original_text = original_path.read_text(encoding="utf-8")
                        except (OSError, UnicodeError) as exc:
                            warnings.add(
                                f"Unreadable original dialogue file "
                                f"{subcorpus}/{filename}: {exc}"
                            )
                        if original_text is not None and not original_text.strip():
                            warnings.add(
                                f"Empty original dialogue file: {subcorpus}/{filename}"
                            )
                            original_text = None

                    name = f"{label}/{label}_{example_number:03d}.md"
                    planned.append(
                        {
                            "name": name,
                            "subcorpus": subcorpus,
                            "filename": filename,
                            "tagged_filepath": relative_path(source_path),
                            "original_filepath": original_filepath,
                            "original_text": original_text,
                            "score": float(row[factor]),
                            "label": label,
                            "features": features.get(label, []),
                            "tagged_text": text,
                        }
                    )
                    selected += 1
                    example_number += 1

                print(f"  {subcorpus}: {selected}/{quota} examples")
                if selected < quota:
                    warnings.add(
                        f"Quota shortfall for {label}/{subcorpus}: "
                        f"selected {selected} of {quota}"
                    )

    for warning in sorted(warnings):
        print(f"Warning: {warning}")

    if not planned:
        raise RuntimeError("No examples were selected; output directory was not created")

    ensure_new_output_directory(output_dir)
    output_dir.mkdir(parents=True, exist_ok=False)
    for example in planned:
        target = output_dir / example["name"]
        target.parent.mkdir(parents=True, exist_ok=True)
        write_md_example(
            target,
            subcorpus=example["subcorpus"],
            filename=example["filename"],
            tagged_filepath=example["tagged_filepath"],
            original_filepath=example["original_filepath"],
            original_text=example["original_text"],
            score=example["score"],
            label=example["label"],
            features=example["features"],
            tagged_text=example["tagged_text"],
        )

    print(f"Wrote {len(planned)} examples to {output_dir}")


if __name__ == "__main__":
    main()
