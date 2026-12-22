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

The active programme is `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.sas`; the latest full SAS log is `sas/cl_st1_ph2_adilson_additive_step3/Log_cl_st1_ph2_adilson.sas.html`. The three local matrices are in `sas/cl_st1_ph2_adilson/`. The preserved base-corpus programme and results remain under `sas_base_corpus/`; the comparison below is a static review against that reference script and does not validate the factor solution or its interpretation. The SAS programme's macro values still expect separate input, reference and output folders directly under the SAS OnDemand home directory; the local nested folders described here are repository organisation, not a change to those remote folder names.

### Optional standalone ZIP utility

`sas/zip_sas_folder.sas` is a separate utility; it does not run or modify the TMDA programme. Save a copy of it on the SAS server **inside the folder whose contents you want to archive**, then run the saved programme in SAS Studio. It uses SAS Studio's `_SASPROGRAMFILE` path, so an unsaved programme or a client-only file is rejected rather than relying on the working directory. The archive contains the folder's files at its root and preserves nested subfolder paths.

The utility's `%let zip_sas_user = u63529080;` setting identifies the configured SAS OnDemand account. It checks that the saved programme path is under `/home/u63529080/` and stops if it is not; if the SAS account changes, update this setting before use. A programme saved in `/home/u63529080/sas/` produces `/home/u63529080/zip/output_sas.zip`. The archive filename is prefixed with `output_`; the destination `/home/u63529080/zip/` must already exist and be accessible, as the utility does not create it. The target archive must not already exist. It refuses to overwrite an existing file or directory, checks the ZIP member list after copying, and never deletes or changes source files. A failed copy or verification can leave a partial archive, which is intentionally retained for inspection; do not treat it as complete, and remove it manually only after reviewing it and obtaining the appropriate permission.

Creating the archive writes a second copy of every file in the selected folder, which may include corpus material and prior SAS outputs. Before running, confirm that archiving and storing those materials under the account's `zip/` folder is permitted, that sufficient storage is available, and that no process is changing the source tree or creating the same archive concurrently. Do not use a source tree containing symbolic links or special files: SAS directory functions do not provide this utility with a portable no-follow guarantee. Very deep trees (more than 64 directory levels) and member names containing quotes or line breaks are rejected. The latest `zip_sas_folder.log` records successful ZIP creation and member-list verification for 92 files at `/home/u63529080/zip/output_cl_st1_ph2_adilson_additive_step3.zip`; the local archive is `sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3.zip`. Its extracted files are in the nested local folder `sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/`. The check compared member names only; archive integrity and file contents have not been independently verified. The utility did not delete the source files. Its no-overwrite safeguard remains in force, so inspect the existing archive rather than rerunning the utility to replace it.

### Step 2 milestone: adaptation of the reference TMDA

The Spanish programme is a substantial adaptation of `sas_base_corpus/cl_st2_ph1_ednalvo.sas`, the preserved Brazilian Portuguese TMDA reference. It preserves principal factoring, the `.15` communality cutoff, the `.3` loading threshold, promax rotation and signed-feature scoring. The intentional data adaptations are to import the three Spanish subcorpora, fit the initial base model on `didactic_1` plus `spontaneous` while retaining `didactic_2` for later work, and use the Spanish feature schema and labels. Feature codes are not semantically interchangeable across tagsets (for example, `v003` has different meanings in Spanish and Brazilian Portuguese), so interpret results using `gelc_llm_taggers/tagset_es.md`.

The Spanish script retains `v062` and drops passive subtype features `v142` and `v143` to avoid their exact linear dependency in the base input (`v062 = v142 + v143`). It also removes zero-variance features before factor extraction. A previously reviewed log recorded 1,953 imported rows per subcorpus and a 3,906-row base; after excluding `v900`–`v919`, `v142`, `v143` and zero-variance `v217`, `v218` and `v222`, the factor input had 222 numeric features and two text identifiers. That log is no longer present locally, so these are historical run observations rather than independently rechecked evidence for the latest execution. Section 6A maps all 247 feature codes to Spanish labels from `tagset_es.md`; the local contract test checks the mapping, but accented-label rendering in SAS OnDemand remains unverified.

