alter table analyses
add column if not exists diagnosis_status text not null default 'not_started'
check (diagnosis_status in ('not_started', 'reality_evaluation_ready', 'diagnosis_ready', 'failed'));
