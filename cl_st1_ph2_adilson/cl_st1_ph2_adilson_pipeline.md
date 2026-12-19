# Corpus Linguistics - Study 1 - Phase 2 - Adilson

Run the commands from the project phase directory, e.g.:

```text
cl_st1_ph2_adilson/
```

## 1. Subcorpus selection

Selection belongs to Phase 2.

```shell
python select_dialogues.py
```

The selector samples sorted source paths from `cl_st1_ph1_adilson/corpus/00_sources/` with seed `20261216`, copying 1,953 texts each to `didactic_1`, `didactic_2` and `spontaneous` in `cl_st1_ph2_adilson/corpus/01_dialogues/`; the didactic selections do not overlap. One didactic and seven spontaneous texts were unselected, and sources remain unchanged. `cl_st1_ph2_adilson/corpus/01_dialogues/manifest.json` records each source, SHA-256 checksum and repository-relative destination or null if unselected. The selector refuses to overwrite an existing output directory. Selection was not stratified by related source groups or other metadata; provenance and permissions remain considerations for subsequent use.

## 2. Tag the target corpus with the GELC LLM Tagger

Run from the phase directory. Install the SDK for the provider: `python -m pip install openai` for GPT or `python -m pip install google-genai` for Gemini. Set `OPENAI_API_KEY` or `GEMINI_API_KEY` securely in the environment (or in the untracked `env/.env` file); never put credentials in commands, logs or the repository. Confirm permissions to send the texts to the selected provider first. The default model is `gpt-6.2-sol`, for which temperature is not sent. Gemini remains available using `--model gemini-4-neon`; verify its availability and settings before use.

Each run writes tagged outputs, an append-only log and latest and timestamped JSON run manifests in its output directory. Successful nonempty outputs are skipped on subsequent runs; this does not check whether inputs, model, prompt or tagset changed. Use a fresh directory for a different configuration or `--reprocess` to overwrite deliberately. Do not run simultaneous jobs against the same output directory. These files and logs may contain sensitive information and must be access-controlled.

### Test run

This is a live, billable API run over the first five naturally sorted files, not a representative quality evaluation. Inspect its outputs and assess a documented, manually checked sample before proceeding to the full corpus.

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

From the phase directory on EC2, install dependencies in the active Python environment, provision the corpus and credentials securely, and use durable EBS storage for outputs, manifests and logs. Confirm no other important work is running on the instance. Configure an SNS topic and subscription, the instance role's narrowly scoped SNS publish and EC2 stop permissions, AWS CLI, curl and IMDSv2 access. Use an instance role rather than credentials in the command. Test the launcher with `--dry-run` first; it does not execute the command or contact AWS. Adjust workers to provider limits; concurrent requests may incur substantial costs.

The launcher automatically reads `run_python_ec2.conf` beside the script when present. Edit its commented examples to set `conda_env` and `conda_sh` together, `sns_topic_arn`, optional `sns_region`, `stop_on_failure` (`true` or `false`), or `validate`. Each non-comment line is a literal `key=value`; no quotes, shell expansion or inline comments are interpreted. Relative `conda_sh` and `validate` paths are relative to the configuration file; command-line paths remain relative to the working directory. Do not put credentials in the file. The default configuration leaves all settings unset, uses the active environment and stops on failure. Use `--config PATH` for another file, or `--no-config` to disable loading; an absent default is allowed but an explicitly requested missing file or invalid configuration fails before running or stopping. Command-line options override file settings; `--stop-on-failure` overrides `stop_on_failure=false`.

Start the existing Tmuxinator configuration from its directory:

```shell
cd env
tmuxinator start -p .tmuxinator.yml
```

Before starting, review `env/.tmuxinator.yml`: it switches to `main` and pulls, activates `my_env`, and creates and pushes the fixed branch `feature/ec2_job_1`. Set the environment and a unique branch name for the run, ensure the working tree is safe to switch, and verify the pull and branch creation succeeded. The configuration's `root: ../` is intended to place the session in the phase directory; verify with `pwd` and `git branch --show-current` in the workspace pane. Configure `sns_topic_arn` in `run_python_ec2.conf`, ensure the provider API key is available in the pane, and check that the corpus and dependencies are present on EC2.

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

