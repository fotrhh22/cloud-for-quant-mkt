-- Full snapshot; only derived data is updated. Failing any assertion rolls back the entire run.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL search_path = pg_temp, quant_mkt, public;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
SELECT pg_advisory_xact_lock(62044301);
CREATE TEMP TABLE raw ON COMMIT DROP AS SELECT * FROM quant_mkt.copilot_source_rows;
DO $$
BEGIN
 IF NOT EXISTS(SELECT FROM raw WHERE source_key LIKE 'ssrn:%') OR
    NOT EXISTS(SELECT FROM raw WHERE source_key LIKE 'faculty:%') OR
    NOT EXISTS(SELECT FROM raw WHERE source_key LIKE 'journal:%') OR
    EXISTS(SELECT FROM raw WHERE source_key IS NULL OR nullif(trim(title),'') IS NULL)
 THEN RAISE EXCEPTION 'Incomplete research snapshot'; END IF;
 IF EXISTS(SELECT FROM raw WHERE doi IS NOT NULL GROUP BY doi HAVING count(distinct openalex_id)>1)
 OR EXISTS(SELECT FROM raw WHERE openalex_id IS NOT NULL GROUP BY openalex_id HAVING count(distinct doi)>1)
 THEN RAISE EXCEPTION 'Conflicting DOI/OpenAlex assignment requires review'; END IF;
END $$;
-- A journal DOI can identify a faculty record that has only an OpenAlex ID.
-- Never fold conflicting strong IDs based on a similar title.
CREATE TEMP TABLE resolved ON COMMIT DROP AS
WITH identified AS (
 SELECT *,coalesce(CASE WHEN source_key LIKE 'ssrn:%' THEN source_key END,'doi:'||doi,
  CASE WHEN openalex_id IS NOT NULL THEN 'doi:'||max(doi) OVER(PARTITION BY openalex_id) END,
  'oa:'||openalex_id) strong_id FROM raw
), titles AS (
 SELECT title_key,count(distinct strong_id) n,min(strong_id) sole FROM identified GROUP BY title_key
)
SELECT i.*,coalesce(strong_id,CASE WHEN n=1 THEN sole WHEN n=0 THEN 'title:'||title_key END,source_key) paper_id,
 n>1 ambiguous FROM identified i JOIN titles USING(title_key);
ANALYZE resolved;

-- Preserve the longest abstract, journal publication metadata and all keyword IDs.
CREATE TEMP TABLE merged ON COMMIT DROP AS
WITH metadata AS (
 SELECT DISTINCT ON (paper_id) paper_id,title,journal,year,publication_date,url
 FROM resolved ORDER BY paper_id,(source_key LIKE 'journal:%') DESC,publication_date NULLS LAST,source_key
), best AS (
 SELECT DISTINCT ON (paper_id) paper_id,abstract FROM resolved
 ORDER BY paper_id,length(abstract) DESC NULLS LAST,source_key
), ids AS (
 SELECT paper_id,max(doi) doi,max(openalex_id) openalex_id FROM resolved GROUP BY paper_id
), words AS (
 SELECT DISTINCT ON (paper_id, k->>'id') paper_id, k->>'id' id,
 coalesce(k->>'name',k->>'display_name') name, (k->>'score')::real score
 FROM resolved CROSS JOIN LATERAL jsonb_array_elements(keywords) k
 ORDER BY paper_id,k->>'id',(k->>'score')::real DESC NULLS LAST,source_key
), kw AS (
 SELECT paper_id,jsonb_agg(jsonb_strip_nulls(jsonb_build_object('id',id,'name',name,'score',score))
 ORDER BY score DESC NULLS LAST,name,id) keywords,string_agg(name,' ' ORDER BY id) terms
 FROM words GROUP BY paper_id
)
SELECT m.*,b.abstract,i.doi,i.openalex_id,coalesce(k.keywords,'[]') keywords,
 setweight(to_tsvector('english',m.title),'A') ||
 setweight(to_tsvector('english',coalesce(b.abstract,'')),'B') ||
 to_tsvector('english',coalesce(k.terms,'')) search_vector
