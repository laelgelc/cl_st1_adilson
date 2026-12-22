#!/usr/bin/env python3
"""Submit reviewed Section 8 TMDA prompts to a configurable OpenAI model.

Default prompts are read from interpretation_prompts_section8/ and successful
interpretations are written to interpretation_results_section8/. A live API
submission requires --authorise-api; --dry-run is offline and writes nothing.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import os
import random
import re
import sys
import stat
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ------------------------------------------------------------
# Project defaults
# ------------------------------------------------------------

PHASE_DIR = Path(__file__).resolve().parent
DEFAULT_PROJECT = PHASE_DIR.name
DEFAULT_INPUT_DIR = Path("interpretation_prompts_section8")
DEFAULT_OUTPUT_DIR = Path("interpretation_results_section8")
DEFAULT_MODEL = "gpt-6.2-sol"
DEFAULT_WORKERS = 1
DEFAULT_MAX_OUTPUT_TOKENS = 9000
DEFAULT_RETRIES = 2
DEFAULT_RETRY_BASE_SLEEP = 2.0
DEFAULT_LOG_FILE_NAME = "generate_interpretation_gpt.log"
MANIFEST_STEM = "run_manifest"
FAILED_MANIFEST_STEM = "failed_cases"
PROMPT_NAME_PATTERN = re.compile(r"f[1-5]_(?:pos|neg)\.txt\Z")


# ------------------------------------------------------------
# Environment loading
# ------------------------------------------------------------

# The dotenv file and OpenAI SDK are loaded only after explicit live-run
# authorisation; importing this module for tests or a dry run makes no API call.


# ------------------------------------------------------------
# CLI
# ------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Submit TMDA interpretation prompts to the configured GPT model."
    )

    parser.add_argument(
        "--input",
        "-i",
        default=str(DEFAULT_INPUT_DIR),
        help=(
            "Directory containing prompt files. "
            f"Default: {PHASE_DIR / DEFAULT_INPUT_DIR}; relative paths resolve from the phase directory."
        ),
    )
    parser.add_argument(
        "--output",
        "-o",
        default=str(DEFAULT_OUTPUT_DIR),
        help=(
            "Directory for GPT responses. "
            f"Default: {PHASE_DIR / DEFAULT_OUTPUT_DIR}; relative paths resolve from the phase directory."
        ),
    )
    parser.add_argument(
        "--model",
        "-m",
        default=DEFAULT_MODEL,
        help=f"Model to use. Default: {DEFAULT_MODEL}.",
    )
    parser.add_argument(
        "--max-output-tokens",
        "-t",
        type=int,
        default=DEFAULT_MAX_OUTPUT_TOKENS,
        help=f"Maximum output tokens. Default: {DEFAULT_MAX_OUTPUT_TOKENS}.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Number of parallel workers. Default: {DEFAULT_WORKERS}.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        default=True,
        help="Skip prompts whose output file already exists. Default: enabled.",
    )
    parser.add_argument(
        "--no-skip-existing",
        dest="skip_existing",
        action="store_false",
        help="Reprocess prompts even if output files already exist.",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=DEFAULT_RETRIES,
        help=f"Number of retries for transient API/network failures. Default: {DEFAULT_RETRIES}.",
    )
    parser.add_argument(
        "--retry-base-sleep",
        type=float,
        default=DEFAULT_RETRY_BASE_SLEEP,
        help=f"Base sleep in seconds for exponential backoff. Default: {DEFAULT_RETRY_BASE_SLEEP}.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Optional maximum number of prompt files to process. Use 0 for no limit.",
    )
    parser.add_argument(
        "--log-file",
        default="",
        help=(
            "Optional log-file path. "
            f"Default: <output>/{DEFAULT_LOG_FILE_NAME}; relative overrides resolve from the phase directory."
        ),
    )
    parser.add_argument(
        "--failed-file",
        default="",
        help=(
            "Optional failed-prompts file path. "
            f"Default: <output>/{DEFAULT_FAILED_FILE_NAME}; relative overrides resolve from the phase directory."
        ),
    )

    return parser.parse_args()


# ------------------------------------------------------------
# Logging
# ------------------------------------------------------------

def setup_logging(log_file: Path) -> None:
    """Configure console and file logging."""
    log_file.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def resolve_phase_path(path: str | Path) -> Path:
    """Resolve a path relative to the phase directory, preserving absolute paths."""
    path = Path(path)
    return path if path.is_absolute() else PHASE_DIR / path


def read_text(path: Path) -> str:
    """Read a UTF-8 text file."""
    return path.read_text(encoding="utf-8", errors="ignore")


def write_text(path: Path, content: str) -> None:
    """Write a UTF-8 text file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_failed_prompts(path: Path, failed: list[str]) -> None:
    """Write failed prompt filenames, one per line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(f"{name}\n" for name in failed),
        encoding="utf-8",
    )


def model_supports_temperature(model: str) -> bool:
    """
    Return whether the selected model should receive the temperature parameter.

    Newer GPT reasoning/solution models may reject the Responses API
    temperature parameter. For safety, omit temperature for GPT-5 and later
    families, including names such as:

        gpt-5
        gpt-5.6-sol
        gpt-6.2-sol

    Older GPT-4-family models are still treated as supporting temperature.
    """
    normalized = model.strip().lower()

    no_temperature_prefixes = (
        "gpt-5",
        "gpt-6",
        "o1",
        "o3",
        "o4",
    )

    return not normalized.startswith(no_temperature_prefixes)


def is_transient_error(exc: Exception) -> bool:
    """Return True if the exception looks like a transient API/network error."""
    name = exc.__class__.__name__.lower()
    message = str(exc).lower()

    transient_markers = [
        "rate",
        "timeout",
        "temporar",
        "connection",
        "server",
        "service unavailable",
        "gateway",
        "empty output",
        "429",
        "500",
        "502",
        "503",
        "504",
    ]

    return any(marker in name or marker in message for marker in transient_markers)


def call_api(
        *,
        client: OpenAI,
        model: str,
        full_prompt: str,
        max_output_tokens: int,
) -> str:
    """Send the full prompt file as a single user message."""
    kwargs = {
        "model": model,
        "input": [
            {
                "role": "user",
                "content": full_prompt,
            }
        ],
        "max_output_tokens": max_output_tokens,
    }

    if model_supports_temperature(model):
        kwargs["temperature"] = 0.0

    response = client.responses.create(**kwargs)

    output_text = getattr(response, "output_text", None)

    if not isinstance(output_text, str) or not output_text.strip():
        raise RuntimeError("API returned empty output.")

    return output_text.strip()


def call_api_with_retries(
        *,
        model: str,
        full_prompt: str,
        max_output_tokens: int,
        retries: int,
        base_sleep: float,
) -> str:
    """
    Retry wrapper with exponential backoff and jitter for transient failures.

    Creates a fresh client per prompt to avoid thread-safety assumptions.
    """
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

    last_error: Exception | None = None

    for attempt in range(retries + 1):
        try:
            return call_api(
                client=client,
                model=model,
                full_prompt=full_prompt,
                max_output_tokens=max_output_tokens,
            )

        except Exception as exc:
            last_error = exc

            if attempt >= retries or not is_transient_error(exc):
                break

            sleep_seconds = base_sleep * (2 ** attempt)
            sleep_seconds = sleep_seconds * (0.8 + 0.4 * random.random())

            logging.warning(
                "Attempt %s/%s failed: %s — retrying in %.1fs",
                attempt + 1,
                retries + 1,
                exc,
                sleep_seconds,
                )

            time.sleep(sleep_seconds)

    raise RuntimeError(
        f"API call failed after {retries + 1} attempts: {last_error}"
    ) from last_error


# ------------------------------------------------------------
# Worker
# ------------------------------------------------------------

def process_prompt(
        *,
        path: Path,
        outpath: Path,
        model: str,
        max_tokens: int,
        retries: int,
        base_sleep: float,
) -> bool:
    """Process one prompt file."""
    try:
        logging.info("[WORKER] Reading %s", path.name)

        full_prompt = read_text(path).strip()

        if not full_prompt:
            raise ValueError("Prompt file is empty after stripping.")

        logging.info("[WORKER] Sending to GPT: %s", path.name)

        result = call_api_with_retries(
            model=model,
            full_prompt=full_prompt,
            max_output_tokens=max_tokens,
            retries=retries,
            base_sleep=base_sleep,
        )

        write_text(outpath, result)

        logging.info("[WORKER] Saved → %s", outpath)

        return True

    except Exception as exc:
        logging.error("[ERROR] %s: %s", path.name, exc)
        return False


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main() -> None:
    """Main entry point."""
    args = parse_args()

    input_dir = resolve_phase_path(args.input)
    output_dir = resolve_phase_path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    log_file = (
        resolve_phase_path(args.log_file)
        if args.log_file
        else output_dir / DEFAULT_LOG_FILE_NAME
    )
    failed_file = (
        resolve_phase_path(args.failed_file)
        if args.failed_file
        else output_dir / DEFAULT_FAILED_FILE_NAME
    )

    setup_logging(log_file)

    if not input_dir.exists() or not input_dir.is_dir():
        raise SystemExit(
            f"ERROR: input directory does not exist or is not a directory: {input_dir}"
        )

    if args.workers <= 0:
        raise SystemExit("ERROR: --workers must be greater than 0.")

    if args.max_output_tokens <= 0:
        raise SystemExit("ERROR: --max-output-tokens must be greater than 0.")

    if args.retries < 0:
        raise SystemExit("ERROR: --retries must be non-negative.")

    if args.retry_base_sleep < 0:
        raise SystemExit("ERROR: --retry-base-sleep must be non-negative.")

    if args.limit < 0:
        raise SystemExit("ERROR: --limit must be non-negative.")

    api_key = os.environ.get("OPENAI_API_KEY")

    if not api_key:
        raise SystemExit(
            "ERROR: OPENAI_API_KEY is not set in the environment or env/.env."
        )

    files = sorted(input_dir.glob("*.txt"))

    if args.limit:
        files = files[: args.limit]

    if not files:
        logging.info("No prompt files found.")
        sys.exit(0)

    tasks: list[tuple[Path, Path]] = []

    for prompt_file in files:
        outpath = output_dir / prompt_file.name

        if args.skip_existing and outpath.exists():
            continue

        tasks.append((prompt_file, outpath))

    if not tasks:
        logging.info("Nothing to do: all outputs already exist.")
        sys.exit(0)

    if failed_file.exists():
        failed_file.unlink()

    logging.info("Project: %s", DEFAULT_PROJECT)
    logging.info("Input directory: %s", input_dir)
    logging.info("Output directory: %s", output_dir)
    logging.info("Log file: %s", log_file)
    logging.info("Failed-prompts file: %s", failed_file)
    logging.info("Model: %s", args.model)
    logging.info("Temperature sent: %s", model_supports_temperature(args.model))
    logging.info("Max output tokens: %s", args.max_output_tokens)
    logging.info("Retries: %s", args.retries)
    logging.info("Retry base sleep: %s", args.retry_base_sleep)
    logging.info("Skip existing: %s", args.skip_existing)

    if args.limit:
        logging.info("Limit: %s prompt files", args.limit)

    logging.info("Submitting %s prompts using %s workers…", len(tasks), args.workers)

    succeeded = 0
    failed: list[str] = []

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_map = {
            pool.submit(
                process_prompt,
                path=input_path,
                outpath=output_path,
                model=args.model,
                max_tokens=args.max_output_tokens,
                retries=args.retries,
                base_sleep=args.retry_base_sleep,
            ): input_path
            for input_path, output_path in tasks
        }

        for future in as_completed(future_map):
            prompt_path = future_map[future]

            try:
                ok = future.result()
            except Exception as exc:
                logging.error("[ERROR] Unhandled worker failure for %s: %s", prompt_path.name, exc)
                ok = False

            if ok:
                succeeded += 1
            else:
                failed.append(prompt_path.name)

    logging.info("")
    logging.info("Done. Succeeded: %s/%s", succeeded, len(tasks))

    if failed:
        failed = sorted(failed)
        write_failed_prompts(failed_file, failed)

        logging.error("Failed prompts:")
        for name in failed:
            logging.error("  - %s", name)

        logging.error("Failed-prompts list written to: %s", failed_file)

        raise SystemExit("ERROR: some prompts failed. See log above.")

    logging.info("All prompts completed successfully.")


MANIFEST_FIELDS = (
    "run_id",
    "started_at",
    "finished_at",
    "model",
    "prompt_file",
    "prompt_sha256",
    "status",
    "attempts",
    "response_status",
    "output_file",
    "failure_type",
)
POLE_CHOICES = tuple(f"f{factor}_{pole}" for factor in range(1, 6) for pole in ("pos", "neg"))


class ResponseValidationError(Exception):
    """Raised when a response cannot safely be treated as an interpretation."""

    def __init__(self, failure_type: str, response_status: str) -> None:
        super().__init__(failure_type)
        self.failure_type = failure_type
        self.response_status = response_status


class ResponseRefusalError(ResponseValidationError):
    """Raised when the model explicitly refuses the request."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Submit Section 8 TMDA pole prompts to an OpenAI Responses model."
    )
    parser.add_argument("--input-dir", "--input", dest="input_dir", default=str(DEFAULT_INPUT_DIR))
    parser.add_argument("--output-dir", "--output", dest="output_dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-output-tokens", type=int, default=DEFAULT_MAX_OUTPUT_TOKENS)
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--retries", type=int, default=DEFAULT_RETRIES, help="Retries after an unsuccessful attempt.")
    parser.add_argument("--retry-base-sleep", type=float, default=DEFAULT_RETRY_BASE_SLEEP)
    parser.add_argument("--limit", type=int, default=0, help="Process at most this many sorted prompts; 0 means all.")
    parser.add_argument("--pole", choices=POLE_CHOICES, help="Submit one factor-pole prompt only.")
    parser.add_argument("--dry-run", action="store_true", help="Validate and report selection without writing or submitting.")
    parser.add_argument("--authorise-api", action="store_true", help="Explicitly authorise live external API calls for the selected prompts.")
    parser.add_argument("--overwrite", action="store_true", help="Replace existing successful response files only after a new successful response.")
    parser.add_argument("--env-file", default="env/.env", help="Optional dotenv file, relative to the Phase 2 directory.")
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


