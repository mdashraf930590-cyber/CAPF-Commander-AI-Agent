"use client";

import { CheckCircle2, HelpCircle, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { SyllabusNode } from "@/lib/types";

interface SyllabusViewProps {
  onAskTutor: (prompt: string) => void;
  onRefreshDashboard: () => void;
}

export default function SyllabusView({ onAskTutor, onRefreshDashboard }: SyllabusViewProps) {
  const [nodes, setNodes] = useState<SyllabusNode[]>([]);
  const [paperFilter, setPaperFilter] = useState("ALL");
  const [query, setQuery] = useState("");
  const [statusNotice, setStatusNotice] = useState("");

  async function loadTree() {
    const data = await apiFetch<SyllabusNode[]>("/api/syllabus/tree");
    setNodes(data);
  }

  useEffect(() => {
    apiFetch<SyllabusNode[]>("/api/syllabus/tree")
      .then(setNodes)
      .catch(() => {});
  }, []);

  async function updateStatus(
    node: SyllabusNode,
    status: SyllabusNode["status"],
    activeRecallPassed: boolean
  ) {
    const res = await apiFetch<{ note: string }>(`/api/syllabus/progress/${node.id}`, {
      method: "PATCH",
      body: JSON.stringify({
        status,
        hours_spent_delta: 0.5,
        active_recall_passed: activeRecallPassed,
      }),
    });
    setStatusNotice(`${node.code}: ${res.note}`);
    await loadTree();
    onRefreshDashboard();
  }

  const filtered = nodes.filter((n) => {
    if (paperFilter !== "ALL" && n.paper !== paperFilter) return false;
    if (query) {
      const q = query.toLowerCase();
      return (
        n.subject.toLowerCase().includes(q) ||
        n.chapter.toLowerCase().includes(q) ||
        n.topic.toLowerCase().includes(q) ||
        n.micro_objectives.some((m) => m.toLowerCase().includes(q))
      );
    }
    return true;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold">Official UPSC CAPF AC Syllabus Intelligence</h2>
          <p className="text-xs text-[var(--text-muted)]">
            Paper I (250M), Paper II (200M), Stage II PST/PET & Stage III Interview (150M). Reading once moves a
            chapter to Needs Revision until Active Recall passes.
          </p>
        </div>
      </div>

      {statusNotice && (
        <div role="status" aria-live="polite" className="rounded-xl border border-blue-500/40 bg-blue-500/10 px-4 py-2 text-xs">
          {statusNotice}
        </div>
      )}

      <search className="flex flex-wrap gap-3 items-center">
        <div className="flex gap-1.5 flex-wrap">
          {["ALL", "Paper I", "Paper II", "Stage II", "Stage III"].map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setPaperFilter(p)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer ${
                paperFilter === p
                  ? "bg-blue-700 text-white"
                  : "border border-[var(--border-subtle)] bg-[var(--bg-surface)]"
              }`}
            >
              {p}
            </button>
          ))}
        </div>
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-[var(--text-muted)]" />
          <input
            type="search"
            aria-label="Filter syllabus chapters and micro-objectives"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search Polity, Internal Security, Precis, 800m..."
            className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] pl-9 pr-3 py-2 text-sm"
          />
        </div>
      </search>

      <div className="space-y-3">
        {filtered.map((n) => (
          <article
            key={n.id}
            className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-3"
          >
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-mono font-semibold px-2 py-0.5 rounded bg-[var(--bg-muted)]">
                    {n.code}
                  </span>
                  <span className="font-semibold text-blue-600 dark:text-blue-400">
                    {n.paper} • {n.subject}
                  </span>
                  <span className="text-[var(--text-muted)]">Priority {n.weightage_priority}/5</span>
                  {n.is_sample && <span className="text-amber-500 font-semibold">(Sample Progress)</span>}
                </div>
                <h3 className="font-bold text-base mt-1">{n.chapter}</h3>
                <p className="text-xs text-[var(--text-muted)]">
                  {n.topic} → {n.subtopic} • Est. {n.estimated_hours}h (Logged: {n.hours_spent}h)
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label={`Status for ${n.chapter}`}
                  value={n.status}
                  onChange={(e) =>
                    updateStatus(n, e.target.value as SyllabusNode["status"], n.active_recall_passed)
                  }
                  className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-1.5 text-xs font-semibold"
                >
                  <option value="not_started">Not Started</option>
                  <option value="in_progress">In Progress</option>
                  <option value="needs_revision">Needs Revision</option>
                  <option value="completed">Completed (Mastered)</option>
                </select>
                <button
                  type="button"
                  onClick={() => updateStatus(n, "completed", true)}
                  className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Pass Recall
                </button>
                <button
                  type="button"
                  onClick={() =>
                    onAskTutor(`Teach me ${n.subject} - ${n.chapter} for UPSC CAPF AC with key points and 1 MCQ.`)
                  }
                  className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-subtle)] text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                >
                  <HelpCircle className="w-3.5 h-3.5" /> Teach Me
                </button>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-3 text-xs pt-1">
              <div className="rounded-xl bg-[var(--bg-canvas)] p-3 border border-[var(--border-subtle)]">
                <div className="font-semibold mb-1">Micro-Learning Objectives</div>
                <ul className="list-disc pl-4 space-y-1 text-[var(--text-muted)]">
                  {n.micro_objectives.map((m, idx) => (
                    <li key={idx}>{m}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl bg-[var(--bg-canvas)] p-3 border border-[var(--border-subtle)] flex flex-col justify-between">
                <div>
                  <div className="font-semibold mb-1">Recommended Books & Sources</div>
                  <p className="text-[var(--text-muted)]">{n.recommended_sources.join(" • ")}</p>
                </div>
                <div className="mt-2 flex items-center justify-between">
                  <span>Mastery: <strong>{n.mastery_score}%</strong></span>
                  <span>Next Revision: <strong>{n.next_revision_date || "Not scheduled"}</strong></span>
                </div>
              </div>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
