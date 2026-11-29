\set ON_ERROR_STOP on
BEGIN;

INSERT INTO schedule_slots (edition_date, slot_number, content_type, topic, age_band, scheduled_at)
VALUES ('2026-01-05', 1, 'news', 'Science', '8-10', '2026-01-05 09:00:00+05:30')
RETURNING id AS slot_id \gset

INSERT INTO sources (url, publisher, reuse_status, permitted_uses, rights_evidence)
VALUES ('https://example.invalid/rain-garden', 'Fictional fixture', 'verified',
        ARRAY['local_demo'], 'Original repository fixture for local testing')
RETURNING id AS source_id \gset

INSERT INTO generation_jobs (slot_id, prompt_version)
VALUES (:slot_id, 'news-v1')
RETURNING id AS job_id \gset

INSERT INTO job_sources (job_id, citation_id, source_id, source_material)
SELECT :job_id, material->>'id', :source_id, material->>'text'
FROM jsonb_array_elements(convert_from(decode(:'source_input_b64', 'base64'), 'UTF8')::jsonb->'sources') AS material;

-- Record an initial save and a retry against the same job and slot.
WITH fixture AS (
    SELECT convert_from(decode(:'draft_b64', 'base64'), 'UTF8')::jsonb AS response
)
INSERT INTO briefs (slot_id, job_id, response)
SELECT :slot_id, :job_id, response FROM fixture
ON CONFLICT (slot_id) DO NOTHING;

UPDATE generation_jobs SET attempt_count = 1, status = 'succeeded' WHERE id = :job_id;

INSERT INTO briefs (slot_id, job_id, response)
VALUES (:slot_id, :job_id, convert_from(decode(:'draft_b64', 'base64'), 'UTF8')::jsonb)
ON CONFLICT (slot_id) DO NOTHING;

UPDATE generation_jobs SET attempt_count = 2 WHERE id = :job_id;

SELECT count(*) = 1 AS trace_verified
FROM briefs AS brief
JOIN generation_jobs AS job ON job.id = brief.job_id
JOIN job_sources AS link ON link.job_id = job.id
JOIN sources AS source ON source.id = link.source_id
WHERE brief.slot_id = :slot_id
  AND job.attempt_count = 2
  AND source.url = 'https://example.invalid/rain-garden'
  AND brief.response #>> '{claims,0,source_ids,0}' = link.citation_id
\gset

\if :trace_verified
    \echo Verified one draft, two attempts, and a traceable source.
\else
    SELECT 1 / 0 AS trace_verification_failed;
\endif

ROLLBACK;
