import React, { useEffect, useState } from "react";
import { Download, Eye, FileJson, FileText } from "lucide-react";
import { api } from "../services/api";
import { StatusBadge } from "../components/StatusBadge";

export const ReportsPage: React.FC = () => {
  const [reports, setReports] = useState<any[]>([]);
  const [selectedReport, setSelectedReport] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listReports()
      .then((list) => {
        setReports(list);
        if (list.length > 0) {
          api.getReportJson(list[0].task_id).then(setSelectedReport).catch(() => {});
        }
      })
      .finally(() => setLoading(false));
  }, []);

  const handleInspect = async (taskId: number) => {
    const data = await api.getReportJson(taskId);
    setSelectedReport(data);
  };

  if (loading) {
    return <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">Loading validation reports...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="glass-card overflow-hidden rounded-2xl">
        <div className="border-b border-blue-500/15 px-6 py-4">
          <h2 className="text-base font-bold text-white">Validation Reports ({reports.length})</h2>
          <p className="text-xs text-slate-400">
            Export complete validation evidence in JSON, ZIP task package, or PDF format
          </p>
        </div>

        {reports.length === 0 ? (
          <div className="p-8 text-center text-xs text-slate-400">No tasks or reports available yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-blue-500/15 bg-white/[0.02] text-[11px] uppercase text-slate-400">
                <tr>
                  <th className="px-5 py-3">Task</th>
                  <th className="px-4 py-3">Repository</th>
                  <th className="px-4 py-3">Build</th>
                  <th className="px-4 py-3">Feature Tests</th>
                  <th className="px-4 py-3">Regression</th>
                  <th className="px-4 py-3">Final</th>
                  <th className="px-5 py-3 text-right">Exports</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-blue-500/10">
                {reports.map((r) => (
                  <tr key={r.task_id} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-3.5 font-semibold text-white">
                      <span className="mr-2 font-mono text-cyan-400">{r.task_code}</span>
                      {r.title}
                    </td>
                    <td className="px-4 py-3.5 text-slate-300">{r.repository_name}</td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={r.build_status} />
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={r.feature_test_status} />
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={r.regression_status} />
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={r.final_status} />
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex gap-1.5">
                        <button
                          onClick={() => handleInspect(r.task_id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-blue-500/25 bg-blue-500/10 px-2.5 py-1 text-blue-200 hover:bg-blue-500/20"
                        >
                          <Eye className="h-3.5 w-3.5" /> Preview
                        </button>
                        <a
                          href={`/api/reports/${r.task_id}?format=json`}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg border border-purple-500/25 bg-purple-500/10 px-2.5 py-1 text-purple-200 hover:bg-purple-500/20"
                        >
                          <FileJson className="h-3.5 w-3.5" /> JSON
                        </a>
                        <a
                          href={`/api/reports/${r.task_id}?format=pdf`}
                          className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/25 bg-emerald-500/10 px-2.5 py-1 text-emerald-200 hover:bg-emerald-500/20"
                        >
                          <FileText className="h-3.5 w-3.5" /> PDF
                        </a>
                        <a
                          href={`/api/reports/${r.task_id}?format=zip`}
                          className="inline-flex items-center gap-1 rounded-lg border border-cyan-500/25 bg-cyan-500/10 px-2.5 py-1 text-cyan-200 hover:bg-cyan-500/20"
                        >
                          <Download className="h-3.5 w-3.5" /> ZIP
                        </a>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selectedReport && (
        <div className="glass-panel rounded-2xl p-6">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">
              Structured 10-Section Report Preview ({selectedReport["1_task_overview"]?.task_code})
            </h3>
            <StatusBadge status={selectedReport["10_final_status"]?.final_status || "not_started"} />
          </div>
          <pre className="max-h-[420px] overflow-auto rounded-xl border border-blue-500/20 bg-[#050812] p-4 font-mono text-xs text-slate-200">
            {JSON.stringify(selectedReport, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
};
