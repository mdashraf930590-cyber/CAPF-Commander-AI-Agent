"use client";

import {
  Activity,
  Bell,
  BookOpen,
  CalendarClock,
  CheckCircle2,
  Clock,
  Flame,
  Newspaper,
  Play,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Target,
  Trophy,
  XCircle,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { apiFetch, formatSecToMinSec } from "@/lib/api";
import type { DashboardData, Reminder, StudySession } from "@/lib/types";

interface CommandDashboardProps {
  data: DashboardData;
  onRefresh: () => void;
  onNavigate: (tab: string) => void;
  onOpenChatWithPrompt: (prompt: string) => void;
}

export default function CommandDashboard({
  data,
  onRefresh,
  onNavigate,
  onOpenChatWithPrompt,
}: CommandDashboardProps) {
  const [activeTimerSession, setActiveTimerSession] = useState<StudySession | null>(null);
  const [secondsLeft, setSecondsLeft] = useState<number>(25 * 60);
  const [timerRunning, setTimerRunning] = useState(false);

  const [selectedReminder, setSelectedReminder] = useState<Reminder | null>(null);
  const [remCompleted, setRemCompleted] = useState(true);
  const [remActualMin, setRemActualMin] = useState(30);
  const [remDifficulty, setRemDifficulty] = useState("");
  const dialogRef = useRef<HTMLDialogElement>(null);

  const [busyAction, setBusyAction] = useState("");
  const [toast, setToast] = useState("");

  useEffect(() => {
    if (!timerRunning) return;
    const id = setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setTimerRunning(false);
          if (typeof Notification !== "undefined" && Notification.permission === "granted") {
            new Notification("CAPF COMMANDER", {
              body: `Pomodoro complete for ${activeTimerSession?.title || "Study Session"}! Confirm completion.`,
            });
          }
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [timerRunning, activeTimerSession]);

  function startSessionTimer(session: StudySession) {
    setActiveTimerSession(session);
    setSecondsLeft(Math.min(session.planned_minutes, 25) * 60);
    setTimerRunning(true);
    apiFetch(`/api/planner/sessions/${session.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: "in_progress" }),
    }).then(onRefresh).catch(() => {});
  }

  async function markSessionStatus(session: StudySession, status: "completed" | "missed") {
    setBusyAction(`session-${session.id}`);
    try {
      await apiFetch(`/api/planner/sessions/${session.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          status,
          actual_minutes: status === "completed" ? session.planned_minutes : 0,
        }),
      });
      if (activeTimerSession?.id === session.id) {
        setTimerRunning(false);
        setActiveTimerSession(null);
      }
      setToast(
        status === "completed"
          ? `Marked '${session.title}' completed!`
          : `Marked '${session.title}' missed — tap Reorganize Remaining Day to adapt.`
      );
      onRefresh();
    } finally {
      setBusyAction("");
    }
  }

  async function runQuickAction(kind: "mvp" | "reorganize" | "eod" | "tick") {
    setBusyAction(kind);
    try {
      if (kind === "mvp") {
        await apiFetch("/api/planner/generate", {
          method: "POST",
          body: JSON.stringify({ minimum_viable: true, overwrite: true }),
        });
        setToast("Switched today to a burnout-safe Minimum Viable Study Plan.");
      } else if (kind === "reorganize") {
        const res = await apiFetch<{ message: string }>("/api/planner/reorganize", {
          method: "POST",
          body: JSON.stringify({}),
        });
        setToast(res.message);
      } else if (kind === "eod") {
        const rep = await apiFetch<{ accountability_score: number }>("/api/analytics/eod-report", {
          method: "POST",
        });
        setToast(`Daily Accountability Report generated (Score: ${rep.accountability_score}/100).`);
      } else if (kind === "tick") {
        const res = await apiFetch<{ fired: number; escalated: number }>("/api/reminders/tick", {
          method: "POST",
        });
        setToast(`Reminder engine checked: ${res.fired} sent, ${res.escalated} overdue follow-ups.`);
      }
      onRefresh();
    } finally {
      setBusyAction("");
    }
  }

  function openReminderModal(rem: Reminder) {
    setSelectedReminder(rem);
    setRemCompleted(true);
    setRemActualMin(30);
    setRemDifficulty("");
    dialogRef.current?.showModal();
  }

  async function submitReminderModal(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedReminder) return;
    await apiFetch(`/api/reminders/${selectedReminder.id}/respond`, {
      method: "POST",
      body: JSON.stringify({
        completed: remCompleted,
        actual_minutes: remActualMin,
        difficulty: remDifficulty,
      }),
    });
    dialogRef.current?.close();
    setSelectedReminder(null);
    setToast("Accountability check-in logged.");
    onRefresh();
  }

  const mm = Math.floor(secondsLeft / 60).toString().padStart(2, "0");
  const ss = (secondsLeft % 60).toString().padStart(2, "0");

  return (
    <div className="space-y-6">
      {data.has_sample_data && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-amber-500 shrink-0" />
            <span>
              <strong>Sample Demo Data Active:</strong> Initial diagnostic mock, sample workout & starter syllabus
              progress are marked as demo records so you can explore every dashboard module immediately.
            </span>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("settings")}
            className="text-xs font-semibold underline cursor-pointer"
          >
            Manage / Clear Sample Data
          </button>
        </div>
      )}

      {toast && (
        <div
          role="status"
          aria-live="polite"
          className="flex items-center justify-between rounded-xl border border-blue-500/40 bg-blue-500/10 px-4 py-2.5 text-sm"
        >
          <span>{toast}</span>
          <button type="button" onClick={() => setToast("")} className="text-xs font-semibold cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {/* Top KPI Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-[var(--text-muted)]">
            <span>Exam Countdown</span>
            <Target className="w-4 h-4 text-blue-500" />
          </div>
          <div className="mt-2 text-3xl font-bold">{data.exam_countdown.days_remaining} days</div>
          <p className="mt-1 text-xs text-[var(--text-muted)]">
            {data.exam_countdown.target_exam} • {data.exam_countdown.exam_date}
          </p>
          <p className="mt-1 text-xs text-blue-500 font-medium">
            Notification in {data.exam_countdown.days_to_notification}d ({data.exam_countdown.notification_date})
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-[var(--text-muted)]">
            <span>Accountability & Streak</span>
            <Flame className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-3">
            <span className="text-3xl font-bold">{data.today_summary.accountability_score}%</span>
            <span className="text-sm font-semibold text-amber-500">{data.streak_days}d streak</span>
          </div>
          <p className="mt-1 text-xs text-[var(--text-muted)]">
            {data.today_summary.completed_minutes}/{data.today_summary.planned_minutes} min studied today (
            {data.today_summary.tasks_completed}/{data.today_summary.tasks_planned} tasks)
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-[var(--text-muted)]">
            <span>Syllabus Completion</span>
            <BookOpen className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-3xl font-bold">{data.syllabus_completion_pct}%</div>
          <div className="mt-2 h-2 rounded-full bg-[var(--bg-muted)] overflow-hidden">
            <div
              className="h-full bg-emerald-500 rounded-full"
              style={{ width: `${Math.min(100, data.syllabus_completion_pct)}%` }}
            />
          </div>
          <p className="mt-1.5 text-xs text-[var(--text-muted)]">
            {data.syllabus_counts.completed} mastered • {data.syllabus_counts.in_progress} active of{" "}
            {data.syllabus_counts.total} chapters
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-[var(--text-muted)]">
            <span>Revisions & Mistakes</span>
            <RefreshCw className="w-4 h-4 text-purple-500" />
          </div>
          <div className="mt-2 text-3xl font-bold">{data.revisions_due_today} due</div>
          <p className="mt-1 text-xs text-[var(--text-muted)]">
            {data.due_flashcards} flashcards • {data.due_topics} syllabus topics
          </p>
          <p className="mt-1 text-xs text-rose-500 font-medium">
            {data.unresolved_mistakes} unresolved mistake notebook items
          </p>
        </div>
      </section>

      {/* Quick Actions Bar */}
      <section className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => data.today_schedule[0] && startSessionTimer(data.today_schedule[0])}
          className="inline-flex items-center gap-1.5 rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <Play className="w-3.5 h-3.5" /> Start Study Session
        </button>
        <button
          type="button"
          onClick={() => runQuickAction("reorganize")}
          disabled={!!busyAction}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <CalendarClock className="w-3.5 h-3.5" /> Reorganize Missed Day
        </button>
        <button
          type="button"
          onClick={() => runQuickAction("mvp")}
          disabled={!!busyAction}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <ShieldAlert className="w-3.5 h-3.5" /> Busy-Day Minimum Viable Plan
        </button>
        <button
          type="button"
          onClick={() => onNavigate("current-affairs")}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <Newspaper className="w-3.5 h-3.5" /> Daily 10–15 MCQ Challenge
        </button>
        <button
          type="button"
          onClick={() => onNavigate("fitness")}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <Activity className="w-3.5 h-3.5" /> Log Workout
        </button>
        <button
          type="button"
          onClick={() => onNavigate("revision")}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Revise Due Topics
        </button>
        <button
          type="button"
          onClick={() => runQuickAction("eod")}
          disabled={!!busyAction}
          className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <Trophy className="w-3.5 h-3.5" /> Generate Daily EOD Report
        </button>
        <button
          type="button"
          onClick={() => onOpenChatWithPrompt("Give me my CAPF Morning Briefing for today")}
          className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500/15 border border-amber-500/40 text-amber-600 dark:text-amber-300 text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <Sparkles className="w-3.5 h-3.5" /> AI Morning Briefing
        </button>
      </section>

      {/* Active Pomodoro Focus Bar */}
      {activeTimerSession && (
        <section className="rounded-2xl border-2 border-blue-500/60 bg-blue-500/10 p-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-blue-500">
              Active Pomodoro Session
            </div>
            <div className="font-bold text-lg">{activeTimerSession.title}</div>
            <div className="text-xs text-[var(--text-muted)]">{activeTimerSession.technique}</div>
          </div>
          <div className="flex items-center gap-3">
            <span className="font-mono text-3xl font-bold tabular-nums">
              {mm}:{ss}
            </span>
            <button
              type="button"
              onClick={() => setTimerRunning((r) => !r)}
              className="rounded-lg bg-blue-700 text-white text-xs font-semibold px-3 py-2 cursor-pointer"
            >
              {timerRunning ? "Pause" : "Resume"}
            </button>
            <button
              type="button"
              onClick={() => markSessionStatus(activeTimerSession, "completed")}
              className="rounded-lg bg-emerald-600 text-white text-xs font-semibold px-3 py-2 cursor-pointer"
            >
              Confirm Complete
            </button>
          </div>
        </section>
      )}

      {/* Main Two-Column Grid */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Today's Schedule */}
        <section className="lg:col-span-2 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold">Today&apos;s Realistic Timetable</h2>
              <p className="text-xs text-[var(--text-muted)]">
                Working/College schedule • Never marks complete without your confirmation
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate("planner")}
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
            >
              Full Calendar →
            </button>
          </div>

          <div className="space-y-3">
            {data.today_schedule.map((s) => (
              <div
                key={s.id}
                className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3.5"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1 font-mono text-xs font-semibold px-2 py-0.5 rounded bg-[var(--bg-muted)]">
                      <Clock className="w-3 h-3" /> {s.start_time}–{s.end_time}
                    </span>
                    <span className="text-xs font-semibold uppercase px-2 py-0.5 rounded bg-blue-500/15 text-blue-600 dark:text-blue-300">
                      {s.category.replace("_", " ")}
                    </span>
                    {s.is_mvp && (
                      <span className="text-xs font-semibold px-2 py-0.5 rounded bg-amber-500/15 text-amber-600 dark:text-amber-300">
                        MVP Mode
                      </span>
                    )}
                    <span
                      className={`text-xs font-semibold px-2 py-0.5 rounded ${
                        s.status === "completed"
                          ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300"
                          : s.status === "missed"
                          ? "bg-rose-500/15 text-rose-500"
                          : "bg-slate-500/15 text-[var(--text-muted)]"
                      }`}
                    >
                      {s.status}
                    </span>
                  </div>
                  <div className="font-semibold text-sm">{s.title}</div>
                  {s.objectives?.length > 0 && (
                    <div className="text-xs text-[var(--text-muted)]">
                      Objectives: {s.objectives.slice(0, 2).join(" • ")}
                    </div>
                  )}
                </div>

                {s.status !== "completed" && (
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() => startSessionTimer(s)}
                      className="inline-flex items-center gap-1 rounded-lg bg-blue-700 hover:bg-blue-600 text-white text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                    >
                      <Play className="w-3 h-3" /> Start
                    </button>
                    <button
                      type="button"
                      onClick={() => markSessionStatus(s, "completed")}
                      disabled={busyAction === `session-${s.id}`}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                    >
                      <CheckCircle2 className="w-3 h-3" /> Done
                    </button>
                    <button
                      type="button"
                      onClick={() => markSessionStatus(s, "missed")}
                      className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-subtle)] text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                    >
                      <XCircle className="w-3 h-3" /> Missed
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </section>

        {/* Reminders + Fitness Snapshot */}
        <div className="space-y-6">
          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold flex items-center gap-2">
                <Bell className="w-4 h-4 text-amber-500" /> Autonomous Reminders
              </h2>
              <button
                type="button"
                onClick={() => runQuickAction("tick")}
                className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
              >
                Check Now
              </button>
            </div>
            {data.active_reminders.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)]">All scheduled check-ins resolved.</p>
            ) : (
              <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                {data.active_reminders.slice(0, 4).map((r) => (
                  <div
                    key={r.id}
                    className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold">{r.title}</span>
                      <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-500">
                        {r.status}
                      </span>
                    </div>
                    <p className="text-xs text-[var(--text-muted)]">{r.message}</p>
                    <button
                      type="button"
                      onClick={() => openReminderModal(r)}
                      className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
                    >
                      Respond / Log Minutes →
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold">PET Fitness Readiness</h2>
              <button
                type="button"
                onClick={() => onNavigate("fitness")}
                className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
              >
                Trainer →
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                <div className="text-[var(--text-muted)]">100m Sprint</div>
                <div className="font-bold text-sm mt-0.5">
                  {data.fitness_summary.personal_bests.run_100m_sec
                    ? `${data.fitness_summary.personal_bests.run_100m_sec}s`
                    : "—"}
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  Target: {data.fitness_summary.benchmarks.targets_human["100m"]}
                </div>
              </div>
              <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                <div className="text-[var(--text-muted)]">800m Run</div>
                <div className="font-bold text-sm mt-0.5">
                  {formatSecToMinSec(data.fitness_summary.personal_bests.run_800m_sec)}
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  Target: {data.fitness_summary.benchmarks.targets_human["800m"]}
                </div>
              </div>
              <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                <div className="text-[var(--text-muted)]">Long Jump</div>
                <div className="font-bold text-sm mt-0.5">
                  {data.fitness_summary.personal_bests.long_jump_m
                    ? `${data.fitness_summary.personal_bests.long_jump_m}m`
                    : "—"}
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  Target: {data.fitness_summary.benchmarks.targets_human["long_jump"]}
                </div>
              </div>
              <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                <div className="text-[var(--text-muted)]">Shot Put</div>
                <div className="font-bold text-sm mt-0.5">
                  {data.fitness_summary.personal_bests.shot_put_m
                    ? `${data.fitness_summary.personal_bests.shot_put_m}m`
                    : "—"}
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  Target: {data.fitness_summary.benchmarks.targets_human["shot_put"]}
                </div>
              </div>
            </div>
          </section>
        </div>
      </div>

      {/* Subject-Wise Progress & Weekly Trend */}
      <div className="grid lg:grid-cols-2 gap-6">
        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
          <h2 className="text-base font-bold">Subject-Wise Syllabus Progress</h2>
          <div className="space-y-3">
            {data.subject_progress.map((s) => (
              <div key={s.subject} className="space-y-1">
                <div className="flex justify-between text-xs font-medium">
                  <span>{s.subject}</span>
                  <span>
                    {s.completion_pct}% ({s.completed}/{s.total} • Mastery {s.avg_mastery}%)
                  </span>
                </div>
                <div className="h-2 rounded-full bg-[var(--bg-muted)] overflow-hidden">
                  <div
                    className="h-full bg-blue-600 rounded-full"
                    style={{ width: `${Math.min(100, s.completion_pct)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold">7-Day Study Minutes & Recent Mocks</h2>
            <button
              type="button"
              onClick={() => onNavigate("exams")}
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
            >
              Take Mock →
            </button>
          </div>
          <div className="grid grid-cols-7 gap-2 items-end h-28 pt-2">
            {data.weekly_trend.map((d) => {
              const maxVal = Math.max(180, ...data.weekly_trend.map((x) => Math.max(x.planned_min, x.completed_min)));
              const hPct = Math.max(6, Math.round((d.completed_min / maxVal) * 100));
              return (
                <div key={d.date} className="flex flex-col items-center gap-1 h-full justify-end">
                  <div className="text-[10px] text-[var(--text-muted)]">{d.completed_min}m</div>
                  <div className="w-full max-w-[26px] rounded-t-md bg-blue-600/80" style={{ height: `${hPct}%` }} />
                  <div className="text-[11px] font-medium">{d.label}</div>
                </div>
              );
            })}
          </div>
          <div className="border-t border-[var(--border-subtle)] pt-3 space-y-2">
            <div className="text-xs font-semibold uppercase text-[var(--text-muted)]">Recent Mock Tests</div>
            {data.recent_mocks.slice(0, 3).map((m) => (
              <div key={m.id} className="flex items-center justify-between text-xs">
                <span>
                  {m.test_title}{" "}
                  {m.is_sample && <span className="text-amber-500">(Sample)</span>}
                </span>
                <span className="font-semibold">
                  {m.raw_score}/{m.max_score} ({m.accuracy_pct}% acc)
                </span>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Native <dialog> Reminder Accountability Check-in */}
      <dialog ref={dialogRef} aria-labelledby="rem-dialog-title">
        <h1 id="rem-dialog-title" className="text-lg font-bold">
          Accountability Check-In
        </h1>
        {selectedReminder && (
          <form onSubmit={submitReminderModal} className="mt-3 space-y-4">
            <p className="text-sm text-[var(--text-muted)]">{selectedReminder.message}</p>

            <fieldset className="space-y-2">
              <legend className="text-sm font-semibold">Did you complete this scheduled task?</legend>
              <div className="flex gap-4 text-sm">
                <label className="inline-flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    name="rem_completed"
                    checked={remCompleted}
                    onChange={() => setRemCompleted(true)}
                  />
                  Yes, completed
                </label>
                <label className="inline-flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    name="rem_completed"
                    checked={!remCompleted}
                    onChange={() => setRemCompleted(false)}
                  />
                  No / Missed
                </label>
              </div>
            </fieldset>

            <div className="flex flex-col gap-1">
              <label htmlFor="rem_minutes" className="text-sm font-medium">
                Actual Minutes Studied
              </label>
              <input
                id="rem_minutes"
                name="rem_minutes"
                type="number"
                min={0}
                max={480}
                value={remActualMin}
                onChange={(e) => setRemActualMin(Number(e.target.value))}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-base"
              />
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="rem_diff" className="text-sm font-medium">
                Any difficulty or blocker? (optional)
              </label>
              <textarea
                id="rem_diff"
                name="rem_diff"
                rows={2}
                value={remDifficulty}
                onChange={(e) => setRemDifficulty(e.target.value)}
                placeholder="e.g., Needed extra help on Writ Jurisdiction"
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-base"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => dialogRef.current?.close()}
                className="rounded-lg border border-[var(--border-subtle)] px-4 py-2 text-sm font-medium cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded-lg bg-blue-700 hover:bg-blue-600 text-white px-4 py-2 text-sm font-semibold cursor-pointer"
              >
                Confirm & Update Accountability
              </button>
            </div>
          </form>
        )}
      </dialog>
    </div>
  );
}
