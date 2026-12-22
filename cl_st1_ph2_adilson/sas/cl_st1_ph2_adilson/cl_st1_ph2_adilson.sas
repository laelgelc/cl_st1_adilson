/* ==========================================================================
   Traditional Multi-Dimensional Analysis
   ========================================================================== */

/* ==========================================================================
   SECTION 1: ENVIRONMENT SETUP AND MACROS
   ========================================================================== */

%let project = cl_st1_ph2_adilson ;
%let inputfolder = &project ;
%let referencefolder = &project._base_reference ;
%let myfolder = &project._additive_step3 ;
%let sasusername = u63529080 ;
%let whereisit = /home/&sasusername ;  /* Online */

/* Additive scoring must never write into the input or reference folders. */
%macro validate_output_folder_names;
    %if %upcase(&myfolder) = %upcase(&inputfolder) or
        %upcase(&myfolder) = %upcase(&referencefolder) %then %do;
        %put ERROR: The additive output folder must be separate from input and reference folders.;
        %abort cancel;
    %end;
%mend validate_output_folder_names;
%validate_output_folder_names;

%macro verify_directory(dirname=, label=);
    data _null_;
        rc=filename('verifdir', "&whereisit/&dirname");
        did=dopen('verifdir');
        if did=0 then do;
            put "ERROR: Create the &label directory &whereisit/&dirname before running this programme.";
            abort cancel;
        end;
        rc=dclose(did);
        rc=filename('verifdir');
    run;
%mend verify_directory;

%verify_directory(dirname=&inputfolder, label=input);
%verify_directory(dirname=&referencefolder, label=base-reference);
%verify_directory(dirname=&myfolder, label=additive-output);

libname gelc "&whereisit/&myfolder";

/* Files will NOT be saved to the folder above unless you put in 'gelc.' before every destination */
/* Otherwise files are going to the work library and not saved to the current folder */
/* This is needed to enable SGPLOT. Otherwise, SAS will throw up an error message */

options fmtsearch=(work library);
options validvarname=any;

/* Extraction & cutoff parameters */
/* NOTE: Section 6 currently contains loading-selection logic hard-coded
   for exactly 9 factors. If &extractfactors changes, revise Section 6. */
%let extractfactors = 5 ;
%let factorvars = f1-f&extractfactors ;
%let minloading = .3 ;
%let communalcutoff = .15 ;
%let score_tolerance = 0.00000005 ;

%macro validate_factor_count;
    %if &extractfactors ne 5 %then %do;
        %put ERROR: The additive reference exports contain the accepted five-factor solution.;
        %abort cancel;
    %end;
%mend validate_factor_count;
%validate_factor_count;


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
    %let infile = &whereisit/&inputfolder./&filename;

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

/* ==========================================================================
   SECTION 3: BASE CORPUS PREPARATION & INITIAL EXPORTS
   ========================================================================== */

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


/* Quick visual check of filenames */
ODS EXCLUDE NONE;
PROC PRINT DATA=base_corpus (FIRSTOBS=1 OBS=20);
    VAR filename;
RUN;

ODS EXCLUDE NONE;
PROC PRINT DATA=all_subcorpora (FIRSTOBS=1 OBS=20);
    VAR filename;
RUN;

/* Export initial corpus dataset */
PROC EXPORT
    DATA=WORK.base_corpus
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/base_corpus.csv"
    REPLACE;
RUN;

PROC EXPORT
    DATA=WORK.all_subcorpora
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/all_subcorpora.csv"
    REPLACE;
RUN;

/* --------------------------------------------------------------------------
   Summary-variable and metadata-variable handling

   The 9xx variables are aggregate/summary variables derived from specific
   variables in the tagset. In traditional MDA/factor analysis, allowing a
   summary variable to coexist with the specific variables from which it is
   computed can introduce artificial covariance, overweight a linguistic domain,
   and complicate interpretation.

   The variable wcount is retained in the full project dataset for descriptive
   corpus-size reporting, but it is excluded from factor extraction because it is
   document metadata rather than a linguistic feature count to be interpreted as
   a factor-loading variable.

   Therefore, for the primary TMDA model, wcount and all summary variables
   v900-v919 are excluded from factor extraction.
   -------------------------------------------------------------------------- */

DATA base_corpus_no_sum_v (
    DROP = wcount v900-v919
);
    SET base_corpus;
RUN;


/* --------------------------------------------------------------------------
   Remove zero-variance variables before factor analysis.

   PROC FACTOR requires a usable, non-singular correlation matrix. Variables with
   zero variance cannot be correlated meaningfully and may cause PROC FACTOR to
   stop with a singular-correlation-matrix error.

   In the current didactic_1 + spontaneous input, v062 (periphrastic passive)
   equals v142 (periphrastic passive with an agent) plus v143 (without an agent).
   Keeping the general feature alongside both subtype features creates an exact
   linear dependency. Retain v062 and drop v142 and v143 from factor extraction.

   These variables are removed before the unrotated analysis and before the
   communality cutoff is applied.
   -------------------------------------------------------------------------- */

ODS EXCLUDE ALL;

PROC MEANS DATA=base_corpus_no_sum_v NOPRINT;
    VAR _NUMERIC_;
    OUTPUT OUT=variance_check(DROP=_TYPE_ _FREQ_) STD=;
RUN;

ODS EXCLUDE NONE;

PROC TRANSPOSE DATA=variance_check OUT=variance_check_t;
RUN;

%let zerovar=;

PROC SQL NOPRINT;
    SELECT _NAME_ INTO :zerovar SEPARATED BY ' '
    FROM variance_check_t
    WHERE (COL1 = 0 OR MISSING(COL1))
        AND UPCASE(_NAME_) NOT IN ('V142', 'V143');
QUIT;

%put NOTE: Zero-variance variables to be dropped before factor analysis: &zerovar.;

%macro drop_zero_variance_vars;

    %if %superq(zerovar) ne %then %do;

        DATA base_corpus_factor_input;
            SET base_corpus_no_sum_v;
            DROP &zerovar v142 v143;
        RUN;

    %end;
    %else %do;

        DATA base_corpus_factor_input;
            SET base_corpus_no_sum_v;
            DROP v142 v143;
        RUN;

        %put NOTE: No zero-variance variables found.;

    %end;

%mend drop_zero_variance_vars;

%drop_zero_variance_vars;


/* Save zero-variance variables dropped before factor analysis */
DATA zero_variance_dropped;
    SET variance_check_t;
    IF (COL1 = 0 OR MISSING(COL1))
        AND UPCASE(_NAME_) NOT IN ('V142', 'V143');
RUN;

ODS EXCLUDE NONE;
PROC EXPORT
    DATA=WORK.zero_variance_dropped
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/zero_variance_dropped.csv"
    REPLACE;
RUN;
ODS EXCLUDE ALL;


/* Save the passive subtype features excluded from factor analysis */
DATA subtype_features_dropped;
    SET variance_check_t;
    IF UPCASE(_NAME_) IN ('V142', 'V143');
RUN;

ODS EXCLUDE NONE;
PROC EXPORT
    DATA=WORK.subtype_features_dropped
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/subtype_features_dropped.csv"
    REPLACE;
RUN;
ODS EXCLUDE ALL;


/* ==========================================================================
   SECTION 4: UNROTATED FACTOR ANALYSIS & COMMUNALITY CUTOFF
   ========================================================================== */

/* Unrotated Factor Analysis without metadata, summary, or zero-variance
   variables, before dropping low-communality variables.

   The input dataset base_corpus_factor_input excludes wcount, all 9xx summary
   variables (v900-v919), zero-variance variables, and passive subtype features
   v142 and v143. */
OPTIONS VALIDVARNAME=ANY;

ODS EXCLUDE NONE;
ods html file="&whereisit/&myfolder/unrotated.html";
ods trace on;

proc factor
OUTSTAT=fout
data=base_corpus_factor_input
method=principal scree
mineigen=0
nfactors=100
priors=smc
heywood;
var
_NUMERIC_ ;
run;
quit;

ods trace off;
ods html close;
ODS EXCLUDE ALL;


/*** Find low communalities ***/

data fout2;
    set fout (where=(_TYPE_="COMMUNAL"));
run;

proc transpose data=fout2 out=communal;
    id _TYPE_;
run;

/* Identify variables with communality below the cutoff.

   Robustness note:
   &names is explicitly initialized before PROC SQL. If no variables fall below
   the cutoff, &names remains empty. The macro below then creates
   base_corpus_no_low_c without issuing an empty DROP statement. */
%let names=;

proc sql noprint;
    select _name_ into :names separated by ' '
    from communal
    where communal < &communalcutoff ;
quit;


/* Drop low-communality variables only when such variables exist. */
%macro drop_low_communality_vars;

    %if %superq(names) ne %then %do;

        data base_corpus_no_low_c ;
            set base_corpus_factor_input ;
            drop &names;
        run;

    %end;
    %else %do;

        data base_corpus_no_low_c ;
            set base_corpus_factor_input ;
        run;

        %put NOTE: No variables had communalities below &communalcutoff..;
        %put NOTE: Dataset base_corpus_no_low_c created without dropping variables.;

    %end;

%mend drop_low_communality_vars;

%drop_low_communality_vars;


/* Save variables dropped because of low communality */
PROC SORT DATA=communal;
    BY _NAME_;
