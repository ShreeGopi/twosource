import type { AnalysisReport, ProofStatus } from "@/lib/types/twosource";

type Props = {
  report: AnalysisReport;
};

const statusTone: Record<ProofStatus, string> = {
  verified: "text-moss",
  partial: "text-steel",
  unverified: "text-rust",
  failed: "text-rust"
};

export function ProjectProofSummary({ report }: Props) {
  const summaries = report.project_summaries ?? [];

  if (summaries.length === 0) {
    return null;
  }

  return (
    <section className="panel">
      <h2 className="text-xl font-semibold">Extra Proof Submitted</h2>
      <div className="mt-4 grid gap-3">
        {summaries.map((project) => (
          <div className="grid gap-2 border border-line p-3 text-sm" key={`${project.project_name}-${project.live_url ?? ""}`}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <strong>{project.project_name || "Unnamed project"}</strong>
              <span className={statusTone[project.proof_status]}>proof: {project.proof_status}</span>
            </div>
            <div className="grid gap-1 text-stone-700 md:grid-cols-2">
              <span>Live URL: {project.live_url || "missing"} ({project.live_url_status})</span>
              <span>Repo mapping: {project.repo_mapping_source}</span>
              <span>Matched repo: {project.matched_repo_name ?? project.matched_repo_url ?? "missing"}</span>
              <span>Repo status: {project.repo_status}</span>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
