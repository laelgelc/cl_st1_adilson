"""Create deterministic synthetic Spanish DFM matrices for SAS TMDA checks."""

import argparse
import csv
import random
import re
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
TAGSET_PATH = PHASE_DIR / "gelc_llm_taggers" / "tagset_es.md"
TAG_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\.\s+", re.MULTILINE)
SUBCORPORA = ("didactic_1", "didactic_2", "spontaneous")
DOCUMENTS_PER_SUBCORPUS = 60
ACTIVE_FEATURES = 36
FACTOR_GROUPS = 9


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
    """Write three 60-row matrices, refusing to replace an existing directory."""
    if output_dir.exists():
        raise FileExistsError(f"Output directory already exists: {output_dir}")

    output_dir.mkdir(parents=True)
    features = feature_variables()
    header = ["filename", "subcorpus", "wcount", *features]
    active_features = [feature for feature in features if not feature.startswith("v9")][
        :ACTIVE_FEATURES
    ]
    if len(active_features) < ACTIVE_FEATURES:
        raise ValueError("The Spanish tagset does not contain enough analysis features")

    rng = random.Random(20261219)
    for subcorpus in SUBCORPORA:
        output_path = output_dir / f"{subcorpus}_counts.tsv"
        with output_path.open("w", encoding="utf-8", newline="") as output_file:
            writer = csv.DictWriter(
                output_file,
                fieldnames=header,
                delimiter="\t",
                lineterminator="\n",
            )
            writer.writeheader()
            for document_index in range(DOCUMENTS_PER_SUBCORPUS):
                wcount = 0 if document_index == 0 else 100 + document_index
                row = {feature: "0" for feature in features}
                row.update(
                    {
                        "filename": f"{subcorpus}_{document_index + 1:03d}.txt",
                        "subcorpus": subcorpus,
                        "wcount": str(wcount),
                    }
                )
                if wcount > 0 and document_index > 1:
                    latent_scores = [rng.gauss(0, 1) for _ in range(FACTOR_GROUPS)]
                    for feature_index, feature in enumerate(active_features):
                        latent_score = latent_scores[feature_index // 4]
                        value = max(0.1, 30 + 8 * latent_score + 2.5 * rng.gauss(0, 1))
                        row[feature] = f"{value:.8f}"
                    row["v900"] = str(1_000 + (document_index % 2) * 500)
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
    except (FileExistsError, ValueError) as error:
        parser.error(str(error))
    print(f"Created synthetic SAS TMDA fixture in {args.output_dir}")


if __name__ == "__main__":
    main()