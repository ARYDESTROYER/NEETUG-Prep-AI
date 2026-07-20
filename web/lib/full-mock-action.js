/**
 * @typedef {"CREATE" | "RESUME" | "CONFIRM_REPLACEMENT"} FullMockCtaAction
 * @typedef {"PATHFINDER" | "TARGETED" | "MIXED" | "FULL_MOCK"} AssessmentMode
 */

/**
 * @param {AssessmentMode | null | undefined} activeMode
 * @returns {FullMockCtaAction}
 */
export function fullMockCtaAction(activeMode) {
  if (activeMode === "FULL_MOCK") return "RESUME";
  if (activeMode) return "CONFIRM_REPLACEMENT";
  return "CREATE";
}

/**
 * Keep the visible promise aligned with the action. An existing full mock is resumed; it is not
 * silently replaced by another allocation.
 *
 * @param {AssessmentMode | null | undefined} activeMode
 * @param {boolean} busy
 * @returns {string}
 */
export function fullMockCtaLabel(activeMode, busy = false) {
  if (activeMode === "FULL_MOCK") {
    return busy ? "Opening full mock…" : "Resume full mock";
  }
  return busy ? "Checking the item pool…" : "Take full mock";
}