One deliberate model-setting difference remains: the Spanish script configures five rotated factors, while the reference configures four. Both scripts request up to 100 factors in the exploratory unrotated analysis; the five-versus-four setting is not selected automatically and should be justified for the Spanish data. The earlier reviewed log recorded completion of that unrotated procedure without the previous singular-correlation failure, but it stopped before demonstrating the communality cutoff and later stages. It also noted that the `W.D` format was too small and printed decimals might be shifted; inspect the HTML output before interpreting numeric results.

The comparison also identified shared limitations in the original scripts: factor assignment is hard-coded to inspect only factors 1–9, and exact ties for the strongest loading are left without a primary factor. Both retain outliers in their final corpus-wide boxplots; these are not group-specific subcorpus visualisations. Both also delete `WORK` tables whose names begin with `TEMP_`, including tables not necessarily created by the current run. The preserved base script still has its archive-and-delete block; that block has been removed from the additive working copy. The additive copy uses distinct input, reference and output folders, but its `REPLACE` exports and HTML/PNG outputs will overwrite matching files in its dedicated output folder.

The local count matrices and the two local reference CSVs are byte-for-byte identical to their preserved copies under `sas_base_corpus/`; this does not prove that the files uploaded to SAS OnDemand were identical. The earlier reference-validation run completed without SAS errors or warnings. Its validation export records 54 matching feature assignments, zero mismatches, and zero score mismatches for both the 3,906-document standardised base scores and the independent base reprojection (absolute tolerance `0.00000005`). These checks establish reproducibility against the saved exports, not linguistic validity of the dimensions or their interpretation. The later full run includes five `PROC GLM` warnings that automatic graphics were suppressed because there were more than 5,000 points; separate subcorpus boxplots were produced. Existing corpus-wide boxplots are base-only and do not substitute for the group visualisations in step 5.

### Step 3: additive projection of `didactic_2` (run and checked)

The programme keeps the TMDA base as `didactic_1` plus `spontaneous`. It derives means and sample standard deviations from the same base feature set used for scoring, applies those saved base statistics to `didactic_2` with `PROC STDIZE METHOD=IN(meta_stats)`, and scores it with the unchanged signed primary-feature coefficients. It does not refit the factor model on `didactic_2` or on all three subcorpora. Register means are arithmetic means of document scores grouped by `subcorpus`.

Before additive projection, the programme compares regenerated primary feature assignments (feature, factor and pole) with `rotated.csv`, then checks base document scores against `base_corpus_scores_only.csv` by filename. Both the standardised base run and an independent `METHOD=IN(meta_stats)` base reprojection must match all five reference scores within absolute tolerance `0.00000005`; row counts, unique filenames and assignments must also match. If assignment or score comparisons fail, the programme exports `base_reference_validation.csv` and stops before scoring `didactic_2`. If a reference import fails or its schema/data are invalid, it stops before those comparisons and before exporting a new validation CSV. The saved statistics, selected assignments and signed coefficients are exported for audit only after the comparison stage. The two reference files are used for reproduction checks; the programme recalculates the base means and standard deviations and does not use the reference score CSV to score `didactic_2`.

The latest checked log records successful reference imports, all three validation checks passing, scoring of 1,953 `didactic_2` texts, and export of 5,859 combined document scores and three subcorpus means. The local `base_reference_validation.csv` contains three `PASS` rows and zero mismatches. An earlier run failed before valid reference comparison because of overlong SAS identifiers; the identifiers and fail-closed checks were corrected before this successful run. On later runs, conditional mismatch files may remain from an earlier failure if the current run has no mismatches to export, so assess the current log and validation CSV rather than file presence alone.

#### Prerequisites and safeguards

The SAS programme is run in SAS OnDemand for Academics, not from a local shell. Confirm that permissions allow the research matrices and reference exports to be uploaded to SAS OnDemand. Create these three distinct directories under `/home/&sasusername/` (or change the macros in the SAS file without making them overlap):