RUN;

data communal_dropped ;
    set communal ;
    if COMMUNAL < &communalcutoff ;
RUN;

ODS EXCLUDE NONE;
PROC EXPORT
  DATA=WORK.communal_dropped
  DBMS=CSV
  OUTFILE="&whereisit/&myfolder/communalities_dropped.csv"
  REPLACE;
RUN;
ODS EXCLUDE ALL;


/* Scree plot */
data fout2;
  set fout (where=(_TYPE_="EIGENVAL"));
run;

proc transpose data=fout2 out=fout3 (drop=_NAME_);
    id _TYPE_;
run;

data fout4 ;
    set fout3 ;
    factor = _n_;
    if factor <= 20 ;
run;

ODS EXCLUDE NONE;
ods listing gpath="&whereisit/&myfolder/";
ods graphics / imagename="scree" imagefmt=png;

title "Scree plot";
proc sgplot data=fout4 ;
    series x=factor y=EIGENVAL / datalabel=factor;
run;
title;

ODS EXCLUDE ALL;


/* ==========================================================================
   SECTION 5: INITIAL ROTATED FACTOR ANALYSIS & VAR SELECTION PLACEHOLDER
   ========================================================================== */

/* --------------------------------------------------------------------------
   Preliminary rotated factor analysis.

   This diagnostic rotated analysis uses the low-communality-filtered,
   summary-free, zero-variance-filtered dataset: base_corpus_no_low_c.

   Because rotate=promax requests an oblique rotation, the rotated factor
   pattern is read from _TYPE_="PATTERN".
   -------------------------------------------------------------------------- */

ODS EXCLUDE ALL;
OPTIONS VALIDVARNAME=ANY;

proc factor
OUTSTAT = rotated
data=base_corpus_no_low_c
method=principal
scree
msa
mineigen=0
priors=smc
nfactors= &extractfactors
rotate=promax
heywood;
var
_NUMERIC_ ;
run;
quit;
ods html close;


/* Preserve the preliminary rotated pattern for possible inspection or future
   variable-selection logic. */
OPTIONS VALIDVARNAME=ANY;

data rotated1;
  set rotated (where=(_TYPE_="PATTERN"));
run;

proc transpose data=rotated1 out=rotated2 ;
id _NAME_ ;
run;


/* --------------------------------------------------------------------------
   Variable-selection placeholder.

   For the current primary TMDA model, this step intentionally performs no
   additional selection beyond:
   1. removing metadata variable wcount;
   2. removing summary variables v900-v919;
   3. removing zero-variance variables; and
   4. removing variables below the communality cutoff.

   The dataset name base_corpus_sum_check is retained because later sections of
   the original TMDA pipeline refer to it.
   -------------------------------------------------------------------------- */

data base_corpus_sum_check ;
    set base_corpus_no_low_c ;
run;


/* ==========================================================================
   SECTION 6: FINAL ROTATED FACTOR ANALYSIS & LOADINGS TABLE
   ========================================================================== */

ODS EXCLUDE NONE;
ods html file="&whereisit/&myfolder/rotated.html";
ods trace on;

proc factor
OUTSTAT = rotatedfinal
data=base_corpus_sum_check
method=principal
scree
msa
mineigen=0
priors=smc
nfactors= &extractfactors
rotate=promax
heywood;
var
_NUMERIC_ ;
run;
quit;

ods trace off;
ods html close;
ODS EXCLUDE ALL;


/* Reformat OUTSTAT to obtain the promax-rotated factor pattern.

   Because rotate=promax is oblique, interpretation and scoring are based on
   _TYPE_="PATTERN", not _TYPE_="PREROTAT". */
OPTIONS VALIDVARNAME=ANY;

data rotated2;
  set rotatedfinal (where=(_TYPE_="PATTERN"));
run;

proc transpose data=rotated2 out=rotated2 ;
id _NAME_ ;
run;


/* Identify the primary loading for each variable.

   NOTE: This block is intentionally hard-coded for nine factors. */
OPTIONS VALIDVARNAME=ANY;

data rotated3;
   set rotated2;
      loaded = 0 ;

        if     abs(factor1) > abs(factor2)
           AND abs(factor1) > abs(factor3)
           AND abs(factor1) > abs(factor4)
           AND abs(factor1) > abs(factor5)
           AND abs(factor1) > abs(factor6)
           AND abs(factor1) > abs(factor7)
           AND abs(factor1) > abs(factor8)
           AND abs(factor1) > abs(factor9)
           AND factor1 > 0 AND abs(factor1) >= &minloading then do; factor = 'f1'; pole = 1;  loaded = 1; end ;

   else if     abs(factor2) > abs(factor1)
           AND abs(factor2) > abs(factor3)
           AND abs(factor2) > abs(factor4)
           AND abs(factor2) > abs(factor5)
           AND abs(factor2) > abs(factor6)
           AND abs(factor2) > abs(factor7)
           AND abs(factor2) > abs(factor8)
           AND abs(factor2) > abs(factor9)
           AND factor2 > 0 AND abs(factor2) >= &minloading then do; factor = 'f2'; pole = 1;  loaded = 1; end ;

   else if     abs(factor3) > abs(factor1)
           AND abs(factor3) > abs(factor2)
           AND abs(factor3) > abs(factor4)
           AND abs(factor3) > abs(factor5)
           AND abs(factor3) > abs(factor6)
           AND abs(factor3) > abs(factor7)
           AND abs(factor3) > abs(factor8)
           AND abs(factor3) > abs(factor9)
           AND factor3 > 0 AND abs(factor3) >= &minloading then do; factor = 'f3'; pole = 1;  loaded = 1; end ;

   else if     abs(factor4) > abs(factor1)
           AND abs(factor4) > abs(factor2)
           AND abs(factor4) > abs(factor3)
           AND abs(factor4) > abs(factor5)
           AND abs(factor4) > abs(factor6)
           AND abs(factor4) > abs(factor7)
           AND abs(factor4) > abs(factor8)
           AND abs(factor4) > abs(factor9)
           AND factor4 > 0 AND abs(factor4) >= &minloading then do; factor = 'f4'; pole = 1;  loaded = 1; end ;

   else if     abs(factor5) > abs(factor1)
           AND abs(factor5) > abs(factor2)
           AND abs(factor5) > abs(factor3)
           AND abs(factor5) > abs(factor4)
           AND abs(factor5) > abs(factor6)
           AND abs(factor5) > abs(factor7)
           AND abs(factor5) > abs(factor8)
           AND abs(factor5) > abs(factor9)
           AND factor5 > 0 AND abs(factor5) >= &minloading then do; factor = 'f5'; pole = 1;  loaded = 1; end ;

   else if     abs(factor6) > abs(factor1)
           AND abs(factor6) > abs(factor2)
           AND abs(factor6) > abs(factor3)
           AND abs(factor6) > abs(factor4)
           AND abs(factor6) > abs(factor5)
           AND abs(factor6) > abs(factor7)
           AND abs(factor6) > abs(factor8)
           AND abs(factor6) > abs(factor9)
           AND factor6 > 0 AND abs(factor6) >= &minloading then do; factor = 'f6'; pole = 1;  loaded = 1; end ;

   else if     abs(factor7) > abs(factor1)
           AND abs(factor7) > abs(factor2)
           AND abs(factor7) > abs(factor3)
           AND abs(factor7) > abs(factor4)
           AND abs(factor7) > abs(factor5)
           AND abs(factor7) > abs(factor6)
           AND abs(factor7) > abs(factor8)
           AND abs(factor7) > abs(factor9)
           AND factor7 > 0 AND abs(factor7) >= &minloading then do; factor = 'f7'; pole = 1;  loaded = 1; end ;

   else if     abs(factor8) > abs(factor1)
           AND abs(factor8) > abs(factor2)
           AND abs(factor8) > abs(factor3)
           AND abs(factor8) > abs(factor4)
           AND abs(factor8) > abs(factor5)
           AND abs(factor8) > abs(factor6)
           AND abs(factor8) > abs(factor7)
           AND abs(factor8) > abs(factor9)
           AND factor8 > 0 AND abs(factor8) >= &minloading then do; factor = 'f8'; pole = 1;  loaded = 1; end ;

   else if     abs(factor9) > abs(factor1)
           AND abs(factor9) > abs(factor2)
           AND abs(factor9) > abs(factor3)
           AND abs(factor9) > abs(factor4)
           AND abs(factor9) > abs(factor5)
           AND abs(factor9) > abs(factor6)
           AND abs(factor9) > abs(factor7)
           AND abs(factor9) > abs(factor8)
           AND factor9 > 0 AND abs(factor9) >= &minloading then do; factor = 'f9'; pole = 1;  loaded = 1; end ;

  else  if     abs(factor1) > abs(factor2)
           AND abs(factor1) > abs(factor3)
           AND abs(factor1) > abs(factor4)
           AND abs(factor1) > abs(factor5)
           AND abs(factor1) > abs(factor6)
           AND abs(factor1) > abs(factor7)
           AND abs(factor1) > abs(factor8)
           AND abs(factor1) > abs(factor9)
           AND factor1 < 0 AND abs(factor1) >= &minloading then do; factor = 'f1'; pole = -1;  loaded = 1; end ;

   else if     abs(factor2) > abs(factor1)
           AND abs(factor2) > abs(factor3)
           AND abs(factor2) > abs(factor4)
           AND abs(factor2) > abs(factor5)
           AND abs(factor2) > abs(factor6)
           AND abs(factor2) > abs(factor7)
           AND abs(factor2) > abs(factor8)
           AND abs(factor2) > abs(factor9)
           AND factor2 < 0 AND abs(factor2) >= &minloading then do; factor = 'f2'; pole = -1;  loaded = 1; end ;

   else if     abs(factor3) > abs(factor1)
           AND abs(factor3) > abs(factor2)
           AND abs(factor3) > abs(factor4)
           AND abs(factor3) > abs(factor5)
           AND abs(factor3) > abs(factor6)
           AND abs(factor3) > abs(factor7)
           AND abs(factor3) > abs(factor8)
           AND abs(factor3) > abs(factor9)
           AND factor3 < 0 AND abs(factor3) >= &minloading then do; factor = 'f3'; pole = -1;  loaded = 1; end ;

   else if     abs(factor4) > abs(factor1)
           AND abs(factor4) > abs(factor2)
           AND abs(factor4) > abs(factor3)
           AND abs(factor4) > abs(factor5)
           AND abs(factor4) > abs(factor6)
           AND abs(factor4) > abs(factor7)
           AND abs(factor4) > abs(factor8)
           AND abs(factor4) > abs(factor9)
           AND factor4 < 0 AND abs(factor4) >= &minloading then do; factor = 'f4'; pole = -1;  loaded = 1; end ;

   else if     abs(factor5) > abs(factor1)
           AND abs(factor5) > abs(factor2)
           AND abs(factor5) > abs(factor3)
           AND abs(factor5) > abs(factor4)
           AND abs(factor5) > abs(factor6)
           AND abs(factor5) > abs(factor7)
           AND abs(factor5) > abs(factor8)
           AND abs(factor5) > abs(factor9)
           AND factor5 < 0 AND abs(factor5) >= &minloading then do; factor = 'f5'; pole = -1;  loaded = 1; end ;

   else if     abs(factor6) > abs(factor1)
           AND abs(factor6) > abs(factor2)
           AND abs(factor6) > abs(factor3)
           AND abs(factor6) > abs(factor4)
           AND abs(factor6) > abs(factor5)
           AND abs(factor6) > abs(factor7)
           AND abs(factor6) > abs(factor8)
           AND abs(factor6) > abs(factor9)
           AND factor6 < 0 AND abs(factor6) >= &minloading then do; factor = 'f6'; pole = -1;  loaded = 1; end ;

   else if     abs(factor7) > abs(factor1)
           AND abs(factor7) > abs(factor2)
           AND abs(factor7) > abs(factor3)
           AND abs(factor7) > abs(factor4)
           AND abs(factor7) > abs(factor5)
           AND abs(factor7) > abs(factor6)
           AND abs(factor7) > abs(factor8)
           AND abs(factor7) > abs(factor9)
           AND factor7 < 0 AND abs(factor7) >= &minloading then do; factor = 'f7'; pole = -1;  loaded = 1; end ;

   else if     abs(factor8) > abs(factor1)
           AND abs(factor8) > abs(factor2)
           AND abs(factor8) > abs(factor3)
           AND abs(factor8) > abs(factor4)
           AND abs(factor8) > abs(factor5)
           AND abs(factor8) > abs(factor6)
           AND abs(factor8) > abs(factor7)
           AND abs(factor8) > abs(factor9)
           AND factor8 < 0 AND abs(factor8) >= &minloading then do; factor = 'f8'; pole = -1;  loaded = 1; end ;

   else if     abs(factor9) > abs(factor1)
           AND abs(factor9) > abs(factor2)
           AND abs(factor9) > abs(factor3)
           AND abs(factor9) > abs(factor4)
           AND abs(factor9) > abs(factor5)
           AND abs(factor9) > abs(factor6)
           AND abs(factor9) > abs(factor7)
           AND abs(factor9) > abs(factor8)
           AND factor9 < 0 AND abs(factor9) >= &minloading then do; factor = 'f9'; pole = -1;  loaded = 1; end ;
