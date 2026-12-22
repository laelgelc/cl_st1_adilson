#!/usr/bin/env python3
"""
Generate a Markdown ANOVA summary table from Phase 2 SAS CSV outputs.

The programme reads the five per-factor ANOVA and R² CSV pairs from the
extracted additive SAS output folder, or from a supplied override.

Expected files are:

    anova_subcorpus_f1.csv
    r2_subcorpus_f1.csv
    ...
    anova_subcorpus_f5.csv
    r2_subcorpus_f5.csv

It writes:

    anova_table_md/anova_by_subcorpus.md
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

import pandas as pd


DEFAULT_PROJECT = Path.cwd().name
DEFAULT_OUTPUT_DIR = Path("anova_table_md")
CURRENT_PROJECT = "cl_st1_ph2_adilson"
CURRENT_SAS_OUTPUT_DIR = (
    Path("sas")
    / "cl_st1_ph2_adilson_additive_step3"
    / "output_cl_st1_ph2_adilson_additive_step3"
)
FACTORS = tuple(f"f{number}" for number in range(1, 6))


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate an ANOVA Markdown table from Phase 2 SAS CSV outputs."
    )

    parser.add_argument(
        "--project",
        default=None,
        help=(
            "Optional legacy project-path override; when supplied, reads "
            "sas/output_<project>."
        ),
    )
    parser.add_argument(
        "--sas-output-dir",
        default=None,
        help=(
            "Directory containing SAS outputs. Default: the current project's "
            "extracted additive output folder (or the legacy sas/output_<project> path)."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory to save the Markdown table. Default: anova_table_md.",
    )

    return parser.parse_args()


def resolve_sas_output_dir(
    project: str,
    sas_output_dir_arg: str | None,
    *,
    legacy_project_override: bool = False,
) -> Path:
    """Resolve the SAS output directory."""
    if sas_output_dir_arg is not None:
        return Path(sas_output_dir_arg)
    if project == CURRENT_PROJECT and not legacy_project_override:
        return CURRENT_SAS_OUTPUT_DIR
    return Path("sas") / f"output_{project}"


def require_column(
    df: pd.DataFrame, candidates: list[str], file_path: Path, label: str
) -> str:
    """Return exactly one matching column or fail with a useful message."""
    candidate_names = {candidate.strip().lower() for candidate in candidates}
    matches = [
        str(column)
        for column in df.columns
        if str(column).strip().lower() in candidate_names
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected one {label} column in {file_path}; found {len(matches)}."
        )
    return matches[0]


def read_export(file_path: Path) -> pd.DataFrame:
    """Read an export as strings so SAS p-value inequalities are preserved."""
    if not file_path.is_file():
        raise FileNotFoundError(f"Required SAS export not found: {file_path}")
    try:
        return pd.read_csv(file_path, dtype=str, keep_default_na=False)
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise ValueError(f"Could not read SAS export {file_path}: {exc}") from exc


def parse_finite_number(value: str, label: str, file_path: Path) -> float:
    """Parse a finite numeric value from an SAS export."""
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {label} in {file_path}: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Non-finite {label} in {file_path}: {value!r}")
    return number


def validate_p_value(value: str, file_path: Path) -> str:
    """Validate and preserve numeric or SAS inequality p-value notation."""
    p_value = str(value).strip().replace("&lt;", "<").replace("&gt;", ">")
    number_pattern = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
    match = re.fullmatch(rf"(?:(<=|>=|<|>)\s*)?({number_pattern})", p_value)
    if match is None:
        raise ValueError(f"Invalid p-value in {file_path}: {value!r}")
    probability = parse_finite_number(match.group(2), "p-value", file_path)
    if not 0 <= probability <= 1:
        raise ValueError(f"p-value outside [0, 1] in {file_path}: {value!r}")
    return p_value


def extract_anova_stats(anova_file: Path, expected_factor: str) -> tuple[str, str]:
    """Extract the single Type III subcorpus effect from one ANOVA export."""
    df = read_export(anova_file)
    dependent_col = require_column(df, ["Dependent"], anova_file, "dependent")
    hypothesis_col = require_column(
        df, ["HypothesisType"], anova_file, "hypothesis type"
    )
    source_col = require_column(df, ["Source"], anova_file, "source")
    f_col = require_column(df, ["FValue", "F Value", "F"], anova_file, "F value")
    p_col = require_column(df, ["ProbF", "Pr > F", "p"], anova_file, "p-value")

    type_iii_subcorpus = df[
        df[hypothesis_col].astype(str).str.strip().eq("3")
        & df[source_col].astype(str).str.strip().str.lower().eq("subcorpus")
    ]
    if len(type_iii_subcorpus) != 1:
        raise ValueError(
            f"Expected exactly one Type III subcorpus row in {anova_file}; "
            f"found {len(type_iii_subcorpus)}."
        )

    row = type_iii_subcorpus.iloc[0]
    dependent = str(row[dependent_col]).strip().lower()
    if dependent != expected_factor:
        raise ValueError(
            f"Expected dependent factor {expected_factor} in {anova_file}; "
            f"found {row[dependent_col]!r}."
        )

    f_value = str(row[f_col]).strip()
    f_number = parse_finite_number(f_value, "F value", anova_file)
    if f_number < 0:
        raise ValueError(f"Negative F value in {anova_file}: {f_value!r}")
    p_value = validate_p_value(row[p_col], anova_file)
    return f_value, p_value


def extract_r2(r2_file: Path) -> str:
    """Extract the single valid R² percentage from one SAS fit-statistics CSV."""
    df = read_export(r2_file)
    r2_col = require_column(df, ["R-Square", "RSquare", "R2", "R²"], r2_file, "R²")
    if len(df) != 1:
        raise ValueError(
            f"Expected exactly one R² row in {r2_file}; found {len(df)}."
        )

    r2 = parse_finite_number(df.iloc[0][r2_col], "R²", r2_file)
    if not 0 <= r2 <= 1:
        raise ValueError(f"R² outside [0, 1] in {r2_file}: {r2!r}")
    return f"{r2 * 100:.2f}"


def main() -> None:
    """Build the ANOVA-by-subcorpus Markdown table."""
    args = parse_args()

    project = args.project or DEFAULT_PROJECT
    sas_output_dir = resolve_sas_output_dir(
        project,
        args.sas_output_dir,
        legacy_project_override=args.project is not None,
    )
    output_dir = Path(args.output_dir)

    if not sas_output_dir.is_dir():
        raise FileNotFoundError(f"SAS output directory not found: {sas_output_dir}")

    rows: list[dict[str, str]] = []

    for factor in FACTORS:
        anova_file = sas_output_dir / f"anova_subcorpus_{factor}.csv"
        r2_file = sas_output_dir / f"r2_subcorpus_{factor}.csv"

        f_value, p_value = extract_anova_stats(anova_file, factor)
        r2_pct = extract_r2(r2_file)

        rows.append(
            {
                "Dimension": factor.removeprefix("f"),
                "F": f_value,
                "p": p_value,
                "R2": r2_pct,
            }
        )

    out_file = output_dir / "anova_by_subcorpus.md"
    if out_file.exists() or out_file.is_symlink():
        raise FileExistsError(
            f"Refusing to overwrite existing report: {out_file}"
        )

    md_lines = [
        "Table: ANOVA by Subcorpus",
        "",
        "| Dimension | F | p | R² % |",
        "|---|---:|---:|---:|",
    ]

    for row in rows:
        md_lines.append(
            f"| {row['Dimension']} | {row['F']} | {row['p']} | {row['R2']} |"
        )

    md_lines.extend(
        (
            "",
            "The table reports the Type III `subcorpus` effect from the ordinary "
            "one-way ANOVA for each factor. It does not report Welch tests or "
            "Tukey-adjusted pairwise comparisons.",
        )
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    with out_file.open("x", encoding="utf-8") as report:
        report.write("\n".join(md_lines) + "\n")
    print(f"✓ Created {out_file}")


if __name__ == "__main__":
    main()