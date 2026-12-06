import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Code2,
  FolderGit2,
  ListChecks,
  Microscope,
  PlusCircle,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api } from "../services/api";
import { DashboardStats } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadStats = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getDashboardStats();
      setStats(data);
    } catch (err: any) {
      setError(err.message || "Failed to load dashboard metrics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 7 }).map((_, i) => (
            <div key={i} className="glass-card h-28 animate-pulse rounded-2xl p-5" />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="glass-card h-72 animate-pulse rounded-2xl lg:col-span-2" />
          <div className="glass-card h-72 animate-pulse rounded-2xl" />
        </div>
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="glass-panel rounded-2xl p-8 text-center">
        <AlertTriangle className="mx-auto h-10 w-10 text-rose-400" />
        <h2 className="mt-3 text-lg font-semibold text-white">Unable to Load Dashboard</h2>
        <p className="mt-1 text-sm text-slate-400">{error || "Backend API unreachable."}</p>
        <button
          onClick={loadStats}
          className="glow-button mt-5 inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold text-white"
        >
          <RefreshCw className="h-4 w-4" /> Retry
        </button>
      </div>
    );
  }

  const m = stats.metrics;

  const cards = [
    {
      label: "Total Repositories",
      value: m.total_repositories,
      sub: "Uploaded, cloned & sample",
      icon: FolderGit2,
      accent: "from-blue-500/25 to-blue-600/5 border-blue-500/30 text-blue-400",
    },
    {
      label: "Analyzed Repositories",
      value: m.analyzed_repositories,
      sub: "AST & dependency scanned",
      icon: Microscope,
      accent: "from-cyan-500/25 to-cyan-600/5 border-cyan-500/30 text-cyan-400",
    },
    {
      label: "Generated Coding Tasks",
      value: m.total_generated_tasks,
      sub: "Benchmark specifications",
      icon: ListChecks,
      accent: "from-purple-500/25 to-purple-600/5 border-purple-500/30 text-purple-400",
    },
    {
      label: "Reference Implementations",
      value: m.completed_reference_implementations,
      sub: "Completed diff solutions",
      icon: Code2,
      accent: "from-emerald-500/25 to-emerald-600/5 border-emerald-500/30 text-emerald-400",
    },
    {
      label: "Feature Tests Passed",
      value: m.feature_tests_passed,
      sub: "Verified feature cases",
      icon: CheckCircle2,
      accent: "from-emerald-500/25 to-emerald-600/5 border-emerald-500/30 text-emerald-400",
    },
    {
      label: "Regression Checks Passed",
      value: m.regression_checks_passed,
      sub: "Zero new regressions",
      icon: ShieldCheck,
      accent: "from-cyan-500/25 to-cyan-600/5 border-cyan-500/30 text-cyan-400",
    },
    {
      label: "Failed / Blocked Tasks",
      value: m.failed_validation_tasks,
      sub: "Requires attention or Docker",
      icon: ShieldAlert,
      accent: "from-amber-500/25 to-rose-600/5 border-amber-500/30 text-amber-400",
    },
  ];

  const nonZeroValidation = stats.charts.validation_success_rate.filter((v) => v.value > 0);

  return (
    <div className="space-y-6">
      {/* Quick Actions Banner */}
      <div className="glass-panel flex flex-col justify-between gap-4 rounded-2xl p-5 md:flex-row md:items-center">
        <div>
          <h2 className="text-base font-bold text-white sm:text-lg">
            AI Software Engineering Task Pipeline
          </h2>
          <p className="mt-1 text-xs text-slate-400 sm:text-sm">
            Transform real repositories into verified feature-development benchmarks with reference implementations and regression evidence.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <button
            onClick={() => navigate("/repositories")}
            className="inline-flex items-center gap-2 rounded-xl border border-blue-500/30 bg-blue-500/10 px-4 py-2 text-xs font-semibold text-blue-200 transition hover:bg-blue-500/20"
          >
            <PlusCircle className="h-4 w-4" /> Add Repository
          </button>
          <button
            onClick={() => navigate("/generator")}
            className="glow-button inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold text-white"
          >
            <Sparkles className="h-4 w-4" /> Generate Coding Task
          </button>
        </div>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="glass-card rounded-2xl p-5">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-medium text-slate-400">{c.label}</p>
                  <p className="mt-2 text-3xl font-extrabold tracking-tight text-white">
                    {c.value}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">{c.sub}</p>
                </div>
                <div
                  className={`flex h-11 w-11 items-center justify-center rounded-xl border bg-gradient-to-br ${c.accent}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Chart A: Task Generation Activity */}
        <div className="glass-card rounded-2xl p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">Task Generation Activity</h3>
              <p className="text-xs text-slate-400">Coding tasks generated per day</p>
            </div>
          </div>
          {stats.charts.task_generation_activity.length === 0 ? (
            <div className="flex h-56 items-center justify-center text-xs text-slate-400">
              No coding tasks generated yet. Use Task Generator to create your first benchmark.
            </div>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.charts.task_generation_activity}>
                  <defs>
                    <linearGradient id="taskAreaGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563EB" stopOpacity={0.55} />
                      <stop offset="95%" stopColor="#06B6D4" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0B1224",
                      border: "1px solid rgba(59,130,246,0.3)",
                      borderRadius: "10px",
                      fontSize: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="tasks"
                    stroke="#06B6D4"
                    strokeWidth={2.5}
                    fill="url(#taskAreaGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Chart B: Validation Success Rate */}
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white">Validation Status Breakdown</h3>
          <p className="mb-4 text-xs text-slate-400">Latest validation outcomes across tasks</p>
          {nonZeroValidation.length === 0 ? (
            <div className="flex h-56 items-center justify-center text-xs text-slate-400">
              No tasks available to measure validation outcomes.
            </div>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={nonZeroValidation}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={48}
                    outerRadius={78}
                    paddingAngle={4}
                  >
                    {nonZeroValidation.map((entry, idx) => (
                      <Cell key={idx} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0B1224",
                      border: "1px solid rgba(59,130,246,0.3)",
                      borderRadius: "10px",
                      fontSize: "12px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
          <div className="mt-2 flex flex-wrap justify-center gap-3 text-xs">
            {stats.charts.validation_success_rate.map((item) => (
              <div key={item.name} className="flex items-center gap-1.5 text-slate-300">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: item.color }} />
                <span>
                  {item.name}: {item.value}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Chart C + Recent Activity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white">Repository Distribution</h3>
          <p className="mb-4 text-xs text-slate-400">Repositories grouped by primary language</p>
          {stats.charts.repository_distribution.length === 0 ? (
            <div className="flex h-52 items-center justify-center text-xs text-slate-400">
              No repositories registered yet.
            </div>
          ) : (
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.charts.repository_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="language" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0B1224",
                      border: "1px solid rgba(59,130,246,0.3)",
                      borderRadius: "10px",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="count" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Recent Activity */}
        <div className="glass-card rounded-2xl p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-white">Recent Activity</h3>
              <p className="text-xs text-slate-400">Uploads, analyses, task generation & validation</p>
            </div>
            <button
              onClick={loadStats}
              className="rounded-lg border border-blue-500/20 p-1.5 text-slate-400 hover:text-white"
              title="Refresh"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
          </div>
          <div className="max-h-52 space-y-2.5 overflow-y-auto pr-1">
            {stats.recent_activities.length === 0 ? (
              <p className="text-xs text-slate-400">No activity events recorded yet.</p>
            ) : (
              stats.recent_activities.map((act) => (
                <div
                  key={act.id}
                  className="flex items-start justify-between gap-3 rounded-xl border border-blue-500/10 bg-white/[0.02] p-3"
                >
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium text-slate-200">{act.title}</p>
                    {act.details && (
                      <p className="mt-0.5 truncate text-[11px] text-slate-400">{act.details}</p>
                    )}
                  </div>
                  <StatusBadge status={act.status} />
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Recent Repositories, Tasks, Reports */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="glass-card rounded-2xl p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Recent Repositories</h3>
            <button
              onClick={() => navigate("/repositories")}
              className="inline-flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
            >
              View all <ArrowRight className="h-3 w-3" />
            </button>
          </div>
          <div className="space-y-2.5">
            {stats.recent_repositories.map((r) => (
              <div
                key={r.id}
                onClick={() => navigate(`/analysis?repo=${r.id}`)}
                className="flex cursor-pointer items-center justify-between rounded-xl border border-blue-500/10 bg-white/[0.02] p-3 transition hover:border-blue-500/35"
              >
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-white">{r.name}</div>
                  <div className="text-[11px] text-slate-400">
                    {r.language || "Pending"} {r.framework ? `· ${r.framework}` : ""}
                  </div>
                </div>
                <StatusBadge status={r.analysis_status} />
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Recent Generated Tasks</h3>
            <button
              onClick={() => navigate("/tasks")}
              className="inline-flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
            >
              View all <ArrowRight className="h-3 w-3" />
            </button>
          </div>
          {stats.recent_tasks.length === 0 ? (
            <p className="text-xs text-slate-400">No tasks generated yet.</p>
          ) : (
            <div className="space-y-2.5">
              {stats.recent_tasks.map((t) => (
                <div
                  key={t.id}
                  onClick={() => navigate(`/tasks/${t.id}`)}
                  className="flex cursor-pointer items-center justify-between rounded-xl border border-blue-500/10 bg-white/[0.02] p-3 transition hover:border-blue-500/35"
                >
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold text-white">
                      <span className="mr-1.5 font-mono text-cyan-400">{t.task_code}</span>
                      {t.title}
                    </div>
                    <div className="text-[11px] text-slate-400">
                      {t.repository_name} · {t.difficulty}
                    </div>
                  </div>
                  <StatusBadge status={t.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="glass-card rounded-2xl p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Recent Validation Reports</h3>
            <button
              onClick={() => navigate("/reports")}
              className="inline-flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
            >
              View all <ArrowRight className="h-3 w-3" />
            </button>
          </div>
          {stats.recent_reports.length === 0 ? (
            <p className="text-xs text-slate-400">No validation runs executed yet.</p>
          ) : (
            <div className="space-y-2.5">
              {stats.recent_reports.map((rep) => (
                <div
                  key={rep.id}
                  onClick={() => navigate(`/validation?task=${rep.task_id}`)}
                  className="flex cursor-pointer items-center justify-between rounded-xl border border-blue-500/10 bg-white/[0.02] p-3 transition hover:border-blue-500/35"
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-white">
                      Task #{rep.task_id} Validation
                    </div>
                    <div className="text-[11px] text-slate-400">
                      Build: {rep.build_status} · Feature: {rep.feature_test_status}
                    </div>
                  </div>
                  <StatusBadge status={rep.final_status} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
