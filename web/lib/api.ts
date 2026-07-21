import type {
  AssessmentReview,
  AdaptedLesson,
  Attempt,
  AttemptResult,
  ConceptState,
  CurrentItem,
  ExamCycle,
  Forecast,
  InFlightAttempt,
  Learner,
  MessagePage,
  MistakeEntry,
  MistakeRetestProvision,
  NextAction,
  PreparednessProgress,
  Progress,
  ProvisionedAction,
  QuestionMessage,
  QuestionThread,
  SessionResponse,
  StudyPlan,
} from "./contracts";
import {
  isContentUnavailableError,
  safeApiErrorCode,
  safeApiErrorMessage,
  safeAssessmentLimitRecovery,
  type ApiErrorCode,
  type AssessmentLimitRecovery,
} from "./error-safety";

export class ApiError extends Error {
  public readonly status: number;
  public readonly payload: unknown;
  public readonly retryAfterSeconds: number | null;
  public readonly assessmentLimit: AssessmentLimitRecovery | null;
  public readonly code: ApiErrorCode | null;

  constructor(
    message: string,
    status: number,
    payload: unknown,
    retryAfterSeconds: number | null = null,
    assessmentLimit: AssessmentLimitRecovery | null = null,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
    this.retryAfterSeconds = retryAfterSeconds;
    this.assessmentLimit = assessmentLimit;
    this.code = safeApiErrorCode(payload);
  }

  get isOffline() {
    return this.status === 0 || this.status === 502 || this.status === 504;
  }

  get isContentUnavailable() {
    return isContentUnavailableError(this.status, this.message);
  }

  get isDailyAssessmentLimit() {
    return this.assessmentLimit?.code === "assessment_daily_limit";
  }

  get isDailyFullMockLimit() {
    return this.assessmentLimit?.code === "full_mock_daily_limit";
  }

  get isExamCycleNotConfigured() {
    return this.code === "exam_cycle_not_configured";
  }
}

type RequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown;
  idempotencyKey?: string;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body !== undefined) headers.set("Content-Type", "application/json");
  if (options.idempotencyKey) headers.set("Idempotency-Key", options.idempotencyKey);
  let response: Response;
  try {
    response = await fetch(`/api/backend/${path.replace(/^\/+/, "")}`, {
      ...options,
      headers,
      credentials: "same-origin",
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
  } catch (error) {
    void error;
    throw new ApiError("You appear to be offline.", 0, null);
  }

  const contentType = response.headers.get("content-type") ?? "";
  const isJson = contentType.toLowerCase().includes("json");
  let payload: unknown = null;
  if (isJson) {
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
  } else {
    // Consume the body without ever reflecting arbitrary proxy/HTML output to a learner.
    try { await response.text(); } catch { /* The status fallback below remains safe. */ }
  }
  if (!response.ok) {
    const fallback = `Request failed (${response.status}).`;
    const retryAfterHeader = response.headers.get("retry-after");
    const parsedRetryAfter = retryAfterHeader === null ? Number.NaN : Number(retryAfterHeader);
    const assessmentLimit = isJson ? safeAssessmentLimitRecovery(payload) : null;
    const retryAfterSeconds = Number.isFinite(parsedRetryAfter) && parsedRetryAfter > 0
      ? Math.ceil(parsedRetryAfter)
      : assessmentLimit?.retryAfterSeconds ?? null;
    throw new ApiError(
      isJson ? safeApiErrorMessage(payload, fallback) : fallback,
      response.status,
      isJson ? payload : null,
      retryAfterSeconds,
      assessmentLimit,
    );
  }
  if (response.status === 204) return undefined as T;
  if (!isJson || payload === null) throw new ApiError("The server returned an unexpected response.", 502, null);
  return payload as T;
}

export function idempotencyKey(prefix: string) {
  const suffix = typeof crypto !== "undefined" && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `${prefix}-${suffix}`;
}

export const api = {
  appConfig: async () => {
    const response = await fetch("/api/app-config", { cache: "no-store" });
    if (!response.ok) throw new ApiError("App configuration is unavailable.", response.status, null);
    return (await response.json()) as { ai_consent_version: string };
  },
  currentCycle: (signal?: AbortSignal) =>
    request<ExamCycle>("exam-cycles/current/", { signal }),
  me: (signal?: AbortSignal) => request<Learner>("auth/me/", { signal }),
  anonymous: (body: {
    daily_minutes: number;
    target_score?: number | null;
    timezone: string;
    onboarding_metadata: Record<string, unknown>;
  }) => request<SessionResponse>("auth/anonymous/", { method: "POST", body }),
  login: (body: { email: string; password: string }) =>
    request<SessionResponse>("auth/login/", { method: "POST", body }),
  register: (body: {
    email: string;
    password: string;
    daily_minutes: number;
    target_score?: number | null;
    timezone: string;
  }) => request<SessionResponse>("auth/register/", { method: "POST", body }),
  claim: (body: { email: string; password: string }) =>
    request<SessionResponse>("auth/claim/", { method: "POST", body }),
  logout: () => request<void>("auth/logout/", { method: "POST" }),
  deleteMe: (current_password: string) =>
    request<void>("auth/me/delete/", {
      method: "POST",
      body: { confirmation: "DELETE", current_password },
    }),
  updateMe: (body: Partial<Pick<Learner, "timezone" | "daily_minutes" | "target_score" | "onboarding_metadata">>) =>
    request<Learner>("auth/me/", { method: "PATCH", body }),
  setTutorConsent: (granted: boolean, consent_version?: string) =>
    request<{ granted: boolean; consent_version: string; consented_at: string | null }>(
      "auth/me/ai-tutor-consent/",
      { method: "POST", body: { granted, ...(consent_version ? { consent_version } : {}) } },
    ),

  nextAction: () => request<NextAction>("me/next-action/"),
  provisionNext: () => request<ProvisionedAction>("me/next-action/provision/", { method: "POST", body: {} }),
  skipNext: (reason: string, requestKey = idempotencyKey("skip-next")) =>
    request<{
      skipped: string;
      next: ProvisionedAction["activity"] | null;
      next_scheduled: ProvisionedAction["activity"] | null;
      plan_complete: boolean;
    }>("me/next-action/skip/", {
      method: "POST",
      body: { reason, idempotency_key: requestKey },
      idempotencyKey: requestKey,
    }),
  plan: () => request<StudyPlan>("me/plan/"),
  weaknesses: () => request<ConceptState[]>("me/weaknesses/"),
  forecast: () => request<Forecast>("me/forecast/"),
  preparedness: (signal?: AbortSignal) =>
    request<PreparednessProgress>("me/preparedness/", { signal }),
  progress: (signal?: AbortSignal) => request<Progress>("me/progress/", { signal }),
  mistakes: () => request<MistakeEntry[]>("me/mistake-notebook/"),
  provisionMistakeRetest: (mistakeId: string) =>
    request<MistakeRetestProvision>(`me/mistake-notebook/${mistakeId}/retest/`, {
      method: "POST",
      body: {},
    }),
  activityEvent: (
    activityId: string,
    event_type: "STARTED" | "COMPLETED",
    requestKey = idempotencyKey("activity-event"),
  ) =>
    request<ProvisionedAction["activity"]>(`me/plan/activities/${activityId}/events/`, {
      method: "POST",
      body: { event_type, idempotency_key: requestKey },
      idempotencyKey: requestKey,
    }),
  adaptLesson: (activityId: string) =>
    request<AdaptedLesson>(`tutor/plan-activities/${activityId}/adapt-lesson/`, {
      method: "POST",
      body: {},
    }),

  startAttempt: (attemptId: string) =>
    request<Attempt>(`assessments/${attemptId}/start/`, { method: "POST", body: {} }),
  currentItem: (attemptId: string, questionToken?: string) =>
    request<CurrentItem>(
      `assessments/${attemptId}/current-item/${
        questionToken ? `?question_token=${encodeURIComponent(questionToken)}` : ""
      }`,
    ),
  answer: (
    attemptId: string,
    questionToken: string,
    body: {
      selected_option_token?: string | null;
      omitted?: boolean;
      review_flag?: boolean;
      confidence?: number | null;
      latency_ms?: number;
      client_answered_at?: string;
    },
    requestKey: string,
  ) =>
    request<{ id: string; response_state: string }>(
      `assessments/${attemptId}/responses/${questionToken}/`,
      {
        method: "PUT",
        body: { ...body, idempotency_key: requestKey },
      },
    ),
  completeSection: (attemptId: string, sectionId: string) =>
    request<{ section_id: string; status: string; locked_at: string }>(
      `assessments/${attemptId}/sections/${sectionId}/complete/`,
      { method: "POST", body: {} },
    ),
  completeAttempt: (attemptId: string) =>
    request<AttemptResult>(`assessments/${attemptId}/complete/`, { method: "POST", body: {} }),
  abandonAttempt: (attemptId: string) =>
    request<Attempt>(`assessments/${attemptId}/abandon/`, { method: "POST", body: {} }),
  result: (attemptId: string) => request<AttemptResult>(`assessments/${attemptId}/result/`),
  review: (attemptId: string) => request<AssessmentReview>(`assessments/${attemptId}/review/`),
  createFullMock: (examCycleId: string, requestKey: string, replaceAttemptId?: string) =>
    request<Attempt | InFlightAttempt>("assessments/full-mock/", {
      method: "POST",
      idempotencyKey: requestKey,
      body: {
        exam_cycle_id: examCycleId,
        ...(replaceAttemptId ? { replace_attempt_id: replaceAttemptId } : {}),
      },
    }),
  inFlight: () => request<InFlightAttempt>("assessments/in-flight/"),
  openThread: (attemptId: string, questionToken: string) =>
    request<QuestionThread>(`assessments/${attemptId}/items/${questionToken}/thread/`, {
      method: "POST",
      body: {},
    }),
  sendQuestion: (threadId: string, content: string, requestKey: string) =>
    request<QuestionMessage>(`question-threads/${threadId}/messages/`, {
      method: "POST",
      body: { content, idempotency_key: requestKey },
    }),
  threadMessages: (threadId: string) =>
    request<MessagePage>(`tutor/question-threads/${threadId}/messages/`),
};
