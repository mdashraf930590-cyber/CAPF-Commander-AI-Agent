export interface UserProfile {
  target_exam: string;
  exam_date: string;
  notification_date: string;
  daily_study_minutes: number;
  daily_pt_minutes: number;
  availability_mode: string;
  wake_time: string;
  sleep_time: string;
  work_start: string;
  work_end: string;
  preferred_study_window: string;
  syllabus_level: string;
  weak_subjects: string[];
  pet_category: string;
  pst_region_category: string;
  fitness_baseline: string;
  preferred_language: string;
  essay_medium: string;
  llm_provider: string;
  llm_model: string;
  ollama_base_url: string;
  ollama_model: string;
  masked_api_keys: Record<string, string>;
  srs_intervals_days: number[];
  pomodoro_focus_min: number;
  pomodoro_break_min: number;
  require_human_approval: boolean;
  notification_channels: Record<string, unknown>;
  streak_days: number;
  longest_streak_days: number;
}

export interface StudySession {
  id: number;
  session_date: string;
  start_time: string;
  end_time: string;
  planned_minutes: number;
  actual_minutes: number;
  title: string;
  category: string;
  subject: string;
  syllabus_node_id: number | null;
  objectives: string[];
  technique: string;
  status: string;
  difficulty_note: string;
  is_mvp: boolean;
  is_locked: boolean;
  is_sample: boolean;
}

export interface Reminder {
  id: number;
  study_session_id: number | null;
  reminder_type: string;
  scheduled_for: string;
  sent_at: string | null;
  followup_count: number;
  status: string;
  channel: string;
  title: string;
  message: string;
  user_response: Record<string, unknown>;
  is_sample: boolean;
}

export interface SyllabusNode {
  id: number;
  code: string;
  paper: string;
  subject: string;
  topic: string;
  subtopic: string;
  chapter: string;
  micro_objectives: string[];
  recommended_sources: string[];
  weightage_priority: number;
  estimated_hours: number;
  status: "not_started" | "in_progress" | "completed" | "needs_revision";
  mastery_score: number;
  hours_spent: number;
  active_recall_passed: boolean;
  revision_stage: number;
  lapse_count: number;
  next_revision_date: string | null;
  notes: string;
  is_sample: boolean;
}

export interface DashboardData {
  exam_countdown: {
    target_exam: string;
    exam_date: string;
    notification_date: string;
    days_remaining: number;
    days_to_notification: number;
  };
  today_summary: {
    accountability_score: number;
    planned_minutes: number;
    completed_minutes: number;
    tasks_planned: number;
    tasks_completed: number;
    pt_completed: boolean;
    pending_tasks: string[];
  };
  streak_days: number;
  longest_streak_days: number;
  syllabus_completion_pct: number;
  syllabus_counts: { total: number; completed: number; in_progress: number };
  subject_progress: Array<{
    subject: string;
    total: number;
    completed: number;
    in_progress: number;
    needs_revision: number;
    completion_pct: number;
    avg_mastery: number;
  }>;
  today_schedule: StudySession[];
  revisions_due_today: number;
  due_flashcards: number;
  due_topics: number;
  unresolved_mistakes: number;
  current_affairs_count: number;
  active_reminders: Reminder[];
  recent_mocks: Array<{
    id: number;
    test_title: string;
    raw_score: number;
    max_score: number;
    accuracy_pct: number;
    negative_marks_lost: number;
    is_sample: boolean;
  }>;
  weekly_trend: Array<{
    date: string;
    label: string;
    completed_min: number;
    planned_min: number;
  }>;
  fitness_summary: {
    personal_bests: {
      run_100m_sec: number | null;
      run_800m_sec: number | null;
      long_jump_m: number | null;
      shot_put_m: number | null;
    };
    benchmarks: {
      category: string;
      targets_human: Record<string, string>;
    };
    total_distance_km: number;
    events_clearing_target: number;
  };
  has_sample_data: boolean;
}
