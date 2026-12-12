-- Quant Marketing Explorer: initial Neon/PostgreSQL 15+ schema.
-- Apply ONCE to a fresh development database with ON_ERROR_STOP enabled.
-- This file does not connect to Neon or create database users.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE SCHEMA quant_mkt;
SET LOCAL search_path TO quant_mkt, public;

CREATE TABLE institutions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    name text NOT NULL CHECK (btrim(name) <> ''),
    aliases text[] NOT NULL DEFAULT '{}',
    country_code text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE universities (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id uuid NOT NULL UNIQUE REFERENCES institutions(id),
    business_school_name text NOT NULL,
    official_url text,
    faculty_directory_url text,
    directory_access_status text NOT NULL DEFAULT 'not_checked'
        CHECK (directory_access_status IN ('not_checked','page_opened','search_only','inaccessible')),
    directory_checked_on date,
    scope_order smallint UNIQUE CHECK (scope_order BETWEEN 1 AND 35),
    census_status text NOT NULL DEFAULT 'not_started'
        CHECK (census_status IN ('not_started','in_progress','needs_review','complete')),
    census_verified_at timestamptz,
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (census_status <> 'complete' OR census_verified_at IS NOT NULL)
);
COMMENT ON COLUMN universities.scope_order IS 'User-selected investigation order, not a verified ranking.';

CREATE TABLE faculty (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    display_name text NOT NULL CHECK (btrim(display_name) <> ''),
    aliases text[] NOT NULL DEFAULT '{}',
    official_profile_url text,
    personal_website_url text,
    cv_url text,
    research_class text NOT NULL DEFAULT 'undetermined'
        CHECK (research_class IN ('quant','hybrid','cb','strategy','undetermined')),
    inclusion_status text NOT NULL DEFAULT 'pending'
        CHECK (inclusion_status IN ('pending','included','excluded')),
    inclusion_reason text,
    verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (inclusion_status <> 'included' OR
        (research_class IN ('quant','hybrid') AND verified_at IS NOT NULL AND btrim(inclusion_reason) <> '')),
    CHECK (inclusion_status <> 'included' OR inclusion_reason IS NOT NULL)
);
CREATE INDEX faculty_name_trgm ON faculty USING gin(display_name gin_trgm_ops);

CREATE TABLE faculty_identifiers (
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    provider text NOT NULL CHECK (provider IN ('orcid','openalex','google_scholar')),
    external_id text NOT NULL,
    verified_at timestamptz,
    PRIMARY KEY(provider, external_id)
);

CREATE TABLE affiliations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    university_id uuid NOT NULL REFERENCES universities(id),
    title_raw text NOT NULL,
    academic_rank text NOT NULL CHECK (academic_rank IN
        ('assistant','associate','full','emeritus','visiting','adjunct','teaching','other')),
    appointment_type text NOT NULL DEFAULT 'regular'
        CHECK (appointment_type IN ('regular','joint','visiting','emeritus','teaching','other')),
    department_raw text,
    start_year smallint CHECK (start_year BETWEEN 1800 AND 2200),
    end_year smallint CHECK (end_year BETWEEN 1800 AND 2200),
    is_current boolean NOT NULL DEFAULT true,
    is_primary boolean NOT NULL DEFAULT false,
    verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (end_year IS NULL OR start_year IS NULL OR end_year >= start_year),
    CHECK (NOT is_current OR end_year IS NULL),
    CHECK (NOT is_primary OR is_current)
);
CREATE UNIQUE INDEX current_affiliation_unique ON affiliations(faculty_id,university_id) WHERE is_current;
CREATE UNIQUE INDEX primary_affiliation_unique ON affiliations(faculty_id) WHERE is_primary;
CREATE INDEX affiliations_university ON affiliations(university_id,faculty_id) WHERE is_current;

