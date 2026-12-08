"use client";

import { Sparkles, Lock, Mail, User } from "lucide-react";
import Image from "next/image";
import { useState } from "react";
import { apiFetch, setToken } from "@/lib/api";

interface AuthScreenProps {
  onAuthenticated: () => void;
}

export default function AuthScreen({ onAuthenticated }: AuthScreenProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const endpoint = mode === "login" ? "/api/auth/login" : "/api/auth/register";
      const body =
        mode === "login" ? { email, password } : { email, password, full_name: fullName };
      const res = await apiFetch<{ access_token: string }>(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
      setToken(res.access_token);
      onAuthenticated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleDemoLogin() {
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{ access_token: string }>("/api/auth/demo", {
        method: "POST",
      });
      setToken(res.access_token);
      onAuthenticated();
    } catch (err) {
      setError(
        err instanceof Error
          ? `${err.message} — please check backend connectivity and try again.`
          : "Demo login failed"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid md:grid-cols-2 gap-6 rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-6 md:p-8 shadow-xl">
        <section className="flex flex-col justify-between space-y-6 rounded-xl bg-gradient-to-br from-slate-900 via-blue-950 to-indigo-950 text-white p-6">
          <div className="flex flex-col items-center text-center">
            <Image
              src="/logo.png"
              alt="CAPF COMMANDER Official Emblem"
              width={180}
              height={180}
              priority
              className="w-40 h-40 md:w-44 md:h-44 rounded-2xl object-cover shadow-2xl ring-2 ring-amber-400/50"
            />
            <h1 className="mt-4 text-3xl font-bold tracking-tight">CAPF COMMANDER</h1>
            <p className="mt-2 text-sm text-slate-300 leading-relaxed">
              Your autonomous AI-powered UPSC CAPF Assistant Commandant preparation companion:
              official syllabus mastery, burnout-safe daily planning, PET fitness coaching,
              current affairs MCQs, spaced repetition, and accountability.
            </p>
          </div>

          <div className="space-y-3 text-xs text-slate-200 border-t border-white/15 pt-4">
            <p className="font-semibold text-amber-300 uppercase tracking-wider">
              Pre-configured Demo Profile Matches Your Onboarding:
            </p>
            <ul className="space-y-1.5 text-slate-300">
              <li>• Target: UPSC CAPF AC 2027 (Exam: July 4, 2027)</li>
              <li>• Routine: Working / College (2.5 hrs study + 40m PT)</li>
              <li>• Baseline: Beginner (0–15%), All subjects prioritized</li>
              <li>• PET Standards: Male (100m 16s, 800m 3m45s, LJ 3.5m, SP 4.5m)</li>
            </ul>
          </div>
        </section>

        <section className="flex flex-col justify-center space-y-5">
          <div className="flex items-center gap-3">
            <Image
              src="/logo.png"
              alt="CAPF COMMANDER Logo"
              width={56}
              height={56}
              className="w-14 h-14 rounded-xl object-cover shadow ring-1 ring-amber-400/40 shrink-0"
            />
            <div>
              <h2 className="text-xl font-bold">
                {mode === "login" ? "Sign in to Command Center" : "Aspirant Registration"}
              </h2>
              <p className="text-xs text-[var(--text-muted)] mt-0.5">
                Launch instantly with the pre-personalized demo profile or register your own account.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleDemoLogin}
            disabled={loading}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-blue-700 hover:bg-blue-600 text-white font-semibold py-3 px-4 transition cursor-pointer disabled:opacity-60"
          >
            <Sparkles className="w-4 h-4" />
            Launch CAPF AC 2027 Personalized Demo
          </button>

          <div className="relative flex items-center py-1">
            <div className="flex-grow border-t border-[var(--border-subtle)]" />
            <span className="mx-3 text-xs uppercase text-[var(--text-muted)]">or use credentials</span>
            <div className="flex-grow border-t border-[var(--border-subtle)]" />
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div className="flex flex-col gap-1">
                <label htmlFor="full_name" className="text-sm font-medium">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 absolute left-3 top-3.5 text-[var(--text-muted)]" />
                  <input
                    id="full_name"
                    name="full_name"
                    type="text"
                    required
                    autoComplete="name"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Your name"
                    className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] pl-9 pr-3 py-2.5 text-base"
                  />
                </div>
              </div>
            )}

            <div className="flex flex-col gap-1">
              <label htmlFor="email" className="text-sm font-medium">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3 top-3.5 text-[var(--text-muted)]" />
                <input
                  id="email"
                  name="email"
                  type="email"
                  required
                  autoComplete="username"
                  autoCorrect="off"
                  autoCapitalize="none"
                  spellCheck={false}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="commander@capf.local"
                  className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] pl-9 pr-3 py-2.5 text-base"
                />
              </div>
            </div>

            <div className="flex flex-col gap-1">
              <label htmlFor="password" className="text-sm font-medium">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3 top-3.5 text-[var(--text-muted)]" />
                <input
                  id="password"
                  name="password"
                  type="password"
                  required
                  minLength={6}
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="At least 6 characters"
                  className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] pl-9 pr-3 py-2.5 text-base"
                />
              </div>
            </div>

            {error && (
              <p role="status" aria-live="polite" className="text-sm text-rose-500 font-medium">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-muted)] hover:opacity-90 font-semibold py-2.5 px-4 transition cursor-pointer disabled:opacity-60"
            >
              {loading ? "Authenticating..." : mode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>

          <button
            type="button"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
            }}
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline self-start cursor-pointer"
          >
            {mode === "login" ? "Need a personal account? Register here" : "Already have an account? Sign in"}
          </button>
        </section>
      </div>
    </main>
  );
}
