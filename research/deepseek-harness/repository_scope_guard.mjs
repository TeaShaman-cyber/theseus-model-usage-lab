// Native monotonic ToolGuard for an immutable, symlink-free review snapshot.
import { lstatSync, realpathSync } from "node:fs";
import { isAbsolute, relative, resolve, sep } from "node:path";

export const name = "repository-scope-feedback";
export const inject = ["tools"];
export const DENIAL = Object.freeze({
  reason: "This evidence is not available in the assigned repository. Continue with the provided repository evidence and report unresolved questions.",
  info: Object.freeze({name: "ReviewScopeError", code: "EVIDENCE_UNAVAILABLE"})
});

function inside(root, target) {
  const rel = relative(root, target);
  return rel !== ".." && !rel.startsWith(".." + sep) && !isAbsolute(rel);
}

function safePath(root, raw) {
  if (typeof raw !== "string" || !raw || raw.includes("\0") ||
      raw.startsWith("~") || raw.split("/").includes("..")) return false;
  const target = resolve(root, raw);
  if (!inside(root, target) || target === resolve(root, ".theseus-review-scope-unavailable")) return false;
  // Check only components inside the assigned root; never dereference links.
  let current = root;
  for (const part of relative(root, target).split(sep).filter(Boolean)) {
    current = resolve(current, part);
    try {
      if (lstatSync(current).isSymbolicLink()) return false;
    } catch (error) {
      if (error?.code === "ENOENT" || error?.code === "ENOTDIR") return true;
      return false;
    }
  }
  return true;
}

export function createScopeGuard(assignedRoot) {
  const root = realpathSync(assignedRoot);
  if (!lstatSync(root).isDirectory()) throw new Error("review root must be a directory");
  return execution => {
    const args = execution.arguments;
    if (!args || typeof args !== "object" || Array.isArray(args)) return DENIAL;
    if (execution.name === "read") return safePath(root, args.file_path) ? undefined : DENIAL;
    if (execution.name === "grep" || execution.name === "glob") {
      const path = Object.hasOwn(args, "path") ? args.path : ".";
      return safePath(root, path) ? undefined : DENIAL;
    }
    return DENIAL;
  };
}

export function apply(ctx) {
  ctx.tools.guard(createScopeGuard(process.cwd()));
}
