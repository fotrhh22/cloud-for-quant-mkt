-- Keep one record per OpenAlex work, including superseded versions.
CREATE TABLE IF NOT EXISTS quant_mkt.ssrn_works (
 id text PRIMARY KEY,
 representative text NOT NULL,
 active boolean NOT NULL,
 title text NOT NULL,
 year integer NOT NULL CHECK (year >= 2022),
 dois text[] NOT NULL,
 topics text[] NOT NULL,
 faculty uuid[] NOT NULL,
 publication jsonb,
 article jsonb NOT NULL,
 search_text text NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ssrn_order ON quant_mkt.ssrn_works(year DESC,id) WHERE active AND representative=id;
CREATE INDEX IF NOT EXISTS ssrn_faculty ON quant_mkt.ssrn_works USING gin(faculty);
CREATE INDEX IF NOT EXISTS ssrn_topics ON quant_mkt.ssrn_works USING gin(topics);
