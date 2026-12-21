/* Create a non-destructive ZIP archive of the folder containing this saved
   SAS Studio programme. Configure the SAS OnDemand username below. */

%let zip_sas_user = u63529080;

%let zip_utility_error=0;

data _null_;
    length program_path source_dir home_dir archive_dir archive_path $4096
           folder_name home_user $512;
    program_path=strip(symget('_SASPROGRAMFILE'));
    home_user=strip(symget('zip_sas_user'));

    if missing(home_user) or not prxmatch('/^[A-Za-z0-9_]+$/', strip(home_user)) then do;
        putlog 'ERROR: Configure zip_sas_user as a valid SAS OnDemand account name.';
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    if missing(program_path) then do;
        putlog 'ERROR: Save this programme on the SAS server and run it from SAS Studio.';
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    invalid_path=0;
    if substr(program_path, 1, 1) ne '/' then invalid_path=1;
    if scan(program_path, 1, '/') ne 'home' then invalid_path=1;
    do path_part=1 to countw(program_path, '/');
        if scan(program_path, path_part, '/') in ('.', '..') then invalid_path=1;
    end;

    home_dir=cats('/home/', strip(home_user));
    if index(program_path, cats(home_dir, '/')) ne 1 then do;
        putlog 'ERROR: The saved programme path must be inside the configured account home: ' home_dir;
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    last_separator=findc(program_path, '/', 'b');
    if last_separator <= 1 then invalid_path=1;

    if invalid_path then do;
        putlog 'ERROR: The saved programme path must be a normalised absolute path under /home/<user>/.';
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    source_dir=substr(program_path, 1, last_separator-1);
    last_separator=findc(source_dir, '/', 'b');
    if last_separator < 1 then do;
        putlog 'ERROR: Could not determine the folder containing this programme.';
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    folder_name=substr(source_dir, last_separator+1);
    if missing(folder_name) or missing(home_user)
       or source_dir=home_dir
       or index(source_dir, cats(home_dir, '/')) ne 1 then do;
        putlog 'ERROR: The programme must be saved inside a named folder under /home/<user>/.';
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    archive_dir=cats(home_dir, '/zip');
    archive_path=cats(archive_dir, '/output_', strip(folder_name), '.zip');
    if source_dir=archive_dir
       or index(archive_dir, cats(source_dir, '/'))=1 then do;
        putlog 'ERROR: The archive destination must not be inside the folder being archived.';
        call symputx('zip_utility_error', 1, 'G');
        stop;
    end;

    call symputx('zip_program_path', program_path, 'G');
    call symputx('zip_source_dir', source_dir, 'G');
    call symputx('zip_archive_dir', archive_dir, 'G');
    call symputx('zip_archive_path', archive_path, 'G');
run;

%if &syserr > 4 or &zip_utility_error ne 0 %then %do;
    %abort cancel;
%end;

/* Require accessible source and destination directories. Do not create the
   destination directory or replace an existing archive. */
%let zip_preflight_ok=0;
data _null_;
    length program_path source_dir archive_dir archive_path $4096 message $512;
    preflight_ok=1;
    program_path=symget('zip_program_path');
    source_dir=symget('zip_source_dir');
    archive_dir=symget('zip_archive_dir');
    archive_path=symget('zip_archive_path');

    rc=filename('prgref', program_path);
    if rc ne 0 or fexist('prgref')=0 then do;
        putlog 'ERROR: The saved programme file cannot be verified.';
        preflight_ok=0;
        call symputx('zip_utility_error', 1, 'G');
    end;
    rc=filename('prgref');

    rc=filename('srcdir', source_dir);
    did=dopen('srcdir');
    if rc ne 0 or did=0 then do;
        putlog 'ERROR: The source folder cannot be opened: ' source_dir;
        preflight_ok=0;
        call symputx('zip_utility_error', 1, 'G');
    end;
    else rc=dclose(did);
    rc=filename('srcdir');

    rc=filename('zipdir', archive_dir);
    did=dopen('zipdir');
    if rc ne 0 or did=0 then do;
        putlog 'ERROR: Create the destination folder before running this programme: ' archive_dir;
        preflight_ok=0;
        call symputx('zip_utility_error', 1, 'G');
    end;
    else rc=dclose(did);
    rc=filename('zipdir');

    rc=filename('archref', archive_path);
    did=dopen('archref');
    if fexist('archref') ne 0 or did ne 0 then do;
        putlog 'ERROR: Refusing to overwrite the existing archive or destination: ' archive_path;
        preflight_ok=0;
        call symputx('zip_utility_error', 1, 'G');
    end;
    if did ne 0 then rc=dclose(did);
    rc=filename('archref');
    call symputx('zip_preflight_ok', preflight_ok, 'G');