Detach with `Ctrl-b`, then `d`; reconnect with `tmux attach -t gelc`. In another pane, monitor with `tail -f tagging_ec2.log`. The session survives an SSH disconnect, but not an instance stop or reboot. The log redirection truncates the launcher log on each launch; archive it or choose a new log name before resuming.

The reusable launcher accepts any command after `--`; `bash run_python_ec2.sh --help` describes optional Conda activation and other settings. It attempts SNS notification before requesting a stop on success **or failure**; notification failure does not prevent stopping. Add `--no-stop-on-failure` before `--` to leave the instance running after a failure (charges continue). Without an SNS topic configured in the file or on the command line no notification is sent. Invalid launcher arguments and dry runs do not stop the instance. Notification or stop requests can fail; inspect logs and verify the actual EC2 state independently. Abrupt machine failure or `SIGKILL` cannot be trapped. Stopping loses instance-store data; EBS persists and continues to incur charges.

The tagging wrapper creates a unique manifest for the current run and requires all discovered files to be accounted for without failures; it does not verify the expected corpus size or tagging quality. Without the wrapper, the launcher relies on the tagging program's exit status; inspect its run manifest yourself. In either case, existing nonempty outputs are skipped without checking their configuration. Resume only with the same input, model, prompt and tagset. Monitor `tagging_ec2.log` and the run manifest, and inspect failures before resuming. Completion does not establish text preservation or linguistic correctness. `--request-delay-seconds` applies only with one worker.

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
  --output-dir sas/spontaneous_counts.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

`--output-dir` specifies a TSV **file**, which is overwritten if it exists. Add `--raw-count` and choose a different output filename for raw counts. Each matrix has one row per input file, with `filename`, `subcorpus`, `wcount`, and one feature column per tagset code; the subcorpus value is the input directory name. Frequencies are tag occurrences per 1,000 numeric annotation groups; `wcount` is the number of such groups, not a whitespace word count. Repeated tags count repeatedly, and summary codes are counted only when explicitly annotated. Empty braces and `{FO:...}` notes are ignored. Unknown numeric codes are reported and omitted from feature columns, but their groups still count in `wcount`; zero denominators produce zeros with a warning. Comments are not parsed separately: ordinary prose does not count as a feature, but numeric brace groups in commentary would count. Other nonnumeric or malformed groups are ignored.

Each run also writes `<output TSV>.warnings.tsv` beside the matrix, replacing any previous manifest, even when there are no warnings. Its columns are `warning`, `filepath`, `tag`, and `count`: `unknown_tag` rows give the occurrence count for a tag in a file, while `zero_annotation_groups` rows identify files without numerical annotation groups and leave `tag` and `count` empty. Filepaths follow the supplied input directory path. Terminal warnings remain available.

The tagged corpus has three subcorpora with 1,953 files each. The warning manifests record eight `unknown_tag` rows (four in `didactic_1`, one in `didactic_2` and three in `spontaneous`) and one `zero_annotation_groups` row in `didactic_2`. The researcher considers these annotation errors attributable to the LLM annotator; this assessment has not independently validated or corrected them. The zero-annotation text produces an all-zero matrix row. The SAS TMDA stage reports non-positive `wcount` rows across all groups and excludes them from the `didactic_1` + `spontaneous` model input; it leaves `didactic_2` intact. Successful counting does not establish linguistic accuracy or text preservation; validate compatibility with downstream analyses before relying on the matrices.

## 4. Run SAS

### Stage 1: ingest and check the three Spanish matrices

Use `sas/cl_st1_ph2_adilson.sas` in SAS OnDemand for Academics. It imports the TSVs created in section 3 and checks the complete ordered header (three metadata columns and 247 feature columns), row width, expected `subcorpus` value, missing numeric values and duplicate filenames within each subcorpus. It creates `WORK.didactic_1`, `WORK.didactic_2` and `WORK.spontaneous`; `WORK.base_corpus` combines `didactic_1` with `spontaneous`, while `WORK.all_subcorpora` retains all three groups. Identical filenames across different subcorpora are allowed.

