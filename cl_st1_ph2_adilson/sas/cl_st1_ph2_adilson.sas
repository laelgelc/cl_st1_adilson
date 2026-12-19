/* =====================================================================
   Phase 2, Section 4 — Spanish DFM ingestion and base-corpus TMDA

   Imports the three Spanish TSV matrices, checks their schema and labels,
   and prepares separate and combined WORK datasets. The TMDA estimates its
   dimensions from didactic_1 and spontaneous only; didactic_2 is retained
   unchanged for the later additive analysis. The analysis sections mirror
   the Ednalvo reference after ingestion. Results remain in WORK unless
   explicitly exported. Each run clears its own prior TMDA tables in WORK;
   it does not archive or delete source or export files.
   ===================================================================== */

/* =====================================================================
   SECTION 1 — ENVIRONMENT SETUP AND ANALYSIS CONTROLS
   ===================================================================== */

/* Set this to the project directory in your SAS OnDemand home. */
%let project_root = /home/u63529080/cl_st1_ph2_adilson;
%let input_dir = &project_root;

/* TMDA controls. FULL runs extraction, both rotations, scoring and diagnostics;
   DIAGNOSTICS stops after unrotated scree/communalities; OFF imports only. */
%let tmda_mode = FULL;
%let extractfactors = 9;
%let max_unrotated_factors = 100;
%let minloading = .3;
%let communalcutoff = .15;
%let multipl = 1;
%let export_results = N;
%let export_dir = &project_root;

options validvarname=any;

/* =====================================================================
   SECTION 2 — DATA INGESTION: THREE SPANISH SUBCORPORA
   ===================================================================== */

/* Build the exact header expected from tagset_es.md and the Spanish DFM. */
data _null_;
    length expected_header $32767;
    expected_header = catx('|', 'filename', 'subcorpus', 'wcount');

    do feature_number = 1 to 7;
        expected_header = catx('|', expected_header,
            cats('v', put(feature_number, z3.)));
    end;
    do feature_number = 1 to 4;
        expected_header = catx('|', expected_header,
            cats('v008_', put(feature_number, 1.)));
    end;
    do feature_number = 9 to 55;
        expected_header = catx('|', expected_header,
            cats('v', put(feature_number, z3.)));
    end;
    do feature_number = 1 to 2;
        expected_header = catx('|', expected_header,
            cats('v056_', put(feature_number, 1.)));
    end;
    do feature_number = 57 to 223;
        expected_header = catx('|', expected_header,
            cats('v', put(feature_number, z3.)));
    end;
    do feature_number = 900 to 919;
        expected_header = catx('|', expected_header,
            cats('v', put(feature_number, z3.)));
    end;

    call symputx('expected_header', expected_header, 'G');
    call symputx('expected_column_count',
        countw(expected_header, '|', 'm'), 'G');
run;

%macro validate_header(infile=, label=);
    data _null_;
        infile "&infile" obs=1 lrecl=32767 truncover;
        input;
        if translate(compress(_infile_, '0D'x), '|', '09'x)
            ne "&expected_header" then do;
            put "ERROR: Unexpected TSV header for &label in &infile.";
            abort cancel;
        end;
    run;
%mend validate_header;

%macro import_dfm(dataset=, filename=, expected_subcorpus=);
    %local infile row_count duplicate_count missing_filename_count;
    %let infile = &input_dir./&filename;

    %if %sysfunc(fileexist("&infile")) = 0 %then %do;
        %put ERROR: Input file not found: &infile;
        %abort cancel;
    %end;

    %validate_header(infile=&infile, label=&expected_subcorpus);

    data &dataset;
        length filename $256 subcorpus $16;
        array feature_values(*)
            v001-v007
            v008_1-v008_4
            v009-v055
            v056_1-v056_2
            v057-v223
            v900-v919;

        infile "&infile"
            dlm='09'x
            dsd
            firstobs=2
            lrecl=32767
            truncover;

        /* Hold each row so its field count can be checked before parsing. */
        input @;
        if countw(_infile_, '09'x, 'm') ne &expected_column_count then do;
            put "ERROR: Incorrect column count in &filename at data row " _n_;
            abort cancel;
        end;

        input
            filename :$256.
            subcorpus :$16.
            wcount
            v001-v007
            v008_1-v008_4
            v009-v055
            v056_1-v056_2
            v057-v223
            v900-v919
        ;

        if subcorpus ne "&expected_subcorpus" then do;
            put "ERROR: Unexpected subcorpus label in &filename at data row " _n_;
            abort cancel;
        end;
        if missing(filename) or missing(wcount)
            or nmiss(of feature_values[*]) > 0 then do;
            put "ERROR: Missing identifier or numeric value in &filename at data row " _n_;
            abort cancel;
        end;
    run;

    proc sql noprint;
        select count(*) into :row_count trimmed from &dataset;
        select count(*) into :missing_filename_count trimmed
            from &dataset where missing(filename);
    quit;

    proc sql noprint;
        create table _sas_duplicate_filenames as
            select filename, count(*) as occurrences
            from &dataset
            group by filename
            having count(*) > 1;
        select count(*) into :duplicate_count trimmed
            from _sas_duplicate_filenames;
        drop table _sas_duplicate_filenames;
    quit;

    %if &row_count = 0 %then %do;
        %put ERROR: No records were imported for &expected_subcorpus.;
        %abort cancel;
    %end;
    %if &missing_filename_count > 0 %then %do;
        %put ERROR: Missing document identifiers found in &expected_subcorpus.;
        %abort cancel;
    %end;
    %if &duplicate_count > 0 %then %do;
        %put ERROR: Duplicate filenames found within &expected_subcorpus.;
        %abort cancel;
    %end;

    %put NOTE: Imported &row_count records for &expected_subcorpus.;
%mend import_dfm;

%import_dfm(
    dataset=didactic_1,
    filename=didactic_1_counts.tsv,
    expected_subcorpus=didactic_1
);

%import_dfm(
    dataset=didactic_2,
    filename=didactic_2_counts.tsv,
    expected_subcorpus=didactic_2
);

%import_dfm(
    dataset=spontaneous,
    filename=spontaneous_counts.tsv,
    expected_subcorpus=spontaneous
);

/* =====================================================================
   SECTION 3 — BASE CORPUS PREPARATION
   ===================================================================== */

/* The TMDA base is didactic_1 plus spontaneous; didactic_2 stays separate. */
data base_corpus;
    set didactic_1 spontaneous;
run;

/* Retain all three groups together for later group comparisons. */
data all_subcorpora;
    set didactic_1 didactic_2 spontaneous;
run;

