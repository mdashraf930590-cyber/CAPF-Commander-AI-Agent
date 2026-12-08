"use client";

import { BookCheck, GraduationCap, PenTool, Timer } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface Paper1Q {
  id: number;
  subject: string;
  topic: string;
  question_type: string;
  question_text: string;
  options: string[];
  source_label: string;
}

interface Paper2Prompt {
  task_type: string;
  title: string;
  prompt: string;
  source_passage?: string;
  target_word_limit: number;
}

export default function TutorAndExamsView({ onRefreshDashboard }: { onRefreshDashboard: () => void }) {
  const [subTab, setSubTab] = useState<"tutor" | "paper1" | "paper2">("tutor");

  // Tutor state
  const [tutorQ, setTutorQ] = useState("");
  const [tutorLang, setTutorLang] = useState<"english" | "hinglish">("english");
  const [tutorAns, setTutorAns] = useState<{
    answer: string;
    citations: Array<{ title: string; source_type: string }>;
    provider: string;
  } | null>(null);
  const [tutorBusy, setTutorBusy] = useState(false);

  // Paper 1 simulator state
  const [questions, setQuestions] = useState<Paper1Q[]>([]);
  const [p1Subject, setP1Subject] = useState("ALL");
  const [p1Answers, setP1Answers] = useState<Record<number, number>>({});
  const [p1TimerSec, setP1TimerSec] = useState(0);
  const [p1Running, setP1Running] = useState(false);
  const [p1Result, setP1Result] = useState<{
    attempt: {
      raw_score: number;
      max_score: number;
      correct: number;
      wrong: number;
      unattempted: number;
      negative_marks_lost: number;
      accuracy_pct: number;
      weak_topics: string[];
    };
    auto_mistakes_logged: number;
    detailed_review: Array<{
      question_id: number;
      question_text: string;
      status: string;
      options: string[];
      correct_index: number;
      explanation: string;
    }>;
  } | null>(null);

  // Paper 2 state
  const [p2Prompts, setP2Prompts] = useState<Paper2Prompt[]>([]);
  const [p2Type, setP2Type] = useState("essay");
  const [p2Prompt, setP2Prompt] = useState("Role of Drone Technology and AI in Modernizing India's Border Management (300 words)");
  const [p2Source, setP2Source] = useState("");
  const [p2TargetWords, setP2TargetWords] = useState(300);
  const [p2Text, setP2Text] = useState("");
  const [p2Eval, setP2Eval] = useState<{
    word_count: number;
    overall_score: number;
    max_score: number;
    rubric_scores: Record<string, number>;
    feedback: string;
  } | null>(null);

  useEffect(() => {
    apiFetch<Paper2Prompt[]>("/api/exams/paper2/prompts").then(setP2Prompts).catch(() => {});
    loadPaper1("ALL").catch(() => {});
  }, []);

  useEffect(() => {
    if (!p1Running) return;
    const id = setInterval(() => setP1TimerSec((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [p1Running]);

  async function loadPaper1(subj: string) {
    setP1Subject(subj);
    setP1Result(null);
    setP1Answers({});
    setP1TimerSec(0);
    setP1Running(true);
    const qs = await apiFetch<Paper1Q[]>(
      `/api/exams/paper1/questions?limit=15&subject=${encodeURIComponent(subj)}`
    );
    setQuestions(qs);
  }

  async function handleTutorAsk(e: React.FormEvent) {
    e.preventDefault();
    if (!tutorQ.trim()) return;
    setTutorBusy(true);
    try {
      const res = await apiFetch<typeof tutorAns>("/api/tutor/ask", {
        method: "POST",
        body: JSON.stringify({ question: tutorQ, language: tutorLang }),
      });
      setTutorAns(res);
    } finally {
      setTutorBusy(false);
    }
  }

  async function submitPaper1(e: React.FormEvent) {
    e.preventDefault();
    setP1Running(false);
    const answers = questions.map((q) => ({
      question_id: q.id,
      selected_index: p1Answers[q.id] ?? null,
    }));
    const res = await apiFetch<typeof p1Result>("/api/exams/paper1/submit", {
      method: "POST",
      body: JSON.stringify({
        test_title: p1Subject === "ALL" ? "CAPF Paper I Mixed Mock" : `CAPF ${p1Subject} Sectional`,
        test_type: p1Subject === "ALL" ? "mini_mock" : "sectional",
        duration_seconds: p1TimerSec,
        answers,
      }),
    });
    setP1Result(res);
    onRefreshDashboard();
  }

  async function submitPaper2(e: React.FormEvent) {
    e.preventDefault();
    const res = await apiFetch<typeof p2Eval>("/api/exams/paper2/evaluate", {
      method: "POST",
      body: JSON.stringify({
        task_type: p2Type,
        prompt: p2Prompt,
        source_passage: p2Source,
        submission_text: p2Text,
        target_word_limit: p2TargetWords,
      }),
    });
    setP2Eval(res);
    onRefreshDashboard();
  }

  const liveWordCount = p2Text.trim() ? p2Text.trim().split(/\s+/).length : 0;

  return (
    <div className="space-y-5">
      <div role="tablist" aria-label="AI Tutor and Exam Labs" className="flex gap-4 border-b border-[var(--border-subtle)] overflow-x-auto">
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "tutor"}
          onClick={() => setSubTab("tutor")}
          className="pb-2.5 text-sm font-semibold flex items-center gap-1.5 cursor-pointer shrink-0"
        >
          <GraduationCap className="w-4 h-4" /> AI Faculty Tutor
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "paper1"}
          onClick={() => setSubTab("paper1")}
          className="pb-2.5 text-sm font-semibold flex items-center gap-1.5 cursor-pointer shrink-0"
        >
          <BookCheck className="w-4 h-4" /> Paper I Mock Simulator (+2 / -0.67)
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subTab === "paper2"}
          onClick={() => setSubTab("paper2")}
          className="pb-2.5 text-sm font-semibold flex items-center gap-1.5 cursor-pointer shrink-0"
        >
          <PenTool className="w-4 h-4" /> Paper II Essay, Precis & Argument Studio
        </button>
      </div>

      {subTab === "tutor" && (
        <div className="space-y-4">
          <form
            onSubmit={handleTutorAsk}
            className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-bold text-base">Ask Your UPSC CAPF Faculty Mentor</h3>
              <div className="flex items-center gap-2 text-xs">
                <label htmlFor="t_lang">Language:</label>
                <select
                  id="t_lang"
                  value={tutorLang}
                  onChange={(e) => setTutorLang(e.target.value as "english" | "hinglish")}
                  className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-1"
                >
                  <option value="english">Simple English</option>
                  <option value="hinglish">Hinglish (Concept Clarity)</option>
                </select>
              </div>
            </div>
            <textarea
              aria-label="Enter your UPSC CAPF concept doubt"
              rows={3}
              required
              value={tutorQ}
              onChange={(e) => setTutorQ(e.target.value)}
              placeholder="e.g., Compare Money Bill vs Financial Bill (Art 110 vs 117), or explain Total Internal Reflection & CAPF applications..."
              className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 text-sm"
            />
            <div className="flex flex-wrap justify-between items-center gap-2">
              <span className="text-[11px] text-[var(--text-muted)]">
                RAG-grounded in syllabus, Current Affairs & Mistake Notebook • Verified PYQ honesty policy enforced
              </span>
              <button
                type="submit"
                disabled={tutorBusy}
                className="rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-xs font-semibold px-4 py-2 cursor-pointer"
              >
                {tutorBusy ? "Thinking..." : "Explain Concept"}
              </button>
            </div>
          </form>

          {tutorAns && (
            <div className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
              <div className="text-xs text-[var(--text-muted)]">Engine: {tutorAns.provider}</div>
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed">{tutorAns.answer}</pre>
              {tutorAns.citations.length > 0 && (
                <div className="border-t border-[var(--border-subtle)] pt-3 text-xs">
                  <strong>Grounded Citations:</strong>{" "}
                  {tutorAns.citations.map((c) => `${c.title} [${c.source_type}]`).join(" • ")}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {subTab === "paper1" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
            <div className="flex flex-wrap items-center gap-2">
              <label htmlFor="p1_subj" className="text-xs font-semibold">Subject Filter:</label>
              <select
                id="p1_subj"
                value={p1Subject}
                onChange={(e) => loadPaper1(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-1.5 text-xs"
              >
                <option value="ALL">Full Mix (All 6 CAPF Subjects)</option>
                <option value="General Mental Ability">General Mental Ability</option>
                <option value="General Science">General Science</option>
                <option value="Indian Polity and Economy">Indian Polity and Economy</option>
                <option value="History of India">History of India</option>
                <option value="Indian and World Geography">Indian and World Geography</option>
                <option value="Current Events">Current Events</option>
              </select>
            </div>
            <div className="flex items-center gap-2 font-mono text-sm font-bold">
              <Timer className="w-4 h-4 text-blue-500" />
              {Math.floor(p1TimerSec / 60)}m {(p1TimerSec % 60).toString().padStart(2, "0")}s
            </div>
          </div>

          {p1Result && (
            <div className="rounded-2xl border border-emerald-500/40 bg-emerald-500/10 p-5 space-y-2">
              <h3 className="font-bold text-base">
                Score: {p1Result.attempt.raw_score} / {p1Result.attempt.max_score} ({p1Result.attempt.accuracy_pct}% Accuracy)
              </h3>
              <p className="text-xs">
                Correct: {p1Result.attempt.correct} (+{p1Result.attempt.correct * 2}) • Wrong: {p1Result.attempt.wrong} (-
                {p1Result.attempt.negative_marks_lost} negative penalty) • Unattempted: {p1Result.attempt.unattempted} •{" "}
                <strong>{p1Result.auto_mistakes_logged} wrong answers added to Mistake Notebook</strong>
              </p>
              {p1Result.attempt.weak_topics.length > 0 && (
                <p className="text-xs text-rose-500 font-semibold">
                  Weak Subjects Flagged: {p1Result.attempt.weak_topics.join(", ")}
                </p>
              )}
            </div>
          )}

          <form onSubmit={submitPaper1} className="space-y-3">
            {questions.map((q, idx) => {
              const rev = p1Result?.detailed_review.find((r) => r.question_id === q.id);
              return (
                <fieldset
                  key={q.id}
                  className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-2"
                >
                  <legend className="text-xs font-semibold text-[var(--text-muted)] px-1">
                    Q{idx + 1} • {q.subject} ({q.source_label})
                  </legend>
                  <p className="text-sm font-medium whitespace-pre-wrap">{q.question_text}</p>
                  <div className="grid sm:grid-cols-2 gap-2 pt-1">
                    {q.options.map((opt, optIdx) => (
                      <label
                        key={optIdx}
                        className="flex items-start gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-2.5 text-xs cursor-pointer"
                      >
                        <input
                          type="radio"
                          name={`p1-${q.id}`}
                          checked={p1Answers[q.id] === optIdx}
                          onChange={() => setP1Answers((prev) => ({ ...prev, [q.id]: optIdx }))}
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                  {rev && (
                    <div
                      className={`text-xs rounded-lg p-2.5 mt-2 ${
                        rev.status === "correct"
                          ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300"
                          : "bg-amber-500/15 text-amber-700 dark:text-amber-300"
                      }`}
                    >
                      <strong>Answer: {rev.options[rev.correct_index]}</strong> — {rev.explanation}
                    </div>
                  )}
                </fieldset>
              );
            })}
            <button
              type="submit"
              className="rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-sm font-semibold px-6 py-2.5 cursor-pointer"
            >
              Submit Paper I Test (+2 / -0.67)
            </button>
          </form>
        </div>
      )}

      {subTab === "paper2" && (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="space-y-3">
            <h3 className="font-bold text-sm">Curated Paper II Practice Prompts</h3>
            {p2Prompts.map((p, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => {
                  setP2Type(p.task_type);
                  setP2Prompt(p.prompt);
                  setP2Source(p.source_passage || "");
                  setP2TargetWords(p.target_word_limit);
                  setP2Eval(null);
                }}
                className="w-full text-left rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:bg-[var(--bg-muted)] p-3.5 space-y-1 cursor-pointer"
              >
                <div className="text-[11px] uppercase font-semibold text-blue-500">{p.task_type.replace("_", " ")}</div>
                <div className="font-semibold text-xs">{p.title}</div>
                <div className="text-xs text-[var(--text-muted)] line-clamp-2">{p.prompt}</div>
              </button>
            ))}
          </div>

          <form
            onSubmit={submitPaper2}
            className="lg:col-span-2 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3"
          >
            <div className="flex justify-between items-center text-xs">
              <span className="uppercase font-bold text-blue-500">{p2Type.replace("_", " ")}</span>
              <span className="font-mono font-semibold">
                Words: {liveWordCount} / ~{p2TargetWords}
              </span>
            </div>
            <p className="text-sm font-semibold">{p2Prompt}</p>
            {p2Source && (
              <div className="rounded-xl bg-[var(--bg-canvas)] p-3 text-xs text-[var(--text-muted)] border border-[var(--border-subtle)]">
                <strong>Source Passage:</strong> {p2Source}
              </div>
            )}
            <textarea
              aria-label="Write your CAPF Paper II response"
              rows={9}
              required
              minLength={20}
              value={p2Text}
              onChange={(e) => setP2Text(e.target.value)}
              placeholder="Draft your structured essay, precis, counter-argument, or official report here..."
              className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 text-sm"
            />
            <button
              type="submit"
              className="rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-sm font-semibold px-5 py-2.5 cursor-pointer"
            >
              Evaluate Against CAPF Paper II Rubric
            </button>

            {p2Eval && (
              <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 space-y-2 mt-3">
                <div className="font-bold text-base">
                  Evaluated Score: {p2Eval.overall_score} / {p2Eval.max_score} (Words: {p2Eval.word_count})
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs">
                  {Object.entries(p2Eval.rubric_scores).map(([k, v]) => (
                    <div key={k} className="rounded bg-[var(--bg-surface)] p-2">
                      <div className="text-[10px] capitalize text-[var(--text-muted)]">{k.replace(/_/g, " ")}</div>
                      <div className="font-bold">{v}/10</div>
                    </div>
                  ))}
                </div>
                <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed pt-2">{p2Eval.feedback}</pre>
              </div>
            )}
          </form>
        </div>
      )}
    </div>
  );
}