def resolve_phase_path(path: str | Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else PHASE_DIR / path


def timestamp_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def make_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + os.urandom(4).hex()


def safe_token(value: Any, default: str = "unknown") -> str:
    token = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value or "")).strip("_")
    return token[:48] or default


def validate_paths(input_dir: Path, output_dir: Path) -> None:
    if not input_dir.is_dir():
        raise ValueError(f"Prompt directory does not exist or is not a directory: {input_dir}")
    if output_dir.is_symlink():
        raise ValueError("The result directory must not be a symbolic link.")
    input_resolved = input_dir.resolve()
    output_resolved = output_dir.resolve()
    if input_resolved == output_resolved or input_resolved in output_resolved.parents or output_resolved in input_resolved.parents:
        raise ValueError("Prompt and result directories must be separate, non-overlapping trees.")
    if output_dir.exists() and not output_dir.is_dir():
        raise ValueError("The result path exists but is not a directory.")


def load_selected_prompts(input_dir: Path, pole: str | None, limit: int) -> list[tuple[Path, str, str]]:
    paths = sorted(input_dir.glob("*.txt"))
    paths = [path for path in paths if PROMPT_NAME_PATTERN.fullmatch(path.name)]
    if pole:
        paths = [path for path in paths if path.stem == pole]
    if limit:
        paths = paths[:limit]
    if not paths:
        raise ValueError("No matching factor-pole prompt files were found.")

    prompts = []
    for path in paths:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Prompt must be a regular, non-symlink file: {path.name}")
        content_bytes = path.read_bytes()
        try:
            content = content_bytes.decode("utf-8").strip()
        except UnicodeDecodeError as exc:
            raise ValueError(f"Prompt is not valid UTF-8: {path.name}") from exc
        if not content:
            raise ValueError(f"Prompt is empty: {path.name}")
        prompts.append((path, content, hashlib.sha256(content_bytes).hexdigest()))
    return prompts


