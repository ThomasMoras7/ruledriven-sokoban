import type { Catalog, Rule } from "../types";

type Props = {
  rules: Rule[];
  catalog: Catalog;
  activeIndex: number | null;
  onChange: (rules: Rule[]) => void;
};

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
              <label>
                <span>If</span>
                <select
                  value={rule.when}
                  onChange={(event) => updateRule(index, { when: event.target.value })}
                >
                  {catalog.conditions.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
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

      {rules.length === 0 && <p className="empty-rules">No rules yet. The robot will not move.</p>}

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
