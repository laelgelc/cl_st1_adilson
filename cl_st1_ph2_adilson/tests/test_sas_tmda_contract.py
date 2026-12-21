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

        self.assertRegex(source, r"%let extractfactors\s*=\s*5\s*;")
        self.assertRegex(
            source,
            r"data\s+base_corpus\s*;\s*set\s+didactic_1\s+spontaneous\s*;",
        )
        self.assertRegex(
            source,
            r"data\s+all_subcorpora\s*;\s*"
            r"set\s+didactic_1\s+didactic_2\s+spontaneous\s*;",
        )
        self.assertRegex(
            source,
            r"data\s+base_corpus_no_sum_v\s*\(\s*drop\s*=\s*"
            r"wcount\s+v900-v919\s*\)\s*;\s*set\s+base_corpus\s*;",
        )
        self.assertIn("drop &zerovar v142 v143;", source)
        self.assertRegex(
            source,
            r"(?s)proc factor\s+outstat\s*=\s*fout\s+"
            r"data\s*=\s*base_corpus_factor_input.*?"
            r"method\s*=\s*principal scree.*?nfactors\s*=\s*100.*?"
            r"priors\s*=\s*smc.*?heywood;",
        )
        self.assertIn("where communal < &communalcutoff", source)
        self.assertIn("%let communalcutoff = .15", source)
        self.assertRegex(
            source,
            r"(?s)proc factor\s+outstat\s*=\s*rotatedfinal\s+"
            r"data\s*=\s*base_corpus_sum_check.*?"
            r"nfactors\s*=\s*&extractfactors.*?rotate\s*=\s*promax",
        )
        self.assertIn("%let minloading = .3", source)
        self.assertIn("if loaded = 1;", source)
        self.assertIn("pole = 1", source)
        self.assertIn("pole = -1", source)
        self.assertIn("var pole;", source)
        self.assertIn(
            "proc stdize data=base_corpus_sum_check method=std "
            "out=mdz outstat=meta_stats;",
            source,
        )
        self.assertIn("proc score data=mdz score=score out=scores;", source)
        self.assertRegex(
            source,
            r"data\s+didactic2_score_source\s*;\s*set\s+all_subcorpora\s*;\s*"
            r"where subcorpus='didactic_2';",
        )
        self.assertIn("method=in(meta_stats)", source)
        self.assertIn("proc score data=didactic2_mdz score=score", source)
        self.assertIn("data base_scores_by_subcorpus", source)
        self.assertIn("if %sysfunc(fileexist(", source)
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
            "section 1: environment setup and macros",
            "section 2 — data ingestion: three spanish subcorpora",
            "section 3: base corpus preparation & initial exports",
            "section 4: unrotated factor analysis & communality cutoff",
            "section 5: initial rotated factor analysis & var selection placeholder",
            "section 6: final rotated factor analysis & loadings table",
            "section 6a: feature labels",
            "section 6b: loadings tables",
            "section 7: scoring",
            "section 8: outlier identification for diagnostic inspection",
            "section 9: corpus-wide factor boxplots",
        ]
        section_positions = [source.index(marker) for marker in section_markers]
        self.assertEqual(section_positions, sorted(section_positions))

        self.assertIn('set fout (where=(_type_="eigenval"));', source)
        self.assertIn("if factor <= 20 ;", source)
        self.assertIn(
            "series x=factor y=eigenval / datalabel=factor;", source
        )
        self.assertIn("proc sgplot data=fout4 ;", source)
        self.assertIn("value $featurelabels", source)
        self.assertIn("format _name_ $featurelabels.;", source)
        self.assertIn("data rotatedinterpr (drop = factor pole)", source)
        self.assertIn("type = 'primary';", source)
        self.assertIn("type = 'secondary';", source)
        self.assertIn("data loadtableinterpr (drop = factor pole)", source)
        self.assertIn(
            'outfile="&whereisit/&myfolder/loadtable_for_interpretation.csv"',
            source,
        )
        self.assertIn("proc univariate data=temp noprint;", source)
        self.assertIn("q1 - &multipl * iqr", source)
        self.assertIn("or &variableofinterest lt &lowerfence", source)
        self.assertIn('outfile="&whereisit/&myfolder/outliers_all.csv"', source)
        self.assertIn("vbox f&i;", source)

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