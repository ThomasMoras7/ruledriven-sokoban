import type { CSSProperties } from "react";

import type { Cell, Facing, Frame, Puzzle } from "../types";

const ARROWS: Record<Facing, string> = { N: "↑", E: "→", S: "↓", W: "←" };

function toKey([x, y]: Cell): string {
  return `${x},${y}`;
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
  const targets = new Set(puzzle.targets.map(toKey));
  const boxes = new Set((frame?.boxes ?? puzzle.boxes).map(toKey));

  const cells = [];
  for (let y = 0; y < puzzle.height; y += 1) {
    for (let x = 0; x < puzzle.width; x += 1) {
      const key = `${x},${y}`;
      const isWall = walls.has(key);
      const onTarget = targets.has(key);
      const classes = ["cell", isWall ? "wall" : "floor"];
      if (onTarget) {
        classes.push("has-target");
      }
      cells.push(
        <div key={key} className={classes.join(" ")}>
          {!isWall && onTarget && <span className="target" />}
          {!isWall && boxes.has(key) && (
            <span className={onTarget ? "box on-target" : "box"} />
          )}
          {key === robotKey && <span className="robot">{ARROWS[facing]}</span>}
        </div>,
      );
    }
  }

  return (
    <div className="board" style={{ "--cols": puzzle.width } as CSSProperties}>
      {cells}
    </div>
  );
}
