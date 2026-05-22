alter table evidence_profile
add column if not exists candidate_reality_profile jsonb not null default '{}'::jsonb;

alter table market_profile
add column if not exists market_reality_profile jsonb not null default '{}'::jsonb;
