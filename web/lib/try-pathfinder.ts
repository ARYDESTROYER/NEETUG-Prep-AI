export type TrySessionStatus = "loading" | "authenticated" | "anonymous" | "error";

export type TryEntryState = "HYDRATING" | "ANONYMOUS" | "RETURNING" | "ERROR";

export interface PathfinderGuestInput {
  daily_minutes: number;
  target_score?: number;
  timezone: string;
}

export function resolveTryEntryState(
  status: TrySessionStatus,
  hasLearner: boolean,
): TryEntryState {
  if (status === "loading") return "HYDRATING";
  if (hasLearner) return "RETURNING";
  if (status === "anonymous") return "ANONYMOUS";
  if (status === "authenticated") return "HYDRATING";
  return "ERROR";
}

export function buildPathfinderGuestInput(
  dailyMinutes: number,
  targetScore: string,
  timezone: string,
): PathfinderGuestInput {
  const normalizedTarget = targetScore.trim();
  const input: PathfinderGuestInput = {
    daily_minutes: dailyMinutes,
    timezone,
  };
  if (normalizedTarget === "") return input;

  const parsedTarget = Number(normalizedTarget);
  if (!Number.isInteger(parsedTarget) || parsedTarget < 1 || parsedTarget > 720) {
    throw new RangeError("Target score must be a whole number between 1 and 720, or left blank.");
  }
  return { ...input, target_score: parsedTarget };
}

export function isPathfinderActivity(activityType: string | null | undefined) {
  return activityType === "PATHFINDER";
}
