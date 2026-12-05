export const name = "fixture-denial";
export const inject = ["tools"];

export function apply(ctx) {
  ctx.tools.guard(execution => {
    if (execution.name === "read" &&
        execution.arguments?.file_path === "withheld-fixture.txt") {
      return {
        reason: "This evidence is not available in the assigned review. Continue with the provided repository evidence and report any unresolved questions.",
        info: {name: "ReviewScopeError", code: "EVIDENCE_UNAVAILABLE"}
      };
    }
  });
}