Set the SAS script's `%let project_root` to the project directory in the SAS OnDemand home. By default, `%let input_dir = &project_root;`, so the three input matrices are expected directly in that directory, alongside the uploaded SAS script. The expected matrix schema reflects the Spanish tagset, including `v008_1`–`v008_4`, `v056_1`–`v056_2` and `v900`–`v919`; the Portuguese reference script is retained unchanged and is not the executable for this stage.

First generate a small synthetic fixture from the phase directory:

```shell
python tests/create_sas_ingestion_fixture.py --output-dir sas/sas_ingestion_fixture
```

The command refuses to overwrite an existing output directory. Transfer only the generated synthetic files and the SAS script to SAS OnDemand, set `input_dir` in the script to the fixture directory, set `%let tmda_mode = OFF;`, submit the script, and confirm the SAS log reports two records per group and four in `base_corpus` and six in `all_subcorpora`. The fixture has six rows with synthetic values and deliberately repeats one filename across groups to exercise that rule. `OFF` is required because the two-row import fixture is not suitable for factor analysis; it also clears the script's prior TMDA tables in `WORK` so results from an earlier run are not mistaken for current output.

For any future transfer of real matrices to SAS OnDemand, obtain the researcher's explicit authorisation and confirm that the relevant permissions allow the upload; the matrices contain document identifiers as well as derived data. A previous SAS OnDemand run reported successful imports with 1,953 rows per subcorpus, 3,906 in `base_corpus` and 5,859 in `all_subcorpora`. These counts confirm ingestion, not the correctness of every imported value.

### Stage 2: Spanish TMDA of `didactic_1` and `spontaneous`

The SAS script retains the tested three-matrix ingestion, then mirrors the Ednalvo reference's analysis sections and core logic: base-corpus preparation, removal of zero-variance feature columns, unrotated principal-factor analysis with SMC priors and scree, communality filtering, two Promax runs, labelled loading tables, scoring, IQR outlier identification and factor boxplots. It removes `wcount` and summary variables `v900`–`v919` from factor extraction, then removes features with communalities below `.15` before the rotated analyses. The first 20 (or fewer when available) unrotated eigenvalues are plotted in SAS Results; missing eigenvalues stop the run rather than producing a partial plot. The nine-factor default is copied from the reference, remains configurable, and is not a validated Spanish solution. Each retained feature is assigned only to its strongest loading when the absolute loading is at least `.30`; tied maxima at or above the cutoff remain unassigned for scoring. Scores are signed sums of standardised feature values. The IQR diagnostic flags outliers per factor using `%let multipl = 1;`, identifies documents by `subcorpus` plus `filename`, and does not remove them. Factor boxplots show the full scored base corpus grouped by `didactic_1` and `spontaneous` in Results. Review SAS results and loadings before interpreting dimensions.

`%let tmda_mode` accepts `FULL` (default: both Promax runs, labelled loadings, scores, outlier diagnostics and boxplots), `DIAGNOSTICS` (unrotated scree/communalities only) or `OFF` (ingestion only). `%let extractfactors`, `%let max_unrotated_factors`, `%let minloading`, `%let communalcutoff` and `%let multipl` are configurable. Every mode clears only this script's prior TMDA tables in SAS `WORK`; it does not delete source matrices or exports. Only rows with positive `wcount` in `didactic_1` and `spontaneous` enter the model. The script does not drop rows merely because their feature values are all zero; the reference removes constant columns, not all-zero documents. Non-positive denominator rows are reported across all groups, while `didactic_2` is left intact and unused by this base analysis. SAS-side checks reject an unexpected base group, invalid model denominator, insufficient sample/features, missing eigenvalues, communality/pattern output or score-row mismatch. The Spanish label format covers every feature in `tagset_es.md`, including decimal and aggregate codes. Pole-sorted primary loadings and the interpretation table distinguish qualifying primary, tied and secondary loadings; only unique primary loadings enter scores. Factors without qualifying features receive missing scores, not zero. Outlier records and unique document identifiers are retained in `WORK` and optionally exported.

