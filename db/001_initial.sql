BEGIN;

CREATE TABLE schedule_slots (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    edition_date date NOT NULL,
    slot_number integer NOT NULL CHECK (slot_number > 0),
    content_type text NOT NULL CHECK (content_type IN ('news', 'quiz', 'story', 'fact')),
    topic text NOT NULL CHECK (btrim(topic) <> ''),
    age_band text NOT NULL CHECK (age_band IN ('8-10', '11-13')),
    scheduled_at timestamptz NOT NULL,
    UNIQUE (edition_date, slot_number)
);

CREATE TABLE sources (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    url text NOT NULL UNIQUE,
    publisher text NOT NULL,
    published_at timestamptz,
    reuse_status text NOT NULL DEFAULT 'unreviewed'
        CHECK (reuse_status IN ('unreviewed', 'verified', 'restricted')),
    permitted_uses text[] NOT NULL DEFAULT '{}',
    rights_evidence text,
    attribution text,
    CHECK (reuse_status <> 'verified' OR (
        cardinality(permitted_uses) > 0 AND rights_evidence IS NOT NULL
        AND btrim(rights_evidence) <> ''
    ))
);

CREATE TABLE generation_jobs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    slot_id bigint NOT NULL REFERENCES schedule_slots (id),
    prompt_version text NOT NULL,
    status text NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'succeeded', 'needs_review', 'failed')),
    attempt_count integer NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    last_error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (slot_id, prompt_version),
    UNIQUE (slot_id, id)
);

CREATE TABLE job_sources (
    job_id bigint NOT NULL REFERENCES generation_jobs (id),
    citation_id text NOT NULL CHECK (btrim(citation_id) <> ''),
    source_id bigint NOT NULL REFERENCES sources (id),
    source_material text NOT NULL CHECK (btrim(source_material) <> ''),
    PRIMARY KEY (job_id, citation_id),
    UNIQUE (job_id, source_id)
);

CREATE TABLE briefs (
    slot_id bigint PRIMARY KEY REFERENCES schedule_slots (id),
    job_id bigint NOT NULL,
    response jsonb NOT NULL CHECK (jsonb_typeof(response) = 'object'),
    editorial_status text NOT NULL DEFAULT 'draft'
        CHECK (editorial_status IN ('draft', 'needs_review', 'approved', 'rejected', 'published')),
    reviewer text,
    reviewed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (slot_id, job_id) REFERENCES generation_jobs (slot_id, id),
    CHECK (editorial_status NOT IN ('approved', 'rejected', 'published') OR (
        reviewer IS NOT NULL AND btrim(reviewer) <> '' AND reviewed_at IS NOT NULL
    )),
    CHECK (editorial_status IN ('needs_review', 'rejected') OR
        response->>'status' IS NOT DISTINCT FROM 'draft')
);

COMMIT;
