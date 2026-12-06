import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { CheckCircle2, Loader2, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { AppSettings, Repository } from "../types";

const CATEGORIES = [
  "New feature development",
  "API development",
  "Database functionality",
  "Authentication",
  "Business logic",
  "Performance improvement",
  "Error handling",
  "Bug fixing",
];

const DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"] as const;

const PIPELINE_STEPS = [
  "Analyzing repository structure & dependencies",
  "Inspecting target module interfaces & AST",
  "Generating clear requirements & acceptance criteria",
  "Recording starting branch, commit hash & version",
  "Generating reference implementation & unified diff",
  "Synthesizing feature & baseline regression test suites",
];

export const TaskGeneratorPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [repos, setRepos] = useState<Repository[]>([]);
  const [settings, setSettings] = useState<AppSettings | null>(null);

  const [repoId, setRepoId] = useState<number>(0);
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [difficulty, setDifficulty] = useState<"Beginner" | "Intermediate" | "Advanced">("Intermediate");
  const [targetModule, setTargetModule] = useState("");
  const [language, setLanguage] = useState("");
  const [description, setDescription] = useState("");
  const [testingReqs, setTestingReqs] = useState("");
  const [useAi, setUseAi] = useState(true);

  const [generating, setGenerating] = useState(false);
  const [activeStep, setActiveStep] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.listRepositories(), api.getSettings()]).then(([repoList, cfg]) => {
      setRepos(repoList);
      setSettings(cfg);
      const qRepo = Number(searchParams.get("repo"));
      const chosen = repoList.find((r) => r.id === qRepo) || repoList[0];
      if (chosen) {
        setRepoId(chosen.id);
        setLanguage(chosen.language || "");
        const qMod = searchParams.get("module") || "";
        const sourceFiles = chosen.analysis_data?.source_files || [];
        setTargetModule(qMod || sourceFiles[0] || "");
      }
    });
  }, []);

  const selectedRepo = repos.find((r) => r.id === repoId);
  const sourceFiles = selectedRepo?.analysis_data?.source_files || [];

  const handleRepoChange = (newId: number) => {
    setRepoId(newId);
    const repo = repos.find((r) => r.id === newId);
    if (repo) {
      setLanguage(repo.language || "");
      setTargetModule(repo.analysis_data?.source_files?.[0] || "");
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!repoId) return;
    setGenerating(true);
    setError(null);
    setActiveStep(0);

    const interval = setInterval(() => {
      setActiveStep((prev) => (prev < PIPELINE_STEPS.length - 1 ? prev + 1 : prev));
    }, 450);

    try {
      const task = await api.generateTask({
        repository_id: repoId,
        category,
        difficulty,
        feature_description: description,
        target_module: targetModule,
        programming_language: language,
        testing_requirements: testingReqs,
        use_ai: useAi,
      });
      clearInterval(interval);
      navigate(`/tasks/${task.id}`);
    } catch (err: any) {
      clearInterval(interval);
      setError(err.message || "Failed to generate coding task.");
      setGenerating(false);
    }
  };

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
      <form onSubmit={handleGenerate} className="glass-card rounded-2xl p-6 space-y-5 xl:col-span-2">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-blue-500/15 pb-4">
          <div>
            <h2 className="text-lg font-bold text-white">Coding Task Generator</h2>
            <p className="text-xs text-slate-400">
              12-step reusable pipeline grounded in actual repository modules and interfaces
            </p>
          </div>
          {settings && (
            <span className="rounded-full border border-cyan-500/35 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-300">
              Mode: {settings.ai.active_mode === "ai" ? `AI (${settings.ai.provider})` : "Deterministic Template Fallback"}
            </span>
          )}
        </div>

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Repository</label>
            <select
              value={repoId}
              onChange={(e) => handleRepoChange(Number(e.target.value))}
              required
              className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
            >
              {repos.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name} ({r.language || "Unanalyzed"})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Feature Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Difficulty</label>
            <div className="grid grid-cols-3 gap-2">
              {DIFFICULTIES.map((d) => (
                <button
                  type="button"
                  key={d}
                  onClick={() => setDifficulty(d)}
                  className={`rounded-xl border py-2 text-xs font-semibold transition ${
                    difficulty === d
                      ? "border-cyan-400 bg-blue-600/25 text-white shadow-[0_0_15px_rgba(37,99,235,0.3)]"
                      : "border-blue-500/20 bg-[#070B18]/70 text-slate-400 hover:text-white"
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Target Module</label>
            {sourceFiles.length > 0 ? (
              <select
                value={targetModule}
                onChange={(e) => setTargetModule(e.target.value)}
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
              >
                {sourceFiles.map((f) => (
                  <option key={f} value={f}>
                    {f}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={targetModule}
                onChange={(e) => setTargetModule(e.target.value)}
                placeholder="e.g., src/service.py"
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400"
              />
            )}
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">
              Programming Language
            </label>
            <input
              type="text"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              placeholder="Auto-detected from repository"
              className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400"
            />
          </div>

          <div className="flex items-end pb-1">
            <label className="flex cursor-pointer items-center gap-2.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={useAi}
                onChange={(e) => setUseAi(e.target.checked)}
                className="h-4 w-4 rounded border-blue-500/40 bg-[#070B18] text-blue-600"
              />
              <span>Use AI provider when configured (falls back safely if unset)</span>
            </label>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-slate-300">
            Feature Description (Optional — auto-synthesized from module AST if blank)
          </label>
          <textarea
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe the realistic feature extension, API endpoint, or bug fix..."
            className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] p-3.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-slate-300">
            Testing Requirements (Optional)
          </label>
          <textarea
            rows={2}
            value={testingReqs}
            onChange={(e) => setTestingReqs(e.target.value)}
            placeholder="Specify boundary conditions, error cases, or compatibility assertions..."
            className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] p-3.5 text-sm text-white placeholder-slate-500 outline-none focus:border-cyan-400"
          />
        </div>

        <button
          type="submit"
          disabled={!repoId || generating}
          className="glow-button inline-flex w-full items-center justify-center gap-2.5 rounded-xl px-6 py-3.5 text-sm font-bold text-white disabled:opacity-50"
        >
          {generating ? (
            <Loader2 className="h-5 w-5 animate-spin" />
          ) : (
            <Sparkles className="h-5 w-5" />
          )}
          {generating ? "Generating Coding Task Package..." : "Generate Coding Task"}
        </button>
      </form>

      {/* Pipeline Live Progress Sidebar */}
      <div className="glass-panel rounded-2xl p-6 space-y-5">
        <div>
          <h3 className="text-base font-bold text-white">Reusable Generation Strategy</h3>
          <p className="mt-1 text-xs text-slate-400">
            Produces non-invented, testable tasks anchored to the repository's starting commit.
          </p>
        </div>

        <div className="space-y-3">
          {PIPELINE_STEPS.map((step, idx) => {
            const done = generating && idx < activeStep;
            const current = generating && idx === activeStep;
            return (
              <div
                key={idx}
                className={`flex items-start gap-3 rounded-xl border p-3 text-xs transition ${
                  current
                    ? "border-cyan-400/50 bg-blue-500/15 text-white"
                    : done
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                    : "border-blue-500/15 bg-white/[0.02] text-slate-400"
                }`}
              >
                <CheckCircle2
                  className={`mt-0.5 h-4 w-4 shrink-0 ${
                    done ? "text-emerald-400" : current ? "text-cyan-400 animate-pulse" : "text-slate-600"
                  }`}
                />
                <span>{step}</span>
              </div>
            );
          })}
        </div>

        {selectedRepo && (
          <div className="rounded-xl border border-blue-500/20 bg-[#070B18]/70 p-4 text-xs space-y-1.5">
            <div className="font-semibold text-cyan-300">Selected Repository Context</div>
            <div className="text-slate-300">
              Branch: <code className="text-white">{selectedRepo.current_branch || "N/A"}</code>
            </div>
            <div className="text-slate-300">
              Commit:{" "}
              <code className="text-white">
                {selectedRepo.starting_commit ? selectedRepo.starting_commit.slice(0, 12) : "Snapshot"}
              </code>
            </div>
            <div className="text-slate-300">
              Test Runner: <code className="text-white">{selectedRepo.test_command || "None"}</code>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
