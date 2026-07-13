const ERROR_ENVELOPE_KEYS = new Set(["detail", "message", "error", "non_field_errors", "errors"]);
const VALIDATION_FIELD_KEYS = new Set([
  "email", "password", "current_password", "confirmation", "daily_minutes", "target_score",
  "timezone", "exam_cycle_id", "selected_option_id", "confidence", "content", "reason",
]);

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
