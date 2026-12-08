"use client";

import { Newspaper, RefreshCw, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface CAItem {
  id: number;
  published_date: string;
  title: string;
  source: string;
  source_url: string;
  category: string;
  summary: string;
  why_capf: string;
  static_link: string;
  paper2_angle: string;
  is_live_fetched: boolean;
  is_sample: boolean;
}

interface DailyMCQ {
  uid: string;
  title: string;
  category: string;
  question: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

export default function CurrentAffairsView() {
  const [items, setItems] = useState<CAItem[]>([]);
  const [mcqs, setMcqs] = useState<DailyMCQ[]>([]);
  const [query, setQuery] = useState("");
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<{
    total: number;
    correct: number;
    accuracy_pct: number;
    results: Array<{ uid: string; is_correct: boolean; correct_index: number; explanation: string }>;
  } | null>(null);
  const [refreshMsg, setRefreshMsg] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadAll(search = "") {
    const [ca, qz] = await Promise.all([
      apiFetch<CAItem[]>(`/api/current-affairs${search ? `?q=${encodeURIComponent(search)}` : ""}`),
      apiFetch<DailyMCQ[]>("/api/current-affairs/daily-mcqs?limit=12"),
    ]);
    setItems(ca);
    setMcqs(qz);
  }

  useEffect(() => {
    Promise.all([
      apiFetch<CAItem[]>("/api/current-affairs"),
      apiFetch<DailyMCQ[]>("/api/current-affairs/daily-mcqs?limit=12"),
    ])
      .then(([ca, qz]) => {
        setItems(ca);
        setMcqs(qz);
      })
      .catch(() => {});
  }, []);

  async function handleRefreshFeeds() {
    setLoading(true);
    try {
      const res = await apiFetch<{ message: string }>("/api/current-affairs/refresh", {
        method: "POST",
      });
      setRefreshMsg(res.message);
      await loadAll(query);
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmitQuiz(e: React.FormEvent) {
    e.preventDefault();
    const answers = mcqs.map((m) => ({
      uid: m.uid,
      selected_index: selectedAnswers[m.uid] ?? null,
    }));
    const res = await apiFetch<typeof quizResult>("/api/current-affairs/daily-mcqs/submit", {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
    setQuizResult(res);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold flex items-center gap-2">
            <Newspaper className="w-5 h-5 text-blue-500" /> Current Affairs & Daily CAPF MCQ Challenge
          </h2>
          <p className="text-xs text-[var(--text-muted)]">
            PIB, The Hindu & Indian Express feeds • Static syllabus links • Auto-captures missed MCQs into Mistake Notebook
          </p>
        </div>
        <button
          type="button"
          onClick={handleRefreshFeeds}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-xs font-semibold px-3.5 py-2 cursor-pointer disabled:opacity-60"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} /> Fetch Latest Feeds
        </button>
      </div>

      {refreshMsg && (
        <div role="status" aria-live="polite" className="rounded-xl border border-blue-500/40 bg-blue-500/10 px-4 py-2 text-xs">
          {refreshMsg}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Searchable Repository */}
        <section className="space-y-3">
          <search className="flex gap-2">
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-2.5 text-[var(--text-muted)]" />
              <input
                type="search"
                aria-label="Search current affairs repository"
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  loadAll(e.target.value).catch(() => {});
                }}
                placeholder="Search CIBMS, RBI, NDMA, Space, Wetlands..."
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] pl-9 pr-3 py-2 text-sm"
              />
            </div>
          </search>

          <div className="space-y-3 max-h-[650px] overflow-y-auto pr-1">
            {items.map((item) => (
              <article
                key={item.id}
                className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold px-2 py-0.5 rounded bg-blue-500/15 text-blue-600 dark:text-blue-300">
                    {item.category}
                  </span>
                  <span className="text-[var(--text-muted)]">
                    {item.published_date} • {item.source} {item.is_sample && "(Sample)"}
                  </span>
                </div>
                <h3 className="font-bold text-sm">{item.title}</h3>
                <p className="text-xs text-[var(--text-muted)] leading-relaxed">{item.summary}</p>
                <div className="rounded-lg bg-[var(--bg-canvas)] p-2.5 text-xs space-y-1 border border-[var(--border-subtle)]">
                  <div><strong>Why it matters for CAPF:</strong> {item.why_capf}</div>
                  <div><strong>Static Syllabus Link:</strong> {item.static_link}</div>
                  {item.paper2_angle && <div><strong>Paper II Angle:</strong> {item.paper2_angle}</div>}
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* Daily MCQ Challenge */}
        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base">Daily Current Affairs MCQ Challenge ({mcqs.length} Qs)</h3>
            {quizResult && (
              <span className="text-xs font-bold px-2.5 py-1 rounded bg-emerald-500/15 text-emerald-500">
                Score: {quizResult.correct}/{quizResult.total} ({quizResult.accuracy_pct}%)
              </span>
            )}
          </div>

          <form onSubmit={handleSubmitQuiz} className="space-y-4 max-h-[580px] overflow-y-auto pr-1">
            {mcqs.map((q, idx) => {
              const feedback = quizResult?.results.find((r) => r.uid === q.uid);
              return (
                <fieldset
                  key={q.uid}
                  className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3.5 space-y-2"
                >
                  <legend className="text-xs font-semibold px-1 text-[var(--text-muted)]">
                    Q{idx + 1} • {q.category}
                  </legend>
                  <p className="text-sm font-medium">{q.question}</p>
                  <div className="space-y-1.5">
                    {q.options.map((opt, optIdx) => (
                      <label
                        key={optIdx}
                        className="flex items-start gap-2 text-xs cursor-pointer rounded p-1.5 hover:bg-[var(--bg-muted)]"
                      >
                        <input
                          type="radio"
                          name={`ca-${q.uid}`}
                          checked={selectedAnswers[q.uid] === optIdx}
                          onChange={() =>
                            setSelectedAnswers((prev) => ({ ...prev, [q.uid]: optIdx }))
                          }
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                  {feedback && (
                    <div
                      className={`text-xs rounded-lg p-2 mt-2 ${
                        feedback.is_correct
                          ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300"
                          : "bg-rose-500/15 text-rose-500"
                      }`}
                    >
                      <strong>{feedback.is_correct ? "Correct!" : `Correct: ${q.options[feedback.correct_index]}`}</strong>{" "}
                      — {feedback.explanation}
                    </div>
                  )}
                </fieldset>
              );
            })}
            <button
              type="submit"
              className="w-full rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-sm font-semibold py-2.5 cursor-pointer"
            >
              Submit Daily MCQ Challenge
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
