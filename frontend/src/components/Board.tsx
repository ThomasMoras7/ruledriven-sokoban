import type { CSSProperties } from "react";

import boxSprite from "../assets/box.png";
import boxLitSprite from "../assets/box-lit.png";
import robotSprite from "../assets/robot.png";
import type { Cell, Facing, Frame, Puzzle } from "../types";

const SPRITE_ROTATION: Record<Facing, number> = { E: 0, S: 90, W: 180, N: -90 };

// Screen art is drawn in a 640x640 viewBox. The grid lives in the square from
// GRID_ORIGIN to GRID_ORIGIN + GRID_SIZE. The plateau CSS variables are derived
// from these constants so the HTML cells stay aligned with the SVG art.
const VIEW_SIZE = 640;
const GRID_ORIGIN = 86;
const GRID_SIZE = 468;
const GRID_LINE = 4.6;
const TARGET_SCALE = 0.94;
const WALL_RADIUS = 3;
const GRID_CONTENT = GRID_SIZE - 2 * GRID_LINE;

const WAVES = [
  "M -12 118 C 64 30 138 150 226 92 C 298 44 346 130 426 110 C 506 90 548 26 652 44",
  "M 92 -12 C 124 70 58 158 108 242 C 158 324 252 292 262 374 C 272 452 188 470 212 562 C 224 612 258 640 250 652",
  "M 618 -12 C 562 62 470 72 472 152 C 474 232 562 242 550 322 C 542 392 452 364 462 442 C 470 512 562 502 571 580 C 575 610 562 640 546 652",
  "M -12 302 C 62 260 152 332 232 302 C 312 272 362 202 444 232 C 522 262 590 332 652 302",
  "M -12 482 C 68 432 122 522 202 502 C 282 482 332 562 420 542 C 500 524 522 452 600 472 C 628 480 642 502 652 522",
  "M -12 592 C 62 562 122 624 212 602 C 302 582 352 638 432 622 C 502 608 544 562 652 582",
];

function toKey([x, y]: Cell): string {
  return `${x},${y}`;
}

function gridMetrics(count: number) {
  const tile = (GRID_SIZE - (count + 1) * GRID_LINE) / count;
  const step = tile + GRID_LINE;
  const lines = Array.from({ length: count + 1 }, (_, index) => GRID_ORIGIN + index * step);
  return { tile, step, lines };
}

// Decorative circuit trace, laid out on grid fractions and scaled to the board.
function pipePaths(cols: number, rows: number): string[] {
  const x = (fraction: number) => GRID_ORIGIN + fraction * GRID_SIZE;
  const y = (fraction: number) => GRID_ORIGIN + fraction * GRID_SIZE;
  const edge = GRID_ORIGIN + GRID_SIZE;
  return [
    `M ${x(1.5 / cols)} ${y(0.855)} V ${y(6.5 / rows)} H ${x(5.46 / cols)} V ${edge}`,
    `M ${x(4.5 / cols)} ${y(6.5 / rows)} V ${y(3.5 / rows)} H ${edge}`,
  ];
}

type ArtProps = {
  puzzle: Puzzle;
  cols: ReturnType<typeof gridMetrics>;
  rows: ReturnType<typeof gridMetrics>;
};

