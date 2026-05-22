"use client";

import { useEffect, useState } from "react";
import { twosourceApi } from "@/lib/api/twosourceApi";

export function HealthBadge() {
  const [status, setStatus] = useState("checking");

  useEffect(() => {
    twosourceApi
      .health()
      .then((data) => setStatus(data.status))
      .catch(() => setStatus("offline"));
  }, []);

  return (
    <span className="border border-line bg-white px-3 py-1 text-xs font-semibold uppercase tracking-wide text-steel">
      Backend: {status}
    </span>
  );
}
