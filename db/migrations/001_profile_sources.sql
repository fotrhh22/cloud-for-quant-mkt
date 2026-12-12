-- Apply after db/schema.sql. Evidence structures validated against a real profile.
BEGIN;
SET LOCAL search_path TO quant_mkt, public;

ALTER TABLE faculty_identifiers DROP CONSTRAINT faculty_identifiers_provider_check;
ALTER TABLE faculty_identifiers ADD CHECK (provider IN ('orcid','openalex','semantic_scholar','google_scholar'));

ALTER TABLE source_snapshots ADD COLUMN structured_payload jsonb;
ALTER TABLE source_snapshots DROP CONSTRAINT source_snapshots_check;
ALTER TABLE source_snapshots ADD CHECK
    (raw_storage_key IS NOT NULL OR extracted_text IS NOT NULL OR structured_payload IS NOT NULL);

-- Preserve source headings: About can contain education; keywords may belong to papers.
CREATE TABLE faculty_profile_sections (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    snapshot_id uuid NOT NULL REFERENCES source_snapshots(id),
    section_type text NOT NULL CHECK (section_type IN
        ('about','research_interests','keywords','education','publications','working_papers','other')),
    heading_raw text,
    content_raw text NOT NULL CHECK (btrim(content_raw) <> ''),
    ordinal integer NOT NULL DEFAULT 0 CHECK (ordinal >= 0),
    is_current boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(faculty_id,snapshot_id,section_type,ordinal),
    UNIQUE(id,faculty_id)
);

CREATE TABLE education_evidence (
    education_id uuid NOT NULL REFERENCES education(id),
    evidence_id uuid NOT NULL REFERENCES evidence(id),
    origin text NOT NULL CHECK (origin IN ('about','education_section','cv','api','other')),
    supported_fields text[] NOT NULL CHECK (cardinality(supported_fields) > 0),
    PRIMARY KEY(education_id,evidence_id)
);

ALTER TABLE faculty_keywords ADD COLUMN origin_kind text NOT NULL DEFAULT 'manual'
    CHECK (origin_kind IN ('declared_interest','declared_keyword','research_inferred','manual'));
ALTER TABLE faculty_keywords ADD COLUMN profile_section_id uuid;
ALTER TABLE faculty_keywords ADD FOREIGN KEY(profile_section_id,faculty_id)
    REFERENCES faculty_profile_sections(id,faculty_id);

-- Raw entries precede author matching, deduplication and version resolution.
CREATE TABLE research_source_entries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    snapshot_id uuid NOT NULL REFERENCES source_snapshots(id),
    origin text NOT NULL CHECK (origin IN ('faculty_site','cv','openalex','crossref','semantic_scholar','other')),
    entry_key text NOT NULL,
    locator text NOT NULL,
    raw_citation text,
    title_raw text NOT NULL CHECK (btrim(title_raw) <> ''),
    authors_raw jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(authors_raw)='array'),
    publication_year smallint CHECK (publication_year BETWEEN 1800 AND 2200),
    publication_date date,
    version_label_raw text,
    venue_raw text,
    doi_raw text,
    landing_url text,
    abstract_raw text,
    keywords_raw jsonb NOT NULL DEFAULT '[]' CHECK (jsonb_typeof(keywords_raw)='array'),
    external_id text,
    matched_version_id uuid REFERENCES work_versions(id),
    match_status text NOT NULL DEFAULT 'pending'
        CHECK (match_status IN ('pending','matched','unmatched','conflicting','rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(faculty_id,snapshot_id,entry_key),
    UNIQUE(id,faculty_id),
    CHECK (match_status <> 'matched' OR matched_version_id IS NOT NULL)
);
CREATE INDEX research_entries_faculty ON research_source_entries(faculty_id,origin);

CREATE TABLE research_reconciliations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    site_entry_id uuid,
    api_entry_id uuid,
    status text NOT NULL CHECK (status IN ('matched','site_only','api_only','conflicting','uncertain')),
    compared_fields jsonb NOT NULL DEFAULT '{}',
    reason text NOT NULL,
    reviewed_at timestamptz,
    reviewer text,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY(site_entry_id,faculty_id) REFERENCES research_source_entries(id,faculty_id),
    FOREIGN KEY(api_entry_id,faculty_id) REFERENCES research_source_entries(id,faculty_id),
    CHECK (num_nonnulls(site_entry_id,api_entry_id) >= 1),
    CHECK (site_entry_id IS NULL OR api_entry_id IS NULL OR site_entry_id <> api_entry_id),
    CHECK ((status='site_only' AND site_entry_id IS NOT NULL AND api_entry_id IS NULL)
        OR (status='api_only' AND api_entry_id IS NOT NULL AND site_entry_id IS NULL)
        OR (status IN ('matched','conflicting') AND site_entry_id IS NOT NULL AND api_entry_id IS NOT NULL)
        OR status='uncertain')
);

-- Collection attempts distinguish inaccessible from absent and link-only from parsed.
CREATE TABLE faculty_field_observations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    snapshot_id uuid REFERENCES source_snapshots(id),
    source_id uuid NOT NULL REFERENCES sources(id),
    field_key text NOT NULL,
    status text NOT NULL CHECK (status IN
        ('found','not_found_in_inspected_source','inaccessible','link_found_not_parsed','not_checked')),
    detail text NOT NULL,
    checked_at timestamptz NOT NULL DEFAULT now()
);

-- The UI summary is about recent works, not a required career-overview paragraph.
ALTER TABLE faculty_summaries DROP CONSTRAINT faculty_summaries_content_check;
ALTER TABLE faculty_summaries ADD CHECK (jsonb_typeof(content)='object'
    AND content ?& ARRAY['recent_research','limitations']);
COMMIT;
