// Hand-maintained from the checked-in Django serializers and acceptance tests.
// These are intentionally not labelled as generated OpenAPI bindings.

export type UUID = string;
export type IsoDate = string;

export interface Learner {
  id: UUID;
  email: string | null;
  timezone: string;
  daily_minutes: number;
  target_score: number | null;
  onboarding_metadata: Record<string, unknown>;
  is_registered: boolean;
  ai_tutor_consent_at: IsoDate | null;
  ai_tutor_consent_version: string;
  created_at?: IsoDate;
}

export interface SessionResponse {
  learner_id: UUID;
  learner: Learner;
  expires_at: IsoDate;
}

export interface ExamCycle {
  id: UUID;
  code: string;
  name: string;
  starts_at: IsoDate;
  ends_at: IsoDate;
  status: string;
  countdown_state: string;
  countdown_seconds: number;
  server_time: IsoDate;
  exam_family: { id: UUID; code: string; name: string; governing_body: string };
  source_title: string;
  source_url: string;
  source_verified_at: IsoDate | null;
}

export interface PlanActivity {
  id: UUID;
  sequence: number;
  scheduled_for: IsoDate;
  activity_type: string;
  status: "PENDING" | "IN_PROGRESS" | "COMPLETED" | "SKIPPED" | "EXPIRED";
  subject: UUID | null;
  subject_name: string | null;
  concept: UUID | null;
  concept_name: string | null;
  resource: UUID | null;
  test_form: UUID | null;
  expected_minutes: number;
  rationale: string;
  metadata: Record<string, unknown>;
  completed_at: IsoDate | null;
}

export interface StudyPlan {
  id: UUID;
  exam_cycle: UUID;
  starts_on: string;
  ends_on: string;
  status: string;
  target_minutes_per_day: number;
  weakness_snapshot: Array<Record<string, unknown>>;
  rationale: string;
  policy_version: string;
  generated_at: IsoDate;
  activities: PlanActivity[];
}

export interface Attempt {
  id: UUID;
  status: "NOT_STARTED" | "ACTIVE" | "COMPLETED" | "ABANDONED";
  mode: "PATHFINDER" | "TARGETED" | "MIXED" | "FULL_MOCK";
  title: string;
  total_items: number;
  duration_seconds: number;
  exam_cycle_id: UUID;
  current_section_id: UUID | null;
  fresh_items_only: boolean;
  score_comparability: string;
  started_at: IsoDate | null;
  completed_at: IsoDate | null;
  abandoned_at: IsoDate | null;
  created_at: IsoDate;
}

export interface NextAction {
  countdown: { exam_cycle_id: UUID; starts_at: IsoDate; server_time: IsoDate };
  next: PlanActivity | null;
  why_this_next: string;
  full_mock: {
    always_available: boolean;
    duration_minutes: number;
    create_url: string;
    fresh_form_required_for_comparable_score: boolean;
  };
  plan_url: string;
  provision_url: string;
}

export interface ProvisionedAction {
  activity: PlanActivity;
  attempt?: Attempt;
  reused_provision?: boolean;
  launch_type?: "LESSON" | "DISPLAY_ONLY";
  launch_url?: string | null;
}

export interface CurrentItem {
  attempt_id: UUID;
  server_time: IsoDate;
  item_version_id: UUID;
  global_position: number;
  section_position: number;
  stem: string;
  options: Array<{ id: UUID; display_label: string; text: string }>;
  section: {
    id: UUID;
    code: string;
    name: string;
    position: number;
    item_count: number;
    is_time_locked: boolean;
    deadline_at: IsoDate;
  };
  remaining_seconds: number;
  answered_count: number;
  section_item_count: number;
  response: {
    state: string;
    selected_option_id: UUID | null;
    review_flag: boolean;
    confidence: number | null;
    answer_change_count: number;
  };
}

export interface AttemptResult {
  id: UUID;
  attempt_id: UUID;
  score: string;
  maximum_score: string;
  correct_count: number;
  incorrect_count: number;
  omitted_count: number;
  negative_marks: string;
  duration_seconds: number;
  summary: {
    subjects?: Array<Record<string, unknown>>;
    concepts?: Array<Record<string, unknown>>;
    pacing?: Record<string, unknown>;
  };
  scoring_policy_snapshot: Record<string, unknown>;
  scored_at: IsoDate;
}

