import { useRef, type CSSProperties } from "react";

import batterySprite from "../assets/battery.png";
import batteryLitSprite from "../assets/battery-lit.png";
import robotSprite from "../assets/robot.png";
import type { Cell, Facing, Frame, Puzzle } from "../types";

// Side facings keep the robot upright: east looks right, west is the mirrored
// sprite. North and south rotate the original right-facing sprite.
const SPRITE_TRANSFORM: Record<Facing, string> = {
  E: "none",
  W: "scaleX(-1)",
  S: "rotate(90deg)",
  N: "rotate(-90deg)",
};

// Screen art is drawn in a 640x640 viewBox. The plateau fills 96% of the
// screen, leaving a 2% safety margin on each side, so the grid lives from 0 to
// VIEW_SIZE and the HTML pieces use the same percentages as the SVG art.
const VIEW_SIZE = 640;
const VIEW_MARGIN = 0.02;
const VIEW_SCALE = 1 - VIEW_MARGIN * 2;
const VIEW_OFFSET = VIEW_SIZE * VIEW_MARGIN;
const GRID_ORIGIN = 0;
const GRID_SIZE = 640;
const GRID_LINE = 4.6;
const GRID_COLOR = "#83ceca";
const RELIEF_BG = "#003f48";
const RELIEF_LINE = "#007578";
const WIRE_WIDTH = 7;
const WALL_OUTLINE = 8;

