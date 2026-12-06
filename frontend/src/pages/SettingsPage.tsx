import React, { useEffect, useState } from "react";
import { Cpu, Database, KeyRound, Save, Server, Shield } from "lucide-react";
import { api } from "../services/api";
import { AppSettings } from "../types";
import { StatusBadge } from "../components/StatusBadge";

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [aiProvider, setAiProvider] = useState("template");
  const [aiModel, setAiModel] = useState("");
  const [aiBaseUrl, setAiBaseUrl] = useState("");
  const [useFallback, setUseFallback] = useState(true);
  const [timeoutSec, setTimeoutSec] = useState(120);
  const [memoryLimit, setMemoryLimit] = useState("512m");
  const [cpuLimit, setCpuLimit] = useState(1.0);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    api.getSettings().then((cfg) => {
      setSettings(cfg);
      setAiProvider(cfg.ai.provider);
      setAiModel(cfg.ai.model);
      setAiBaseUrl(cfg.ai.base_url);
      setUseFallback(cfg.ai.use_template_fallback);
      setTimeoutSec(cfg.execution.docker_timeout_seconds);
      setMemoryLimit(cfg.execution.docker_memory_limit);
      setCpuLimit(cfg.execution.docker_cpu_limit);
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    const updated = await api.updateSettings({
      ai_provider: aiProvider,
      ai_model: aiModel,
      ai_base_url: aiBaseUrl,
      use_template_fallback: useFallback,
      docker_timeout_seconds: timeoutSec,
      docker_memory_limit: memoryLimit,
      docker_cpu_limit: cpuLimit,
    });
    setSettings(updated);
    setSavedMsg("Settings saved cleanly.");
  };

  if (!settings) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">Loading settings...</div>;
  }

  return (
    <form onSubmit={handleSave} className="space-y-6">
      {savedMsg && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
          {savedMsg}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* AI Provider Settings */}
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2.5 border-b border-blue-500/15 pb-3">
            <Cpu className="h-5 w-5 text-cyan-400" />
            <div>
              <h2 className="text-base font-bold text-white">AI Provider Configuration</h2>
              <p className="text-xs text-slate-400">
                API keys are read securely from backend environment variables only
              </p>
            </div>
          </div>

          <div className="space-y-3 text-xs">
            <div>
              <label className="mb-1 block font-semibold text-slate-300">Provider</label>
              <select
                value={aiProvider}
                onChange={(e) => setAiProvider(e.target.value)}
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3 py-2 text-sm text-white"
              >
                <option value="template">Deterministic Template Engine (Offline)</option>
                <option value="openai">OpenAI</option>
                <option value="gemini">Google Gemini</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="openai_compatible">OpenAI-Compatible Endpoint</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block font-semibold text-slate-300">Model Identifier</label>
              <input
                type="text"
                value={aiModel}
                onChange={(e) => setAiModel(e.target.value)}
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3 py-2 text-sm text-white"
              />
            </div>

            <div>
              <label className="mb-1 block font-semibold text-slate-300">Custom Base URL (Optional)</label>
              <input
                type="text"
                value={aiBaseUrl}
                onChange={(e) => setAiBaseUrl(e.target.value)}
                placeholder="https://api.openai.com/v1"
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3 py-2 text-sm text-white placeholder-slate-500"
              />
            </div>

            <div className="rounded-xl border border-blue-500/15 bg-white/[0.02] p-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <KeyRound className="h-4 w-4 text-purple-400" />
                <span className="text-slate-300">
                  Backend <code>AI_API_KEY</code>:
                </span>
              </div>
              <span className="font-mono text-cyan-300">
                {settings.ai.api_key_configured ? settings.ai.api_key_masked : "Not Configured (.env)"}
              </span>
            </div>

            <label className="flex items-center gap-2 pt-1 text-slate-300">
              <input
                type="checkbox"
                checked={useFallback}
                onChange={(e) => setUseFallback(e.target.checked)}
                className="h-4 w-4 rounded"
              />
              <span>Automatically use deterministic template fallback when AI key is unavailable</span>
            </label>
          </div>
        </div>

        {/* Isolated Execution & Docker */}
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-blue-500/15 pb-3">
            <div className="flex items-center gap-2.5">
              <Shield className="h-5 w-5 text-blue-400" />
              <div>
                <h2 className="text-base font-bold text-white">Isolated Execution & Docker</h2>
                <p className="text-xs text-slate-400">Hardened container limits for untrusted repositories</p>
              </div>
            </div>
            <StatusBadge status={settings.execution.docker.available ? "detected" : "blocked"} />
          </div>

          <div className="rounded-xl border border-blue-500/20 bg-white/[0.02] p-3.5 text-xs text-slate-300">
            <div className="font-semibold text-white">Docker Engine Status</div>
            <p className="mt-1 text-slate-400">{settings.execution.docker.reason}</p>
          </div>

          <div className="grid grid-cols-3 gap-3 text-xs">
            <div>
              <label className="mb-1 block font-semibold text-slate-300">Timeout (s)</label>
              <input
                type="number"
                value={timeoutSec}
                onChange={(e) => setTimeoutSec(Number(e.target.value))}
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-300">Memory Limit</label>
              <input
                type="text"
                value={memoryLimit}
                onChange={(e) => setMemoryLimit(e.target.value)}
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="mb-1 block font-semibold text-slate-300">CPU Limit</label>
              <input
                type="number"
                step="0.25"
                value={cpuLimit}
                onChange={(e) => setCpuLimit(Number(e.target.value))}
                className="w-full rounded-xl border border-blue-500/25 bg-[#070B18] px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
            <div className="rounded-xl bg-white/[0.03] p-3">
              <div className="flex items-center gap-1.5 text-slate-400">
                <Database className="h-3.5 w-3.5 text-emerald-400" /> Database
              </div>
              <div className="mt-1 font-semibold text-white">
                {settings.database.dialect.toUpperCase()} · {settings.database.status}
              </div>
            </div>
            <div className="rounded-xl bg-white/[0.03] p-3">
              <div className="flex items-center gap-1.5 text-slate-400">
                <Server className="h-3.5 w-3.5 text-cyan-400" /> Application
              </div>
              <div className="mt-1 font-semibold text-white">
                v{settings.app_version} ({settings.environment})
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          className="glow-button inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-xs font-bold text-white"
        >
          <Save className="h-4 w-4" /> Save Configuration
        </button>
      </div>
    </form>
  );
};
