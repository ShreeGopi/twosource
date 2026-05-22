create extension if not exists vector;

create table if not exists analyses (
  id uuid primary key default gen_random_uuid(),
  target_role text not null,
  status text not null default 'draft',
  candidate_signal jsonb not null default '{}'::jsonb,
  market_signal jsonb not null default '{}'::jsonb,
  fit_score jsonb not null default '{}'::jsonb,
  diagnosis jsonb not null default '{}'::jsonb,
  evaluation_result jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists sources (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null references analyses(id) on delete cascade,
  source_type text not null check (
    source_type in (
      'resume',
      'linkedin_profile',
      'github_profile',
      'github_repo',
      'project_claim',
      'live_project_url',
      'job_description'
    )
  ),
  title text,
  url text,
  raw_text text,
  metadata jsonb not null default '{}'::jsonb,
  verification_status text not null default 'unverified' check (
    verification_status in ('verified', 'partial', 'unverified', 'failed')
  ),
  created_at timestamptz not null default now()
);

create table if not exists proof_checks (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null references analyses(id) on delete cascade,
  source_id uuid references sources(id) on delete cascade,
  check_type text not null check (
    check_type in (
      'repo_url_valid',
      'repo_exists',
      'live_url_valid',
      'live_url_works',
      'localhost_detected',
      'missing_repo_link',
      'missing_live_link',
      'linkedin_url_valid',
      'github_profile_url_valid',
      'resume_text_present',
      'job_description_present',
      'github_profile_repos_discovered',
      'project_repo_auto_matched',
      'project_repo_manual_override',
      'project_repo_missing',
      'github_repo_discovered',
      'repo_homepage_found',
      'extra_project_added'
    )
  ),
  status text not null check (status in ('verified', 'partial', 'unverified', 'failed')),
  severity text not null check (severity in ('info', 'warning', 'critical')),
  result jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists evidence_profile (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null unique references analyses(id) on delete cascade,
  claimed_skills jsonb not null default '[]'::jsonb,
  proven_skills jsonb not null default '[]'::jsonb,
  weak_signals jsonb not null default '[]'::jsonb,
  strong_signals jsonb not null default '[]'::jsonb,
  unverified_claims jsonb not null default '[]'::jsonb,
  missing_proof jsonb not null default '[]'::jsonb,
  project_credibility jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists market_profile (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null unique references analyses(id) on delete cascade,
  required_skills jsonb not null default '[]'::jsonb,
  repeated_demands jsonb not null default '[]'::jsonb,
  tools jsonb not null default '[]'::jsonb,
  responsibilities jsonb not null default '[]'::jsonb,
  seniority_signals jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists documents (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null references analyses(id) on delete cascade,
  source_id uuid references sources(id) on delete cascade,
  source_type text not null check (source_type in ('resume', 'job_description')),
  title text,
  raw_text text not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists document_chunks (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null references analyses(id) on delete cascade,
  document_id uuid not null references documents(id) on delete cascade,
  source_type text not null check (source_type in ('resume', 'job_description')),
  chunk_text text not null,
  chunk_index int not null,
  embedding vector(1536),
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists ai_runs (
  id uuid primary key default gen_random_uuid(),
  analysis_id uuid not null references analyses(id) on delete cascade,
  run_type text not null,
  prompt_version text not null,
  input_snapshot jsonb,
  output_snapshot jsonb,
  status text not null,
  error_message text,
  created_at timestamptz not null default now()
);

create table if not exists prompt_versions (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  version text not null,
  content text not null,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  unique (name, version)
);

create index if not exists sources_analysis_id_idx on sources(analysis_id);
create index if not exists proof_checks_analysis_id_idx on proof_checks(analysis_id);
create index if not exists documents_analysis_id_idx on documents(analysis_id);
create index if not exists document_chunks_analysis_id_idx on document_chunks(analysis_id);
create index if not exists ai_runs_analysis_id_idx on ai_runs(analysis_id);
