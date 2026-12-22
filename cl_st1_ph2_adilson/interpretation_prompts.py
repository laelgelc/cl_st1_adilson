#!/usr/bin/env python3
"""Build local TMDA interpretation prompts from the Phase 2 outputs."""

from __future__ import annotations

import argparse
import csv
import math
import re
import string
from dataclasses import dataclass
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROJECT = PHASE_DIR.name
DEFAULT_SUBCORPORA = ("didactic_1", "didactic_2", "spontaneous")
FACTORS = tuple(f"f{number}" for number in range(1, 6))
POLES = ("pos", "neg")
TEMPLATE_PLACEHOLDERS = {
    "factor", "pole", "loadings", "subcorpus_means", "examples"
}
DEFAULT_EXAMPLES_DIR = Path("examples_md_section6")
DEFAULT_TEMPLATE_FILE = Path("prompts/tmda_interpretation_prompt.txt")
DEFAULT_TAGSET_FILE = Path("gelc_llm_taggers/tagset_es.md")
DEFAULT_OUTPUT_DIR = Path("interpretation_prompts_section8")


@dataclass(frozen=True)
class Example:
    subcorpus: str
    filename: str
    score: float
    tagged_filepath: str
    original_filepath: str
    loading_features: str
    original_text: str
    tagged_text: str


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Build local TMDA interpretation prompts for the five factors."
    )
    parser.add_argument("--project", default=DEFAULT_PROJECT)
    parser.add_argument(
        "--sas-output-dir",
        help="SAS export directory; defaults to the extracted additive Section 3 outputs.",
    )
    parser.add_argument("--loadings-file", help="Override the SAS loading CSV path.")
    parser.add_argument("--means-file", help="Override the SAS register-means CSV path.")
    parser.add_argument(
        "--examples-dir",
        default=str(DEFAULT_EXAMPLES_DIR),
        help="Section 6 Markdown examples directory (default: examples_md_section6).",
    )
    parser.add_argument(
        "--template-file",
        default=str(DEFAULT_TEMPLATE_FILE),
        help="Prompt template file (default: prompts/tmda_interpretation_prompt.txt).",
    )
    parser.add_argument(
        "--tagset-file",
        default=str(DEFAULT_TAGSET_FILE),
        help="Spanish feature tagset used to label loading codes.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="New directory for the ten prompts; existing paths are never overwritten.",
    )
    parser.add_argument(
        "--examples-per-subcorpus",
        type=int,
        help="Optional maximum examples per subcorpus and pole; default includes all.",
    )
    parser.add_argument(
        "--text-lines",
        type=int,
        help="Optional maximum lines from each original and tagged excerpt; default includes all lines.",
    )
    return parser.parse_args()


def resolve_phase_path(path: str | Path) -> Path:
    """Resolve a path relative to the phase directory unless it is absolute."""
    path = Path(path)
    return path if path.is_absolute() else PHASE_DIR / path


def resolve_sas_output_dir(project: str, sas_output_dir: str | None) -> Path:
    """Resolve the extracted additive SAS output directory."""
    if not re.fullmatch(r"[A-Za-z0-9_]+", project):
        raise ValueError("--project may contain only letters, numbers and underscores")
    if sas_output_dir:
        return resolve_phase_path(sas_output_dir)
    return (
        PHASE_DIR / "sas" / f"{project}_additive_step3"
        / f"output_{project}_additive_step3"
    )


def ensure_new_output_directory(output_dir: Path) -> None:
    """Refuse existing paths, including symbolic links, to protect prior work."""
    if output_dir.exists() or output_dir.is_symlink():
        raise FileExistsError(
            f"Output path already exists; choose a new path to avoid overwriting: {output_dir}"
        )


