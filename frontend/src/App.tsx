import { useEffect, useState } from "react";

import "./App.css";
import { fetchCatalog, fetchPuzzle, fetchStarterRuleset, runRuleset } from "./api";
import { Board } from "./components/Board";
import { RulesEditor } from "./components/RulesEditor";
import type { Catalog, Puzzle, Rule, Ruleset, RunResult } from "./types";

const STATUS_LABEL: Record<RunResult["status"], string> = {
  won: "Solved",
  stuck: "Stuck",
  limit: "Out of time",
};

const TICK_DELAY_MS = 320;

function messageOf(caught: unknown): string {
  return caught instanceof Error ? caught.message : "The run failed.";
}

export default function App() {
  const [puzzle, setPuzzle] = useState<Puzzle | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [starterRules, setStarterRules] = useState<Rule[]>([]);
  const [rules, setRules] = useState<Rule[]>([]);
  const [result, setResult] = useState<RunResult | null>(null);
  const [frameIndex, setFrameIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchPuzzle(), fetchStarterRuleset(), fetchCatalog()])
      .then(([nextPuzzle, ruleset, nextCatalog]) => {
        if (cancelled) {
          return;
        }
        setPuzzle(nextPuzzle);
        setCatalog(nextCatalog);
        setStarterRules(ruleset.rules);
        setRules(ruleset.rules);
      })
      .catch((caught: unknown) => {
        if (!cancelled) {
          setError(messageOf(caught));
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!playing || !result) {
      return;
    }
    if (frameIndex >= result.frames.length - 1) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => setFrameIndex((index) => index + 1), TICK_DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [playing, result, frameIndex]);

  const frame = result?.frames[frameIndex] ?? null;
  const finished = result !== null && frameIndex >= result.frames.length - 1;
  const badge = !result ? "Ready" : playing ? "Running" : finished ? STATUS_LABEL[result.status] : "Paused";
  const tone = !result || !finished ? (playing ? "running" : "idle") : result.status === "won" ? "won" : "failed";

  function currentRuleset(): Ruleset {
    return { name: "Custom", version: 1, rules };
  }

  function changeRules(nextRules: Rule[]) {
    setRules(nextRules);
    setResult(null);
    setFrameIndex(0);
    setPlaying(false);
    setError(null);
  }

  async function playFromStart() {
    setError(null);
    try {
      const run = await runRuleset(currentRuleset());
      setResult(run);
      setFrameIndex(0);
      setPlaying(true);
    } catch (caught) {
      setError(messageOf(caught));
    }
  }

  function togglePlay() {
    if (playing) {
      setPlaying(false);
      return;
    }
    if (result && frameIndex < result.frames.length - 1) {
      setPlaying(true);
      return;
    }
    void playFromStart();
  }

  async function step() {
    if (playing) {
      return;
    }
    setError(null);
    try {
      if (!result) {
        const run = await runRuleset(currentRuleset());
        setResult(run);
        setFrameIndex(Math.min(1, run.frames.length - 1));
        return;
      }
      setFrameIndex((index) => Math.min(index + 1, result.frames.length - 1));
    } catch (caught) {
      setError(messageOf(caught));
    }
  }

  function reset() {
    setResult(null);
    setFrameIndex(0);
    setPlaying(false);
    setError(null);
  }

  function loadStarterRules() {
    if (starterRules.length > 0) {
      changeRules(starterRules);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Ruledriven Sokoban</h1>
          <p className="subtitle">The robot moves alone. You write the rules it obeys.</p>
        </div>
        <span className={`badge badge-${tone}`}>{badge}</span>
      </header>

      {puzzle && catalog ? (
        <main className="layout">
          <section className="panel">
            <div className="panel-head">
              <h2>{puzzle.name}</h2>
              <span className="tick">Tick {frame?.tick ?? 0}</span>
            </div>

            <div className="board-wrap">
              <Board puzzle={puzzle} frame={frame} />
            </div>

            <ul className="legend">
              <li>
                <span className="swatch robot-swatch">→</span> Robot
              </li>
              <li>
                <span className="swatch box-swatch" /> Box
              </li>
              <li>
                <span className="swatch target-swatch" /> Target
              </li>
            </ul>

            <p className="goal">Goal: push the box onto the target. The robot never thinks: it applies rule 1, then rule 2, and so on.</p>

            <div className="controls">
              <button type="button" onClick={togglePlay} disabled={puzzle === null}>
                {playing ? "Pause" : finished ? "Play again" : "Play"}
              </button>
              <button type="button" className="secondary" onClick={() => void step()} disabled={playing || puzzle === null}>
                Step
              </button>
              <button type="button" className="ghost" onClick={reset} disabled={result === null}>
                Reset
              </button>
            </div>

            {error && (
              <p className="status-line failed" role="alert">
                {error}
              </p>
            )}
            {!error && result && finished && (
              <p className={result.status === "won" ? "status-line won" : "status-line failed"}>
                {result.message}
              </p>
            )}
            {!error && (!result || !finished) && (
              <p className="status-line">Watch the robot, then change a rule to see what happens.</p>
            )}
          </section>

          <section className="panel">
            <div className="panel-head">
              <h2>Rules</h2>
              <button type="button" className="ghost" onClick={loadStarterRules} disabled={starterRules.length === 0}>
                Starter rules
              </button>
            </div>
            <p className="muted">On every tick, the robot applies the first rule that matches. The active rule is highlighted.</p>
            <RulesEditor
              rules={rules}
              catalog={catalog}
              activeIndex={frame?.rule_index ?? null}
              onChange={changeRules}
            />
          </section>
        </main>
      ) : (
        <p className="loading">{error ?? "Loading the puzzle…"}</p>
      )}

      <footer className="footer">POC: one puzzle, one ruleset, one playable proof.</footer>
    </div>
  );
}
