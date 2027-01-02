-- Phase 4. Additive migration. Run once before db/refresh_copilot_search.sql.
BEGIN;
SET LOCAL search_path = quant_mkt, public;
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;

CREATE TABLE IF NOT EXISTS quant_mkt.search_sync_runs (
  run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  started_at timestamptz NOT NULL DEFAULT transaction_timestamp(),
  completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  source_rows integer NOT NULL, papers integer NOT NULL, faculty integer NOT NULL,
  links integer NOT NULL, ambiguous_titles integer NOT NULL
);
CREATE TABLE IF NOT EXISTS quant_mkt.paper_search (
  paper_id text PRIMARY KEY,
  doi text UNIQUE, openalex_id text UNIQUE,
  title text NOT NULL, journal text, year int, publication_date date,
  abstract text, url text NOT NULL, keywords jsonb NOT NULL,
  search_vector tsvector NOT NULL,
  embedding vector(1024), embedding_hash text, embedding_model text,
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS paper_search_fts ON quant_mkt.paper_search USING gin(search_vector);
CREATE INDEX IF NOT EXISTS paper_search_date ON quant_mkt.paper_search ((coalesce(publication_date,make_date(year,1,1))));
CREATE INDEX IF NOT EXISTS paper_search_journal ON quant_mkt.paper_search (lower(journal),year);
CREATE TABLE IF NOT EXISTS quant_mkt.faculty_search (
  faculty_id uuid PRIMARY KEY, name text NOT NULL, university_id uuid NOT NULL,
  university text NOT NULL, business_school text, rank text, bio text,
  keywords jsonb NOT NULL, search_vector tsvector NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS faculty_search_fts ON quant_mkt.faculty_search USING gin(search_vector);
CREATE INDEX IF NOT EXISTS faculty_search_school ON quant_mkt.faculty_search(university_id);
CREATE INDEX IF NOT EXISTS faculty_search_name ON quant_mkt.faculty_search(lower(name));
CREATE TABLE IF NOT EXISTS quant_mkt.paper_faculty_map (
  paper_id text REFERENCES quant_mkt.paper_search, faculty_id uuid REFERENCES quant_mkt.faculty_search,
  PRIMARY KEY(paper_id,faculty_id)
);
CREATE INDEX IF NOT EXISTS paper_faculty_reverse ON quant_mkt.paper_faculty_map(faculty_id,paper_id);
-- Keep both legacy namespaces resolvable without making extra embeddings.
CREATE TABLE IF NOT EXISTS quant_mkt.paper_search_sources (
  source_key text PRIMARY KEY, paper_id text NOT NULL REFERENCES quant_mkt.paper_search
);
CREATE INDEX IF NOT EXISTS paper_search_sources_paper ON quant_mkt.paper_search_sources(paper_id);

CREATE OR REPLACE VIEW quant_mkt.copilot_source_rows WITH (security_invoker=true) AS
WITH raw AS (
 SELECT 'faculty:'||(w->>'id') source_key, w->>'id' oa, w->>'doi' doi,
        w->>'title' title,w->>'venue' journal,(w->>'year')::int AS year,
        nullif(w->>'publication_date','')::date publication_date,
        w->>'abstract' abstract,w->>'url' url,
        coalesce(nullif(w->'keywords','null'),nullif(w->'openalex_keywords','null'),'[]') keywords,
        ARRAY[f.faculty_id] faculty_ids
 FROM quant_mkt.directory_faculty_records f
 CROSS JOIN LATERAL jsonb_array_elements(f.payload->'research_works') w
 UNION ALL
 SELECT 'journal:'||a.id,a.openalex_id,a.doi,a.title,j.name,a.publication_year,
        a.publication_date,a.abstract,a.url,a.keywords,
        ARRAY(SELECT faculty_id FROM quant_mkt.journal_article_faculty WHERE article_id=a.id)
 FROM quant_mkt.journal_articles a JOIN quant_mkt.marketing_journals j ON j.id=a.journal_id
 WHERE a.is_research
)
SELECT source_key, nullif(upper(regexp_replace(trim(oa),'^https?://openalex.org/','','i')),'') openalex_id,
 nullif(lower(regexp_replace(trim(doi),'^(https?://(dx[.])?doi[.]org/|doi:)[[:space:]]*','','i')),'') doi,
 regexp_replace(lower(title),'[^[:alnum:]]','','g')||'|'||regexp_replace(lower(coalesce(journal,'')),'[^[:alnum:]]','','g') title_key,
 title,journal,year,publication_date,abstract,url,keywords,faculty_ids
FROM raw
UNION ALL
-- Independent version IDs keep SSRN posting dates separate from journal dates.
SELECT 'ssrn:'||id,NULL::text,NULL::text,'ssrn:'||id,title,'SSRN',
 coalesce(posted_year,year),NULL::date,article->>'abstract',article->>'url',
 coalesce(article->'keywords','[]'),faculty
FROM quant_mkt.ssrn_works WHERE active AND representative=id;
ALTER TABLE quant_mkt.paper_search ADD COLUMN IF NOT EXISTS published_id text;
COMMIT;