def read_csv_rows(path: Path, required_columns: set[str]) -> list[dict[str, str]]:
    """Read a CSV after checking its header and row shape."""
    if not path.is_file():
        raise FileNotFoundError(f"Required CSV file not found: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError(f"Duplicate column names in {path}")
        missing = required_columns - set(headers)
        if missing:
            raise ValueError(
                f"{path} is missing required columns: {', '.join(sorted(missing))}"
            )
        rows = []
        for line_number, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row {line_number} in {path}")
            rows.append(row)
    return rows


def finite_number(value: str, description: str) -> float:
    """Parse a finite numeric value or raise a contextual validation error."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {description}: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Non-finite {description}: {value!r}")
    return number


def load_means(path: Path) -> dict[str, dict[str, float | int]]:
    """Load complete factor means for the three expected subcorpora."""
    required = {"subcorpus", "document_count"} | {
        f"{factor}_mean" for factor in FACTORS
    }
    rows = read_csv_rows(path, required)
    means: dict[str, dict[str, float | int]] = {}
    for row in rows:
        group = row["subcorpus"].strip()
        if group not in DEFAULT_SUBCORPORA:
            raise ValueError(f"Unexpected subcorpus in {path}: {group!r}")
        if group in means:
            raise ValueError(f"Duplicate means row for subcorpus {group!r} in {path}")
        try:
            count = int(row["document_count"])
        except ValueError as exc:
            raise ValueError(f"Invalid document_count for {group!r} in {path}") from exc
        if count <= 0:
            raise ValueError(f"document_count must be positive for {group!r} in {path}")
        values: dict[str, float | int] = {"document_count": count}
        for factor in FACTORS:
            values[factor] = finite_number(
                row[f"{factor}_mean"], f"{factor} mean for {group}"
            )
        means[group] = values
    if set(means) != set(DEFAULT_SUBCORPORA):
        missing = set(DEFAULT_SUBCORPORA) - set(means)
        raise ValueError(f"Means CSV must contain all three subcorpora; missing {sorted(missing)}")
    return means


def load_tagset(path: Path) -> dict[str, str]:
    """Read numbered Spanish feature descriptions from the tagset Markdown."""
    if not path.is_file():
        raise FileNotFoundError(f"Spanish tagset file not found: {path}")
    descriptions: dict[str, str] = {}
    pattern = re.compile(r"^\s*(\d+(?:\.\d+)?)\.\s+(.+?)\s*$")
    for line in path.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if not match:
            continue
        raw_code, description = match.groups()
        if "." in raw_code:
            major, minor = raw_code.split(".", maxsplit=1)
            code = f"v{int(major):03d}_{minor}"
        else:
            code = f"v{int(raw_code):03d}"
        descriptions[code] = description.strip()
    if not descriptions:
        raise ValueError(f"No numbered feature descriptions found in {path}")
    return descriptions


def load_loadings(
    path: Path, descriptions: dict[str, str]
) -> dict[str, dict[str, list[dict[str, str | float]]]]:
    """Load primary and secondary feature loadings for every factor pole."""
    required = {"type", "_NAME_", "loading", "table"}
    rows = read_csv_rows(path, required)
    loadings = {
        factor: {pole: [] for pole in POLES}
        for factor in FACTORS
    }
    seen: set[tuple[str, str, str, str]] = set()
    for row in rows:
        kind = row["type"].strip().lower()
        if kind not in {"primary", "secondary"}:
            raise ValueError(f"Invalid loading type in {path}: {kind!r}")
        code = row["_NAME_"].strip()
        if code not in descriptions:
            raise ValueError(f"Loading feature {code!r} has no Spanish tagset label")
        match = re.fullmatch(r"(f\d+)(pos|neg)", row["table"].strip().lower())
        if not match or match.group(1) not in FACTORS:
            raise ValueError(f"Invalid factor-pole table label in {path}: {row['table']!r}")
        factor, pole = match.groups()
        value = finite_number(row["loading"], f"loading for {code}")
        if (pole == "pos" and value <= 0) or (pole == "neg" and value >= 0):
            raise ValueError(f"Loading sign conflicts with {row['table']}: {code}={value}")
        key = (kind, factor, pole, code)
        if key in seen:
            raise ValueError(f"Duplicate {kind} loading for {code} in {row['table']}")
        seen.add(key)
        loadings[factor][pole].append(
            {"type": kind, "code": code, "label": descriptions[code], "loading": value}
        )
    for factor in FACTORS:
        if not any(loadings[factor][pole] for pole in POLES):
            raise ValueError(f"No feature loadings found for {factor} in {path}")
    return loadings


def validate_template(template: str) -> None:
    """Require exactly the agreed five placeholders and valid format syntax."""
    try:
        fields = []
        for _, field, format_spec, conversion in string.Formatter().parse(template):
            if field is not None:
                if format_spec or conversion:
                    raise ValueError("Template placeholders may not use format options")
                fields.append(field)
    except ValueError as exc:
        raise ValueError(f"Invalid prompt template: {exc}") from exc
    if set(fields) != TEMPLATE_PLACEHOLDERS:
        raise ValueError(
            "Prompt template must use exactly these placeholders: "
            + ", ".join(sorted(TEMPLATE_PLACEHOLDERS))
        )


def natural_sort_key(value: str) -> list[int | str]:
    """Sort example names in human numerical order."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", value)
    ]


