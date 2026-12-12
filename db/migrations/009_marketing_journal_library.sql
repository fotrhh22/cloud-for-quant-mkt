-- Quant Marketing Cloud: journal-wide library, independent of the faculty roster.
-- Requires the existing quant_mkt.faculty table from db/schema.sql.
BEGIN;
CREATE TABLE IF NOT EXISTS quant_mkt.marketing_journals (
 id text PRIMARY KEY,
 name text NOT NULL UNIQUE,
 issns text[] NOT NULL,
 openalex_source_ids text[] NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS quant_mkt.journal_articles (
 id uuid PRIMARY KEY,
 journal_id text NOT NULL REFERENCES quant_mkt.marketing_journals(id),
 doi text UNIQUE CHECK(doi IS NULL OR doi=lower(doi)),
 openalex_id text,
 title text NOT NULL CHECK(length(trim(title))>0),
 abstract text,
 authors jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(authors)='array'),
 keywords jsonb NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(keywords)='array'),
 publication_date date NOT NULL,
 publication_date_precision text NOT NULL CHECK(publication_date_precision IN ('day','month','year')),
 publication_date_basis text NOT NULL,
 publication_year integer NOT NULL,
 publication_month integer CHECK(publication_month BETWEEN 1 AND 12),
 published_online date,
 published_print date,
 volume text,
 issue text,
 pages text,
 article_number text,
 url text NOT NULL,
 record_kind text NOT NULL,
 is_research boolean NOT NULL,
 metadata jsonb NOT NULL DEFAULT '{}',
 search_document tsvector GENERATED ALWAYS AS (to_tsvector('english',coalesce(title,'') || ' ' || coalesce(abstract,''))) STORED,
 collected_at timestamptz NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS journal_articles_month_idx ON quant_mkt.journal_articles(publication_year DESC,publication_month DESC,publication_date DESC);
CREATE INDEX IF NOT EXISTS journal_articles_journal_idx ON quant_mkt.journal_articles(journal_id,publication_year DESC);
CREATE INDEX IF NOT EXISTS journal_articles_openalex_idx ON quant_mkt.journal_articles(openalex_id);
CREATE INDEX IF NOT EXISTS journal_articles_search_idx ON quant_mkt.journal_articles USING gin(search_document);
CREATE INDEX IF NOT EXISTS journal_articles_keywords_idx ON quant_mkt.journal_articles USING gin(keywords);
CREATE TABLE IF NOT EXISTS quant_mkt.journal_article_faculty (
 article_id uuid NOT NULL REFERENCES quant_mkt.journal_articles(id) ON DELETE CASCADE,
 faculty_id uuid NOT NULL REFERENCES quant_mkt.faculty(id),
 match_method text NOT NULL CHECK(match_method IN ('existing_doi','openalex_author_id','name_or_alias')),
 author_position integer,
 updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(article_id,faculty_id)
);
CREATE INDEX IF NOT EXISTS journal_article_faculty_person_idx ON quant_mkt.journal_article_faculty(faculty_id);
CREATE TABLE IF NOT EXISTS quant_mkt.journal_collection_runs (
 content_sha256 text PRIMARY KEY,
 period_start date NOT NULL,
 period_end date NOT NULL,
 article_count integer NOT NULL,
 payload jsonb NOT NULL,
 collected_at timestamptz NOT NULL
);
COMMIT;
