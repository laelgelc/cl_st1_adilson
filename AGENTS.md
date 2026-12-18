# Research Project General Guidelines

This document specifies guidelines for, but not limited to, coding agents.

## Research Area

This project, in the field of Corpus Linguistics, is situated among the Multidimensional Analysis (MDA) studies, both in its Traditional (TMDA) approach (Biber, 1988) and its Lexical (LMDA) extension (Berber Sardinha & Fitzsimmons-Doolan, 2025).

> Berber Sardinha, T., & Fitzsimmons-Doolan, S. (2025). Lexical Multidimensional Analysis: Identifying Discourses and Ideologies. Cambridge University Press. https://www.cambridge.org/core/elements/lexical-multidimensional-analysis/B2321B62435360F4F7C4AF3F1CCF4E59
>
> Biber, D. (1988). Variation across speech and writing (1st edn). Cambridge University Press. https://doi.org/10.1017/CBO9780511621024

## Language & Documentation Standards

All documentation, docstrings, READMEs, inline comments, and user-agent interaction should be written in **British English** (e.g., *programme*, *analyse*, *organise*, *colour*) unless explicitly instructed otherwise.

## Repository & Phase Architecture

The project repository name follows the pattern `cl_st<n>_<owner>`, where:

- `cl` stands for Corpus Linguistics.
- `st<n>` indicates the study, numbered in ascending order.
- <owner> corresponds to the name of the researcher who owns the project, unambiguously defined in the namespace. In cases where an owner is not defined, an impersonal identifier may be used.

Operationally, the project is organised in a multi-phase structure containing self-contained programmes and scripts as shown below. Each phase directory follows the same repository naming convention with `ph<n>` appended to the study identifier.

```text
cl_st1_<owner>/
├── AGENTS.md
├── CLAUDE.md
├── LICENSE
├── README.md
├── ...
├── .gitignore
├── docs/
│  ├── research_design.md
│  └── ...
├── cl_st1_ph1_<owner>/
│   ├── __pycache__/
│   ├── cl_st1_ph1_<owner>_pipeline.md
│   ├── corpus/
│   ├── env/
│   ├── tests/
│   ├── .../
│   ├── programme_1.py
│   ├── programme_2.py
│   ├── ...
│   ├── programme_<n>.py
│   ├── run_python_ec2.conf
│   └── run_python_ec2.sh
├── cl_st1_ph2_<owner>/
│   ├── __pycache__/
│   ├── cl_st1_ph2_<owner>_pipeline.md
│   ├── corpus/
│   ├── env/
│   ├── tests/
│   ├── .../
│   ├── programme_1.py
│   ├── programme_2.py
│   ├── ...
│   ├── programme_<n>.py
│   ├── run_python_ec2.conf
│   └── run_python_ec2.sh
├── .../
└── cl_st1_ph<n>_<owner>/
    ├── __pycache__/
    ├── cl_st1_ph<n>_<owner>_pipeline.md
    ├── corpus/
    ├── env/
    ├── tests/
    ├── .../
    ├── programme_1.py
    ├── programme_2.py
    ├── ...
    ├── programme_<n>.py
    ├── run_python_ec2.conf
    └── run_python_ec2.sh
```

The pipelines (`cl_st1_ph<n>_<owner>_pipeline.md`) and its related programmes should be located in their respective phase subdirectory root.

Programmes in one phase may fetch data from other phases and specific global-level programmes may reside in the project's (repository's) root.

## Main Project Documents

### `research_design.md`

Defines the research design, methodology and project phases. It is created as one of the first tasks at the beginning of the project and continues to be revised and updated throughout it.

### `cl_st1_ph<n>_<owner>_pipeline.md`

Each phase should be conducted through at least one data processing pipeline. A pipeline should be organised in sections that indicate the order and conditions in which the programmes should be executed. Each section should be planned and implemented in stages. Like the research design, it should be continually updated.

A pipeline should:

- be concise and functional, focusing on explaining what each programme does and specifying the applicable command syntaxes enclosed in shell cells.
- express the commands as running from the phase directory root, where the pipeline and the programmes are supposed to be located.

The example shown below should be considered a model.

---

# Corpus Linguistics - Study 1 - Phase 2 - Adilson

Run the commands from the project phase directory, e.g.:

```text
cl_st1_ph2_adilson/
```

## 1. Subcorpus selection

```shell
python select_dialogues.py
```