export interface ReviewItem {
  item_version_id: UUID;
  global_position: number;
  stem: string;
  outcome: "CORRECT" | "INCORRECT" | "OMITTED";
  selected_option_id: UUID | null;
  correct_option_id: UUID;
  explanation: string;
  source_citation: string;
  options: Array<{
    id: UUID;
    display_label: string;
    text: string;
    is_correct: boolean;
    rationale: string;
  }>;
  primary_concept?: { id: UUID; name: string; subject: { id: UUID; name: string } } | null;
}

export interface AssessmentReview {
  attempt_id: UUID;
  items: ReviewItem[];
}

export interface Forecast {
  id: UUID;
  is_ready: boolean;
  median_score: number | null;
  lower_50: number | null;
  upper_50: number | null;
  lower_80: number | null;
  upper_80: number | null;
  evidence_coverage: number;
  evidence_count: number;
  confidence_note: string;
  out_of_distribution: boolean;
  as_of: IsoDate;
}

export interface ConceptState {
  id: UUID;
  concept: UUID;
  concept_name: string;
  subject_name: string;
  mastery_mean: number;
  mastery_variance: number;
  mastery_gain: number;
  assisted_inclusive_mastery_mean: number;
  independent_evidence_count: number;
  measurement_basis: string;
  status: string;
  last_evidence_at: IsoDate | null;
}

export interface SubjectProgress {
  subject_id: UUID;
  subject: string;
  mastery: number | null;
  baseline_mastery: number | null;
  change: number | null;
  evidence_count: number;
  all_evidence_count: number;
  active_remediation_concepts: number;
  measured_concepts: number;
  total_concepts: number;
  concept_coverage: number;
  measurement_basis: string;
  expected_questions: number | null;
  expected_marks: number | null;
}

export interface Progress {
  exam: {
    cycle_id: UUID;
    name: string;
    starts_at: IsoDate;
    server_time: IsoDate;
    seconds_remaining: number;
    maximum_marks: number | null;
  };
  evidence: {
    completed_tests: number;
    subject_count_measured: number;
    subject_count_total: number;
    concept_count_measured: number;
    concept_count_total: number;
    measurement_disclosure: string;
    subject_progress: SubjectProgress[];
  };
  score_forecast: Forecast;
  forecast_history: Array<{
    as_of: IsoDate;
    median_score: number | null;
    lower_80: number | null;
    upper_80: number | null;
  }>;
  weightage: { provenance: string | null; confidence: string | null; disclaimer: string | null };
  up_next: PlanActivity[];
  full_mock_always_available: boolean;
}

export interface MistakeEntry {
  id: UUID;
  item_version: UUID;
  item_stem: string;
  concept: UUID | null;
  concept_name: string | null;
  source_attempt_id: UUID;
  error_pattern: string;
  status: "OPEN" | "RETEST_DUE" | "RESOLVED";
  occurrence_count: number;
  due_at: IsoDate;
  last_seen_at: IsoDate;
}

export interface MistakeRetestProvision {
  attempt: Attempt;
  reused_provision: boolean;
  retest: {
    mistake_entry_id: UUID;
    concept_id: UUID;
    concept_name: string;
    subject_id: UUID;
    subject_name: string;
    actual_question_count: number;
    maximum_question_count: number;
    fresh_items_only: boolean;
    source_item_repeated: boolean;
    exact_concept_targeting: boolean;
    assisted: false;
    evidence_policy: string;
    manual_mastery_override: false;
  };
}

export interface QuestionThread {
  id: UUID;
  attempt_id: UUID;
  item_version_id?: UUID;
  status: string;
  created_at: IsoDate;
}

export interface QuestionMessage {
  id: UUID;
  role: "LEARNER" | "ASSISTANT" | "SYSTEM";
  content: string;
  status: string;
  citations: Array<Record<string, string>>;
  created_at: IsoDate;
  processing_status?: string | null;
}

export interface MessagePage {
  thread_id: UUID;
  polled_at: IsoDate;
  has_more: boolean;
  results: QuestionMessage[];
}

export interface InFlightAttempt {
  attempt: Attempt | null;
  resume: {
    start_url: string;
    current_item_url: string;
    abandon_url: string;
  } | null;
  reused_in_flight?: boolean;
  conflict?: { code: string; detail: string; existing_mode: string } | null;
}

export interface AdaptedLesson {
  run_id: UUID;
  status: string;
  lesson: {
    title: string;
    evidence_note: string;
    must_know: string[];
    worked_reasoning: string;
    common_trap: string;
    retrieval_prompt: string;
    deeper_links: Array<{
      source_id: string;
      title: string;
      url: string;
      support: string;
    }>;
    safety_redirect: boolean;
  };
  citations: Array<Record<string, string>>;
}