function ScreenArt({ puzzle, cols, rows }: ArtProps) {
  const targetSize = cols.tile * TARGET_SCALE;
  const targetInset = (cols.tile - targetSize) / 2;
  const waveStrokes = (
    <g fill="none" strokeWidth="3" strokeLinecap="round">
      {WAVES.map((d, index) => (
        <path key={index} d={d} />
      ))}
    </g>
  );

  return (
    <svg
      className="screen-art"
      viewBox={`0 0 ${VIEW_SIZE} ${VIEW_SIZE}`}
      preserveAspectRatio="xMidYMid meet"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <pattern id="crt-outer-bg" width="16" height="25" patternUnits="userSpaceOnUse" patternTransform="translate(0 3)">
          <rect width="16" height="25" fill="#002e35" />
          <rect y="11" width="16" height="11" fill="#00262c" />
        </pattern>
        <pattern id="crt-inner-bg" width="16" height="24" patternUnits="userSpaceOnUse" patternTransform="translate(0 14)">
          <rect width="16" height="24" fill="#00454d" />
          <rect y="2" width="16" height="11" fill="#003f48" />
        </pattern>
        <pattern id="crt-target" width="16" height="24" patternUnits="userSpaceOnUse">
          <rect width="16" height="24" fill="#76851e" />
          <rect y="12" width="16" height="12" fill="#858713" />
        </pattern>
        <clipPath id="crt-outer-clip">
          <rect x="28" y="28" width="584" height="584" rx="4" />
        </clipPath>
        <clipPath id="crt-inner-clip">
          <rect x={GRID_ORIGIN} y={GRID_ORIGIN} width={GRID_SIZE} height={GRID_SIZE} />
        </clipPath>
      </defs>

      <rect width={VIEW_SIZE} height={VIEW_SIZE} fill="#030e11" />
      <rect x="28" y="28" width="584" height="584" rx="4" fill="url(#crt-outer-bg)" />

      <g clipPath="url(#crt-outer-clip)" stroke="#004b4f">
        {waveStrokes}
      </g>

      <rect x={GRID_ORIGIN} y={GRID_ORIGIN} width={GRID_SIZE} height={GRID_SIZE} fill="url(#crt-inner-bg)" />

      <g fill="#00262c">
        {puzzle.walls.map(([x, y]) => (
          <rect
            key={`wall-${x},${y}`}
            x={GRID_ORIGIN + GRID_LINE + x * cols.step}
            y={GRID_ORIGIN + GRID_LINE + y * rows.step}
            width={cols.tile}
            height={rows.tile}
            rx={WALL_RADIUS}
          />
        ))}
      </g>

      <g clipPath="url(#crt-inner-clip)" stroke="#007578">
        {waveStrokes}
      </g>

      <g fill="#13535a">
        {cols.lines.map((x, index) => (
          <rect key={`col-${index}`} x={x} y={GRID_ORIGIN} width={GRID_LINE} height={GRID_SIZE} />
        ))}
        {rows.lines.map((y, index) => (
          <rect key={`row-${index}`} x={GRID_ORIGIN} y={y} width={GRID_SIZE} height={GRID_LINE} />
        ))}
      </g>

      <g fill="none" stroke="#858713" strokeWidth="9.6" strokeLinejoin="round" strokeLinecap="butt">
        {pipePaths(puzzle.width, puzzle.height).map((d, index) => (
          <path key={index} d={d} />
        ))}
      </g>

      <g>
        {puzzle.targets.map(([x, y]) => (
          <rect
            key={`target-${x},${y}`}
            x={GRID_ORIGIN + GRID_LINE + x * cols.step + targetInset}
            y={GRID_ORIGIN + GRID_LINE + y * rows.step + targetInset}
            width={targetSize}
            height={targetSize}
            rx={targetSize * 0.06}
            fill="url(#crt-target)"
          />
        ))}
      </g>

      <rect x="23" y="23" width="594" height="594" rx="6" fill="none" stroke="#93d9d4" strokeWidth="10" />
      <rect x="81" y="81" width="478" height="478" rx="10" fill="none" stroke="#83ceca" strokeWidth="10" />
    </svg>
  );
}

type Props = {
  puzzle: Puzzle;
  frame: Frame | null;
};

export function Board({ puzzle, frame }: Props) {
  const robot = frame?.robot ?? puzzle.robot;
  const facing = frame?.facing ?? puzzle.facing;
  const robotKey = toKey(robot);
  const walls = new Set(puzzle.walls.map(toKey));
  const targetKeys = new Set(puzzle.targets.map(toKey));
  const boxes = new Set((frame?.boxes ?? puzzle.boxes).map(toKey));
  const cols = gridMetrics(puzzle.width);
  const rows = gridMetrics(puzzle.height);

  const cells = [];
  for (let y = 0; y < puzzle.height; y += 1) {
    for (let x = 0; x < puzzle.width; x += 1) {
      const key = `${x},${y}`;
      const isWall = walls.has(key);
      const onTarget = !isWall && targetKeys.has(key);
      const hasBox = !isWall && boxes.has(key);
      cells.push(
        <div key={key} className={isWall ? "cell wall" : "cell floor"}>
          {hasBox && (
            <img
              className={onTarget ? "piece box on-target" : "piece box"}
              src={onTarget ? boxLitSprite : boxSprite}
              alt={onTarget ? "Box on target" : "Box"}
              draggable={false}
            />
          )}
          {key === robotKey && (
            <img
              className="piece robot"
              src={robotSprite}
              alt="Robot"
              draggable={false}
              style={{ transform: `rotate(${SPRITE_ROTATION[facing]}deg)` }}
            />
          )}
        </div>,
      );
    }
  }

  const screenStyle = {
    "--cols": puzzle.width,
    "--rows": puzzle.height,
    "--grid-inset": `${(GRID_ORIGIN / VIEW_SIZE) * 100}%`,
    "--grid-size": `${(GRID_SIZE / VIEW_SIZE) * 100}%`,
    "--grid-pad": `${(GRID_LINE / VIEW_SIZE) * 100}%`,
    "--grid-gap": `${(GRID_LINE / GRID_CONTENT) * 100}%`,
  } as CSSProperties;

  return (
    <div className="screen" style={screenStyle}>
      <ScreenArt puzzle={puzzle} cols={cols} rows={rows} />

      <div className="board">{cells}</div>

      <div className="crt" aria-hidden="true">
        <div className="crt-scanlines" />
        <div className="crt-sweep" />
        <div className="crt-flicker" />
        <div className="crt-vignette" />
      </div>
    </div>
  );
}
