BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path=quant_mkt,public;
WITH src AS MATERIALIZED (
 SELECT r.*,s.paper_id FROM copilot_source_rows r LEFT JOIN paper_search_sources s USING(source_key)
), expected AS (
 SELECT DISTINCT paper_id,unnest(faculty_ids) faculty_id FROM src
), words AS (
 SELECT DISTINCT paper_id,k->>'id' id FROM src CROSS JOIN LATERAL jsonb_array_elements(keywords) k
), actual_words AS (
 SELECT paper_id,k->>'id' id FROM paper_search CROSS JOIN LATERAL jsonb_array_elements(keywords) k
), original AS (
 SELECT f.faculty_id,f.university_id,f.payload->>'name',f.payload->>'title_raw',u.payload->>'name',b.text_en
 FROM directory_faculty_records f LEFT JOIN directory_universities u USING(university_id)
 LEFT JOIN faculty_biographies b USING(faculty_id)
)
SELECT jsonb_pretty(jsonb_build_object(
 'raw_rows',(SELECT count(*) FROM src),
 'old_title_groups',(SELECT count(distinct title_key) FROM src),
 'split_groups',(SELECT count(*) FROM (SELECT title_key FROM src GROUP BY 1 HAVING count(distinct paper_id)>1)x),
 'combined_groups',(SELECT count(*) FROM (SELECT paper_id FROM src GROUP BY 1 HAVING count(distinct title_key)>1)x),
 'aliases',(SELECT count(*) FROM paper_search_sources),
 'papers',(SELECT count(*) FROM paper_search),
 'abstracts',(SELECT count(*) FROM paper_search WHERE nullif(abstract,'') IS NOT NULL),
 'with_keywords',(SELECT count(*) FROM paper_search WHERE keywords<>'[]'),
 'keywords',(SELECT count(*) FROM words),
 'faculty',(SELECT count(*) FROM faculty_search),
 'universities',(SELECT count(distinct university_id) FROM faculty_search),
 'links',(SELECT count(*) FROM paper_faculty_map),
 'raw_links',(SELECT sum(cardinality(faculty_ids)) FROM src),
 'missing_or_wrong_source',(SELECT count(*) FROM src r LEFT JOIN paper_search p USING(paper_id)
    WHERE p.paper_id IS NULL OR (r.doi IS NOT NULL AND r.doi IS DISTINCT FROM p.doi)
       OR (r.openalex_id IS NOT NULL AND r.openalex_id IS DISTINCT FROM p.openalex_id)
       OR coalesce(length(p.abstract),0)<coalesce(length(r.abstract),0)),
 'orphan_papers',(SELECT count(*) FROM (SELECT paper_id FROM paper_search EXCEPT SELECT paper_id FROM src)x),
 'missing_faculty_or_bio_mismatch',(SELECT count(*) FROM (SELECT * FROM original EXCEPT SELECT faculty_id,university_id,name,rank,university,bio FROM faculty_search)x),
 'missing_links',(SELECT count(*) FROM (SELECT * FROM expected EXCEPT SELECT * FROM paper_faculty_map)x),
 'extra_links',(SELECT count(*) FROM (SELECT * FROM paper_faculty_map EXCEPT SELECT * FROM expected)x),
 'missing_keywords',(SELECT count(*) FROM (SELECT * FROM words EXCEPT SELECT * FROM actual_words)x),
 'invalid_urls',(SELECT count(*) FROM paper_search WHERE url !~ '^https?://'),
 'empty_vectors_fts',(SELECT count(*) FROM paper_search WHERE length(search_vector)=0),
 'embeddings',(SELECT count(embedding) FROM paper_search),
 'vector_extension',(SELECT extversion FROM pg_extension WHERE extname='vector'),
 'vector_test_distance',(SELECT '[1,0]'::vector <=> '[1,0]'::vector),
 'db_bytes',pg_database_size(current_database()),
 'projection_bytes',(SELECT sum(pg_total_relation_size(relid)) FROM pg_stat_user_tables WHERE schemaname='quant_mkt'
 AND relname IN ('faculty_search','paper_search','paper_search_sources','paper_faculty_map','search_sync_runs'))
));
SELECT indexname,pg_relation_size(('quant_mkt.'||indexname)::regclass) FROM pg_indexes
 WHERE schemaname='quant_mkt' AND tablename IN ('faculty_search','paper_search') AND indexdef ILIKE '%using gin%';
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF)
 SELECT paper_id FROM paper_search WHERE search_vector @@ plainto_tsquery('english','dynamic pricing');
COMMIT;