CREATE TABLE education (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    institution_id uuid REFERENCES institutions(id),
    institution_name_raw text NOT NULL,
    degree_level text NOT NULL CHECK (degree_level IN ('bachelors','masters','doctorate','other')),
    degree_name_raw text,
    field_of_study text,
    graduation_year smallint CHECK (graduation_year BETWEEN 1800 AND 2200),
    completion_status text NOT NULL DEFAULT 'unknown'
        CHECK (completion_status IN ('awarded','in_progress','not_completed','unknown')),
    verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX education_faculty ON education(faculty_id);

CREATE TABLE research_works (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    canonical_title text NOT NULL CHECK (btrim(canonical_title) <> ''),
    abstract text,
    language_code text,
    verification_status text NOT NULL DEFAULT 'pending'
        CHECK (verification_status IN ('pending','verified','rejected','conflicting')),
    first_discovered_at timestamptz NOT NULL DEFAULT now(),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    search_document tsvector GENERATED ALWAYS AS
        (to_tsvector('english'::regconfig,coalesce(canonical_title,'') || ' ' || coalesce(abstract,''))) STORED
);
CREATE INDEX works_fts ON research_works USING gin(search_document);

CREATE TABLE work_versions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    work_id uuid NOT NULL REFERENCES research_works(id),
    version_key text NOT NULL,
    title text NOT NULL,
    abstract text,
    version_type text NOT NULL CHECK (version_type IN ('working_paper','preprint','accepted','published','other')),
    doi text UNIQUE CHECK (doi IS NULL OR (doi = lower(doi) AND doi ~ '^10\.[0-9]{4,9}/[^[:space:]]+$')),
    venue text,
    release_year smallint CHECK (release_year BETWEEN 1800 AND 2200),
    release_date date,
    landing_url text,
    full_text_url text,
    is_withdrawn boolean NOT NULL DEFAULT false,
    first_discovered_at timestamptz NOT NULL DEFAULT now(),
    last_verified_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE(work_id,version_key),
    CHECK (release_date IS NULL OR (release_year IS NOT NULL AND EXTRACT(YEAR FROM release_date) = release_year))
);
CREATE INDEX versions_work ON work_versions(work_id);
CREATE INDEX versions_year ON work_versions(release_year DESC);

-- Author names and order may change between preprint and publication.
CREATE TABLE work_authors (
    version_id uuid NOT NULL REFERENCES work_versions(id),
    author_position integer NOT NULL CHECK (author_position > 0),
    name_raw text NOT NULL,
    faculty_id uuid REFERENCES faculty(id),
    match_status text NOT NULL DEFAULT 'pending' CHECK (match_status IN ('pending','verified','rejected')),
    PRIMARY KEY(version_id,author_position),
    CHECK (match_status <> 'verified' OR faculty_id IS NOT NULL)
);
CREATE UNIQUE INDEX author_faculty_unique ON work_authors(version_id,faculty_id) WHERE faculty_id IS NOT NULL;
CREATE INDEX authors_faculty ON work_authors(faculty_id);

CREATE TABLE sources (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    url text NOT NULL UNIQUE CHECK (url ~ '^https?://'),
    source_type text NOT NULL CHECK (source_type IN
        ('official_directory','official_profile','personal_site','cv','publisher','metadata_api','repository','brand','other')),
    university_id uuid REFERENCES universities(id),
    faculty_id uuid REFERENCES faculty(id),
    version_id uuid REFERENCES work_versions(id),
    cadence_days integer CHECK (cadence_days > 0),
    etag text,
    last_modified_header text,
    last_checked_at timestamptz,
    last_success_at timestamptz,
    next_check_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE source_snapshots (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id uuid NOT NULL REFERENCES sources(id),
    fetched_at timestamptz NOT NULL DEFAULT now(),
    content_sha256 text NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    mime_type text,
    raw_storage_key text,
    extracted_text text,
    extractor_version text,
    UNIQUE(source_id,content_sha256),
    CHECK (raw_storage_key IS NOT NULL OR extracted_text IS NOT NULL)
);
CREATE TABLE evidence (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id uuid NOT NULL REFERENCES source_snapshots(id),
    locator text NOT NULL,
    excerpt text NOT NULL CHECK (btrim(excerpt) <> ''),
    extraction_method text NOT NULL CHECK (extraction_method IN ('manual','parser','llm')),
    model_name text,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (extraction_method <> 'llm' OR model_name IS NOT NULL)
);
CREATE INDEX evidence_snapshot ON evidence(snapshot_id);

CREATE TABLE assets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    kind text NOT NULL CHECK (kind IN ('university_logo','school_logo','faculty_photo','cv','paper_pdf','thumbnail')),
    university_id uuid REFERENCES universities(id),
    faculty_id uuid REFERENCES faculty(id),
    version_id uuid REFERENCES work_versions(id),
    parent_asset_id uuid REFERENCES assets(id),
    source_id uuid NOT NULL REFERENCES sources(id),
    original_url text NOT NULL,
    storage_key text,
    content_sha256 text CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
    mime_type text,
    width integer CHECK (width > 0),
    height integer CHECK (height > 0),
    rights_status text NOT NULL DEFAULT 'unknown' CHECK (rights_status IN ('unknown','permitted','restricted')),
    rights_notes text,
    copyright_holder text,
    verification_status text NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending','verified','rejected')),
    is_primary boolean NOT NULL DEFAULT false,
    superseded_at timestamptz,
    fetched_at timestamptz NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(university_id,faculty_id,version_id) = 1),
    CHECK (kind NOT IN ('university_logo','school_logo') OR university_id IS NOT NULL),
    CHECK (kind NOT IN ('faculty_photo','cv') OR faculty_id IS NOT NULL),
    CHECK (kind <> 'paper_pdf' OR version_id IS NOT NULL),
    CHECK (kind <> 'thumbnail' OR parent_asset_id IS NOT NULL),
    CHECK (NOT is_primary OR (verification_status = 'verified' AND superseded_at IS NULL)),
    CHECK (storage_key IS NULL OR rights_status = 'permitted')
);
CREATE UNIQUE INDEX primary_faculty_asset ON assets(faculty_id,kind) WHERE is_primary AND faculty_id IS NOT NULL;
CREATE UNIQUE INDEX primary_university_asset ON assets(university_id,kind) WHERE is_primary AND university_id IS NOT NULL;
CREATE UNIQUE INDEX primary_version_asset ON assets(version_id,kind) WHERE is_primary AND version_id IS NOT NULL;

