CREATE TABLE IF NOT EXISTS quant_mkt.faculty_openalex_sync (
 faculty_id uuid PRIMARY KEY REFERENCES quant_mkt.faculty(id),
 status text NOT NULL,
 payload jsonb NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS quant_mkt.openalex_work_records (
 openalex_id text PRIMARY KEY,
 work_id uuid NOT NULL REFERENCES quant_mkt.research_works(id),
 version_id uuid NOT NULL REFERENCES quant_mkt.work_versions(id),
 payload jsonb NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS quant_mkt.openalex_venue_policies (
 version integer PRIMARY KEY,
 payload jsonb NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