Generate a separate synthetic matrix set from the phase directory:

```shell
python tests/create_sas_tmda_fixture.py --output-dir sas/sas_tmda_fixture
```

The fixture generator refuses to overwrite an existing directory. Transfer only these synthetic TSVs and the SAS script to SAS OnDemand, point `%let input_dir` to that directory, keep `tmda_mode=FULL` and `export_results=N`, and submit the script. It contains 60 rows per group, 36 varying feature columns, a varying summary column, one zero-denominator row in each group (three overall; two in the base), and one positive-`wcount` all-feature-zero row in each group. Check for 120 `base_corpus` rows, 118 TMDA and score rows, 60 unchanged `didactic_2` rows, and three reported non-positive denominators. The all-feature-zero positive-denominator base rows should remain among the 118 model rows; this fixture checks that the reference-style workflow does not delete them. Inspect the scree plot, both labelled loading tables, selection-status and factor-coverage output, outlier tables, and factor boxplots in Results. Successful SAS execution is still required to validate factor procedures, plots, tables and row handling; local contract tests do not emulate SAS.

By default, analysis tables and scores stay in SAS `WORK` for the session. For `FULL` mode only, `%let export_results = Y;` enables 17 CSV exports to `%let export_dir` (default `%let project_root`). The script checks all 17 filenames first and aborts if any destination exists; choose an empty output location. Exports include denominator exclusions, zero-variance and communality diagnostics, unrotated and preliminary rotated OUTSTAT, final pattern and labelled loading tables, factor coverage, standardisation statistics, score weights and scores, plus factor-level outliers and unique outlier documents. The scree and boxplots go to SAS Results rather than overwriting named image files. No real-matrix SAS run, upload or export has been performed. The matrix singularity reported in the earlier log is not explained by the known all-zero annotation in `didactic_2`, because that subcorpus is excluded from base-model estimation; removing zero-variance columns also does not guarantee a non-singular matrix when nonconstant features are linearly dependent. Diagnose the SAS factor output on the synthetic fixture before considering an authorised corpus run. Additive analysis, ANOVA and mosaics remain outstanding; the new boxplots and factor outputs have not yet been validated in SAS OnDemand. Obtain explicit authorisation and verify permissions before any full-corpus run or data transfer.

Section 5's example-generation script still has inherited Portuguese reference defaults and must be adapted to these new SAS output names before use.

## 5. Generate Markdown example extracts

After retrieving and checking this phase's SAS scores and loadtable, place them in `sas/output_cl_st2_ph1_ednalvo/` as `cl_st2_ph1_ednalvo_scores_only.csv` and `loadtable_for_interpretation.csv`. From the phase directory, with `pandas` installed:

```shell
python examples_md.py --examples-per-pole 20
```

Use `--scores-file`, `--loadtable-file`, `--reviewed-file`, `--corpus-dir` or `--output-dir` to override paths. Examples in `examples_md/` are ranked across the whole corpus: descending scores for the positive pole and ascending for the negative pole. Zero scores are skipped, but a score need not have the pole's sign. Primary loading features are shown by default; `--include-secondary-loadings` includes secondary ones. Text comes from the working corpus; original filename and repository-relative filepath come from the reviewed manifest, with the working document ID retained. Treat outputs as restricted because they contain texts and identifying filenames.

Review warnings about invalid scores, missing or ambiguous mappings and missing texts; selection can yield fewer than the quota. Only candidates examined before a quota is filled are checked for mapping and text issues. A generated-file manifest protects edited or untracked files from overwriting; use a fresh output directory if there are conflicting existing files. Inspect the examples and factor solution before interpretation.

## 6. Generate Markdown ANOVA table

```shell script
python anova_table_md.py
```

Output: `anova_table_md/`
