import csv
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = PHASE_DIR.parent
SAS_SCRIPT = PHASE_DIR / "sas" / "cl_st1_ph2_adilson.sas"
TAGSET = PHASE_DIR / "gelc_llm_taggers" / "tagset_es.md"
FIXTURE_SCRIPT = PHASE_DIR / "tests" / "create_sas_tmda_fixture.py"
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


def create_fixture(output_dir):
    return subprocess.run(
        [sys.executable, str(FIXTURE_SCRIPT), "--output-dir", str(output_dir)],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT_DIR,
    )


class SasTmdaContractTests(unittest.TestCase):
    def test_analysis_isolated_from_didactic_2_and_uses_reference_logic(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()

        self.assertIn("%let tmda_mode = full;", source)
        self.assertIn("%let extractfactors = 9;", source)
        self.assertIn("data tmda_base_corpus;", source)
        self.assertIn("set base_corpus;", source)
        self.assertIn("if not missing(wcount) and wcount > 0;", source)
        self.assertIn("data zero_denominator_rows;", source)
        self.assertIn("set all_subcorpora;", source)
        self.assertIn("didactic2_count ne &didactic2_combined_count", source)
        self.assertIn("where subcorpus not in ('didactic_1', 'spontaneous')", source)
        self.assertIn("drop wcount v900-v919;", source)
        self.assertIn("method=principal scree", source)
        self.assertIn("priors=smc", source)
        self.assertIn("rotate=promax", source)
        self.assertIn("communalcutoff = .15", source)
        self.assertIn("minloading = .3", source)
        self.assertIn("pole=sign(primary_loading);", source)
        self.assertIn("selection_status='tied'", source)
        self.assertIn("proc stdize data=tmda_score_source method=std", source)
        self.assertIn("if &score_count ne &model_count", source)
        self.assertIn("if %sysfunc(fileexist(", source)
        self.assertIn("%let export_results = n;", source)
        self.assertNotRegex(source, r"\bproc\s+zip\b|\bfdelete\s*\(")

    def test_synthetic_tmda_fixture_has_modelable_schema_and_expected_edges(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "fixture"
            result = create_fixture(output_dir)
            self.assertEqual(result.returncode, 0, result.stderr)

            for subcorpus in ("didactic_1", "didactic_2", "spontaneous"):
                path = output_dir / f"{subcorpus}_counts.tsv"
                with path.open(encoding="utf-8", newline="") as matrix:
                    reader = csv.DictReader(matrix, delimiter="\t")
                    rows = list(reader)

                self.assertEqual(reader.fieldnames, tagset_header())
                self.assertEqual(len(rows), 60)
                self.assertEqual({row["subcorpus"] for row in rows}, {subcorpus})
                self.assertEqual(sum(float(row["wcount"]) <= 0 for row in rows), 1)
                zero_denominator_row = next(
                    row for row in rows if float(row["wcount"]) <= 0
                )
                self.assertTrue(
                    all(
                        float(zero_denominator_row[feature]) == 0
                        for feature in reader.fieldnames[3:]
                    )
                )
                self.assertTrue(all(float(row["v900"]) > 0 for row in rows[1:]))
                self.assertTrue(all(float(row["wcount"]) > 0 for row in rows[1:]))

                active_features = [
                    feature
                    for feature in reader.fieldnames[3:]
                    if not feature.startswith("v9")
                ][:36]
                self.assertTrue(
                    all(
                        len({row[feature] for row in rows[1:]}) > 1
                        for feature in active_features
                    )
                )

    def test_tmda_fixture_generator_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "fixture"
            output_dir.mkdir()
            result = create_fixture(output_dir)

            self.assertEqual(result.returncode, 2)
            self.assertIn("already exists", result.stderr)
            self.assertEqual(list(output_dir.iterdir()), [])


if __name__ == "__main__":
    unittest.main()