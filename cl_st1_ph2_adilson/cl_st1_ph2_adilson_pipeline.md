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
  --output-dir sas/cl_st1_ph2_adilson/didactic_1_counts.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

```shell
python compute_dfm_normalised.py \
  --input-dir corpus/03_dialogues_tagged_gpt/didactic_2 \
  --output-dir sas/cl_st1_ph2_adilson/didactic_2_counts.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

```shell
python compute_dfm_normalised.py \
  --input-dir corpus/03_dialogues_tagged_gpt/spontaneous \
  --output-dir sas/cl_st1_ph2_adilson/spontaneous_counts.tsv \
  --tagset gelc_llm_taggers/tagset_es.md \
  --extensions .txt
```

`--output-dir` specifies a TSV **file**, which is overwritten if it exists. Add `--raw-count` and choose a different output filename for raw counts. Each matrix has one row per input file, with `filename`, `subcorpus`, `wcount`, and one feature column per tagset code; the subcorpus value is the input directory name. Frequencies are tag occurrences per 1,000 numeric annotation groups; `wcount` is the number of such groups, not a whitespace word count. Repeated tags count repeatedly, and summary codes are counted only when explicitly annotated. Empty braces and `{FO:...}` notes are ignored. Unknown numeric codes are reported and omitted from feature columns, but their groups still count in `wcount`; zero denominators produce zeros with a warning. Comments are not parsed separately: ordinary prose does not count as a feature, but numeric brace groups in commentary would count. Other nonnumeric or malformed groups are ignored.

Each run also writes `<output TSV>.warnings.tsv` beside the matrix, replacing any previous manifest, even when there are no warnings. Its columns are `warning`, `filepath`, `tag`, and `count`: `unknown_tag` rows give the occurrence count for a tag in a file, while `zero_annotation_groups` rows identify files without numerical annotation groups and leave `tag` and `count` empty. Filepaths follow the supplied input directory path. Terminal warnings remain available.

The tagged corpus has three subcorpora with 1,953 files each. The warning manifests record eight `unknown_tag` rows (four in `didactic_1`, one in `didactic_2` and three in `spontaneous`) and one `zero_annotation_groups` row in `didactic_2`. The researcher considers these annotation errors attributable to the LLM annotator; this assessment has not independently validated or corrected them. The zero-annotation text produces an all-zero matrix row. The current local count TSVs contain no non-positive `wcount` values. The SAS import check requires `wcount` to be present but does not check for non-positive values or exclude such rows; confirm that uploaded matrices match the local files before interpreting the run. Successful counting does not establish linguistic accuracy or text preservation; validate compatibility with downstream analyses before relying on the matrices.

## 4. Run SAS

The active programme and latest checked SAS log are `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.sas` and `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.log`. The three local matrices are in the same folder. The preserved base-corpus programme and results remain under `sas_base_corpus/`; the comparison below is a static review against that reference script and does not validate the factor solution or its interpretation. The SAS programme's macro values still expect separate input, reference and output folders directly under the SAS OnDemand home directory; the local nested folders described here are repository organisation, not a change to those remote folder names.

### Step 2 milestone: adaptation of the reference TMDA

The Spanish programme is a substantial adaptation of `sas_base_corpus/cl_st2_ph1_ednalvo.sas`, the preserved Brazilian Portuguese TMDA reference. It preserves principal factoring, the `.15` communality cutoff, the `.3` loading threshold, promax rotation and signed-feature scoring. The intentional data adaptations are to import the three Spanish subcorpora, fit the initial base model on `didactic_1` plus `spontaneous` while retaining `didactic_2` for later work, and use the Spanish feature schema and labels. Feature codes are not semantically interchangeable across tagsets (for example, `v003` has different meanings in Spanish and Brazilian Portuguese), so interpret results using `gelc_llm_taggers/tagset_es.md`.

The Spanish script retains `v062` and drops passive subtype features `v142` and `v143` to avoid their exact linear dependency in the base input (`v062 = v142 + v143`). It also removes zero-variance features before factor extraction. A previously reviewed log recorded 1,953 imported rows per subcorpus and a 3,906-row base; after excluding `v900`–`v919`, `v142`, `v143` and zero-variance `v217`, `v218` and `v222`, the factor input had 222 numeric features and two text identifiers. That log is no longer present locally, so these are historical run observations rather than independently rechecked evidence for the latest execution. Section 6A maps all 247 feature codes to Spanish labels from `tagset_es.md`; the local contract test checks the mapping, but accented-label rendering in SAS OnDemand remains unverified.

One deliberate model-setting difference remains: the Spanish script configures five rotated factors, while the reference configures four. Both scripts request up to 100 factors in the exploratory unrotated analysis; the five-versus-four setting is not selected automatically and should be justified for the Spanish data. The earlier reviewed log recorded completion of that unrotated procedure without the previous singular-correlation failure, but it stopped before demonstrating the communality cutoff and later stages. It also noted that the `W.D` format was too small and printed decimals might be shifted; inspect the HTML output before interpreting numeric results.

The comparison also identified shared limitations in the original scripts: factor assignment is hard-coded to inspect only factors 1–9, and exact ties for the strongest loading are left without a primary factor. Both retain outliers in their final corpus-wide boxplots; these are not group-specific subcorpus visualisations. Both also delete `WORK` tables whose names begin with `TEMP_`, including tables not necessarily created by the current run. The preserved base script still has its archive-and-delete block; that block has been removed from the additive working copy. The additive copy uses distinct input, reference and output folders, but its `REPLACE` exports and HTML/PNG outputs will overwrite matching files in its dedicated output folder.

The local count matrices and the two local reference CSVs are byte-for-byte identical to their preserved copies under `sas_base_corpus/`; this does not prove that the files uploaded to SAS OnDemand were identical. The checked additive run completed without SAS `ERROR:` or `WARNING:` messages. Its reference-validation export records 54 matching feature assignments, zero mismatches, and zero score mismatches for both the 3,906-document standardised base scores and the independent base reprojection (absolute tolerance `0.00000005`). These checks establish reproducibility against the saved exports, not linguistic validity of the dimensions or their interpretation. Existing corpus-wide boxplots are base-only and do not complete step 5.

### Step 3: additive projection of `didactic_2` (run and checked)

The programme keeps the TMDA base as `didactic_1` plus `spontaneous`. It derives means and sample standard deviations from the same base feature set used for scoring, applies those saved base statistics to `didactic_2` with `PROC STDIZE METHOD=IN(meta_stats)`, and scores it with the unchanged signed primary-feature coefficients. It does not refit the factor model on `didactic_2` or on all three subcorpora. Register means are arithmetic means of document scores grouped by `subcorpus`.

Before additive projection, the programme compares regenerated primary feature assignments (feature, factor and pole) with `rotated.csv`, then checks base document scores against `base_corpus_scores_only.csv` by filename. Both the standardised base run and an independent `METHOD=IN(meta_stats)` base reprojection must match all five reference scores within absolute tolerance `0.00000005`; row counts, unique filenames and assignments must also match. If assignment or score comparisons fail, the programme exports `base_reference_validation.csv` and stops before scoring `didactic_2`. If a reference import fails or its schema/data are invalid, it stops before those comparisons and before exporting a new validation CSV. The saved statistics, selected assignments and signed coefficients are exported for audit only after the comparison stage. The two reference files are used for reproduction checks; the programme recalculates the base means and standard deviations and does not use the reference score CSV to score `didactic_2`.

The latest checked log records successful reference imports, all three validation checks passing, scoring of 1,953 `didactic_2` texts, and export of 5,859 combined document scores and three subcorpus means. The local `base_reference_validation.csv` contains three `PASS` rows and zero mismatches. An earlier run failed before valid reference comparison because of overlong SAS identifiers; the identifiers and fail-closed checks were corrected before this successful run. On later runs, conditional mismatch files may remain from an earlier failure if the current run has no mismatches to export, so assess the current log and validation CSV rather than file presence alone.

#### Prerequisites and safeguards

The SAS programme is run in SAS OnDemand for Academics, not from a local shell. Confirm that permissions allow the research matrices and reference exports to be uploaded to SAS OnDemand. Create these three distinct directories under `/home/&sasusername/` (or change the macros in the SAS file without making them overlap):

- `cl_st1_ph2_adilson/` — the three count matrices `didactic_1_counts.tsv`, `didactic_2_counts.tsv` and `spontaneous_counts.tsv`; the local copies are in `sas/cl_st1_ph2_adilson/`.
- `cl_st1_ph2_adilson_base_reference/` — copies of the preserved `rotated.csv` and `base_corpus_scores_only.csv` from local `sas_base_corpus/output_cl_st1_ph2_adilson/`; the uploaded local copies are staged in `sas/cl_st1_ph2_adilson_base_reference/`.
- `cl_st1_ph2_adilson_additive_step3/` — the additive run's dedicated output directory. The downloaded output files are stored locally in `sas/cl_st1_ph2_adilson_additive_step3/`.

The programme checks that the directories exist and are distinct. It requires exactly 1,953 unique `didactic_2` documents. It also reruns the base TMDA and its existing descriptive outputs; this is not a dry run. Existing exports, HTML and PNG files in the additive output directory may be replaced (`REPLACE`); back up anything needed there first. The base input and reference directories are read-only to this programme. The inherited archive and deletion block has been removed, so it no longer packages or deletes top-level files. Do not execute until the saved five-factor base solution has been reviewed and accepted and the remote inputs/references have been checked.

#### Run and outputs

In SAS Studio, open and run `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.sas` after completing the prerequisites above. The macro paths at the top of the file define the input, reference and output directories. There is no dry-run or test-run mode; local tests do not execute SAS. The latest recorded SAS OnDemand run is evidenced by the local log at `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.log` and the downloaded CSVs; uploaded file identity and linguistic interpretation remain unverified.

Download the following seven additive files from the SAS OnDemand `&myfolder` directory (currently `cl_st1_ph2_adilson_additive_step3/`); the local copies are in `sas/cl_st1_ph2_adilson_additive_step3/`:

**Results**

- `didactic_2_additive_scores.csv` — scores for the 1,953 added texts.
- `additive_scores_all_subcorpora.csv` — scores for all 5,859 texts, retaining each document's `subcorpus` identifier.
- `additive_register_means.csv` — arithmetic mean scores for the three subcorpora.

**Validation and scoring audit**

- `base_reference_validation.csv` — pass/fail results for primary feature assignments, base scores and independent base reprojection.
- `base_feature_assignments.csv` — the selected 54 feature-to-factor and pole assignments.
- `base_feature_statistics.csv` — the base `PROC STDIZE` reference statistics used for projection, in SAS's wide `OUTSTAT` format.
- `base_signed_score_coefficients.csv` — signed coefficients used to score the selected features.

The current local copies contain 1,953 `didactic_2` score rows, 5,859 combined score rows and three subcorpus-mean rows; the validation file has three rows. The other base-workflow outputs are also regenerated in the additive output folder; pre-existing base diagnostics and corpus-wide boxplots remain base-only. Step 4 ANOVA and step 5 subcorpus-specific boxplots and mosaics are not implemented yet. Matching exports in the dedicated output folder may be overwritten, so preserve any files needed before rerunning.

## 5. Generate Markdown example extracts (not ready for this study)

Do not run `examples_md.py` for this study yet. Its defaults and content assumptions are from a different project: it looks for `corpus/01_composicoes`, expects composition headings such as `Redação`, and its current pipeline instructions refer to `cl_st2_ph1_ednalvo` files. The Spanish dialogue corpus, score-file mapping and reviewed-text manifest have not been integrated or verified. Adapt and test those inputs before documenting a usable command; no examples run is validated by the SAS milestone above.

## 6. Generate Markdown ANOVA table

```shell script
python anova_table_md.py
```

Output: `anova_table_md/`
