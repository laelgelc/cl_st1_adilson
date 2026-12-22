# Research design: Didactic versus spontaneous dialogues in Spanish

## Overview

This project in the field of Corpus Linguistics aims to investigate the differences between didactic and spontaneous dialogues in Spanish. The research involves collecting and analysing data from both types of dialogues to identify patterns and characteristics that distinguish them. The findings will contribute to our understanding of language use and communication in different contexts. The researcher Adilson is the project owner.

The project is organised in phases. The first phase, **Target Corpus Compilation**, `cl_st1_ph1_adilson`, involves exploring and validating two data sources:

- **Didactic Dialogues**: This data source (`cl_st1_ph1_adilson/corpus/00_sources/dialogos_didacticos`) is expected to contain 3907 dialogues that are specifically designed for teaching purposes. The goal was to ensure that the dialogues are representative of the language used in educational settings.

- **Spontaneous Dialogues**: This data source (`cl_st1_ph1_adilson/corpus/00_sources/dialogos_espontaneos`) is expected to contain 1960 dialogues that occur naturally in everyday conversations. The goal was to capture the language used in real-life situations and interactions.

The target corpus is organised into three subcorpora:

- **didactic_1**: 1953 texts
- **didactic_2**: 1953 texts
- **spontaneous**: 1953 texts

As preparation for the second phase, the Spanish LLM tagging tagset (`cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md`) has been revised using the Brazilian Portuguese tagset (`cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md`) as a model, adapting categories to Spanish rather than translating them mechanically. It includes stance, variable and explicitly marked non-standard forms, digital features, and `900`–`919` aggregate categories. Their component mappings and overlaps are documented in `cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md`.

The second phase, **Traditional Multi-Dimensional Analysis**, `cl_st1_ph2_adilson`, applies Traditional Multi-Dimensional Analysis (TMDA, Biber, 1988) and compares the three subcorpora in five stages:

1. TMDA of subcorpora **didactic_1** and **spontaneous** to identify the dimensional linguistic profile of the target corpus.
2. Additive Multi-Dimensional Analysis (Berber Sardinha et al., 2019), `docs/Berber_Sardinha_et_al_2019_Adding_Registers_to_a_Previous_Multi-Dimensional_Analysis.pdf`, projects **didactic_2** onto the identified dimensions without refitting them.
3. One-way group comparisons analyse each of the five document factor scores by subcorpus, with descriptives, ordinary ANOVA, Levene and Welch tests, and Tukey-adjusted pairwise comparisons.
4. Group boxplots and mosaics show score distributions and the proportions of documents below, exactly at, or above the base-referenced zero point.
5. A Markdown example extractor ranks the subcorpora by mean score for each factor pole and selects non-zero-scoring dialogues for qualitative inspection. It includes the corresponding original untagged text matched by subcorpus and filename alongside the tagged dialogue. The saved local outputs contain 400 examples (40 per factor pole); their subcorpus metadata was checked against the files included in the Section 8 prompts. This structural check does not validate the selection method or factor interpretation.

The Phase 2 pipeline's Section 7 helper formats the ordinary Type III one-way ANOVA results by factor (F, p and R²) from the SAS exports. It checks all five factor export pairs and refuses to overwrite a report. A local Markdown report file is present, but its contents and provenance from the intended SAS exports have not been independently reviewed; local helper tests use synthetic CSVs.

Section 8, Step 1 adapts `interpretation_prompts.py` to render one TMDA interpretation prompt per factor pole from the SAS loadings and means, the Spanish tagset, the Section 6 examples containing original and tagged excerpts, and an external prompt template. The saved output folder contains ten prompts, each with 40 paired-example blocks; their group counts match the corresponding Section 6 example files, and the `f3_neg` prompt discloses that the pole has no loadings. These structural checks do not establish same-run input provenance, selection validity or linguistic interpretation. Step 2 adapts `generate_interpretation_gpt.py` to submit reviewed prompts through the OpenAI Responses API, with `gpt-6.2-sol` as a configurable default. It requires an explicit command-line authorisation flag, defaults to an offline dry-run option, validates completion/refusal status, and writes sensitive results plus NDJSON, TSV and XLSX manifests locally. No external submission has been made; model availability, data permissions, provider retention and linguistic validity remain unverified. See the [Phase 2 pipeline](../cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) for commands and safeguards.

