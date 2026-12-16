export type Cell = [number, number];
export type Facing = "N" | "E" | "S" | "W";
export type Difficulty = "easy" | "medium" | "hard";

export interface Puzzle {
  id: string;
  name: string;
  width: number;
  height: number;
  walls: Cell[];
  boxes: Cell[];
  targets: Cell[];
  robot: Cell;
  facing: Facing;
  max_ticks: number;
}

export interface DailyPuzzle extends Puzzle {
  day: string;
  difficulty: Difficulty;
  solution_ruleset: Ruleset;
}

export type CountCondition = { boxes_on_target_at_least: number };
export type LeafCondition = string | CountCondition;
export type Clause = LeafCondition | { not: LeafCondition };
export type CompositeCondition = { all: Clause[] } | { any: Clause[] };
export type Condition = Clause | CompositeCondition;

export interface Rule {
  when: Condition;
  then: string;
}

export interface Ruleset {
  name: string;
  version: number;
  rules: Rule[];
}

export interface CatalogOption {
  value: string;
  label: string;
}

export interface CatalogSubject extends CatalogOption {
  kind: "direction" | "atomic" | "count";
  directions?: string[];
}

export interface Catalog {
  conditions: CatalogOption[];
  condition_subjects: CatalogSubject[];
  condition_directions: CatalogOption[];
  condition_counts: number[];
  max_condition_clauses: number;
  actions: CatalogOption[];
  max_rules: number;
}

export interface Frame {
  tick: number;
  robot: Cell;
  facing: Facing;
  boxes: Cell[];
  rule_index: number | null;
  action: string | null;
}

export interface RunResult {
  status: "won" | "stuck" | "limit";
  ticks: number;
  message: string;
  frames: Frame[];
}
