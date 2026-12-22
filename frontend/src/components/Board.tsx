import type { CSSProperties } from "react";

import boxSprite from "../assets/box.png";
import boxLitSprite from "../assets/box-lit.png";
import robotSprite from "../assets/robot.png";
import type { Cell, Facing, Frame, Puzzle } from "../types";

export type CrtMode = "cartoon" | "realistic" | "off";
export type WireStyle = "pulse" | "flux" | "spark";

// Side facings keep the robot upright: east looks right, west is the mirrored
// sprite. North and south rotate the original right-facing sprite.
const SPRITE_TRANSFORM: Record<Facing, string> = {
  E: "none",
  W: "scaleX(-1)",
  S: "rotate(90deg)",
  N: "rotate(-90deg)",
};

// Screen art is drawn in a 640x640 viewBox. The grid lives in the square from
// GRID_ORIGIN to GRID_ORIGIN + GRID_SIZE. The plateau CSS variables are derived
// from these constants so the HTML cells stay aligned with the SVG art.
const VIEW_SIZE = 640;
const GRID_ORIGIN = 86;
const GRID_SIZE = 468;
const GRID_LINE = 4.6;
const TARGET_SCALE = 0.94;
const SCREEN_INSET = 28;
const GRID_CONTENT = GRID_SIZE - 2 * GRID_LINE;
const GRID_COLOR = "#edaa52";

