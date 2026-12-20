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

The second phase, **Traditional Multi-Dimensional Analysis**, `cl_st1_ph2_adilson`, consists of applying the Traditional Multi-Dimensional Analysis (TMDA, Biber, 1988) approach in two stages:

1. TMDA of subcorpora **didactic_1** and **spontaneous** to identify the dimensional linguistic profile of the target corpus.
2. Additive Multi-Dimensional Analysis (Berber Sardinha et al, 2019), `docs/Berber_Sardinha_et_al_2019_Adding_Registers_to_a_Previous_Multi-Dimensional_Analysis.pdf`, of subcorpus **didactic_2** on the identified dimensions to create a comprehensive linguistic profile of the target corpus.

Phase 0, `cl_st1_ph0_adilson`, was a preliminary phase that involved testing text encoding conversion of samples from the data sources.

## Phase 1: Target Corpus Compilation

The Spanish tagset revision and its summary-variable report are complete. Source preparation is documented in `cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md`; subcorpus selection belongs to Phase 2.

The latest inventory in `cl_st1_ph1_adilson/inventory_output/` records 3,907 didactic and 1,960 spontaneous files, matching expectations after duplicate removal; the moves are recorded in `cl_st1_ph1_adilson/duplicate_moves.tsv`. Its only flags are 17 short texts, which the researcher reviewed and considered acceptable. No duplicate, UTF-8 or unusual-character flags remain. The researcher considers all current source texts eligible.

The aggregate mappings describe category membership, not a deduplicated counting procedure: categories and occurrences may overlap, and variation is not necessarily non-standard. A counting and deduplication policy remains to be defined before interpreting aggregate frequencies.

## Phase 2: Traditional Multi-Dimensional Analysis

Selection uses `cl_st1_ph2_adilson/select_dialogues.py`, with output in `cl_st1_ph2_adilson/corpus/01_dialogues/`. Using seed `20261216`, selection assigned 1,953 didactic texts to each didactic subcorpus without overlap and 1,953 spontaneous texts to the spontaneous subcorpus. One didactic and seven spontaneous texts were not selected. The manifest in `cl_st1_ph2_adilson/corpus/01_dialogues/` records all assignments and checksums; source texts remain unchanged. Selection was not stratified by related source groups or other metadata.

The researcher reports that the Spanish SAS programme ran successfully. A comparison with the Brazilian Portuguese reference found it to be a substantial adaptation: the principal-factoring, communality and loading thresholds, promax rotation and signed-feature scoring are retained, while the Spanish script uses the Spanish feature schema and fits `didactic_1` with `spontaneous` before the planned additive analysis of `didactic_2`. The Spanish programme requests five rotated factors, compared with four in the reference; this setting requires justification for the Spanish data. This milestone does not validate the final dimensions or their interpretation.

The SAS code for the additive projection of `didactic_2` has been implemented but not run in SAS OnDemand. It applies the base corpus's feature means, sample standard deviations and signed primary-feature coefficients only if the regenerated feature assignments and document scores reproduce the saved base reference exports. This guard checks reproducibility, not the linguistic validity of the dimensions. Group ANOVA and subcorpus-specific boxplots and mosaics remain outstanding; see the [Phase 2 pipeline](../cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) for prerequisites, paths, outputs and safeguards.
