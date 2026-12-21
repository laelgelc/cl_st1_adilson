import csv
import math
import re
import statistics
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
REFERENCE_DIR = (
    PHASE_DIR / "sas_base_corpus" / "output_cl_st1_ph2_adilson"
)
SAS_SCRIPT = (
    PHASE_DIR / "sas" / "cl_st1_ph2_adilson" / "cl_st1_ph2_adilson.sas"
)
SCORE_TOLERANCE = 5e-8


def read_csv(path, delimiter=","):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source, delimiter=delimiter))


class SasAdditiveTmdaContractTests(unittest.TestCase):
    def test_directory_checks_use_a_consistent_valid_fileref(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()
        macro_start = source.index("%macro verify_directory")
        macro_end = source.index("%mend verify_directory;", macro_start)
        directory_macro = source[macro_start:macro_end]

        filerefs = re.findall(
            r"(?:filename|dopen)\s*\(\s*'([^']+)'", directory_macro
        )
        self.assertEqual(len(filerefs), 3)
        self.assertEqual(len(set(filerefs)), 1)
        self.assertLessEqual(len(filerefs[0]), 8)
        self.assertIn("if did=0 then do;", directory_macro)
        self.assertIn("abort cancel;", directory_macro)

        for directory in ("inputfolder", "referencefolder", "myfolder"):
            self.assertIn(
                f"%verify_directory(dirname=&{directory}", source
            )

    def test_reference_scores_reconstruct_from_base_matrices(self):
        base_rows = []
        for filename in ("didactic_1_counts.tsv", "spontaneous_counts.tsv"):
            base_rows.extend(read_csv(REFERENCE_DIR / filename, delimiter="\t"))

        reference_scores = {
            row["filename"]: row
            for row in read_csv(
                REFERENCE_DIR / "base_corpus_scores_only.csv"
            )
        }
        assignments = {
            row["_NAME_"]: (row["factor"], int(float(row["pole"])))
            for row in read_csv(REFERENCE_DIR / "rotated.csv")
            if row["loaded"] == "1"
        }

        filenames = [row["filename"] for row in base_rows]
        self.assertEqual(len(base_rows), 3906)
        self.assertEqual(len(set(filenames)), len(base_rows))
        self.assertEqual(set(filenames), set(reference_scores))
        self.assertEqual(len(assignments), 54)
        self.assertEqual(
            {factor for factor, _ in assignments.values()},
            {f"f{factor}" for factor in range(1, 6)},
        )

        means = {}
        standard_deviations = {}
        for feature in assignments:
            values = [float(row[feature]) for row in base_rows]
            means[feature] = math.fsum(values) / len(values)
            standard_deviations[feature] = statistics.stdev(values)
            self.assertGreater(standard_deviations[feature], 0)

        max_differences = {f"f{factor}": 0.0 for factor in range(1, 6)}
        for row in base_rows:
            reconstructed = {f"f{factor}": 0.0 for factor in range(1, 6)}
            for feature, (factor, pole) in assignments.items():
                z_score = (
                    float(row[feature]) - means[feature]
                ) / standard_deviations[feature]
                reconstructed[factor] += pole * z_score

            reference = reference_scores[row["filename"]]
            for factor, value in reconstructed.items():
                max_differences[factor] = max(
                    max_differences[factor],
                    abs(value - float(reference[factor])),
                )

        self.assertLessEqual(max(max_differences.values()), SCORE_TOLERANCE)

    def test_sas_projects_only_after_base_reference_guard(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()
        additive_projection = source.index("data didactic2_score_source;")
        reference_guard = source.index("%stop_if_reference_differs;")

        self.assertIn("%let inputfolder = &project", source)
        self.assertIn("%let referencefolder = &project._base_reference", source)
        self.assertIn("%let myfolder = &project._additive_step3", source)
        self.assertIn("&whereisit/&inputfolder./&filename", source)
        self.assertIn("outfile=\"&whereisit/&myfolder/additive_scores_all_subcorpora.csv\"", source)
        self.assertLess(reference_guard, additive_projection)

        self.assertIn("method=in(meta_stats)", source)
        self.assertIn("%compare_score_table(data=scores_only, tag=standard)", source)
        self.assertIn(
            "%compare_score_table(data=base_reprojected_scores_only, tag=reprojected)",
            source,
        )
        self.assertIn("by feature;", source)
        self.assertIn("current_pole ne reference_pole", source)
        self.assertIn("abs(current_values[factor_index]", source)
        self.assertIn("%macro import_ref_exports;", source)
        self.assertIn("ref_asgn_num_cols ne 2", source)
        self.assertIn("ref_score_num_cols ne 5", source)
        self.assertIn("data scores_combined;\n    set scores;", source)
        self.assertIn("data scores_only_combined;\n    set scores_only;", source)

    def test_reference_import_validation_fails_closed(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()
        macro_start = source.index("%macro import_ref_exports;")
        macro_end = source.index("%mend import_ref_exports;", macro_start)
        import_macro = source[macro_start:macro_end]

        self.assertLessEqual(len("import_ref_exports"), 32)
        macro_variables = re.findall(r"into\s+:([a-z0-9_]+)", import_macro)
        self.assertEqual(
            set(macro_variables),
            {
                "ref_asgn_num_cols",
                "ref_asgn_char_cols",
                "ref_score_num_cols",
                "ref_score_id_cols",
                "ref_rotated_rows",
                "ref_score_rows",
            },
        )
        self.assertTrue(all(len(name) <= 32 for name in macro_variables))

        reset_index = source.index("%let reference_exports_valid=0;")
        clear_index = source.index(
            "delete reference_rotated reference_scores;", reset_index
        )
        import_index = source.index("%import_ref_exports;", clear_index)
        ready_macro_index = source.index("%macro require_ref_exports;")
        ready_call_index = source.index("%require_ref_exports;", ready_macro_index)
        assignments_index = source.index("data reference_assignments;")
        comparison_index = source.index("data assignment_mismatches;")

        self.assertLess(reset_index, clear_index)
        self.assertLess(clear_index, import_index)
        self.assertIn("%let reference_exports_valid=1;", import_macro)
        self.assertIn("or &ref_rotated_rows=0", import_macro)
        self.assertIn("or &ref_score_rows=0", import_macro)
        self.assertIn("%if &reference_exports_valid ne 1", source[ready_macro_index:])
        self.assertLess(import_index, ready_call_index)
        self.assertLess(ready_call_index, assignments_index)
        self.assertLess(assignments_index, comparison_index)

    def test_additive_exports_are_isolated_and_cleanup_is_removed(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()

        self.assertIn("where subcorpus='didactic_2';", source)
        self.assertIn("keep filename subcorpus &score_feature_list;", source)
        self.assertIn(
            "set base_scores_by_subcorpus didactic2_scores_only;", source
        )
        self.assertIn("group by subcorpus", source)
        self.assertIn("base_reference_validation.csv", source)
        self.assertIn("base_feature_statistics.csv", source)
        self.assertIn("base_feature_assignments.csv", source)
        self.assertIn("base_signed_score_coefficients.csv", source)
        self.assertIn("didactic_2_additive_scores.csv", source)
        self.assertIn("additive_register_means.csv", source)
        self.assertNotIn("fdelete", source)
        self.assertNotIn("zip output files", source)

    def test_sas_macro_conditionals_are_inside_macro_definitions(self):
        macro_depth = 0
        for line_number, line in enumerate(
            SAS_SCRIPT.read_text(encoding="utf-8").splitlines(), start=1
        ):
            statement = line.strip().lower()
            if statement.startswith("%if"):
                self.assertGreater(
                    macro_depth,
                    0,
                    f"Open-code macro conditional at line {line_number}",
                )
            if statement.startswith("%macro "):
                macro_depth += 1
            elif statement.startswith("%mend"):
                macro_depth -= 1
                self.assertGreaterEqual(macro_depth, 0)
        self.assertEqual(macro_depth, 0)


if __name__ == "__main__":
    unittest.main()