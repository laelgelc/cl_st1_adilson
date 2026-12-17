import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "compute_dfm_normalised.py"


class ComputeDfmNormalisedTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.tagset = self.root / "tagset.md"
        self.tagset.write_text("1. first tag\n2. second tag\n", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_script(self, input_dir, output_path, *extra_args, cwd=None):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--input-dir",
                str(input_dir),
                "--output-dir",
                str(output_path),
                "--tagset",
                str(self.tagset),
                *extra_args,
            ],
            capture_output=True,
            text=True,
            check=False,
            cwd=cwd,
        )

    def read_rows(self, output_path):
        with output_path.open(encoding="utf-8", newline="") as output_file:
            reader = csv.DictReader(output_file, delimiter="\t")
            return reader.fieldnames, list(reader)

    def test_subcorpus_column_and_normalised_counts_for_each_input_directory(self):
        for subcorpus in ("didactic_1", "didactic_2", "spontaneous"):
            with self.subTest(subcorpus=subcorpus):
                input_dir = self.root / subcorpus
                input_dir.mkdir()
                (input_dir / "dialogue.txt").write_text(
                    "first {1, 999} second {1, 2}\n", encoding="utf-8"
                )
                (input_dir / "ignored.md").write_text(
                    "ignored {2}\n", encoding="utf-8"
                )
                output_path = self.root / f"{subcorpus}.tsv"

                result = self.run_script(
                    input_dir, output_path, "--extensions", ".txt"
                )

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("999: 1", result.stderr)
                fieldnames, rows = self.read_rows(output_path)
                self.assertEqual(
                    fieldnames, ["filename", "subcorpus", "wcount", "v001", "v002"]
                )
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["subcorpus"], subcorpus)
                self.assertEqual(rows[0]["wcount"], "2")
                self.assertEqual(rows[0]["v001"], "1000")
                self.assertEqual(rows[0]["v002"], "500")

    def test_recursive_inputs_use_relative_parent_as_subcorpus(self):
        input_dir = self.root / "didactic_1"
        nested_dir = input_dir / "unit" / "section"
        nested_dir.mkdir(parents=True)
        (input_dir / "root.txt").write_text("root {1}\n", encoding="utf-8")
        (nested_dir / "nested.txt").write_text("nested {2}\n", encoding="utf-8")
        output_path = self.root / "recursive.tsv"

        result = self.run_script(
            input_dir, output_path, "--extensions", ".txt", "--recursive"
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        _, rows = self.read_rows(output_path)
        self.assertEqual(
            {row["filename"]: row["subcorpus"] for row in rows},
            {"root.txt": "didactic_1", "nested.txt": "unit/section"},
        )

    def test_dot_input_directory_uses_its_actual_name(self):
        input_dir = self.root / "spontaneous"
        input_dir.mkdir()
        (input_dir / "dialogue.txt").write_text("text {1}\n", encoding="utf-8")
        output_path = self.root / "dot-input.tsv"

        result = self.run_script(
            Path("."), output_path, "--extensions", ".txt", cwd=input_dir
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        _, rows = self.read_rows(output_path)
        self.assertEqual(rows[0]["subcorpus"], "spontaneous")

    def test_raw_counts_and_zero_annotation_warning(self):
        input_dir = self.root / "spontaneous"
        input_dir.mkdir()
        (input_dir / "dialogue.txt").write_text(
            "annotated {1, 2} {1}; note {FO: value}\n", encoding="utf-8"
        )
        (input_dir / "empty.txt").write_text(
            "no numerical annotations {FO: value}\n", encoding="utf-8"
        )
        output_path = self.root / "raw.tsv"

        result = self.run_script(
            input_dir, output_path, "--extensions", ".txt", "--raw-count"
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("files with zero valid numerical annotation groups", result.stderr)
        _, rows = self.read_rows(output_path)
        by_filename = {row["filename"]: row for row in rows}
        self.assertEqual(by_filename["dialogue.txt"]["wcount"], "2")
        self.assertEqual(by_filename["dialogue.txt"]["v001"], "2")
        self.assertEqual(by_filename["dialogue.txt"]["v002"], "1")
        self.assertEqual(by_filename["empty.txt"]["wcount"], "0")
        self.assertEqual(by_filename["empty.txt"]["v001"], "0")
        self.assertEqual(by_filename["empty.txt"]["v002"], "0")

    def test_no_matching_inputs_returns_an_error_without_output(self):
        input_dir = self.root / "didactic_2"
        input_dir.mkdir()
        (input_dir / "dialogue.txt").write_text("text {1}\n", encoding="utf-8")
        output_path = self.root / "missing.tsv"

        result = self.run_script(input_dir, output_path, "--extensions", ".json")

        self.assertEqual(result.returncode, 1)
        self.assertIn("No input files found", result.stderr)
        self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()