- `cl_st1_ph2_adilson/` — the three count matrices `didactic_1_counts.tsv`, `didactic_2_counts.tsv` and `spontaneous_counts.tsv`; the local copies are in `sas/cl_st1_ph2_adilson/`.
- `cl_st1_ph2_adilson_base_reference/` — copies of the preserved `rotated.csv` and `base_corpus_scores_only.csv` from local `sas_base_corpus/output_cl_st1_ph2_adilson/`; the uploaded local copies are staged in `sas/cl_st1_ph2_adilson_base_reference/`.
- `cl_st1_ph2_adilson_additive_step3/` — the additive run's dedicated output directory. The downloaded outputs extracted from the ZIP are stored locally in `sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/`; the log and archive are in its parent folder.

The programme checks that the directories exist and are distinct. It requires exactly 1,953 unique `didactic_2` documents. It also reruns the base TMDA and its existing descriptive outputs; this is not a dry run. Existing exports, HTML and PNG files in the additive output directory may be replaced (`REPLACE`); back up anything needed there first. The base input and reference directories are read-only to this programme. The inherited archive and deletion block has been removed, so it no longer packages or deletes top-level files. Do not execute until the saved five-factor base solution has been reviewed and accepted and the remote inputs/references have been checked.

#### Run and outputs

In SAS Studio, open and run `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.sas` after completing the prerequisites above. The macro paths at the top of the file define the input, reference and output directories. There is no dry-run or test-run mode; local tests do not execute SAS. The latest full SAS OnDemand run is evidenced by `sas/cl_st1_ph2_adilson_additive_step3/Log_cl_st1_ph2_adilson.sas.html` and the extracted output files; uploaded file identity and linguistic interpretation remain unverified.

Download the following seven additive files from the SAS OnDemand `&myfolder` directory (currently `cl_st1_ph2_adilson_additive_step3/`); the local copies are in `sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/`:

**Results**

- `didactic_2_additive_scores.csv` — scores for the 1,953 added texts.
- `additive_scores_all_subcorpora.csv` — scores for all 5,859 texts, retaining each document's `subcorpus` identifier.
- `additive_register_means.csv` — arithmetic mean scores for the three subcorpora.

**Validation and scoring audit**

- `base_reference_validation.csv` — pass/fail results for primary feature assignments, base scores and independent base reprojection.
- `base_feature_assignments.csv` — the selected 54 feature-to-factor and pole assignments.
- `base_feature_statistics.csv` — the base `PROC STDIZE` reference statistics used for projection, in SAS's wide `OUTSTAT` format.
- `base_signed_score_coefficients.csv` — signed coefficients used to score the selected features.

The current local copies contain 1,953 `didactic_2` score rows, 5,859 combined score rows and three subcorpus-mean rows; the validation file has three rows. The latest full SAS log records successful completion of the group analyses, exports for all five factors, the five group boxplots, and `pole_mosaic_counts.csv`. It contains five warnings that automatic `PROC GLM` graphics were suppressed above 5,000 points; these are separate from the explicitly requested group plots. The five mosaic PNGs supplied for review were visually inspected: each shows below-zero and above-zero categories, with no exactly-zero category displayed. All five PNG files are also present in the extracted local output folder, although the log does not explicitly record their writes. Their displayed titles are generic, so use filenames to distinguish factors. These checks do not validate the underlying counts or statistical results. Matching exports and PNGs in the dedicated output folder may be overwritten, so preserve needed files before rerunning.

#### Outlier diagnostic update

The latest SAS OnDemand run validated the complete, unique 5,859-row `additive_scores` table, with 1,953 texts in each subcorpus, before identifying outliers. It calculated separate 1 × IQR fences for `f1`–`f5` from all three subcorpora pooled together; values strictly outside a fence are flagged, while values exactly on a fence are not. The extracted `outliers_f1.csv`–`outliers_f5.csv` contain 446, 437, 368, 518 and 477 rows, respectively. `outliers_all.csv` contains 1,902 distinct texts: 632 `didactic_1`, 663 `didactic_2` and 607 `spontaneous`. Each factor list includes `filename`, `subcorpus` and that factor's score; the combined list includes one row per flagged text, its `subcorpus` and all five factor scores. A text flagged on multiple factors appears once in the combined list. These lists are diagnostic prompts for qualitative inspection, not evidence that a text is erroneous.

