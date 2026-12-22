import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
SCRIPT = PHASE_DIR / "anova_table_md.py"


class AnovaTableMdCliTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.sas_output_dir = self.root / "sas_output"
        self.sas_output_dir.mkdir()
        self.output_dir = self.root / "report"
        self.write_valid_exports()

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_csv(self, path, headers, rows):
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            writer.writerows(rows)

    def write_valid_exports(self):
        for factor_number in range(1, 6):
            factor = f"f{factor_number}"
            self.write_csv(
                self.sas_output_dir / f"anova_subcorpus_{factor}.csv",
                (
                    "Dependent",
                    "HypothesisType",
                    "Source",
                    "DF",
                    "SS",
                    "MS",
                    "FValue",
                    "ProbF",
                ),
                (
                    (factor, "1", "subcorpus", "2", "1", "0.5", "999.00", "0.9"),
                    (
                        factor,
                        "3",
                        "subcorpus",
                        "2",
                        "2",
                        "1",
                        f"{factor_number * 10}.50",
                        "<.0001",
                    ),
                ),
            )
            self.write_csv(
                self.sas_output_dir / f"r2_subcorpus_{factor}.csv",
                ("RSquare",),
                ((f"0.{factor_number}500",),),
            )

    def run_cli(self, *, output_dir=None):
        command = [
            sys.executable,
            str(SCRIPT),
            "--sas-output-dir",
            str(self.sas_output_dir),
            "--output-dir",
            str(output_dir or self.output_dir),
        ]
        return subprocess.run(
            command,
            cwd=PHASE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_selects_type_iii_rows_and_preserves_sas_p_inequality(self):
        result = self.run_cli()

        self.assertEqual(result.returncode, 0, result.stderr)
        report = (self.output_dir / "anova_by_subcorpus.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("| 1 | 10.50 | <.0001 | 15.00 |", report)
        self.assertNotIn("999.00", report)
        self.assertIn("| 5 | 50.50 | <.0001 | 55.00 |", report)
        self.assertEqual(report.count("\n| "), 6)

    def test_default_and_legacy_project_output_paths(self):
        sys.path.insert(0, str(PHASE_DIR))
        try:
            import anova_table_md

            self.assertEqual(
                anova_table_md.resolve_sas_output_dir(
                    "cl_st1_ph2_adilson", None
                ),
                Path("sas")
                / "cl_st1_ph2_adilson_additive_step3"
                / "output_cl_st1_ph2_adilson_additive_step3",
            )
            self.assertEqual(
                anova_table_md.resolve_sas_output_dir(
                    "cl_st1_ph2_adilson",
                    None,
                    legacy_project_override=True,
                ),
                Path("sas") / "output_cl_st1_ph2_adilson",
            )
        finally:
            sys.path.remove(str(PHASE_DIR))
            sys.modules.pop("anova_table_md", None)

    def test_missing_factor_pair_fails_before_creating_report(self):
        (self.sas_output_dir / "r2_subcorpus_f5.csv").unlink()

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_missing_anova_file_fails_before_creating_report(self):
        (self.sas_output_dir / "anova_subcorpus_f5.csv").unlink()

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_missing_type_iii_row_fails_without_falling_back_to_type_i(self):
        self.write_csv(
            self.sas_output_dir / "anova_subcorpus_f1.csv",
            ("Dependent", "HypothesisType", "Source", "FValue", "ProbF"),
            (("f1", "1", "subcorpus", "999", "0.9"),),
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_duplicate_type_iii_rows_fail(self):
        self.write_csv(
            self.sas_output_dir / "anova_subcorpus_f1.csv",
            ("Dependent", "HypothesisType", "Source", "FValue", "ProbF"),
            (
                ("f1", "3", "subcorpus", "10", "0.01"),
                ("f1", "3", "subcorpus", "11", "0.02"),
            ),
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_factor_identity_mismatch_fails(self):
        self.write_csv(
            self.sas_output_dir / "anova_subcorpus_f1.csv",
            ("Dependent", "HypothesisType", "Source", "FValue", "ProbF"),
            (("f2", "3", "subcorpus", "10", "0.01"),),
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_non_finite_f_statistic_fails(self):
        self.write_csv(
            self.sas_output_dir / "anova_subcorpus_f1.csv",
            ("Dependent", "HypothesisType", "Source", "FValue", "ProbF"),
            (("f1", "3", "subcorpus", "NaN", "0.5"),),
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_out_of_range_p_value_fails(self):
        self.write_csv(
            self.sas_output_dir / "anova_subcorpus_f1.csv",
            ("Dependent", "HypothesisType", "Source", "FValue", "ProbF"),
            (("f1", "3", "subcorpus", "10", "1.5"),),
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_invalid_r_squared_fails(self):
        self.write_csv(
            self.sas_output_dir / "r2_subcorpus_f3.csv",
            ("RSquare",),
            (("inf",),),
        )

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output_dir.exists())

    def test_existing_report_is_not_overwritten(self):
        self.output_dir.mkdir()
        report_path = self.output_dir / "anova_by_subcorpus.md"
        report_path.write_text("keep this report\n", encoding="utf-8")

        result = self.run_cli()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(report_path.read_text(encoding="utf-8"), "keep this report\n")


if __name__ == "__main__":
    unittest.main()