run;

%if &zip_utility_error ne 0 or &zip_preflight_ok ne 1 %then %do;
    %abort cancel;
%end;

%put NOTE: Source folder: &zip_source_dir;
%put NOTE: New archive: &zip_archive_path;

/* Discard temporary tables left by an earlier invocation in this SAS session. */
%if %sysfunc(exist(work.zip_tree)) %then %do;
    proc datasets library=work nolist;
        delete zip_tree;
    quit;
%end;
%if %sysfunc(exist(work.zip_manifest)) %then %do;
    proc datasets library=work nolist;
        delete zip_manifest;
    quit;
%end;
%if %sysfunc(exist(work.zip_archive_members)) %then %do;
    proc datasets library=work nolist;
        delete zip_archive_members;
    quit;
%end;

/* Build a queue of directories and files. The MODIFY/OUTPUT pattern appends
   discovered entries so nested folders are visited without shell commands. */
data zip_tree;
    length root $4096 relative_dir $4096 entry $512 is_directory level 8;
    root=symget('zip_source_dir');
    relative_dir='';
    entry='';
    is_directory=1;
    level=0;
    output;
    stop;
run;

%if &syserr > 4 %then %do;
    %put ERROR: Could not initialise the source directory queue.;
    %abort cancel;
%end;

data zip_tree;
    modify zip_tree;
    length full_path $8192;

    full_path=catx('/', root, relative_dir, entry);
    rc=filename('entryref', full_path);
    did=dopen('entryref');

    if did=0 then do;
        if missing(entry) then do;
            putlog 'ERROR: A source directory could not be opened: ' full_path;
            abort cancel;
        end;

        fid=fopen('entryref', 'I', 1, 'B');
        if fid=0 then do;
            putlog 'ERROR: A source entry is inaccessible or not a readable file: ' full_path;
            abort cancel;
        end;
        rc=fclose(fid);
        is_directory=0;
        replace;
    end;
    else do;
        if level ge 64 then do;
            putlog 'ERROR: The folder tree exceeds the supported depth of 64: ' full_path;
            abort cancel;
        end;

        if not missing(entry) then do;
            relative_dir=catx('/', relative_dir, entry);
            entry='';
            is_directory=1;
            level=level+1;
        end;
        replace;

        do i=1 to dnum(did);
            entry=dread(did, i);
            if missing(entry) then do;
                putlog 'ERROR: SAS could not read an entry in source directory: ' full_path;
                abort cancel;
            end;
            if entry not in ('.', '..') then do;
                is_directory=0;
                output;
            end;
        end;
        rc=dclose(did);
    end;

    rc=filename('entryref');
run;

%if &syserr > 4 %then %do;
    %put ERROR: Could not complete source directory traversal.;
    %abort cancel;
%end;

/* ZIP member names are passed through the FILENAME ZIP host options. Refuse
   quote and line-break characters rather than misaddressing an archive entry. */
data zip_manifest;
    set zip_tree(where=(is_directory=0));
    length source_path member_path $8192;
    source_path=catx('/', root, relative_dir, entry);
    member_path=catx('/', relative_dir, entry);

    if index(member_path, "'") ne 0
       or index(member_path, '"') ne 0
       or indexc(member_path, '0A0D'x) ne 0 then do;
        putlog 'ERROR: A source filename contains a character unsupported by this utility: ' member_path;
        abort cancel;
    end;
    keep source_path member_path;
run;

%if &syserr > 4 %then %do;
    %put ERROR: Could not build the source file manifest.;
    %abort cancel;
%end;

%let zip_file_count=-1;
proc sql noprint;
    select count(*) into :zip_file_count trimmed
    from zip_manifest;
quit;

%if &sqlrc ne 0 or &zip_file_count < 0 %then %do;
    %put ERROR: Could not count files in the source manifest.;
    %abort cancel;
%end;

%if &zip_file_count=0 %then %do;
    %put ERROR: No source files were found; no archive was created.;
    %abort cancel;
%end;

