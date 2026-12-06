import React from "react";

interface StatusBadgeProps {
  status: string;
}

const STYLES: Record<string, string> = {
  passed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
  validated: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
  completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
  analyzed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
  detected: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
  success: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",

  generated: "bg-blue-500/15 text-blue-300 border-blue-500/35",
  running: "bg-cyan-500/15 text-cyan-300 border-cyan-500/35 animate-pulse",
  analyzing: "bg-cyan-500/15 text-cyan-300 border-cyan-500/35 animate-pulse",

  blocked: "bg-amber-500/15 text-amber-300 border-amber-500/35",
  manual_required: "bg-amber-500/15 text-amber-300 border-amber-500/35",
  incomplete: "bg-amber-500/15 text-amber-300 border-amber-500/35",
  warning: "bg-amber-500/15 text-amber-300 border-amber-500/35",
  missing: "bg-amber-500/15 text-amber-300 border-amber-500/35",

  failed: "bg-rose-500/15 text-rose-300 border-rose-500/35",
  error: "bg-rose-500/15 text-rose-300 border-rose-500/35",
  unsupported: "bg-rose-500/15 text-rose-300 border-rose-500/35",

  not_started: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  pending: "bg-slate-500/15 text-slate-300 border-slate-500/30",
  draft: "bg-purple-500/15 text-purple-300 border-purple-500/35",
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const key = (status || "not_started").toLowerCase();
  const cls = STYLES[key] || STYLES.not_started;
  const label = key.replace(/_/g, " ");
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${cls}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
    </span>
  );
};