run;

data rotated4 ;
    set rotated3 ;
    if loaded = 1;
run;
quit;


/* ==========================================================================
   SECTION 6A: FEATURE LABELS
   ========================================================================== */

PROC FORMAT library=work ;
  VALUE $featurelabels

  /* A. Artículos y determinantes */
  "v001" = "artículos definidos"
  "v002" = "artículos indefinidos"
  "v003" = "artículo neutro"
  "v004" = "contracciones"
  "v005" = "determinantes demostrativos"
  "v006" = "determinantes posesivos"
  "v007" = "determinantes indefinidos"
  "v008_1" = "determinantes numerales cardinales"
  "v008_2" = "determinantes numerales ordinales"
  "v008_3" = "determinantes numerales multiplicativos"
  "v008_4" = "determinantes numerales partitivos o fraccionarios"
  "v009" = "determinantes interrogativos y exclamativos"

  /* B. Pronombres */
  "v010" = "pronombres personales tónicos"
  "v011" = "pronombres de complemento directo"
  "v012" = "pronombres de complemento indirecto"
  "v013" = "pronombres reflexivos"
  "v014" = "pronombres posesivos"
  "v015" = "pronombres demostrativos"
  "v016" = "pronombres indefinidos"
  "v017" = "pronombres relativos"
  "v018" = "pronombres interrogativos y exclamativos"
  "v019" = "formas pronominales neutras"

  /* C. Sustantivos */
  "v020" = "sustantivos propios"
  "v021" = "sustantivos comunes"
  "v022" = "sustantivos abstractos"
  "v023" = "sustantivos animados"
  "v024" = "sustantivos colectivos"
  "v025" = "sustantivos de cantidad"
  "v026" = "sustantivos cognitivos"
  "v027" = "sustantivos de proceso"
  "v028" = "sustantivos técnicos"
  "v029" = "nominalizaciones"

  /* D. Adjetivos */
  "v030" = "adjetivos calificativos atributivos"
  "v031" = "adjetivos calificativos predicativos"
  "v032" = "adjetivos relacionales"
  "v033" = "adjetivos evaluativos"
  "v034" = "adjetivos de tamaño"
  "v035" = "adjetivos de edad y tiempo"
  "v036" = "adjetivos de color"
  "v037" = "adjetivos de nacionalidad"

  /* E. Verbos */
  "v038" = "verbos léxicos"
  "v039" = "verbos auxiliares"
  "v040" = "verbos copulativos"
  "v041" = "verbos de comunicación"
  "v042" = "verbos cognitivos"
  "v043" = "verbos de percepción"
  "v044" = "verbos de movimiento"
  "v045" = "verbos causativos"
  "v046" = "verbos existenciales"
  "v047" = "verbos aspectuales"
  "v048" = "verbos modales perifrásticos"

  /* F. Tiempos, aspectos y voz verbal */
  "v049" = "presente"
  "v050" = "pretérito perfecto compuesto"
  "v051" = "pretérito perfecto simple"
  "v052" = "pretérito imperfecto"
  "v053" = "pluscuamperfecto"
  "v054" = "futuro"
  "v055" = "condicional"
  "v056_1" = "imperativo afirmativo"
  "v056_2" = "imperativo negativo"
  "v057" = "presente de subjuntivo"
  "v058" = "subjuntivo pasado"
  "v059" = "perífrasis progresivas"
  "v060" = "perífrasis incoativas"
  "v061" = "perífrasis terminativas"
  "v062" = "voz pasiva perifrástica"
  "v063" = "pasiva refleja"

  /* G. Adverbios */
  "v064" = "adverbios de tiempo"
  "v065" = "adverbios de lugar"
  "v066" = "adverbios de modo"
  "v067" = "adverbios de cantidad"
  "v068" = "adverbios de afirmación"
  "v069" = "adverbios de negación"
  "v070" = "adverbios de duda"
  "v071" = "adverbios focalizadores"
  "v072" = "adverbios intensificadores"

  /* H. Preposiciones */
  "v073" = "todas las preposiciones"
  "v074" = "locuciones preposicionales"

  /* I. Conjunciones y subordinación */
  "v075" = "conjunciones coordinantes copulativas"
  "v076" = "conjunciones coordinantes disyuntivas"
  "v077" = "conjunciones coordinantes adversativas"
  "v078" = "conjunciones subordinantes causales"
  "v079" = "conjunciones subordinantes condicionales"
  "v080" = "conjunciones subordinantes concesivas"
  "v081" = "conjunciones subordinantes temporales"
  "v082" = "conjunciones subordinantes consecutivas"
  "v083" = "conjunciones subordinantes finales"

  /* J. Oraciones y estructuras sintácticas */
  "v084" = "oraciones relativas"
  "v085" = "oraciones completivas con que"
  "v086" = "oraciones interrogativas indirectas"
  "v087" = "oraciones de infinitivo"
  "v088" = "oraciones de gerundio"
  "v089" = "oraciones de participio"
  "v090" = "oraciones impersonales"
  "v091" = "construcciones con se"
  "v092" = "elipsis"

  /* K. Marcadores discursivos */
  "v093" = "marcadores de apertura"
  "v094" = "marcadores de reformulación"
  "v095" = "marcadores de consecuencia"
  "v096" = "marcadores de acuerdo"
  "v097" = "marcadores apelativos"
  "v098" = "marcadores de cierre"

  /* L. Rasgos conversacionales */
  "v099" = "interjecciones"
  "v100" = "vocativos"
  "v101" = "muletillas"
  "v102" = "hesitaciones"
  "v103" = "repeticiones"
  "v104" = "reformulaciones"
  "v105" = "risas"
  "v106" = "solapamientos"
  "v107" = "preguntas de confirmación"

  /* M. Categorías léxicas y gramaticales adicionales */
  "v108" = "pronombres relativos precedidos de preposición"
  "v109" = "cuantificadores pronominales o determinativos"
  "v110" = "pronombres personales en posición de sujeto"
  "v111" = "pronombres de primera persona en posición de sujeto"
  "v112" = "pronombres de segunda persona en posición de sujeto"
  "v113" = "pronombres de tercera persona en posición de sujeto"
  "v114" = "sustantivos concretos"
  "v115" = "sustantivos de lugar"
  "v116" = "sustantivos institucionales"
  "v117" = "sustantivos en posición de sujeto"
  "v118" = "nominalizaciones en posición de sujeto"
  "v119" = "adjetivos atributivos prenominales"
  "v120" = "adjetivos atributivos posnominales"
  "v121" = "adjetivos superlativos"
  "v122" = "adjetivos temáticos"
  "v123" = "adjetivos no evaluativos"
  "v124" = "verbos de acción o actividad"
  "v125" = "verbos de ocurrencia"
  "v126" = "verbos de facilitación"
  "v127" = "verbos privados o mentales"
  "v128" = "verbos públicos"
  "v129" = "verbos persuasivos o suasivos"
  "v130" = "verbos de deseo o volición"
  "v131" = "verbos de probabilidad o apariencia"
  "v132" = "modales de posibilidad"
  "v133" = "modales de obligación"
  "v134" = "modales de necesidad"
  "v135" = "modales de capacidad"
  "v136" = "modales de evidencialidad o apariencia"
  "v137" = "futuro perifrástico"
  "v138" = "formas verbales de infinitivo"
  "v139" = "formas verbales de gerundio"
  "v140" = "formas verbales de participio"
  "v141" = "modo indicativo"
  "v142" = "pasiva perifrástica con agente"
  "v143" = "pasiva perifrástica sin agente"
  "v144" = "auxiliares separados del verbo principal por un adverbio"
  "v145" = "adverbios actitudinales"
  "v146" = "adverbios y locuciones de certeza o factualidad"
  "v147" = "adverbios y expresiones de mitigación"
  "v148" = "adverbio de negación no"
  "v149" = "adverbios y expresiones negativas excepto no"
  "v150" = "adverbios y expresiones de probabilidad"
  "v151" = "adverbios y expresiones evidenciales o no factuales"
  "v152" = "adverbios y expresiones atenuadoras"
  "v153" = "adverbios y expresiones enfatizadoras"
  "v154" = "adverbios comparativos"
  "v155" = "locuciones adverbiales"
  "v156" = "preposiciones simples"
  "v157" = "regencia o preposición variable o no estándar"
  "v158" = "conjunciones y expresiones comparativas"
  "v159" = "conjunciones completivas"
  "v160" = "conectores conclusivos"
  "v161" = "coordinación de constituyentes"
  "v162" = "coordinación de oraciones"
  "v163" = "conjunciones y expresiones conformativas"
  "v164" = "conjunciones y expresiones proporcionales"

  /* N. Estructuras sintácticas adicionales */
  "v165" = "oraciones sin verbo o elípticas"
  "v166" = "elipsis de sujeto o sujeto tácito"
  "v167" = "elipsis de otros constituyentes"
  "v168" = "tópico-comentario o desplazamiento a la izquierda"
  "v169" = "relativas resumptivas"
  "v170" = "orden no canónico de constituyentes"
  "v171" = "interrogativas directas con elemento interrogativo"
  "v172" = "interrogativas directas polares"
  "v173" = "relativas con hueco de sujeto"
  "v174" = "relativas con hueco de objeto"
  "v175" = "relativas con preposición"
  "v176" = "participios posnominales reducidos"
  "v177" = "omisión de que en completivas"

  /* O. Posicionamiento, complementación y control */
  "v178" = "completivas con que regidas por verbo de comunicación"
  "v179" = "completivas con que regidas por verbo cognitivo o mental"
  "v180" = "completivas con que regidas por verbo de deseo o volición"
  "v181" = "completivas con que regidas por verbo de probabilidad o apariencia"
  "v182" = "completivas con que regidas por adjetivo evaluativo"
  "v183" = "completivas con que regidas por adjetivo de certeza"
  "v184" = "completivas con que regidas por adjetivo de probabilidad"
  "v185" = "completivas con que regidas por sustantivo factual"
  "v186" = "completivas con que regidas por sustantivo no factual"
  "v187" = "completivas con que regidas por sustantivo de actitud"
  "v188" = "completivas con que regidas por sustantivo de probabilidad"
  "v189" = "completivas con que en indicativo"
  "v190" = "completivas con que en subjuntivo"
  "v191" = "construcciones con que introducidas por expresión adverbial"
  "v192" = "subordinadas con que introducidas por preposición o locución prepositiva"
  "v193" = "infinitivo regido por verbo de deseo o volición"
  "v194" = "infinitivo regido por verbo cognitivo o mental"
  "v195" = "infinitivo regido por verbo causativo"
  "v196" = "infinitivo regido por verbo modal o semimodal"
  "v197" = "infinitivo regido por verbo de probabilidad o apariencia"
  "v198" = "infinitivo regido por adjetivo evaluativo"
  "v199" = "infinitivo regido por adjetivo de facilidad o dificultad"
  "v200" = "infinitivo regido por adjetivo de certeza o probabilidad"
  "v201" = "infinitivo regido por adjetivo actitudinal o afectivo"
  "v202" = "infinitivo regido por sustantivo"
  "v203" = "infinitivo introducido por preposición"
  "v204" = "infinitivo regido por sustantivo factual o no factual"
  "v205" = "infinitivo regido por sustantivo de actitud"

  /* P. Clíticos y variación */
  "v206" = "proclisis"
  "v207" = "enclisis"
  "v208" = "combinaciones de clíticos"
  "v209" = "formas no estándar de concordancia"
  "v210" = "formas no estándar de regencia o complemento verbal"
  "v211" = "construcciones de oralidad informal no necesariamente no estándar"

  /* Q. Rasgos digitales */
  "v212" = "abreviaciones y formas reducidas"
  "v213" = "grafías expresivas o alargadas"
  "v214" = "jerga y expresiones evaluativas"
  "v215" = "préstamos y términos de redes sociales"
  "v216" = "expresiones evaluativas recientes"
  "v217" = "hashtags y marcadores de tema digital"
  "v218" = "emojis y emoticonos con función discursiva o evaluativa"
  "v219" = "sufijos y formaciones productivas"
  "v220" = "alternancia de código"
  "v221" = "marcadores de oralidad en escritura digital"
  "v222" = "expresiones digitales multimodales o performativas"
  "v223" = "partículas discursivas o conversacionales"

  /* R. Rasgos derivados o agregados */
  "v900" = "Agregado: artículos"
  "v901" = "Agregado: pronombres"
  "v902" = "Agregado: sustantivos"
  "v903" = "Agregado: adjetivos"
  "v904" = "Agregado: verbos"
  "v905" = "Agregado: adverbios"
  "v906" = "Agregado: preposiciones"
  "v907" = "Agregado: conjunciones"
  "v908" = "Agregado: pasivas"
  "v909" = "Agregado: relativas"
  "v910" = "Agregado: marcadores discursivos"
  "v911" = "Agregado: rasgos conversacionales"
  "v912" = "Agregado: rasgos digitales"
  "v913" = "Agregado: oraciones con que"
  "v914" = "Agregado: oraciones de infinitivo"
  "v915" = "Agregado: oraciones de posicionamiento"
  "v916" = "Agregado: modales"
  "v917" = "Agregado: adverbios de posicionamiento y grado"
  "v918" = "Agregado: formas verbales no finitas"
  "v919" = "Agregado: fenómenos variables del español"
  ;
