import type { Catalog, Puzzle, Ruleset, RunResult } from "./types";

async function readJson<T>(response: Response): Promise<T> {
  if (response.ok) {
    return (await response.json()) as T;
  }
  let detail = `HTTP ${response.status}`;
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      detail = body.detail;
    }
  } catch {
    // Keep the status text when the body is not JSON.
  }
  throw new Error(detail);
}

export async function fetchPuzzle(): Promise<Puzzle> {
  return readJson<Puzzle>(await fetch("/api/puzzle"));
}

export async function fetchStarterRuleset(): Promise<Ruleset> {
  return readJson<Ruleset>(await fetch("/api/ruleset/default"));
}

export async function fetchCatalog(): Promise<Catalog> {
  return readJson<Catalog>(await fetch("/api/catalog"));
}

export async function runRuleset(ruleset: Ruleset): Promise<RunResult> {
  const response = await fetch("/api/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ruleset }),
  });
  return readJson<RunResult>(response);
}