// Relief tracing of assets/relief.png (425x412): seven separate curves with a
// single uniform stroke each, projected over the 640x640 screen without
// distortion and centred horizontally.
const RELIEF_TRANSFORM = "translate(-10.1 0) scale(1.5534)";
const RELIEF: string[] = [
  "M 264.0 413.0 C 263.5 411.3 262.9 407.1 260.8 403.1 C 258.6 399.0 261.2 399.3 251.3 388.7 C 241.5 378.1 214.6 349.4 201.6 339.4 C 188.5 329.3 183.3 331.4 173.0 328.4 C 162.7 325.4 153.8 323.4 140.0 321.3 C 126.2 319.1 102.5 317.7 90.4 315.6 C 78.4 313.4 73.7 311.1 67.8 308.5 C 61.9 305.9 59.1 303.6 55.0 299.9 C 50.9 296.1 46.1 290.4 43.1 286.1 C 40.1 281.7 38.6 278.6 37.2 273.9 C 35.7 269.2 34.0 266.4 34.3 258.0 C 34.7 249.6 37.4 232.1 39.4 223.5 C 41.4 214.8 43.8 211.1 46.3 206.1 C 48.9 201.2 49.0 200.4 54.6 193.7 C 60.1 186.9 72.5 172.6 79.6 165.7 C 86.7 158.8 89.7 157.1 97.1 152.4 C 104.5 147.7 116.7 143.4 124.0 137.5 C 131.3 131.6 136.7 123.2 140.8 117.1 C 144.8 110.9 147.2 109.2 148.5 100.5 C 149.8 91.8 147.2 73.4 148.3 65.0 C 149.4 56.6 152.9 53.5 155.1 49.9 C 157.4 46.3 153.7 48.3 162.0 43.4 C 170.3 38.5 195.5 26.2 204.7 20.6 C 213.9 15.1 214.3 13.5 217.2 10.1 C 220.1 6.6 221.2 1.7 222.0 0.0",
  "M 420.0 250.0 C 413.4 248.8 391.2 245.3 380.4 242.6 C 369.7 239.9 362.6 236.7 355.5 233.7 C 348.5 230.6 342.6 227.2 338.3 224.4 C 334.0 221.6 332.3 220.0 329.7 217.0 C 327.0 214.0 327.7 218.7 322.4 206.6 C 317.2 194.4 303.5 156.8 297.9 144.2 C 292.4 131.7 292.8 134.8 289.1 131.2 C 285.4 127.7 284.7 126.2 275.7 123.0 C 266.7 119.8 245.2 115.0 235.1 111.9 C 225.0 108.7 221.5 107.2 215.1 104.0 C 208.6 100.8 201.7 96.7 196.4 92.8 C 191.2 88.8 186.4 83.9 183.7 80.1 C 180.9 76.3 179.8 73.8 179.8 70.0 C 179.7 66.2 180.5 61.4 183.2 57.4 C 185.9 53.5 189.6 50.0 196.0 46.5 C 202.4 43.0 215.3 39.3 221.5 36.3 C 227.7 33.3 230.3 31.3 233.1 28.6 C 236.0 25.8 237.2 24.7 238.8 19.9 C 240.5 15.1 242.3 3.3 243.0 0.0",
  "M 0.0 218.0 C 1.1 216.4 1.8 218.2 6.5 208.2 C 11.2 198.3 22.3 169.2 28.3 158.2 C 34.2 147.2 37.0 147.0 42.4 142.2 C 47.7 137.3 50.4 133.0 60.3 129.0 C 70.2 125.1 93.4 121.0 101.7 118.6 C 110.0 116.2 107.7 116.4 110.4 114.5 C 113.0 112.7 114.7 112.3 117.7 107.6 C 120.8 102.8 125.8 95.9 128.5 85.9 C 131.2 75.8 132.2 56.2 134.0 47.2 C 135.8 38.2 137.8 35.6 139.5 31.8 C 141.2 28.0 140.7 28.4 144.4 24.6 C 148.1 20.7 158.0 12.7 161.8 8.6 C 165.6 4.5 166.1 1.4 167.0 0.0",
  "M 426.0 348.0 C 416.3 343.7 382.4 328.3 368.1 322.3 C 353.7 316.4 348.6 314.4 339.9 312.4 C 331.3 310.3 321.8 309.7 316.0 310.2 C 310.2 310.7 307.0 313.5 304.9 315.3 C 302.9 317.1 303.4 318.4 303.6 320.9 C 303.9 323.5 304.2 325.9 306.4 330.6 C 308.7 335.3 304.5 335.5 317.2 349.2 C 330.0 362.9 372.0 402.4 383.0 413.0",
  "M 212.0 413.0 C 207.7 408.6 195.9 393.2 185.9 386.3 C 176.0 379.4 162.0 374.3 152.5 371.4 C 143.0 368.5 142.3 368.6 129.0 369.0 C 115.7 369.4 85.8 373.2 73.0 373.9 C 60.2 374.7 59.8 374.6 52.0 373.7 C 44.2 372.8 35.0 371.7 26.3 368.6 C 17.6 365.4 4.4 357.3 0.0 355.0",
  "M 304.0 0.0 C 302.7 7.8 297.6 37.7 296.5 47.0 C 295.4 56.3 296.7 53.4 297.3 55.7 C 297.9 58.0 297.9 58.9 300.2 60.8 C 302.5 62.7 303.5 64.7 311.1 66.9 C 318.7 69.1 333.2 70.9 345.7 74.1 C 358.1 77.4 376.7 82.5 385.8 86.5 C 394.8 90.5 393.4 90.7 400.1 98.1 C 406.8 105.5 421.7 125.5 426.0 131.0",
  "M 138.0 0.0 C 136.1 3.1 131.0 13.7 126.9 18.5 C 122.7 23.3 119.9 25.4 113.3 28.6 C 106.8 31.8 98.2 35.0 87.7 37.8 C 77.1 40.5 64.7 39.6 50.1 45.1 C 35.5 50.7 8.4 66.7 0.0 71.0",
];

function toKey([x, y]: Cell): string {
  return `${x},${y}`;
}

function gridMetrics(count: number) {
  const tile = (GRID_SIZE - (count + 1) * GRID_LINE) / count;
  const step = tile + GRID_LINE;
  const lines = Array.from({ length: count + 1 }, (_, index) => GRID_ORIGIN + index * step);
  return { count, tile, step, lines };
}

type Grid = ReturnType<typeof gridMetrics>;

function cellCenter([x, y]: Cell, cols: Grid, rows: Grid): [number, number] {
  return [
    GRID_ORIGIN + GRID_LINE + x * cols.step + cols.tile / 2,
    GRID_ORIGIN + GRID_LINE + y * rows.step + rows.tile / 2,
  ];
}

