-- Curated labs/centers. Audit records stay in payload; public faculty links are current only.
CREATE TABLE IF NOT EXISTS quant_mkt.research_organizations (
 id uuid PRIMARY KEY,
 university_id uuid NOT NULL REFERENCES quant_mkt.universities(id),
 catalog_key text NOT NULL DEFAULT 'curated_labs',
 name text NOT NULL,
 category text NOT NULL CHECK(category IN ('quant_marketing_labs','marketing_centers_groups','interdisciplinary')),
 website_url text NOT NULL CHECK(website_url ~ '^https?://'),
 description_en text NOT NULL CHECK(length(trim(description_en))>0),
 description_ko text NOT NULL,
 description_source_url text NOT NULL,
 university_relationship text NOT NULL,
 checked_on date NOT NULL,
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
 is_active boolean NOT NULL DEFAULT true,
 updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS research_organizations_scope ON quant_mkt.research_organizations(category,university_id) WHERE is_active;
CREATE TABLE IF NOT EXISTS quant_mkt.research_organization_faculty (
 organization_id uuid NOT NULL REFERENCES quant_mkt.research_organizations(id) ON DELETE CASCADE,
 faculty_id uuid NOT NULL REFERENCES quant_mkt.directory_faculty_records(faculty_id),
 roles text[] NOT NULL CHECK(cardinality(roles)>0 AND roles <@ ARRAY['Director','Member','Affiliate','Fellow']::text[]),
 source_urls jsonb NOT NULL CHECK(jsonb_typeof(source_urls)='array' AND jsonb_array_length(source_urls)>0),
 checked_on date NOT NULL,
 updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(organization_id,faculty_id)
);
CREATE INDEX IF NOT EXISTS research_organization_faculty_person ON quant_mkt.research_organization_faculty(faculty_id);
CREATE TABLE IF NOT EXISTS quant_mkt.research_organization_imports (
 content_sha256 text PRIMARY KEY,
 organization_count integer NOT NULL,
 membership_count integer NOT NULL,
 imported_at timestamptz NOT NULL DEFAULT now()
);
