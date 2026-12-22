import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
SCRIPT = PHASE_DIR / "interpretation_prompts.py"
TEMPLATE = PHASE_DIR / "prompts" / "tmda_interpretation_prompt.txt"
SUBCORPORA = ("didactic_1", "didactic_2", "spontaneous")


class InterpretationPromptsCliTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.sas_dir = self.root / "sas"
        self.sas_dir.mkdir()
        self.examples_dir = self.root / "examples"
        self.examples_dir.mkdir()
        self.output_dir = self.root / "prompts_out"
        self.means_file = self.sas_dir / "additive_register_means.csv"
        self.loadings_file = self.sas_dir / "loadtable_for_interpretation.csv"
        self.tagset_file = self.root / "tagset_es.md"
        self.template_file = self.root / "custom_prompt.txt"
        self.write_means()
        self.write_loadings()
        self.tagset_file.write_text(
            "1. Feature one\n2. Feature two\n3. Feature three\n",
            encoding="utf-8",
        )
        self.template_file.write_text(
            "Factor {factor}, {pole}\n{loadings}\n{means}\n{examples}\n".replace(
                "{means}", "{subcorpus_means}"
            ),
            encoding="utf-8",
        )
        self.write_examples()

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def write_csv(path, headers, rows):
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            writer.writerows(rows)

    def write_means(self, groups=SUBCORPORA):
        headers = ["subcorpus", "document_count"] + [
            f"f{number}_mean" for number in range(1, 6)
        ]
        rows = [
            (group, 3, *[number / 10 for number in range(1, 6)])
            for group in groups
        ]
        self.write_csv(self.means_file, headers, rows)

    def write_loadings(self, unknown_code=False):
        rows = []
        for number in range(1, 6):
            factor = f"f{number}"
            positive_code = "v999" if unknown_code and number == 1 else "v001"
            rows.append(("primary", positive_code, "0.45", f"{factor}pos"))
            if number == 1:
                rows.append(("secondary", "v003", "0.35", "f1pos"))
            if number != 3:
                rows.append(("primary", "v002", "-0.40", f"{factor}neg"))
        self.write_csv(
            self.loadings_file,
            ("type", "_NAME_", "loading", "table"),
            rows,
        )

    def write_example(self, factor_pole, group, number):
        pole_dir = self.examples_dir / factor_pole
        pole_dir.mkdir(parents=True, exist_ok=True)
        original = (
            "> Original untagged dialogue unavailable (missing, empty or unreadable source)."
            if group == "didactic_2"
            else "Original line one.\n\nOriginal line two."
        )
        content = (
            f"**Subcorpus:** {group}  \n"
            f"**Filename:** dialogue_{number:03d}.txt  \n"
            f"**Tagged filepath:** tagged/{group}/dialogue_{number:03d}.txt  \n"
            f"**Original filepath:** original/{group}/dialogue_{number:03d}.txt  \n"
            f"**Score ({factor_pole}):** 0.25  \n"
            f"**Loading features ({factor_pole}), N=1:** v001 (0.450; Feature one)  \n\n"
            "---\n\n"
            "## Original untagged text\n\n"
            f"{original}\n\n"
            "## Tagged text\n\n"
            "Tagged line one.\n\nTagged line two.\n"
        )
        (pole_dir / f"example_{number:03d}.md").write_text(content, encoding="utf-8")

    def write_examples(self):
        number = 1
        for factor in range(1, 6):
            for pole in ("pos", "neg"):
                factor_pole = f"f{factor}_{pole}"
                (self.examples_dir / factor_pole).mkdir()
                if factor_pole == "f3_neg":
                    continue
                for group in SUBCORPORA:
                    self.write_example(factor_pole, group, number)
                    number += 1

    def run_cli(self, *extra_args, output_dir=None, template_file=None):
        command = [
            sys.executable,
            str(SCRIPT),
            "--sas-output-dir",
            str(self.sas_dir),
            "--loadings-file",
            str(self.loadings_file),
            "--means-file",
            str(self.means_file),
            "--examples-dir",
            str(self.examples_dir),
            "--tagset-file",
            str(self.tagset_file),
            "--template-file",
            str(template_file or self.template_file),
            "--output-dir",
            str(output_dir or self.output_dir),
            *extra_args,
        ]
        return subprocess.run(
            command,
            cwd=PHASE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_builds_ten_prompts_with_all_paired_examples_and_labels(self):
        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(list(self.output_dir.glob("*.txt"))), 10)
        prompt = (self.output_dir / "f1_pos.txt").read_text(encoding="utf-8")
        self.assertIn("v001 — Feature one", prompt)
        self.assertIn("Secondary loadings:", prompt)
        self.assertIn("Subcorpus: didactic_1", prompt)
        self.assertIn("Subcorpus: spontaneous", prompt)
        self.assertIn("Original untagged dialogue unavailable", prompt)
        self.assertIn("<<< BEGIN ORIGINAL TEXT >>>", prompt)
        self.assertIn("<<< BEGIN TAGGED TEXT >>>", prompt)
        self.assertIn("- didactic_1: mean 0.1; documents 3", prompt)
        self.assertIn("- spontaneous: mean 0.1; documents 3", prompt)

    def test_agreed_external_template_is_accepted(self):
        result = self.run_cli(template_file=TEMPLATE)

        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = (self.output_dir / "f1_pos.txt").read_text(encoding="utf-8")
        self.assertIn("Write in British English", prompt)
        self.assertIn("communicative function", prompt)

    def test_empty_pole_is_explicit_and_opposite_loadings_are_context_only(self):
        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = (self.output_dir / "f3_neg.txt").read_text(encoding="utf-8")
        self.assertIn("No features load on the negative target pole", prompt)
        self.assertIn("Opposite-pole context only", prompt)
        self.assertIn("Example coverage (included; groups are retained separately)", prompt)
        self.assertIn("didactic_1=0; didactic_2=0; spontaneous=0", prompt)
        self.assertIn("no examples available", result.stdout)

    def test_limits_keep_each_group_and_disclose_truncation(self):
        result = self.run_cli("--examples-per-subcorpus", "1", "--text-lines", "1")

        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = (self.output_dir / "f1_pos.txt").read_text(encoding="utf-8")
        self.assertIn("didactic_1=1; didactic_2=1; spontaneous=1", prompt)
        self.assertIn("Original untagged excerpt (truncated)", prompt)
        self.assertIn("Tagged excerpt (truncated)", prompt)
        self.assertIn("Excerpt truncated after 1 lines", prompt)

    def test_custom_template_is_used(self):
        custom = self.root / "alternate_template.txt"
        custom.write_text(
            "CUSTOM {factor}/{pole}\n{loadings}\n{subcorpus_means}\n{examples}\n",
            encoding="utf-8",
        )
        result = self.run_cli(template_file=custom)

        self.assertEqual(result.returncode, 0, result.stderr)
        prompt = (self.output_dir / "f1_pos.txt").read_text(encoding="utf-8")
        self.assertTrue(prompt.startswith("CUSTOM f1/positive"))

    def test_missing_group_mean_fails_before_output_creation(self):
        self.write_means(groups=SUBCORPORA[:-1])
        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())
        self.assertIn("all three subcorpora", result.stderr)

    def test_unknown_loading_feature_fails_closed(self):
        self.write_loadings(unknown_code=True)
        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())
        self.assertIn("has no Spanish tagset label", result.stderr)

    def test_malformed_example_fails_before_output_creation(self):
        example = self.examples_dir / "f1_pos" / "example_001.md"
        example.write_text("**Subcorpus:** didactic_1\n", encoding="utf-8")
        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())
        self.assertIn("must contain one original and one tagged section", result.stderr)

    def test_invalid_template_fails_before_output_creation(self):
        template = self.root / "invalid_template.txt"
        template.write_text("Factor {factor} only", encoding="utf-8")
        result = self.run_cli(template_file=template)

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())
        self.assertIn("must use exactly these placeholders", result.stderr)

    def test_existing_output_is_never_overwritten(self):
        self.output_dir.mkdir()
        sentinel = self.output_dir / "keep.txt"
        sentinel.write_text("preserve", encoding="utf-8")
        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "preserve")


if __name__ == "__main__":
    unittest.main()