# Corpus Linguistics - Study 1 - Phase 1 - Adilson

Run commands from the repository root; all input and output paths are relative to it.

## 1. Target Corpus compilation

### Source inventory and validation

The inventory reads all files under `corpus/00_sources` without modifying them. It records checksums, strict UTF-8 decoding, BOMs, whitespace, unusual characters, length and duplicate candidates. Filename identifiers are unverified. A short-text flag means fewer than 10 whitespace-separated words, not automatic exclusion. Normalized duplicates use NFC, casefolding and whitespace collapse after removing an initial BOM; they are candidates, not decisions.

After encoding repairs and duplicate removal, the latest `inventory_output/report.json` records 3,907 didactic and 1,960 spontaneous texts, matching expectations. It reports no duplicate, UTF-8 decoding or unusual-character flags. The only flags are 17 short texts, which the researcher reviewed and considered acceptable.

Install the XLSX export dependency with `python -m pip install -r cl_st1_ph1_adilson/requirements.txt`.

Run the Phase 1 tests from the repository root:

```shell
python -m unittest discover -s cl_st1_ph1_adilson/tests
```

```shell
python cl_st1_ph1_adilson/inventory_dialogs.py --output cl_st1_ph1_adilson/inventory_output --seed phase1 --sample-size 100
```

The output directory must be inside the repository, outside the source tree, and not contain existing output files. Choose a new directory for another run. `manifest.jsonl` lists every file and its flags; `report.json` gives counts and per-source length distributions; `flagged.jsonl` lists cases for review; `review_sample.jsonl` contains the deterministic sample of up to 100 files per source. Inventory records initially leave eligibility undecided; the researcher has since considered all current source texts eligible.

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

### Subcorpus selection

```shell
python cl_st1_ph1_adilson/select_dialogs.py
```

The selector samples sorted source paths with seed `20261216`, copying 1,953 texts to each of `corpus/01_dialogs/didactic_1`, `didactic_2` and `spontaneous`. The didactic selections do not overlap. One didactic and seven spontaneous texts remain unselected; all sources remain unchanged. `corpus/01_dialogs/manifest.json` records every source, its SHA-256 checksum and its destination or null if unselected. Manifest paths are relative to the repository root. The selector refuses to overwrite an existing output directory. Selection is not stratified by related source groups or other metadata; provenance and permissions remain considerations for subsequent use.