An independent check against `additive_scores_all_subcorpora.csv` reproduced the pooled fences and every factor-list membership exactly; the union of those lists matches the combined 1,902-text list, with no score or subcorpus mismatches. Each of the six outlier CSVs in the local 92-member ZIP also matches its extracted counterpart byte-for-byte; this checks those entries, not the integrity of the entire archive. The SAS log's reported observation counts for the outlier exports are one higher than the row counts in the extracted CSVs; the reason for this discrepancy has not been established, so the counts above refer to the inspected CSV contents.

The outlier-removal bypass remains active. The diagnostic does not remove texts or change factor scores, ANOVA inputs or group visualisations; the existing corpus-wide boxplots continue to use the base corpus only. The successful run regenerated the outlier lists with `subcorpus` labels. Matching outputs in the additive folder can be overwritten by a future full rerun; confirm upload and overwrite permissions and back up needed outputs beforehand. Continue to treat flags as prompts for inspection, not as evidence of error or a basis for exclusion.

## 5. Compare the three subcorpora and visualise the scores

The group analysis uses the full `additive_scores` table: the five existing factor scores for `didactic_1`, `didactic_2` and `spontaneous`. It does not refit the factor model, change the additive projection, or remove diagnostic outliers. The analyses are appended after the existing reference checks and corpus-wide diagnostics in `sas/cl_st1_ph2_adilson/cl_st1_ph2_adilson.sas`.

### Prerequisites and safeguards

Run the programme from SAS Studio after completing the step 3 prerequisites in Section 4. Before running, confirm that the uploaded matrices and reference exports are the intended versions and that the accepted five-factor base solution is unchanged. The validation now runs before pooled outlier identification as well as group analyses; it requires exactly 5,859 rows, globally unique non-missing filenames, valid subcorpus labels, complete factor scores and exactly 1,953 texts in each expected group.

There is no isolated step 4/5, dry-run or test-run mode: running the SAS file reruns ingestion, base modelling, reference validation, additive scoring, earlier exports and diagnostics before reaching the new sections. The SAS output folder remains `cl_st1_ph2_adilson_additive_step3/`; it is separate from the preserved base results but is shared with the existing additive outputs. The new CSV and PNG files use replacement behaviour and can overwrite previous files with the same names. Back up needed results and obtain the required permission to upload and overwrite research files before running. The latest full run completed after the double-quoted R-square table-name correction; its log records exports for all five factors and the five automatic-graphics warnings described below. Treat the SAS log, not file presence alone, as evidence for any future rerun because files from earlier runs can remain.

### Step 4: group descriptives and ANOVA

For each factor `f1`–`f5`, `PROC GLM` fits the one-way model `factor score = subcorpus`. The programme exports group sample counts and descriptive statistics (N, mean, standard deviation, minimum and maximum), the ordinary ANOVA tables and model fit statistics, Levene's test for homogeneity of variance, Welch's unequal-variance test, and Tukey-adjusted pairwise comparisons. The raw PROC GLM fit-statistics table is preserved, and its numeric `RSquare` column is checked and extracted directly into a one-row `RSquare` CSV for the existing Markdown summary helper. The local code stops if the fit table lacks exactly one numeric `RSquare` column or the extraction does not produce exactly one non-missing row. The latest full log confirms that the double-quoted table-name lookup ran for all five factors and that all five `r2_subcorpus_fN.csv` files were exported. It also contains five warnings that automatic `PROC GLM` graphics were suppressed because there were more than 5,000 points; they do not indicate that the separate ANOVA exports failed.

Files written to SAS OnDemand's `&myfolder` (download and extract them to local `sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/` for the optional Markdown summary):

- `group_analysis_sample_counts.csv` — row and distinct-filename counts for each subcorpus.
- For each factor `f1`–`f5`: `group_descriptives_fN.csv`, `anova_overall_fN.csv`, `anova_subcorpus_fN.csv`, `anova_fit_fN.csv`, `r2_subcorpus_fN.csv`, `anova_levene_fN.csv`, `anova_welch_fN.csv` and `tukey_subcorpus_fN.csv` (replace `N` with the factor number).

