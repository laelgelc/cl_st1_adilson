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

### Manual inspection

Prepare byte-for-byte copies of the union of flagged and sampled files, and a review register, from the repository root:

```shell
python cl_st1_ph1_adilson/prepare_inspection.py
```

The initial `inspection/` contains 896 copies: 693 under `dialogos_didacticos/` and 203 under `dialogos_espontaneos/`. Source-relative paths are preserved, and checksums are verified against the inventory before copying. The `review.tsv` and `review.xlsx` registers identify each original and copy, all flags, sample membership and checksum, with status and eligibility initially undecided and space for reasons and notes. Choose one register as the working record: the two files are independent and edits are not synchronized. Flags can overlap and do not constitute eligibility decisions. Keep originals unchanged; consult the inventory manifest for additional details such as duplicate candidates and decoding errors.

The command refuses to overwrite an existing inspection directory or its decisions. For another run, specify a new root-relative `--output` directory outside the sources and inventory. Review the records and agree on eligibility criteria, provenance and permissions before corpus selection.

### Provisional candidates

Prepare working copies of all inventoried sources, without changing the originals:

```shell
python cl_st1_ph1_adilson/prepare_candidates.py
```

`candidates/for_eligibility/` and `candidates/for_rejection/` each contain source-group subdirectories. The initial run placed 5,459 files in the former and 562 in the latter. `invalid_utf8`, `unusual_characters` and `whitespace_only` take rejection precedence; unusual characters warrant inspection, not an assumption of incorrect encoding. Exact and normalized duplicates form connected groups across both sources: the lexically first path without a rejection flag is the representative, and other members are placed for rejection. If every member has a rejection flag, all are placed for rejection. All remaining files, including short texts and unrecognized filenames, are placed for eligibility.

These are provisional placements, not final decisions. `candidates/review.tsv` and `candidates/review.xlsx` contain original and copy paths, flags, checksums, placement reasons, duplicate representatives and undecided review fields. Choose one as the working register; they are not synchronized with each other or the earlier inspection registers. The programme checks source paths, manifest completeness and checksums, and refuses to overwrite existing output. Use a new root-relative `--output` for another run; unexpected source groups, unreadable and empty files require explicit resolution first.