def parse_example(path: Path, factor_pole: str) -> Example:
    """Validate and parse one Section 6 Markdown example."""
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Cannot read example {path}: {exc}") from exc
    original_heading = "## Original untagged text"
    tagged_heading = "## Tagged text"
    if content.count(original_heading) != 1 or content.count(tagged_heading) != 1:
        raise ValueError(f"Example must contain one original and one tagged section: {path}")
    original_index = content.index(original_heading)
    tagged_index = content.index(tagged_heading)
    if original_index >= tagged_index:
        raise ValueError(f"Original section must precede tagged section: {path}")

    metadata: dict[str, str] = {}
    for line in content[:original_index].splitlines():
        match = re.fullmatch(r"\*\*(.+?):\*\*\s*(.*?)\s*", line)
        if match:
            key, value = match.groups()
            if key in metadata:
                raise ValueError(f"Duplicate metadata field {key!r} in {path}")
            metadata[key] = value.strip()

    required = {"Subcorpus", "Filename", "Tagged filepath", "Original filepath"}
    if not required.issubset(metadata):
        raise ValueError(f"Example is missing metadata {sorted(required - set(metadata))}: {path}")
    group = metadata["Subcorpus"]
    if group not in DEFAULT_SUBCORPORA:
        raise ValueError(f"Unexpected subcorpus {group!r} in {path}")
    if not metadata["Filename"]:
        raise ValueError(f"Empty filename metadata in {path}")
    score_key = f"Score ({factor_pole})"
    if score_key not in metadata:
        raise ValueError(f"Example score must be labelled {score_key!r}: {path}")
    score = finite_number(metadata[score_key], f"example score in {path}")
    loading_keys = [key for key in metadata if key.startswith(f"Loading features ({factor_pole})")]
    if len(loading_keys) != 1:
        raise ValueError(f"Expected one loading-features field for {factor_pole} in {path}")

    original_text = content[original_index + len(original_heading):tagged_index].strip()
    tagged_text = content[tagged_index + len(tagged_heading):].strip()
    if not original_text:
        raise ValueError(f"Original text section is empty in {path}")
    if not tagged_text:
        raise ValueError(f"Tagged text section is empty in {path}")
    return Example(
        subcorpus=group,
        filename=metadata["Filename"],
        score=score,
        tagged_filepath=metadata["Tagged filepath"],
        original_filepath=metadata["Original filepath"],
        loading_features=f"{loading_keys[0]}: {metadata[loading_keys[0]]}",
        original_text=original_text,
        tagged_text=tagged_text,
    )