The classical ANOVA and Tukey comparisons rely on independent observations and a common within-group variance; Levene's result is a diagnostic and Welch's test provides an unequal-variance alternative for the overall comparison. Text independence has not been established. Tukey adjustment controls pairwise comparisons within each factor, but p-values across the five separate factor tests are not adjusted; interpret those tests as exploratory and account for this multiplicity in reporting. Do not select between classical and Welch results solely by a significance threshold without considering the assumptions and research design.

### Step 5: group boxplots and score-pole mosaics

The script creates five PNG boxplots, `group_boxplot_f1.png`–`group_boxplot_f5.png`, with subcorpus on the category axis; all 5,859 scores, including outliers, are included. It also creates five PNG mosaics, `mosaic_f1.png`–`mosaic_f5.png`, crossing subcorpus with each text's factor-score category: `below_zero`, `exactly_zero` or `above_zero`. `pole_mosaic_counts.csv` records observed category counts and percentages within each factor-by-subcorpus group; absent categories naturally have no row. The latest full log records the count export and all five boxplots; it does not explicitly show SAS writing the mosaic PNGs, although all five files are present in the extracted output folder. The five mosaics supplied for review visibly contain below-zero and above-zero tiles; none displays an exactly-zero tile. Their titles all read `Distribution of subcorpus by score_category`, so the filenames—not the titles—identify the factor. This visual description does not validate the underlying counts or statistical results; review the count export before interpreting category proportions.

Zero is the base-referenced score point, not an absolute linguistic threshold or a neutral/absence category. The mosaic describes the distribution of document scores around that point; it does not identify linguistic features or establish why a group differs. Review the plot labels and exported counts after the SAS run before interpretation.

## 6. Generate Markdown dialogue examples (adapted; outputs present)

`examples_md.py` is adapted to the three Spanish subcorpora and the additive outputs. From the Phase 2 directory, it reads `additive_scores_all_subcorpora.csv`, `loadtable_for_interpretation.csv`, the Spanish tagset, tagged dialogues under `corpus/03_dialogues_tagged_gpt/<subcorpus>/` and their original untagged counterparts under `corpus/01_dialogues/<subcorpus>/`. Originals are matched by exact subcorpus and filename. The default SAS output path is `sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/`; inputs can be overridden with command-line options.

For each factor and pole, the script ranks the three subcorpora by their mean score: descending for the positive pole and ascending for the negative pole. It then selects non-zero-scoring documents in the corresponding score order, with a default quota of 20 for the highest-ranked group and 10 for each other group. These are relative rankings; a negative score may be selected for the positive-pole ordering, and vice versa. Tied group means are resolved by subcorpus name; tied document scores are resolved by filename. Primary feature loadings are used by default; `--include-secondary-loadings` includes secondary loadings as well. Loading descriptions come from `gelc_llm_taggers/tagset_es.md`.

Run from the Phase 2 directory, after confirming that the score export and loadtable match the intended analysis and that both tagged and original dialogue corpora are the intended matching versions:

```shell
python examples_md.py \
  --scores-file sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/additive_scores_all_subcorpora.csv \
  --loadtable-file sas/cl_st1_ph2_adilson_additive_step3/output_cl_st1_ph2_adilson_additive_step3/loadtable_for_interpretation.csv \
  --corpus-dir corpus/03_dialogues_tagged_gpt \
  --original-corpus-dir corpus/01_dialogues \
  --tagset-file gelc_llm_taggers/tagset_es.md \
  --output-dir examples_md_section6
```

The programme validates the factor scores, unique filenames, the three expected subcorpora and safe source paths in both corpora. Missing, unreadable or empty tagged dialogues are skipped with warnings; a missing, unreadable or empty original is reported and marked unavailable in the example, without dropping its tagged dialogue. Any quota shortfall is reported. In both text sections, each non-empty source line is rendered as its own Markdown paragraph, with one blank line between lines; existing blank lines do not add extra spacing. The destination must not already exist: the programme refuses an existing file, directory or symbolic link and never replaces or deletes existing output. It writes one Markdown file per selected example under `fN_pos/` and `fN_neg/`, with the subcorpus, filename, both source paths, score, Spanish-labelled loading features, and separately labelled original untagged and tagged text. At the default quotas, at most 400 example files are written. These files contain research dialogue text, including untagged originals and tagged annotations; confirm permissions for both sources and use an access-controlled destination before running. There is no dry-run mode. The researcher reports successful generation; the local `examples_md_section6/` folder contains 400 example files (40 for each factor pole). Their saved structure was checked against the prompts below, but no run log or command was supplied to establish exact run provenance or input versions. The generated examples do not validate the factor interpretation.

