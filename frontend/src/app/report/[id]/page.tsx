import Link from "next/link";
import { DiagnosisReport } from "@/components/twosource/DiagnosisReport";
import { GithubProofSummary } from "@/components/twosource/GithubProofSummary";
import { ProofSummary } from "@/components/twosource/ProofSummary";
import { ProjectProofSummary } from "@/components/twosource/ProjectProofSummary";
import { RealityEvaluation } from "@/components/twosource/RealityEvaluation";
import { twosourceApi } from "@/lib/api/twosourceApi";

export const dynamic = "force-dynamic";

export default async function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const report = await twosourceApi.report(id).catch(() => {
    return null;
  });

  if (!report) {
    return (
      <main className="mx-auto grid min-h-screen max-w-3xl content-center gap-5 px-6 py-8">
        <p className="text-sm font-semibold uppercase tracking-wide text-rust">Report</p>
        <h1 className="text-4xl font-semibold">Analysis not available</h1>
        <p className="leading-7 text-stone-700">
          This Day 0 build stores analyses in memory. If the backend restarted, this report ID no longer exists. Submit
          the intake again to generate a fresh report.
        </p>
        <Link className="w-fit bg-ink px-4 py-2 font-semibold text-white" href="/analyze">
          New proof intake
        </Link>
      </main>
    );
  }

  const submittedSources = report.sources.filter(
    (source) => !source.metadata.discovered_from_profile && !source.metadata.discovered_from_repo_homepage
  );

  return (
    <main className="mx-auto grid max-w-5xl gap-6 px-6 py-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wide text-rust">Report</p>
          <h1 className="mt-2 text-4xl font-semibold">{report.analysis.target_role}</h1>
          <p className="mt-2 text-sm text-stone-700">Analysis ID: {report.analysis.id}</p>
        </div>
        <Link className="border border-ink px-4 py-2 font-semibold" href={`/dashboard/internal/${id}`}>
          Internal proof dashboard
        </Link>
      </header>

      <ProofSummary report={report} />
      <section className="panel">
        <h2 className="text-xl font-semibold">Submitted Sources</h2>
        <div className="mt-4 grid gap-2">
          {submittedSources.map((source) => (
            <div className="flex flex-wrap justify-between gap-3 border border-line p-3 text-sm" key={source.id}>
              <span>{source.source_type}</span>
              <span>{source.title ?? source.url ?? "stored text source"}</span>
              <strong>{source.verification_status}</strong>
            </div>
          ))}
        </div>
      </section>

      <GithubProofSummary report={report} />
      <ProjectProofSummary report={report} />
      <RealityEvaluation analysisId={id} report={report} />
      <DiagnosisReport report={report} />
    </main>
  );
}
