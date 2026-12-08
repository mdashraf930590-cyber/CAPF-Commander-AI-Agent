"use client";

import { Activity, CheckCircle2, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch, formatSecToMinSec } from "@/lib/api";

interface FitnessPlanItem {
  id: number;
  plan_date: string;
  phase: string;
  workout_type: string;
  focus_event: string;
  warmup: string;
  main_workout: string;
  cooldown: string;
  target_duration_min: number;
  target_distance_km: number;
  intensity_level: string;
  safety_note: string;
  completed: boolean;
}

interface FitnessSummary {
  benchmarks: {
    category: string;
    targets_human: Record<string, string>;
  };
  personal_bests: {
    run_100m_sec: number | null;
    run_800m_sec: number | null;
    long_jump_m: number | null;
    shot_put_m: number | null;
  };
  gaps: Record<string, number | null>;
  total_distance_km: number;
  total_workout_minutes: number;
  events_clearing_target: number;
  logs: Array<{
    id: number;
    log_date: string;
    workout_type: string;
    duration_min: number;
    distance_km: number;
    pace_min_km: number | null;
    run_100m_sec: number | null;
    run_800m_sec: number | null;
    long_jump_m: number | null;
    shot_put_m: number | null;
    rpe: number;
    is_sample: boolean;
  }>;
}

