import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
SCRIPT = PHASE_DIR / "examples_md.py"


class ExamplesMdCliTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.corpus_dir = self.root / "tagged"
        self.original_corpus_dir = self.root / "original"
        for subcorpus in ("didactic_1", "didactic_2", "spontaneous"):
            (self.corpus_dir / subcorpus).mkdir(parents=True)
            (self.original_corpus_dir / subcorpus).mkdir(parents=True)
        self.scores_file = self.root / "scores.csv"
        self.loadtable_file = self.root / "loadtable.csv"
        self.tagset_file = self.root / "tagset_es.md"
        self.output_dir = self.root / "examples"

        self.loadtable_file.write_text(
            "type,_NAME_,loading,table\n"
            "primary,v001,0.5,f1pos\n"
            "primary,v002,-0.5,f1neg\n"
            "primary,v008_1,0.41,f1pos\n"
            "secondary,v003,0.32,f1pos\n",
            encoding="utf-8",
        )
        self.tagset_file.write_text(
            "1. artículos definidos\n"
            "2. artículos indefinidos\n"
            "8.1. determinantes numerales cardinales\n"
            "3. artículo neutro\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_scores(self, rows):
        with self.scores_file.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=("filename", "subcorpus", "f1")
            )
            writer.writeheader()
            writer.writerows(rows)

    def write_dialogue(self, subcorpus, filename, text=None):
        path = self.corpus_dir / subcorpus / filename
        path.write_text(text or f"Diálogo sintético: {filename}\n", encoding="utf-8")
        return path

    def write_original_dialogue(self, subcorpus, filename, text=None):
        path = self.original_corpus_dir / subcorpus / filename
        path.write_text(text or f"Diálogo original sintético: {filename}\n", encoding="utf-8")
        return path

    def run_cli(self, *, extra_args=(), output_dir=None):
        output_dir = output_dir or self.output_dir
        command = [
            sys.executable,
            str(SCRIPT),
            "--scores-file",
            str(self.scores_file),
            "--loadtable-file",
            str(self.loadtable_file),
            "--corpus-dir",
            str(self.corpus_dir),
            "--original-corpus-dir",
            str(self.original_corpus_dir),
            "--tagset-file",
            str(self.tagset_file),
            "--output-dir",
            str(output_dir),
            "--top-subcorpus-examples",
            "1",
            "--other-subcorpus-examples",
            "1",
            *map(str, extra_args),
        ]
        return subprocess.run(
            command,
            cwd=PHASE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_ranks_all_subcorpora_applies_quotas_and_uses_spanish_primary_labels(self):
        rows = [
            {"filename": "D1_B.txt", "subcorpus": "didactic_1", "f1": 10},
            {"filename": "D1_A.txt", "subcorpus": "didactic_1", "f1": 10},
            {"filename": "D1_LOW.txt", "subcorpus": "didactic_1", "f1": 8},
            {"filename": "D1_ZERO.txt", "subcorpus": "didactic_1", "f1": 0},
            {"filename": "D2_HIGH.txt", "subcorpus": "didactic_2", "f1": 4},
            {"filename": "D2_LOW.txt", "subcorpus": "didactic_2", "f1": -2},
            {"filename": "S_LOW.txt", "subcorpus": "spontaneous", "f1": -5},
            {"filename": "S_HIGH.txt", "subcorpus": "spontaneous", "f1": -3},
        ]
        self.write_scores(rows)
        for row in rows:
            if row["f1"] != 0:
                self.write_dialogue(row["subcorpus"], row["filename"])
        self.write_dialogue(
            "didactic_1",
            "D1_A.txt",
            "Texto en español: artículo definido.\n\nSegunda línea etiquetada.\n",
        )
        self.write_original_dialogue(
            "didactic_1",
            "D1_A.txt",
            "Primera línea original.\nSegunda línea original.\n\nTercera línea original.\n",
        )

        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        positive = sorted((self.output_dir / "f1_pos").glob("*.md"))
        negative = sorted((self.output_dir / "f1_neg").glob("*.md"))
        self.assertEqual(len(positive), 3)
        self.assertEqual(len(negative), 3)
        self.assertIn("Filename:** D1_A.txt", positive[0].read_text(encoding="utf-8"))
        self.assertIn("Subcorpus:** didactic_1", positive[0].read_text(encoding="utf-8"))
        self.assertIn("## Original untagged text", positive[0].read_text(encoding="utf-8"))
        example = positive[0].read_text(encoding="utf-8")
        self.assertIn(
            "Primera línea original.\n\nSegunda línea original.\n\nTercera línea original.",
            example,
        )
        self.assertIn(
            "Texto en español: artículo definido.\n\nSegunda línea etiquetada.",
            example,
        )
        self.assertIn("## Tagged text", example)
        self.assertIn("original/didactic_1/D1_A.txt", example)
        self.assertIn("artículos definidos", example)
        self.assertIn("v008_1 (0.410; determinantes numerales cardinales)", positive[0].read_text(encoding="utf-8"))
        self.assertNotIn("v003", positive[0].read_text(encoding="utf-8"))
        self.assertIn("Filename:** S_HIGH.txt", positive[2].read_text(encoding="utf-8"))
        self.assertIn("Score (f1_pos):** -3.00", positive[2].read_text(encoding="utf-8"))
        self.assertIn("Filename:** S_LOW.txt", negative[0].read_text(encoding="utf-8"))
        self.assertFalse(any("D1_ZERO" in path.read_text(encoding="utf-8") for path in positive + negative))

    def test_missing_dialogues_are_skipped_and_quota_shortfalls_reported(self):
        rows = [
            {"filename": "MISSING.txt", "subcorpus": "didactic_1", "f1": 8},
            {"filename": "D2.txt", "subcorpus": "didactic_2", "f1": 4},
            {"filename": "S.txt", "subcorpus": "spontaneous", "f1": -4},
        ]
        self.write_scores(rows)
        self.write_dialogue("didactic_2", "D2.txt")
        self.write_dialogue("spontaneous", "S.txt")

        result = self.run_cli(
            extra_args=("--top-subcorpus-examples", "2", "--other-subcorpus-examples", "1")
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Missing dialogue file: didactic_1/MISSING.txt", result.stdout)
        self.assertIn("Quota shortfall for f1_pos/didactic_1: selected 0 of 2", result.stdout)
        self.assertEqual(len(list((self.output_dir / "f1_pos").glob("*.md"))), 2)

    def test_missing_original_is_reported_without_dropping_tagged_example(self):
        rows = [
            {"filename": "D1.txt", "subcorpus": "didactic_1", "f1": 8},
            {"filename": "D2.txt", "subcorpus": "didactic_2", "f1": 4},
            {"filename": "S.txt", "subcorpus": "spontaneous", "f1": -4},
        ]
        self.write_scores(rows)
        for row in rows:
            self.write_dialogue(row["subcorpus"], row["filename"])
        self.write_original_dialogue("didactic_2", "D2.txt")
        self.write_original_dialogue("spontaneous", "S.txt")

        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Missing original dialogue file: didactic_1/D1.txt", result.stdout)
        example = (self.output_dir / "f1_pos" / "f1_pos_001.md").read_text(encoding="utf-8")
        self.assertIn("**Original filepath:** unavailable", example)
        self.assertIn("Original untagged dialogue unavailable", example)
        self.assertIn("## Tagged text", example)
        self.assertIn("Diálogo sintético: D1.txt", example)

    def test_empty_and_unreadable_originals_are_marked_unavailable(self):
        rows = [
            {"filename": "D1.txt", "subcorpus": "didactic_1", "f1": 8},
            {"filename": "D2.txt", "subcorpus": "didactic_2", "f1": 4},
            {"filename": "S.txt", "subcorpus": "spontaneous", "f1": -4},
        ]
        self.write_scores(rows)
        for row in rows:
            self.write_dialogue(row["subcorpus"], row["filename"])
        self.write_original_dialogue("didactic_1", "D1.txt", "   \n")
        unreadable_path = self.original_corpus_dir / "didactic_2" / "D2.txt"
        unreadable_path.write_bytes(b"\xff")
        self.write_original_dialogue("spontaneous", "S.txt")

        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Empty original dialogue file: didactic_1/D1.txt", result.stdout)
        self.assertIn("Unreadable original dialogue file didactic_2/D2.txt", result.stdout)
        for example_name in ("f1_pos_001.md", "f1_pos_002.md"):
            example = (self.output_dir / "f1_pos" / example_name).read_text(encoding="utf-8")
            self.assertIn("Original untagged dialogue unavailable", example)
            self.assertIn("## Tagged text", example)

    def test_original_symlink_cannot_escape_its_subcorpus(self):
        rows = [
            {"filename": "linked.txt", "subcorpus": "didactic_1", "f1": 3},
            {"filename": "d2.txt", "subcorpus": "didactic_2", "f1": 2},
            {"filename": "s.txt", "subcorpus": "spontaneous", "f1": 1},
        ]
        self.write_scores(rows)
        for row in rows:
            self.write_dialogue(row["subcorpus"], row["filename"])
        outside = self.root / "outside.txt"
        outside.write_text("Not a source dialogue", encoding="utf-8")
        (self.original_corpus_dir / "didactic_1" / "linked.txt").symlink_to(outside)

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsafe original dialogue path", result.stderr)
        self.assertIn("escapes its subcorpus", result.stderr)
        self.assertFalse(self.output_dir.exists())

    def test_equal_group_means_use_stable_subcorpus_order(self):
        rows = [
            {"filename": "D1.txt", "subcorpus": "didactic_1", "f1": 5},
            {"filename": "D2.txt", "subcorpus": "didactic_2", "f1": 5},
            {"filename": "S.txt", "subcorpus": "spontaneous", "f1": 5},
        ]
        self.write_scores(rows)
        for row in rows:
            self.write_dialogue(row["subcorpus"], row["filename"])

        result = self.run_cli(
            extra_args=("--top-subcorpus-examples", "2", "--other-subcorpus-examples", "1")
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "f1_pos subcorpus ranking: didactic_1, didactic_2, spontaneous",
            result.stdout,
        )
        self.assertIn("Filename:** D1.txt", (self.output_dir / "f1_pos" / "f1_pos_001.md").read_text(encoding="utf-8"))
        self.assertIn("Filename:** D2.txt", (self.output_dir / "f1_pos" / "f1_pos_002.md").read_text(encoding="utf-8"))

    def test_duplicate_filenames_are_rejected_before_output_creation(self):
        self.write_scores(
            [
                {"filename": "same.txt", "subcorpus": "didactic_1", "f1": 3},
                {"filename": "same.txt", "subcorpus": "didactic_2", "f1": 2},
                {"filename": "other.txt", "subcorpus": "spontaneous", "f1": 1},
            ]
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Duplicate filename", result.stderr)
        self.assertFalse(self.output_dir.exists())

    def test_invalid_scores_and_unsafe_filenames_are_rejected(self):
        test_cases = (
            (
                [
                    {"filename": "a.txt", "subcorpus": "didactic_1", "f1": "nan"},
                    {"filename": "b.txt", "subcorpus": "didactic_2", "f1": 2},
                    {"filename": "c.txt", "subcorpus": "spontaneous", "f1": 1},
                ],
                "Invalid or missing f1 score",
            ),
            (
                [
                    {"filename": "../escape.txt", "subcorpus": "didactic_1", "f1": 3},
                    {"filename": "b.txt", "subcorpus": "didactic_2", "f1": 2},
                    {"filename": "c.txt", "subcorpus": "spontaneous", "f1": 1},
                ],
                "Unsafe or unsupported dialogue filename",
            ),
            (
                [
                    {"filename": "a.txt", "subcorpus": "other", "f1": 3},
                    {"filename": "b.txt", "subcorpus": "didactic_2", "f1": 2},
                    {"filename": "c.txt", "subcorpus": "spontaneous", "f1": 1},
                ],
                "Scores CSV must contain exactly these subcorpora",
            ),
        )
        for index, (rows, message) in enumerate(test_cases):
            with self.subTest(message=message):
                self.write_scores(rows)
                result = self.run_cli(output_dir=self.root / f"examples_{index}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertFalse((self.root / f"examples_{index}").exists())

    def test_existing_output_directory_is_never_overwritten(self):
        self.write_scores(
            [
                {"filename": "a.txt", "subcorpus": "didactic_1", "f1": 3},
                {"filename": "b.txt", "subcorpus": "didactic_2", "f1": 2},
                {"filename": "c.txt", "subcorpus": "spontaneous", "f1": 1},
            ]
        )
        marker = self.output_dir / "keep.txt"
        self.output_dir.mkdir()
        marker.write_text("preserve", encoding="utf-8")

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Output path already exists", result.stderr)
        self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")

    def test_source_symlink_cannot_escape_its_subcorpus(self):
        rows = [
            {"filename": "linked.txt", "subcorpus": "didactic_1", "f1": 3},
            {"filename": "b.txt", "subcorpus": "didactic_2", "f1": 2},
            {"filename": "c.txt", "subcorpus": "spontaneous", "f1": 1},
        ]
        self.write_scores(rows)
        outside = self.root / "outside.txt"
        outside.write_text("synthetic", encoding="utf-8")
        try:
            (self.corpus_dir / "didactic_1" / "linked.txt").symlink_to(outside)
        except OSError as exc:
            self.skipTest(f"Symbolic links are unavailable: {exc}")
        self.write_dialogue("didactic_2", "b.txt")
        self.write_dialogue("spontaneous", "c.txt")

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("escapes its subcorpus", result.stderr)
        self.assertFalse(self.output_dir.exists())


if __name__ == "__main__":
    unittest.main()