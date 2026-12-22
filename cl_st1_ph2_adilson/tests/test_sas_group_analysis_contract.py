import csv
import math
import re
import unittest
from collections import Counter
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
SAS_SCRIPT = (
    PHASE_DIR / "sas" / "cl_st1_ph2_adilson" / "cl_st1_ph2_adilson.sas"
)
SCORES_CSV = (
    PHASE_DIR
    / "sas"
    / "cl_st1_ph2_adilson_additive_step3"
    / "output_cl_st1_ph2_adilson_additive_step3"
    / "additive_scores_all_subcorpora.csv"
)


class SasGroupAnalysisContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SAS_SCRIPT.read_text(encoding="utf-8").lower()

    def test_scored_export_has_three_complete_unique_groups(self):
        with SCORES_CSV.open(newline="", encoding="utf-8") as source:
            rows = list(csv.DictReader(source))

        self.assertEqual(len(rows), 5859)
        self.assertEqual(
            Counter(row["subcorpus"] for row in rows),
            Counter(
                {
                    "didactic_1": 1953,
                    "didactic_2": 1953,
                    "spontaneous": 1953,
                }
            ),
        )
        filenames = [row["filename"] for row in rows]
        self.assertTrue(all(filenames))
        self.assertEqual(len(set(filenames)), len(rows))
        for row in rows:
            for factor in ("f1", "f2", "f3", "f4", "f5"):
                self.assertTrue(math.isfinite(float(row[factor])))

    def test_input_guards_run_before_group_models(self):
        validation_call = self.source.index("%validate_group_scores;")
        first_model = self.source.index("proc glm data=additive_scores;")
        self.assertLess(validation_call, first_model)
        section_start = self.source.index("section 10: subcorpus anova")
        output_enabled = self.source.index("ods exclude none;", section_start)
        ods_tables = self.source.index("ods output overallanova=", section_start)
        self.assertLess(output_enabled, ods_tables)

        for condition in (
            "&group_score_rows ne 5859",
            "&group_score_unique ne &group_score_rows",
            "&group_missing_ids ne 0",
            "&group_missing_labels ne 0",
            "&group_missing_scores ne 0",
            "&group_invalid_labels ne 0",
            "&group_didactic1_rows ne 1953",
            "&group_didactic2_rows ne 1953",
            "&group_spontaneous_rows ne 1953",
            "abort cancel;",
        ):
            self.assertIn(condition, self.source)

        self.assertIn("group_analysis_sample_counts.csv", self.source)
        self.assertIn("%clear_group_result(name=anova_overall_f&i)", self.source)
        self.assertRegex(
            self.source,
            r"(?s)%if %sysfunc\(exist\(work\.anova_overall_f&i\)\)\s*=\s*0.*?"
            r"one or more anova result tables were not produced",
        )

    def test_anova_exports_model_fit_assumptions_and_pairwise_results(self):
        for statement in (
            "ods output overallanova=anova_overall_f&i",
            "model f&i = subcorpus;",
            "means subcorpus / hovtest=levene welch tukey cldiff;",
            "fitstatistics=anova_fit_f&i",
            "hovftest=anova_levene_f&i",
            "welch=anova_welch_f&i",
            "cldiffs=anova_tukey_f&i",
            "n=document_count",
            "mean=mean_score",
            "std=standard_deviation",
            "minimum",
            "maximum",
            "from dictionary.columns",
            'memname=upcase("anova_fit_f&i")',
            "and upcase(name)='rsquare'",
            "and type='num'",
            "r2_schema_count ne 1",
            "set anova_fit_f&i (keep=rsquare);",
            "if not missing(rsquare);",
            "r2_row_count ne 1",
            "anova_overall_f&i..csv",
            "anova_subcorpus_f&i..csv",
            "anova_fit_f&i..csv",
            "r2_subcorpus_f&i..csv",
            "anova_levene_f&i..csv",
            "anova_welch_f&i..csv",
            "tukey_subcorpus_f&i..csv",
            "group_descriptives_f&i..csv",
        ):
            self.assertIn(statement, self.source)

        self.assertRegex(
            self.source,
            r"%macro run_group_anova\(howmany\);\s*%do i=1 %to &howmany;",
        )
        self.assertIn("the numeric rsquare column was not found", self.source)
        self.assertNotRegex(self.source, r"\b(?:label1|label2|nvalue1|nvalue2)\b")

    def test_boxplots_and_mosaics_use_all_scores_and_classify_zero_separately(self):
        self.assertIn("proc sgplot data=additive_scores;", self.source)
        self.assertIn("vbox f&i / category=subcorpus;", self.source)
        self.assertIn('imagename="group_boxplot_f&i"', self.source)

        self.assertIn("if score < 0 then do;", self.source)
        self.assertIn("score_category='below_zero';", self.source)
        self.assertIn("else if score = 0 then do;", self.source)
        self.assertIn("score_category='exactly_zero';", self.source)
        self.assertIn("else if score > 0 then do;", self.source)
        self.assertIn("score_category='above_zero';", self.source)
        self.assertIn("if missing(score) then do;", self.source)
        self.assertIn("abort cancel;", self.source)

        self.assertIn("pole_mosaic_counts.csv", self.source)
        self.assertIn("percent_within_subcorpus", self.source)
        self.assertIn('imagename="mosaic_f&i"', self.source)
        self.assertIn("tables subcorpus*score_category / plots=mosaicplot;", self.source)
        self.assertIn(
            "zero is a standardised reference, not an absolute linguistic cutoff",
            self.source,
        )

    def test_outlier_lists_use_validated_pooled_scores_and_keep_subcorpus(self):
        validation_call = self.source.index("%validate_group_scores;")
        outlier_call = self.source.index("%identify_outliers(&extractfactors);")
        self.assertLess(validation_call, outlier_call)

        self.assertRegex(
            self.source,
            r"%let dsn=additive_scores;\s*data temp;\s*set &dsn;",
        )
        self.assertIn("q1 - &multipl * iqr", self.source)
        self.assertIn("q3 + &multipl * iqr", self.source)
        self.assertIn(
            "if &variableofinterest gt &upperfence\n"
            "            or &variableofinterest lt &lowerfence;",
            self.source,
        )
        self.assertRegex(
            self.source,
            r"data outliers_f&i\s*\(keep=filename subcorpus f&i\);",
        )
        self.assertRegex(
            self.source,
            r"data outliers_to_del\s*\(keep=filename subcorpus &factorvars\);",
        )
        self.assertIn("proc sort data=outliers_to_del nodupkey;", self.source)
        self.assertRegex(
            self.source,
            r"proc sort data=outliers_to_del nodupkey;\s*by filename;",
        )

        bypass_start = self.source.index("optional bypass: outlier removal")
        bypass = self.source[bypass_start:]
        self.assertRegex(
            bypass,
            r"data base_corpus_no_outliers;\s*set scores_combined;\s*run;",
        )
        self.assertIn("proc sgplot data=base_corpus_no_outliers;", bypass)
        self.assertIn("proc glm data=additive_scores;", self.source)
        self.assertIn("proc sgplot data=additive_scores;", self.source)


if __name__ == "__main__":
    unittest.main()