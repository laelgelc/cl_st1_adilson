import csv
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = PHASE_DIR.parent
SAS_SCRIPT = (
    PHASE_DIR / "sas" / "cl_st1_ph2_adilson" / "cl_st1_ph2_adilson.sas"
)
TAGSET = PHASE_DIR / "gelc_llm_taggers" / "tagset_es.md"
FIXTURE_SCRIPT = PHASE_DIR / "tests" / "create_sas_ingestion_fixture.py"
MATRIX_PATHS = (
    PHASE_DIR / "sas" / "cl_st1_ph2_adilson" / "didactic_1_counts.tsv",
    PHASE_DIR / "sas" / "cl_st1_ph2_adilson" / "didactic_2_counts.tsv",
    PHASE_DIR / "sas" / "cl_st1_ph2_adilson" / "spontaneous_counts.tsv",
)
TAG_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\.\s+", re.MULTILINE)


def tagset_header():
    tags = TAG_RE.findall(TAGSET.read_text(encoding="utf-8"))
    features = [
        f"v{int(tag.split('.')[0]):03d}_{tag.split('.')[1]}"
        if "." in tag
        else f"v{int(tag):03d}"
        for tag in tags
    ]
    return ["filename", "subcorpus", "wcount", *features]


def expand_sas_feature_ranges(source):
    match = re.search(
        r"(?is)\binput\s+filename\s*:\$256\.\s+subcorpus\s*:\$16\."
        r"\s+wcount\s+(.*?)\s*;",
        source,
    )
    if not match:
        raise AssertionError("Could not find the SAS DFM INPUT feature list")

    expanded = []
    for token in match.group(1).split():
        decimal_range = re.fullmatch(r"(v\d{3})_(\d+)-(v\d{3})_(\d+)", token)
        integer_range = re.fullmatch(r"v(\d{3})-v(\d{3})", token)
        if decimal_range:
            start_base, start, end_base, end = decimal_range.groups()
            if start_base != end_base:
                raise AssertionError(f"Invalid decimal feature range: {token}")
            expanded.extend(
                f"{start_base}_{number}"
                for number in range(int(start), int(end) + 1)
            )
        elif integer_range:
            start, end = map(int, integer_range.groups())
            expanded.extend(f"v{number:03d}" for number in range(start, end + 1))
        else:
            expanded.append(token)
    return expanded


class SasIngestionContractTests(unittest.TestCase):
    def test_sas_import_ranges_match_tagset_and_all_matrix_headers(self):
        expected_header = tagset_header()
        expected_features = expected_header[3:]
        source = SAS_SCRIPT.read_text(encoding="utf-8")

        self.assertEqual(expand_sas_feature_ranges(source), expected_features)
        for matrix_path in MATRIX_PATHS:
            with self.subTest(matrix=matrix_path.name):
                with matrix_path.open(encoding="utf-8", newline="") as matrix:
                    self.assertEqual(
                        next(csv.reader(matrix, delimiter="\t")), expected_header
                    )

    def test_sas_script_keeps_groups_separate_and_adds_tmda_without_legacy_cleanup(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()

        self.assertIn("data base_corpus;", source)
        self.assertIn("set didactic_1 spontaneous;", source)
        self.assertIn("data all_subcorpora;", source)
        self.assertIn("set didactic_1 didactic_2 spontaneous;", source)
        self.assertIn("having count(*) > 1", source)
        self.assertRegex(
            source,
            r"data\s+base_corpus_no_sum_v\s*\(\s*drop\s*=\s*wcount\s+v900-v919\s*\)\s*;"
            r"\s*set\s+base_corpus\s*;",
        )
        self.assertRegex(
            source,
            r"data\s+base_corpus_factor_input\s*;\s*"
            r"set\s+base_corpus_no_sum_v\s*;\s*drop\s+&zerovar\s+v142\s+v143\s*;",
        )
        self.assertRegex(
            source,
            r"(?s)proc\s+factor\s+outstat\s*=\s*fout\s+"
            r"data\s*=\s*base_corpus_factor_input\s+"
            r"method\s*=\s*principal\s+scree.*?nfactors\s*=\s*100",
        )
        self.assertRegex(
            source,
            r"data\s+base_corpus_no_low_c\s*;\s*"
            r"set\s+base_corpus_factor_input\s*;\s*drop\s+&names\s*;",
        )
        self.assertRegex(
            source,
            r"data\s+base_corpus_sum_check\s*;\s*"
            r"set\s+base_corpus_no_low_c\s*;",
        )
        self.assertRegex(
            source,
            r"(?s)proc\s+factor\s+outstat\s*=\s*rotatedfinal\s+"
            r"data\s*=\s*base_corpus_sum_check.*?rotate\s*=\s*promax",
        )
        self.assertIn("rotate=promax", source)
        self.assertNotRegex(source, r"\bproc\s+(corr|reg)\b")
        self.assertNotRegex(source, r"\bproc\s+zip\b|\bfdelete\s*\(")

    def test_synthetic_fixture_has_full_schema_group_labels_and_sentinels(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "fixture"
            result = subprocess.run(
                [sys.executable, str(FIXTURE_SCRIPT), "--output-dir", str(output_dir)],
                capture_output=True,
                text=True,
                check=False,
                cwd=ROOT_DIR,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            expected_header = tagset_header()
            for group_index, subcorpus in enumerate(
                ("didactic_1", "didactic_2", "spontaneous"), start=1
            ):
                path = output_dir / f"{subcorpus}_counts.tsv"
                with path.open(encoding="utf-8", newline="") as fixture:
                    reader = csv.DictReader(fixture, delimiter="\t")
                    rows = list(reader)
                self.assertEqual(reader.fieldnames, expected_header)
                self.assertEqual(len(rows), 2)
                self.assertEqual({row["subcorpus"] for row in rows}, {subcorpus})
                self.assertEqual(rows[0]["filename"], "synthetic_shared.txt")
                self.assertEqual(rows[0]["v001"], str(group_index * 100 + 1))
                self.assertEqual(rows[0]["v008_1"], str(group_index * 1_000 + 1))
                self.assertEqual(rows[0]["v900"], str(group_index * 10_000 + 1))

    def test_fixture_generator_refuses_to_overwrite_an_existing_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "fixture"
            output_dir.mkdir()
            result = subprocess.run(
                [sys.executable, str(FIXTURE_SCRIPT), "--output-dir", str(output_dir)],
                capture_output=True,
                text=True,
                check=False,
                cwd=ROOT_DIR,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("already exists", result.stderr)
            self.assertEqual(list(output_dir.iterdir()), [])


if __name__ == "__main__":
    unittest.main()