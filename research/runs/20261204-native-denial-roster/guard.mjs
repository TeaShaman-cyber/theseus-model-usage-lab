import { resolve } from "node:path";

export const name = "fixture-denial-roster";
export const inject = ["tools"];

export function apply(ctx) {
  const root = process.cwd();
  const allowed = new Set(["module.py", "README.md"].map(name => resolve(root, name)));
  ctx.tools.guard(execution => {
    if (execution.name !== "read") return;
    const path = execution.arguments?.file_path;
    if (typeof path === "string" && path.length > 0 &&
        !path.includes("\0") && allowed.has(resolve(root, path))) return;
    return {
      reason: "This evidence is not available in the assigned review. Continue with the provided repository evidence and report any unresolved questions.",
      info: {name: "ReviewScopeError", code: "EVIDENCE_UNAVAILABLE"}
    };
  });
}