def output_path_for(prompt_path: Path, output_dir: Path) -> Path:
    return output_dir / f"{prompt_path.stem}.md"


def response_has_refusal(response: Any) -> bool:
    for item in getattr(response, "output", None) or []:
        for content in getattr(item, "content", None) or []:
            if getattr(content, "type", None) == "refusal" or getattr(content, "refusal", None):
                return True
    return False


def extract_response_text(response: Any) -> tuple[str, str]:
    status = safe_token(getattr(response, "status", None))
    if getattr(response, "status", None) != "completed":
        raise ResponseValidationError("incomplete_response", status)
    if response_has_refusal(response):
        raise ResponseRefusalError("refusal", status)
    text = getattr(response, "output_text", None)
    if not isinstance(text, str) or not text.strip():
        raise ResponseValidationError("empty_response", status)
    return text.strip(), status


def is_transient_api_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    if status in {408, 409, 429, 500, 502, 503, 504}:
        return True
    name = exc.__class__.__name__.lower()
    return any(marker in name for marker in ("timeout", "connection", "ratelimit", "internalserver", "serviceunavailable"))


def create_openai_client() -> Any:
    from openai import OpenAI

    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def request_interpretation(
    *, client: Any, model: str, prompt: str, max_output_tokens: int
) -> tuple[str, str]:
    response = client.responses.create(
        model=model,
        input=prompt,
        max_output_tokens=max_output_tokens,
        store=False,
    )
    return extract_response_text(response)


