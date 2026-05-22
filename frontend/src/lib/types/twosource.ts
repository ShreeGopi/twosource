export type ProofStatus = "verified" | "partial" | "unverified" | "failed";
export type ProofSeverity = "info" | "warning" | "critical";
export type DiagnosisStatus = "not_started" | "reality_evaluation_ready" | "diagnosis_ready" | "failed";

export type ProjectInput = {
  project_name: string;
  live_url: string;
  repo_url_override?: string;
  reason?: string;
};

export type SourcePayload = {
  target_role?: string;
  resume_text: string;
  linkedin_url: string;
  linkedin_text?: string;
  github_profile_url: string;
  extra_projects: ProjectInput[];
  job_descriptions: string[];
};

export type AnalysisCreateRequest = {
  target_role: string;
};

export type Analysis = {
  id: string;
  target_role: string;
  status: string;
  diagnosis_status: DiagnosisStatus;
  final_diagnosis?: MarketFitDiagnosis;
  created_at: string;
};

export type SourceRecord = {
  id: string;
  analysis_id: string;
  source_type: string;
  title?: string | null;
  url?: string | null;
  raw_text?: string | null;
  metadata: Record<string, unknown>;
  verification_status: ProofStatus;
  created_at: string;
};

export type ProofCheck = {
  id: string;
  analysis_id: string;
  source_id?: string | null;
  check_type: string;
  status: ProofStatus;
  severity: ProofSeverity;
  result: Record<string, unknown>;
  created_at: string;
};

export type AnalysisReport = {
  analysis: Analysis;
  sources: SourceRecord[];
  proof_checks: ProofCheck[];
  project_summaries?: ProjectSummary[];
  github_proof_summaries?: GithubProofSummary[];
  diagnosis: MarketFitDiagnosis;
};

export type MarketFitDiagnosis = {
  diagnosis_status: DiagnosisStatus;
  message: string;
  target_role_reality_check?: string | null;
  supported_positioning?: DiagnosisItem[];
  risky_positioning?: DiagnosisItem[];
  market_demands_without_proof?: DiagnosisItem[];
  proof_bottlenecks?: DiagnosisItem[];
  optional_proof_repairs?: DiagnosisItem[];
  current_market_position?: string | null;
  strong_zone?: DiagnosisItem[];
  weak_zone?: DiagnosisItem[];
  blocked_zone?: DiagnosisItem[];
  missing_proof?: Array<DiagnosisItem | string>;
  skill_gaps?: DiagnosisItem[];
  project_credibility_warning?: Array<DiagnosisItem | string>;
  resume_repositioning_direction?: Array<DiagnosisItem | string>;
  application_strategy?: DiagnosisItem[];
  proof_repair_plan?: DiagnosisItem[];
  seven_day_proof_plan?: DiagnosisItem[];
  evidence_basis?: string[];
};

export type DiagnosisItem = Record<string, string | number | boolean | null | undefined>;

export type RealityProfile = {
  candidate_reality_profile: {
    claimed_skills: RealitySkill[];
    repo_evidenced_skills: RealitySkill[];
    live_proven_projects: Array<Record<string, unknown>>;
    weak_signals: string[];
    missing_proof: string[];
    project_credibility: ProjectCredibility[];
    repo_content_evidence: RepoContentEvidence[];
  };
  market_reality_profile: {
    job_description_count: number;
    skill_frequency: MarketSkillFrequency[];
    repeated_demands: MarketSkillFrequency[];
    required_skill_candidates: MarketSkillFrequency[];
    demand_levels: MarketSkillFrequency[];
  };
  signal_matrix: SignalMatrixRow[];
  reality_gaps: Record<string, SignalMatrixRow[]>;
};

export type RepoContentEvidence = {
  repo_name: string;
  repo_url?: string | null;
  files_checked: string[];
  paths_checked: string[];
  detected_skills: RepoDetectedSkill[];
  detected_capabilities: string[];
  warnings: string[];
};

export type RepoDetectedSkill = {
  skill: string;
  category: string;
  evidence_type: "metadata_evidence" | "dependency_evidence" | "config_evidence" | "readme_evidence" | "path_evidence";
  evidence_source: string;
  confidence: "strong" | "medium" | "weak";
  notes: string;
};

export type RealitySkill = {
  skill: string;
  category: string;
  sources: string[];
  evidence_level: "claimed_only" | "repo_evidenced_weak" | "repo_evidenced_medium" | "repo_evidenced_strong" | "live_supported";
  strongest_evidence_type?: string | null;
  evidence_notes: string[];
};

export type MarketSkillFrequency = {
  skill: string;
  category: string;
  job_description_mentions: number;
  demand_level: "none" | "low_demand" | "moderate_demand" | "high_demand";
};

export type ProjectCredibility = {
  repo_name: string;
  repo_url?: string | null;
  repo_exists: boolean;
  language?: string | null;
  updated_at?: string | null;
  live_url?: string | null;
  live_url_status: string;
  credibility_level: string;
  explanation: string;
};

export type SignalMatrixRow = {
  skill: string;
  category: string;
  candidate_status: string;
  market_demand: string;
  signal_state: string;
};

export type GithubProofSummary = {
  repo_name: string;
  repo_url: string;
  description?: string | null;
  language?: string | null;
  updated_at?: string | null;
  homepage?: string | null;
  live_url_status?: ProofStatus | null;
  proof_status: ProofStatus;
};

export type ProjectSummary = {
  project_name: string;
  live_url?: string | null;
  live_url_status: ProofStatus;
  matched_repo_url?: string | null;
  matched_repo_name?: string | null;
  repo_mapping_source: "auto_discovered_from_github_profile" | "manual_override" | "missing";
  repo_status: ProofStatus;
  proof_status: ProofStatus;
};