proc sql;
    title "Imported document counts";
    select 'didactic_1' as dataset length=24, count(*) as documents
        from didactic_1
    union all
    select 'didactic_2' as dataset length=24, count(*) as documents
        from didactic_2
    union all
    select 'spontaneous' as dataset length=24, count(*) as documents
        from spontaneous
    union all
    select 'base_corpus' as dataset length=24, count(*) as documents
        from base_corpus
    union all
    select 'all_subcorpora' as dataset length=24, count(*) as documents
        from all_subcorpora;
quit;

proc freq data=all_subcorpora;
    tables subcorpus / missing;
run;

/* =====================================================================
   Stage 2 — Spanish traditional multidimensional analysis

   The extraction and signed-sum scoring sequence follows the Portuguese
   reference script. Metadata (filename, subcorpus and wcount) and the
   derived summary variables v900-v919 are not factor indicators.
   ===================================================================== */

%macro run_tmda;
    %local base_count model_count feature_count scree_factor_count
        scree_plot_count eigenvalue_row_count scree_count missing_scree_count
        communality_count missing_communality_count pattern_count
        preliminary_pattern_count
        missing_pattern_count low_communal_vars zero_vars
        retained_vars selected_loading_count populated_factors
        zero_base_count score_count bad_base_group_count
        bad_model_denominator_count didactic2_count didactic2_combined_count
        forbidden_factor_fields missing_feature_labels factor_index
        outlier_index valid_fence_count lower_fence upper_fence
        existing_tmda_tables;

    %if %upcase(&tmda_mode) ne FULL and
        %upcase(&tmda_mode) ne DIAGNOSTICS and
        %upcase(&tmda_mode) ne OFF %then %do;
        %put ERROR: tmda_mode must be FULL, DIAGNOSTICS or OFF.;
        %abort cancel;
    %end;
    %if %upcase(&export_results) ne Y and
        %upcase(&export_results) ne N %then %do;
        %put ERROR: export_results must be Y or N.;
        %abort cancel;
    %end;

    /* Remove this script's previous analysis tables so a failed rerun
       cannot leave stale WORK results that look current. */
    %let existing_tmda_tables=;
    proc sql noprint;
        select memname into :existing_tmda_tables separated by ' '
        from dictionary.tables
        where libname='WORK' and upcase(memname) in (
            'ZERO_DENOMINATOR_ROWS', 'TMDA_BASE_CORPUS',
            'TMDA_FEATURE_SOURCE', 'TMDA_VARIANCE_CHECK',
            'TMDA_VARIANCE_TRANSPOSED', 'ZERO_VARIANCE_DROPPED',
            'TMDA_FACTOR_SOURCE', 'TMDA_UNROTATED_OUT',
            'TMDA_COMMUNAL_OUT', 'COMMUNALITIES',
            'COMMUNALITIES_DROPPED', 'TMDA_MODEL_INPUT',
            'TMDA_FEATURE_STATISTICS', 'TMDA_PRELIMINARY_ROTATED_OUT',
            'TMDA_PRELIMINARY_PATTERN', 'TMDA_ROTATED_OUT',
            'TMDA_PATTERN_OUT', 'PATTERN_LOADINGS',
            '_TMDA_MISSING_PATTERN', 'LOADINGS_LONG',
            'PRIMARY_LOADINGS', 'SELECTED_LOADINGS',
            'TMDA_PRIMARY_LOADINGS_LABELLED',
            '_TMDA_PRIMARY_BY_FEATURE',
            'LOADTABLE_FOR_INTERPRETATION',
            '_TMDA_INTERPRETATION_SORTED', 'TMDA_SCREE_TRANSPOSED',
            'TMDA_SCREE',
            '_TMDA_FACTOR_LIST', 'FACTOR_COVERAGE',
            '_TMDA_SELECTED_SORTED', 'TMDA_SCORE_SOURCE',
            'TMDA_STANDARDISED', 'TMDA_STANDARDISATION_STATS',
            'SCORE_WEIGHTS', '_TMDA_SCORES_RAW', 'TMDA_SCORES',
            'SCORES_ONLY', 'TMDA_OUTLIERS_LONG', 'TMDA_OUTLIER_DOCUMENTS',
            '_TMDA_IQR_F1', '_TMDA_IQR_F2', '_TMDA_IQR_F3',
            '_TMDA_IQR_F4', '_TMDA_IQR_F5', '_TMDA_IQR_F6',
            '_TMDA_IQR_F7', '_TMDA_IQR_F8', '_TMDA_IQR_F9',
            '_TMDA_OUTLIERS_F1', '_TMDA_OUTLIERS_F2', '_TMDA_OUTLIERS_F3',
            '_TMDA_OUTLIERS_F4', '_TMDA_OUTLIERS_F5', '_TMDA_OUTLIERS_F6',
            '_TMDA_OUTLIERS_F7', '_TMDA_OUTLIERS_F8', '_TMDA_OUTLIERS_F9'
        );
    quit;
    %if %superq(existing_tmda_tables) ne %then %do;
        proc datasets library=work nolist;
            delete &existing_tmda_tables;
        quit;
    %end;

    %if %upcase(&tmda_mode) ne OFF %then %do;

        /* Record non-positive denominators in all groups. The two base
           groups alone are filtered for model estimation; didactic_2 is
           never altered or included in the factor input. */
        data zero_denominator_rows;
            set all_subcorpora;
            if missing(wcount) or wcount <= 0;
        run;

        data tmda_base_corpus;
            set base_corpus;
            if not missing(wcount) and wcount > 0;
        run;

        proc sql noprint;
            select count(*) into :base_count trimmed from base_corpus;
            select count(*) into :model_count trimmed from tmda_base_corpus;
            select count(*) into :zero_base_count trimmed
                from base_corpus where missing(wcount) or wcount <= 0;
            select count(*) into :bad_base_group_count trimmed
                from base_corpus
                where subcorpus not in ('didactic_1', 'spontaneous');
            select count(*) into :bad_model_denominator_count trimmed
                from tmda_base_corpus
                where missing(wcount) or wcount <= 0;
            select count(*) into :didactic2_count trimmed from didactic_2;
            select count(*) into :didactic2_combined_count trimmed
                from all_subcorpora where subcorpus='didactic_2';
        quit;

        %if &bad_base_group_count > 0 %then %do;
            %put ERROR: base_corpus contains a group other than didactic_1 or spontaneous.;
            %abort cancel;
        %end;
        %if &bad_model_denominator_count > 0 %then %do;
            %put ERROR: Non-positive wcount rows reached the TMDA input.;
            %abort cancel;
        %end;
        %if &didactic2_count ne &didactic2_combined_count %then %do;
            %put ERROR: didactic_2 was not retained intact in all_subcorpora.;
            %abort cancel;
        %end;

        %put NOTE: Base corpus documents before denominator check: &base_count.;
        %put NOTE: Base corpus documents excluded for non-positive wcount: &zero_base_count.;
        %put NOTE: Base corpus documents entering TMDA: &model_count.;

        %if &model_count = 0 %then %do;
            %put ERROR: No base-corpus rows with a positive wcount are available.;
            %abort cancel;
        %end;

        /* Remove metadata and aggregate summary variables from the feature
           data. Character identifiers are retained for downstream scores. */
        data tmda_feature_source;
            set tmda_base_corpus;
            drop wcount v900-v919;
        run;

        proc means data=tmda_feature_source noprint;
            var _numeric_;
            output out=tmda_variance_check(drop=_TYPE_ _FREQ_) std=;
        run;

        proc transpose data=tmda_variance_check out=tmda_variance_transposed;
        run;

        %let zero_vars=;
        proc sql noprint;
            select _NAME_ into :zero_vars separated by ' '
            from tmda_variance_transposed
            where missing(COL1) or COL1 = 0;
        quit;

        data zero_variance_dropped;
            set tmda_variance_transposed;
            if missing(COL1) or COL1 = 0;
            rename _NAME_=feature COL1=standard_deviation;
        run;

        %if %superq(zero_vars) ne %then %do;
            data tmda_factor_source;
                set tmda_feature_source;
                drop &zero_vars;
            run;
        %end;
        %else %do;
            data tmda_factor_source;
                set tmda_feature_source;
            run;
        %end;

        proc sql noprint;
            select count(*) into :feature_count trimmed
            from dictionary.columns
            where libname='WORK' and memname='TMDA_FACTOR_SOURCE'
                and type='num';
            select count(*) into :forbidden_factor_fields trimmed
            from dictionary.columns
            where libname='WORK' and memname='TMDA_FACTOR_SOURCE'
                and upcase(name) in ('WCOUNT', 'V900', 'V901', 'V902', 'V903',
                    'V904', 'V905', 'V906', 'V907', 'V908', 'V909', 'V910',
                    'V911', 'V912', 'V913', 'V914', 'V915', 'V916', 'V917',
                    'V918', 'V919');
        quit;

        %if &forbidden_factor_fields > 0 %then %do;
            %put ERROR: Metadata or summary variables remain in the factor input.;
            %abort cancel;
        %end;

        %if &feature_count < 2 %then %do;
            %put ERROR: Fewer than two non-constant Spanish features remain.;
            %abort cancel;
        %end;
        %if &model_count <= &feature_count %then %do;
            %put ERROR: TMDA requires more usable base documents than varying features.;
            %abort cancel;
        %end;

        %let scree_factor_count=%sysfunc(min(&max_unrotated_factors,%eval(&feature_count-1)));
        %let scree_plot_count=%sysfunc(min(20,&scree_factor_count));
        %put NOTE: Unrotated principal-factor diagnostics will consider up to &scree_factor_count factors.;

        /* =================================================================
           SECTION 4 — UNROTATED FACTOR ANALYSIS, SCREE PLOT AND COMMUNALITY
           ================================================================= */

        /* Retain the reference's unrotated principal-factor analysis with
           SMC priors. OUTSTAT remains available in WORK for review. */
        proc factor data=tmda_factor_source outstat=tmda_unrotated_out
            method=principal scree mineigen=0
            nfactors=&scree_factor_count priors=smc heywood;
            var _numeric_;
        run;
        quit;

        %if &syserr > 4 %then %do;
            %put ERROR: Unrotated PROC FACTOR failed with SYSERR=&syserr..;
            %abort cancel;
        %end;

        %if %sysfunc(exist(work.tmda_unrotated_out)) = 0 %then %do;
            %put ERROR: Unrotated PROC FACTOR did not create its OUTSTAT dataset.;
            %abort cancel;
        %end;

        proc sql noprint;
            select count(*) into :eigenvalue_row_count trimmed
            from tmda_unrotated_out where upcase(_TYPE_)='EIGENVAL';
        quit;
        %if &eigenvalue_row_count ne 1 %then %do;
            %put ERROR: Expected one EIGENVAL row from unrotated PROC FACTOR; found &eigenvalue_row_count.;
            %abort cancel;
        %end;

        /* Transpose the eigenvalue row into factor/eigenvalue observations,
           then draw the reference's first-20-factor scree plot in Results. */
        proc transpose data=tmda_unrotated_out(
            where=(upcase(_TYPE_)='EIGENVAL'))
            out=tmda_scree_transposed(drop=_NAME_);
            id _TYPE_;
            var factor1-factor&scree_factor_count;
        run;

        data tmda_scree;
            set tmda_scree_transposed;
            factor=_n_;
            eigenvalue=EIGENVAL;
            if factor <= &scree_plot_count;
            keep factor eigenvalue;
        run;

        proc sql noprint;
            select count(*) into :scree_count trimmed from tmda_scree;
            select count(*) into :missing_scree_count trimmed
            from tmda_scree where missing(eigenvalue);
        quit;
        %if &scree_count ne &scree_plot_count or &missing_scree_count > 0 %then %do;
            %put ERROR: Scree plot requires &scree_plot_count non-missing eigenvalues; found &scree_count observations and &missing_scree_count missing values.;
            %abort cancel;
        %end;

        ods graphics on;
        title "Unrotated principal-factor scree plot (first &scree_plot_count factors)";
        proc sgplot data=tmda_scree;
            series x=factor y=eigenvalue / markers datalabel=factor;
            xaxis integer label="Factor";
            yaxis label="Eigenvalue";
        run;
        title;

        data tmda_communal_out;
            set tmda_unrotated_out(where=(upcase(_TYPE_)='COMMUNAL'));
        run;

        proc transpose data=tmda_communal_out out=communalities;
            id _TYPE_;
        run;

        proc sql noprint;
            select count(*) into :communality_count trimmed from communalities;
            select count(*) into :missing_communality_count trimmed
            from communalities where missing(COMMUNAL);
        quit;
        %if &communality_count = 0 %then %do;
            %put ERROR: Unrotated PROC FACTOR did not produce communalities.;
            %abort cancel;
        %end;
        %if &missing_communality_count > 0 %then %do;
            %put ERROR: Unrotated PROC FACTOR returned missing communalities; review singularity or convergence warnings.;
            %abort cancel;
        %end;

        %let low_communal_vars=;
        proc sql noprint;
            select _NAME_ into :low_communal_vars separated by ' '
            from communalities
            where COMMUNAL < &communalcutoff;
        quit;

        data communalities_dropped;
            set communalities;
            if COMMUNAL < &communalcutoff;
            rename _NAME_=feature;
        run;

        %if %superq(low_communal_vars) ne %then %do;
            data tmda_model_input;
                set tmda_factor_source;
                drop &low_communal_vars;
            run;
        %end;
        %else %do;
            data tmda_model_input;
                set tmda_factor_source;
            run;
            %put NOTE: No features fell below the communality cutoff &communalcutoff.;
        %end;

        proc means data=tmda_model_input n mean std min max;
            var _numeric_;
            output out=tmda_feature_statistics(drop=_TYPE_ _FREQ_)
                n= mean= std= min= max= / autoname;
        run;

        %if %upcase(&tmda_mode) = FULL %then %do;
            proc sql noprint;
                select count(*) into :feature_count trimmed
                from dictionary.columns
                where libname='WORK' and memname='TMDA_MODEL_INPUT'
                    and type='num';
            quit;
            %if &feature_count <= &extractfactors %then %do;
                %put ERROR: extractfactors must be lower than the number of retained features (&feature_count).;
                %abort cancel;
            %end;

            %let retained_vars=;
            proc sql noprint;
                select name into :retained_vars separated by ' '
                from dictionary.columns
                where libname='WORK' and memname='TMDA_MODEL_INPUT'
                    and type='num';
            quit;

            /* =============================================================
               SECTION 5 — INITIAL ROTATED ANALYSIS AND SELECTION PLACEHOLDER
               This preliminary Promax run mirrors the reference. Its
               post-communality feature-selection placeholder adds no further
               variable filter before the final rotated analysis.
               ============================================================= */
            proc factor data=tmda_model_input
                    outstat=tmda_preliminary_rotated_out
                method=principal scree msa mineigen=0 priors=smc
                nfactors=&extractfactors rotate=promax heywood;
                var &retained_vars;
            run;
            quit;

            %if &syserr > 4 %then %do;
                %put ERROR: Preliminary Promax PROC FACTOR failed with SYSERR=&syserr..;
                %abort cancel;
            %end;
            %if %sysfunc(exist(work.tmda_preliminary_rotated_out)) = 0 %then %do;
                %put ERROR: Preliminary Promax analysis did not create OUTSTAT.;
                %abort cancel;
            %end;

            data tmda_preliminary_pattern;
                set tmda_preliminary_rotated_out(
                    where=(upcase(_TYPE_)='PATTERN'));
            run;
            proc sql noprint;
                select count(*) into :preliminary_pattern_count trimmed
                from tmda_preliminary_pattern;
            quit;
            %if &preliminary_pattern_count ne &extractfactors %then %do;
                %put ERROR: Preliminary Promax analysis returned &preliminary_pattern_count pattern rows; expected &extractfactors.;
                %abort cancel;
            %end;

            /* =============================================================
               SECTION 6 — FINAL ROTATED FACTOR ANALYSIS AND LOADINGS
               Pattern loadings from this second reference-style Promax run
               drive the interpretation tables and signed-sum scores.
               ============================================================= */
            proc factor data=tmda_model_input outstat=tmda_rotated_out
                method=principal scree msa mineigen=0 priors=smc
                nfactors=&extractfactors rotate=promax heywood;
                var &retained_vars;
            run;
            quit;

            %if &syserr > 4 %then %do;
                %put ERROR: Final Promax PROC FACTOR failed with SYSERR=&syserr..;
                %abort cancel;
            %end;

            %if %sysfunc(exist(work.tmda_rotated_out)) = 0 %then %do;
                %put ERROR: Promax PROC FACTOR did not create its OUTSTAT dataset.;
                %abort cancel;
            %end;

            data tmda_pattern_out;
                set tmda_rotated_out(where=(upcase(_TYPE_)='PATTERN'));
            run;

            proc sql noprint;
                select count(*) into :pattern_count trimmed from tmda_pattern_out;
            quit;
            %if &pattern_count ne &extractfactors %then %do;
                %put ERROR: Promax analysis returned &pattern_count pattern rows; expected &extractfactors.;
                %abort cancel;
            %end;

            proc transpose data=tmda_pattern_out out=pattern_loadings;
                id _NAME_;
            run;

            data _tmda_missing_pattern;
                set pattern_loadings;
                array factor_loading {*} factor1-factor&extractfactors;
                do factor_index=1 to dim(factor_loading);
                    if missing(factor_loading[factor_index]) then output;
                end;
                keep _NAME_;
            run;
            proc sql noprint;
                select count(*) into :missing_pattern_count trimmed
                from _tmda_missing_pattern;
            quit;
            %if &missing_pattern_count > 0 %then %do;
                %put ERROR: Promax returned missing pattern loadings; review singularity or convergence warnings.;
                %abort cancel;
            %end;

            data loadings_long;
                set pattern_loadings;
                length factor $8;
                array factor_loading {*} factor1-factor&extractfactors;
                do factor_index=1 to dim(factor_loading);
                    factor=cats('f',put(factor_index,best.));
                    loading=factor_loading[factor_index];
                    output;
                end;
                keep _NAME_ factor loading;
                rename _NAME_=feature;
            run;

            /* A tied strongest loading is left unassigned; this prevents
               arbitrary factor assignment. Negative primary loadings carry
               a -1 weight in the signed z-score sum. */
            data primary_loadings;
                set pattern_loadings;
                length factor $8 selection_status $16;
                array factor_loading {*} factor1-factor&extractfactors;
                max_abs_loading=-1;
                max_factor=.;
                maximum_count=0;
                selected=0;
                do factor_index=1 to dim(factor_loading);
                    if not missing(factor_loading[factor_index]) then do;
                        if abs(factor_loading[factor_index]) > max_abs_loading then do;
                            max_abs_loading=abs(factor_loading[factor_index]);
                            max_factor=factor_index;
                            maximum_count=1;
                        end;
                        else if abs(factor_loading[factor_index]) = max_abs_loading then
                            maximum_count+1;
                    end;
                end;
                factor='';
                pole=.;
                primary_loading=.;
                if max_abs_loading < 0 then selection_status='missing';
                else if maximum_count > 1 and max_abs_loading >= &minloading then
                    selection_status='tied';
                else if max_abs_loading < &minloading then
                    selection_status='below_cutoff';
                else do;
                    factor=cats('f',put(max_factor,best.));
                    primary_loading=factor_loading[max_factor];
                    pole=sign(primary_loading);
                    selected=1;
                    selection_status='selected';
                end;
                keep _NAME_ factor primary_loading max_abs_loading pole selected selection_status;
                rename _NAME_=feature;
            run;

            data selected_loadings;
                set primary_loadings;
                if selected=1;
            run;

            /* =============================================================
               SECTION 6 — SPANISH FEATURE LABELS AND LOADING TABLES
               ============================================================= */
            proc format library=work;
                value $featurelabels
                    "V001" = "Artículos definidos"
                    "V002" = "Artículos indefinidos"
                    "V003" = "Artículo neutro"
                    "V004" = "Contracciones"
                    "V005" = "Determinantes demostrativos"
                    "V006" = "Determinantes posesivos"
                    "V007" = "Determinantes indefinidos"
                    "V008_1" = "Numerales cardinales"
                    "V008_2" = "Numerales ordinales"
                    "V008_3" = "Numerales multiplicativos"
                    "V008_4" = "Numerales partitivos o fraccionarios"
                    "V009" = "Determinantes interrogativos y exclamativos"
                    "V010" = "Pronombres personales tónicos"
                    "V011" = "Pronombres de complemento directo"
                    "V012" = "Pronombres de complemento indirecto"
                    "V013" = "Pronombres reflexivos"
                    "V014" = "Pronombres posesivos"
                    "V015" = "Pronombres demostrativos"
                    "V016" = "Pronombres indefinidos"
                    "V017" = "Pronombres relativos"
                    "V018" = "Pronombres interrogativos y exclamativos"
                    "V019" = "Formas pronominales neutras"
                    "V020" = "Sustantivos propios"
                    "V021" = "Sustantivos comunes"
                    "V022" = "Sustantivos abstractos"
                    "V023" = "Sustantivos animados"
                    "V024" = "Sustantivos colectivos"
                    "V025" = "Sustantivos de cantidad"
                    "V026" = "Sustantivos cognitivos"
                    "V027" = "Sustantivos de proceso"
                    "V028" = "Sustantivos técnicos"
                    "V029" = "Nominalizaciones"
                    "V030" = "Adjetivos calificativos atributivos"
                    "V031" = "Adjetivos calificativos predicativos"
                    "V032" = "Adjetivos relacionales"
                    "V033" = "Adjetivos evaluativos"
                    "V034" = "Adjetivos de tamaño"
                    "V035" = "Adjetivos de edad y tiempo"
                    "V036" = "Adjetivos de color"
                    "V037" = "Adjetivos de nacionalidad"
                    "V038" = "Verbos léxicos"
                    "V039" = "Verbos auxiliares"
                    "V040" = "Verbos copulativos"
                    "V041" = "Verbos de comunicación"
                    "V042" = "Verbos cognitivos"
                    "V043" = "Verbos de percepción"
                    "V044" = "Verbos de movimiento"
                    "V045" = "Verbos causativos"
                    "V046" = "Verbos existenciales"
                    "V047" = "Verbos aspectuales"
                    "V048" = "Verbos modales perifrásticos"
                    "V049" = "Presente"
                    "V050" = "Pretérito perfecto compuesto"
                    "V051" = "Pretérito perfecto simple"
                    "V052" = "Pretérito imperfecto"
                    "V053" = "Pluscuamperfecto"
                    "V054" = "Futuro"
                    "V055" = "Condicional"
                    "V056_1" = "Imperativo afirmativo"
                    "V056_2" = "Imperativo negativo"
                    "V057" = "Presente de subjuntivo"
                    "V058" = "Subjuntivo pasado"
                    "V059" = "Perífrasis progresivas"
                    "V060" = "Perífrasis incoativas"
                    "V061" = "Perífrasis terminativas"
                    "V062" = "Pasiva perifrástica"
                    "V063" = "Pasiva refleja"
                    "V064" = "Adverbios de tiempo"
                    "V065" = "Adverbios de lugar"
                    "V066" = "Adverbios de modo"
                    "V067" = "Adverbios de cantidad"
                    "V068" = "Adverbios de afirmación"
                    "V069" = "Adverbios de negación"
                    "V070" = "Adverbios de duda"
                    "V071" = "Adverbios focalizadores"
                    "V072" = "Adverbios intensificadores"
                    "V073" = "Preposiciones"
                    "V074" = "Locuciones preposicionales"
                    "V075" = "Conjunciones coordinantes copulativas"
                    "V076" = "Conjunciones coordinantes disyuntivas"
                    "V077" = "Conjunciones coordinantes adversativas"
                    "V078" = "Conjunciones subordinantes causales"
                    "V079" = "Conjunciones subordinantes condicionales"
                    "V080" = "Conjunciones subordinantes concesivas"
                    "V081" = "Conjunciones subordinantes temporales"
                    "V082" = "Conjunciones subordinantes consecutivas"
                    "V083" = "Conjunciones subordinantes finales"
                    "V084" = "Oraciones relativas"
                    "V085" = "Oraciones completivas con que"
                    "V086" = "Oraciones interrogativas indirectas"
                    "V087" = "Oraciones de infinitivo"
                    "V088" = "Oraciones de gerundio"
                    "V089" = "Oraciones de participio"
                    "V090" = "Oraciones impersonales"
                    "V091" = "Construcciones con se"
                    "V092" = "Elipsis"
                    "V093" = "Marcadores de apertura"
                    "V094" = "Marcadores de reformulación"
                    "V095" = "Marcadores de consecuencia"
                    "V096" = "Marcadores de acuerdo"
                    "V097" = "Marcadores apelativos"
                    "V098" = "Marcadores de cierre"
                    "V099" = "Interjecciones"
                    "V100" = "Vocativos"
                    "V101" = "Muletillas"
                    "V102" = "Hesitaciones"
                    "V103" = "Repeticiones"
                    "V104" = "Reformulaciones"
                    "V105" = "Risas"
                    "V106" = "Solapamientos"
                    "V107" = "Preguntas de confirmación"
                    "V108" = "Pronombres relativos precedidos de preposición"
                    "V109" = "Cuantificadores pronominales o determinativos"
                    "V110" = "Pronombres personales en posición de sujeto"
                    "V111" = "Pronombres de primera persona en posición de sujeto"
                    "V112" = "Pronombres de segunda persona en posición de sujeto"
                    "V113" = "Pronombres de tercera persona en posición de sujeto"
                    "V114" = "Sustantivos concretos"
                    "V115" = "Sustantivos de lugar"
                    "V116" = "Sustantivos institucionales"
                    "V117" = "Sustantivos en posición de sujeto"
                    "V118" = "Nominalizaciones en posición de sujeto"
                    "V119" = "Adjetivos atributivos prenominales"
                    "V120" = "Adjetivos atributivos posnominales"
                    "V121" = "Adjetivos superlativos"
                    "V122" = "Adjetivos temáticos"
                    "V123" = "Adjetivos no evaluativos"
                    "V124" = "Verbos de acción o actividad"
                    "V125" = "Verbos de ocurrencia"
                    "V126" = "Verbos de facilitación"
                    "V127" = "Verbos privados o mentales"
                    "V128" = "Verbos públicos"
                    "V129" = "Verbos persuasivos o suasivos"
                    "V130" = "Verbos de deseo o volición"
                    "V131" = "Verbos de probabilidad o apariencia"
                    "V132" = "Modales de posibilidad"
                    "V133" = "Modales de obligación"
                    "V134" = "Modales de necesidad"
                    "V135" = "Modales de capacidad"
                    "V136" = "Modales de evidencialidad o apariencia"
                    "V137" = "Futuro perifrástico"
                    "V138" = "Formas verbales de infinitivo"
                    "V139" = "Formas verbales de gerundio"
                    "V140" = "Formas verbales de participio"
                    "V141" = "Modo indicativo"
                    "V142" = "Pasiva perifrástica con agente"
                    "V143" = "Pasiva perifrástica sin agente"
                    "V144" = "Auxiliares separados del verbo por adverbio"
                    "V145" = "Adverbios actitudinales"
                    "V146" = "Adverbios y locuciones de certeza o factualidad"
                    "V147" = "Adverbios y expresiones de mitigación"
                    "V148" = "Adverbio de negación no"
                    "V149" = "Expresiones negativas excepto no"
                    "V150" = "Adverbios y expresiones de probabilidad"
                    "V151" = "Adverbios y expresiones evidenciales o no factuales"
                    "V152" = "Adverbios y expresiones atenuadoras"
                    "V153" = "Adverbios y expresiones enfatizadoras"
                    "V154" = "Adverbios comparativos"
                    "V155" = "Locuciones adverbiales"
                    "V156" = "Preposiciones simples"
                    "V157" = "Regencia o preposición variable o no estándar"
                    "V158" = "Conjunciones y expresiones comparativas"
                    "V159" = "Conjunciones completivas"
                    "V160" = "Conectores conclusivos"
                    "V161" = "Coordinación de constituyentes"
                    "V162" = "Coordinación de oraciones"
                    "V163" = "Conjunciones y expresiones conformativas"
                    "V164" = "Conjunciones y expresiones proporcionales"
                    "V165" = "Oraciones sin verbo o elípticas"
                    "V166" = "Elipsis de sujeto o sujeto tácito"
                    "V167" = "Elipsis de otros constituyentes"
                    "V168" = "Tópico-comentario o desplazamiento a la izquierda"
                    "V169" = "Relativas resumptivas"
                    "V170" = "Orden no canónico de constituyentes"
                    "V171" = "Interrogativas directas con elemento interrogativo"
                    "V172" = "Interrogativas directas polares"
                    "V173" = "Relativas con hueco de sujeto"
                    "V174" = "Relativas con hueco de objeto"
                    "V175" = "Relativas con preposición"
                    "V176" = "Participios posnominales reducidos"
                    "V177" = "Omisión de que en completivas"
                    "V178" = "Completivas con que regidas por verbo de comunicación"
                    "V179" = "Completivas con que regidas por verbo cognitivo o mental"
                    "V180" = "Completivas con que regidas por verbo de deseo o volición"
                    "V181" = "Completivas con que regidas por verbo de probabilidad o apariencia"
                    "V182" = "Completivas con que regidas por adjetivo evaluativo"
                    "V183" = "Completivas con que regidas por adjetivo de certeza"
                    "V184" = "Completivas con que regidas por adjetivo de probabilidad"
                    "V185" = "Completivas con que regidas por sustantivo factual"
                    "V186" = "Completivas con que regidas por sustantivo no factual"
                    "V187" = "Completivas con que regidas por sustantivo de actitud"
                    "V188" = "Completivas con que regidas por sustantivo de probabilidad"
                    "V189" = "Completivas con que en indicativo"
                    "V190" = "Completivas con que en subjuntivo"
                    "V191" = "Construcciones con que introducidas por expresión adverbial"
                    "V192" = "Subordinadas con que introducidas por preposición"
                    "V193" = "Infinitivo regido por verbo de deseo o volición"
                    "V194" = "Infinitivo regido por verbo cognitivo o mental"
                    "V195" = "Infinitivo regido por verbo causativo"
                    "V196" = "Infinitivo regido por verbo modal o semimodal"
                    "V197" = "Infinitivo regido por verbo de probabilidad o apariencia"
                    "V198" = "Infinitivo regido por adjetivo evaluativo"
                    "V199" = "Infinitivo regido por adjetivo de facilidad o dificultad"
                    "V200" = "Infinitivo regido por adjetivo de certeza o probabilidad"
                    "V201" = "Infinitivo regido por adjetivo actitudinal o afectivo"
                    "V202" = "Infinitivo regido por sustantivo"
                    "V203" = "Infinitivo introducido por preposición"
                    "V204" = "Infinitivo regido por sustantivo factual o no factual"
                    "V205" = "Infinitivo regido por sustantivo de actitud"
                    "V206" = "Proclisis"
                    "V207" = "Enclisis"
                    "V208" = "Combinaciones de clíticos"
                    "V209" = "Formas no estándar de concordancia"
                    "V210" = "Formas no estándar de regencia o complemento verbal"
                    "V211" = "Construcciones de oralidad informal"
                    "V212" = "Abreviaciones y formas reducidas"
                    "V213" = "Grafías expresivas o alargadas"
                    "V214" = "Jerga y expresiones evaluativas"
                    "V215" = "Préstamos y términos de redes sociales"
                    "V216" = "Expresiones evaluativas recientes"
                    "V217" = "Hashtags y marcadores de tema digital"
                    "V218" = "Emojis y emoticonos discursivos o evaluativos"
                    "V219" = "Sufijos y formaciones productivas"
                    "V220" = "Alternancia de código"
                    "V221" = "Marcadores de oralidad en escritura digital"
                    "V222" = "Expresiones digitales multimodales o performativas"
                    "V223" = "Partículas discursivas o conversacionales"
                    "V900" = "Agregado: artículos"
                    "V901" = "Agregado: pronombres"
                    "V902" = "Agregado: sustantivos"
                    "V903" = "Agregado: adjetivos"
                    "V904" = "Agregado: verbos"
                    "V905" = "Agregado: adverbios"
                    "V906" = "Agregado: preposiciones"
                    "V907" = "Agregado: conjunciones"
                    "V908" = "Agregado: pasivas"
                    "V909" = "Agregado: relativas"
                    "V910" = "Agregado: marcadores discursivos"
                    "V911" = "Agregado: rasgos conversacionales"
                    "V912" = "Agregado: rasgos digitales"
                    "V913" = "Agregado: oraciones con que"
                    "V914" = "Agregado: oraciones de infinitivo"
                    "V915" = "Agregado: oraciones de posicionamiento"
                    "V916" = "Agregado: modales"
                    "V917" = "Agregado: adverbios de posicionamiento y grado"
                    "V918" = "Agregado: formas verbales no finitas"
                    "V919" = "Fenómenos variables del español"
                ;
            run;

            data tmda_primary_loadings_labelled;
                set primary_loadings;
                length feature_label $120 pole_label $8;
                feature_label=put(upcase(feature), $featurelabels.);
                if pole=1 then pole_label='positive';
                else if pole=-1 then pole_label='negative';
            run;

            proc sql noprint;
                select count(*) into :missing_feature_labels trimmed
                from tmda_primary_loadings_labelled
                where missing(feature_label);
            quit;
            %if &missing_feature_labels > 0 %then %do;
                %put ERROR: Spanish labels are missing for &missing_feature_labels primary features.;
                %abort cancel;
            %end;

            data _tmda_primary_by_feature;
                set primary_loadings(keep=feature factor selection_status max_abs_loading);
                rename factor=primary_factor;
            run;
            proc sort data=loadings_long;
                by feature;
            run;
            proc sort data=_tmda_primary_by_feature;
                by feature;
            run;

            /* Secondary and tied loadings are kept for interpretation only;
               the score weights continue to use selected primary loadings. */
            data loadtable_for_interpretation;
                merge loadings_long(in=in_loading)
                    _tmda_primary_by_feature;
                by feature;
                if in_loading and abs(loading) >= &minloading;
                length feature_label $120 loading_role $12 pole_label $8;
                feature_label=put(upcase(feature), $featurelabels.);
                pole=sign(loading);
                if selection_status='tied' and abs(loading)=max_abs_loading then
                    loading_role='tied';
                else if selection_status='selected' and factor=primary_factor then
                    loading_role='primary';
                else loading_role='secondary';
                if pole=1 then pole_label='positive';
                else if pole=-1 then pole_label='negative';
                keep feature feature_label factor loading pole pole_label
                    loading_role selection_status;
            run;

            proc sql noprint;
                select count(*) into :missing_feature_labels trimmed
                from loadtable_for_interpretation
                where missing(feature_label);
            quit;
            %if &missing_feature_labels > 0 %then %do;
                %put ERROR: Spanish labels are missing for &missing_feature_labels interpretation rows.;
                %abort cancel;
            %end;

            data _tmda_interpretation_sorted;
                set loadtable_for_interpretation;
                abs_loading=abs(loading);
            run;
            proc sort data=tmda_primary_loadings_labelled;
                by factor descending pole descending max_abs_loading;
            run;
            proc sort data=_tmda_interpretation_sorted;
                by factor descending pole descending abs_loading;
            run;

            proc print data=tmda_primary_loadings_labelled noobs label;
                where selected=1;
                by factor;
                var pole_label feature feature_label primary_loading;
                label pole_label='Pole' feature='Feature code'
                    feature_label='Feature' primary_loading='Primary loading';
                title "Primary loadings by factor and pole (|loading| >= &minloading)";
            run;
            proc print data=_tmda_interpretation_sorted noobs label;
                by factor;
                var pole_label loading_role feature feature_label loading;
                label pole_label='Pole' loading_role='Loading role'
                    feature='Feature code' feature_label='Feature'
                    loading='Pattern loading';
                title "Primary, tied and secondary interpretation loadings";
            run;
            title;

            data _tmda_factor_list;
                length factor $8;
                do factor_number=1 to &extractfactors;
                    factor=cats('f',put(factor_number,best.));
                    output;
                end;
                keep factor;
            run;

            proc sql;
                create table factor_coverage as
                select f.factor, count(s.feature) as selected_feature_count
                from _tmda_factor_list as f
                left join selected_loadings as s on f.factor=s.factor
                group by f.factor
                order by f.factor;
            quit;

            proc freq data=primary_loadings;
                tables selection_status / missing;
            run;
            proc print data=factor_coverage;
                title "Primary-loading coverage by TMDA factor";
            run;
            title;

            proc sql noprint;
                select count(*) into :selected_loading_count trimmed
                    from selected_loadings;
                select factor into :populated_factors separated by ' '
                    from factor_coverage where selected_feature_count > 0;
            quit;

            /* Keep group and document metadata unchanged while standardising
               exactly the variables retained for the final factor solution. */
            /* =============================================================
               SECTION 7 — SCORING
               ============================================================= */
            data tmda_score_source;
                set tmda_base_corpus;
                drop v900-v919 &zero_vars &low_communal_vars;
            run;

            proc stdize data=tmda_score_source method=std
                out=tmda_standardised outstat=tmda_standardisation_stats;
                var &retained_vars;
            run;

            %if &selected_loading_count > 0 %then %do;
                proc sort data=selected_loadings out=_tmda_selected_sorted;
                    by factor;
                run;

                proc transpose data=_tmda_selected_sorted
                    out=score_weights(drop=_NAME_);
                    by factor;
                    id feature;
                    var pole;
                run;

                data score_weights;
                    set score_weights;
                    length _TYPE_ $8 _NAME_ $8;
                    _TYPE_='SCORE';
                    _NAME_=factor;
                    drop factor;
                run;

                proc score data=tmda_standardised score=score_weights
                    out=_tmda_scores_raw;
                    var &retained_vars;
                run;

                data tmda_scores;
                    set _tmda_scores_raw;
                    %do factor_index=1 %to &extractfactors;
                        %if %sysfunc(indexw(%superq(populated_factors),f&factor_index)) = 0 %then %do;
                            f&factor_index=.;
                        %end;
                    %end;
                run;
            %end;
            %else %do;
                %put WARNING: No features meet the primary-loading cutoff; all factor scores will be missing.;
                data tmda_scores;
                    set tmda_standardised;
                    %do factor_index=1 %to &extractfactors;
                        f&factor_index=.;
                    %end;
                run;
                data score_weights;
                    length _TYPE_ $8 _NAME_ $8;
                    stop;
                run;
            %end;

            data scores_only;
                set tmda_scores;
                keep filename subcorpus wcount f1-f&extractfactors;
            run;

            proc sql noprint;
                select count(*) into :score_count trimmed from tmda_scores;
            quit;
            %if &score_count ne &model_count %then %do;
                %put ERROR: Score row count (&score_count) does not match usable base rows (&model_count).;
                %abort cancel;
            %end;

            /* =============================================================
               SECTION 8 — OUTLIER IDENTIFICATION FOR DIAGNOSTIC INSPECTION
               Outliers are flagged by factor with the reference IQR rule;
               they remain in scores and in all subsequent visualisations.
               Document identity uses both group and filename.
               ============================================================= */
            data tmda_outliers_long;
                length subcorpus $16 filename $256 factor $8;
                length score lower_fence upper_fence 8;
                stop;
            run;

            %do outlier_index=1 %to &extractfactors;
                %if %sysfunc(indexw(%superq(populated_factors),f&outlier_index)) > 0 %then %do;
                    proc univariate data=tmda_scores noprint;
                        var f&outlier_index;
                        output out=_tmda_iqr_f&outlier_index
                            q1=q1 q3=q3 qrange=iqr;
                    run;

                    proc sql noprint;
                        select count(*) into :valid_fence_count trimmed
                        from _tmda_iqr_f&outlier_index
                        where not missing(q1) and not missing(q3) and
                            not missing(iqr);
                    quit;

                    %if &valid_fence_count > 0 %then %do;
                        proc sql noprint;
                            select q1 - &multipl * iqr,
                                q3 + &multipl * iqr
                            into :lower_fence trimmed, :upper_fence trimmed
                            from _tmda_iqr_f&outlier_index
                            where not missing(q1) and not missing(q3) and
                                not missing(iqr);
                        quit;

                        data _tmda_outliers_f&outlier_index;
                            length factor $8;
                            set tmda_scores;
                            factor=cats('f',put(&outlier_index,best.));
                            score=f&outlier_index;
                            lower_fence=&lower_fence;
                            upper_fence=&upper_fence;
                            if not missing(score) and
                                (score < lower_fence or score > upper_fence);
                            keep subcorpus filename factor score
                                lower_fence upper_fence;
                        run;
                    %end;
                    %else %do;
                        data _tmda_outliers_f&outlier_index;
                            length factor $8;
                            set tmda_scores;
                            factor=cats('f',put(&outlier_index,best.));
                            score=f&outlier_index;
                            lower_fence=.;
                            upper_fence=.;
                            if 0;
                            keep subcorpus filename factor score
                                lower_fence upper_fence;
                        run;
                    %end;

                    proc append base=tmda_outliers_long
                        data=_tmda_outliers_f&outlier_index force;
                    run;
                %end;
            %end;

            proc sort data=tmda_outliers_long(
                    keep=subcorpus filename)
                out=tmda_outlier_documents nodupkey;
                by subcorpus filename;
            run;

            proc sql;
                title "IQR outlier diagnostics (records retained in scores)";
                select count(*) as factor_outlier_records
                    from tmda_outliers_long;
                select count(*) as unique_outlier_documents
                    from tmda_outlier_documents;
            quit;
            title;

            /* =============================================================
               SECTION 9 — CORPUS-WIDE FACTOR BOXPLOTS
               Results show the full scored base corpus, grouped by the two
               subcorpora; flagged outliers are not removed.
               ============================================================= */
            ods graphics on;
            %do outlier_index=1 %to &extractfactors;
                %if %sysfunc(indexw(%superq(populated_factors),f&outlier_index)) > 0 %then %do;
                    title "Corpus-wide factor f&outlier_index scores by subcorpus";
                    proc sgplot data=tmda_scores;
                        vbox f&outlier_index / category=subcorpus;
                        xaxis label="Subcorpus";
                        yaxis label="Factor &outlier_index score";
                    run;
                %end;
            %end;
            title;

            /* Optional CSV exports are guarded as a batch: if any destination
               already exists, none of the files are overwritten. */
            %if %upcase(&export_results)=Y %then %do;
                %if %sysfunc(fileexist("&export_dir./tmda_zero_denominator_rows.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_zero_variance_dropped.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_communalities.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_communalities_dropped.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_feature_statistics.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_unrotated_outstat.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_preliminary_outstat.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_pattern_loadings.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_primary_loadings.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_loadtable_for_interpretation.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_factor_coverage.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_standardisation_stats.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_score_weights.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_scores.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_outliers_long.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_outlier_documents.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_scores_only.csv")) %then %do;
                    %put ERROR: At least one TMDA export file already exists in &export_dir.;
                    %abort cancel;
                %end;

                proc export data=zero_denominator_rows dbms=csv
                    outfile="&export_dir./tmda_zero_denominator_rows.csv";
                run;
                proc export data=zero_variance_dropped dbms=csv
                    outfile="&export_dir./tmda_zero_variance_dropped.csv";
                run;
                proc export data=communalities dbms=csv
                    outfile="&export_dir./tmda_communalities.csv";
                run;
                proc export data=communalities_dropped dbms=csv
                    outfile="&export_dir./tmda_communalities_dropped.csv";
                run;
                proc export data=tmda_feature_statistics dbms=csv
                    outfile="&export_dir./tmda_feature_statistics.csv";
                run;
                proc export data=tmda_unrotated_out dbms=csv
                    outfile="&export_dir./tmda_unrotated_outstat.csv";
                run;
                proc export data=tmda_preliminary_rotated_out dbms=csv
                    outfile="&export_dir./tmda_preliminary_outstat.csv";
                run;
                proc export data=pattern_loadings dbms=csv
                    outfile="&export_dir./tmda_pattern_loadings.csv";
                run;
                proc export data=tmda_primary_loadings_labelled dbms=csv
                    outfile="&export_dir./tmda_primary_loadings.csv";
                run;
                proc export data=loadtable_for_interpretation dbms=csv
                    outfile="&export_dir./tmda_loadtable_for_interpretation.csv";
                run;
                proc export data=factor_coverage dbms=csv
                    outfile="&export_dir./tmda_factor_coverage.csv";
                run;
                proc export data=tmda_standardisation_stats dbms=csv
                    outfile="&export_dir./tmda_standardisation_stats.csv";
                run;
                proc export data=score_weights dbms=csv
                    outfile="&export_dir./tmda_score_weights.csv";
                run;
                proc export data=tmda_scores dbms=csv
                    outfile="&export_dir./tmda_scores.csv";
                run;
                proc export data=tmda_outliers_long dbms=csv
                    outfile="&export_dir./tmda_outliers_long.csv";
                run;
                proc export data=tmda_outlier_documents dbms=csv
                    outfile="&export_dir./tmda_outlier_documents.csv";
                run;
                proc export data=scores_only dbms=csv
                    outfile="&export_dir./tmda_scores_only.csv";
                run;
            %end;
            %else %do;
                %put NOTE: TMDA results remain in WORK; set export_results=Y to export CSVs.;
            %end;
        %end;
        %else %do;
            %put NOTE: DIAGNOSTICS mode completed the unrotated analysis only; Promax and scoring were not run.;
        %end;
    %end;
    %if %upcase(&tmda_mode) = OFF %then
        %put NOTE: TMDA_MODE=OFF; only matrix ingestion and group preparation were run.;
%mend run_tmda;

%run_tmda;

title;