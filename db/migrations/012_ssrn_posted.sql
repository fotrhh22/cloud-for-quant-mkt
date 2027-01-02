-- year remains the OpenAlex year and controls the import window.
ALTER TABLE quant_mkt.ssrn_works ADD COLUMN IF NOT EXISTS posted_year integer;
CREATE TABLE IF NOT EXISTS quant_mkt.ssrn_crossref_dates (
 doi text PRIMARY KEY,
 posted_year integer CHECK (posted_year BETWEEN 1900 AND 2100),
 checked_at timestamptz NOT NULL DEFAULT now()
);