def load_examples(
    examples_dir: Path, examples_per_subcorpus: int | None
) -> tuple[dict[str, list[Example]], list[str]]:
    """Read examples for all ten poles and report group coverage shortfalls."""
    if not examples_dir.is_dir():
        raise FileNotFoundError(f"Section 6 examples directory not found: {examples_dir}")
    grouped: dict[str, list[Example]] = {}
    notices: list[str] = []
    for factor in FACTORS:
        for pole in POLES:
            factor_pole = f"{factor}_{pole}"
            pole_dir = examples_dir / factor_pole
            files = sorted(pole_dir.glob("*.md"), key=lambda path: natural_sort_key(path.name)) \
                if pole_dir.is_dir() else []
            if not pole_dir.is_dir():
                notices.append(f"{factor_pole}: example directory is missing")
            parsed = [parse_example(path, factor_pole) for path in files]
            seen: set[tuple[str, str]] = set()
            for example in parsed:
                identifier = (example.subcorpus, example.filename)
                if identifier in seen:
                    raise ValueError(f"Duplicate example {identifier} in {pole_dir}")
                seen.add(identifier)
            selected: list[Example] = []
            for group in DEFAULT_SUBCORPORA:
                available = [example for example in parsed if example.subcorpus == group]
                kept = available if examples_per_subcorpus is None else available[:examples_per_subcorpus]
                selected.extend(kept)
                if not available:
                    notices.append(f"{factor_pole}/{group}: no examples available")
                elif len(kept) < len(available):
                    notices.append(
                        f"{factor_pole}/{group}: included {len(kept)} of {len(available)} examples (limit)"
                    )
            grouped[factor_pole] = selected
    return grouped, notices


def format_loadings(
    factor: str, pole: str,
    all_loadings: dict[str, dict[str, list[dict[str, str | float]]]],
) -> str:
    """Render target-pole loadings and opposite-pole context without conflation."""
    target = all_loadings[factor][pole]
    opposite_pole = "neg" if pole == "pos" else "pos"
    opposite = all_loadings[factor][opposite_pole]
    pole_word = "positive" if pole == "pos" else "negative"
    if not target:
        lines = [f"No features load on the {pole_word} target pole in the supplied loading table."]
    else:
        lines = []
        for kind in ("primary", "secondary"):
            entries = [item for item in target if item["type"] == kind]
            if entries:
                lines.append(f"{kind.title()} loadings:")
                lines.extend(
                    f"- {item['code']} — {item['label']} (loading {float(item['loading']):+.3f})"
                    for item in entries
                )
    if opposite:
        lines.append(f"Opposite-pole context only ({opposite_pole}; not evidence for the target pole):")
        lines.extend(
            f"- {item['code']} — {item['label']} (loading {float(item['loading']):+.3f}; {item['type']})"
            for item in opposite
        )
    else:
        lines.append(f"No features load on the opposite ({opposite_pole}) pole in the supplied table.")
    return "\n".join(lines)


def format_means(factor: str, means: dict[str, dict[str, float | int]]) -> str:
    """Render document counts and factor means in a stable subcorpus order."""
    return "\n".join(
        f"- {group}: mean {float(means[group][factor]):.10g}; "
        f"documents {means[group]['document_count']}"
        for group in DEFAULT_SUBCORPORA
    )


def limit_text(text: str, line_limit: int | None) -> tuple[str, bool]:
    """Apply an explicit per-section line limit and disclose truncation."""
    lines = text.splitlines()
    if line_limit is None or len(lines) <= line_limit:
        return text, False
    return "\n".join(lines[:line_limit]) + f"\n[Excerpt truncated after {line_limit} lines.]", True


