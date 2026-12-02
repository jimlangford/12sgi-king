-- Entitlement tables for tribegame-circle-api (spec: studio-tier-backend-spec.md §3/§6)
-- Apply with: npx wrangler d1 execute tribegame-circle --remote --file schema-entitlement.sql
CREATE TABLE IF NOT EXISTS pass_codes (
  code_hash   TEXT PRIMARY KEY,
  tier        TEXT NOT NULL,
  expires_at  TEXT NOT NULL,
  order_ref   TEXT,
  bound_fbid  TEXT,
  bound_at    TEXT,
  revoked     INTEGER NOT NULL DEFAULT 0,
  created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pass_codes_order ON pass_codes(order_ref);
CREATE UNIQUE INDEX IF NOT EXISTS uq_pass_codes_order ON pass_codes(order_ref) WHERE order_ref IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pass_codes_fbid  ON pass_codes(bound_fbid);
CREATE TABLE IF NOT EXISTS rate_limits (
  key          TEXT PRIMARY KEY,
  window_start INTEGER NOT NULL,
  count        INTEGER NOT NULL DEFAULT 0
);
