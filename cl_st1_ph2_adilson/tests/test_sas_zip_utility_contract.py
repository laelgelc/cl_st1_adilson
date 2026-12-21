import re
import unittest
from pathlib import Path


PHASE_DIR = Path(__file__).resolve().parents[1]
SAS_UTILITY = PHASE_DIR / "sas" / "zip_sas_folder.sas"
PIPELINE = PHASE_DIR / "cl_st1_ph2_adilson_pipeline.md"


class SasZipUtilityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SAS_UTILITY.read_text(encoding="utf-8")
        cls.source_lower = cls.source.lower()
        cls.pipeline = PIPELINE.read_text(encoding="utf-8").lower()

    def test_discovers_a_saved_server_program_and_derives_archive_path(self):
        self.assertIn("%let zip_sas_user = u63529080;", self.source_lower)
        self.assertIn("symget('_sasprogramfile')", self.source_lower)
        self.assertIn("scan(program_path, 1, '/') ne 'home'", self.source_lower)
        self.assertIn("home_user=strip(symget('zip_sas_user'));", self.source_lower)
        self.assertIn("not prxmatch('/^[a-za-z0-9_]+$/', strip(home_user))", self.source_lower)
        self.assertIn("home_dir=cats('/home/', strip(home_user));", self.source_lower)
        self.assertIn("index(program_path, cats(home_dir, '/')) ne 1", self.source_lower)
        self.assertIn("source_dir", self.source_lower)
        self.assertIn("archive_dir=cats(home_dir, '/zip')", self.source_lower)
        self.assertIn("archive_path=cats(archive_dir, '/output_', strip(folder_name), '.zip')", self.source_lower)
        guard = r"(?m)^%if &syserr > 4 or &zip_utility_error ne 0 %then %do;\s+%abort cancel;\s+%end;"
        self.assertRegex(self.source_lower, guard)

    def test_requires_existing_directories_and_refuses_existing_archive(self):
        self.assertIn("did=dopen('srcdir')", self.source_lower)
        self.assertIn("did=dopen('zipdir')", self.source_lower)
        self.assertIn("if fexist('archref') ne 0 or did ne 0", self.source_lower)
        self.assertIn("refusing to overwrite", self.source_lower)
        self.assertIn("archive destination must not be inside", self.source_lower)

    def test_open_code_macro_guards_use_do_blocks(self):
        guards = r"(?m)^%if [^\n]+%then %do;\s+%abort cancel;\s+%end;"
        self.assertEqual(len(re.findall(guards, self.source_lower)), 2)
        self.assertNotRegex(self.source_lower, r"(?m)^%if[^\n]*%then\s+%abort cancel")

    def test_preflight_and_work_tables_fail_closed_before_archive_processing(self):
        self.assertIn("%let zip_preflight_ok=0;", self.source_lower)
        self.assertIn("preflight_ok=1;", self.source_lower)
        preflight_failures = re.findall(r"(?m)^\s*preflight_ok=0;$", self.source_lower)
        self.assertEqual(len(preflight_failures), 4)
        self.assertIn("call symputx('zip_preflight_ok', preflight_ok, 'g');", self.source_lower)
        self.assertIn(
            "%if &zip_utility_error ne 0 or &zip_preflight_ok ne 1 %then %do;",
            self.source_lower,
        )
        for table in ("zip_tree", "zip_manifest", "zip_archive_members"):
            self.assertIn(f"%sysfunc(exist(work.{table}))", self.source_lower)
            self.assertIn(f"delete {table};", self.source_lower)
        self.assertIn("%let zip_file_count=-1;", self.source_lower)
        self.assertIn("%let zip_copy_failures=0;", self.source_lower)
        self.assertIn("%let zip_copied_count=0;", self.source_lower)

        preflight_guard = self.source_lower.index(
            "%if &zip_utility_error ne 0 or &zip_preflight_ok ne 1 %then %do;"
        )
        tree_creation = self.source_lower.index("data zip_tree;")
        for table in ("zip_tree", "zip_manifest", "zip_archive_members"):
            cleanup = self.source_lower.index(f"delete {table};")
            self.assertLess(preflight_guard, cleanup)
            self.assertLess(cleanup, tree_creation)

    def test_copy_count_must_match_manifest_before_archive_verification(self):
        copy_guard = self.source_lower.index("%if &syserr > 4 or &zip_copy_failures ne 0")
        self.assertIn("or &zip_copied_count ne &zip_file_count", self.source_lower[copy_guard:])
        verification = self.source_lower.index("data zip_archive_members;")
        self.assertLess(copy_guard, verification)

    def test_external_file_references_fit_the_sas_limit(self):
        filerefs = re.findall(
            r"\b(?:filename|dopen|fexist|fopen|fclose|fcopy)\s*\(\s*'([^']+)'",
            self.source_lower,
        )
        self.assertTrue(filerefs)
        self.assertTrue(all(len(fileref) <= 8 for fileref in filerefs))

    def test_recursively_preserves_relative_paths_and_guards_depth(self):
        self.assertIn("modify zip_tree", self.source_lower)
        self.assertIn("dread(did, i)", self.source_lower)
        self.assertIn("dnum(did)", self.source_lower)
        self.assertIn("relative_dir=catx('/', relative_dir, entry)", self.source_lower)
        self.assertIn("member_path=catx('/', relative_dir, entry)", self.source_lower)
        self.assertIn("if level ge 64", self.source_lower)
        self.assertIn("entry not in ('.', '..')", self.source_lower)

    def test_copies_without_deleting_and_checks_copy_and_archive_members(self):
        self.assertIn("fcopy('zipin', 'zipout')", self.source_lower)
        self.assertIn("if copy_rc ne 0", self.source_lower)
        self.assertIn("dopen('ziplist')", self.source_lower)
        self.assertIn("zip_missing_count", self.source_lower)
        self.assertIn("zip_extra_count", self.source_lower)
        self.assertNotRegex(self.source_lower, r"\bfdelete\s*\(")
        self.assertNotRegex(self.source_lower, r"\bcall\s+system\b|%sysexec|\bx\s+['\"]")
        self.assertIn("partial archive", self.source_lower)

    def test_pipeline_documents_execution_safeguards_and_limits(self):
        self.assertIn("optional standalone zip utility", self.pipeline)
        self.assertIn("_sasprogramfile", self.pipeline)
        self.assertIn("/home/u63529080/zip/", self.pipeline)
        self.assertIn("/home/u63529080/zip/output_sas.zip", self.pipeline)
        self.assertIn("saved programme path is under `/home/u63529080/`", self.pipeline)
        self.assertIn("must not already exist", self.pipeline)
        self.assertIn("never deletes or changes source files", self.pipeline)
        self.assertIn("symbolic links or special files", self.pipeline)
        self.assertIn("have not been run in sas ondemand", self.pipeline)


if __name__ == "__main__":
    unittest.main()