RUN;
QUIT;


/* ==========================================================================
   SECTION 6B: LOADINGS TABLES
   ========================================================================== */

ODS EXCLUDE NONE;
ods html file="&whereisit/&myfolder/loadtable.html";

%macro create_load_tables(howmany);
%do i=1 %to &howmany;

title "LOADINGS TABLE";
title2 "Factor &i pos" ;

data temp;
  set rotated4 ;
  where factor="f&i" and pole=1 ;
run;

proc sort data=temp;
  by descending Factor&i ;
run;

proc print data=temp ;
  FORMAT _NAME_ $featurelabels.;
  var _NAME_ Factor&i ;
run;

title "Factor &i neg" ;

data temp;
  set rotated4 ;
  where factor="f&i" and pole=-1 ;
run;

proc sort data=temp;
  by Factor&i ;
run;

proc print data=temp ;
  FORMAT _NAME_ $featurelabels.;
  var _NAME_ Factor&i ;
run;

%end;
%mend create_load_tables;

%create_load_tables(&extractfactors)

ods html close;
quit;

PROC EXPORT
  DATA= WORK.rotated3
  DBMS=CSV
  OUTFILE="&whereisit/&myfolder/rotated.csv"
  REPLACE;
RUN;


/* All variables that loaded, for interpretation */
OPTIONS VALIDVARNAME=ANY;

