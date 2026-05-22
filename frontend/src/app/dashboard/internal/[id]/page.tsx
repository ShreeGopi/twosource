import Link from "next/link";
import { twosourceApi } from "@/lib/api/twosourceApi";

export const dynamic = "force-dynamic";

export default async function InternalDashboardPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const report = await twosourceApi.report(id).catch(() => {
    return null;
  });

  if (!report) {
    return (
      <main className="mx-auto grid min-h-screen max-w-3xl content-center gap-5 px-6 py-8">
        <p className="text-sm font-semibold uppercase tracking-wide text-rust">Internal Dashboard</p>
        <h1 className="text-4xl font-semibold">Analysis not available</h1>
        <p className="leading-7 text-stone-700">
          This Day 0 build stores analyses in memory. If the backend restarted, older report IDs disappear. Submit the
          proof intake again to create a fresh analysis.
        </p>
        <div className="flex flex-wrap gap-3">
          <Link className="bg-ink px-4 py-2 font-semibold text-white" href="/analyze">
            New proof intake
          </Link>
          <Link className="border border-ink px-4 py-2 font-semibold" href="/">
            Home
          </Link>
        </div>
      </main>
    );
  }

  return (
    <main className="mx-auto grid max-w-6xl gap-6 px-6 py-8">
      <header>
        <p className="text-sm font-semibold uppercase tracking-wide text-rust">Internal Dashboard</p>
        <h1 className="mt-2 text-4xl font-semibold">Proof Debug View</h1>
        <p className="mt-2 text-sm text-stone-700">Analysis ID: {id}</p>
      </header>

      <section className="panel">
        <h2 className="text-xl font-semibold">Sources</h2>
        <pre className="mt-4 overflow-auto bg-paper p-3 text-xs">{JSON.stringify(report.sources, null, 2)}</pre>
      </section>

      <section className="panel">
        <h2 className="text-xl font-semibold">Proof Checks</h2>
        <pre className="mt-4 overflow-auto bg-paper p-3 text-xs">{JSON.stringify(report.proof_checks, null, 2)}</pre>
      </section>
    </main>
  );
}
