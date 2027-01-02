BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path = quant_mkt,public;
SELECT json_build_object(
 'papers',count(*),'vectors',count(embedding),
 'missing',count(*) FILTER (WHERE embedding IS NULL),
 'wrong_model',count(*) FILTER (WHERE embedding_model IS DISTINCT FROM '@cf/baai/bge-m3'),
 'invalid_hash',count(*) FILTER (WHERE embedding_hash IS NULL OR embedding_hash !~ '^[0-9a-f]{64}$'),
 'bad_dimension',count(*) FILTER (WHERE vector_dims(embedding) IS DISTINCT FROM 1024),
 'bad_norm',count(*) FILTER (WHERE NOT (vector_norm(embedding) BETWEEN 0.98 AND 1.02)),
 'without_abstract',count(embedding) FILTER (WHERE nullif(trim(abstract),'') IS NULL),
 'without_keywords',count(embedding) FILTER (WHERE jsonb_array_length(keywords)=0),
 'unique_inputs',count(distinct embedding_hash),
 'unique_vectors',count(distinct md5(embedding::text)),
 'stored_vector_bytes',sum(pg_column_size(embedding)),
 'relation_bytes',pg_total_relation_size('quant_mkt.paper_search'),
 'database_bytes',pg_database_size(current_database())
) FROM paper_search;
SELECT count(*) AS unresolved_sources FROM copilot_source_rows r
 LEFT JOIN paper_search_sources s USING(source_key)
 LEFT JOIN paper_search p USING(paper_id) WHERE p.embedding IS NULL;
COMMIT;