def format_examples(
    factor_pole: str,
    examples: list[Example],
    text_lines: int | None,
) -> str:
    """Render metadata and paired original/tagged text for the template."""
    counts = {group: sum(example.subcorpus == group for example in examples) for group in DEFAULT_SUBCORPORA}
    blocks = [
        "Example coverage (included; groups are retained separately): "
        + "; ".join(f"{group}={counts[group]}" for group in DEFAULT_SUBCORPORA)
    ]
    if not examples:
        blocks.append("No Section 6 examples are available for this factor pole.")
    for number, example in enumerate(examples, start=1):
        original, original_truncated = limit_text(example.original_text, text_lines)
        tagged, tagged_truncated = limit_text(example.tagged_text, text_lines)
        blocks.append(
            f"Example {number}\n"
            f"Subcorpus: {example.subcorpus}\n"
            f"Identifier: {example.filename}\n"
            f"Score for {factor_pole}: {example.score:.10g}\n"
            f"Loading features: {example.loading_features}\n"
            f"Original source: {example.original_filepath}\n"
            f"Tagged source: {example.tagged_filepath}\n"
            f"Original untagged excerpt{' (truncated)' if original_truncated else ''}:\n"
            f"<<< BEGIN ORIGINAL TEXT >>>\n{original}\n<<< END ORIGINAL TEXT >>>\n"
            f"Tagged excerpt{' (truncated)' if tagged_truncated else ''}:\n"
            f"<<< BEGIN TAGGED TEXT >>>\n{tagged}\n<<< END TAGGED TEXT >>>"
        )
    return "\n\n".join(blocks)


def build_prompts(args: argparse.Namespace) -> tuple[dict[str, str], list[str], dict[str, Path]]:
    """Validate the inputs and render one prompt per factor pole."""
    output_dir = resolve_phase_path(args.output_dir)
    ensure_new_output_directory(output_dir)
    sas_output_dir = resolve_sas_output_dir(args.project, args.sas_output_dir)
    loadings_file = resolve_phase_path(args.loadings_file) if args.loadings_file else (
        sas_output_dir / "loadtable_for_interpretation.csv"
    )
    means_file = resolve_phase_path(args.means_file) if args.means_file else (
        sas_output_dir / "additive_register_means.csv"
    )
    examples_dir = resolve_phase_path(args.examples_dir)
    template_file = resolve_phase_path(args.template_file)
    tagset_file = resolve_phase_path(args.tagset_file)
    for label, path in (("template", template_file),):
        if not path.is_file():
            raise FileNotFoundError(f"Prompt {label} file not found: {path}")
    template = template_file.read_text(encoding="utf-8")
    validate_template(template)
    descriptions = load_tagset(tagset_file)
    means = load_means(means_file)
    loadings = load_loadings(loadings_file, descriptions)
    examples, notices = load_examples(examples_dir, args.examples_per_subcorpus)

    prompts: dict[str, str] = {}
    for factor in FACTORS:
        for pole in POLES:
            factor_pole = f"{factor}_{pole}"
            pole_word = "positive" if pole == "pos" else "negative"
            prompts[f"{factor_pole}.txt"] = template.format(
                factor=factor,
                pole=pole_word,
                loadings=format_loadings(factor, pole, loadings),
                subcorpus_means=format_means(factor, means),
                examples=format_examples(factor_pole, examples[factor_pole], args.text_lines),
            ).rstrip() + "\n"
    sources = {
        "output_dir": output_dir,
        "loadings_file": loadings_file,
        "means_file": means_file,
        "examples_dir": examples_dir,
        "template_file": template_file,
        "tagset_file": tagset_file,
    }
    return prompts, notices, sources


def main() -> None:
    """Write ten prompts locally, without submitting dialogue text to a service."""
    args = parse_args()
    if args.examples_per_subcorpus is not None and args.examples_per_subcorpus < 1:
        raise ValueError("--examples-per-subcorpus must be at least 1 when supplied")
    if args.text_lines is not None and args.text_lines < 1:
        raise ValueError("--text-lines must be at least 1 when supplied")
    prompts, notices, sources = build_prompts(args)
    output_dir = sources["output_dir"]
    output_dir.mkdir(parents=True, exist_ok=False)
    for filename, prompt in prompts.items():
        (output_dir / filename).write_text(prompt, encoding="utf-8")
    print(f"Wrote {len(prompts)} prompts to {output_dir}")
    print(f"Loadings: {sources['loadings_file']}")
    print(f"Register means: {sources['means_file']}")
    print(f"Examples: {sources['examples_dir']}")
    for notice in notices:
        print(f"Warning: {notice}")


if __name__ == "__main__":
    main()