import type { Catalog, Clause, Condition, CountCondition, LeafCondition, Rule } from "../types";

type Props = {
  rules: Rule[];
  catalog: Catalog;
  activeIndex: number | null;
  onChange: (rules: Rule[]) => void;
};

type EditorMode = "single" | "all" | "any";
type Leaf = { subject: string; direction: string; count: number; negated: boolean };

function isCountCondition(value: LeafCondition): value is CountCondition {
  return typeof value !== "string" && "boxes_on_target_at_least" in value;
}

function parseLeaf(clause: Clause): Leaf {
  const negated = typeof clause === "object" && "not" in clause;
  const leaf = negated ? clause.not : (clause as LeafCondition);
  if (isCountCondition(leaf)) {
    return { subject: "boxes_on_target_at_least", direction: "ahead", count: leaf.boxes_on_target_at_least, negated };
  }
  if (leaf === "box_on_target" || leaf === "box_ahead_on_target" || leaf === "always") {
    return { subject: leaf, direction: "ahead", count: 1, negated };
  }
  const separator = leaf.lastIndexOf("_");
  return {
    subject: leaf.slice(0, separator),
    direction: leaf.slice(separator + 1),
    count: 1,
    negated,
  };
}

function buildLeaf(leaf: Leaf, catalog: Catalog): Clause {
  const subject = catalog.condition_subjects.find((option) => option.value === leaf.subject);
  let base: LeafCondition;
  if (subject?.kind === "count") {
    base = { boxes_on_target_at_least: leaf.count };
  } else if (subject?.kind === "direction") {
    base = `${leaf.subject}_${leaf.direction}`;
  } else {
    base = leaf.subject;
  }
  return leaf.negated ? { not: base } : base;
}

function parseCondition(condition: Condition): { mode: EditorMode; clauses: Clause[] } {
  if (typeof condition === "object") {
    if ("all" in condition) {
      return { mode: "all", clauses: condition.all };
    }
    if ("any" in condition) {
      return { mode: "any", clauses: condition.any };
    }
  }
  return { mode: "single", clauses: [condition as Clause] };
}

function buildCondition(mode: EditorMode, clauses: Clause[]): Condition {
  if (mode === "all") {
    return { all: clauses };
  }
  if (mode === "any") {
    return { any: clauses };
  }
  return clauses[0] ?? "always";
}

