# Research design: didactic versus spontaneous dialogues in Spanish

This project in the field of Corpus Linguistics aims to investigate the differences between didactic and spontaneous dialogues in Spanish. The research involves collecting and analysing data from both types of dialogues to identify patterns and characteristics that distinguish them. The findings will contribute to our understanding of language use and communication in different contexts. The researcher Adilson is the project owner.

The project is organised in phases. The first phase, **Target Corpus Compilation**, `cl_st1_ph1_adilson`, involves exploring and validating two data sources:

- **Didactic Dialogues**: This data source (`cl_st1_ph1_adilson/corpus/00_sources/dialogos_didacticos`) consists of 4004 dialogues that are specifically designed for teaching purposes. The goal was to ensure that the dialogues are representative of the language used in educational settings.

- **Spontaneous Dialogues**: This data source (`cl_st1_ph1_adilson/corpus/00_sources/dialogos_espontaneos`) consists of 2017 dialogues that occur naturally in everyday conversations. The goal was to capture the language used in real-life situations and interactions.

Once the data sources are validated (integrity, UTF-8 encoding, non-empty content, etc.), the target corpus will be organised into three subcorpora:

- **didactic_1**: 2000 texts
- **didactic_2**: 2000 texts
- **spontaneous**: 2000 texts

The second phase, **Traditional Multi-Dimensional Analysis**, `cl_st1_ph2_adilson`, consists of applying the Traditional Multi-Dimensional Analysis (TMDA, Biber, 1988) approach in two stages:

1. TMDA of subcorpora **didactic_1** and **spontaneous** to identify the dimensional linguistic profile of the target corpus.
2. Additive Multi-Dimensional Analysis (Berber Sardinha et al, 2019), `docs/Berber_Sardinha_et_al_2019_Adding_Registers_to_a_Previous_Multi-Dimensional_Analysis.pdf`, of subcorpus **didactic_2** on the identified dimensions to create a comprehensive linguistic profile of the target corpus.

Phase 0, `cl_st1_ph0_adilson`, was a preliminary phase that involved testing text encoding conversion of samples from the data sources.

In this project, all the programmes in the pipelines are written in Python and designed to use paths relative to the project (repository) root directory to make them machine-independent.

## Phase 1: Target Corpus Compilation


## Phase 2: Traditional Multi-Dimensional Analysis

