"use client";

import { BarChart3, Bot, CheckCircle2, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface DailyReportItem {
  id: number;
  report_date: string;
  accountability_score: number;
  planned_minutes: number;
  completed_minutes: number;
  tasks_planned: number;
  tasks_completed: number;
  mentor_feedback: string;
  is_sample: boolean;
}

interface WeeklyReportItem {
  id: number;
  week_start: string;
  week_end: string;
  total_study_hours: number;
  avg_accountability: number;
  weak_areas: string[];
  recommendations: string[];
  narrative_report: string;
}

interface AgentRunItem {
  id: number;
  agent_name: string;
  intent: string;
  input_summary: string;
  output_summary: string;
  tools_called: string[];
  status: string;
  requires_approval: boolean;
  latency_ms: number;
  created_at: string;
}

export default function AnalyticsAgentsView({ onRefreshDashboard }: { onRefreshDashboard: () => void }) {
  const [dailyReports, setDailyReports] = useState<DailyReportItem[]>([]);
  const [weeklyReports, setWeeklyReports] = useState<WeeklyReportItem[]>([]);
  const [agentRuns, setAgentRuns] = useState<AgentRunItem[]>([]);

  async function loadAll() {
    const [d, w, a] = await Promise.all([
      apiFetch<DailyReportItem[]>("/api/analytics/eod-reports"),
      apiFetch<WeeklyReportItem[]>("/api/analytics/weekly-reports"),
      apiFetch<AgentRunItem[]>("/api/agents/runs"),
    ]);
    setDailyReports(d);
    setWeeklyReports(w);
    setAgentRuns(a);
  }

  useEffect(() => {
    Promise.all([
      apiFetch<DailyReportItem[]>("/api/analytics/eod-reports"),
      apiFetch<WeeklyReportItem[]>("/api/analytics/weekly-reports"),
      apiFetch<AgentRunItem[]>("/api/agents/runs"),
    ])
      .then(([d, w, a]) => {
        setDailyReports(d);
        setWeeklyReports(w);
        setAgentRuns(a);
      })
      .catch(() => {});
  }, []);

  async function generateEOD() {
    await apiFetch("/api/analytics/eod-report", { method: "POST" });
    await loadAll();
    onRefreshDashboard();
  }

  async function generateWeekly() {
    await apiFetch("/api/analytics/weekly-report", { method: "POST" });
    await loadAll();
  }

  async function handleApproval(runId: number, approve: boolean) {
    await apiFetch(`/api/agents/runs/${runId}/approve?approve=${approve}`, { method: "POST" });
    await loadAll();
    onRefreshDashboard();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-blue-500" /> Performance Reports & Multi-Agent Telemetry
          </h2>
          <p className="text-xs text-[var(--text-muted)]">
            Daily EOD Accountability Reports, Sunday Weekly Audits, and Human-Approval Agent Logs
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={generateEOD}
            className="rounded-xl bg-blue-700 text-white text-xs font-semibold px-3.5 py-2 cursor-pointer"
          >
            Generate Today&apos;s EOD Report
          </button>
          <button
            type="button"
            onClick={generateWeekly}
            className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
          >
            Run Sunday Weekly Audit
          </button>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <section className="space-y-3">
          <h3 className="font-bold text-base">Daily & Weekly Reports</h3>
          {weeklyReports.map((w) => (
            <article key={w.id} className="rounded-2xl border border-blue-500/40 bg-blue-500/10 p-4 space-y-2 text-xs">
              <div className="font-bold text-sm">
                Weekly Report ({w.week_start} to {w.week_end})
              </div>
              <p>{w.narrative_report}</p>
              <ul className="list-disc pl-4">
                {w.recommendations.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </article>
          ))}
          {dailyReports.map((d) => (
            <article key={d.id} className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-1.5 text-xs">
              <div className="flex justify-between font-bold">
                <span>{d.report_date} {d.is_sample && "(Sample)"}</span>
                <span className="text-blue-500">Accountability: {d.accountability_score}/100</span>
              </div>
              <div className="text-[var(--text-muted)]">
                Studied {d.completed_minutes}/{d.planned_minutes}m • Tasks {d.tasks_completed}/{d.tasks_planned}
              </div>
              <p>{d.mentor_feedback}</p>
            </article>
          ))}
        </section>

        <section className="space-y-3">
          <h3 className="font-bold text-base flex items-center gap-2">
            <Bot className="w-4 h-4 text-amber-500" /> Multi-Agent Execution & Approval Audit
          </h3>
          <div className="space-y-2.5 max-h-[540px] overflow-y-auto pr-1">
            {agentRuns.map((run) => (
              <div
                key={run.id}
                className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3.5 space-y-1.5 text-xs"
              >
                <div className="flex justify-between items-center">
                  <span className="font-bold text-blue-600 dark:text-blue-300">{run.agent_name}</span>
                  <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-[var(--bg-muted)]">
                    {run.status} • {run.latency_ms}ms
                  </span>
                </div>
                <div className="text-[var(--text-muted)]">Intent: {run.intent} • Tools: {run.tools_called.join(", ")}</div>
                <p className="line-clamp-3">{run.output_summary}</p>
                {run.status === "pending_approval" && (
                  <div className="flex gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() => handleApproval(run.id, true)}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 text-white px-2.5 py-1 font-semibold cursor-pointer"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Approve & Execute
                    </button>
                    <button
                      type="button"
                      onClick={() => handleApproval(run.id, false)}
                      className="inline-flex items-center gap-1 rounded-lg bg-rose-600 text-white px-2.5 py-1 font-semibold cursor-pointer"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
