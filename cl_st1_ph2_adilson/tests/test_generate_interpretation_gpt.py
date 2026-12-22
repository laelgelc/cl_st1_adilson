import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


PHASE_DIR = Path(__file__).resolve().parents[1]
SCRIPT = PHASE_DIR / "generate_interpretation_gpt.py"
SPEC = importlib.util.spec_from_file_location("generate_interpretation_gpt", SCRIPT)
generator = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = generator
SPEC.loader.exec_module(generator)


class FakeResponses:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class FakeClient:
    def __init__(self, responses):
        self.responses = FakeResponses(responses)


class GenerateInterpretationGptTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.input_dir = self.root / "prompts"
        self.output_dir = self.root / "results"
        self.input_dir.mkdir()
        self.prompt_path = self.input_dir / "f1_pos.txt"
        self.prompt_path.write_text("private prompt content", encoding="utf-8")
        self.prompt_bytes = self.prompt_path.read_bytes()
        self.prompt_hash = generator.hashlib.sha256(self.prompt_bytes).hexdigest()

    def tearDown(self):
        self.temp_dir.cleanup()

    @staticmethod
    def response(text="A cautious interpretation.", status="completed", output=None):
        return SimpleNamespace(status=status, output_text=text, output=output or [])

    def run_prompt(self, client, *, retries=0, overwrite=False):
        return generator.run_prompt(
            prompt_path=self.prompt_path,
            prompt="private prompt content",
            prompt_hash=self.prompt_hash,
            result_path=self.output_dir / "f1_pos.md",
            run_id="run_test",
            started_at="2026-12-22T00:00:00Z",
            model="gpt-6.2-sol",
            max_output_tokens=9000,
            retries=retries,
            retry_base_sleep=0,
            overwrite=overwrite,
            client_factory=lambda: client,
        )

    def test_dry_run_validates_without_writing_or_submitting(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--input-dir",
                str(self.input_dir),
                "--output-dir",
                str(self.output_dir),
                "--pole",
                "f1_pos",
                "--dry-run",
            ],
            cwd=PHASE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1 prompt(s) validated", result.stdout)
        self.assertIn("no files written and no API calls made", result.stdout)
        self.assertNotIn("private prompt content", result.stdout)
        self.assertFalse(self.output_dir.exists())

    def test_live_submission_requires_explicit_authorisation_before_writing(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--input-dir",
                str(self.input_dir),
                "--output-dir",
                str(self.output_dir),
            ],
            cwd=PHASE_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--authorise-api", result.stderr)
        self.assertFalse(self.output_dir.exists())

    def test_default_model_and_pole_selection(self):
        (self.input_dir / "f1_neg.txt").write_text("negative prompt", encoding="utf-8")
        (self.input_dir / "f2_pos.txt").write_text("another prompt", encoding="utf-8")
        selected = generator.load_selected_prompts(self.input_dir, "f1_neg", 1)
        self.assertEqual([item[0].name for item in selected], ["f1_neg.txt"])
        self.assertEqual(generator.DEFAULT_MODEL, "gpt-6.2-sol")

    def test_completed_response_is_saved_and_request_disables_storage(self):
        client = FakeClient([self.response()])
        result = self.run_prompt(client)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["attempts"], 1)
        self.assertEqual((self.output_dir / "f1_pos.md").read_text(encoding="utf-8"), "A cautious interpretation.\n")
        self.assertFalse(client.responses.calls[0].get("store"))
        self.assertNotIn("temperature", client.responses.calls[0])
        self.assertEqual(client.responses.calls[0]["input"], "private prompt content")

    def test_compatibility_api_helper_uses_same_non_stored_request(self):
        client = FakeClient([self.response("Interpretation")])
        result = generator.call_api(
            client=client,
            model="gpt-6.2-sol",
            full_prompt="private prompt content",
            max_output_tokens=9000,
        )
        self.assertEqual(result, "Interpretation")
        self.assertFalse(client.responses.calls[0]["store"])
        self.assertNotIn("temperature", client.responses.calls[0])

    def test_incomplete_response_retries_then_succeeds(self):
        client = FakeClient([self.response("partial", status="incomplete"), self.response("Completed")])
        result = self.run_prompt(client, retries=1)
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(len(client.responses.calls), 2)
        self.assertEqual(result["failure_type"], "")

    def test_refusal_is_recorded_without_saving_or_retrying(self):
        refusal = SimpleNamespace(type="refusal", refusal="not sent to manifests")
        client = FakeClient([self.response("", output=[SimpleNamespace(content=[refusal])])])
        result = self.run_prompt(client, retries=2)
        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["failure_type"], "refusal")
        self.assertEqual(result["attempts"], 1)
        self.assertFalse((self.output_dir / "f1_pos.md").exists())

    def test_empty_completed_response_retries_and_is_invalid(self):
        client = FakeClient([self.response(""), self.response(" ")])
        result = self.run_prompt(client, retries=1)
        self.assertEqual(result["status"], "invalid_response")
        self.assertEqual(result["failure_type"], "empty_response")
        self.assertEqual(result["attempts"], 2)
        self.assertFalse((self.output_dir / "f1_pos.md").exists())

    def test_failed_overwrite_preserves_previous_successful_output(self):
        self.output_dir.mkdir()
        result_path = self.output_dir / "f1_pos.md"
        result_path.write_text("previous approved result", encoding="utf-8")
        client = FakeClient([self.response("partial", status="incomplete")])
        result = self.run_prompt(client, overwrite=True)
        self.assertEqual(result["status"], "invalid_response")
        self.assertEqual(result_path.read_text(encoding="utf-8"), "previous approved result")

    def test_existing_result_is_skipped_without_creating_a_client(self):
        self.output_dir.mkdir()
        result_path = self.output_dir / "f1_pos.md"
        result_path.write_text("previous approved result", encoding="utf-8")

        def unexpected_client():
            self.fail("An existing result must be skipped before any API client is created.")

        result = generator.run_prompt(
            prompt_path=self.prompt_path,
            prompt="private prompt content",
            prompt_hash=self.prompt_hash,
            result_path=result_path,
            run_id="run_test",
            started_at="2026-12-22T00:00:00Z",
            model="gpt-6.2-sol",
            max_output_tokens=9000,
            retries=0,
            retry_base_sleep=0,
            overwrite=False,
            client_factory=unexpected_client,
        )
        self.assertEqual(result["status"], "skipped_existing")
        self.assertEqual(result["attempts"], 0)
        self.assertEqual(result_path.read_text(encoding="utf-8"), "previous approved result")

    def test_api_failure_does_not_expose_exception_message(self):
        client = FakeClient([RuntimeError("private prompt and credential-like detail")])
        result = self.run_prompt(client, retries=0)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failure_type"], "RuntimeError")
        self.assertNotIn("private prompt", str(result))
        self.assertFalse((self.output_dir / "f1_pos.md").exists())

    def test_manifests_include_failures_without_prompt_or_response_text(self):
        success = {
            "run_id": "run_test", "started_at": "start", "finished_at": "end",
            "model": "gpt-6.2-sol", "prompt_file": "f1_pos.txt", "prompt_sha256": self.prompt_hash,
            "status": "success", "attempts": 1, "response_status": "completed",
            "output_file": "f1_pos.md", "failure_type": "",
        }
        failure = {**success, "prompt_file": "f1_neg.txt", "status": "refused", "failure_type": "refusal"}
        self.output_dir.mkdir()
        generator.write_manifests(self.output_dir, [success, failure], "run_test")
        for stem in ("run_manifest", "failed_cases"):
            for extension in ("ndjson", "tsv", "xlsx"):
                self.assertTrue((self.output_dir / f"{stem}.{extension}").is_file())
                self.assertTrue((self.output_dir / f"{stem}_run_test.{extension}").is_file())
        rows = [json.loads(line) for line in (self.output_dir / "run_manifest.ndjson").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["status"] for row in rows], ["success", "refused"])
        failed_rows = (self.output_dir / "failed_cases.ndjson").read_text(encoding="utf-8")
        self.assertIn('"failure_type": "refusal"', failed_rows)
        self.assertNotIn("private prompt content", failed_rows)
        self.assertNotIn("A cautious interpretation", failed_rows)
        from openpyxl import load_workbook

        workbook = load_workbook(self.output_dir / "run_manifest.xlsx", read_only=True)
        sheet = workbook.active
        self.assertEqual(sheet.max_row, 3)
        self.assertEqual(sheet.cell(row=3, column=7).value, "refused")
        workbook.close()


if __name__ == "__main__":
    unittest.main()