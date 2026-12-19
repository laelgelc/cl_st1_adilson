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
TAG_ENTRY_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)?)\.\s+(.+)$", re.MULTILINE
)
FEATURE_LABEL_RE = re.compile(
    r'^\s*"(V\d{3}(?:_\d)?)"\s*=\s*"([^"]+)"',
    re.MULTILINE | re.IGNORECASE,
)
AGGREGATE_LABELS = {
    "900": "Agregado: artículos",
    "901": "Agregado: pronombres",
    "902": "Agregado: sustantivos",
    "903": "Agregado: adjetivos",
    "904": "Agregado: verbos",
    "905": "Agregado: adverbios",
    "906": "Agregado: preposiciones",
    "907": "Agregado: conjunciones",
    "908": "Agregado: pasivas",
    "909": "Agregado: relativas",
    "910": "Agregado: marcadores discursivos",
    "911": "Agregado: rasgos conversacionales",
    "912": "Agregado: rasgos digitales",
    "913": "Agregado: oraciones con que",
    "914": "Agregado: oraciones de infinitivo",
    "915": "Agregado: oraciones de posicionamiento",
    "916": "Agregado: modales",
    "917": "Agregado: adverbios de posicionamiento y grado",
    "918": "Agregado: formas verbales no finitas",
    "919": "Agregado: fenómenos variables del español",
}


def tagset_header():
    tags = TAG_RE.findall(TAGSET.read_text(encoding="utf-8"))
    features = [
        f"v{int(tag.split('.')[0]):03d}_{tag.split('.')[1]}"
        if "." in tag
        else f"v{int(tag):03d}"
        for tag in tags
    ]
    return ["filename", "subcorpus", "wcount", *features]


