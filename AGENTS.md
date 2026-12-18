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

- be concise and functional, explaining each programme and providing applicable command syntaxes in shell cells.
- state the working directory for each command; do not assume every phase uses the same directory convention.
- document prerequisites, inputs and outputs, and any live, billable, overwriting, destructive or otherwise consequential side effects.
- provide commands for applicable dry-run, test, individual, full and production runs. Describe EC2 production operation only when the project supports it.

Before running a programme, consult the relevant project and phase documentation, especially its pipeline, for the current command, working directory, prerequisites and safeguards. Check these against the programme's actual behaviour; do not infer safety from a command name or from examples in another project.

If the pipeline is missing, incomplete, a draft or a template, consult available documentation and inspect the programme, dependencies and relevant tests to establish the command, working directory, prerequisites and side effects. Treat draft or template commands as unverified. If these details or the necessary permissions cannot be established, ask the researcher before the affected run; continue other safe, relevant work where possible. The authorisation requirements below still apply.

## Safe Local Agent Runs

- Local execution is not necessarily offline. A programme may send corpus text or other data to an external service, and an agent may process project context through its configured model provider. Do not send corpus data, prompts, credentials or other sensitive material to an agent or external service without the researcher's explicit authorisation and confirmation that the relevant permissions allow it.
- Obtain explicit authorisation before making external or billable API calls, uploading or sharing data, starting a production or full-corpus run, overwriting research data or outputs, or performing destructive actions. This applies to test and dry-run modes too if they have side effects; first verify what the selected mode actually does.
- Do not display, copy into prompts or command history, log, commit or otherwise expose credentials. Prefer the approved secret manager or securely supplied process environment. If a programme supports a phase `env/.env` file, it may be used if access-controlled and excluded from version control; never print its contents. Do not assume a local `.env` file exists or is safe to share.
- Establish the repository and phase working directories from available project documentation and programme behaviour before executing commands. Inspect relevant dependency files and use available environment and setup instructions; do not install or upgrade dependencies unnecessarily.
- Prefer narrow, non-destructive checks and targeted tests. Use only tests and commands that are relevant to the requested work, and do not run a pipeline merely to validate an unrelated code or documentation change. Check whether outputs already exist and whether a command modifies source data before running it.
- Report the checks actually run, their results, and any unverified assumptions, remaining risks or required researcher decisions. Do not claim that a pipeline, model, data permission or research result is validated unless it has been checked.

For jobs explicitly run on EC2, inspect the phase-specific launcher and configuration before use: a launcher may stop the instance on completion or failure. Follow applicable documented safeguards and verify the resulting instance state; if the pipeline is missing or incomplete, use the fallback above and ask the researcher when safeguards cannot be established. Do not assume a local workstation is EC2 or run an EC2 launcher for an ordinary local task.

### README.md

Provides an overview of the project, its purpose, and any other relevant information. It also should be updated throughout the project.

## Programme Requirements

Python should be the primary language for programmes. In some cases, developing programmes in other languages such as R, SAS, and Bash shell could be necessary.

They should be preferably located in their respective phase directory root. Test programmes should be placed in a `tests/` subdirectory.

They should be portable, as programmes are often executed in AWS EC2 (or other cloud computing provider) instances. Paths should be project-related in all outputs, as manifests, logs, reports, etc..

Manifests meant for data inspection should be provided in NDJSON, TSV, and XLSX formats.

Especially batch programmes that query external systems via APIs such as Large Language Models (LLMs) and social media platforms should:

- Obtain required environment variables from the respective phase directory's `env/.env` file or from a securely supplied process environment; do not expose credentials.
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
- In the respective pipeline, provide command syntaxes for applicable dry-run, test, individual, full and production runs, including EC2 production only when supported. State each command's working directory, prerequisites and consequential side effects.

## Pipeline Stages Progression

At each stage, consult the research design and available project documentation to understand the wider objectives. Work with the researcher to design and develop programmes and the corresponding pipeline incrementally; a missing programme or pipeline does not prevent this work. Document assumptions and unverified commands, and update the research design, pipeline and README.md as the stage progresses. Before running any programme, follow the applicable documentation, behaviour checks and authorisation safeguards above.
