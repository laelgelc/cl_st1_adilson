# Corpus Linguistics - Study 1 - Phase 1 - Adilson

Run commands from the repository root; all input and output paths are relative to it.

## 1. Target Corpus compilation

### Source inventory and validation

The inventory reads all files under `corpus/00_sources` without modifying them. It records checksums, strict UTF-8 decoding, BOMs, whitespace, unusual characters, length and duplicate candidates. Filename identifiers are unverified. A short-text flag means fewer than 10 whitespace-separated words, not automatic exclusion. Normalized duplicates use NFC, casefolding and whitespace collapse after removing an initial BOM; they are candidates, not decisions.

After encoding repairs and duplicate removal, the latest `inventory_output/report.json` records 3,907 didactic and 1,960 spontaneous texts, matching expectations. It reports no duplicate, UTF-8 decoding or unusual-character flags. The only flags are 17 short texts, which the researcher reviewed and considered acceptable.

Install the XLSX export dependency with `python -m pip install -r cl_st1_ph1_adilson/requirements.txt`.

```shell
python cl_st1_ph1_adilson/inventory_dialogs.py --output cl_st1_ph1_adilson/inventory_output --seed phase1 --sample-size 100
```

The output directory must be inside the repository, outside the source tree, and not contain existing output files. Choose a new directory for another run. `manifest.jsonl` lists every file and its flags; `report.json` gives counts and per-source length distributions; `flagged.jsonl` lists cases for review; `review_sample.jsonl` contains the deterministic sample of up to 100 files per source. Review the union of flagged and sampled files, recording decisions and reasons in a separate review record; eligibility is initially undecided for every file. Resolve provenance, permissions, transcription and dialogue criteria with the researcher before estimating eligible counts or designing the split.

`flagged.tsv` and `flagged.xlsx` contain the same flagged records in tabular form. Lists and objects are JSON-encoded in cells; missing or null values are blank. The TSV is UTF-8 and uses standard quoted fields for tabs and newlines.

### Completed encoding and duplicate work

Texts previously flagged for unusual characters have been repaired. `repair_unusual_characters.py` generated review copies by strictly reversing Latin-1 or Windows-1252 misdecoding while preserving BOMs; strict reversibility alone does not establish intended wording, and other mojibake may remain undetected. The current inventory is post-repair and is not the earlier repair input.

Historical command (do not rerun with the current inventory):

```shell
python cl_st1_ph1_adilson/repair_unusual_characters.py
```

Within each source group, the first path in each normalized duplicate group was retained. The other files were moved to the corresponding `corpus/dialogos_didacticos_exact_duplicate`, `corpus/dialogos_didacticos_normalized_duplicate`, `corpus/dialogos_espontaneos_exact_duplicate` or `corpus/dialogos_espontaneos_normalized_duplicate` directory. `duplicate_moves.tsv` records source and destination paths, representatives, matching paths, classifications and checksums. These directories are outside `corpus/00_sources` and are not included in the current inventory.

Historical command (do not rerun; it moves source files and refuses to run while the move register exists):

```shell
python cl_st1_ph1_adilson/move_duplicates.py
```

### Remaining work

Review the reproducible sample and record remaining eligibility decisions and reasons. Confirm provenance, permissions, dialogue suitability and transcription treatment before selection. The targets are 1,953 texts each for `didactic_1`, `didactic_2` and `spontaneous`; this requires 3,906 eligible didactic and 1,953 eligible spontaneous texts, leaving margins of one and seven respectively at current counts. Design the seeded selection and split after validation, considering balance and separation of related source groups where metadata permits.


