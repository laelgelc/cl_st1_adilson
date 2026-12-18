"""Create synthetic Spanish DFM TSVs for checking the SAS import on SAS OnDemand."""

import argparse
import csv
import re
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
TAGSET_PATH = PHASE_DIR / "gelc_llm_taggers" / "tagset_es.md"
TAG_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\.\s+", re.MULTILINE)
SUBCORPORA = ("didactic_1", "didactic_2", "spontaneous")


def feature_variables():
    """Return the SAS-safe feature names in tagset order."""
    tags = TAG_RE.findall(TAGSET_PATH.read_text(encoding="utf-8"))
    return [
        f"v{int(tag.split('.')[0]):03d}_{tag.split('.')[1]}"
        if "." in tag
        else f"v{int(tag):03d}"
        for tag in tags
    ]


def write_fixture(output_dir: Path):
    """Write three two-row matrices, refusing to replace an existing directory."""
    if output_dir.exists():
        raise FileExistsError(f"Output directory already exists: {output_dir}")

    output_dir.mkdir(parents=True)
    features = feature_variables()
    header = ["filename", "subcorpus", "wcount", *features]

    for group_index, subcorpus in enumerate(SUBCORPORA, start=1):
        output_path = output_dir / f"{subcorpus}_counts.tsv"
        with output_path.open("w", encoding="utf-8", newline="") as output_file:
            writer = csv.DictWriter(
                output_file,
                fieldnames=header,
                delimiter="\t",
                lineterminator="\n",
            )
            writer.writeheader()
            for document_index, filename in enumerate(
                ("synthetic_shared.txt", f"{subcorpus}_synthetic.txt"),
                start=1,
            ):
                row = {feature: "0" for feature in features}
                row.update(
                    {
                        "filename": filename,
                        "subcorpus": subcorpus,
                        "wcount": str(100 + group_index * 10 + document_index),
                        "v001": str(group_index * 100 + document_index),
                        "v008_1": str(group_index * 1_000 + document_index),
                        "v900": str(group_index * 10_000 + document_index),
                    }
                )
                writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        required=True,
        type=Path,
        help="New output directory for the three synthetic TSV files.",
    )
    args = parser.parse_args()
    try:
        write_fixture(args.output_dir)
    except FileExistsError as error:
        parser.error(str(error))
    print(f"Created synthetic SAS ingestion fixture in {args.output_dir}")


if __name__ == "__main__":
    main()