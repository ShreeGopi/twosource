do $$
begin
  if exists (
    select 1
    from pg_constraint
    where conname = 'sources_source_type_check'
  ) then
    alter table sources drop constraint sources_source_type_check;
  end if;
end $$;

alter table sources
add constraint sources_source_type_check
check (
  source_type in (
    'resume',
    'linkedin_profile',
    'github_profile',
    'github_repo',
    'project_claim',
    'live_project_url',
    'job_description'
  )
);

do $$
begin
  if exists (
    select 1
    from pg_constraint
    where conname = 'proof_checks_check_type_check'
  ) then
    alter table proof_checks drop constraint proof_checks_check_type_check;
  end if;
end $$;

alter table proof_checks
add constraint proof_checks_check_type_check
check (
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
);
