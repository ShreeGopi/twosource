alter table market_profile
add column if not exists metadata jsonb not null default '{}'::jsonb;
