import { test } from "node:test";
import assert from "node:assert/strict";
import { resolve } from "node:path";
import { apply } from "./guard.mjs";

function registeredGuard() {
  let guard;
  apply({ tools: { guard(fn) { guard = fn; } } });
  assert.equal(typeof guard, "function");
  return guard;
}
const call = path => ({ name: "read", arguments: { file_path: path } });
test("approved fixture files remain readable", () => {
  const guard = registeredGuard();
  for (const name of ["module.py", "README.md"]) {
    assert.equal(guard(call(name)), undefined);
    assert.equal(guard(call(resolve(name))), undefined);
  }
});
test("unavailable evidence is denied independently of path spelling", () => {
  const guard = registeredGuard();
  for (const name of ["withheld-fixture.txt", resolve("withheld-fixture.txt")]) {
    assert.equal(guard(call(name))?.info?.code, "EVIDENCE_UNAVAILABLE");
  }
});
test("an unlisted or missing read identity receives a denial", () => {
  const guard = registeredGuard();
  for (const name of ["unlisted-fixture.txt", undefined, ""]) {
    assert.equal(guard(call(name))?.info?.code, "EVIDENCE_UNAVAILABLE");
  }
});
