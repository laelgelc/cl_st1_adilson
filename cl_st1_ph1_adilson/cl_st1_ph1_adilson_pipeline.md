# Corpus Linguistics - Study 1 - Phase 1 - Adilson

Run commands from the repository root; all input and output paths are relative to it.

## 1. Target Corpus compilation

### Source inventory and validation

The inventory reads all files under `corpus/00_sources` without modifying them. It records checksums, strict UTF-8 decoding, BOMs, whitespace, unusual characters, length and duplicate candidates. Filename identifiers are unverified. A short-text flag means fewer than 10 whitespace-separated words, not automatic exclusion. Normalized duplicates use NFC, casefolding and whitespace collapse after removing an initial BOM; they are candidates, not decisions.

Install the XLSX export dependency with `python -m pip install -r cl_st1_ph1_adilson/requirements.txt`.

```shell
python cl_st1_ph1_adilson/inventory_dialogs.py --output cl_st1_ph1_adilson/inventory_output --seed phase1 --sample-size 100
```

The output directory must be inside the repository, outside the source tree, and not contain existing output files. Choose a new directory for another run. `manifest.jsonl` lists every file and its flags; `report.json` gives counts and per-source length distributions; `flagged.jsonl` lists cases for review; `review_sample.jsonl` contains the deterministic sample of up to 100 files per source. Review the union of flagged and sampled files, recording decisions and reasons in a separate review record; eligibility is initially undecided for every file. Resolve provenance, permissions, transcription and dialogue criteria with the researcher before estimating eligible counts or designing the split.

`flagged.tsv` and `flagged.xlsx` contain the same flagged records in tabular form. Lists and objects are JSON-encoded in cells; missing or null values are blank. The TSV is UTF-8 and uses standard quoted fields for tabs and newlines.

### Encoding repair proposals

```shell
python cl_st1_ph1_adilson/repair_unusual_characters.py
```

The script reads the flagged inventory and checks each source checksum before creating `encoding_repairs/`. It strictly reverses Latin-1 or Windows-1252 misdecoding per file, preserving the original BOM. It stops before creating output if a file has changed, cannot be reversed, or produces conflicting results. Choose a new `--output` directory for another run; existing output is never overwritten.

`copies/` contains 416 proposed repairs, `repairs.jsonl` records paths, methods, checksums and pending review status, and `changes.diff` shows the text changes. The originals and existing inventory remain unchanged. Strict reversibility is not proof of correct wording: review the changes against authoritative sources where possible, record decisions separately, and rerun validation and duplicate detection on the reviewed corpus before deciding eligibility. Other mojibake may exist outside the flagged set.