data rotatedinterpr (drop = factor pole) ;
   set rotated3;

    if factor1 > 0 AND abs(factor1) >= &minloading then do; secfactor1 = 'f1'; secpolef1 = 1;  end ;
    if factor2 > 0 AND abs(factor2) >= &minloading then do; secfactor2 = 'f2'; secpolef2 = 1;  end ;
    if factor3 > 0 AND abs(factor3) >= &minloading then do; secfactor3 = 'f3'; secpolef3 = 1;  end ;
    if factor4 > 0 AND abs(factor4) >= &minloading then do; secfactor4 = 'f4'; secpolef4 = 1;  end ;
    if factor5 > 0 AND abs(factor5) >= &minloading then do; secfactor5 = 'f5'; secpolef5 = 1;  end ;
    if factor6 > 0 AND abs(factor6) >= &minloading then do; secfactor6 = 'f6'; secpolef6 = 1;  end ;
    if factor7 > 0 AND abs(factor7) >= &minloading then do; secfactor7 = 'f7'; secpolef7 = 1;  end ;
    if factor8 > 0 AND abs(factor8) >= &minloading then do; secfactor8 = 'f8'; secpolef8 = 1;  end ;
    if factor9 > 0 AND abs(factor9) >= &minloading then do; secfactor9 = 'f9'; secpolef9 = 1;  end ;

    if factor1 < 0 AND abs(factor1) >= &minloading then do; secfactor1 = 'f1'; secpolef1 = -1;  end ;
    if factor2 < 0 AND abs(factor2) >= &minloading then do; secfactor2 = 'f2'; secpolef2 = -1;  end ;
    if factor3 < 0 AND abs(factor3) >= &minloading then do; secfactor3 = 'f3'; secpolef3 = -1;  end ;
    if factor4 < 0 AND abs(factor4) >= &minloading then do; secfactor4 = 'f4'; secpolef4 = -1;  end ;
    if factor5 < 0 AND abs(factor5) >= &minloading then do; secfactor5 = 'f5'; secpolef5 = -1;  end ;
    if factor6 < 0 AND abs(factor6) >= &minloading then do; secfactor6 = 'f6'; secpolef6 = -1;  end ;
    if factor7 < 0 AND abs(factor7) >= &minloading then do; secfactor7 = 'f7'; secpolef7 = -1;  end ;
    if factor8 < 0 AND abs(factor8) >= &minloading then do; secfactor8 = 'f8'; secpolef8 = -1;  end ;
    if factor9 < 0 AND abs(factor9) >= &minloading then do; secfactor9 = 'f9'; secpolef9 = -1;  end ;

    if factor = secfactor1 then do; secfactor1 = ' ' ; end;
    if factor = secfactor2 then do; secfactor2 = ' ' ; end;
    if factor = secfactor3 then do; secfactor3 = ' ' ; end;
    if factor = secfactor4 then do; secfactor4 = ' ' ; end;
    if factor = secfactor5 then do; secfactor5 = ' ' ; end;
    if factor = secfactor6 then do; secfactor6 = ' ' ; end;
    if factor = secfactor7 then do; secfactor7 = ' ' ; end;
    if factor = secfactor8 then do; secfactor8 = ' ' ; end;
    if factor = secfactor9 then do; secfactor9 = ' ' ; end;
run;


/* Delete temporary TEMP_ tables only if any exist */
%let names=;

proc sql noprint;
    select memname into :names separated by ' '
    from dictionary.tables
    where libname = 'WORK'
      and substr(memname, 1, 5) = 'TEMP_';
quit;

%macro deltemp_rotint;
    %if %superq(names) ne %then %do;
        proc datasets library=work nolist;
            delete &names;
        quit;
    %end;
    %else %do;
        %put NOTE: No TEMP_ tables found for deletion after rotatedinterpr.;
    %end;
%mend deltemp_rotint;

%deltemp_rotint;


/* Create interpretation tables */
%macro create_interpretation_tables(howmany);
%do i=1 %to &howmany;

data temp_f&i._prim_pos
    (keep = Factor&i factor pole type table _NAME_
     rename = (Factor&i=loading));
    set rotated4 (where=(factor = "f&i" AND pole = 1));
    type = 'primary';
    table = "f&i.pos" ;
run;

proc sort data=temp_f&i._prim_pos;
    by descending loading;
run;

data temp_f&i._sec_pos
    (keep = Factor&i secfactor&i secpolef&i type table _NAME_
     rename = (Factor&i=loading secfactor&i=factor secpolef&i=pole));
    set rotatedinterpr (where=(secfactor&i = "f&i" AND secpolef&i = 1));
    type = 'secondary';
    table = "f&i.pos" ;
run;

proc sort data=temp_f&i._sec_pos;
    by descending loading;
run;

data temp_f&i._prim_neg
    (keep = Factor&i factor pole type table _NAME_
     rename = (Factor&i=loading));
    set rotated4 (where=(factor = "f&i" AND pole = -1));
    type = 'primary';
    table = "f&i.neg" ;
run;

proc sort data=temp_f&i._prim_neg;
    by loading;
run;

data temp_f&i._sec_neg
    (keep = Factor&i secfactor&i secpolef&i type table _NAME_
     rename = (Factor&i=loading secfactor&i=factor secpolef&i=pole));
    set rotatedinterpr (where=(secfactor&i = "f&i" AND secpolef&i = -1));
    type = 'secondary';
    table = "f&i.neg" ;
run;

proc sort data=temp_f&i._sec_neg;
    by loading;
run;

%end;
%mend create_interpretation_tables;

%create_interpretation_tables(&extractfactors)
quit;


/* Combine interpretation tables */
proc sql;
  create table mytables as
  select *
  from dictionary.tables
  where libname = "WORK"
    and substr(memname, 1, 6) = 'TEMP_F'
  order by memname ;
quit;

%let names=;

proc sql noprint;
    select memname into :names separated by ' '
    from mytables;
quit;

%macro create_loadtableinterpr;

    %if %superq(names) ne %then %do;

        data loadtableinterpr (drop = factor pole);
            length type $15;
            set &names ;
        run;

    %end;
    %else %do;

        data loadtableinterpr;
            length _NAME_ $32 type $15 table $15 loading 8;
            stop;
        run;

        %put NOTE: No TEMP_F interpretation tables found. Empty loadtableinterpr created.;

    %end;

%mend create_loadtableinterpr;

%create_loadtableinterpr;

ODS EXCLUDE NONE;
ods html file="&whereisit/&myfolder/loadtable_for_interpretation.html";
PROC PRINT data=loadtableinterpr ;
    FORMAT _NAME_ $featurelabels. loading 9.2 ;
run;
ods html close;

PROC EXPORT
  DATA= WORK.loadtableinterpr
  DBMS=CSV
  OUTFILE="&whereisit/&myfolder/loadtable_for_interpretation.csv"
  REPLACE;
RUN;


/* Delete temporary TEMP_ tables only if any exist */
%let names=;

proc sql noprint;
    select memname into :names separated by ' '
    from dictionary.tables
    where libname = 'WORK'
      and substr(memname, 1, 5) = 'TEMP_';
quit;

%macro deltemp_loadint;
    %if %superq(names) ne %then %do;
        proc datasets library=work nolist;
            delete &names;
        quit;
    %end;
    %else %do;
        %put NOTE: No TEMP_ tables found for deletion after loadtableinterpr export.;
    %end;
%mend deltemp_loadint;

%deltemp_loadint;


/* Adding metadata */
DATA base_corpus_meta;
    SET base_corpus ;
RUN;


/* ==========================================================================
   SECTION 7: SCORING
   ========================================================================== */

ODS EXCLUDE NONE;
ods html file="&whereisit/&myfolder/scoring.html";
proc print data=rotated3 ; run;
ods html close;
ODS EXCLUDE ALL;


/* Automatic scoring */

/* Standardise the same base-only feature set used in the final factor model.

   The dataset base_corpus_sum_check excludes:
   - wcount;
   - summary variables v900-v919;
   - zero-variance variables;
   - low-communality variables.

   Character metadata variables such as filename and subcorpus are retained
   automatically and are not standardised. */
proc sql noprint;
    select name into :score_feature_list separated by ' '
    from dictionary.columns
    where libname='WORK'
        and memname='BASE_CORPUS_SUM_CHECK'
        and type='num'
    order by varnum;
quit;

%macro require_score_features;
    %if %superq(score_feature_list) = %then %do;
        %put ERROR: No numeric base features are available for scoring.;
        %abort cancel;
    %end;
%mend require_score_features;
%require_score_features;

proc stdize data=base_corpus_sum_check method=std out=mdz outstat=meta_stats;
    var &score_feature_list;
run;


/* Factor scores: unit-weighted signed primary features. */
data rotated4;
    set rotated3;
    if loaded = 1;
run;

proc sort data=rotated4;
    by factor;
run;

proc transpose data=rotated4 out=score;
    by factor;
    id _NAME_;
    var pole;
run;

data score;
    _type_='SCORE';
    set score;
    drop _name_;
    rename factor=_name_;
run;


/* Score the base corpus with base-derived statistics. */
proc score data=mdz score=score out=scores;
run;

