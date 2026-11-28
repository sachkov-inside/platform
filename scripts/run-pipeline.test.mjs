// @ts-check
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import test from "node:test";
import { promisify } from "node:util";

test("the Platform pipeline stops at a verified draft for the owner", async () => {
  const { stderr } = await promisify(execFile)("python3", [
    "-B",
    "scripts/test_run_pipeline.py",
  ]);
  assert.match(stderr, /\bOK\b/u);
});
