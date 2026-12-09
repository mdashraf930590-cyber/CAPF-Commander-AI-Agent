"use client";

import { CheckCircle2, Send, Sparkles, X, XCircle } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";

interface ChatItem {
  id: string;
  role: "user" | "assistant";
  agent_name?: string;
  content: string;
  citations?: Array<{ title: string; source_type: string }>;
  requires_approval?: boolean;
  agent_run_id?: number;
  approval_done?: string;
}

interface CommanderChatDrawerProps {
  open: boolean;
  initialPrompt?: string;
  onClose: () => void;
  onRefreshDashboard: () => void;
}

export default function CommanderChatDrawer({
  open,
  initialPrompt,
  onClose,
  onRefreshDashboard,
}: CommanderChatDrawerProps) {
  const [messages, setMessages] = useState<ChatItem[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const endRef = useRef<HTMLDivElement>(null);
  const lastPromptRef = useRef<string | undefined>(undefined);

  useEffect(() => {
    if (!open) {
      lastPromptRef.current = undefined;
      return;
    }
    apiFetch<
      Array<{
        id: number;
        role: "user" | "assistant";
        agent_name: string;
        content: string;
        citations: Array<{ title: string; source_type: string }>;
      }>
    >("/api/agents/chat/history")
      .then((hist) => {
        setErrorMsg("");
        setMessages(
          hist.map((h) => ({
            id: String(h.id),
            role: h.role,
            agent_name: h.agent_name,
            content: h.content,
            citations: h.citations,
          }))
        );
      })
      .catch((err) => {
        setErrorMsg(
          err instanceof Error ? `Unable to load chat history: ${err.message}` : "Unable to load chat history."
        );
      });
  }, [open]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  async function sendMessage(textToSend: string) {
    const trimmed = textToSend.trim();
    if (!trimmed || sending) return;
    setErrorMsg("");
    const tempId = `u-${Date.now()}`;
    setMessages((prev) => [...prev, { id: tempId, role: "user", content: trimmed }]);
    setInput("");
    setSending(true);
    try {
      const res = await apiFetch<{
        agent_name: string;
        reply: string;
        citations: Array<{ title: string; source_type: string }>;
        requires_approval: boolean;
        agent_run_id: number;
      }>("/api/agents/chat", {
        method: "POST",
        body: JSON.stringify({ message: trimmed }),
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          agent_name: res.agent_name,
          content: res.reply,
          citations: res.citations,
          requires_approval: res.requires_approval,
          agent_run_id: res.agent_run_id,
        },
      ]);
      onRefreshDashboard();
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Failed to reach CAPF COMMANDER chat agent. Please check your connection or AI Settings."
      );
    } finally {
      setSending(false);
    }
  }

  useEffect(() => {
    if (open && initialPrompt && lastPromptRef.current !== initialPrompt) {
      lastPromptRef.current = initialPrompt;
      void sendMessage(initialPrompt);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialPrompt]);

  async function approveAction(msgId: string, runId: number, approve: boolean) {
    setErrorMsg("");
    try {
      await apiFetch(`/api/agents/runs/${runId}/approve?approve=${approve}`, { method: "POST" });
      setMessages((prev) =>
        prev.map((m) =>
          m.id === msgId
            ? { ...m, approval_done: approve ? "Approved & Applied" : "Rejected" }
            : m
        )
      );
      onRefreshDashboard();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to submit approval.");
    }
  }

  if (!open) return null;

  return (
    <aside
      aria-label="CAPF Commander AI Chat"
      className="fixed inset-y-0 right-0 z-50 w-full max-w-md border-l border-[var(--border-subtle)] bg-[var(--bg-surface)] shadow-2xl flex flex-col"
    >
      <header className="flex items-center justify-between border-b border-[var(--border-subtle)] p-4">
        <div className="flex items-center gap-2.5">
          <Image
            src="/logo.png"
            alt="CAPF COMMANDER"
            width={32}
            height={32}
            className="w-8 h-8 rounded-lg object-cover shrink-0"
          />
          <div>
            <h2 className="font-bold text-sm">CAPF COMMANDER Multi-Agent Chat</h2>
            <p className="text-[11px] text-[var(--text-muted)]">9 Specialized CAPF Agents + Local RAG</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close AI Chat"
          className="rounded-lg p-1.5 hover:bg-[var(--bg-muted)] cursor-pointer"
        >
          <X className="w-4 h-4" />
        </button>
      </header>

      <div className="flex flex-wrap gap-1.5 px-4 py-2.5 border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)]">
        {[
          "Morning Briefing",
          "Reorganize my missed session",
          "Explain Article 32 vs 226",
          "What is my PET 800m status?",
          "Generate today's EOD report",
        ].map((chip) => (
          <button
            key={chip}
            type="button"
            disabled={sending}
            onClick={() => sendMessage(chip)}
            className="inline-flex items-center gap-1 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-2.5 py-1 text-[11px] font-medium hover:bg-[var(--bg-muted)] cursor-pointer disabled:opacity-50"
          >
            <Sparkles className="w-3 h-3 text-amber-500" /> {chip}
          </button>
        ))}
      </div>

      {errorMsg && (
        <div role="status" aria-live="polite" className="mx-4 mt-3 rounded-xl border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-500">
          {errorMsg}
        </div>
      )}

      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.length === 0 && !sending && (
          <p className="text-xs text-[var(--text-muted)]">
            Ask anything about UPSC CAPF AC syllabus, daily timetable adjustments, PET workouts, current affairs, or Paper II.
          </p>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            className={`rounded-2xl p-3 text-xs leading-relaxed ${
              m.role === "user"
                ? "ml-8 bg-blue-700 text-white"
                : "mr-4 border border-[var(--border-subtle)] bg-[var(--bg-canvas)]"
            }`}
          >
            {m.agent_name && m.role === "assistant" && (
              <div className="text-[10px] font-bold uppercase text-blue-500 mb-1">{m.agent_name}</div>
            )}
            <pre className="whitespace-pre-wrap font-sans">{m.content}</pre>

            {m.citations && m.citations.length > 0 && (
              <div className="mt-2 pt-2 border-t border-[var(--border-subtle)] text-[10px] text-[var(--text-muted)]">
                Sources: {m.citations.map((c) => c.title).join(" • ")}
              </div>
            )}

            {m.requires_approval && m.agent_run_id && !m.approval_done && (
              <div className="flex gap-2 mt-2.5">
                <button
                  type="button"
                  onClick={() => approveAction(m.id, m.agent_run_id!, true)}
                  className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 text-white px-2.5 py-1 text-[11px] font-semibold cursor-pointer"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Approve Action
                </button>
                <button
                  type="button"
                  onClick={() => approveAction(m.id, m.agent_run_id!, false)}
                  className="inline-flex items-center gap-1 rounded-lg bg-rose-600 text-white px-2.5 py-1 text-[11px] font-semibold cursor-pointer"
                >
                  <XCircle className="w-3.5 h-3.5" /> Reject
                </button>
              </div>
            )}
            {m.approval_done && (
              <div className="mt-2 text-[11px] font-semibold text-emerald-500">{m.approval_done}</div>
            )}
          </div>
        ))}
        {sending && (
          <div className="mr-8 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 text-xs text-[var(--text-muted)]">
            CAPF COMMANDER is analyzing your request...
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="border-t border-[var(--border-subtle)] p-3 flex gap-2"
      >
        <input
          type="text"
          aria-label="Message CAPF Commander"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Chief Orchestrator Agent..."
          className="flex-1 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={sending}
          aria-label="Send message"
          className="rounded-xl bg-blue-700 hover:bg-blue-600 text-white px-3.5 py-2 cursor-pointer disabled:opacity-60"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </aside>
  );
}
