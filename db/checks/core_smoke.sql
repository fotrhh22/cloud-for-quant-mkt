-- Run after schema and seeds. All synthetic fixtures are rolled back.
BEGIN;
SET LOCAL search_path TO quant_mkt, public;
DO $$
DECLARE
    f uuid; u uuid; u2 uuid; a uuid; s uuid; snap uuid; e uuid;
    w uuid; v uuid; k uuid; summary_content jsonb;
BEGIN
    IF (SELECT count(*) FROM universities) <> 35 THEN RAISE EXCEPTION 'Expected 35 universities'; END IF;
    IF (SELECT count(*) FROM keywords) <> 24 THEN RAISE EXCEPTION 'Expected 24 keywords'; END IF;
    IF (SELECT count(*) FROM sources WHERE source_type='official_directory') <> 35 THEN
        RAISE EXCEPTION 'Expected 35 directory sources'; END IF;
    SELECT id INTO u FROM universities WHERE scope_order=1;
    SELECT id INTO u2 FROM universities WHERE scope_order=2;
    SELECT id INTO k FROM keywords WHERE slug='pricing';
    INSERT INTO faculty(slug,display_name,research_class,inclusion_status,inclusion_reason,verified_at)
        VALUES ('test-only','Test Faculty','quant','included','Synthetic fixture',now()) RETURNING id INTO f;
    INSERT INTO affiliations(faculty_id,university_id,title_raw,academic_rank,is_primary,verified_at)
        VALUES(f,u,'Associate Professor of Marketing','associate',true,now()) RETURNING id INTO a;
    INSERT INTO affiliations(faculty_id,university_id,title_raw,academic_rank,appointment_type,verified_at)
        VALUES(f,u2,'Joint Professor','associate','joint',now());
    IF EXISTS(SELECT 1 FROM public_faculty WHERE id=f) THEN RAISE EXCEPTION 'Unproven faculty leaked'; END IF;
    INSERT INTO sources(url,source_type,faculty_id) VALUES('https://example.test/profile','official_profile',f) RETURNING id INTO s;
    INSERT INTO source_snapshots(source_id,content_sha256,extracted_text)
        VALUES(s,repeat('a',64),'Synthetic research profile') RETURNING id INTO snap;
    INSERT INTO evidence(snapshot_id,locator,excerpt,extraction_method)
        VALUES(snap,'Profile','Synthetic profile evidence','manual') RETURNING id INTO e;
    INSERT INTO fact_assertions(faculty_id,field_key,value,evidence_id,status,reviewed_at,reviewer)
        VALUES(f,'display_name','"Test Faculty"',e,'verified',now(),'smoke'),
              (f,'research_class','"quant"',e,'verified',now(),'smoke');
    INSERT INTO fact_assertions(affiliation_id,field_key,value,evidence_id,status,reviewed_at,reviewer)
        VALUES(a,'appointment',jsonb_build_object('university_id',u,'title_raw','Associate Professor of Marketing',
            'academic_rank','associate','is_current',true),e,'verified',now(),'smoke');
    IF NOT EXISTS(SELECT 1 FROM public_faculty WHERE id=f) THEN RAISE EXCEPTION 'Verified associate hidden'; END IF;
    IF (SELECT count(*) FROM faculty_directory WHERE id=f) <> 1 THEN RAISE EXCEPTION 'Unproven joint appointment leaked'; END IF;
    UPDATE affiliations SET title_raw='Changed Title' WHERE id=a;
    IF EXISTS(SELECT 1 FROM public_faculty WHERE id=f) THEN RAISE EXCEPTION 'Outdated appointment evidence accepted'; END IF;
    UPDATE affiliations SET title_raw='Associate Professor of Marketing' WHERE id=a;
    BEGIN
        INSERT INTO affiliations(faculty_id,university_id,title_raw,academic_rank)
            VALUES(f,u,'Duplicate','full');
        RAISE EXCEPTION 'Duplicate current appointment accepted';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    BEGIN
        INSERT INTO education(faculty_id,institution_name_raw,degree_level,graduation_year)
            VALUES(f,'Test University','doctorate',0);
        RAISE EXCEPTION 'Invalid graduation year accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    BEGIN
        INSERT INTO education(faculty_id,institution_name_raw,degree_level)
            VALUES('00000000-0000-0000-0000-000000000000','Test University','masters');
        RAISE EXCEPTION 'Orphan education accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL; END;
    INSERT INTO research_works(canonical_title,abstract) VALUES('Pricing Test','Platform pricing') RETURNING id INTO w;
    INSERT INTO work_versions(work_id,version_key,title,version_type,doi,release_year,release_date)
        VALUES(w,'published','Pricing Test','published','10.1234/test',2026,'2026-12-01') RETURNING id INTO v;
    INSERT INTO work_versions(work_id,version_key,title,version_type) VALUES(w,'wp','Pricing Test','working_paper');
    BEGIN
        INSERT INTO work_versions(work_id,version_key,title,version_type,doi)
            VALUES(w,'duplicate','Pricing Test','published','10.1234/test');
        RAISE EXCEPTION 'Duplicate DOI accepted';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    BEGIN
        INSERT INTO work_versions(work_id,version_key,title,version_type,release_year,release_date)
            VALUES(w,'bad-date','Pricing Test','published',2025,'2026-01-01');
        RAISE EXCEPTION 'Mismatched year/date accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    INSERT INTO work_authors(version_id,author_position,name_raw,faculty_id,match_status)
        VALUES(v,1,'Test Faculty',f,'verified');
    BEGIN
        INSERT INTO assets(kind,faculty_id,source_id,original_url,storage_key)
            VALUES('faculty_photo',f,s,'https://example.test/photo.jpg','unapproved-copy');
        RAISE EXCEPTION 'Unapproved asset copy accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    BEGIN
        INSERT INTO faculty_keywords(faculty_id,keyword_id,scope,evidence_id)
            VALUES(f,k,'recent',e);
        RAISE EXCEPTION 'Recent keyword without period accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    BEGIN
        INSERT INTO fact_assertions(faculty_id,affiliation_id,field_key,value,evidence_id)
            VALUES(f,a,'bad','null',e);
        RAISE EXCEPTION 'Multiple assertion targets accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    summary_content := '{"research_overview":"Test","methods":[],"recent_research":"Test","limitations":[]}';
    INSERT INTO faculty_summaries(faculty_id,content,as_of_date,recent_period_start,input_sha256,model_name,prompt_version,status,is_current)
        VALUES(f,summary_content,'2026-12-10','2023-12-10',repeat('b',64),'fixture','v1','verified',true);
    BEGIN
        INSERT INTO faculty_summaries(faculty_id,content,as_of_date,recent_period_start,input_sha256,model_name,prompt_version,status,is_current)
            VALUES(f,summary_content,'2026-12-10','2023-12-10',repeat('c',64),'fixture','v1','verified',true);
        RAISE EXCEPTION 'Two current summaries accepted';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    IF NOT EXISTS(SELECT 1 FROM research_works WHERE id=w AND search_document @@ plainto_tsquery('english','pricing'))
        THEN RAISE EXCEPTION 'Full-text search failed'; END IF;
    RAISE NOTICE 'PASS: seeds, publication evidence, associate rank, joint appointments, FK, dates, DOI, assets, tags, summaries, FTS';
END $$;
ROLLBACK;
