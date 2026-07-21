const ERROR_ENVELOPE_KEYS = new Set(["detail", "message", "error", "non_field_errors", "errors"]);
const VALIDATION_FIELD_KEYS = new Set([
  "email", "password", "current_password", "confirmation", "daily_minutes", "target_score",
  "timezone", "exam_cycle_id", "selected_option_token", "confidence", "content", "reason",
]);
const ASSESSMENT_LIMIT_CODES = new Set([
  "assessment_creation_cooldown",
  "assessment_daily_limit",
  "full_mock_daily_limit",
]);
const API_ERROR_CODES = new Set<ApiErrorCode>(["exam_cycle_not_configured"]);
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export type ApiErrorCode = "exam_cycle_not_configured";

export interface AssessmentLimitRecovery {
  code: "assessment_creation_cooldown" | "assessment_daily_limit" | "full_mock_daily_limit";
  retryAfterSeconds: number;
  retryAt: string | null;
  limit: number | null;
  attemptsUsed: number | null;
  latestCompletedAttemptId: string | null;
}

function apiErrorCodeCandidate(payload: unknown): unknown {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) return null;
  const root = payload as Record<string, unknown>;
  if (typeof root.code === "string") return root.code;
  if (!root.error || typeof root.error !== "object" || Array.isArray(root.error)) return null;
  return (root.error as Record<string, unknown>).code;
}

export function safeApiErrorCode(payload: unknown): ApiErrorCode | null {
  const candidate = apiErrorCodeCandidate(payload);
  return typeof candidate === "string" && API_ERROR_CODES.has(candidate as ApiErrorCode)
    ? candidate as ApiErrorCode
    : null;
}

export function isContentUnavailableError(status: number, message: string): boolean {
  const normalizedMessage = message.trim().toLowerCase();
  return status === 400 && (
    normalizedMessage.includes("fresh operational items")
    || normalizedMessage === "no eligible operational item is available for this assessment."
    || normalizedMessage === "the operational pool cannot satisfy the requested constraints."
    || normalizedMessage.startsWith("no eligible reviewed item is available for this check:")
    || normalizedMessage.startsWith("no eligible reviewed items are currently available for this check:")
  );
}

function boundedInteger(value: unknown, maximum: number, minimum = 0): number | null {
  const parsed = typeof value === "number"
    ? value
    : typeof value === "string" && /^\d{1,6}$/.test(value)
      ? Number(value)
      : Number.NaN;
  if (!Number.isInteger(parsed) || parsed < minimum || parsed > maximum) return null;
  return parsed;
}

function assessmentLimitCandidate(payload: unknown): Record<string, unknown> | null {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) return null;
  const root = payload as Record<string, unknown>;
  if (root.assessment_limit && typeof root.assessment_limit === "object" && !Array.isArray(root.assessment_limit)) {
    return root.assessment_limit as Record<string, unknown>;
  }
  if (!root.error || typeof root.error !== "object" || Array.isArray(root.error)) return null;
  const error = root.error as Record<string, unknown>;
  if (!error.detail || typeof error.detail !== "object" || Array.isArray(error.detail)) return null;
  const detail = error.detail as Record<string, unknown>;
  if (!detail.assessment_limit || typeof detail.assessment_limit !== "object" || Array.isArray(detail.assessment_limit)) return null;
  return detail.assessment_limit as Record<string, unknown>;
}

export function safeAssessmentLimitRecovery(payload: unknown): AssessmentLimitRecovery | null {
  const candidate = assessmentLimitCandidate(payload);
  if (!candidate || typeof candidate.code !== "string" || !ASSESSMENT_LIMIT_CODES.has(candidate.code)) return null;
  const retryAfterSeconds = boundedInteger(candidate.retry_after_seconds, 86_400, 1);
  if (retryAfterSeconds === null) return null;
  const retryAt = typeof candidate.retry_at === "string"
    && candidate.retry_at.length <= 64
    && /(?:Z|[+-]\d{2}:\d{2})$/.test(candidate.retry_at)
    && Number.isFinite(Date.parse(candidate.retry_at))
    ? candidate.retry_at
    : null;
  const limit = candidate.limit === null || candidate.limit === undefined
    ? null
    : boundedInteger(candidate.limit, 1_000, 1);
  const attemptsUsed = candidate.attempts_used === null || candidate.attempts_used === undefined
    ? null
    : boundedInteger(candidate.attempts_used, 10_000);
  const latestCompletedAttemptId = typeof candidate.latest_completed_attempt_id === "string"
    && UUID_PATTERN.test(candidate.latest_completed_attempt_id)
    ? candidate.latest_completed_attempt_id
    : null;
  return {
    code: candidate.code as AssessmentLimitRecovery["code"],
    retryAfterSeconds,
    retryAt,
    limit,
    attemptsUsed,
    latestCompletedAttemptId,
  };
}

function firstErrorMessage(value: unknown, allowText = false): string | null {
  if (typeof value === "string") {
    if (!allowText) return null;
    const message = value.replace(/\s+/g, " ").trim();
    if (!message || message.length > 500 || /<\/?[a-z][\s\S]*>/i.test(message)) return null;
    return message;
  }
  if (Array.isArray(value)) {
    if (!allowText) return null;
    for (const item of value) {
      const message = firstErrorMessage(item, true);
      if (message) return message;
    }
    return null;
  }
  if (!value || typeof value !== "object") return null;
  const data = value as Record<string, unknown>;
  for (const key of ERROR_ENVELOPE_KEYS) {
    if (key in data) {
      const message = firstErrorMessage(data[key], true);
      if (message) return message;
    }
  }
  for (const [key, item] of Object.entries(data)) {
    if (VALIDATION_FIELD_KEYS.has(key) && Array.isArray(item)) {
      const message = firstErrorMessage(item, true);
      if (message) return message;
    }
  }
  return null;
}

export function safeApiErrorMessage(payload: unknown, fallback: string) {
  return firstErrorMessage(payload) ?? fallback;
}
