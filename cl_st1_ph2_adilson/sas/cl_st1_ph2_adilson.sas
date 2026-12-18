/* =====================================================================
   Phase 2, Section 4 — Spanish DFM ingestion (stage 1)

   Imports the three Spanish TSV matrices, checks their schema and labels,
   and prepares separate and combined WORK datasets. This stage does not
   run factor analysis, export data, archive files, or delete files.
   ===================================================================== */

/* Set this to the project directory in your SAS OnDemand home. */
%let project_root = /home/REPLACE_WITH_SAS_ONDEMAND_USERNAME/cl_st1_ph2_adilson;
%let input_dir = &project_root./sas;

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
    filename=spontaneous.tsv,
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

title;