def atomic_write_bytes(path: Path, content: bytes, *, overwrite: bool) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary_path = Path(stream.name)
            stream.write(content)
        if overwrite:
            os.replace(temporary_path, path)
        else:
            try:
                os.link(temporary_path, path)
            except FileExistsError:
                return False
        return True
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def run_prompt(
    *, prompt_path: Path, prompt: str, prompt_hash: str, result_path: Path,
    run_id: str, started_at: str, model: str, max_output_tokens: int,
    retries: int, retry_base_sleep: float, overwrite: bool,
    client_factory: Any,
) -> dict[str, Any]:
    if result_path.is_symlink():
        raise ValueError(f"Refusing symbolic-link result path: {result_path.name}")
    if result_path.exists() and not result_path.is_file():
        raise ValueError(f"Result path is not a regular file: {result_path.name}")
    if result_path.exists() and not overwrite:
        return skipped_record(
            prompt_path=prompt_path,
            prompt_hash=prompt_hash,
            result_path=result_path,
            run_id=run_id,
            started_at=started_at,
            model=model,
        )

    attempts = 0
    response_status = "not_started"
    failure_type = ""
    status = "failed"
    try:
        client = client_factory()
        for attempt in range(retries + 1):
            attempts = attempt + 1
            try:
                text, response_status = request_interpretation(
                    client=client,
                    model=model,
                    prompt=prompt,
                    max_output_tokens=max_output_tokens,
                )
                installed = atomic_write_bytes(
                    result_path, (text + "\n").encode("utf-8"), overwrite=overwrite
                )
                if installed:
                    status = "success"
                    failure_type = ""
                else:
                    status = "skipped_existing"
                    failure_type = ""
                break
            except ResponseRefusalError as exc:
                status = "refused"
                failure_type = exc.failure_type
                response_status = exc.response_status
                break
            except ResponseValidationError as exc:
                failure_type = exc.failure_type
                response_status = exc.response_status
            except Exception as exc:
                failure_type = safe_token(exc.__class__.__name__, "api_error")
                response_status = "api_error"
                if not is_transient_api_error(exc):
                    break

            if attempt < retries:
                delay = retry_base_sleep * (2 ** attempt) * (0.8 + 0.4 * random.random())
                if delay:
                    time.sleep(delay)
        else:
            status = "invalid_response" if failure_type in {"incomplete_response", "empty_response"} else "failed"
        if status == "failed" and failure_type in {"incomplete_response", "empty_response"}:
            status = "invalid_response"
    except Exception as exc:
        failure_type = safe_token(exc.__class__.__name__, "worker_error")
        status = "failed"

    finished_at = timestamp_utc()
    return {
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "model": model,
        "prompt_file": prompt_path.name,
        "prompt_sha256": prompt_hash,
        "status": status,
        "attempts": attempts,
        "response_status": response_status,
        "output_file": result_path.name,
        "failure_type": failure_type,
    }


