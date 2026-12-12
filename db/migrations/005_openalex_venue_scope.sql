-- Retain source evidence while excluding venues from active Research.
ALTER TABLE quant_mkt.openalex_work_records
 ADD COLUMN IF NOT EXISTS in_scope boolean NOT NULL DEFAULT true;