proc sort data=scores;
    by filename;
run;

data scores_only (keep=filename &factorvars);
    set scores;
run;

/* These datasets intentionally remain base-only for the reference workflow. */
data base_scores_by_subcorpus (keep=filename subcorpus &factorvars);
    set scores;
run;

data scores_combined;
    set scores;
run;

data scores_only_combined;
    set scores_only;
run;


/* --------------------------------------------------------------------------
   Validate the realised base solution against the preserved SAS exports.

   Do not score didactic_2 unless the rotated primary assignments and base
   document scores reproduce the reference exports. The two score checks use
   the original METHOD=STD run and a separate METHOD=IN(meta_stats) projection.
   -------------------------------------------------------------------------- */

%macro require_reference_file(filename=);
    %if %sysfunc(fileexist("&whereisit/&referencefolder/&filename")) = 0 %then %do;
        %put ERROR: Required base reference export is missing: &whereisit/&referencefolder/&filename;
        %abort cancel;
    %end;
%mend require_reference_file;

%require_reference_file(filename=rotated.csv);
%require_reference_file(filename=base_corpus_scores_only.csv);

/* Do not allow this run to reuse a reference table left in WORK. */
%let reference_exports_valid=0;
proc datasets library=work nolist;
    delete reference_rotated reference_scores;
quit;

%macro import_ref_exports;
    %global reference_exports_valid;
    proc import datafile="&whereisit/&referencefolder/rotated.csv"
        out=reference_rotated dbms=csv replace;
        getnames=yes;
        guessingrows=max;
    run;
    %if &syserr ne 0 %then %do;
        %put ERROR: Could not import the saved rotated.csv reference.;
        %abort cancel;
    %end;

    proc import datafile="&whereisit/&referencefolder/base_corpus_scores_only.csv"
        out=reference_scores dbms=csv replace;
        getnames=yes;
        guessingrows=max;
    run;
    %if &syserr ne 0 %then %do;
        %put ERROR: Could not import the saved base_corpus_scores_only.csv reference.;
        %abort cancel;
    %end;

    proc sql noprint;
        select count(*) into :ref_asgn_num_cols trimmed
        from dictionary.columns
        where libname='WORK' and memname='REFERENCE_ROTATED'
            and upcase(name) in ('LOADED', 'POLE') and type='num';
        select count(*) into :ref_asgn_char_cols trimmed
        from dictionary.columns
        where libname='WORK' and memname='REFERENCE_ROTATED'
            and upcase(name) in ('_NAME_', 'FACTOR') and type='char';
        select count(*) into :ref_score_num_cols trimmed
        from dictionary.columns
        where libname='WORK' and memname='REFERENCE_SCORES'
            and upcase(name) in ('F1', 'F2', 'F3', 'F4', 'F5') and type='num';
        select count(*) into :ref_score_id_cols trimmed
        from dictionary.columns
        where libname='WORK' and memname='REFERENCE_SCORES'
            and upcase(name)='FILENAME' and type='char';
        select count(*) into :ref_rotated_rows trimmed
        from reference_rotated;
        select count(*) into :ref_score_rows trimmed
        from reference_scores;
    quit;

    %if &ref_asgn_num_cols ne 2
        or &ref_asgn_char_cols ne 2
        or &ref_score_num_cols ne 5
        or &ref_score_id_cols ne 1
        or &ref_rotated_rows=0
        or &ref_score_rows=0 %then %do;
        %put ERROR: Base reference exports have missing or incompatible columns.;
        %abort cancel;
    %end;
    %let reference_exports_valid=1;
%mend import_ref_exports;
%import_ref_exports;

%macro require_ref_exports;
    %if &reference_exports_valid ne 1 %then %do;
        %put ERROR: Base reference imports were not validated; comparisons are stopped.;
        %abort cancel;
    %end;
%mend require_ref_exports;
%require_ref_exports;

data reference_assignments;
    set reference_rotated;
    if loaded=1;
    length feature $32 reference_factor $8;
    feature=strip(_name_);
    reference_factor=lowcase(strip(factor));
    reference_pole=pole;
    keep feature reference_factor reference_pole;
run;

data current_assignments;
    set rotated4;
    length feature $32 current_factor $8;
    feature=strip(_name_);
    current_factor=lowcase(strip(factor));
    current_pole=pole;
    keep feature current_factor current_pole;
run;

proc sort data=reference_assignments;
    by feature;
run;

proc sort data=current_assignments;
    by feature;
run;

data assignment_mismatches;
    merge current_assignments(in=current)
          reference_assignments(in=reference);
    by feature;
    assignment_mismatch=0;
    if not (current and reference) then assignment_mismatch=1;
    else if current_factor ne reference_factor
        or current_pole ne reference_pole then assignment_mismatch=1;
    if assignment_mismatch;
run;

proc sql noprint;
    select count(*), count(distinct feature)
        into :current_assignment_rows trimmed,
             :current_assignment_unique trimmed
    from current_assignments;
    select count(*), count(distinct feature)
        into :reference_assignment_rows trimmed,
             :reference_assignment_unique trimmed
    from reference_assignments;
    select count(*) into :assignment_mismatch_count trimmed
    from assignment_mismatches;
    select count(*), count(distinct filename)
        into :reference_score_rows trimmed,
             :reference_score_unique trimmed
    from reference_scores;
quit;

%macro evaluate_assignment_validation;
    %global assignment_validation_failed;
    %let assignment_validation_failed=0;
    %if &assignment_mismatch_count ne 0
        or &current_assignment_rows ne &reference_assignment_rows
        or &current_assignment_unique ne &current_assignment_rows
        or &reference_assignment_unique ne &reference_assignment_rows %then
        %let assignment_validation_failed=1;
%mend evaluate_assignment_validation;
%evaluate_assignment_validation;

/* Reapply the saved base statistics to base documents independently. */
proc stdize data=base_corpus_sum_check method=in(meta_stats)
    out=base_mdz_reprojected;
    var &score_feature_list;
run;

proc score data=base_mdz_reprojected score=score
    out=base_reprojected_scores;
run;

data base_reprojected_scores_only (keep=filename f1-f5);
    set base_reprojected_scores;
run;

proc sort data=reference_scores out=reference_scores_sorted;
    by filename;
run;

%macro compare_score_table(data=, tag=);
    %global &tag._rows &tag._unique &tag._mismatch_count;
    proc sql noprint;
        select count(*), count(distinct filename)
            into :&tag._rows trimmed, :&tag._unique trimmed
        from &data;
    quit;

    proc sort data=&data out=score_current_&tag;
        by filename;
    run;

    data score_mismatches_&tag;
        merge score_current_&tag(in=current
                rename=(f1=current_f1 f2=current_f2 f3=current_f3
                        f4=current_f4 f5=current_f5))
              reference_scores_sorted(in=reference
                rename=(f1=reference_f1 f2=reference_f2 f3=reference_f3
                        f4=reference_f4 f5=reference_f5));
        by filename;
        array current_values[5] current_f1-current_f5;
        array reference_values[5] reference_f1-reference_f5;
        score_mismatch=0;
        if not (current and reference) then score_mismatch=1;
        else do factor_index=1 to dim(current_values);
            if missing(current_values[factor_index])
                or missing(reference_values[factor_index])
                or abs(current_values[factor_index]
                    - reference_values[factor_index]) > &score_tolerance
                then score_mismatch=1;
        end;
        if score_mismatch;
    run;

    proc sql noprint;
        select count(*) into :&tag._mismatch_count trimmed
        from score_mismatches_&tag;
    quit;
%mend compare_score_table;

%compare_score_table(data=scores_only, tag=standard);
%compare_score_table(data=base_reprojected_scores_only, tag=reprojected);

%macro evaluate_score_validation;
    %global standard_validation_failed
            reprojected_validation_failed
            score_validation_failed;
    %let standard_validation_failed=0;
    %if &standard_mismatch_count ne 0
        or &standard_rows ne &reference_score_rows
        or &standard_unique ne &standard_rows
        or &reference_score_unique ne &reference_score_rows %then
        %let standard_validation_failed=1;

    %let reprojected_validation_failed=0;
    %if &reprojected_mismatch_count ne 0
        or &reprojected_rows ne &reference_score_rows
        or &reprojected_unique ne &reprojected_rows %then
        %let reprojected_validation_failed=1;

    %let score_validation_failed=0;
    %if &standard_validation_failed ne 0
        or &reprojected_validation_failed ne 0 %then
        %let score_validation_failed=1;
%mend evaluate_score_validation;
%evaluate_score_validation;

data base_reference_validation;
    length check $48 status $8;
    check='Primary feature assignments';
    reference_rows=&reference_assignment_rows;
    current_rows=&current_assignment_rows;
    mismatches=&assignment_mismatch_count;
    tolerance=.;
    if &assignment_validation_failed=0 then status='PASS';
    else status='FAIL';
    output;

    check='Base scores, METHOD=STD';
    reference_rows=&reference_score_rows;
    current_rows=&standard_rows;
    mismatches=&standard_mismatch_count;
    tolerance=&score_tolerance;
    if &standard_validation_failed=0 then status='PASS';
    else status='FAIL';
    output;

    check='Base reprojection, METHOD=IN';
    reference_rows=&reference_score_rows;
    current_rows=&reprojected_rows;
    mismatches=&reprojected_mismatch_count;
    tolerance=&score_tolerance;
    if &reprojected_validation_failed=0 then status='PASS';
    else status='FAIL';
    output;
