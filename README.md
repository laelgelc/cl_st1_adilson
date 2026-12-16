# Corpus Linguistics - Study 1 - Adilson

This corpus linguistics project compares didactic and spontaneous dialogues in Spanish. The [research design](docs/research_design.md) describes the objectives, phases and operational requirements.

## Phase 0: Preliminary work

Sample text encoding conversion was explored in `cl_st1_ph0_adilson/`.

## Phase 1: Target Corpus Compilation

The latest read-only inventory counted 4,002 didactic and 2,017 spontaneous source files, matching the expected counts. The earlier didactic count of 4,004 included two DOCX files moved outside the source tree. The [report](cl_st1_ph1_adilson/inventory_output/report.json) records 714 files with review flags and no UTF-8 decoding failures; flags are not final eligibility decisions. The [Phase 1 pipeline](cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md) documents the process. Human review, provenance and permissions checks, eligibility decisions and corpus compilation remain outstanding. Following validation, the target corpus is planned to comprise three subcorpora of 2,000 texts each: `didactic_1`, `didactic_2` and `spontaneous`.


In preparation for analysis, the [Spanish LLM tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md) has been revised using the [Brazilian Portuguese tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md) as a model. It includes Spanish-adapted stance, variable and non-standard forms, digital features and `900`–`919` aggregate categories. The [Spanish summary-variable report](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md) maps their components and overlaps. Aggregates are not mutually exclusive; a deduplicated counting policy remains to be defined.

## Phase 2: Traditional Multi-Dimensional Analysis

The planned traditional multi-dimensional analysis uses `didactic_1` and `spontaneous` to identify dimensions, followed by additive analysis of `didactic_2` on those dimensions. The existing [Phase 2 pipeline](cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) describes an inherited Portuguese composition workflow and requires adaptation and validation for the Spanish dialogue corpus.