function wallShapes(walls: Cell[], cols: Grid, rows: Grid) {
  const keys = new Set(walls.map(toKey));
  const half = GRID_LINE / 2;
  const fills: { x: number; y: number; width: number; height: number }[] = [];
  const outline: string[] = [];
  for (const [x, y] of walls) {
    const left = GRID_ORIGIN + GRID_LINE + x * cols.step;
    const top = GRID_ORIGIN + GRID_LINE + y * rows.step;
    const right = left + cols.tile;
    const bottom = top + rows.tile;
    // Adjacent walls grow over the grid line that separates them so they merge.
    fills.push({ x: left - half, y: top - half, width: cols.tile + GRID_LINE, height: rows.tile + GRID_LINE });
    if (!keys.has(`${x + 1},${y}`)) {
      outline.push(`M ${right + half} ${top - half} V ${bottom + half}`);
    }
    if (!keys.has(`${x - 1},${y}`)) {
      outline.push(`M ${left - half} ${top - half} V ${bottom + half}`);
    }
    if (!keys.has(`${x},${y - 1}`)) {
      outline.push(`M ${left - half} ${top - half} H ${right + half}`);
    }
    if (!keys.has(`${x},${y + 1}`)) {
      outline.push(`M ${left - half} ${bottom + half} H ${right + half}`);
    }
  }
  return { fills, outline: outline.join(" ") };
}

function seededRandom(seed: number) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

type Point = [number, number];

const DIRECTIONS: Point[] = [
  [1, 0],
  [0, 1],
  [-1, 0],
  [0, -1],
];

