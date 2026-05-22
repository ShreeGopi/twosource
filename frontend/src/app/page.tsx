import Link from "next/link";
import { HealthBadge } from "@/components/twosource/HealthBadge";

export default function HomePage() {
  return (
    <main className="min-h-screen">
      <section className="mx-auto flex min-h-screen max-w-6xl flex-col justify-between px-6 py-8">
        <header className="flex items-center justify-between">
          <strong>TWOSOURCE</strong>
          <HealthBadge />
        </header>

        <div className="max-w-3xl">
          <p className="text-sm font-semibold uppercase tracking-wide text-rust">Proof-based career positioning</p>
          <h1 className="mt-4 text-5xl font-semibold leading-tight">Find where your proof actually fits the market.</h1>
          <p className="mt-5 max-w-2xl text-lg leading-8 text-stone-700">
            TWOSOURCE compares Candidate Signal with Market Signal, verifies proof, and prepares an honest Market Fit
            Diagnosis. Day 0 verifies sources before any advice is shown.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link className="bg-ink px-5 py-3 font-semibold text-white" href="/analyze">
              Start proof intake
            </Link>
            <span className="border border-line bg-white px-5 py-3 font-semibold text-steel">No AI. No scraping.</span>
          </div>
        </div>

        <div className="grid gap-3 border-t border-line pt-6 text-sm text-stone-700 md:grid-cols-4">
          <span>Candidate Signal</span>
          <span>Market Signal</span>
          <span>Proof Verification</span>
          <span>Missing Proof</span>
        </div>
      </section>
    </main>
  );
}