CREATE TABLE keywords (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    kind text NOT NULL CHECK (kind IN ('topic','method')),
    label_en text NOT NULL,
    label_ko text NOT NULL,
    taxonomy_version text NOT NULL DEFAULT 'v1',
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE keyword_aliases (
    keyword_id uuid NOT NULL REFERENCES keywords(id),
    alias text NOT NULL CHECK (btrim(alias) <> ''),
    language_code text NOT NULL,
    PRIMARY KEY(keyword_id,alias)
);
CREATE INDEX keyword_alias_trgm ON keyword_aliases USING gin(alias gin_trgm_ops);
CREATE TABLE faculty_keywords (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    keyword_id uuid NOT NULL REFERENCES keywords(id),
    scope text NOT NULL CHECK (scope IN ('career','recent')),
    period_start date,
    as_of_date date,
    evidence_id uuid NOT NULL REFERENCES evidence(id),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','verified','rejected')),
    CHECK ((scope = 'career' AND period_start IS NULL AND as_of_date IS NULL) OR
        (scope = 'recent' AND period_start IS NOT NULL AND as_of_date IS NOT NULL AND period_start <= as_of_date))
);
CREATE UNIQUE INDEX career_keyword_unique ON faculty_keywords(faculty_id,keyword_id) WHERE scope = 'career';
CREATE UNIQUE INDEX recent_keyword_unique ON faculty_keywords(faculty_id,keyword_id,as_of_date) WHERE scope = 'recent';
CREATE INDEX faculty_keyword_filter ON faculty_keywords(keyword_id,faculty_id) WHERE status = 'verified';
CREATE TABLE work_keywords (
    work_id uuid NOT NULL REFERENCES research_works(id),
    keyword_id uuid NOT NULL REFERENCES keywords(id),
    evidence_id uuid NOT NULL REFERENCES evidence(id),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','verified','rejected')),
    PRIMARY KEY(work_id,keyword_id)
);

CREATE TABLE faculty_summaries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    language_code text NOT NULL DEFAULT 'ko',
    content jsonb NOT NULL CHECK (jsonb_typeof(content) = 'object' AND
        content ?& ARRAY['research_overview','methods','recent_research','limitations']),
    as_of_date date NOT NULL,
    recent_period_start date NOT NULL,
    input_sha256 text NOT NULL CHECK (input_sha256 ~ '^[0-9a-f]{64}$'),
    model_name text NOT NULL,
    prompt_version text NOT NULL,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','verified','rejected')),
    is_current boolean NOT NULL DEFAULT false,
    stale_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (recent_period_start <= as_of_date),
    CHECK (NOT is_current OR status = 'verified'),
    UNIQUE(faculty_id,language_code,input_sha256,model_name,prompt_version,as_of_date)
);
CREATE UNIQUE INDEX current_summary_unique ON faculty_summaries(faculty_id,language_code) WHERE is_current;
CREATE TABLE summary_citations (
    summary_id uuid NOT NULL REFERENCES faculty_summaries(id),
    section_path text NOT NULL,
    evidence_id uuid NOT NULL REFERENCES evidence(id),
    PRIMARY KEY(summary_id,section_path,evidence_id)
);

-- One assertion targets one real record. Competing and historical values are retained.
CREATE TABLE fact_assertions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    faculty_id uuid REFERENCES faculty(id),
    affiliation_id uuid REFERENCES affiliations(id),
    education_id uuid REFERENCES education(id),
    university_id uuid REFERENCES universities(id),
    work_id uuid REFERENCES research_works(id),
    version_id uuid REFERENCES work_versions(id),
    asset_id uuid REFERENCES assets(id),
    field_key text NOT NULL,
    value jsonb NOT NULL,
    evidence_id uuid NOT NULL REFERENCES evidence(id),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','verified','rejected','conflicting')),
    reviewed_at timestamptz,
    reviewer text,
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (num_nonnulls(faculty_id,affiliation_id,education_id,university_id,work_id,version_id,asset_id) = 1),
    CHECK (status NOT IN ('verified','rejected') OR (reviewed_at IS NOT NULL AND reviewer IS NOT NULL))
);
CREATE INDEX assertions_faculty ON fact_assertions(faculty_id,field_key);
CREATE INDEX assertions_affiliation ON fact_assertions(affiliation_id,field_key);

