/* =====================================================================
   Phase 2, Section 4 — Spanish DFM ingestion and base-corpus TMDA

   Imports the three Spanish TSV matrices, checks their schema and labels,
   and prepares separate and combined WORK datasets. The TMDA estimates its
   dimensions from didactic_1 and spontaneous only; didactic_2 is retained
   unchanged for the later additive analysis. Results remain in WORK unless
   explicitly exported. Each run clears its own prior TMDA tables in WORK;
   it does not archive or delete source or export files.
   ===================================================================== */

/* Set this to the project directory in your SAS OnDemand home. */
%let project_root = /home/u63529080/cl_st1_ph2_adilson;
%let input_dir = &project_root;

/* TMDA controls. FULL runs extraction, rotation and scoring; DIAGNOSTICS
   stops after the unrotated scree/communality analysis; OFF imports only. */
%let tmda_mode = FULL;
%let extractfactors = 9;
%let max_unrotated_factors = 100;
%let minloading = .3;
%let communalcutoff = .15;
%let export_results = N;
%let export_dir = &project_root;

options validvarname=any;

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
        communality_count missing_communality_count pattern_count
        missing_pattern_count low_communal_vars zero_vars
        retained_vars selected_loading_count populated_factors
        zero_base_count score_count bad_base_group_count
        bad_model_denominator_count didactic2_count didactic2_combined_count
        forbidden_factor_fields factor_index existing_tmda_tables;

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
            'TMDA_FEATURE_STATISTICS', 'TMDA_ROTATED_OUT',
            'TMDA_PATTERN_OUT', 'PATTERN_LOADINGS',
            '_TMDA_MISSING_PATTERN', 'LOADINGS_LONG',
            'PRIMARY_LOADINGS', 'SELECTED_LOADINGS',
            '_TMDA_FACTOR_LIST', 'FACTOR_COVERAGE',
            '_TMDA_SELECTED_SORTED', 'TMDA_SCORE_SOURCE',
            'TMDA_STANDARDISED', 'TMDA_STANDARDISATION_STATS',
            'SCORE_WEIGHTS', '_TMDA_SCORES_RAW', 'TMDA_SCORES',
            'SCORES_ONLY'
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
        %put NOTE: Unrotated principal-factor diagnostics will consider up to &scree_factor_count factors.;

        /* Retain the reference's unrotated principal-factor analysis with
           SMC priors. OUTSTAT remains available in WORK for review. */
        proc factor data=tmda_factor_source outstat=tmda_unrotated_out
            method=principal scree mineigen=0
            nfactors=&scree_factor_count priors=smc heywood;
            var _numeric_;
        run;
        quit;

        %if %sysfunc(exist(work.tmda_unrotated_out)) = 0 %then %do;
            %put ERROR: Unrotated PROC FACTOR did not create its OUTSTAT dataset.;
            %abort cancel;
        %end;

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

            /* Pattern loadings are used for primary-loading selection, as in
               the reference's oblique Promax workflow. */
            proc factor data=tmda_model_input outstat=tmda_rotated_out
                method=principal scree msa mineigen=0 priors=smc
                nfactors=&extractfactors rotate=promax heywood;
                var &retained_vars;
            run;
            quit;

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

            /* Optional CSV exports are guarded as a batch: if any destination
               already exists, none of the files are overwritten. */
            %if %upcase(&export_results)=Y %then %do;
                %if %sysfunc(fileexist("&export_dir./tmda_zero_denominator_rows.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_zero_variance_dropped.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_communalities.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_communalities_dropped.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_feature_statistics.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_unrotated_outstat.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_pattern_loadings.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_primary_loadings.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_factor_coverage.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_standardisation_stats.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_score_weights.csv")) or
                    %sysfunc(fileexist("&export_dir./tmda_scores.csv")) or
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
                proc export data=pattern_loadings dbms=csv
                    outfile="&export_dir./tmda_pattern_loadings.csv";
                run;
                proc export data=primary_loadings dbms=csv
                    outfile="&export_dir./tmda_primary_loadings.csv";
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