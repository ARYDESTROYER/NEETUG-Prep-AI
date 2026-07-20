// Hand-maintained from the checked-in Django serializers and acceptance tests.
// These are intentionally not labelled as generated OpenAPI bindings.

export type UUID = string;
export type OpaqueQuestionToken = string;
export type OpaqueOptionToken = string;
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

export interface ContentAccess {
  mode: "GOVERNED" | "LOCAL_DRAFT_PREVIEW" | "LOCAL_PERSONAL_USE";
  label: string;
  unreviewed_content: boolean;
  notice: string;
  release?: string | null;
  catalog_version?: string | null;
  manifest_sha256?: string | null;
  human_review_status?: string | null;
  clinical_review_status?: string | null;
  attestation_basis?: "OWNER_PROVIDED" | null;
  scope?: "CLOSED_PERSONAL_USE" | null;
  formal_release_status?: string | null;
  lesson_review_status?: string | null;
  grounding_question_review_status?: string | null;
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
  content_access?: ContentAccess;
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
  calibration: BaselineCalibration;
  behavior: PilotBehavior;
  weakness_snapshot: PlanWeakness[];
  rationale: string;
  policy_version: string;
  generated_at: IsoDate;
  activities: PlanActivity[];
}

export interface PilotBehavior {
  policy_version?: string;
  as_of?: IsoDate;
  lookback_days?: number;
  configured_daily_minutes?: number;
  effective_daily_minutes?: number;
  sample?: {
    terminal_activities: number;
    completed_activities: number;
    skipped_activities: number;
    expired_activities: number;
    completed_assessments: number;
    abandoned_assessments: number;
    recent_answers: number;
    confidence_answers: number;
    completed_lessons: number;
    post_lesson_retest_answers: number;
  };
  rates?: {
    adherence: number | null;
    wrong_or_omitted: number | null;
    omitted: number | null;
    low_confidence: number | null;
    pace_pressure: number | null;
  };
  signals?: {
    workload_reduced: boolean;
    pacing_support: boolean;
    confidence_support: boolean;
    feedback_first: boolean;
    lesson_transfer_observed: boolean;
  };
  lesson_transfer_status_counts?: Record<string, number>;
  applied_adjustments?: string[];
  thresholds?: {
    minimum_terminal_activities: number;
    minimum_recent_answers: number;
    minimum_confidence_answers: number;
    minimum_post_lesson_answers: number;
    minimum_post_lesson_attempts: number;
  };
  disclosure?: string;
}

export interface CalibrationSubject {
  subject_id: UUID;
  subject: string;
  expected_questions: number | null;
  expected_marks: number | null;
  paper_share: number | null;
  independent_answers: number;
  assessment_count: number;
  sampled: boolean;
}

export interface PersonalizationCapacity {
  status: "READY" | "PARTIAL_CAPACITY" | "THRESHOLD_UNREACHABLE" | "NO_ELIGIBLE_ITEMS";
  minimum_distinct_items_per_concept: number;
  minimum_distinct_assessments_per_concept: number;
  concepts_total: number;
  concepts_with_sufficient_catalog_items: number;
  concepts_with_fresh_items: number;
  minimum_catalog_items_per_concept: number;
  maximum_catalog_items_per_concept: number;
  catalog_coverage: number;
  catalog_ready_for_all_concepts: boolean;
  disclosure: string;
}

export interface BaselineCalibration {
  phase: "PATHFINDER" | "CALIBRATING" | "BASELINE_ESTABLISHED" | "PERSONALIZED";
  is_baseline_ready: boolean;
  independent_answers: number;
  minimum_independent_answers: number;
  completed_assessments: number;
  minimum_completed_assessments: number;
  subjects_sampled: number;
  subjects_total: number;
  minimum_subjects: number;
  weighted_subject_coverage: number;
  established_concepts: number;
  personalization_capacity: PersonalizationCapacity;
  weightage: {
    profile_name: string | null;
    provenance: string | null;
    confidence: string | null;
    is_official: boolean;
    total_questions: number;
    disclaimer: string | null;
  };
  subjects: CalibrationSubject[];
  disclosure: string;
}

export interface PlanWeakness {
  concept_id: UUID;
  concept: string;
  subject: string;
  mastery: number;
  uncertainty: number;
  evidence_count: number;
  distinct_attempt_count: number;
  minimum_evidence_required: number;
  minimum_attempts_required: number;
  measurement_basis: string;
  status: string;
  priority_score: number;
  expected_questions: number | null;
  weightage_provenance: string | null;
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
  content_access?: ContentAccess;
}

