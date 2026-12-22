import { useEffect, useState } from "react";

import "./App.css";
import boxSprite from "./assets/box.png";
import robotSprite from "./assets/robot.png";
import { fetchCatalog, fetchDailyPuzzle, fetchStarterRuleset, runRuleset } from "./api";
import { Board, type CrtMode, type WireStyle } from "./components/Board";
import { RulesEditor } from "./components/RulesEditor";
import type { Catalog, DailyPuzzle, Difficulty, Rule, Ruleset, RunResult } from "./types";

const TICK_DELAY_MS = 320;

function messageOf(caught: unknown): string {
  return caught instanceof Error ? caught.message : "The run failed.";
}

export default function App() {
  const [puzzle, setPuzzle] = useState<DailyPuzzle | null>(null);
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [starterRules, setStarterRules] = useState<Rule[]>([]);
  const [rules, setRules] = useState<Rule[]>([]);
  const [result, setResult] = useState<RunResult | null>(null);
  const [frameIndex, setFrameIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [difficulty, setDifficulty] = useState<Difficulty>("easy");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [crtMode, setCrtMode] = useState<CrtMode>("cartoon");
  const [wireStyle, setWireStyle] = useState<WireStyle>("pulse");
  const [gridOpacity, setGridOpacity] = useState(0.3);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchDailyPuzzle("easy"), fetchStarterRuleset(), fetchCatalog()])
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
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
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

  async function changeDifficulty(next: Difficulty) {
    if (next === difficulty) {
      return;
    }
    setDifficulty(next);
    if (starterRules.length > 0) {
      setRules(starterRules);
    }
    setLoading(true);
    setError(null);
    setResult(null);
    setFrameIndex(0);
    setPlaying(false);
    try {
      setPuzzle(await fetchDailyPuzzle(next));
    } catch (caught) {
      setPuzzle(null);
      setError(messageOf(caught));
    } finally {
      setLoading(false);
    }
  }

  async function playFromStart() {
    if (!puzzle) {
      return;
    }
    setError(null);
    try {
      const run = await runRuleset(currentRuleset(), puzzle);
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
    if (playing || !puzzle) {
      return;
    }
    setError(null);
    try {
      if (!result) {
        const run = await runRuleset(currentRuleset(), puzzle);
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

  function loadSolutionRules() {
    if (puzzle?.solution_ruleset) {
      changeRules(puzzle.solution_ruleset.rules);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Ruledriven Sokoban</h1>
        <label className="difficulty">
          Difficulty
          <select
            value={difficulty}
            onChange={(event) => void changeDifficulty(event.target.value as Difficulty)}
            disabled={loading}
          >
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
        </label>
      </header>

      {puzzle && catalog && !loading ? (
        <main className="layout">
          <section className="panel">
            <div className="board-wrap">
              <Board puzzle={puzzle} frame={frame} crtMode={crtMode} wireStyle={wireStyle} gridOpacity={gridOpacity} />
            </div>

            <ul className="legend">
              <li>
                <img className="swatch swatch-robot" src={robotSprite} alt="" /> Robot
              </li>
              <li>
                <img className="swatch swatch-box" src={boxSprite} alt="" /> Box
              </li>
              <li>
                <span className="swatch swatch-target" /> Target
              </li>
            </ul>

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
          </section>

          <section className="panel">
            <div className="panel-head">
              <h2>Rules</h2>
              <div className="panel-actions">
                <button
                  type="button"
                  className="ghost"
                  onClick={loadSolutionRules}
                  disabled={!puzzle.solution_ruleset}
                >
                  Solution
                </button>
                <button type="button" className="ghost" onClick={loadStarterRules} disabled={starterRules.length === 0}>
                  Defaults
                </button>
              </div>
            </div>
            <RulesEditor
              rules={rules}
              catalog={catalog}
              activeIndex={frame?.rule_index ?? null}
              onChange={changeRules}
            />
          </section>

          <section className="panel dev-panel">
            <h2>Dev</h2>
            <div className="dev-controls">
              <label className="dev-field">
                CRT
                <select value={crtMode} onChange={(event) => setCrtMode(event.target.value as CrtMode)}>
                  <option value="cartoon">Cartoon</option>
                  <option value="realistic">Realistic</option>
                  <option value="off">Off</option>
                </select>
              </label>
              <label className="dev-field">
                Wire
                <select value={wireStyle} onChange={(event) => setWireStyle(event.target.value as WireStyle)}>
                  <option value="pulse">Pulse</option>
                  <option value="flux">Flux</option>
                  <option value="spark">Spark</option>
                </select>
              </label>
              <label className="dev-field">
                Grid opacity
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={gridOpacity}
                  onChange={(event) => setGridOpacity(Number(event.target.value))}
                />
              </label>
            </div>
          </section>
        </main>
      ) : (
        <p className="loading">{error ?? "Loading the puzzle…"}</p>
      )}

    </div>
  );
}