function shuffle<T>(items: T[], rand: () => number): T[] {
  const copy = items.slice();
  for (let i = copy.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rand() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

// A wire walks from cell center to cell center along the grid, then leaves the
// board straight along its last direction. It goes straight for a few cells,
// turns once at a cell center, and goes straight again to the edge. At both
// choices it heads inward toward the board center about 20% of the time and
// outward otherwise, prefers stepping into a wall cell (walls are the
// preferred route), and never goes back. Points that stay aligned are merged,
// so the wire is made of straight segments with right angles.
function wirePath(
  puzzle: Puzzle,
  target: Cell,
  startDir: Point,
  walls: Set<string>,
  cols: Grid,
  rows: Grid,
  rand: () => number,
): string {
  const inside = ([x, y]: Cell) => x >= 0 && y >= 0 && x < puzzle.width && y < puzzle.height;
  const centerX = (puzzle.width - 1) / 2;
  const centerY = (puzzle.height - 1) / 2;
  const points: Point[] = [cellCenter(target, cols, rows)];
  const visited = new Set<string>([toKey(target)]);
  type Move = { dir: Point; cell: Cell };
  const pick = (moves: Move[], from: Cell): Move => {
    const inward = moves.filter(({ dir }) => dir[0] * (from[0] - centerX) + dir[1] * (from[1] - centerY) < 0);
    const outward = moves.filter(({ dir }) => dir[0] * (from[0] - centerX) + dir[1] * (from[1] - centerY) >= 0);
    const toInside = rand() < 0.2;
    const mood = toInside && inward.length > 0 ? inward : outward.length > 0 ? outward : inward;
    const walled = mood.filter(({ cell }) => walls.has(toKey(cell)));
    const pool = walled.length > 0 ? walled : mood;
    return pool[Math.floor(rand() * pool.length)];
  };
  const turnAt = 1 + Math.floor(rand() * 3);
  const maxSteps = Math.max(6, Math.min(puzzle.width, puzzle.height) + 2);
  let dir = startDir;
  let cell = target;
  let straight = 0;
  let turned = false;
  for (let step = 0; step < maxSteps; step += 1) {
    let next: Cell = [cell[0] + dir[0], cell[1] + dir[1]];
    if (!inside(next)) {
      break;
    }
    if (!turned && straight >= turnAt) {
      const sides: Move[] = DIRECTIONS.filter(([dx, dy]) => dx * dir[0] + dy * dir[1] === 0)
        .map((side): Move => ({ dir: side, cell: [cell[0] + side[0], cell[1] + side[1]] }))
        .filter(({ cell: sideCell }) => inside(sideCell) && !visited.has(toKey(sideCell)));
      if (sides.length === 0) {
        break;
      }
      const move = pick(sides, cell);
      dir = move.dir;
      next = move.cell;
      turned = true;
    } else if (!walls.has(toKey(next))) {
      const sideWalls: Move[] = DIRECTIONS.filter(([dx, dy]) => dx * dir[0] + dy * dir[1] === 0)
        .map((side): Move => ({ dir: side, cell: [cell[0] + side[0], cell[1] + side[1]] }))
        .filter(({ cell: sideCell }) => inside(sideCell) && walls.has(toKey(sideCell)) && !visited.has(toKey(sideCell)));
      if (sideWalls.length > 0) {
        const move = pick(sideWalls, cell);
        dir = move.dir;
        next = move.cell;
        turned = true;
      }
    }
    cell = next;
    visited.add(toKey(cell));
    straight += 1;
    points.push(cellCenter(cell, cols, rows));
  }
  const [endX, endY] = cellCenter(cell, cols, rows);
  if (dir[0] > 0) {
    points.push([VIEW_SIZE, endY]);
  } else if (dir[0] < 0) {
    points.push([0, endY]);
  } else if (dir[1] > 0) {
    points.push([endX, VIEW_SIZE]);
  } else {
    points.push([endX, 0]);
  }
  const corners: Point[] = [points[0]];
  for (let i = 1; i < points.length - 1; i += 1) {
    const a = corners[corners.length - 1];
    const b = points[i];
    const c = points[i + 1];
    const cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
    if (Math.abs(cross) > 1e-6) {
      corners.push(b);
    }
  }
  corners.push(points[points.length - 1]);
  return corners
    .map(([x, y], index) => `${index === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`)
    .join(" ");
}

// Energy wires leave a powered target as two (sometimes three) angular routes
// toward the board edges. 20% of them head inward, the rest outward. The seed
// only depends on the target cell, so a wire keeps the same shape and only
// plays its draw-in once when it mounts.
function wirePaths(puzzle: Puzzle, boxes: Set<string>, cols: Grid, rows: Grid): { key: string; d: string }[] {
  const wires: { key: string; d: string }[] = [];
  const walls = new Set(puzzle.walls.map(toKey));
  const centerX = (puzzle.width - 1) / 2;
  const centerY = (puzzle.height - 1) / 2;
  for (const target of puzzle.targets) {
    const key = toKey(target);
    if (!boxes.has(key)) {
      continue;
    }
    const rand = seededRandom(((target[0] + 1) * 374761393 + (target[1] + 1) * 668265263) >>> 0);
    const count = rand() < 0.35 ? 3 : 2;
    const away = (dir: Point) => dir[0] * (target[0] - centerX) + dir[1] * (target[1] - centerY);
    const outward = shuffle(
      DIRECTIONS.filter((dir) => away(dir) >= 0),
      rand,
    );
    const inward = shuffle(
      DIRECTIONS.filter((dir) => away(dir) < 0),
      rand,
    );
    const picked = new Set<Point>();
    for (let route = 0; route < count; route += 1) {
      const toInside = inward.length > 0 && rand() < 0.2;
      const primary = toInside ? inward : outward.length > 0 ? outward : inward;
      const secondary = toInside ? outward : inward;
      const pool = primary.some((dir) => !picked.has(dir)) ? primary : secondary.length > 0 ? secondary : primary;
      const fresh = pool.filter((dir) => !picked.has(dir));
      const candidates = fresh.length > 0 ? fresh : pool;
      const dir = candidates[Math.floor(rand() * candidates.length)];
      picked.add(dir);
      wires.push({ key: `${key}-${route}`, d: wirePath(puzzle, target, dir, walls, cols, rows, rand) });
    }
  }
  return wires;
}

// The lit target and its wires pulse toward a slightly lighter and more
// saturated version of the chosen target colour.
function pulseColors(hex: string) {
  const channel = (start: number) => parseInt(hex.slice(start, start + 2), 16) / 255;
  const r = channel(1);
  const g = channel(3);
  const b = channel(5);
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const l = (max + min) / 2;
  const delta = max - min;
  const s = delta === 0 ? 0 : delta / (1 - Math.abs(2 * l - 1));
  let h = 0;
  if (delta !== 0) {
    if (max === r) h = ((g - b) / delta) % 6;
    else if (max === g) h = (b - r) / delta + 2;
    else h = (r - g) / delta + 4;
    h *= 60;
    if (h < 0) h += 360;
  }
  const peakS = Math.min(1, s + 0.15);
  const peakL = Math.min(1, l + 0.07);
  const c = (1 - Math.abs(2 * peakL - 1)) * peakS;
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
  const m = peakL - c / 2;
  let rgb: [number, number, number];
  if (h < 60) rgb = [c, x, 0];
  else if (h < 120) rgb = [x, c, 0];
  else if (h < 180) rgb = [0, c, x];
  else if (h < 240) rgb = [0, x, c];
  else if (h < 300) rgb = [x, 0, c];
  else rgb = [c, 0, x];
  const bytes = rgb.map((value) => Math.round((value + m) * 255));
  const peak = `#${bytes.map((value) => value.toString(16).padStart(2, "0")).join("")}`;
  return { base: hex, peak, glow: `rgba(${bytes[0]}, ${bytes[1]}, ${bytes[2]}, 0.8)` };
}

type ArtProps = {
  puzzle: Puzzle;
  boxes: Set<string>;
  cols: Grid;
  rows: Grid;
  targetColor: string;
};

function ScreenArt({ puzzle, boxes, cols, rows, targetColor }: ArtProps) {
  const walls = wallShapes(puzzle.walls, cols, rows);
  const wires = wirePaths(puzzle, boxes, cols, rows);
  const viewTransform = `translate(${VIEW_OFFSET} ${VIEW_OFFSET}) scale(${VIEW_SCALE})`;

  return (
    <svg
      className="screen-art"
      viewBox={`0 0 ${VIEW_SIZE} ${VIEW_SIZE}`}
      preserveAspectRatio="xMidYMid meet"
      aria-hidden="true"
      focusable="false"
    >
      <rect width={VIEW_SIZE} height={VIEW_SIZE} fill={RELIEF_BG} />

      <g transform={viewTransform}>
        <g transform={RELIEF_TRANSFORM} fill="none" stroke={RELIEF_LINE} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
          {RELIEF.map((d, index) => (
            <path key={index} d={d} />
          ))}
        </g>

        <g className="grid-lines" fill={GRID_COLOR}>
          {cols.lines.map((x, index) => (
            <rect key={`col-${index}`} x={x} y={GRID_ORIGIN} width={GRID_LINE} height={GRID_SIZE} />
          ))}
          {rows.lines.map((y, index) => (
            <rect key={`row-${index}`} x={GRID_ORIGIN} y={y} width={GRID_SIZE} height={GRID_LINE} />
          ))}
        </g>

        <g>
          {puzzle.targets.map(([x, y]) => (
            <rect
              key={`target-${x},${y}`}
              className={boxes.has(`${x},${y}`) ? "target-lit" : undefined}
              x={GRID_ORIGIN + GRID_LINE + x * cols.step}
              y={GRID_ORIGIN + GRID_LINE + y * rows.step}
              width={cols.tile}
              height={rows.tile}
              fill={targetColor}
            />
          ))}
        </g>

        <g className="wall-fill">
          {walls.fills.map((rect, index) => (
            <rect key={`wall-${index}`} x={rect.x} y={rect.y} width={rect.width} height={rect.height} />
          ))}
        </g>
        <path
          className="wall-outline"
          d={walls.outline}
          fill="none"
          stroke={GRID_COLOR}
          strokeWidth={WALL_OUTLINE}
          strokeLinecap="square"
        />

        {wires.length > 0 && (
          <g className="wires" fill="none" stroke={targetColor} strokeWidth={WIRE_WIDTH} strokeLinecap="butt" strokeLinejoin="miter">
            {wires.map(({ key, d }) => (
              <path key={key} className="wire" pathLength={1} d={d} />
            ))}
          </g>
        )}

      </g>
    </svg>
  );
}

type TrackedBox = { id: number; pos: Cell };

type BoxTrack = {
  puzzleId: string;
  nextId: number;
  boxes: TrackedBox[];
};

// Boxes animate between cells, so each one needs a stable key while it moves.
// A box moves at most one orthogonal cell per tick, so each previous box is
// paired with a current box at Manhattan distance 1 or less; when several
// pairings are possible, the one that keeps the most boxes in place wins.
// That makes a pushed chain slide every box by one cell, while boxes that stay
// never swap keys. Unpaired boxes get a fresh id and pop in without a slide
// (a reset also snaps, see `snap`).
function trackBoxes(track: BoxTrack, puzzleId: string, cells: Cell[], snap: boolean): TrackedBox[] {
  if (snap || track.puzzleId !== puzzleId) {
    track.puzzleId = puzzleId;
    track.nextId = 0;
    track.boxes = cells.map((pos) => ({ id: (track.nextId += 1), pos }));
    return track.boxes;
  }
  const prev = track.boxes;
  const distance = (box: TrackedBox, cell: Cell) =>
    Math.abs(box.pos[0] - cell[0]) + Math.abs(box.pos[1] - cell[1]);
  const options = prev.map((box) =>
    cells
      .map((cell, cellIndex) => ({ cellIndex, gap: distance(box, cell) }))
      .filter((option) => option.gap <= 1)
      .sort((a, b) => a.gap - b.gap)
      .map((option) => option.cellIndex),
  );
  const cellKeys = new Set(cells.map(toKey));
  const maxStays = prev.filter((box) => cellKeys.has(toKey(box.pos))).length;
  const picked = new Array<number>(prev.length).fill(-1);
  const usedCells = new Array<boolean>(cells.length).fill(false);
  let best: number[] | null = null;
  let bestStays = -1;
  const search = (prevIndex: number, stays: number) => {
    if (bestStays === maxStays) {
      return;
    }
    if (prevIndex === prev.length) {
      if (stays > bestStays) {
        bestStays = stays;
        best = picked.slice();
      }
      return;
    }
    for (const cellIndex of options[prevIndex]) {
      if (usedCells[cellIndex]) {
        continue;
      }
      usedCells[cellIndex] = true;
      picked[prevIndex] = cellIndex;
      search(prevIndex + 1, stays + (distance(prev[prevIndex], cells[cellIndex]) === 0 ? 1 : 0));
      usedCells[cellIndex] = false;
      picked[prevIndex] = -1;
    }
  };
  search(0, 0);
  const prevOfCell = new Array<number>(cells.length).fill(-1);
  if (best) {
    (best as number[]).forEach((cellIndex, prevIndex) => {
      prevOfCell[cellIndex] = prevIndex;
    });
  }
  const next: TrackedBox[] = cells.map((pos, cellIndex) => {
    const prevIndex = prevOfCell[cellIndex];
    const id = prevIndex === -1 ? (track.nextId += 1) : prev[prevIndex].id;
    return { id, pos };
  });
  track.boxes = next;
  return next;
}

type Props = {
  puzzle: Puzzle;
  frame: Frame | null;
  crt: boolean;
  tintBoxes: boolean;
  targetColor: string;
};

export function Board({ puzzle, frame, crt, tintBoxes, targetColor }: Props) {
  const robot = frame?.robot ?? puzzle.robot;
  const facing = frame?.facing ?? puzzle.facing;
  const boxes = frame?.boxes ?? puzzle.boxes;
  const boxSet = new Set(boxes.map(toKey));
  const targetKeys = new Set(puzzle.targets.map(toKey));
  const pulse = pulseColors(targetColor);
  const screenStyle = {
    "--target-base": pulse.base,
    "--target-peak": pulse.peak,
    "--target-glow": pulse.glow,
  } as CSSProperties;
  const cols = gridMetrics(puzzle.width);
  const rows = gridMetrics(puzzle.height);

  const snap = frame === null;
  const boxTrack = useRef<BoxTrack>({ puzzleId: "", nextId: 0, boxes: [] });
  const trackedBoxes = trackBoxes(boxTrack.current, puzzle.id, boxes, snap);

  const tilePercent = (cols.tile / VIEW_SIZE) * 100;
  const slotStyle = (cell: Cell): CSSProperties => {
    const [cx, cy] = cellCenter(cell, cols, rows);
    return {
      left: `${(cx / VIEW_SIZE) * 100}%`,
      top: `${(cy / VIEW_SIZE) * 100}%`,
      width: `${tilePercent}%`,
    };
  };

  return (
    <div className="screen" style={screenStyle}>
      <ScreenArt puzzle={puzzle} boxes={boxSet} cols={cols} rows={rows} targetColor={targetColor} />

      <div className={snap ? "pieces snap" : "pieces"} key={puzzle.id}>
        {trackedBoxes.map(({ id, pos }) => {
          const onTarget = targetKeys.has(toKey(pos));
          return (
            <div key={`box-${id}`} className="piece-slot" style={slotStyle(pos)}>
              <span className="box-stack">
                <img
                  className="piece box"
                  src={batterySprite}
                  alt={onTarget ? "Box on target" : "Box"}
                  draggable={false}
                />
                <img
                  className={onTarget && tintBoxes ? "piece box box-lit lit" : "piece box box-lit"}
                  src={batteryLitSprite}
                  alt=""
                  aria-hidden="true"
                  draggable={false}
                />
              </span>
            </div>
          );
        })}
        <div className="piece-slot" style={slotStyle(robot)}>
          <img
            className="piece robot"
            src={robotSprite}
            alt="Robot"
            draggable={false}
            style={{ transform: SPRITE_TRANSFORM[facing] }}
          />
        </div>
      </div>

      {crt && (
        <div className="crt crt-cartoon" aria-hidden="true">
          <div className="crt-bands" />
          <div className="crt-sweep crt-sweep-soft" />
          <div className="crt-vignette" />
        </div>
      )}
    </div>
  );
}