## 7. Generate Markdown ANOVA table

Run from the Phase 2 directory after downloading and extracting the SAS outputs from the same run. By default, the helper reads the five `anova_subcorpus_fN.csv` and `r2_subcorpus_fN.csv` pairs in the extracted additive output folder. Use `--sas-output-dir` only when the files are stored elsewhere; the legacy `--project <name>` option still selects `sas/output_<name>` when supplied.

```shell script
python anova_table_md.py
```

The helper requires one matching Type III (`HypothesisType=3`) `subcorpus` row for each dependent factor `f1`–`f5`, and one finite R² value per factor. It stops on missing or duplicate rows/files, a factor mismatch, or invalid statistics, and validates all ten exports before writing. The report retains the F, p and R² percentage columns; it summarises the ordinary one-way Type III ANOVA only, not Welch tests or Tukey-adjusted pairwise comparisons. SAS p-value inequalities such as `<.0001` are preserved. The helper cannot establish that the exports came from the same SAS run or validate model assumptions or interpretation.

The command creates `anova_table_md/anova_by_subcorpus.md` only after successful validation and refuses to replace an existing report at that path. A report file is present at this location, but its contents and provenance from the intended five SAS export pairs have not been independently reviewed; do not treat file presence as validation of the research results. Choose a new `--output-dir` or preserve the previous report before rerunning. Local synthetic tests cover parsing and safeguards.

## 8. Interpret the factor poles

### Step 1: build TMDA interpretation prompts (implemented; outputs present)

`interpretation_prompts.py` reads the five-factor `loadtable_for_interpretation.csv`, the three-row `additive_register_means.csv`, the Spanish tagset, the Section 6 Markdown examples, and the external prompt template at `prompts/tmda_interpretation_prompt.txt`. By default, its SAS input is the extracted additive output folder used in Sections 6–7, and its example directory is `examples_md_section6/`. It validates the CSV schemas, factor/pole labels, numeric values, template placeholders, and each example's subcorpus metadata and paired text sections before creating output. It writes ten files, `f1_pos.txt`–`f5_pos.txt` and `f1_neg.txt`–`f5_neg.txt`, to the new `interpretation_prompts_section8/` directory. The supplied loading export has no features on `f3_neg`; its prompt states this explicitly and presents positive-pole features only as contrastive context.

Run from the Phase 2 directory, after confirming the SAS exports, Section 6 examples and tagset are the intended versions:

```shell
python interpretation_prompts.py \
  --examples-dir examples_md_section6 \
  --output-dir interpretation_prompts_section8
```

All available examples are included by default, grouped by the three subcorpora with filename, score, loading-feature metadata, source paths, and both original and tagged text. The builder does not reselect examples. Optional `--examples-per-subcorpus N` limits the number of examples included per group and pole; optional `--text-lines N` independently limits each original and tagged section. Limits are disclosed in the generated prompt, and available group coverage is listed. Missing groups/pole examples are reported rather than silently represented as complete evidence. Existing output paths are refused; choose a fresh `--output-dir` for each run. Input validation happens before output creation, but review the resulting files and protect them as sensitive research material because they contain dialogue excerpts and source metadata.

The researcher reports successful prompt generation. The builder writes local prompt text and contains no API-submission step; it does not interpret the dimensions. The saved `interpretation_prompts_section8/` folder contains all ten factor-pole prompts. A structural check found 40 paired original/tagged example blocks in each prompt; the group counts match the subcorpus metadata in all 40 corresponding Section 6 example files. The `f3_neg` prompt explicitly states that no features load on that pole. This check does not establish exact command options, same-run input provenance, the correctness of the selections, or the linguistic validity of any interpretation. Confirm permissions to create and store these files, and use an access-controlled destination.

### Step 2: submit prompts for researcher-reviewed interpretations (implemented; runs recorded)

