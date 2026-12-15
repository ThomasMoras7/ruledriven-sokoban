import type { Catalog, DailyPuzzle, Difficulty, Ruleset, RunResult } from "./types";

async function readJson<T>(response: Response): Promise<T> {
  if (response.ok) {
    return (await response.json()) as T;
  }
  let detail = `HTTP ${response.status}`;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      detail = body.detail;
    } else if (Array.isArray(body.detail) && body.detail.length > 0) {
      const first = body.detail[0] as { msg?: unknown };
      if (typeof first.msg === "string") {
        detail = first.msg;
      }
    }
  } catch {
    // Keep the status text when the body is not JSON.
  }
  throw new Error(detail);
}

export async function fetchDailyPuzzle(difficulty: Difficulty): Promise<DailyPuzzle> {
  return readJson<DailyPuzzle>(await fetch(`/api/daily/${difficulty}`));
}

export async function fetchStarterRuleset(): Promise<Ruleset> {
  return readJson<Ruleset>(await fetch("/api/ruleset/default"));
}

export async function fetchCatalog(): Promise<Catalog> {
  return readJson<Catalog>(await fetch("/api/catalog"));
}

export async function runRuleset(ruleset: Ruleset, daily: DailyPuzzle | null): Promise<RunResult> {
  const response = await fetch("/api/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ruleset,
      day: daily?.day,
      difficulty: daily?.difficulty,
    }),
  });
  return readJson<RunResult>(response);
}
