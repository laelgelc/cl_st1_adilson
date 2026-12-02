# Corpus Linguistics - Study 1 - Adilson

This corpus linguistics project compares didactic and spontaneous dialogues in Spanish. The [research design](docs/research_design.md) describes the objectives, phases and operational requirements.

## Phase 0: Preliminary work

Sample text encoding conversion was explored in `cl_st1_ph0_adilson/`.

## Phase 1: Target Corpus Compilation

The initial read-only inventory counted 4,004 didactic and 2,017 spontaneous source files. Its [report](cl_st1_ph1_adilson/inventory_output/report.json) and [Phase 1 pipeline](cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md) document technical observations and review candidates. Human review, provenance and permissions checks, eligibility decisions and corpus compilation remain outstanding. Following validation, the target corpus is planned to comprise three subcorpora of 2,000 texts each: `didactic_1`, `didactic_2` and `spontaneous`.

Provisional working copies of all 6,021 texts and editable review registers are in `cl_st1_ph1_adilson/candidates/`. Folder placement is not a final eligibility decision; see the Phase 1 pipeline for the classification rules.

In preparation for analysis, the [Spanish LLM tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md) has been revised using the [Brazilian Portuguese tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md) as a model. It includes Spanish-adapted stance, variable and non-standard forms, digital features and `900`–`919` aggregate categories. The [Spanish summary-variable report](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md) maps their components and overlaps. Aggregates are not mutually exclusive; a deduplicated counting policy remains to be defined.

## Phase 2: Traditional Multi-Dimensional Analysis

The planned traditional multi-dimensional analysis uses `didactic_1` and `spontaneous` to identify dimensions, followed by additive analysis of `didactic_2` on those dimensions. The existing [Phase 2 pipeline](cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) describes an inherited Portuguese composition workflow and requires adaptation and validation for the Spanish dialogue corpus.