run;

proc export data=base_reference_validation dbms=csv
    outfile="&whereisit/&myfolder/base_reference_validation.csv" replace;
run;

proc export data=current_assignments dbms=csv
    outfile="&whereisit/&myfolder/base_feature_assignments.csv" replace;
run;

proc export data=meta_stats dbms=csv
    outfile="&whereisit/&myfolder/base_feature_statistics.csv" replace;
run;

proc export data=score dbms=csv
    outfile="&whereisit/&myfolder/base_signed_score_coefficients.csv" replace;
run;

%macro export_reference_mismatches;
    %if &assignment_mismatch_count ne 0 %then %do;
        proc export data=assignment_mismatches dbms=csv
            outfile="&whereisit/&myfolder/feature_assignment_mismatches.csv" replace;
        run;
    %end;

    %if &standard_mismatch_count ne 0 %then %do;
        proc export data=score_mismatches_standard dbms=csv
            outfile="&whereisit/&myfolder/base_score_mismatches_method_std.csv" replace;
        run;
    %end;

    %if &reprojected_mismatch_count ne 0 %then %do;
        proc export data=score_mismatches_reprojected dbms=csv
            outfile="&whereisit/&myfolder/base_score_mismatches_method_in.csv" replace;
        run;
    %end;
%mend export_reference_mismatches;
%export_reference_mismatches;

%macro stop_if_reference_differs;
    %if &assignment_validation_failed ne 0 or &score_validation_failed ne 0 %then %do;
        %put ERROR: Base assignments or scores differ from the preserved reference. Additive scoring has been stopped.;
        %abort cancel;
    %end;
%mend stop_if_reference_differs;

%stop_if_reference_differs;


/* --------------------------------------------------------------------------
   Additive projection of didactic_2 onto the validated base dimensions.
   Use the base means and sample standard deviations in meta_stats, and the
   unchanged signed primary-feature coefficients in score.
   -------------------------------------------------------------------------- */

data didactic2_score_source;
    set all_subcorpora;
    where subcorpus='didactic_2';
    keep filename subcorpus &score_feature_list;
run;

proc sql noprint;
    select count(*), count(distinct filename)
        into :didactic2_rows trimmed, :didactic2_unique trimmed
    from didactic2_score_source;
quit;

%macro validate_didactic2_count;
    %if &didactic2_rows ne 1953 or &didactic2_unique ne &didactic2_rows %then %do;
        %put ERROR: didactic_2 must contain 1,953 unique documents. Additive scoring has been stopped.;
        %abort cancel;
    %end;
%mend validate_didactic2_count;
%validate_didactic2_count;

proc stdize data=didactic2_score_source method=in(meta_stats)
    out=didactic2_mdz;
    var &score_feature_list;
run;

proc score data=didactic2_mdz score=score out=didactic2_scores;
run;

data didactic2_scores_only (keep=filename subcorpus &factorvars);
    set didactic2_scores;
run;

/* Keep the base diagnostic datasets unchanged; this is the additive export. */
data additive_scores;
    set base_scores_by_subcorpus didactic2_scores_only;
run;

proc sql;
    create table additive_register_means as
    select subcorpus,
           count(*) as document_count,
           mean(f1) as f1_mean,
           mean(f2) as f2_mean,
           mean(f3) as f3_mean,
           mean(f4) as f4_mean,
           mean(f5) as f5_mean
    from additive_scores
    group by subcorpus;
quit;

proc export data=didactic2_scores_only dbms=csv
    outfile="&whereisit/&myfolder/didactic_2_additive_scores.csv" replace;
run;

proc export data=additive_scores dbms=csv
    outfile="&whereisit/&myfolder/additive_scores_all_subcorpora.csv" replace;
run;

proc export data=additive_register_means dbms=csv
    outfile="&whereisit/&myfolder/additive_register_means.csv" replace;
run;


/* Overview of corpus */
ODS EXCLUDE NONE;
ods html file="&whereisit/&myfolder/corpus_size.html";

proc means data=base_corpus n sum mean min max stddev;
    var wcount;
run;

ods html close;
ODS EXCLUDE ALL;


/* TMDA exports */
PROC EXPORT
    DATA=WORK.scores
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/base_corpus_scores.csv"
    REPLACE;
RUN;

PROC EXPORT
    DATA=WORK.scores_only
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/base_corpus_scores_only.csv"
    REPLACE;
RUN;


/* ==========================================================================
   SECTION 8: OUTLIER IDENTIFICATION FOR DIAGNOSTIC INSPECTION
   ========================================================================== */

/* --------------------------------------------------------------------------
   Outlier handling

   Outliers are identified separately for each factor score using the IQR rule.
   Fences are pooled across all three subcorpora, and the outlier lists are
   exported with subcorpus labels for qualitative inspection.

   IMPORTANT:
   In this version of the script, the outlier-removal bypass is intentionally
   active. Therefore, outliers are NOT removed from the final statistical
   analyses or from the scores used for ranking compositions.

   The exported outlier files should be interpreted as diagnostic files.
   -------------------------------------------------------------------------- */

/* Validate the complete three-subcorpus score table before calculating pooled
   diagnostic fences or exporting outlier lists. */
proc sql noprint;
    select count(*), count(distinct filename),
           sum(missing(filename)), sum(missing(subcorpus)),
           sum(missing(f1) or missing(f2) or missing(f3)
               or missing(f4) or missing(f5)),
           sum(case when missing(subcorpus)
                         or subcorpus not in
                            ('didactic_1', 'didactic_2', 'spontaneous')
                    then 1 else 0 end),
           sum(case when subcorpus='didactic_1' then 1 else 0 end),
           sum(case when subcorpus='didactic_2' then 1 else 0 end),
           sum(case when subcorpus='spontaneous' then 1 else 0 end)
        into :group_score_rows trimmed,
             :group_score_unique trimmed,
             :group_missing_ids trimmed,
             :group_missing_labels trimmed,
             :group_missing_scores trimmed,
             :group_invalid_labels trimmed,
             :group_didactic1_rows trimmed,
             :group_didactic2_rows trimmed,
             :group_spontaneous_rows trimmed
    from additive_scores;
quit;

%macro validate_group_scores;
    %if &group_score_rows ne 5859
        or &group_score_unique ne &group_score_rows
        or &group_missing_ids ne 0
        or &group_missing_labels ne 0
        or &group_missing_scores ne 0
        or &group_invalid_labels ne 0
        or &group_didactic1_rows ne 1953
        or &group_didactic2_rows ne 1953
        or &group_spontaneous_rows ne 1953 %then %do;
        %put ERROR: Pooled outlier and group analyses require 5,859 uniquely identified complete scores, with 1,953 texts in each expected subcorpus.;
        %abort cancel;
    %end;
    %put NOTE: Three-subcorpus score input validated: 5,859 complete scores and 1,953 texts per subcorpus.;
%mend validate_group_scores;
%validate_group_scores;

%let multipl=1;


/* Identify outlier texts for each factor */
%macro identify_outliers(howmany);

%do i=1 %to &howmany;

    %let VariableOfInterest=f&i;
    %let dsn=additive_scores;

    data temp;
        set &dsn;
    run;

    proc univariate data=temp noprint;
        var &VariableOfInterest;
        output out=IQRData
            Q1=Q1
            Q3=Q3
            QRANGE=IQR;
    run;

    proc sql noprint;
        select
            Q1 - &multipl * IQR,
            Q3 + &multipl * IQR
        into
            :lowerfence trimmed,
            :upperfence trimmed
        from IQRData;
    quit;

    %put NOTE: For &VariableOfInterest, outliers are observations below &lowerfence or above &upperfence.;

    data outliers_f&i;
        set temp;
        if &VariableOfInterest gt &upperfence
            or &VariableOfInterest lt &lowerfence;
    run;

%end;

%mend identify_outliers;

%identify_outliers(&extractfactors);
quit;


/* Isolate all outlier texts for possible removal */
data outliers_to_del
    (keep=filename subcorpus &factorvars);
    set outliers_f1 - outliers_f&extractfactors;
run;

proc sort data=outliers_to_del nodupkey;
    by filename;
run;


/* Create outlier-trimmed dataset */
data base_corpus_no_outliers;
    set scores_combined;
run;

proc sql;
    delete from base_corpus_no_outliers as a
    where exists (
        select 1
        from outliers_to_del as b
        where a.filename = b.filename
    );
quit;


/* Save outlier lists by factor */
%macro export_outliers(howmany);

%do i=1 %to &howmany;

    data outliers_f&i
        (keep=filename subcorpus f&i);
        set outliers_f&i;
    run;

    proc sort data=outliers_f&i;
        by f&i;
    run;

    PROC EXPORT
        DATA=WORK.outliers_f&i
        DBMS=CSV
        OUTFILE="&whereisit/&myfolder/outliers_f&i..csv"
        REPLACE;
    RUN;

%end;

%mend export_outliers;

%export_outliers(&extractfactors);
quit;


/* Save combined outlier list */
PROC EXPORT
    DATA=WORK.outliers_to_del
    DBMS=CSV
    OUTFILE="&whereisit/&myfolder/outliers_all.csv"
    REPLACE;
RUN;