def tagset_labels():
    labels = {}
    for tag, description in TAG_ENTRY_RE.findall(
        TAGSET.read_text(encoding="utf-8")
    ):
        code = f"v{int(tag.split('.')[0]):03d}"
        if "." in tag:
            code += f"_{tag.split('.')[1]}"

        if int(tag.split('.')[0]) >= 900:
            label = AGGREGATE_LABELS[tag.split('.')[0]]
        else:
            label = (
                description.split(":", maxsplit=1)[0]
                .strip()
                .replace("`", "")
            )
        labels[code] = label
    return labels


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
        self.assertIn("by subcorpus filename;", source)
        self.assertIn("vbox f&outlier_index / category=subcorpus;", source)
        self.assertIn("if not missing(wcount) and wcount > 0;", source)
        self.assertNotIn("if sum(of v001-v223)=0", source)
        self.assertEqual(len(re.findall(r"proc factor data=", source)), 3)
        self.assertIn("if %sysfunc(fileexist(", source)
        self.assertIn("%let export_results = n;", source)
        self.assertNotRegex(source, r"\bproc\s+zip\b|\bfdelete\s*\(")

    def test_passive_subtypes_are_dropped_and_manifested_separately(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()
        preparation = source[
            source.index("remove zero-variance variables before factor analysis"):
            source.index("section 4: unrotated factor analysis")
        ]

        self.assertIn("v062 (periphrastic passive)", preparation)
        self.assertIn("equals v142 (periphrastic passive with an agent)", preparation)
        self.assertIn("plus v143 (without an agent)", preparation)
        self.assertIn("drop &zerovar v142 v143;", preparation)
        self.assertIn("drop v142 v143;", preparation)
        self.assertRegex(
            preparation,
            r"where \(col1 = 0 or missing\(col1\)\)\s+"
            r"and upcase\(_name_\) not in \('v142', 'v143'\);",
        )
        self.assertRegex(
            preparation,
            r"data zero_variance_dropped;\s+set variance_check_t;\s+"
            r"if \(col1 = 0 or missing\(col1\)\)\s+"
            r"and upcase\(_name_\) not in \('v142', 'v143'\);",
        )
        self.assertRegex(
            preparation,
            r"data subtype_features_dropped;\s+set variance_check_t;\s+"
            r"if upcase\(_name_\) in \('v142', 'v143'\);",
        )
        self.assertIn(
            'outfile="&whereisit/&myfolder/subtype_features_dropped.csv"',
            preparation,
        )
        self.assertRegex(
            source,
            r"proc factor\s+outstat=fout\s+data=base_corpus_factor_input",
        )

    def test_reference_sections_include_scree_and_labelled_interpretation(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8").lower()
        section_markers = [
            "section 1 — environment setup",
            "section 2 — data ingestion",
            "section 3 — base corpus preparation",
            "section 4 — unrotated factor analysis",
            "section 5 — initial rotated analysis",
            "section 6 — final rotated factor analysis",
            "section 6 — spanish feature labels",
            "section 7 — scoring",
            "section 8 — outlier identification",
            "section 9 — corpus-wide factor boxplots",
        ]
        section_positions = [source.index(marker) for marker in section_markers]
        self.assertEqual(section_positions, sorted(section_positions))

        self.assertIn("scree_plot_count=%sysfunc(min(20,&scree_factor_count))", source)
        self.assertIn("where upcase(_type_)='eigenval'", source)
        self.assertIn("missing_scree_count > 0", source)
        self.assertIn(
            "series x=factor y=eigenvalue / markers datalabel=factor;", source
        )
        self.assertIn("proc sgplot data=tmda_scree;", source)
        self.assertIn("data tmda_primary_loadings_labelled;", source)
        self.assertIn("data loadtable_for_interpretation;", source)
        self.assertIn("loading_role='tied'", source)
        self.assertIn("loading_role='secondary'", source)
        self.assertIn("by factor descending pole descending abs_loading;", source)
        self.assertIn("proc export data=loadtable_for_interpretation dbms=csv", source)
        self.assertIn("proc export data=tmda_outliers_long dbms=csv", source)
        self.assertIn("proc export data=tmda_outlier_documents dbms=csv", source)
        self.assertIn("tmda_preliminary_outstat.csv", source)
        self.assertIn(
            'fileexist("&export_dir./tmda_loadtable_for_interpretation.csv")', source
        )

    def test_spanish_feature_labels_cover_every_tagset_column(self):
        source = SAS_SCRIPT.read_text(encoding="utf-8")
        source_lower = source.lower()
        label_section = source[
            source_lower.index("section 6a: feature labels"):
            source_lower.index("section 6b: loadings tables")
        ]
        label_rows = FEATURE_LABEL_RE.findall(label_section)
        labels = {feature.upper(): label for feature, label in label_rows}
        expected_labels = {
            feature.upper(): label for feature, label in tagset_labels().items()
        }

        self.assertEqual(len(label_rows), len(expected_labels))
        self.assertEqual(labels, expected_labels)
        self.assertTrue(all(label.strip() for label in labels.values()))
        self.assertEqual(labels["V008_1"], "determinantes numerales cardinales")
        self.assertEqual(labels["V056_2"], "imperativo negativo")
        self.assertEqual(labels["V900"], "Agregado: artículos")
        self.assertEqual(
            labels["V919"], "Agregado: fenómenos variables del español"
        )
        self.assertIn("format _name_ $featurelabels.", source_lower)

    def test_synthetic_tmda_fixture_has_modelable_schema_and_expected_edges(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory) / "fixture"
            result = create_fixture(output_dir)
            self.assertEqual(result.returncode, 0, result.stderr)

            all_nonpositive_rows = 0
            for subcorpus in ("didactic_1", "didactic_2", "spontaneous"):
                path = output_dir / f"{subcorpus}_counts.tsv"
                with path.open(encoding="utf-8", newline="") as matrix:
                    reader = csv.DictReader(matrix, delimiter="\t")
                    rows = list(reader)

                self.assertEqual(reader.fieldnames, tagset_header())
                self.assertEqual(len(rows), 60)
                self.assertEqual({row["subcorpus"] for row in rows}, {subcorpus})
                nonpositive_rows = sum(float(row["wcount"]) <= 0 for row in rows)
                self.assertEqual(nonpositive_rows, 1)
                all_nonpositive_rows += nonpositive_rows
                zero_denominator_row = next(
                    row for row in rows if float(row["wcount"]) <= 0
                )
                self.assertTrue(
                    all(
                        float(zero_denominator_row[feature]) == 0
                        for feature in reader.fieldnames[3:]
                    )
                )
                positive_denominator_zero_row = rows[1]
                self.assertGreater(float(positive_denominator_zero_row["wcount"]), 0)
                self.assertTrue(
                    all(
                        float(positive_denominator_zero_row[feature]) == 0
                        for feature in reader.fieldnames[3:]
                    )
                )
                self.assertTrue(all(float(row["v900"]) > 0 for row in rows[2:]))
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
            self.assertEqual(all_nonpositive_rows, 3)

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