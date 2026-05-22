alter table analyses
add column if not exists final_diagnosis jsonb not null default '{}'::jsonb;
