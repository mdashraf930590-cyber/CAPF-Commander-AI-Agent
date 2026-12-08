"use client";

import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  CalendarDays,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Newspaper,
  Settings,
  Sun,
} from "lucide-react";
import Image from "next/image";
import { useCallback, useEffect, useState } from "react";
import AnalyticsAgentsView from "@/components/AnalyticsAgentsView";
import AuthScreen from "@/components/AuthScreen";
import CommandDashboard from "@/components/CommandDashboard";
import CommanderChatDrawer from "@/components/CommanderChatDrawer";
import CurrentAffairsView from "@/components/CurrentAffairsView";
import FitnessPETView from "@/components/FitnessPETView";
import PlannerRoutineView from "@/components/PlannerRoutineView";
import RevisionView from "@/components/RevisionView";
import SettingsIntegrationsView from "@/components/SettingsIntegrationsView";
import SyllabusView from "@/components/SyllabusView";
import TutorAndExamsView from "@/components/TutorAndExamsView";
import { apiFetch, getToken, setToken } from "@/lib/api";
import type { DashboardData } from "@/lib/types";

const NAV_ITEMS = [
  { id: "dashboard", label: "Command Center", icon: LayoutDashboard },
  { id: "syllabus", label: "CAPF Syllabus", icon: BookOpen },
  { id: "planner", label: "Planner & Routine", icon: CalendarDays },
  { id: "current-affairs", label: "Current Affairs", icon: Newspaper },
  { id: "exams", label: "Tutor & Exams", icon: GraduationCap },
  { id: "revision", label: "Revision & Mistakes", icon: Layers },
  { id: "fitness", label: "Fitness & PET", icon: Activity },
  { id: "analytics", label: "Reports & Agents", icon: BarChart3 },
  { id: "settings", label: "Settings & AI", icon: Settings },
] as const;

export default function HomePage() {
  const [authed, setAuthed] = useState(false);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [activeTab, setActiveTab] = useState<string>("dashboard");
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [chatOpen, setChatOpen] = useState(false);
  const [chatPrompt, setChatPrompt] = useState<string | undefined>(undefined);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [theme, setTheme] = useState<"system" | "light" | "dark">("system");

  const loadDashboard = useCallback(async () => {
    const d = await apiFetch<DashboardData>("/api/analytics/dashboard");
    setDashboard(d);
  }, []);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      Promise.resolve().then(() => setCheckingAuth(false));
      return;
    }
    apiFetch("/api/auth/me")
      .then(() => {
        setAuthed(true);
        return loadDashboard();
      })
      .catch(() => setToken(null))
      .finally(() => setCheckingAuth(false));
  }, [loadDashboard]);

  useEffect(() => {
    if (theme === "system") {
      document.documentElement.removeAttribute("data-theme");
    } else {
      document.documentElement.setAttribute("data-theme", theme);
    }
  }, [theme]);

  function handleLogout() {
    setToken(null);
    setAuthed(false);
    setDashboard(null);
  }

  function openChatWithPrompt(prompt: string) {
    setChatPrompt(prompt);
    setChatOpen(true);
  }

  if (checkingAuth) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-[var(--text-muted)]">
        Initializing CAPF COMMANDER...
      </div>
    );
  }

  if (!authed) {
    return (
      <AuthScreen
        onAuthenticated={() => {
          setAuthed(true);
          loadDashboard().catch(() => {});
        }}
      />
    );
  }

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      {/* Sidebar */}
      <aside
        className={`${
          mobileMenuOpen ? "block" : "hidden"
        } md:flex md:w-64 md:flex-col border-b md:border-b-0 md:border-r border-[var(--border-subtle)] bg-[var(--bg-surface)] shrink-0`}
      >
        <div className="p-4 border-b border-[var(--border-subtle)] flex items-center gap-2.5">
          <Image
            src="/logo.png"
            alt="CAPF COMMANDER Emblem"
            width={40}
            height={40}
            className="w-10 h-10 rounded-xl object-cover shadow shrink-0"
          />
          <div>
            <div className="font-bold text-sm tracking-tight">CAPF COMMANDER</div>
            <div className="text-[11px] text-[var(--text-muted)]">UPSC CAPF AC Mentor</div>
          </div>
        </div>

        <nav aria-label="Primary Navigation" className="p-3 space-y-1 flex-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`w-full flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition cursor-pointer ${
                  active
                    ? "bg-blue-700 text-white"
                    : "hover:bg-[var(--bg-muted)] text-[var(--text-primary)]"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-3 border-t border-[var(--border-subtle)] space-y-2">
          <button
            type="button"
            onClick={() => {
              setChatPrompt(undefined);
              setChatOpen(true);
            }}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-amber-500/15 border border-amber-500/40 text-amber-600 dark:text-amber-300 text-xs font-bold py-2.5 cursor-pointer"
          >
            <Bot className="w-4 h-4" /> Open AI Commander Chat
          </button>
          <div className="flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-[var(--border-subtle)] py-1.5 text-xs cursor-pointer"
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
              Theme
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-[var(--border-subtle)] py-1.5 text-xs text-rose-500 cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" /> Logout
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="md:hidden flex items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] px-4 py-3">
          <div className="flex items-center gap-2 font-bold text-sm">
            <Image
              src="/logo.png"
              alt="CAPF COMMANDER Emblem"
              width={28}
              height={28}
              className="w-7 h-7 rounded-lg object-cover shrink-0"
            />
            CAPF COMMANDER
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setChatOpen(true)}
              aria-label="Open AI Chat"
              className="rounded-lg bg-blue-700 text-white p-2 cursor-pointer"
            >
              <Bot className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setMobileMenuOpen((o) => !o)}
              aria-label="Toggle Menu"
              className="rounded-lg border border-[var(--border-subtle)] p-2 cursor-pointer"
            >
              <Menu className="w-4 h-4" />
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 max-w-7xl w-full mx-auto">
          {activeTab === "dashboard" && dashboard && (
            <CommandDashboard
              data={dashboard}
              onRefresh={() => loadDashboard().catch(() => {})}
              onNavigate={setActiveTab}
              onOpenChatWithPrompt={openChatWithPrompt}
            />
          )}
          {activeTab === "syllabus" && (
            <SyllabusView
              onAskTutor={openChatWithPrompt}
              onRefreshDashboard={() => loadDashboard().catch(() => {})}
            />
          )}
          {activeTab === "planner" && (
            <PlannerRoutineView onRefreshDashboard={() => loadDashboard().catch(() => {})} />
          )}
          {activeTab === "current-affairs" && <CurrentAffairsView />}
          {activeTab === "exams" && (
            <TutorAndExamsView onRefreshDashboard={() => loadDashboard().catch(() => {})} />
          )}
          {activeTab === "revision" && (
            <RevisionView onRefreshDashboard={() => loadDashboard().catch(() => {})} />
          )}
          {activeTab === "fitness" && (
            <FitnessPETView onRefreshDashboard={() => loadDashboard().catch(() => {})} />
          )}
          {activeTab === "analytics" && (
            <AnalyticsAgentsView onRefreshDashboard={() => loadDashboard().catch(() => {})} />
          )}
          {activeTab === "settings" && (
            <SettingsIntegrationsView onRefreshDashboard={() => loadDashboard().catch(() => {})} />
          )}
        </main>
      </div>

      <CommanderChatDrawer
        open={chatOpen}
        initialPrompt={chatPrompt}
        onClose={() => {
          setChatOpen(false);
          setChatPrompt(undefined);
        }}
        onRefreshDashboard={() => loadDashboard().catch(() => {})}
      />
    </div>
  );
}
