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

The initial inventory found 4,004 didactic and 2,017 spontaneous files, matching expectations. It flagged 716 files, including two invalid UTF-8 files, 18 short texts, 264 exact-duplicate and 290 normalized-duplicate candidate files, and 416 files with unusual characters; categories overlap. There were 6,019 UTF-8 BOMs. See the report and manifest for details; these observations do not imply exclusion.