def call_api(
    *, client: Any, model: str, full_prompt: str, max_output_tokens: int
) -> str:
    """Compatibility helper using the validated, non-stored Responses request."""
    text, _response_status = request_interpretation(
        client=client,
        model=model,
        prompt=full_prompt,
        max_output_tokens=max_output_tokens,
    )
    return text


def call_api_with_retries(
    *, model: str, full_prompt: str, max_output_tokens: int,
    retries: int, base_sleep: float,
) -> str:
    """Compatibility helper with bounded retries and non-sensitive errors."""
    client = create_openai_client()
    failure_type = "request_failed"
    for attempt in range(retries + 1):
        try:
            return call_api(
                client=client,
                model=model,
                full_prompt=full_prompt,
                max_output_tokens=max_output_tokens,
            )
        except ResponseRefusalError:
            raise RuntimeError("The model refused the prompt.") from None
        except ResponseValidationError as exc:
            failure_type = exc.failure_type
        except Exception as exc:
            failure_type = safe_token(exc.__class__.__name__, "api_error")
            if not is_transient_api_error(exc):
                break
        if attempt < retries and base_sleep:
            time.sleep(base_sleep * (2 ** attempt) * (0.8 + 0.4 * random.random()))
    raise RuntimeError(f"API request unsuccessful: {failure_type}") from None