export default function FitnessPETView({ onRefreshDashboard }: { onRefreshDashboard: () => void }) {
  const [plan, setPlan] = useState<FitnessPlanItem[]>([]);
  const [summary, setSummary] = useState<FitnessSummary | null>(null);
  const [workoutType, setWorkoutType] = useState("Endurance Base Run");
  const [durationMin, setDurationMin] = useState(35);
  const [distanceKm, setDistanceKm] = useState(2.2);
  const [run100m, setRun100m] = useState("");
  const [run800m, setRun800m] = useState("");
  const [longJump, setLongJump] = useState("");
  const [shotPut, setShotPut] = useState("");
  const [rpe, setRpe] = useState(6);
  const [statusMsg, setStatusMsg] = useState("");

  async function loadAll() {
    const [p, s] = await Promise.all([
      apiFetch<FitnessPlanItem[]>("/api/fitness/plan"),
      apiFetch<FitnessSummary>("/api/fitness/summary"),
    ]);
    setPlan(p);
    setSummary(s);
  }

  useEffect(() => {
    Promise.all([
      apiFetch<FitnessPlanItem[]>("/api/fitness/plan"),
      apiFetch<FitnessSummary>("/api/fitness/summary"),
    ])
      .then(([p, s]) => {
        setPlan(p);
        setSummary(s);
      })
      .catch(() => {});
  }, []);

  async function handleLogSubmit(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/fitness/logs", {
      method: "POST",
      body: JSON.stringify({
        workout_type: workoutType,
        duration_min: durationMin,
        distance_km: distanceKm,
        run_100m_sec: run100m ? Number(run100m) : null,
        run_800m_sec: run800m ? Number(run800m) : null,
        long_jump_m: longJump ? Number(longJump) : null,
        shot_put_m: shotPut ? Number(shotPut) : null,
        rpe,
      }),
    });
    setStatusMsg("Workout & PET metrics logged!");
    setRun100m("");
    setRun800m("");
    setLongJump("");
    setShotPut("");
    await loadAll();
    onRefreshDashboard();
  }

  async function regeneratePlan() {
    await apiFetch("/api/fitness/plan/generate", { method: "POST" });
    setStatusMsg("Regenerated 7-day progressive PET plan adapted to your latest fatigue & baseline.");
    await loadAll();
  }

  async function toggleDayDone(item: FitnessPlanItem) {
    await apiFetch(`/api/fitness/plan/${item.id}/complete?completed=${!item.completed}`, {
      method: "PATCH",
    });
    await loadAll();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold flex items-center gap-2">
            <Activity className="w-5 h-5 text-emerald-500" /> CAPF PET & Physical Conditioning Trainer
          </h2>
          <p className="text-xs text-[var(--text-muted)]">
            Official {summary?.benchmarks.category.toUpperCase() || "MALE"} PET standards • Warm-up, progressive
            intervals, cooldown & RPE fatigue guardrails
          </p>
        </div>
        <button
          type="button"
          onClick={regeneratePlan}
          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold px-3.5 py-2 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Adapt Weekly PET Plan
        </button>
      </div>

      {statusMsg && (
        <div role="status" aria-live="polite" className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs">
          {statusMsg}
        </div>
      )}

      {summary && (
        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <div className="text-xs text-[var(--text-muted)]">100m Sprint (Target {summary.benchmarks.targets_human["100m"]})</div>
            <div className="text-2xl font-bold mt-1">
              {summary.personal_bests.run_100m_sec ? `${summary.personal_bests.run_100m_sec}s` : "—"}
            </div>
            {summary.gaps.run_100m_gap_sec != null && (
              <div className="text-xs text-[var(--text-muted)] mt-1">
                Gap: {summary.gaps.run_100m_gap_sec > 0 ? `+${summary.gaps.run_100m_gap_sec}s to shave` : "Clearing!"}
              </div>
            )}
          </div>
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <div className="text-xs text-[var(--text-muted)]">800m Run (Target {summary.benchmarks.targets_human["800m"]})</div>
            <div className="text-2xl font-bold mt-1">
              {formatSecToMinSec(summary.personal_bests.run_800m_sec)}
            </div>
            {summary.gaps.run_800m_gap_sec != null && (
              <div className="text-xs text-[var(--text-muted)] mt-1">
                Gap: {summary.gaps.run_800m_gap_sec > 0 ? `+${summary.gaps.run_800m_gap_sec}s to shave` : "Clearing!"}
              </div>
            )}
          </div>
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <div className="text-xs text-[var(--text-muted)]">Long Jump (Target {summary.benchmarks.targets_human["long_jump"]})</div>
            <div className="text-2xl font-bold mt-1">
              {summary.personal_bests.long_jump_m ? `${summary.personal_bests.long_jump_m}m` : "—"}
            </div>
          </div>
          <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <div className="text-xs text-[var(--text-muted)]">Shot Put ({summary.benchmarks.targets_human["shot_put"]})</div>
            <div className="text-2xl font-bold mt-1">
              {summary.personal_bests.shot_put_m ? `${summary.personal_bests.shot_put_m}m` : "—"}
            </div>
            <div className="text-xs text-[var(--text-muted)] mt-1">
              Total logged: {summary.total_distance_km} km
            </div>
          </div>
        </section>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Log Workout Form */}
        <form
          onSubmit={handleLogSubmit}
          className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3"
        >
          <h3 className="font-bold text-base">Log Workout / PET Trial</h3>
          <div className="flex flex-col gap-1">
            <label htmlFor="w_type" className="text-xs font-medium">Workout Type</label>
            <input
              id="w_type"
              type="text"
              required
              value={workoutType}
              onChange={(e) => setWorkoutType(e.target.value)}
              className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label htmlFor="w_dur" className="text-xs font-medium">Duration (min)</label>
              <input
                id="w_dur"
                type="number"
                min={5}
                max={180}
                value={durationMin}
                onChange={(e) => setDurationMin(Number(e.target.value))}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="w_dist" className="text-xs font-medium">Distance (km)</label>
              <input
                id="w_dist"
                type="number"
                step="0.1"
                min={0}
                value={distanceKm}
                onChange={(e) => setDistanceKm(Number(e.target.value))}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label htmlFor="w_100" className="text-xs font-medium">100m (sec, opt)</label>
              <input
                id="w_100"
                type="number"
                step="0.1"
                placeholder="e.g. 17.5"
                value={run100m}
                onChange={(e) => setRun100m(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="w_800" className="text-xs font-medium">800m (sec, opt)</label>
              <input
                id="w_800"
                type="number"
                step="1"
                placeholder="e.g. 255"
                value={run800m}
                onChange={(e) => setRun800m(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <label htmlFor="w_lj" className="text-xs font-medium">Long Jump (m)</label>
              <input
                id="w_lj"
                type="number"
                step="0.1"
                placeholder="e.g. 3.1"
                value={longJump}
                onChange={(e) => setLongJump(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="w_sp" className="text-xs font-medium">Shot Put (m)</label>
              <input
                id="w_sp"
                type="number"
                step="0.1"
                placeholder="e.g. 4.0"
                value={shotPut}
                onChange={(e) => setShotPut(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex flex-col gap-1">
            <label htmlFor="w_rpe" className="text-xs font-medium">
              Fatigue / Effort RPE (1 easy – 10 max): {rpe}
            </label>
            <input
              id="w_rpe"
              type="range"
              min={1}
              max={10}
              value={rpe}
              onChange={(e) => setRpe(Number(e.target.value))}
            />
          </div>
          <button
            type="submit"
            className="w-full rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-sm font-semibold py-2.5 cursor-pointer"
          >
            Save Workout Log
          </button>
        </form>

        {/* Weekly Progressive Plan */}
        <div className="lg:col-span-2 space-y-3">
          {plan.map((item) => (
            <article
              key={item.id}
              className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-xs font-mono text-[var(--text-muted)]">{item.plan_date}</span>
                  <span className="ml-2 text-xs font-semibold px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-600 dark:text-emerald-300">
                    {item.focus_event}
                  </span>
                  <h4 className="font-bold text-sm mt-1">{item.workout_type}</h4>
                </div>
                <button
                  type="button"
                  onClick={() => toggleDayDone(item)}
                  className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold cursor-pointer ${
                    item.completed
                      ? "bg-emerald-600 text-white"
                      : "border border-[var(--border-subtle)] bg-[var(--bg-canvas)]"
                  }`}
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  {item.completed ? "Completed" : "Mark Done"}
                </button>
              </div>
              <div className="grid md:grid-cols-3 gap-2 text-xs">
                <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                  <strong>Warm-Up:</strong> {item.warmup}
                </div>
                <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                  <strong>Main:</strong> {item.main_workout}
                </div>
                <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 border border-[var(--border-subtle)]">
                  <strong>Cooldown:</strong> {item.cooldown}
                </div>
              </div>
              <p className="text-[11px] text-[var(--text-muted)]">Safety: {item.safety_note}</p>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