## 2. Tag the target corpus with the GELC LLM Tagger

### Test run

```shell
python tag_dialogues.py \
  --input-dir corpus/01_dialogues \
  --output-dir corpus/03_dialogues_tagged_gpt_test \
  --model gpt-6.2-sol \
  --prompt gelc_llm_taggers/llm_tagging_prompt_es.md \
  --tagset gelc_llm_taggers/tagset_es.md \
  --test-mode
```

Optional Gemini test, with separate results:

```shell
python tag_dialogues.py \
  --input-dir corpus/01_dialogues \
  --output-dir corpus/03_dialogues_tagged_gemini_teste \
  --model gemini-4-neon \
  --prompt gelc_llm_taggers/llm_tagging_prompt_es.md \
  --tagset gelc_llm_taggers/tagset_es.md \
  --test-mode \
  --test-limit 10
```

### Full run

After the pilot is accepted, run locally with a fresh production directory:

```shell
python tag_dialogues.py \
  --input-dir corpus/01_dialogues \
  --output-dir corpus/03_dialogues_tagged_gpt \
  --model gpt-6.2-sol \
  --prompt gelc_llm_taggers/llm_tagging_prompt_es.md \
  --tagset gelc_llm_taggers/tagset_es.md
```

### Production mode on an EC2 instance

Start a `tmux` session

```shell
cd env
tmuxinator start .
```

```shell
bash run_python_ec2.sh -- \
  python -u tag_dialogues.py \
  --input-dir corpus/01_dialogues \
  --output-dir corpus/03_dialogues_tagged_gpt \
  --model gpt-6.2-sol \
  --prompt gelc_llm_taggers/llm_tagging_prompt_es.md \
  --tagset gelc_llm_taggers/tagset_es.md \
  --workers 10 > tagging_ec2.log 2>&1
```

## 3. Compute the Normed Document Feature Matrix

From the phase directory, compute one matrix for each tagged subcorpus:

```shell
python compute_dfm_normalised.py \
  --input-dir corpus/03_dialogues_tagged_gpt/didactic_1 \
  --output-dir sas/didactic_1_counts.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

```shell
python compute_dfm_normalised.py \
  --input-dir corpus/03_dialogues_tagged_gpt/didactic_2 \
  --output-dir sas/didactic_2_counts.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

```shell
python compute_dfm_normalised.py \
  --input-dir corpus/03_dialogues_tagged_gpt/spontaneous \
  --output-dir sas/spontaneous.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

---

Note: `run_python_ec2.sh` (and its corresponding configuration file) is a Bash script designed to automatically stop the EC2 instance upon the batch programme completion or failure. It is usually run in a `tmux` session to protect the production run from terminal disconnection. If it is not present, the user should be notified.

### README.md

Provides an overview of the project, its purpose, and any other relevant information. It also should be updated throughout the project.

## Programme Requirements

Python should be the primary language for programmes. In some cases, developing programmes in other languages such as R, SAS, and Bash shell could be necessary.

They should be preferably located in their respective phase directory root. Test programmes should be placed in a `tests/` subdirectory.

They should be portable, as programmes are often executed in AWS EC2 (or other cloud computing provider) instances. Paths should be project-related in all outputs, as manifests, logs, reports, etc..

Manifests meant for data inspection should be provided in NDJSON, TSV, and XLSX formats.

Especially batch programmes that query external systems via APIs such as Large Language Models (LLMs) and social media platforms should:

- Load the required environment variables from the respective phase directory's `env/.env` file.
- Support multiple models from varied LLM providers (OpenAI, Gemini, Claude, Grok, etc.) to be agreed during programme design.
- Consider that some LLM models (as the latest from OpenAI) no longer accept the `temperature` parameter.
- Support configurable automatic retries of invalid responses or other unsuccessful cases.
- Support workers.
- Support a dry-run mode.
- Support a test mode with a configurable test limit.
- In reruns, prevent successful cases from being overwritten by default. Offer an overwrite optional mode.
- Support individual run or rerun.
- Provide a log file.
- Provide a current run manifest automatically backed up with a timestamped one.
- Provide manifests for unsuccessful or invalid cases.
- In the respective pipeline, command syntaxes should be provided for the applicable runs, including dry-run, test, individual run, full run, and production run on an EC2 instance (see the previous pipeline example).

## Pipeline Stages Progression

As the stages in a certain phase progress, the research design, the corresponding data processing pipeline and README.md should be updated accordingly.
