"use client";

import { Calendar, Download, RefreshCw, ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch, downloadIcsCalendar } from "@/lib/api";
import type { StudySession } from "@/lib/types";

interface PlannerRoutineViewProps {
  onRefreshDashboard: () => void;
}

export default function PlannerRoutineView({ onRefreshDashboard }: PlannerRoutineViewProps) {
  const [sessions, setSessions] = useState<StudySession[]>([]);
  const [notice, setNotice] = useState("");
  const [availRemaining, setAvailRemaining] = useState(90);

  async function loadRange() {
    const list = await apiFetch<StudySession[]>("/api/planner/range?days=7");
    setSessions(list);
  }

  useEffect(() => {
    apiFetch<StudySession[]>("/api/planner/range?days=7")
      .then(setSessions)
      .catch(() => {});
  }, []);

  async function generateToday(minimumViable: boolean) {
    await apiFetch("/api/planner/generate", {
      method: "POST",
      body: JSON.stringify({ minimum_viable: minimumViable, overwrite: true }),
    });
    setNotice(
      minimumViable
        ? "Generated Busy-Day Minimum Viable Study Plan to protect consistency."
        : "Generated full balanced daily timetable."
    );
    await loadRange();
    onRefreshDashboard();
  }

  async function reorganizeDay() {
    const res = await apiFetch<{ message: string }>("/api/planner/reorganize", {
      method: "POST",
      body: JSON.stringify({ available_minutes_remaining: availRemaining }),
    });
    setNotice(res.message);
    await loadRange();
    onRefreshDashboard();
  }

  const grouped = sessions.reduce<Record<string, StudySession[]>>((acc, s) => {
    (acc[s.session_date] ||= []).push(s);
    return acc;
  }, {});

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold">Intelligent Study Planner & Routine Manager</h2>
          <p className="text-xs text-[var(--text-muted)]">
            Pomodoro + Active Recall + Interleaving + Burnout Guardrails + ICS Calendar Sync
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => generateToday(false)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-xs font-semibold px-3 py-2 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Regenerate Today
          </button>
          <button
            type="button"
            onClick={() => generateToday(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-xs font-semibold px-3 py-2 cursor-pointer"
          >
            <ShieldAlert className="w-3.5 h-3.5" /> Minimum Viable Plan
          </button>
          <button
            type="button"
            onClick={() => downloadIcsCalendar().catch(() => {})}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-xs font-semibold px-3 py-2 cursor-pointer"
          >
            <Download className="w-3.5 h-3.5" /> Export .ICS Calendar
          </button>
        </div>
      </div>

      {notice && (
        <div role="status" aria-live="polite" className="rounded-xl border border-blue-500/40 bg-blue-500/10 px-4 py-2.5 text-xs">
          {notice}
        </div>
      )}

      <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="text-sm">
          <strong>Missed a session or schedule shifted?</strong> Reallocate incomplete high-priority blocks without
          violating your sleep window.
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="avail_min" className="text-xs font-medium">
            Minutes left today:
          </label>
          <input
            id="avail_min"
            type="number"
            min={20}
            max={360}
            value={availRemaining}
            onChange={(e) => setAvailRemaining(Number(e.target.value))}
            className="w-20 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2 py-1.5 text-sm"
          />
          <button
            type="button"
            onClick={reorganizeDay}
            className="rounded-xl bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold px-3 py-2 cursor-pointer"
          >
            Auto-Reorganize
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {Object.entries(grouped).map(([day, items]) => (
          <section
            key={day}
            className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-3"
          >
            <h3 className="font-bold text-sm flex items-center gap-2">
              <Calendar className="w-4 h-4 text-blue-500" /> {day}
            </h3>
            <div className="responsive-table-wrapper" role="region" aria-label={`Schedule for ${day}`} tabIndex={0}>
              <table>
                <thead>
                  <tr className="text-left text-xs uppercase text-[var(--text-muted)]">
                    <th className="p-2">Time</th>
                    <th className="p-2">Session</th>
                    <th className="p-2">Subject</th>
                    <th className="p-2">Technique</th>
                    <th className="p-2">Status</th>
                  </tr>
                </thead>
                <tbody className="text-xs">
                  {items.map((s) => (
                    <tr key={s.id} className="border-t border-[var(--border-subtle)]">
                      <td data-label="Time" className="p-2 font-mono font-semibold">
                        {s.start_time}–{s.end_time} ({s.planned_minutes}m)
                      </td>
                      <td data-label="Session" className="p-2 font-medium">
                        {s.title}
                      </td>
                      <td data-label="Subject" className="p-2 text-[var(--text-muted)]">
                        {s.subject}
                      </td>
                      <td data-label="Technique" className="p-2 text-[var(--text-muted)]">
                        {s.technique}
                      </td>
                      <td data-label="Status" className="p-2 font-semibold capitalize">
                        {s.status}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
