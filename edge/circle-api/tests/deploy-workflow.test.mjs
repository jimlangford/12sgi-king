import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const workflowUrl = new URL("../../../.github/workflows/deploy-circle-api.yml", import.meta.url);
const workflow = await readFile(workflowUrl, "utf8");

test("deployment tooling is immutable before it receives production secrets", () => {
  assert.match(workflow, /cloudflare\/wrangler-action@9acf94ace14e7dc412b076f2c5c20b8ce93c79cd/);
  assert.doesNotMatch(workflow, /cloudflare\/wrangler-action@v\d/);
  assert.match(workflow, /wranglerVersion:\s*["']3\.90\.0["']/);
  assert.match(workflow, /secrets:\s*\|\s*\n\s+SERVICE_SECRET/);
  assert.doesNotMatch(workflow, /\bnpx\s+wrangler\b/);
});