`generate_interpretation_gpt.py` submits one complete factor-pole prompt per Responses API request. It defaults to `gpt-6.2-sol`, `interpretation_prompts_section8/` and the separate `interpretation_results_section8/` directory; `--model`, `--input-dir` and `--output-dir` configure these values. The model name is a requested default, not a verified availability claim. Requests omit `temperature` and set `store=False`; this setting does not establish the provider's full data-retention or processing practices.

The prompts contain both original and tagged Spanish dialogue excerpts and associated metadata. Before any live run, verify the permissions that apply to both text versions, the organisation's approval for sending them to OpenAI, the provider's current data-handling terms, and the selected model's availability. A live submission is external and may be billable; retries can create further requests. Do not rely on `--authorise-api` as a substitute for these checks: add it only after the researcher has explicitly authorised this data transfer. The programme requires that flag before it creates result files or makes requests, and it does not log prompts, responses, credentials or raw exception messages. A live environment needs the `openai`, `python-dotenv` and `openpyxl` packages, plus `OPENAI_API_KEY` from the process environment or the access-controlled Phase 2 `env/.env`; never print or expose the key, and verify that the dotenv file is excluded from version control.

Run all commands from the Phase 2 directory. First perform an offline check; it reads prompt files but makes no API call and writes no files:

```shell
python generate_interpretation_gpt.py --dry-run
```

For a limited live check, review the selected prompt, then submit only one pole. This command makes a real external request and requires the permissions and authorisation above:

```shell
python generate_interpretation_gpt.py \
  --pole f1_pos \
  --limit 1 \
  --authorise-api
```

After reviewing that response, a full run can submit all ten prompts; the default worker count is one. The same authorisation, permission and model checks apply:

```shell
python generate_interpretation_gpt.py \
  --model gpt-6.2-sol \
  --workers 1 \
  --authorise-api
```

Existing response files are skipped by default. `--overwrite` opts into reprocessing; each old response is replaced only after a new completed, non-refusal response with non-empty text has been received and atomically written. Incomplete and empty responses are retried up to `--retries` (two retries by default); refusals are recorded and not retried. API errors are retried only when recognised as transient. An unsuccessful overwrite leaves the previous response unchanged. Use `--pole fN_pos` or `--pole fN_neg` for one selected prompt, and `--limit N` for the first N sorted prompt files; review the reported selection before live submission.

The result directory is created with owner-only access, or an existing directory must already have private permissions. Successful interpretations are Markdown files named for their pole. Each run also writes current and run-ID-stamped NDJSON, TSV and XLSX manifests (`run_manifest.*` and `run_manifest_<run-id>.*`), plus the corresponding `failed_cases.*` manifests, and `generate_interpretation_gpt.log`. Manifests contain prompt filenames, SHA-256 hashes, model, status, attempts and safe failure categories; they do not contain prompt or response text. The output folder contains sensitive research results and must remain access-controlled. Concurrent programme runs into one output directory are unsupported.

The saved manifests record two runs using `gpt-6.2-sol`: the first completed `f1_pos` successfully, and the later run recorded nine successful submissions and skipped the already-existing `f1_pos` file. No unsuccessful cases are recorded; each of the nine requests in the later run took one attempt, while the skipped case took none. The earlier manifest records the initial successful `f1_pos` result. The latest run's prompt hashes match all ten current prompt files. Ten non-empty Markdown result files are present, and the current NDJSON, TSV and XLSX run manifests match one another row-for-row and match the latest timestamped manifest; the corresponding failure manifests contain zero cases. The response files themselves have no recorded hashes, so their byte-level integrity and whether the skipped `f1_pos` file is unchanged from the earlier successful run cannot be verified from these manifests.

These records establish submission status and basic artefact consistency, not the quality, accuracy or linguistic validity of the generated interpretations. No substantive content review or independent source-provenance check is recorded here. In particular, the prompt for `f3_neg` states that no features load on that pole; its generated response must not be treated as evidence for an independently supported pole without careful researcher review. Before relying on or sharing the results, review each interpretation against the factor loadings, original and tagged examples, and research design; verify that permissions cover the submitted dialogue text and check the applicable provider data-handling and retention terms. The model's availability, permissions and provider practices are not established by the local files. Interpretations remain proposals for researcher assessment, not validated dimension functions or conclusions.