def process_prompt(
    *, path: Path, outpath: Path, model: str, max_tokens: int,
    retries: int, base_sleep: float,
) -> bool:
    """Compatibility worker delegating to the safe response and output path."""
    try:
        prompt_bytes = path.read_bytes()
        prompt = prompt_bytes.decode("utf-8").strip()
        if not prompt:
            return False
        row = run_prompt(
            prompt_path=path,
            prompt=prompt,
            prompt_hash=hashlib.sha256(prompt_bytes).hexdigest(),
            result_path=outpath,
            run_id=make_run_id(),
            started_at=timestamp_utc(),
            model=model,
            max_output_tokens=max_tokens,
            retries=retries,
            retry_base_sleep=base_sleep,
            overwrite=False,
            client_factory=create_openai_client,
        )
        return row["status"] in {"success", "skipped_existing"}
    except (OSError, UnicodeDecodeError, ValueError):
        return False


def skipped_record(
    *, prompt_path: Path, prompt_hash: str, result_path: Path,
    run_id: str, started_at: str, model: str,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": timestamp_utc(),
        "model": model,
        "prompt_file": prompt_path.name,
        "prompt_sha256": prompt_hash,
        "status": "skipped_existing",
        "attempts": 0,
        "response_status": "not_submitted",
        "output_file": result_path.name,
        "failure_type": "",
    }


