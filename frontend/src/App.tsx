import { useEffect, useRef, useState } from "react";

import "./App.css";
import batterySprite from "./assets/battery.png";
import robotSprite from "./assets/robot.png";
import { fetchCatalog, fetchDailyPuzzle, fetchStarterRuleset, runRuleset } from "./api";
import { Board } from "./components/Board";
import { RulesEditor } from "./components/RulesEditor";
import { playSound, type SoundName } from "./sound";
import type { Catalog, DailyPuzzle, Difficulty, Frame, Rule, Ruleset, RunResult } from "./types";

const TICK_DELAY_MS = 320;

const TARGET_COLORS = {
  olive: {
    label: "Green (base)",
    value: "#858713",
    peak: "#a6b40a",
    glow: "rgba(166, 180, 10, 0.8)",
  },
  box: {
    label: "Box orange",
    value: "#edaa52",
    peak: "#fcbb67",
    glow: "rgba(252, 187, 103, 0.8)",
  },
} as const;

type TargetColorName = keyof typeof TARGET_COLORS;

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
  const [crt, setCrt] = useState(true);
  const [tintBoxes, setTintBoxes] = useState(true);
  const [targetColorName, setTargetColorName] = useState<TargetColorName>("olive");
  const target = TARGET_COLORS[targetColorName];
  const targetColor = target.value;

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

  const prevFrameRef = useRef<Frame | null>(null);
  const prevResultRef = useRef<RunResult | null>(null);
  const wonPlayedRef = useRef(false);
  const timersRef = useRef<number[]>([]);
  const targetScheduledRef = useRef(false);

  function clearScheduledSounds() {
    timersRef.current.forEach((timer) => window.clearTimeout(timer));
    timersRef.current = [];
  }

  function scheduleSound(name: SoundName, delay: number) {
    const timer = window.setTimeout(() => {
      timersRef.current = timersRef.current.filter((id) => id !== timer);
      playSound(name);
    }, delay);
    timersRef.current.push(timer);
  }

  useEffect(() => () => clearScheduledSounds(), []);

  useEffect(() => {
    if (result !== prevResultRef.current) {
      prevResultRef.current = result;
      prevFrameRef.current = result?.frames[0] ?? null;
      wonPlayedRef.current = false;
      targetScheduledRef.current = false;
      clearScheduledSounds();
    }
    const prev = prevFrameRef.current;
    prevFrameRef.current = frame;
    if (!frame || !prev || !puzzle || result === null) {
      return;
    }
    const pushed =
      frame.boxes.length !== prev.boxes.length ||
      frame.boxes.some((cell, index) => cell[0] !== prev.boxes[index][0] || cell[1] !== prev.boxes[index][1]);
    const moved =
      frame.robot[0] !== prev.robot[0] || frame.robot[1] !== prev.robot[1] || frame.facing !== prev.facing;
    targetScheduledRef.current = false;
    if (pushed) {
      playSound("push");
      const targets = new Set(puzzle.targets.map(([x, y]) => `${x},${y}`));
      const onTarget = (cells: [number, number][]) => cells.filter(([x, y]) => targets.has(`${x},${y}`)).length;
      if (onTarget(frame.boxes) > onTarget(prev.boxes)) {
        // The mint box and its pop start after the 240ms slide.
        targetScheduledRef.current = true;
        scheduleSound("target", 240);
      }
    } else if (moved) {
      playSound("step");
    } else if (frame.action === "move") {
      playSound("bump");
    }
  }, [frame, result, puzzle]);

  useEffect(() => {
    if (!result || !finished || result.status !== "won" || wonPlayedRef.current) {
      return;
    }
    wonPlayedRef.current = true;
    // Wait for the last slide, and let the 1.5s power-up sound play before the win chime.
    scheduleSound("win", targetScheduledRef.current ? 900 : 240);
  }, [result, finished]);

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
    playSound("click");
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
    playSound("click");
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
    playSound("click");
    setResult(null);
    setFrameIndex(0);
    setPlaying(false);
    setError(null);
  }

  function loadStarterRules() {
    if (starterRules.length > 0) {
      playSound("click");
      changeRules(starterRules);
    }
  }

  function loadSolutionRules() {
    if (puzzle?.solution_ruleset) {
      playSound("click");
      changeRules(puzzle.solution_ruleset.rules);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Ruledriven Sokoban</h1>
        <div className="header-controls">
          <label className="crt-toggle">
            <input type="checkbox" checked={crt} onChange={(event) => setCrt(event.target.checked)} />
            CRT
          </label>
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
        </div>
      </header>

      {puzzle && catalog && !loading ? (
        <main className="layout">
          <section className="panel">
            <div className="board-wrap">
              <Board puzzle={puzzle} frame={frame} crt={crt} tintBoxes={tintBoxes} target={target} />
            </div>

            <ul className="legend">
              <li>
                <img className="swatch swatch-robot" src={robotSprite} alt="" /> Robot
              </li>
              <li>
                <img className="swatch swatch-box" src={batterySprite} alt="" /> Box
              </li>
              <li>
                <span className="swatch swatch-target" style={{ background: targetColor }} /> Target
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
                <input
                  type="checkbox"
                  checked={tintBoxes}
                  onChange={(event) => setTintBoxes(event.target.checked)}
                />
                Tint boxes on target
              </label>
              <label className="dev-field">
                Target colour
                <select
                  value={targetColorName}
                  onChange={(event) => setTargetColorName(event.target.value as TargetColorName)}
                >
                  <option value="olive">{TARGET_COLORS.olive.label}</option>
                  <option value="box">{TARGET_COLORS.box.label}</option>
                </select>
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
