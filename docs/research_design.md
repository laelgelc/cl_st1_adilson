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

Selection uses `cl_st1_ph2_adilson/select_dialogues.py`, with output in `cl_st1_ph2_adilson/corpus/01_dialogues/`. Using seed `20261216`, selection assigned 1,953 didactic texts to each didactic subcorpus without overlap and 1,953 spontaneous texts to the spontaneous subcorpus. One didactic and seven spontaneous texts were not selected. The manifest in `cl_st1_ph2_adilson/corpus/01_dialogues/` records all assignments and checksums; source texts remain unchanged. Selection was not stratified by related source groups or other metadata. Provenance, collection and transcription practices, permissions and the treatment of speaker labels remain considerations for subsequent use; filename-derived identifiers are tentative until verified.

The planned analysis derives dimensions from `didactic_1` and `spontaneous`, then places `didactic_2` on those dimensions through additive analysis. The Phase 2 SAS script, `cl_st1_ph2_adilson/sas/cl_st1_ph2_adilson.sas`, validates and imports the three matrices, then mirrors the Ednalvo reference's analysis sections and core logic for Spanish. It excludes `wcount` and summary variables from factor extraction, removes zero-variance feature columns and low-communality features, and performs unrotated principal-factor analysis, two Promax runs and signed sums of standardised features. It plots up to the first 20 unrotated eigenvalues, provides Spanish labels for every feature code, and displays pole-sorted loading tables; only unique primary loadings contribute to scores. The nine-factor default remains provisional and configurable, not an empirically validated Spanish solution. It flags IQR outliers by factor and identifies documents by subcorpus plus filename without removing flagged rows, and plots factor scores by the two base subcorpora. The reference removes constant columns, not all-zero document rows: the script filters base rows only for non-positive `wcount`, and a positive-denominator all-feature-zero row is retained. The singular matrix reported in the earlier SAS log remains unexplained; the known zero-annotation document is in `didactic_2`, outside the estimated base corpus, and nonconstant but linearly dependent features could still cause singularity. `didactic_2` remains unchanged for later additive analysis. A SAS OnDemand import reported 1,953 rows per subcorpus, 3,906 in `base_corpus` and 5,859 in `all_subcorpora`; these counts verify the reported ingestion, not every imported value. Offline tests cover import and synthetic TMDA contracts, but SAS factor procedures, plots, outlier diagnostics and scores have not yet been validated in SAS OnDemand. Additive analysis, ANOVA and mosaics remain outstanding.

