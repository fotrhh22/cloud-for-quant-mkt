CREATE TABLE IF NOT EXISTS faculty_education_extractions (
 faculty_id uuid PRIMARY KEY REFERENCES faculty(id),
 status text NOT NULL,
 payload jsonb NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS education_source_evidence (
 education_id uuid PRIMARY KEY REFERENCES education(id) ON DELETE CASCADE,
 payload jsonb NOT NULL,
 extraction_method text NOT NULL DEFAULT 'cv_then_official_profile',
 updated_at timestamptz NOT NULL DEFAULT now()
);
