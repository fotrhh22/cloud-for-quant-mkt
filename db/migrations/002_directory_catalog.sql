-- Idempotent application projection. Core normalized tables remain authoritative.
CREATE TABLE IF NOT EXISTS quant_mkt.directory_universities (
 university_id uuid PRIMARY KEY REFERENCES quant_mkt.universities(id),
 scope_order smallint NOT NULL UNIQUE CHECK(scope_order BETWEEN 1 AND 35),
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS quant_mkt.directory_faculty_records (
 faculty_id uuid PRIMARY KEY REFERENCES quant_mkt.faculty(id),
 university_id uuid NOT NULL REFERENCES quant_mkt.universities(id),
 record_key text NOT NULL UNIQUE,
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS directory_faculty_university ON quant_mkt.directory_faculty_records(university_id);
CREATE TABLE IF NOT EXISTS quant_mkt.directory_import_runs (
 content_sha256 text PRIMARY KEY,
 faculty_count integer NOT NULL,
 university_count integer NOT NULL,
 imported_at timestamptz NOT NULL DEFAULT now()
);
