-- Requires real pilot seed. Does not retain synthetic fixtures.
BEGIN;
SET LOCAL search_path TO quant_mkt,public;
DO $$
DECLARE f uuid; other_f uuid; snap uuid; entry uuid; section uuid; k uuid; e uuid;
BEGIN
    SELECT id INTO STRICT f FROM faculty WHERE slug='giovanni-compiani';
    IF (SELECT count(*) FROM education WHERE faculty_id=f) <> 5 THEN RAISE EXCEPTION 'Expected five degrees'; END IF;
    IF EXISTS(SELECT 1 FROM education WHERE faculty_id=f AND graduation_year IS NOT NULL) THEN RAISE EXCEPTION 'Invented graduation dates'; END IF;
    IF (SELECT count(*) FROM education_evidence ee JOIN education ed ON ed.id=ee.education_id WHERE ed.faculty_id=f AND origin='about') <> 5 THEN RAISE EXCEPTION 'About education provenance missing'; END IF;
    IF (SELECT count(*) FROM research_source_entries WHERE faculty_id=f AND origin='faculty_site') <> 13 THEN RAISE EXCEPTION 'Expected 13 site entries'; END IF;
    IF NOT EXISTS(SELECT 1 FROM research_source_entries WHERE faculty_id=f AND jsonb_array_length(keywords_raw)>0) THEN RAISE EXCEPTION 'Paper keywords lost'; END IF;
    IF EXISTS(SELECT 1 FROM faculty_keywords WHERE faculty_id=f AND origin_kind='declared_keyword') THEN RAISE EXCEPTION 'Paper keywords promoted to faculty keywords'; END IF;
    IF (SELECT count(*) FROM research_reconciliations WHERE faculty_id=f AND status='matched') <> 1 THEN RAISE EXCEPTION 'Expected exact publisher match'; END IF;
    IF (SELECT count(*) FROM research_reconciliations WHERE faculty_id=f AND status='uncertain') <> 1 THEN RAISE EXCEPTION 'Preprint must remain unresolved'; END IF;
    IF (SELECT count(*) FROM faculty_directory WHERE id=f) <> 1 THEN RAISE EXCEPTION 'Verified pilot missing from directory'; END IF;
    SELECT snapshot_id,id INTO snap,entry FROM research_source_entries WHERE faculty_id=f LIMIT 1;
    INSERT INTO faculty(slug,display_name) VALUES('test-only-other-owner','Test owner') RETURNING id INTO other_f;
    BEGIN
        INSERT INTO research_reconciliations(faculty_id,site_entry_id,status,reason) VALUES(other_f,entry,'site_only','Wrong owner');
        RAISE EXCEPTION 'Cross-faculty research reconciliation accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL; END;
    BEGIN
        INSERT INTO research_source_entries(faculty_id,snapshot_id,origin,entry_key,locator,title_raw,match_status) VALUES(f,snap,'faculty_site','test-invalid','test','Invalid','matched');
        RAISE EXCEPTION 'Matched entry without version accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    BEGIN
        INSERT INTO research_reconciliations(faculty_id,site_entry_id,status,reason) VALUES(f,entry,'matched','Missing API side');
        RAISE EXCEPTION 'Matched reconciliation without API side accepted';
    EXCEPTION WHEN check_violation THEN NULL; END;
    SELECT id INTO section FROM faculty_profile_sections WHERE faculty_id=f LIMIT 1;
    SELECT id INTO k FROM keywords LIMIT 1;
    SELECT id INTO e FROM evidence LIMIT 1;
    BEGIN
        INSERT INTO faculty_keywords(faculty_id,keyword_id,scope,evidence_id,profile_section_id) VALUES(other_f,k,'career',e,section);
        RAISE EXCEPTION 'Cross-faculty profile section accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL; END;
    RAISE NOTICE 'PASS: five About degrees, missing years, paper keyword scope, site/API versions, owner FKs, publication view';
END $$;
ROLLBACK;
