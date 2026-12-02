# Research design: Didactic versus spontaneous dialogues in Spanish

## Overview

This project in the field of Corpus Linguistics aims to investigate the differences between didactic and spontaneous dialogues in Spanish. The research involves collecting and analysing data from both types of dialogues to identify patterns and characteristics that distinguish them. The findings will contribute to our understanding of language use and communication in different contexts. The researcher Adilson is the project owner.

The project is organised in phases. The first phase, **Target Corpus Compilation**, `cl_st1_ph1_adilson`, involves exploring and validating two data sources:

- **Didactic Dialogues**: This data source (`cl_st1_ph1_adilson/corpus/00_sources/dialogos_didacticos`) consists of 4004 dialogues that are specifically designed for teaching purposes. The goal was to ensure that the dialogues are representative of the language used in educational settings.

- **Spontaneous Dialogues**: This data source (`cl_st1_ph1_adilson/corpus/00_sources/dialogos_espontaneos`) consists of 2017 dialogues that occur naturally in everyday conversations. The goal was to capture the language used in real-life situations and interactions.

Once the data sources are validated (integrity, UTF-8 encoding, non-empty content, etc.), the target corpus will be organised into three subcorpora:

- **didactic_1**: 2000 texts
- **didactic_2**: 2000 texts
- **spontaneous**: 2000 texts

As preparation for the second phase, the Spanish LLM tagging tagset (`cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es.md`) has been revised using the Brazilian Portuguese tagset (`cl_st1_ph2_adilson/gelc_llm_taggers/tagset_ptbr.md`) as a model, adapting categories to Spanish rather than translating them mechanically. It includes stance, variable and explicitly marked non-standard forms, digital features, and `900`–`919` aggregate categories. Their component mappings and overlaps are documented in `cl_st1_ph2_adilson/gelc_llm_taggers/tagset_es_summary_variables.md`.

The second phase, **Traditional Multi-Dimensional Analysis**, `cl_st1_ph2_adilson`, consists of applying the Traditional Multi-Dimensional Analysis (TMDA, Biber, 1988) approach in two stages:

1. TMDA of subcorpora **didactic_1** and **spontaneous** to identify the dimensional linguistic profile of the target corpus.
2. Additive Multi-Dimensional Analysis (Berber Sardinha et al, 2019), `docs/Berber_Sardinha_et_al_2019_Adding_Registers_to_a_Previous_Multi-Dimensional_Analysis.pdf`, of subcorpus **didactic_2** on the identified dimensions to create a comprehensive linguistic profile of the target corpus.

Phase 0, `cl_st1_ph0_adilson`, was a preliminary phase that involved testing text encoding conversion of samples from the data sources.

### Operational requirements

This project has the following general operational requirements:

1. The research design guidelines should be defined in this document (E.g. `docs/research_design.md`), built and validated as the project phases progress.
2. Each phase should be conducted through least one data processing pipeline (E.g. `cl_st<n>_ph<n>_<researcher>/cl_st<n>_ph<n>_<researcher>_pipeline.md`). A pipeline should be organised in sections that indicate the order the programmes should be executed. Each section should be developed and implemented in stages. A pipeline should be concise, focusing on explaining what each programme does and showing the applicable command syntaxes. For instance:

---

## 3. Denoise the ENADE report chapters of interest

This stage involves denoising the ENADE report chapters of interest using a language model.

### Dry run

```shell
python llm_denoise.py \
    --input-manifest corpus/enade_chapters_clean_up_revised_dataset.ndjson \
    --prompt denoising_prompts/denoising_v1.md \
    --output corpus/03_enade_selected_chapters_denoised \
    --window-size 3 \
    --model gpt-6-luna \
    --only-filename enade_2009_admin \
    --dry-run
```

### Test run, first time

```shell
python llm_denoise.py \
    --input-manifest corpus/enade_chapters_clean_up_revised_dataset.ndjson \
    --prompt denoising_prompts/denoising_v1.md \
    --output corpus/03_enade_selected_chapters_denoised \
    --window-size 3 \
    --model gpt-6-luna \
    --only-filename enade_2009_admin
```

### Production mode on an EC2 instance

```shell
bash run_python_ec2.sh \
    llm_denoise.py \
    --input-manifest corpus/enade_chapters_clean_up_revised_dataset.ndjson \
    --prompt denoising_prompts/denoising_v1.md \
    --output corpus/03_enade_selected_chapters_denoised \
    --window-size 3 \
    --model gpt-6-luna \
    --workers 10 \
    --resume \
    --max-retries 5
```

### Full run for retrying the invalid responses

```shell
python llm_denoise.py \
    --input-manifest corpus/enade_chapters_clean_up_revised_dataset.ndjson \
    --prompt denoising_prompts/denoising_v1.md \
    --output corpus/03_enade_selected_chapters_denoised \
    --window-size 3 \
    --model gpt-6-luna \
    --resume \
    --max-retries 5
```

---

3. The README.md document should provide a comprehensive overview of the project and its phases, including the research design, data processing pipelines, and any other relevant information.
4. As the stages in a certain phase progress, the research design, the corresponding data processing pipeline and README.md should be updated accordingly.
5. All programmes in the data processing pipelines should be written in Python.
6. All paths in programmes and manifests should be relative to the project (repository) root directory to make them machine-independent and suitable for cloud computing.

## Phase 1: Target Corpus Compilation

The Spanish tagset revision and its summary-variable report are complete. Source validation and compilation of the three target subcorpora remain to be carried out. The existing Phase 1 pipeline is documented in `cl_st1_ph1_adilson/cl_st1_ph1_adilson_pipeline.md`.

The initial read-only inventory of both collections confirmed the expected file counts and recorded integrity, encoding, length profiles and duplicate candidates in `cl_st1_ph1_adilson/inventory_output/`. It identified two UTF-8 decoding failures and 716 files with review flags. Automated flags identify material for review, not grounds for automatic exclusion. Review all flagged cases and a reproducible sample from each source; record eligibility decisions and reasons separately from the original files.

All 6,021 sources now have provisional working copies in `cl_st1_ph1_adilson/candidates/`, classified for eligibility or rejection using the rules documented in the Phase 1 pipeline. These placements are review aids rather than final decisions; in particular, unusual characters require inspection before concluding that encoding is incorrect.

Confirm provenance, collection and transcription practices, permissions, dialogue suitability and the treatment of speaker labels and transcription annotations with the researcher. Filename-derived identifiers are tentative until their meanings are verified. These matters cannot be established by the inventory alone. Once decisions are recorded, assess whether at least 4,000 didactic and 2,000 spontaneous texts remain eligible; only then design the seeded selection and split, considering source-group separation and balance where metadata permits.

The aggregate mappings describe category membership, not a deduplicated counting procedure: categories and occurrences may overlap, and variation is not necessarily non-standard. A counting and deduplication policy remains to be defined before interpreting aggregate frequencies.

## Phase 2: Traditional Multi-Dimensional Analysis

The planned analysis will derive dimensions from `didactic_1` and `spontaneous`, then place `didactic_2` on those dimensions through additive analysis. The existing `cl_st1_ph2_adilson/cl_st1_ph2_adilson_pipeline.md` describes an inherited Portuguese composition workflow; it must be adapted and validated for this Spanish dialogue study before use.