FROM metadata m JOIN best b USING(paper_id) JOIN ids i USING(paper_id) LEFT JOIN kw k USING(paper_id);
CREATE TEMP TABLE links ON COMMIT DROP AS
 SELECT DISTINCT paper_id,unnest(faculty_ids) faculty_id FROM resolved;
CREATE TEMP TABLE people ON COMMIT DROP AS
WITH freq AS (
 SELECT faculty_id,k->>'id' id,min(k->>'name') name,count(*) papers
 FROM links JOIN merged USING(paper_id) CROSS JOIN LATERAL jsonb_array_elements(keywords) k
 GROUP BY faculty_id,k->>'id'
), tags AS (
 SELECT faculty_id,jsonb_agg(jsonb_build_object('id',id,'name',name,'count',papers)
 ORDER BY papers DESC,name,id) keywords,string_agg(name,' ' ORDER BY id) terms FROM freq GROUP BY faculty_id
)
SELECT f.faculty_id,f.payload->>'name' name,f.university_id,u.payload->>'name' university,
 u.payload->>'business_school' business_school,f.payload->>'title_raw' rank,b.text_en bio,
 coalesce(t.keywords,'[]') keywords,
 setweight(to_tsvector('simple',f.payload->>'name'),'A') ||
 to_tsvector('english',concat_ws(' ',u.payload->>'name',u.payload->>'business_school',b.text_en,t.terms)) search_vector
FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.directory_universities u USING(university_id)
LEFT JOIN quant_mkt.faculty_biographies b USING(faculty_id) LEFT JOIN tags t USING(faculty_id);

DO $$
BEGIN
 IF (SELECT count(*) FROM resolved)<>(SELECT count(*) FROM raw)
 OR (SELECT count(*) FROM people)<>(SELECT count(*) FROM quant_mkt.directory_faculty_records)
 -- Allow small upstream corrections but abort on >1% faculty source or link loss.
 OR EXISTS(SELECT FROM quant_mkt.paper_search_sources s WHERE s.source_key LIKE 'journal:%'
           AND NOT EXISTS(SELECT FROM resolved r WHERE r.source_key=s.source_key))
 OR (SELECT count(*) FROM quant_mkt.paper_search_sources s WHERE s.source_key LIKE 'faculty:%'
     AND NOT EXISTS(SELECT FROM resolved r WHERE r.source_key=s.source_key))
    > (SELECT count(*)/100 FROM quant_mkt.paper_search_sources WHERE source_key LIKE 'faculty:%')
 OR (SELECT count(*) FROM quant_mkt.paper_faculty_map f WHERE f.paper_id NOT LIKE 'ssrn:%'
     AND NOT EXISTS(SELECT FROM links l WHERE l.paper_id=f.paper_id AND l.faculty_id=f.faculty_id))
    > (SELECT count(*)/100 FROM quant_mkt.paper_faculty_map WHERE paper_id NOT LIKE 'ssrn:%')
 OR EXISTS(SELECT FROM quant_mkt.faculty_search f WHERE NOT EXISTS(SELECT FROM people p WHERE p.faculty_id=f.faculty_id))
 THEN RAISE EXCEPTION 'Missing source rows or faculty. Review removals before rebuilding'; END IF;
END $$;

-- Reconcile expired records only in the derived projection.
DELETE FROM quant_mkt.paper_faculty_map f WHERE NOT EXISTS (SELECT FROM links l WHERE l.paper_id=f.paper_id AND l.faculty_id=f.faculty_id);
DELETE FROM quant_mkt.paper_search_sources s WHERE NOT EXISTS (SELECT FROM resolved r WHERE r.source_key=s.source_key);
DELETE FROM quant_mkt.paper_search p WHERE NOT EXISTS (SELECT FROM merged m WHERE m.paper_id=p.paper_id);
-- Do not reset existing embeddings on an unchanged snapshot.
INSERT INTO quant_mkt.paper_search AS p(paper_id,title,journal,year,publication_date,url,abstract,doi,openalex_id,keywords,search_vector)
 SELECT * FROM merged
