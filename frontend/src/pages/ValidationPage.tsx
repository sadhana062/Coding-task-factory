import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Code2,
  FlaskConical,
  Loader2,
  Play,
  RefreshCw,
  ShieldCheck,
  Terminal,
} from "lucide-react";
import { api } from "../services/api";
import { GeneratedTask } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const ValidationPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [tasks, setTasks] = useState<GeneratedTask[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<number>(0);
  const [valData, setValData] = useState<any>(null);
  const [running, setRunning] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadValidation = async (tid: number) => {
    if (!tid) return;
    const data = await api.getValidation(tid);
    setValData(data);
  };

  useEffect(() => {
    (async () => {
      try {
        const list = await api.listTasks();
        setTasks(list);
        const qId = Number(searchParams.get("task"));
        const initial = list.find((t) => t.id === qId)?.id || list[0]?.id || 0;
        setSelectedTaskId(initial);
        if (initial) await loadValidation(initial);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleSelectTask = async (tid: number) => {
    setSelectedTaskId(tid);
    setSearchParams({ task: String(tid) }, { replace: true });
    await loadValidation(tid);
  };

  const handleRunValidation = async () => {
    if (!selectedTaskId) return;
    setRunning(true);
    try {
      await api.runValidation(selectedTaskId);
      await loadValidation(selectedTaskId);
    } finally {
      setRunning(false);
    }
  };

  if (loading) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">Loading validation dashboard...</div>;
  }

  if (tasks.length === 0) {
    return (
      <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">
        No generated coding tasks available yet. Generate a coding task first.
      </div>
    );
  }

  const latest = valData?.latest_report;
  const refInfo = valData?.reference_implementation;
  const feat = valData?.feature_suite;
  const reg = valData?.regression_suite;
  const isBlocked = latest?.final_status === "blocked";

  return (
    <div className="space-y-6">
      {/* Control Header */}
      <div className="glass-panel flex flex-wrap items-center justify-between gap-4 rounded-2xl p-5">
        <div className="flex flex-wrap items-center gap-3">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Target Task
          </label>
          <select
            value={selectedTaskId}
            onChange={(e) => handleSelectTask(Number(e.target.value))}
            className="max-w-md rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2 text-sm text-white outline-none focus:border-cyan-400"
          >
            {tasks.map((t) => (
              <option key={t.id} value={t.id}>
                {t.task_code} — {t.title}
              </option>
            ))}
          </select>
          {latest && <StatusBadge status={running ? "running" : latest.final_status} />}
        </div>

        <div className="flex gap-2.5">
          <button
            onClick={() => loadValidation(selectedTaskId)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-blue-500/25 bg-white/5 px-3 py-2 text-xs text-slate-200 hover:bg-white/10"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
          <button
            onClick={handleRunValidation}
            disabled={running}
            className="glow-button inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-xs font-bold text-white disabled:opacity-50"
          >
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {running ? "Executing Validation..." : "Run Validation"}
          </button>
        </div>
      </div>

      {isBlocked && (
        <div className="flex items-start gap-3 rounded-2xl border border-amber-500/40 bg-amber-500/10 p-4 text-xs text-amber-200">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
          <div>
            <div className="font-bold text-amber-300">
              Isolated Execution Blocked (Docker Unavailable)
            </div>
            <p className="mt-1">
              {latest?.evidence?.blocked_reason ||
                "Docker is not available on this host. Per security policy, untrusted repository code is never executed directly on the main server."}
            </p>
          </div>
        </div>
      )}

      {/* Three Major Validation Sections */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* 1. Reference Implementation Validation */}
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Code2 className="h-5 w-5 text-blue-400" />
              <h3 className="text-sm font-bold text-white">1. Reference Implementation</h3>
            </div>
            <StatusBadge
              status={
                running
                  ? "running"
                  : latest?.build_status || refInfo?.status || "not_started"
              }
            />
          </div>
          <div className="space-y-1.5 text-xs text-slate-300">
            <div>
              Solution Status: <span className="font-semibold text-white">{refInfo?.status}</span>
            </div>
            <div>
              Changed Files: <span className="font-semibold text-white">{refInfo?.files_count || 0}</span>
            </div>
            <div>
              Build Command:{" "}
              <code className="text-cyan-300">{latest?.build_command || "Not run"}</code>
            </div>
            <div>
              Build Exit Code:{" "}
              <code className="text-white">
                {latest?.build_exit_code !== null && latest?.build_exit_code !== undefined
                  ? latest.build_exit_code
                  : "N/A"}
              </code>
            </div>
          </div>
        </div>

        {/* 2. Feature Test Validation */}
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <FlaskConical className="h-5 w-5 text-purple-400" />
              <h3 className="text-sm font-bold text-white">2. Feature Tests</h3>
            </div>
            <StatusBadge status={running ? "running" : feat?.execution_status || "not_started"} />
          </div>
          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div className="rounded-lg bg-white/[0.03] p-2">
              <span className="block text-[10px] text-slate-400">Total</span>
              <span className="font-bold text-white">{feat?.total_tests || 0}</span>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2">
              <span className="block text-[10px] text-slate-400">Passed</span>
              <span className="font-bold text-emerald-400">{feat?.passed_tests || 0}</span>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2">
              <span className="block text-[10px] text-slate-400">Failed</span>
              <span className="font-bold text-rose-400">{feat?.failed_tests || 0}</span>
            </div>
          </div>
          <div className="text-xs text-slate-400">
            Framework: <span className="text-slate-200">{feat?.framework || "N/A"}</span> · Duration:{" "}
            <span className="text-slate-200">
              {feat?.execution_duration_ms ? `${feat.execution_duration_ms} ms` : "N/A"}
            </span>
          </div>
        </div>

        {/* 3. Regression Test Validation */}
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-cyan-400" />
              <h3 className="text-sm font-bold text-white">3. Regression Tests</h3>
            </div>
            <StatusBadge status={running ? "running" : reg?.execution_status || "not_started"} />
          </div>
          <div className="grid grid-cols-3 gap-2 text-center text-xs">
            <div className="rounded-lg bg-white/[0.03] p-2">
              <span className="block text-[10px] text-slate-400">Baseline Fail</span>
              <span className="font-bold text-amber-400">{reg?.baseline_failures || 0}</span>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2">
              <span className="block text-[10px] text-slate-400">New Regressions</span>
              <span className="font-bold text-rose-400">{reg?.new_regression_failures || 0}</span>
            </div>
            <div className="rounded-lg bg-white/[0.03] p-2">
              <span className="block text-[10px] text-slate-400">Passed</span>
              <span className="font-bold text-emerald-400">{reg?.passed_tests || 0}</span>
            </div>
          </div>
          <div className="text-xs text-slate-400">
            Blocked: <span className="text-amber-300">{reg?.blocked_tests || 0}</span> · Duration:{" "}
            <span className="text-slate-200">
              {reg?.execution_duration_ms ? `${reg.execution_duration_ms} ms` : "N/A"}
            </span>
          </div>
        </div>
      </div>

      {/* Terminal-Style Execution Log Panel */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-cyan-400" />
            <h3 className="text-sm font-bold text-white">Execution Log Output</h3>
          </div>
          {latest && (
            <span className="text-xs text-slate-400">
              Final Status: <b className="uppercase text-white">{latest.final_status}</b>
            </span>
          )}
        </div>
        <pre className="max-h-[420px] overflow-auto rounded-xl border border-blue-500/20 bg-[#03060E] p-4 font-mono text-xs leading-relaxed text-slate-200">
          {latest?.execution_logs ||
            "No execution logs recorded yet. Click 'Run Validation' to execute build, feature tests, and regression checks in Docker isolation."}
        </pre>
      </div>
    </div>
  );
};
