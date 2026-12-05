function evaluate(ctx) {
  let facts;
  try {
    const out = ctx.observation.output;
    facts = typeof out === "string" ? JSON.parse(out) : out;
  } catch {
    facts = null;
  }
  const valid = facts !== null && typeof facts === "object"
    && typeof facts.completed === "boolean" && typeof facts.correlated === "boolean"
    && ["model_calls", "tool_requested", "tool_observed", "tool_results", "tool_errors"]
      .every(k => Number.isSafeInteger(facts[k]) && facts[k] >= 0);
  const completed = valid && facts.completed && facts.model_calls > 0;
  const correlated = valid && facts.correlated
    && facts.tool_requested === facts.tool_observed
    && facts.tool_observed === facts.tool_results
    && facts.tool_errors <= facts.tool_results;
  return {scores: [
    {name: "reviewer.completion_integrity", dataType: "BOOLEAN", value: !!completed},
    {name: "reviewer.tool_call_integrity", dataType: "BOOLEAN", value: !!correlated}
  ]};
}
