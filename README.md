# Corpus Linguistics - Study 1 - Adilson

This corpus linguistics project compares didactic and spontaneous dialogues in Spanish. The [research design](docs/research_design.md) describes the objectives, phases and operational requirements.

## Phase 0: Preliminary work

Sample text encoding conversion was explored in `cl_st1_ph0_adilson/`.

## Phase 1: Target Corpus Compilation

The latest [inventory report](cl_st1_ph1_adilson/inventory_output/report.json) records 3,907 didactic and 1,960 spontaneous texts, matching expectations after duplicate removal. Its only flags are 17 short texts, which the researcher reviewed and considered acceptable; no duplicate, UTF-8 or unusual-character flags remain. The [move register](cl_st1_ph1_adilson/duplicate_moves.tsv) records the removed duplicates. The researcher considers all current source texts eligible. The [Phase 1 pipeline](cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md) documents source preparation. Provenance and permissions checks remain important for subsequent use.


In preparation for analysis, the [Spanish LLM tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md) has been revised using the [Brazilian Portuguese tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md) as a model. It includes Spanish-adapted stance, variable and non-standard forms, digital features and `900`–`919` aggregate categories. The [Spanish summary-variable report](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md) maps their components and overlaps. Aggregates are not mutually exclusive; a deduplicated counting policy remains to be defined.

## Phase 2: Traditional Multi-Dimensional Analysis

Selection belongs to Phase 2, using `cl_st1_ph2_adilson/select_dialogues.py` and output `cl_st1_ph2_adilson/corpus/01_dialogues/`. A seeded selection produced three subcorpora of 1,953 texts each; its manifest records selected and unselected texts. The Spanish SAS programme is a substantial adaptation of the Brazilian Portuguese reference and configures five rotated factors rather than four. The additive run matched all 54 saved feature assignments and reproduced all 3,906 base-document score records within the specified tolerance, then scored 1,953 `didactic_2` texts and exported scores for all 5,859 texts. These reproducibility checks do not validate the dimensions' interpretation. The latest full SAS run completed the five one-way ANOVAs and their exports, descriptives, Levene and Welch tests, Tukey-adjusted comparisons, and five subcorpus boxplots; its five warnings concern automatic `PROC GLM` graphics suppressed above 5,000 points. Five score-pole mosaic PNGs previously supplied for review are present in the extracted local output folder, although the log does not explicitly report writing them. The additive outputs are under `cl_st1_ph2_adilson/sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/`. Statistical interpretation and the mosaic counts have not been independently validated. See the [Phase 2 pipeline](cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) for methods, output files, prerequisites, overwrite safeguards and qualifications.