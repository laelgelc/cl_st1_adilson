# Corpus Linguistics - Study 1 - Adilson

This corpus linguistics project compares didactic and spontaneous dialogues in Spanish. The [research design](docs/research_design.md) describes the objectives, phases and operational requirements.

## Phase 0: Preliminary work

Sample text encoding conversion was explored in `cl_st1_ph0_adilson/`.

## Phase 1: Target Corpus Compilation

The latest [inventory report](cl_st1_ph1_adilson/inventory_output/report.json) records 3,907 didactic and 1,960 spontaneous texts, matching expectations after duplicate removal. Its only flags are 17 short texts, which the researcher reviewed and considered acceptable; no duplicate, UTF-8 or unusual-character flags remain. The [move register](cl_st1_ph1_adilson/duplicate_moves.tsv) records the removed duplicates. The researcher considers all current source texts eligible. The [Phase 1 pipeline](cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md) documents source preparation. Provenance and permissions checks remain important for subsequent use.


In preparation for analysis, the [Spanish LLM tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md) has been revised using the [Brazilian Portuguese tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md) as a model. It includes Spanish-adapted stance, variable and non-standard forms, digital features and `900`–`919` aggregate categories. The [Spanish summary-variable report](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md) maps their components and overlaps. Aggregates are not mutually exclusive; a deduplicated counting policy remains to be defined.

## Phase 2: Traditional Multi-Dimensional Analysis

Selection belongs to Phase 2, using `cl_st1_ph2_adilson/select_dialogues.py` and output `cl_st1_ph2_adilson/corpus/01_dialogues/`. A seeded selection produced three subcorpora of 1,953 texts each; its manifest records selected and unselected texts. The Spanish SAS programme is a substantial adaptation of the Brazilian Portuguese reference and configures five rotated factors rather than four. The latest additive run matched all 54 saved feature assignments and reproduced all 3,906 base-document score records within the specified tolerance, then scored 1,953 `didactic_2` texts and exported scores for all 5,859 texts. These reproducibility checks do not validate the dimensions' interpretation. The SAS programme now includes one-way ANOVA, group descriptives, Levene and Welch tests, Tukey-adjusted comparisons, subcorpus boxplots and score-pole mosaics; the new sections have not yet been run in SAS OnDemand, so their outputs and statistical results remain unverified. See the [Phase 2 pipeline](cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) for methods, output files, prerequisites, overwrite safeguards and qualifications.