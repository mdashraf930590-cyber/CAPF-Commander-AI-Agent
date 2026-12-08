"use client";

import { Check, Layers, Plus, RotateCw } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface Flashcard {
  id: number;
  subject: string;
  front: string;
  back: string;
  hint: string;
  next_due: string;
  interval_days: number;
  lapse_count: number;
  is_sample: boolean;
}

interface Mistake {
  id: number;
  subject: string;
  topic: string;
  question_text: string;
  user_answer: string;
  correct_answer: string;
  concept_flaw: string;
  lesson_learned: string;
  resolved: boolean;
  is_sample: boolean;
}

interface DuePayload {
  due_topics: Array<{
    node_id: number;
    code: string;
    subject: string;
    chapter: string;
    mastery_score: number;
    revision_stage: number;
    lapse_count: number;
  }>;
  high_lapse_topics: Array<{ node_id: number; subject: string; chapter: string; lapse_count: number }>;
  due_flashcards: Flashcard[];
  mistakes: Mistake[];
}

export default function RevisionView({ onRefreshDashboard }: { onRefreshDashboard: () => void }) {
  const [due, setDue] = useState<DuePayload | null>(null);
  const [flippedId, setFlippedId] = useState<number | null>(null);
  const [newFront, setNewFront] = useState("");
  const [newBack, setNewBack] = useState("");
  const [newSubject, setNewSubject] = useState("Indian Polity and Economy");
  const [notice, setNotice] = useState("");

  async function loadDue() {
    const res = await apiFetch<DuePayload>("/api/revision/due");
    setDue(res);
  }

  useEffect(() => {
    apiFetch<DuePayload>("/api/revision/due")
      .then(setDue)
      .catch(() => {});
  }, []);

  async function rateFlashcard(cardId: number, quality: number) {
    const updated = await apiFetch<Flashcard>("/api/revision/flashcards/review", {
      method: "POST",
      body: JSON.stringify({ flashcard_id: cardId, quality }),
    });
    setNotice(`Next review scheduled in ${updated.interval_days} day(s) (${updated.next_due}).`);
    setFlippedId(null);
    await loadDue();
    onRefreshDashboard();
  }

  async function reviewTopic(nodeId: number, quality: number) {
    await apiFetch(`/api/revision/schedule-topic/${nodeId}?quality=${quality}`, { method: "POST" });
    setNotice("Spaced repetition schedule updated (Day 1/3/7/15/30 engine).");
    await loadDue();
    onRefreshDashboard();
  }

  async function addFlashcard(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/revision/flashcards", {
      method: "POST",
      body: JSON.stringify({ subject: newSubject, front: newFront, back: newBack }),
    });
    setNewFront("");
    setNewBack("");
    setNotice("Flashcard added to active recall deck.");
    await loadDue();
    onRefreshDashboard();
  }

  async function toggleMistakeResolved(m: Mistake) {
    await apiFetch(`/api/revision/mistakes/${m.id}/resolve?resolved=${!m.resolved}`, {
      method: "PATCH",
    });
    await loadDue();
    onRefreshDashboard();
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold flex items-center gap-2">
          <Layers className="w-5 h-5 text-purple-500" /> Smart Revision, Flashcards & Mistake Notebook
        </h2>
        <p className="text-xs text-[var(--text-muted)]">
          Adaptive Day 1 / 3 / 7 / 15 / 30 spaced repetition • Lapse tracking • Personal Mistake Notebook
        </p>
      </div>

      {notice && (
        <div role="status" aria-live="polite" className="rounded-xl border border-purple-500/40 bg-purple-500/10 px-4 py-2 text-xs">
          {notice}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Flashcard Deck */}
        <section className="space-y-4">
          <h3 className="font-bold text-base">Due Flashcards ({due?.due_flashcards.length ?? 0})</h3>
          {due?.due_flashcards.map((c) => {
            const flipped = flippedId === c.id;
            return (
              <div
                key={c.id}
                className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-3"
              >
                <div className="flex justify-between text-xs text-[var(--text-muted)]">
                  <span>{c.subject} {c.is_sample && "(Sample)"}</span>
                  <span>Interval: {c.interval_days}d • Lapses: {c.lapse_count}</span>
                </div>
                <div className="font-semibold text-sm">{c.front}</div>
                {c.hint && !flipped && (
                  <div className="text-xs text-[var(--text-muted)]">Hint: {c.hint}</div>
                )}
                {flipped ? (
                  <div className="rounded-xl bg-[var(--bg-canvas)] p-3 text-xs border border-[var(--border-subtle)] space-y-3">
                    <div><strong>Answer:</strong> {c.back}</div>
                    <div className="flex flex-wrap gap-2">
                      <button type="button" onClick={() => rateFlashcard(c.id, 1)} className="rounded-lg bg-rose-600 text-white px-2.5 py-1 text-xs cursor-pointer">
                        Forgot (Reset 1d)
                      </button>
                      <button type="button" onClick={() => rateFlashcard(c.id, 3)} className="rounded-lg bg-amber-600 text-white px-2.5 py-1 text-xs cursor-pointer">
                        Hard
                      </button>
                      <button type="button" onClick={() => rateFlashcard(c.id, 5)} className="rounded-lg bg-emerald-600 text-white px-2.5 py-1 text-xs cursor-pointer">
                        Mastered
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setFlippedId(c.id)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-purple-700 hover:bg-purple-600 text-white text-xs font-semibold px-3 py-1.5 cursor-pointer"
                  >
                    <RotateCw className="w-3.5 h-3.5" /> Reveal Answer
                  </button>
                )}
              </div>
            );
          })}

          <form
            onSubmit={addFlashcard}
            className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-2.5"
          >
            <h4 className="font-bold text-sm flex items-center gap-1.5">
              <Plus className="w-4 h-4" /> Create Active-Recall Flashcard
            </h4>
            <input
              type="text"
              aria-label="Flashcard subject"
              value={newSubject}
              onChange={(e) => setNewSubject(e.target.value)}
              className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-1.5 text-xs"
            />
            <input
              type="text"
              required
              aria-label="Front question"
              placeholder="Front: Question / Article / Concept..."
              value={newFront}
              onChange={(e) => setNewFront(e.target.value)}
              className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-xs"
            />
            <textarea
              rows={2}
              required
              aria-label="Back answer"
              placeholder="Back: Crisp answer & trap notes..."
              value={newBack}
              onChange={(e) => setNewBack(e.target.value)}
              className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="rounded-lg bg-blue-700 text-white text-xs font-semibold px-3.5 py-2 cursor-pointer"
            >
              Add Flashcard
            </button>
          </form>
        </section>

        {/* Due Syllabus Topics & Mistake Notebook */}
        <section className="space-y-4">
          <h3 className="font-bold text-base">Topics Due for Spaced Revision ({due?.due_topics.length ?? 0})</h3>
          {due?.due_topics.map((t) => (
            <div
              key={t.node_id}
              className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 flex flex-wrap items-center justify-between gap-3"
            >
              <div>
                <div className="text-xs text-[var(--text-muted)]">{t.code} • {t.subject}</div>
                <div className="font-bold text-sm">{t.chapter}</div>
                <div className="text-xs text-[var(--text-muted)]">
                  Mastery {t.mastery_score}% • Stage {t.revision_stage} • Lapses {t.lapse_count}
                </div>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => reviewTopic(t.node_id, 2)}
                  className="rounded-lg border border-[var(--border-subtle)] text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                >
                  Forgot (Day 1)
                </button>
                <button
                  type="button"
                  onClick={() => reviewTopic(t.node_id, 5)}
                  className="rounded-lg bg-emerald-600 text-white text-xs font-semibold px-2.5 py-1.5 cursor-pointer"
                >
                  Recalled!
                </button>
              </div>
            </div>
          ))}

          <h3 className="font-bold text-base pt-2">Personal Mistake Notebook ({due?.mistakes.length ?? 0})</h3>
          <div className="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
            {due?.mistakes.map((m) => (
              <div
                key={m.id}
                className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3.5 space-y-1.5 text-xs"
              >
                <div className="flex justify-between items-center">
                  <span className="font-semibold text-rose-500">
                    {m.subject} {m.is_sample && "(Sample)"}
                  </span>
                  <button
                    type="button"
                    onClick={() => toggleMistakeResolved(m)}
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 font-semibold cursor-pointer ${
                      m.resolved ? "bg-emerald-500/15 text-emerald-500" : "bg-[var(--bg-muted)]"
                    }`}
                  >
                    <Check className="w-3 h-3" /> {m.resolved ? "Resolved" : "Mark Resolved"}
                  </button>
                </div>
                <div className="font-medium">{m.question_text}</div>
                <div className="text-[var(--text-muted)]">Your choice: {m.user_answer}</div>
                <div className="text-emerald-600 dark:text-emerald-300">Correct: {m.correct_answer}</div>
                <div><strong>Lesson:</strong> {m.lesson_learned}</div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
