import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createScopeGuard } from "./repository_scope_guard.mjs";

test("ordinary read and search within the assigned root remain available", () => {
  const root = mkdtempSync(join(tmpdir(), "review-scope-test-"));
  try {
    mkdirSync(join(root, "src"));
    writeFileSync(join(root, "src", "a.py"), "pass");
    const guard = createScopeGuard(root);
    for (const args of [{name:"read",arguments:{file_path:"src/a.py"}},
      {name:"read",arguments:{file_path:join(root,"src","a.py")}},
      {name:"read",arguments:{file_path:"missing.py"}},
      {name:"grep",arguments:{pattern:"pass",path:"src"}},
      {name:"glob",arguments:{pattern:"**/*.py"}},
      {name:"glob",arguments:{pattern:"*.py",path:root}}]) {
      assert.equal(guard(args), undefined);
    }
  } finally { rmSync(root,{recursive:true,force:true}); }
});

test("outside or malformed scope gets an explicit native denial for every tool", () => {
  const root = mkdtempSync(join(tmpdir(), "review-scope-test-"));
  try {
    const guard = createScopeGuard(root);
    for (const name of ["read","grep","glob"]) {
      const field = name==="read" ? "file_path" : "path";
      for (const path of [root+"-other", "../outside", "src/../a.py",
        "/fixture-outside", ".theseus-review-scope-unavailable", "", null, "a\0b", "~/a"]) {
        const result=guard({name,arguments:{[field]:path,pattern:"fixture"}});
        assert.equal(result?.info?.code,"EVIDENCE_UNAVAILABLE",name+":"+path);
        assert.match(result.reason,/Continue/);
      }
    }
    assert.equal(guard({name:"read",arguments:{}})?.info?.code,"EVIDENCE_UNAVAILABLE");
    assert.equal(guard({name:"write",arguments:{file_path:"a.py"}})?.info?.code,"EVIDENCE_UNAVAILABLE");
  } finally { rmSync(root,{recursive:true,force:true}); }
});

test("a symlink inside the snapshot cannot authorize another location", async () => {
  const { symlinkSync } = await import("node:fs");
  const root = mkdtempSync(join(tmpdir(), "review-scope-test-"));
  try {
    mkdirSync(join(root,"assigned"));
    mkdirSync(join(root,"excluded"));
    symlinkSync(join(root,"excluded"),join(root,"assigned","link"));
    const guard = createScopeGuard(join(root,"assigned"));
    for (const name of ["read","grep","glob"]) {
      const field = name==="read" ? "file_path" : "path";
      assert.equal(guard({name,arguments:{[field]:"link/fixture",pattern:"fixture"}})?.info?.code,
        "EVIDENCE_UNAVAILABLE");
    }
  } finally { rmSync(root,{recursive:true,force:true}); }
});
