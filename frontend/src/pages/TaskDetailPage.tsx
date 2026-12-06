import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Download,
  Edit3,
  FileText,
  Play,
  RefreshCw,
  Save,
} from "lucide-react";
import { api } from "../services/api";
import { GeneratedTask } from "../types";
import { StatusBadge } from "../components/StatusBadge";

const TABS = [
  "Overview",
  "Requirements",
  "Repository Context",
  "Reference Implementation",
  "Feature Tests",
  "Regression Tests",
  "Validation Evidence",
] as const;

type TabName = (typeof TABS)[number];

export const TaskDetailPage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const taskId = Number(id);

  const [task, setTask] = useState<GeneratedTask | null>(null);
  const [activeTab, setActiveTab] = useState<TabName>("Overview");
  const [loading, setLoading] = useState(true);
  const [validating, setValidating] = useState(false);

  // Edit mode
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  const [editDesc, setEditDesc] = useState("");

  const loadTask = async () => {
    setLoading(true);
    try {
      const data = await api.getTask(taskId);
      setTask(data);
      setEditTitle(data.title);
      setEditDesc(data.description);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTask();
  }, [taskId]);

  const handleSave = async () => {
    if (!task) return;
    const updated = await api.updateTask(task.id, {
      title: editTitle,
      description: editDesc,
    });
    setTask(updated);
    setEditing(false);
  };

  const handleRunValidation = async () => {
    if (!task) return;
    setValidating(true);
    try {
      await api.runValidation(task.id);
      await loadTask();
      setActiveTab("Validation Evidence");
    } finally {
      setValidating(false);
    }
  };

  const handleRegenerate = async () => {
    if (!task) return;
    await api.regenerateTask(task.id);
    await loadTask();
  };

  if (loading) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">Loading task package...</div>;
  }

  if (!task) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-rose-300">Task not found.</div>;
  }

  const featureSuite = task.test_suites?.find((s) => s.test_type === "feature");
  const regressionSuite = task.test_suites?.find((s) => s.test_type === "regression");
  const latestVal = task.validation_reports?.[0];

  return (
    <div className="space-y-6">
      {/* Top Action Header */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <button
              onClick={() => navigate("/tasks")}
              className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Generated Tasks
            </button>
            <div className="flex flex-wrap items-center gap-2.5 pt-1">
              <span className="rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-xs font-bold text-cyan-300">
                {task.task_code}
              </span>
              <h2 className="text-xl font-bold text-white">{task.title}</h2>
              <StatusBadge status={task.status} />
            </div>
            <p className="text-xs text-slate-400">
              {task.repository_name} · {task.category} · {task.difficulty} · {task.programming_language}
              {task.framework ? ` (${task.framework})` : ""}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleRegenerate}
              className="inline-flex items-center gap-1.5 rounded-xl border border-purple-500/30 bg-purple-500/10 px-3.5 py-2 text-xs font-semibold text-purple-200 hover:bg-purple-500/20"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Regenerate
            </button>
            <a
              href={`/api/tasks/${task.id}/export`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-blue-500/30 bg-blue-500/10 px-3.5 py-2 text-xs font-semibold text-blue-200 hover:bg-blue-500/20"
            >
              <Download className="h-3.5 w-3.5" /> Download ZIP
            </a>
            <a
              href={`/api/reports/${task.id}?format=pdf`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-3.5 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/20"
            >
              <FileText className="h-3.5 w-3.5" /> Export PDF
            </a>
            <button
              onClick={handleRunValidation}
              disabled={validating}
              className="glow-button inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold text-white"
            >
              <Play className="h-3.5 w-3.5" />
              {validating ? "Running..." : "Run Validation"}
            </button>
          </div>
        </div>

        {/* Tab Bar */}
        <div className="flex flex-wrap gap-1.5 border-t border-blue-500/15 pt-3">
          {TABS.map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                activeTab === tab
                  ? "bg-blue-600/25 text-white border border-blue-500/40 shadow-[0_0_14px_rgba(37,99,235,0.25)]"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-200 border border-transparent"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {/* Tab Body */}
      <div className="glass-card rounded-2xl p-6">
        {activeTab === "Overview" && (
          <div className="space-y-5">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Task Overview</h3>
              {!editing ? (
                <button
                  onClick={() => setEditing(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/30 px-3 py-1.5 text-xs text-blue-200 hover:bg-blue-500/15"
                >
                  <Edit3 className="h-3.5 w-3.5" /> Edit Task
                </button>
              ) : (
                <button
                  onClick={handleSave}
                  className="glow-button inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-white"
                >
                  <Save className="h-3.5 w-3.5" /> Save Changes
                </button>
              )}
            </div>

            {editing ? (
              <div className="space-y-3">
                <input
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  className="w-full rounded-xl border border-blue-500/30 bg-[#070B18] px-3.5 py-2 text-sm text-white"
                />
                <textarea
                  rows={4}
                  value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  className="w-full rounded-xl border border-blue-500/30 bg-[#070B18] p-3.5 text-sm text-white"
                />
              </div>
            ) : (
              <p className="text-sm leading-relaxed text-slate-300">{task.description}</p>
            )}

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Generation Mode</span>
                <span className="mt-1 block font-semibold capitalize text-cyan-300">
                  {task.generation_mode}
                </span>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Target Module</span>
                <code className="mt-1 block truncate text-white">
                  {task.target_module || "N/A"}
                </code>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Reference Status</span>
                <div className="mt-1">
                  <StatusBadge status={task.reference_implementation?.implementation_status || "missing"} />
                </div>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Latest Validation</span>
                <div className="mt-1">
                  <StatusBadge status={latestVal?.final_status || "not_started"} />
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === "Requirements" && (
          <div className="space-y-5 text-sm">
            <div>
              <h3 className="text-sm font-bold text-cyan-300">Problem Statement</h3>
              <p className="mt-1.5 whitespace-pre-line text-slate-300">{task.problem_statement}</p>
            </div>
            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
              <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-blue-300">
                  Functional Requirements
                </h4>
                <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-300">
                  {(task.requirements?.functional || []).map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-purple-300">
                  Acceptance Criteria
                </h4>
                <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-300">
                  {(task.acceptance_criteria || []).map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-300">
                  Non-Functional Requirements
                </h4>
                <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-300">
                  {(task.requirements?.non_functional || []).map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-amber-300">
                  Edge Cases & Expected Behavior
                </h4>
                <p className="mt-1.5 text-xs text-slate-200">{task.requirements?.expected_behavior}</p>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-400">
                  {(task.requirements?.edge_cases || []).map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {activeTab === "Repository Context" && (
          <div className="space-y-4 text-xs">
            <h3 className="text-base font-bold text-white">Starting Repository Snapshot</h3>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Branch</span>
                <code className="mt-1 block text-cyan-300">
                  {task.repo_context?.starting_branch || "N/A"}
                </code>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Starting Commit Hash</span>
                <code className="mt-1 block text-purple-300">
                  {task.repo_context?.starting_commit || "Snapshot only"}
                </code>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3.5">
                <span className="text-slate-400 block">Starting Version</span>
                <code className="mt-1 block text-emerald-300">
                  {task.repo_context?.starting_version || "N/A"}
                </code>
              </div>
            </div>
            <div className="rounded-xl bg-white/[0.02] p-4 border border-blue-500/15">
              <div className="font-semibold text-white mb-2">Relevant Source Files</div>
              <div className="flex flex-wrap gap-2">
                {(task.repo_context?.relevant_files || []).map((f) => (
                  <code key={f} className="rounded bg-blue-500/15 px-2 py-1 text-blue-200">
                    {f}
                  </code>
                ))}
              </div>
              <div className="font-semibold text-white mt-4 mb-2">Existing Interfaces / Symbols</div>
              <div className="flex flex-wrap gap-2">
                {(task.repo_context?.existing_interfaces || []).map((iface) => (
                  <code key={iface} className="rounded bg-purple-500/15 px-2 py-1 text-purple-200">
                    {iface}
                  </code>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === "Reference Implementation" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Reference Solution</h3>
              <StatusBadge status={task.reference_implementation?.implementation_status || "missing"} />
            </div>
            <p className="text-xs text-slate-300">{task.reference_implementation?.explanation}</p>
            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                Unified Diff
              </h4>
              <pre className="max-h-[420px] overflow-auto rounded-xl border border-blue-500/20 bg-[#050812] p-4 font-mono text-xs text-slate-200">
                {task.reference_implementation?.diff || "No automated diff generated (manual implementation required)."}
              </pre>
            </div>
          </div>
        )}

        {activeTab === "Feature Tests" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-white">Automated Feature Tests</h3>
                <p className="text-xs text-slate-400">
                  Framework: {featureSuite?.framework || "N/A"} · Total: {featureSuite?.total_tests || 0} · Passed:{" "}
                  {featureSuite?.passed_tests || 0} · Failed: {featureSuite?.failed_tests || 0}
                </p>
              </div>
              <StatusBadge status={featureSuite?.execution_status || "not_started"} />
            </div>

            {featureSuite?.error_details && (
              <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200">
                {featureSuite.error_details}
              </div>
            )}

            {(featureSuite?.test_files || []).map((tf, idx) => (
              <div key={idx} className="space-y-2">
                <div className="font-mono text-xs font-semibold text-cyan-300">{tf.path}</div>
                <pre className="max-h-96 overflow-auto rounded-xl border border-blue-500/20 bg-[#050812] p-4 font-mono text-xs text-slate-200">
                  {tf.content}
                </pre>
              </div>
            ))}
          </div>
        )}

        {activeTab === "Regression Tests" && (
          <div className="space-y-4 text-xs">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Baseline & Regression Suite</h3>
              <StatusBadge status={regressionSuite?.execution_status || "not_started"} />
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-xl bg-white/[0.03] p-3">
                <span className="text-slate-400 block">Total Baseline Files/Tests</span>
                <span className="text-lg font-bold text-white">{regressionSuite?.total_tests || 0}</span>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3">
                <span className="text-slate-400 block">Passed</span>
                <span className="text-lg font-bold text-emerald-400">{regressionSuite?.passed_tests || 0}</span>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3">
                <span className="text-slate-400 block">Pre-existing Baseline Failures</span>
                <span className="text-lg font-bold text-amber-400">{regressionSuite?.baseline_failures || 0}</span>
              </div>
              <div className="rounded-xl bg-white/[0.03] p-3">
                <span className="text-slate-400 block">New Regressions</span>
                <span className="text-lg font-bold text-rose-400">
                  {regressionSuite?.new_regression_failures || 0}
                </span>
              </div>
            </div>
            <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-4">
              <div className="mb-2 font-semibold text-white">Tracked Baseline Test Files</div>
              {(regressionSuite?.test_files || []).length === 0 ? (
                <p className="text-slate-400">No existing test files detected in repository.</p>
              ) : (
                <ul className="space-y-1 font-mono text-slate-300">
                  {regressionSuite?.test_files.map((tf, idx) => (
                    <li key={idx}>• {tf.path}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {activeTab === "Validation Evidence" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-base font-bold text-white">Execution Logs & Validation Evidence</h3>
              <StatusBadge status={latestVal?.final_status || "not_started"} />
            </div>
            {!latestVal ? (
              <div className="rounded-xl border border-blue-500/20 bg-white/[0.02] p-6 text-center text-xs text-slate-400">
                Validation has not been executed yet. Click <b>Run Validation</b> to execute inside Docker isolation.
              </div>
            ) : (
              <>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
                  <div className="rounded-xl bg-white/[0.03] p-3">
                    <span className="text-slate-400 block mb-1">Build Status</span>
                    <StatusBadge status={latestVal.build_status} />
                  </div>
                  <div className="rounded-xl bg-white/[0.03] p-3">
                    <span className="text-slate-400 block mb-1">Feature Tests</span>
                    <StatusBadge status={latestVal.feature_test_status} />
                  </div>
                  <div className="rounded-xl bg-white/[0.03] p-3">
                    <span className="text-slate-400 block mb-1">Regression Check</span>
                    <StatusBadge status={latestVal.regression_status} />
                  </div>
                </div>
                <pre className="max-h-96 overflow-auto rounded-xl border border-blue-500/20 bg-[#040711] p-4 font-mono text-xs text-emerald-200/90">
                  {latestVal.execution_logs}
                </pre>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