/* ========================================================================= */
/* ⚠️ OPTIONAL BYPASS: OUTLIER REMOVAL                                       */
/* ------------------------------------------------------------------------- */
/* The bypass is intentionally active in this analysis.                       */
/*                                                                           */
/* Therefore, base_corpus_no_outliers is overwritten with the full scored       */
/* corpus, and outliers are retained in the final boxplots and              */
/* ranking workflow.                                                         */
/* ========================================================================= */

data base_corpus_no_outliers;
    set scores_combined;
run;


/* ==========================================================================
   SECTION 9: CORPUS-WIDE FACTOR BOXPLOTS
   ========================================================================== */

/* Because the outlier bypass is active, base_corpus_no_outliers currently
   contains the full scored corpus, including outliers. */

/* Boxplots across the entire corpus */

ODS EXCLUDE NONE;

%macro create_boxplots(howmany);

%do i=1 %to &howmany;

    ods listing gpath="&whereisit/&myfolder/";
    ods graphics / imagename="boxplot_f&i" imagefmt=png reset=index;

    title "Corpus-wide boxplot of f&i";

    proc sgplot data=base_corpus_no_outliers;
        vbox f&i;
        yaxis label="Factor &i score";
    run;

    title;

%end;

%mend create_boxplots;

%create_boxplots(&extractfactors);

ODS EXCLUDE ALL;

/* ==========================================================================
   SECTION 10: SUBCORPUS ANOVA AND GROUP DESCRIPTIVES
   ========================================================================== */

ODS EXCLUDE NONE;

proc sql;
    create table group_analysis_sample_counts as
    select subcorpus,
           count(*) as document_count,
           count(distinct filename) as unique_filenames
    from additive_scores
    group by subcorpus
    order by subcorpus;
quit;

proc export data=group_analysis_sample_counts dbms=csv
    outfile="&whereisit/&myfolder/group_analysis_sample_counts.csv" replace;
run;

/* Remove ODS datasets left by an earlier run in the same SAS session. */
%macro clear_group_result(name=);
    %if %sysfunc(exist(work.&name)) %then %do;
        proc datasets library=work nolist;
            delete &name;
        quit;
    %end;
%mend clear_group_result;

%macro run_group_anova(howmany);
%do i=1 %to &howmany;

    %clear_group_result(name=anova_overall_f&i);
    %clear_group_result(name=anova_model_f&i);
    %clear_group_result(name=anova_fit_f&i);
    %clear_group_result(name=anova_levene_f&i);
    %clear_group_result(name=anova_welch_f&i);
    %clear_group_result(name=anova_tukey_f&i);

    ods output OverallANOVA=anova_overall_f&i
               ModelANOVA=anova_model_f&i
               FitStatistics=anova_fit_f&i
               HOVFTest=anova_levene_f&i
               Welch=anova_welch_f&i
               CLDiffs=anova_tukey_f&i;

    proc glm data=additive_scores;
        class subcorpus;
        model f&i = subcorpus;
        means subcorpus / hovtest=levene welch tukey cldiff;
    run;
    quit;
    ods output close;

    %if %sysfunc(exist(work.anova_overall_f&i))=0
        or %sysfunc(exist(work.anova_model_f&i))=0
        or %sysfunc(exist(work.anova_fit_f&i))=0
        or %sysfunc(exist(work.anova_levene_f&i))=0
        or %sysfunc(exist(work.anova_welch_f&i))=0
        or %sysfunc(exist(work.anova_tukey_f&i))=0 %then %do;
        %put ERROR: One or more ANOVA result tables were not produced for factor &i.;
        %abort cancel;
    %end;

    proc means data=additive_scores noprint;
        class subcorpus;
        var f&i;
        output out=descriptives_raw_f&i
            n=document_count
            mean=mean_score
            std=standard_deviation
            min=minimum
            max=maximum;
    run;

    data group_descriptives_f&i;
        set descriptives_raw_f&i;
        if _type_=1;
        length factor $2;
        factor=cats('f', &i);
        drop _type_ _freq_;
    run;

    proc sql noprint;
        select count(*) into :r2_schema_count trimmed
        from dictionary.columns
        where libname='WORK'
          and memname=upcase("ANOVA_FIT_F&i")
          and upcase(name)='RSQUARE'
          and type='num';
    quit;

    %if &r2_schema_count ne 1 %then %do;
        %put ERROR: The numeric RSquare column was not found in the fit-statistics table for factor &i.;
        %abort cancel;
    %end;

    data r2_subcorpus_f&i (keep=RSquare);
        set anova_fit_f&i (keep=RSquare);
        if not missing(RSquare);
    run;

    proc sql noprint;
        select count(*) into :r2_row_count trimmed
        from r2_subcorpus_f&i;
    quit;

    %if &r2_row_count ne 1 %then %do;
        %put ERROR: Expected exactly one R-square statistic for factor &i.;
        %abort cancel;
    %end;

    proc export data=anova_overall_f&i dbms=csv
        outfile="&whereisit/&myfolder/anova_overall_f&i..csv" replace;
    run;
    proc export data=anova_model_f&i dbms=csv
        outfile="&whereisit/&myfolder/anova_subcorpus_f&i..csv" replace;
    run;
    proc export data=anova_fit_f&i dbms=csv
        outfile="&whereisit/&myfolder/anova_fit_f&i..csv" replace;
    run;
    proc export data=r2_subcorpus_f&i dbms=csv
        outfile="&whereisit/&myfolder/r2_subcorpus_f&i..csv" replace;
    run;
    proc export data=anova_levene_f&i dbms=csv
        outfile="&whereisit/&myfolder/anova_levene_f&i..csv" replace;
    run;
    proc export data=anova_welch_f&i dbms=csv
        outfile="&whereisit/&myfolder/anova_welch_f&i..csv" replace;
    run;
    proc export data=anova_tukey_f&i dbms=csv
        outfile="&whereisit/&myfolder/tukey_subcorpus_f&i..csv" replace;
    run;
    proc export data=group_descriptives_f&i dbms=csv
        outfile="&whereisit/&myfolder/group_descriptives_f&i..csv" replace;
    run;

%end;
%mend run_group_anova;

%run_group_anova(&extractfactors);

/* ==========================================================================
   SECTION 11: SUBCORPUS BOXPLOTS AND SCORE-POLE MOSAICS
   ========================================================================== */

/* Reshape the five scores and classify each text relative to the base zero
   point. Zero is a standardised reference, not an absolute linguistic cutoff. */
data factor_scores_long;
    set additive_scores;
    length factor $2 score_category $16;
    array factor_values {*} &factorvars;
    do _i=1 to dim(factor_values);
        factor=cats('f', _i);
        score=factor_values[_i];
        if missing(score) then do;
            put "ERROR: Missing score encountered during pole classification.";
            abort cancel;
        end;
        if score < 0 then do;
            score_category='below_zero';
            score_position=-1;
        end;
        else if score = 0 then do;
            score_category='exactly_zero';
            score_position=0;
        end;
        else if score > 0 then do;
            score_category='above_zero';
            score_position=1;
        end;
        else do;
            put "ERROR: Score could not be assigned to a pole category.";
            abort cancel;
        end;
        output;
    end;
    keep filename subcorpus factor score score_category score_position;
run;

proc sort data=factor_scores_long;
    by factor subcorpus score_position;
run;

proc sql;
    create table pole_mosaic_counts as
    select counts.factor,
           counts.subcorpus,
           counts.score_category,
           counts.document_count,
           groups.group_count,
           100 * counts.document_count / groups.group_count
               as percent_within_subcorpus format=8.2
    from (
        select factor, subcorpus, score_category,
               count(*) as document_count
        from factor_scores_long
        group by factor, subcorpus, score_category
    ) as counts
    inner join (
        select factor, subcorpus, count(*) as group_count
        from factor_scores_long
        group by factor, subcorpus
    ) as groups
        on counts.factor=groups.factor
        and counts.subcorpus=groups.subcorpus
    order by counts.factor, counts.subcorpus, counts.score_category;
quit;

proc export data=pole_mosaic_counts dbms=csv
    outfile="&whereisit/&myfolder/pole_mosaic_counts.csv" replace;
run;

ods graphics on;

%macro create_group_boxplots(howmany);
%do i=1 %to &howmany;
    ods listing gpath="&whereisit/&myfolder/";
    ods graphics / imagename="group_boxplot_f&i" imagefmt=png reset=index;
    title "Factor &i scores by subcorpus";
    proc sgplot data=additive_scores;
        vbox f&i / category=subcorpus;
        xaxis label="Subcorpus";
        yaxis label="Factor &i score";
    run;
    title;
%end;
%mend create_group_boxplots;

%create_group_boxplots(&extractfactors);

%macro create_score_mosaics(howmany);
%do i=1 %to &howmany;
    ods listing gpath="&whereisit/&myfolder/";
    ods graphics / imagename="mosaic_f&i" imagefmt=png reset=index;
    title "Factor &i score poles by subcorpus";
    proc freq data=factor_scores_long order=data;
        where factor="f&i";
        tables subcorpus*score_category / plots=mosaicplot;
    run;
    title;
%end;
%mend create_score_mosaics;

%create_score_mosaics(&extractfactors);

ODS GRAPHICS OFF;
ODS EXCLUDE ALL;

/* END OF PROGRAM */