import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const workflowUrl = new URL("../../../.github/workflows/deploy-circle-api.yml", import.meta.url);
const workflow = await readFile(workflowUrl, "utf8");

test("deployment tooling is immutable before it receives production secrets", () => {
  assert.match(workflow, /cloudflare\/wrangler-action@953926a2e2182532811c01a25e53647d93bf07c0/);
  assert.doesNotMatch(workflow, /cloudflare\/wrangler-action@v\d/);
  assert.match(workflow, /wranglerVersion:\s*["']3\.90\.0["']/);
  assert.match(workflow, /secrets:\s*\|\s*\n\s+SERVICE_SECRET/);
  assert.doesNotMatch(workflow, /\bnpx\s+wrangler\b/);
});