CREATE TABLE faculty_coverage (
    faculty_id uuid NOT NULL REFERENCES faculty(id),
    field_key text NOT NULL CHECK (field_key IN ('photo','cv','education','research_works','official_profile','personal_website')),
    status text NOT NULL DEFAULT 'not_checked'
        CHECK (status IN ('not_checked','found','not_found','inaccessible','not_disclosed')),
    checked_at timestamptz,
    source_id uuid REFERENCES sources(id),
    notes text,
    PRIMARY KEY(faculty_id,field_key),
    CHECK (status = 'not_checked' OR checked_at IS NOT NULL)
);
CREATE TABLE collection_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key text NOT NULL UNIQUE,
    job_type text NOT NULL,
    source_id uuid REFERENCES sources(id),
    faculty_id uuid REFERENCES faculty(id),
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','running','succeeded','failed','cancelled')),
    attempts integer NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts integer NOT NULL DEFAULT 3 CHECK (max_attempts > 0),
    scheduled_at timestamptz NOT NULL DEFAULT now(),
    started_at timestamptz,
    finished_at timestamptz,
    error_message text,
    payload jsonb NOT NULL DEFAULT '{}',
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (finished_at IS NULL OR (started_at IS NOT NULL AND finished_at >= started_at))
);
CREATE INDEX jobs_due ON collection_jobs(scheduled_at) WHERE status = 'queued';
CREATE TABLE review_queue (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reason text NOT NULL,
    status text NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved','dismissed')),
    assertion_id uuid REFERENCES fact_assertions(id),
    faculty_id uuid REFERENCES faculty(id),
    work_id uuid REFERENCES research_works(id),
    source_id uuid REFERENCES sources(id),
    details jsonb NOT NULL DEFAULT '{}',
    resolution text,
    created_at timestamptz NOT NULL DEFAULT now(),
    resolved_at timestamptz,
    CHECK (status = 'open' OR (resolved_at IS NOT NULL AND resolution IS NOT NULL))
);

-- Approved name, classification and appointment evidence are required for public eligibility.
CREATE VIEW public_faculty AS
SELECT f.* FROM faculty f
WHERE f.inclusion_status = 'included'
AND EXISTS (SELECT 1 FROM fact_assertions c WHERE c.faculty_id = f.id
    AND c.field_key = 'research_class' AND c.value = to_jsonb(f.research_class) AND c.status = 'verified')
AND EXISTS (SELECT 1 FROM fact_assertions n WHERE n.faculty_id = f.id
    AND n.field_key = 'display_name' AND n.value = to_jsonb(f.display_name) AND n.status = 'verified')
AND EXISTS (SELECT 1 FROM affiliations a WHERE a.faculty_id = f.id AND a.is_current
    AND a.verified_at IS NOT NULL AND a.academic_rank IN ('assistant','associate','full')
    AND a.appointment_type IN ('regular','joint')
    AND EXISTS (SELECT 1 FROM fact_assertions p WHERE p.affiliation_id = a.id
        AND p.field_key = 'appointment' AND p.status = 'verified'
        AND p.value @> jsonb_build_object('university_id',a.university_id,'title_raw',a.title_raw,
            'academic_rank',a.academic_rank,'is_current',a.is_current)));

-- List API reads this view: no AI summary is exposed before the professor is clicked.
CREATE VIEW faculty_directory AS
SELECT f.id, f.slug, f.display_name, f.research_class,
       a.university_id, a.academic_rank, a.title_raw, a.is_primary
FROM public_faculty f JOIN affiliations a ON a.faculty_id = f.id
WHERE a.is_current AND a.verified_at IS NOT NULL
AND a.academic_rank IN ('assistant','associate','full') AND a.appointment_type IN ('regular','joint')
AND EXISTS (SELECT 1 FROM fact_assertions p WHERE p.affiliation_id = a.id AND p.field_key = 'appointment'
    AND p.status = 'verified' AND p.value @> jsonb_build_object('university_id',a.university_id,
        'title_raw',a.title_raw,'academic_rank',a.academic_rank,'is_current',a.is_current));

CREATE FUNCTION touch_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at = now(); RETURN NEW; END $$;
DO $$ DECLARE t text; BEGIN
    FOREACH t IN ARRAY ARRAY['institutions','universities','faculty','affiliations','education','research_works','work_versions','sources']
    LOOP EXECUTE format('CREATE TRIGGER touch_updated_at BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION touch_updated_at()',t); END LOOP;
END $$;
COMMIT;