Phase 0, `cl_st1_ph0_adilson`, was a preliminary phase that involved testing text encoding conversion of samples from the data sources.

## Phase 1: Target Corpus Compilation

The Spanish tagset revision and its summary-variable report are complete. Source preparation is documented in `cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md`; subcorpus selection belongs to Phase 2.

The latest inventory in `cl_st1_ph1_adilson/inventory_output/` records 3,907 didactic and 1,960 spontaneous files, matching expectations after duplicate removal; the moves are recorded in `cl_st1_ph1_adilson/duplicate_moves.tsv`. Its only flags are 17 short texts, which the researcher reviewed and considered acceptable. No duplicate, UTF-8 or unusual-character flags remain. The researcher considers all current source texts eligible.

The aggregate mappings describe category membership, not a deduplicated counting procedure: categories and occurrences may overlap, and variation is not necessarily non-standard. A counting and deduplication policy remains to be defined before interpreting aggregate frequencies.

## Phase 2: Traditional Multi-Dimensional Analysis

Selection uses `cl_st1_ph2_adilson/select_dialogues.py`, with output in `cl_st1_ph2_adilson/corpus/01_dialogues/`. Using seed `20261216`, selection assigned 1,953 didactic texts to each didactic subcorpus without overlap and 1,953 spontaneous texts to the spontaneous subcorpus. One didactic and seven spontaneous texts were not selected. The manifest in `cl_st1_ph2_adilson/corpus/01_dialogues/` records all assignments and checksums; source texts remain unchanged. Selection was not stratified by related source groups or other metadata.

The researcher reports that the Spanish SAS programme ran successfully. A comparison with the Brazilian Portuguese reference found it to be a substantial adaptation: the principal-factoring, communality and loading thresholds, promax rotation and signed-feature scoring are retained, while the Spanish script uses the Spanish feature schema and fits `didactic_1` with `spontaneous` before adding `didactic_2`. The Spanish programme requests five rotated factors, compared with four in the reference; this setting requires justification for the Spanish data. The latest additive-run log and validation export record 54 matching feature assignments and zero mismatches in both 3,906-document base-score checks; the run also scored 1,953 `didactic_2` texts and exported 5,859 combined scores and three subcorpus means. These checks reproduce the saved base solution but do not validate the dimensions or their interpretation.

The active SAS programme is in `cl_st1_ph2_adilson/sas/cl_st1_ph2_adilson/`; the latest full SAS log is `cl_st1_ph2_adilson/sas/cl_st1_ph2_adilson_additive_step3/Log_cl_st1_ph2_adilson.sas.html`, and the preserved base results remain under `cl_st1_ph2_adilson/sas_base_corpus/`. The two reference CSVs verify regenerated assignments and scores, while the base feature means and standard deviations are recalculated for projection. The additive results and group-analysis outputs are extracted to `cl_st1_ph2_adilson/sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/`. The latest run completed all five group ANOVAs and exports, five group boxplots, and the pole-mosaic count export. Its five warnings report that automatic `PROC GLM` graphics were suppressed above 5,000 points; separate group boxplots are present. The five mosaic PNGs previously supplied for review are also present in the extracted local folder; the log does not explicitly record their writes. The latest SAS run also regenerated the outlier lists from pooled 1 × IQR fences over all 5,859 scores, retaining `subcorpus` labels. The extracted lists contain 1,902 distinct texts (632 `didactic_1`, 663 `didactic_2` and 607 `spontaneous`); an independent check reproduced factor-list membership and matched all source scores and labels. The outlier-removal bypass remains active, so no texts are excluded and model scores, ANOVA inputs and group visualisations are unchanged. The SAS log's reported outlier-export observation counts are one higher than the extracted CSV row counts; the discrepancy is unexplained, and the reported totals refer to inspected CSV contents. These records and files do not validate the statistical interpretation or underlying mosaic counts. The ANOVA tests assume independent texts; Tukey adjustment is within each factor, with no adjustment across the five factor tests. Zero is the base-referenced score point, not an absolute linguistic threshold. See the [Phase 2 pipeline](../cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) for methods, prerequisites, outputs and overwrite safeguards.