export interface NextAction {
  countdown: { exam_cycle_id: UUID; starts_at: IsoDate; server_time: IsoDate };
  next: PlanActivity | null;
  next_scheduled: PlanActivity | null;
  plan_complete: boolean;
  why_this_next: string;
  behavior: PilotBehavior;
  calibration: BaselineCalibration;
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

export type QuestionSelectionReason =
  | "DIAGNOSTIC_BREADTH"
  | "MISTAKE_RETEST"
  | "WEAK_CONCEPT_RETEST"
  | "GUIDED_REMEDIATION"
  | "WEAK_SUBJECT_FOCUS"
  | "SENTINEL_COVERAGE"
  | "WEAK_SUBJECT_CHECK"
  | "ROUTINE_STRENGTH_CHECK"
  | "DEPRIORITIZED_CONCEPT_SENTINEL"
  | "FULL_MOCK_BLUEPRINT"
  | "ASSESSMENT_BLUEPRINT";

export interface QuestionRationale {
  code: QuestionSelectionReason;
  label: string;
  detail: string;
  subject: { id: UUID; name: string } | null;
  concept: { id: UUID; name: string } | null;
  weightage: {
    profile_name: string;
    expected_questions: number;
    total_questions: number;
    provenance: string;
    is_official: boolean;
    confidence: string;
    entry_confidence: string;
    basis_label: string;
    disclaimer: string;
  } | null;
}

export interface QuestionSource {
  kind:
    | "ORIGINAL_MOCK"
    | "LICENSED_SOURCE"
    | "OPEN_LICENSED_SOURCE"
    | "PUBLIC_DOMAIN_SOURCE"
    | "REVIEWED_SOURCE";
  label: string;
  title?: string;
  publisher?: string | null;
  publication_year?: number | null;
  official_exam_question: boolean;
  citation?: string;
  url?: string | null;
}

export interface QuestionMedia {
  kind: "IMAGE";
  alt_text: string;
  caption: string;
  width: number;
  height: number;
  mime_type: "image/png";
  provenance_label: string;
  review_status: "PENDING";
  delivery_path: string;
}

export interface CurrentItem {
  attempt_id: UUID;
  server_time: IsoDate;
  question_token: OpaqueQuestionToken;
  global_position: number;
  section_position: number;
  stem: string;
  media: QuestionMedia[];
  options: Array<{ token: OpaqueOptionToken; display_label: string; text: string }>;
  section: {
    id: UUID;
    code: string;
    name: string;
    position: number;
    total_sections: number;
    is_final: boolean;
    item_count: number;
    is_time_locked: boolean;
    deadline_at: IsoDate;
  };
  remaining_seconds: number;
  answered_count: number;
  section_item_count: number;
  navigation: Array<{
    question_token: OpaqueQuestionToken;
    position: number;
    global_position: number;
    state: "UNANSWERED" | "ANSWERED" | "OMITTED";
    review_flag: boolean;
    is_current: boolean;
  }>;
  why_asked: QuestionRationale;
  source: QuestionSource;
  content_access?: ContentAccess;
  response: {
    state: string;
    selected_option_token: OpaqueOptionToken | null;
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
    sections?: ResultBreakdown[];
    subjects?: ResultBreakdown[];
    concepts?: ResultBreakdown[];
    pacing?: {
      total_time_ms: number;
      average_time_seconds: number;
      expected_total_time_ms: number;
      slower_than_item_estimate_count: number;
    };
    negative_mark_impact?: string;
  };
  scoring_policy_snapshot: Record<string, unknown>;
  scored_at: IsoDate;
}

export interface ResultBreakdown {
  id: UUID;
  code: string;
  name: string;
  position?: number;
  total: number;
  correct: number;
  incorrect: number;
  omitted: number;
  score: string;
  time_ms: number;
  accuracy_percent: number;
  attempted_accuracy_percent: number | null;
  average_time_seconds: number;
}

export interface ReviewItem {
  question_token: OpaqueQuestionToken;
  global_position: number;
  stem: string;
  media: QuestionMedia[];
  outcome: "CORRECT" | "INCORRECT" | "OMITTED";
  selected_option_token: OpaqueOptionToken | null;
  correct_option_token: OpaqueOptionToken;
  explanation: string;
  source_citation: string;
  why_asked: QuestionRationale;
  source: QuestionSource;
  options: Array<{
    token: OpaqueOptionToken;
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
  content_access?: ContentAccess;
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
  calibration: FullMockCalibration;
  as_of: IsoDate;
}

export interface FullMockCalibration {
  status: string;
  eligible_mock_count: number;
  completed_full_mock_count: number;
  excluded_mock_count: number;
  required_mock_count_for_forecast: number;
  can_inform_forecast: boolean;
  latest_observed_score: number | null;
  recent_weighted_score: number | null;
  recent_window_count: number;
  effective_sample_size: number;
  lower_80: number | null;
  upper_80: number | null;
  blend_weight: number;
  forecast_role: string;
  disclosure: string;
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

export interface PreparednessProgress {
  state:
    | "TARGET_REQUIRED"
    | "BASELINE_LOCKED"
    | "EARLY_BASELINE"
    | "PROVISIONAL_BELOW_TARGET"
    | "TARGET_WITHIN_RANGE"
    | "CONSERVATIVE_TARGET_REACHED";
  metric: "TARGET_REQUIRED" | "EVIDENCE_READINESS" | "EVIDENCE_AND_CONSERVATIVE_SCORE";
  progress_percent: number;
  target_score: number | null;
  label: string;
  detail: string;
  evidence: {
    independent_answers: number;
    independent_answers_required: number;
    concept_coverage: number;
    concept_coverage_required: number;
    eligible_full_mocks: number;
    eligible_full_mocks_required: number;
    gate_progress: number;
    leading_path: "CONCEPT_EVIDENCE" | "FULL_MOCKS";
  };
  estimate: {
    lower_80: number | null;
    median_score: number | null;
    upper_80: number | null;
    interval_label: string;
  } | null;
  calibration_status: string;
  disclosure: string;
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
  preparedness: PreparednessProgress;
  forecast_history: Array<{
    as_of: IsoDate;
    median_score: number | null;
    lower_80: number | null;
    upper_80: number | null;
    full_mock_calibration: {
      status: string;
      eligible_mock_count: number;
      latest_observed_score: number | null;
    };
  }>;
  weightage: { provenance: string | null; confidence: string | null; disclaimer: string | null };
  up_next: PlanActivity[];
  full_mock_always_available: boolean;
}

export interface MistakeEntry {
  id: UUID;
  item_stem: string | null;
  content_available: boolean;
  concept_name: string | null;
  why_asked: QuestionRationale | null;
  source: QuestionSource | null;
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
  question_token?: OpaqueQuestionToken;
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
  content_access?: ContentAccess;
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