ON CONFLICT (paper_id) DO UPDATE SET
 (embedding,embedding_hash,embedding_model) = (
   SELECT p.embedding,p.embedding_hash,p.embedding_model
   WHERE (p.title,p.abstract,p.keywords) IS NOT DISTINCT FROM
         (excluded.title,excluded.abstract,excluded.keywords)
 ),
 title=excluded.title,journal=excluded.journal,year=excluded.year,publication_date=excluded.publication_date,
 url=excluded.url,abstract=excluded.abstract,doi=excluded.doi,openalex_id=excluded.openalex_id,
 keywords=excluded.keywords,search_vector=excluded.search_vector,updated_at=now()
WHERE (p.title,p.journal,p.year,p.publication_date,p.url,p.abstract,p.doi,p.openalex_id,p.keywords,p.search_vector)
 IS DISTINCT FROM (excluded.title,excluded.journal,excluded.year,excluded.publication_date,excluded.url,excluded.abstract,excluded.doi,excluded.openalex_id,excluded.keywords,excluded.search_vector);
-- Suppress an SSRN version in unrestricted searches only for a verified identifier match.
WITH matches AS (
 SELECT 'ssrn:'||s.id AS sid,coalesce(d.paper_id,o.paper_id) AS pub
 FROM quant_mkt.ssrn_works s
 LEFT JOIN merged d ON d.doi=lower(s.publication->>'doi')
 LEFT JOIN merged o ON o.openalex_id=upper(regexp_replace(s.id,'^.*/',''))
 WHERE s.active AND s.id=s.representative
)
UPDATE quant_mkt.paper_search p SET published_id=m.pub FROM matches m
 WHERE p.paper_id=m.sid AND p.published_id IS DISTINCT FROM m.pub;
INSERT INTO quant_mkt.faculty_search AS f(faculty_id,name,university_id,university,business_school,rank,bio,keywords,search_vector)
 SELECT * FROM people
ON CONFLICT(faculty_id) DO UPDATE SET
 name=excluded.name,university_id=excluded.university_id,university=excluded.university,
 business_school=excluded.business_school,rank=excluded.rank,bio=excluded.bio,
 keywords=excluded.keywords,search_vector=excluded.search_vector,updated_at=now()
WHERE (f.name,f.university_id,f.university,f.business_school,f.rank,f.bio,f.keywords,f.search_vector)
 IS DISTINCT FROM (excluded.name,excluded.university_id,excluded.university,excluded.business_school,excluded.rank,excluded.bio,excluded.keywords,excluded.search_vector);
INSERT INTO quant_mkt.paper_search_sources SELECT DISTINCT source_key,paper_id FROM resolved
 ON CONFLICT(source_key) DO NOTHING;
INSERT INTO quant_mkt.paper_faculty_map SELECT * FROM links ON CONFLICT DO NOTHING;
DO $$
BEGIN
 IF EXISTS(SELECT source_key,paper_id FROM resolved EXCEPT SELECT * FROM quant_mkt.paper_search_sources)
 OR EXISTS(SELECT * FROM links EXCEPT SELECT * FROM quant_mkt.paper_faculty_map)
 OR EXISTS(SELECT * FROM quant_mkt.paper_faculty_map EXCEPT SELECT * FROM links)
 OR (SELECT count(*) FROM merged)<>(SELECT count(*) FROM quant_mkt.paper_search)
 THEN RAISE EXCEPTION 'Search snapshot mismatch or removed links; review before applying'; END IF;
END $$;
ANALYZE quant_mkt.paper_search;
ANALYZE quant_mkt.faculty_search;
ANALYZE quant_mkt.paper_faculty_map;
ANALYZE quant_mkt.paper_search_sources;
INSERT INTO quant_mkt.search_sync_runs(source_rows,papers,faculty,links,ambiguous_titles)
 SELECT (SELECT count(*) FROM raw),(SELECT count(*) FROM merged),(SELECT count(*) FROM people),
 (SELECT count(*) FROM links),(SELECT count(DISTINCT title_key) FROM resolved WHERE ambiguous)
RETURNING *;
COMMIT;