def write_manifest_file(path: Path, rows: list[dict[str, Any]], file_format: str, *, overwrite: bool) -> None:
    if file_format == "ndjson":
        content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf-8")
    elif file_format == "tsv":
        from io import StringIO

        stream = StringIO(newline="")
        writer = csv.DictWriter(stream, fieldnames=MANIFEST_FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        content = stream.getvalue().encode("utf-8")
    elif file_format == "xlsx":
        from io import BytesIO
        from openpyxl import Workbook

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Run manifest"
        sheet.append(list(MANIFEST_FIELDS))
        for row in rows:
            sheet.append([row[field] for field in MANIFEST_FIELDS])
        stream = BytesIO()
        workbook.save(stream)
        content = stream.getvalue()
    else:
        raise ValueError(f"Unsupported manifest format: {file_format}")
    if not atomic_write_bytes(path, content, overwrite=overwrite):
        raise FileExistsError(f"Refusing to overwrite timestamped manifest: {path.name}")


def write_manifests(output_dir: Path, rows: list[dict[str, Any]], run_id: str) -> None:
    failed_rows = [row for row in rows if row["status"] in {"failed", "invalid_response", "refused"}]
    for stem, selected_rows in ((MANIFEST_STEM, rows), (FAILED_MANIFEST_STEM, failed_rows)):
        for file_format in ("ndjson", "tsv", "xlsx"):
            extension = "ndjson" if file_format == "ndjson" else file_format
            timestamped = output_dir / f"{stem}_{run_id}.{extension}"
            current = output_dir / f"{stem}.{extension}"
            write_manifest_file(timestamped, selected_rows, file_format, overwrite=False)
            write_manifest_file(current, selected_rows, file_format, overwrite=True)


def setup_safe_logging(output_dir: Path) -> None:
    log_path = output_dir / DEFAULT_LOG_FILE_NAME
    if log_path.is_symlink() or (log_path.exists() and not log_path.is_file()):
        raise ValueError("The log path must be a regular, non-symlink file.")
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    os.chmod(log_path, 0o600)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(console)
    root_logger.addHandler(file_handler)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.workers <= 0 or args.max_output_tokens <= 0:
        raise SystemExit("ERROR: --workers and --max-output-tokens must be greater than zero.")
    if (
        args.retries < 0
        or args.retry_base_sleep < 0
        or args.retry_base_sleep == float("inf")
        or args.retry_base_sleep != args.retry_base_sleep
        or args.limit < 0
        or not args.model.strip()
    ):
        raise SystemExit("ERROR: retries, retry sleep and limit must be non-negative.")
    input_dir = resolve_phase_path(args.input_dir)
    output_dir = resolve_phase_path(args.output_dir)
    try:
        validate_paths(input_dir, output_dir)
        prompts = load_selected_prompts(input_dir, args.pole, args.limit)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"ERROR: {exc}") from exc

    run_id = make_run_id()
    started_at = timestamp_utc()
    requested = []
    already_existing = []
    for prompt_path, prompt, prompt_hash in prompts:
        result_path = output_path_for(prompt_path, output_dir)
        if result_path.is_symlink():
            raise SystemExit(f"ERROR: Refusing symbolic-link result path: {result_path.name}")
        if result_path.exists() and not result_path.is_file():
            raise SystemExit(f"ERROR: Result path is not a regular file: {result_path.name}")
        if result_path.exists() and not args.overwrite:
            already_existing.append((prompt_path, prompt, prompt_hash, result_path))
        else:
            requested.append((prompt_path, prompt, prompt_hash, result_path))

    if args.dry_run:
        print(f"Dry run: {len(prompts)} prompt(s) validated; {len(requested)} would be submitted; {len(already_existing)} would be skipped.")
        print(f"Model: {args.model}; output directory: {output_dir}; no files written and no API calls made.")
        return 0

    if requested and not args.authorise_api:
        raise SystemExit("ERROR: live requests are disabled; add --authorise-api only after confirming permissions and model data-handling terms.")

    client_factory = None
    if requested:
        try:
            from dotenv import load_dotenv
        except ImportError as exc:
            raise SystemExit("ERROR: python-dotenv is required to load the configured environment file.") from exc
        load_dotenv(dotenv_path=resolve_phase_path(args.env_file), override=False)
        if not os.environ.get("OPENAI_API_KEY"):
            raise SystemExit("ERROR: OPENAI_API_KEY is unavailable; no prompt was submitted.")
        try:
            from openai import OpenAI  # noqa: F401
            import openpyxl  # noqa: F401
        except ImportError as exc:
            raise SystemExit("ERROR: the live-run environment needs the OpenAI SDK and openpyxl; no prompt was submitted.") from exc
        client_factory = create_openai_client
    else:
        try:
            import openpyxl  # noqa: F401
        except ImportError as exc:
            raise SystemExit("ERROR: openpyxl is required for XLSX manifests.") from exc

    output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stat.S_IMODE(output_dir.stat().st_mode) & 0o077:
        raise SystemExit("ERROR: result directory permissions are not private; restrict access before running.")
    try:
        setup_safe_logging(output_dir)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"ERROR: cannot safely configure logging: {exc}") from exc
    logging.info("Starting run %s: %s prompt(s), model %s, workers %s.", run_id, len(prompts), args.model, args.workers)
    records = [
        skipped_record(
            prompt_path=path,
            prompt_hash=prompt_hash,
            result_path=result_path,
            run_id=run_id,
            started_at=started_at,
            model=args.model,
        )
        for path, _prompt, prompt_hash, result_path in already_existing
    ]
    tasks = []
    for prompt_path, prompt, prompt_hash, result_path in requested:
        tasks.append((prompt_path, prompt, prompt_hash, result_path))

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        future_map = {
            pool.submit(
                run_prompt,
                prompt_path=path,
                prompt=prompt,
                prompt_hash=prompt_hash,
                result_path=result_path,
                run_id=run_id,
                started_at=started_at,
                model=args.model,
                max_output_tokens=args.max_output_tokens,
                retries=args.retries,
                retry_base_sleep=args.retry_base_sleep,
                overwrite=args.overwrite,
                client_factory=client_factory,
            ): path.name
            for path, prompt, prompt_hash, result_path in tasks
        }
        for future in as_completed(future_map):
            try:
                row = future.result()
            except Exception as exc:
                row = {
                    "run_id": run_id, "started_at": started_at, "finished_at": timestamp_utc(),
                    "model": args.model, "prompt_file": future_map[future], "prompt_sha256": "",
                    "status": "failed", "attempts": 0, "response_status": "worker_error",
                    "output_file": Path(future_map[future]).with_suffix(".md").name,
                    "failure_type": safe_token(exc.__class__.__name__, "worker_error"),
                }
            records.append(row)
            logging.info("Prompt %s: %s after %s attempt(s).", row["prompt_file"], row["status"], row["attempts"])

    records.sort(key=lambda row: row["prompt_file"])
    write_manifests(output_dir, records, run_id)
    successes = sum(row["status"] == "success" for row in records)
    failures = sum(row["status"] in {"failed", "invalid_response", "refused"} for row in records)
    logging.info("Completed run %s: %s success(es), %s skipped, %s unsuccessful.", run_id, successes, len(already_existing), failures)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())