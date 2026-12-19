# Corpus Linguistics - Study 1 - Adilson

This corpus linguistics project compares didactic and spontaneous dialogues in Spanish. The [research design](docs/research_design.md) describes the objectives, phases and operational requirements.

## Phase 0: Preliminary work

Sample text encoding conversion was explored in `cl_st1_ph0_adilson/`.

## Phase 1: Target Corpus Compilation

The latest [inventory report](cl_st1_ph1_adilson/inventory_output/report.json) records 3,907 didactic and 1,960 spontaneous texts, matching expectations after duplicate removal. Its only flags are 17 short texts, which the researcher reviewed and considered acceptable; no duplicate, UTF-8 or unusual-character flags remain. The [move register](cl_st1_ph1_adilson/duplicate_moves.tsv) records the removed duplicates. The researcher considers all current source texts eligible. The [Phase 1 pipeline](cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md) documents source preparation. Provenance and permissions checks remain important for subsequent use.


In preparation for analysis, the [Spanish LLM tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md) has been revised using the [Brazilian Portuguese tagset](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md) as a model. It includes Spanish-adapted stance, variable and non-standard forms, digital features and `900`–`919` aggregate categories. The [Spanish summary-variable report](cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md) maps their components and overlaps. Aggregates are not mutually exclusive; a deduplicated counting policy remains to be defined.

## Phase 2: Traditional Multi-Dimensional Analysis

Selection belongs to Phase 2, using `cl_st1_ph2_adilson/select_dialogues.py` and output `cl_st1_ph2_adilson/corpus/01_dialogues/`. A seeded selection produced three subcorpora of 1,953 texts each; its manifest records selected and unselected texts. The SAS script in [the Phase 2 analysis directory](cl_st1_ph2_adilson/sas/cl_st1_ph2_adilson.sas) validates and imports the Spanish matrices and mirrors the Ednalvo TMDA workflow on `didactic_1` and `spontaneous`; `didactic_2` remains separate for additive analysis. It performs unrotated principal-factor diagnostics, communality filtering, two Promax runs and signed z-score-sum scoring, with nine factors as a configurable provisional default. It plots up to the first 20 eigenvalues, provides Spanish feature labels and pole-sorted loading tables, flags IQR outliers by group and filename without removing them, and plots factor scores by subcorpus. It removes zero-variance feature columns, not all-zero document rows; only base rows with non-positive `wcount` are excluded. The earlier singular-matrix error remains unexplained: the known zero-annotation document is in `didactic_2`, which is not used in base estimation, and nonconstant but linearly dependent features may still cause singularity. Exports remain disabled unless explicitly enabled. A prior SAS OnDemand import reported 1,953 rows per subcorpus, 3,906 in `base_corpus` and 5,859 in `all_subcorpora`; the counts confirm ingestion, not the correctness of every imported value. Offline tests cover the import and synthetic TMDA contracts, but SAS execution of the factors, plots and scores remains to be validated in SAS OnDemand. Additive analysis, ANOVA and mosaics remain outstanding; see the [Phase 2 pipeline](cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md) for safeguards and a synthetic SAS fixture procedure.