function ConditionEditor({
  condition,
  catalog,
  onChange,
}: {
  condition: Condition;
  catalog: Catalog;
  onChange: (condition: Condition) => void;
}) {
  const { mode, clauses } = parseCondition(condition);

  function updateMode(nextMode: EditorMode) {
    if (nextMode === mode || (nextMode === "single" && clauses.length > 1)) {
      return;
    }
    onChange(buildCondition(nextMode, clauses.length > 0 ? clauses : ["always"]));
  }

  function updateClause(position: number, nextLeaf: Leaf) {
    const nextClauses = clauses.map((clause, index) =>
      index === position ? buildLeaf(nextLeaf, catalog) : clause,
    );
    onChange(buildCondition(mode, nextClauses));
  }

  function removeClause(position: number) {
    if (clauses.length <= 1) {
      return;
    }
    onChange(buildCondition(mode, clauses.filter((_, index) => index !== position)));
  }

  function addClause() {
    const first = parseLeaf(clauses[0] ?? "always");
    const nextClauses = [...clauses, buildLeaf({ ...first, negated: false }, catalog)];
    onChange(buildCondition(mode === "single" ? "all" : mode, nextClauses));
  }

  return (
    <div className="condition-editor">
      <div className="condition-mode">
        <span>When</span>
        <select value={mode} onChange={(event) => updateMode(event.target.value as EditorMode)}>
          <option value="single" disabled={clauses.length > 1}>
            Single
          </option>
          <option value="all">All (AND)</option>
          <option value="any">Any (OR)</option>
        </select>
      </div>

      <div className="clause-list">
        {clauses.map((clause, position) => {
          const leaf = parseLeaf(clause);
          const subject = catalog.condition_subjects.find((option) => option.value === leaf.subject);
          const directionOptions = subject?.directions
            ? catalog.condition_directions.filter((option) => subject.directions?.includes(option.value))
            : catalog.condition_directions;
          const counts = catalog.condition_counts.includes(leaf.count)
            ? catalog.condition_counts
            : [...catalog.condition_counts, leaf.count].sort((a, b) => a - b);
          function updateSubject(nextValue: string) {
            const nextSubject = catalog.condition_subjects.find((option) => option.value === nextValue);
            const nextDirections = nextSubject?.directions ?? catalog.condition_directions.map((option) => option.value);
            const direction = nextDirections.includes(leaf.direction) ? leaf.direction : (nextDirections[0] ?? "ahead");
            updateClause(position, { ...leaf, subject: nextValue, direction });
          }
          return (
            <div className="clause" key={position}>
              {mode !== "single" && (
                <span className="clause-connector">{mode === "all" ? "AND" : "OR"}</span>
              )}
              <select
                aria-label="Condition subject"
                value={leaf.subject}
                onChange={(event) => updateSubject(event.target.value)}
              >
                {catalog.condition_subjects.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>

              {subject?.kind === "direction" && (
                <select
                  aria-label="Condition direction"
                  value={leaf.direction}
                  onChange={(event) =>
                    updateClause(position, { ...leaf, direction: event.target.value })
                  }
                >
                  {directionOptions.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              )}

              {subject?.kind === "count" && (
                <select
                  aria-label="Box count"
                  value={leaf.count}
                  onChange={(event) =>
                    updateClause(position, { ...leaf, count: Number(event.target.value) })
                  }
                >
                  {counts.map((count) => (
                    <option key={count} value={count}>
                      {count}
                    </option>
                  ))}
                </select>
              )}

              <label className="clause-not">
                <input
                  type="checkbox"
                  checked={leaf.negated}
                  onChange={(event) =>
                    updateClause(position, { ...leaf, negated: event.target.checked })
                  }
                />
                NOT
              </label>

              {mode !== "single" && (
                <button
                  type="button"
                  className="icon-button remove-clause"
                  onClick={() => removeClause(position)}
                  disabled={clauses.length <= 1}
                  aria-label={`Remove condition ${position + 1}`}
                >
                  ×
                </button>
              )}
            </div>
          );
        })}
      </div>

      {mode !== "single" && (
        <button
          type="button"
          className="add-clause"
          onClick={addClause}
          disabled={clauses.length >= catalog.max_condition_clauses}
        >
          + Add condition
        </button>
      )}
    </div>
  );
}

export function RulesEditor({ rules, catalog, activeIndex, onChange }: Props) {
  function updateRule(index: number, patch: Partial<Rule>) {
    onChange(rules.map((rule, position) => (position === index ? { ...rule, ...patch } : rule)));
  }

  function moveRule(index: number, offset: number) {
    const target = index + offset;
    if (target < 0 || target >= rules.length) {
      return;
    }
    const next = [...rules];
    [next[index], next[target]] = [next[target], next[index]];
    onChange(next);
  }

  function removeRule(index: number) {
    onChange(rules.filter((_, position) => position !== index));
  }

  function addRule() {
    onChange([...rules, { when: "always", then: "move" }]);
  }

  return (
    <div>
      <ol className="rule-list">
        {rules.map((rule, index) => (
          <li key={index} className={index === activeIndex ? "rule active" : "rule"}>
            <span className="rule-number">{index + 1}</span>
            <div className="rule-body">
              <div className="rule-if">
                <span>If</span>
                <ConditionEditor
                  condition={rule.when}
                  catalog={catalog}
                  onChange={(when) => updateRule(index, { when })}
                />
              </div>
              <label>
                <span>Then</span>
                <select
                  value={rule.then}
                  onChange={(event) => updateRule(index, { then: event.target.value })}
                >
                  {catalog.actions.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="rule-actions">
              <button
                type="button"
                className="icon-button"
                onClick={() => moveRule(index, -1)}
                disabled={index === 0}
                aria-label={`Move rule ${index + 1} up`}
              >
                ↑
              </button>
              <button
                type="button"
                className="icon-button"
                onClick={() => moveRule(index, 1)}
                disabled={index === rules.length - 1}
                aria-label={`Move rule ${index + 1} down`}
              >
                ↓
              </button>
              <button
                type="button"
                className="icon-button"
                onClick={() => removeRule(index)}
                aria-label={`Remove rule ${index + 1}`}
              >
                ×
              </button>
            </div>
          </li>
        ))}
      </ol>

      {rules.length === 0 && <p className="empty-rules">No rules.</p>}

      <button
        type="button"
        className="add-rule"
        onClick={addRule}
        disabled={rules.length >= catalog.max_rules}
      >
        + Add a rule
      </button>
    </div>
  );
}