/* FCOPY streams each source file into a member while retaining the source.
   A failed copy is reported; any partial archive is deliberately left in
   place for inspection rather than being removed automatically. */
%let zip_copy_failures=0;
%let zip_copied_count=0;

data _null_;
    set zip_manifest end=last;
    length archive_path $4096 options message $8192;
    retain copied_count failure_count 0;
    archive_path=symget('zip_archive_path');

    in_rc=filename('zipin', strip(source_path), 'DISK', 'lrecl=1 recfm=n');
    if in_rc ne 0 then do;
        message=sysmsg();
        putlog 'ERROR: Could not assign the source file: ' source_path in_rc= message=;
        failure_count=failure_count+1;
    end;
    else do;
        options=cats("lrecl=1 recfm=n member='", strip(member_path), "'");
        out_rc=filename('zipout', strip(archive_path), 'ZIP', strip(options));
        if out_rc ne 0 then do;
            message=sysmsg();
            putlog 'ERROR: Could not assign the archive member: ' member_path out_rc= message=;
            failure_count=failure_count+1;
        end;
        else do;
            copy_rc=fcopy('zipin', 'zipout');
            if copy_rc ne 0 then do;
                message=sysmsg();
                putlog 'ERROR: Copy to archive failed for: ' member_path copy_rc= message=;
                failure_count=failure_count+1;
            end;
            else copied_count=copied_count+1;
        end;
    end;

    rc=filename('zipin');
    rc=filename('zipout');

    if last then do;
        call symputx('zip_copy_failures', failure_count, 'G');
        call symputx('zip_copied_count', copied_count, 'G');
    end;
run;

%if &syserr > 4 or &zip_copy_failures ne 0 or &zip_copied_count ne &zip_file_count %then %do;
    %put ERROR: File copying did not complete successfully. Failed copies: &zip_copy_failures; copied: &zip_copied_count of &zip_file_count.;
    %put ERROR: The archive may be incomplete: &zip_archive_path;
    %abort cancel;
%end;

/* Reopen the archive and compare its file members with the source manifest. */
data zip_archive_members;
    length archive_path $4096 member_path $8192;
    archive_path=symget('zip_archive_path');
    rc=filename('ziplist', strip(archive_path), 'ZIP');
    if rc ne 0 then do;
        putlog 'ERROR: Could not reopen the created ZIP archive for verification.';
        abort cancel;
    end;

    did=dopen('ziplist');
    if did=0 then do;
        putlog 'ERROR: The created ZIP archive could not be read: ' archive_path;
        abort cancel;
    end;

    do i=1 to dnum(did);
        member_path=dread(did, i);
        if missing(member_path) then do;
            putlog 'ERROR: SAS could not read an archive member name.';
            abort cancel;
        end;
        if substr(strip(member_path), lengthn(strip(member_path)), 1) ne '/' then output;
    end;
    rc=dclose(did);
    rc=filename('ziplist');
    keep member_path;
run;

%if &syserr > 4 %then %do;
    %put ERROR: Could not read the archive member list for verification.;
    %abort cancel;
%end;

%let zip_archive_count=-1;
%let zip_missing_count=-1;
%let zip_extra_count=-1;
proc sql noprint;
    select count(*) into :zip_archive_count trimmed
    from zip_archive_members;

    select count(*) into :zip_missing_count trimmed
    from zip_manifest as expected
    left join zip_archive_members as actual
        on expected.member_path=actual.member_path
    where missing(actual.member_path);

    select count(*) into :zip_extra_count trimmed
    from zip_archive_members as actual
    left join zip_manifest as expected
        on actual.member_path=expected.member_path
    where missing(expected.member_path);
quit;

%if &sqlrc ne 0
    or &zip_archive_count < 0
    or &zip_missing_count < 0
    or &zip_extra_count < 0
    or &zip_archive_count ne &zip_file_count
    or &zip_missing_count ne 0
    or &zip_extra_count ne 0 %then %do;
    %put ERROR: ZIP membership verification failed. Expected &zip_file_count files; found &zip_archive_count, missing &zip_missing_count, extra &zip_extra_count.;
    %put ERROR: The archive may be incomplete and was not deleted: &zip_archive_path;
    %abort cancel;
%end;

%put NOTE: ZIP creation and member-list verification succeeded for &zip_copied_count files.;
%put NOTE: Archive: &zip_archive_path;