// Relief tracing of assets/relief.png (425x412): the vector covers the 640x640
// screen without distortion, centred horizontally.
const RELIEF_TRANSFORM = "translate(-10.1 0) scale(1.5534)";
const RELIEF: string[] = [
  "M 192.0 335.0 C 194.0 336.0 194.0 332.0 204.0 341.0 C 214.0 350.0 242.8 379.3 252.0 389.0 C 261.2 398.7 257.2 395.3 259.0 399.0 C 260.8 402.7 261.8 409.0 263.0 411.0 C 264.2 413.0 267.8 414.5 266.0 411.0 C 264.2 407.5 262.8 402.0 252.0 390.0 C 241.2 378.0 212.2 348.7 201.0 339.0 C 189.8 329.3 193.3 334.5 185.0 332.0 C 176.7 329.5 165.7 326.3 151.0 324.0 C 136.3 321.7 110.3 320.2 97.0 318.0 C 83.7 315.8 77.3 313.3 71.0 311.0 C 64.7 308.7 63.5 307.7 59.0 304.0 C 54.5 300.3 48.0 294.8 44.0 289.0 C 40.0 283.2 36.3 278.2 35.0 269.0 C 33.7 259.8 34.2 244.7 36.0 234.0 C 37.8 223.3 41.8 213.3 46.0 205.0 C 50.2 196.7 54.7 191.3 61.0 184.0 C 67.3 176.7 77.2 166.8 84.0 161.0 C 90.8 155.2 96.3 152.2 102.0 149.0 C 107.7 145.8 112.3 146.0 118.0 142.0 C 123.7 138.0 130.8 132.2 136.0 125.0 C 141.2 117.8 147.0 109.3 149.0 99.0 C 151.0 88.7 147.2 71.2 148.0 63.0 C 148.8 54.8 152.0 53.2 154.0 50.0 C 156.0 46.8 151.8 48.7 160.0 44.0 C 168.2 39.3 193.2 28.0 203.0 22.0 C 212.8 16.0 215.5 11.7 219.0 8.0 C 222.5 4.3 223.7 1.3 224.0 0.0 C 224.3 -1.3 221.3 -0.3 221.0 0.0 C 220.7 0.3 222.7 0.2 222.0 2.0 C 221.3 3.8 220.0 7.7 217.0 11.0 C 214.0 14.3 213.8 16.3 204.0 22.0 C 194.2 27.7 167.2 38.8 158.0 45.0 C 148.8 51.2 150.5 56.7 149.0 59.0",
  "M 10.0 66.0 C 8.3 66.8 1.7 69.7 0.0 71.0 C -1.7 72.3 0.0 74.2 0.0 74.0 C 0.0 73.8 -0.3 70.5 0.0 70.0 C 0.3 69.5 -2.2 72.7 2.0 71.0 C 6.2 69.3 17.5 64.2 25.0 60.0 C 32.5 55.8 36.7 49.5 47.0 46.0 C 57.3 42.5 76.5 41.5 87.0 39.0 C 97.5 36.5 102.7 35.2 110.0 31.0 C 117.3 26.8 126.0 19.2 131.0 14.0 C 136.0 8.8 138.8 2.3 140.0 0.0 C 141.2 -2.3 139.0 -1.7 138.0 0.0 C 137.0 1.7 136.5 6.2 134.0 10.0 C 131.5 13.8 128.7 18.8 123.0 23.0 C 117.3 27.2 103.8 33.0 100.0 35.0",
  "M 306.0 0.0 C 305.5 0.0 303.5 -1.7 303.0 0.0 C 302.5 1.7 304.0 4.2 303.0 10.0 C 302.0 15.8 298.0 27.0 297.0 35.0 C 296.0 43.0 295.8 53.0 297.0 58.0 C 298.2 63.0 301.2 63.2 304.0 65.0 C 306.8 66.8 307.5 67.5 314.0 69.0 C 320.5 70.5 331.2 71.2 343.0 74.0 C 354.8 76.8 372.7 78.7 385.0 86.0 C 397.3 93.3 410.5 111.0 417.0 118.0 C 423.5 125.0 422.8 125.5 424.0 128.0 C 425.2 130.5 424.0 132.2 424.0 133.0",
  "M 11.0 198.0 C 9.8 200.7 5.8 210.8 4.0 214.0 C 2.2 217.2 0.7 215.8 0.0 217.0 C -0.7 218.2 -1.2 222.7 0.0 221.0 C 1.2 219.3 2.3 217.7 7.0 207.0 C 11.7 196.3 21.3 168.7 28.0 157.0 C 34.7 145.3 40.8 142.0 47.0 137.0 C 53.2 132.0 56.0 129.8 65.0 127.0 C 74.0 124.2 92.3 123.2 101.0 120.0 C 109.7 116.8 112.3 113.8 117.0 108.0 C 121.7 102.2 126.3 95.0 129.0 85.0 C 131.7 75.0 131.5 56.7 133.0 48.0 C 134.5 39.3 136.7 36.5 138.0 33.0 C 139.3 29.5 137.0 31.2 141.0 27.0 C 145.0 22.8 157.7 12.2 162.0 8.0 C 166.3 3.8 166.3 3.3 167.0 2.0 C 167.7 0.7 165.7 0.3 166.0 0.0 C 166.3 -0.3 169.7 -1.5 169.0 0.0 C 168.3 1.5 167.2 3.5 162.0 9.0 C 156.8 14.5 141.5 30.0 138.0 33.0 C 134.5 36.0 136.5 31.7 141.0 27.0 C 145.5 22.3 161.0 8.7 165.0 5.0",
  "M 384.0 411.0 C 383.3 411.0 382.0 412.2 380.0 411.0 C 378.0 409.8 382.8 414.5 372.0 404.0 C 361.2 393.5 326.0 360.0 315.0 348.0 C 304.0 336.0 308.0 337.3 306.0 332.0 C 304.0 326.7 302.0 319.5 303.0 316.0 C 304.0 312.5 307.3 311.8 312.0 311.0 C 316.7 310.2 325.7 310.5 331.0 311.0 C 336.3 311.5 335.7 311.2 344.0 314.0 C 352.3 316.8 368.2 322.3 381.0 328.0 C 393.8 333.7 413.8 344.8 421.0 348.0 C 428.2 351.2 423.5 346.7 424.0 347.0 C 424.5 347.3 424.0 349.5 424.0 350.0",
  "M 213.0 411.0 C 212.5 411.0 214.8 415.3 210.0 411.0 C 205.2 406.7 193.5 391.5 184.0 385.0 C 174.5 378.5 165.0 374.3 153.0 372.0 C 141.0 369.7 124.2 370.5 112.0 371.0 C 99.8 371.5 91.8 374.5 80.0 375.0 C 68.2 375.5 51.7 375.7 41.0 374.0 C 30.3 372.3 22.8 368.0 16.0 365.0 C 9.2 362.0 2.7 358.2 0.0 356.0 C -2.7 353.8 -0.7 351.7 0.0 352.0 C 0.7 352.3 0.2 355.3 4.0 358.0 C 7.8 360.7 19.8 366.3 23.0 368.0",
  "M 424.0 250.0 C 423.3 250.3 427.2 253.0 420.0 252.0 C 412.8 251.0 392.0 247.0 381.0 244.0 C 370.0 241.0 361.2 237.2 354.0 234.0 C 346.8 230.8 343.0 228.8 338.0 225.0 C 333.0 221.2 330.5 224.0 324.0 211.0 C 317.5 198.0 304.2 159.5 299.0 147.0 C 293.8 134.5 295.5 139.3 293.0 136.0 C 290.5 132.7 297.0 132.2 284.0 127.0 C 271.0 121.8 229.5 110.5 215.0 105.0 C 200.5 99.5 202.3 98.0 197.0 94.0 C 191.7 90.0 186.0 84.7 183.0 81.0 C 180.0 77.3 179.3 75.7 179.0 72.0 C 178.7 68.3 178.5 63.2 181.0 59.0 C 183.5 54.8 188.0 50.3 194.0 47.0 C 200.0 43.7 211.0 41.7 217.0 39.0 C 223.0 36.3 226.5 33.7 230.0 31.0 C 233.5 28.3 236.0 28.2 238.0 23.0 C 240.0 17.8 240.8 3.8 242.0 0.0 C 243.2 -3.8 244.5 0.0 245.0 0.0",
  "M 63.0 128.0 C 61.0 129.0 55.5 130.8 51.0 134.0 C 46.5 137.2 41.5 139.7 36.0 147.0 C 30.5 154.3 21.0 172.8 18.0 178.0",
  "M 178.0 382.0 C 179.5 382.8 181.8 382.2 187.0 387.0 C 192.2 391.8 208.5 410.7 209.0 411.0 C 209.5 411.3 193.2 392.7 190.0 389.0",
  "M 306.0 331.0 C 308.2 334.7 306.7 339.7 319.0 353.0 C 331.3 366.3 380.7 411.8 380.0 411.0 C 379.3 410.2 325.8 358.5 315.0 348.0",
  "M 69.0 310.0 C 67.2 309.0 61.7 306.8 58.0 304.0 C 54.3 301.2 50.2 297.0 47.0 293.0 C 43.8 289.0 39.0 280.0 39.0 280.0 C 39.0 280.0 43.8 289.0 47.0 293.0 C 50.2 297.0 56.2 302.2 58.0 304.0",
  "M 44.0 209.0 C 46.2 205.7 51.2 196.3 57.0 189.0 C 62.8 181.7 72.5 171.0 79.0 165.0 C 85.5 159.0 89.3 156.8 96.0 153.0 C 102.7 149.2 113.0 145.8 119.0 142.0 C 125.0 138.2 127.3 136.2 132.0 130.0 C 136.7 123.8 144.5 109.2 147.0 105.0",
  "M 127.0 90.0 C 125.3 93.2 120.7 104.3 117.0 109.0 C 113.3 113.7 104.5 118.7 105.0 118.0 C 105.5 117.3 117.5 107.2 120.0 105.0",
  "M 212.0 103.0 C 208.3 100.7 195.3 93.7 190.0 89.0 C 184.7 84.3 180.5 75.5 180.0 75.0 C 179.5 74.5 184.3 82.8 187.0 86.0 C 189.7 89.2 194.5 92.7 196.0 94.0",
  "M 199.0 45.0 C 197.2 46.0 190.8 48.7 188.0 51.0 C 185.2 53.3 182.0 59.0 182.0 59.0 C 182.0 59.0 187.0 52.3 188.0 51.0",
  "M 217.0 39.0 C 219.3 37.7 227.3 34.2 231.0 31.0 C 234.7 27.8 239.0 20.2 239.0 20.0 C 239.0 19.8 232.3 28.3 231.0 30.0",
  "M 302.0 154.0 C 300.5 150.8 296.8 139.8 293.0 135.0 C 289.2 130.2 279.0 125.0 279.0 125.0 C 279.0 125.0 290.7 133.3 293.0 135.0",
  "M 297.0 57.0 C 298.2 58.3 303.8 64.5 304.0 65.0 C 304.2 65.5 299.0 60.8 298.0 60.0",
  "M 317.0 196.0 C 319.0 199.7 323.5 212.0 329.0 218.0 C 334.5 224.0 346.5 229.7 350.0 232.0",
  "M 384.0 86.0 C 385.5 86.8 389.8 88.5 393.0 91.0 C 396.2 93.5 398.3 95.3 403.0 101.0 C 407.7 106.7 422.7 126.7 421.0 125.0 C 419.3 123.3 397.7 96.7 393.0 91.0",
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

type Grid = ReturnType<typeof gridMetrics>;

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

// Energy wires start at a powered target and leave the plateau by the nearest
// edge, crossing the outer ring up to the screen bezel.
function wirePaths(targets: Cell[], boxes: Set<string>, cols: Grid, rows: Grid): string[] {
  const far = VIEW_SIZE - SCREEN_INSET;
  const edge = GRID_ORIGIN + GRID_SIZE;
  return targets
    .filter(([x, y]) => boxes.has(`${x},${y}`))
    .map(([x, y]) => {
      const cx = GRID_ORIGIN + GRID_LINE + x * cols.step + cols.tile / 2;
      const cy = GRID_ORIGIN + GRID_LINE + y * rows.step + rows.tile / 2;
      const routes = [
        { distance: cx - GRID_ORIGIN, d: `M ${cx} ${cy} L ${SCREEN_INSET} ${cy}` },
        { distance: edge - cx, d: `M ${cx} ${cy} L ${far} ${cy}` },
        { distance: cy - GRID_ORIGIN, d: `M ${cx} ${cy} L ${cx} ${SCREEN_INSET}` },
        { distance: edge - cy, d: `M ${cx} ${cy} L ${cx} ${far}` },
      ];
      routes.sort((a, b) => a.distance - b.distance);
      return routes[0].d;
    });
}

type ArtProps = {
  puzzle: Puzzle;
  boxes: Set<string>;
  cols: Grid;
  rows: Grid;
  wireStyle: WireStyle;
};

function ScreenArt({ puzzle, boxes, cols, rows, wireStyle }: ArtProps) {
  const targetSize = cols.tile * TARGET_SCALE;
  const targetInset = (cols.tile - targetSize) / 2;
  const walls = wallShapes(puzzle.walls, cols, rows);
  const wires = wirePaths(puzzle.targets, boxes, cols, rows);
  const relief = (
    <g transform={RELIEF_TRANSFORM} fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      {RELIEF.map((d, index) => (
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
        {relief}
      </g>

      <rect x={GRID_ORIGIN} y={GRID_ORIGIN} width={GRID_SIZE} height={GRID_SIZE} fill="url(#crt-inner-bg)" />

      <g clipPath="url(#crt-inner-clip)" stroke="#007578">
        {relief}
      </g>

      <g className="grid-lines" fill={GRID_COLOR}>
        {cols.lines.map((x, index) => (
          <rect key={`col-${index}`} x={x} y={GRID_ORIGIN} width={GRID_LINE} height={GRID_SIZE} />
        ))}
        {rows.lines.map((y, index) => (
          <rect key={`row-${index}`} x={GRID_ORIGIN} y={y} width={GRID_SIZE} height={GRID_LINE} />
        ))}
      </g>

      <g fill="#00262c">
        {walls.fills.map((rect, index) => (
          <rect key={`wall-${index}`} x={rect.x} y={rect.y} width={rect.width} height={rect.height} />
        ))}
      </g>
      <path className="wall-outline" d={walls.outline} fill="none" stroke="#ffffff" strokeWidth="3" strokeLinecap="square" />

      {wires.length > 0 && (
        <g className={`wires wire-${wireStyle}`} fill="none">
          {wires.map((d, index) => (
            <g key={index}>
              <path className="wire-base" d={d} />
              <path className="wire-flow" d={d} />
            </g>
          ))}
        </g>
      )}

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
    </svg>
  );
}

type Props = {
  puzzle: Puzzle;
  frame: Frame | null;
  crtMode: CrtMode;
  wireStyle: WireStyle;
  gridOpacity: number;
};

export function Board({ puzzle, frame, crtMode, wireStyle, gridOpacity }: Props) {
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
              style={{ transform: SPRITE_TRANSFORM[facing] }}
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
    "--grid-opacity": gridOpacity,
  } as CSSProperties;

  return (
    <div className="screen" style={screenStyle}>
      <ScreenArt puzzle={puzzle} boxes={boxes} cols={cols} rows={rows} wireStyle={wireStyle} />

      <div className="board">{cells}</div>

      {crtMode === "realistic" && (
        <div className="crt crt-realistic" aria-hidden="true">
          <div className="crt-scanlines" />
          <div className="crt-sweep" />
          <div className="crt-flicker" />
          <div className="crt-vignette" />
        </div>
      )}
      {crtMode === "cartoon" && (
        <div className="crt crt-cartoon" aria-hidden="true">
          <div className="crt-bands" />
          <div className="crt-sweep crt-sweep-soft" />
          <div className="crt-vignette" />
        </div>
      )}
    </div>
  );
}
