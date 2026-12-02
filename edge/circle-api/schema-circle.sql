-- Circle API core schema (matches + verified_players).
-- Production D1 already has these tables; this file makes a fresh
-- deployment reproducible from main. Apply with schema-entitlement.sql.

CREATE TABLE IF NOT EXISTS matches (
  id TEXT PRIMARY KEY,
  game TEXT NOT NULL,
  code TEXT NOT NULL,
  creator TEXT NOT NULL,
  players TEXT NOT NULL,          -- JSON array of player ids, seat order
  player_count INTEGER NOT NULL,
  turn_seat INTEGER NOT NULL DEFAULT 0,
  rev INTEGER NOT NULL DEFAULT 0,
  state TEXT,                     -- JSON game state (opaque to the API)
  created INTEGER NOT NULL,       -- epoch ms
  updated INTEGER NOT NULL        -- epoch ms
);

CREATE INDEX IF NOT EXISTS idx_matches_game_code ON matches (game, code);
CREATE INDEX IF NOT EXISTS idx_matches_game_updated ON matches (game, updated);

CREATE TABLE IF NOT EXISTS verified_players (
  id TEXT PRIMARY KEY,            -- fb:<id> once a signed request verified
  first_verified INTEGER NOT NULL -- epoch ms
);

CREATE TABLE IF NOT EXISTS player_points (
  player TEXT PRIMARY KEY,
  points INTEGER NOT NULL DEFAULT 0,
  earned_total INTEGER NOT NULL DEFAULT 0,
  updated INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS points_reports (
  session_ref TEXT PRIMARY KEY,
  player TEXT NOT NULL,
  earned INTEGER NOT NULL,
  points INTEGER NOT NULL,
  created INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS player_ratings (
  player TEXT NOT NULL,
  game TEXT NOT NULL,
  trophies INTEGER NOT NULL DEFAULT 1000,
  wins INTEGER NOT NULL DEFAULT 0,
  losses INTEGER NOT NULL DEFAULT 0,
  updated INTEGER NOT NULL,
  PRIMARY KEY (player, game)
);

-- Modes (Dec. 2, 2026): per-game queue on matches; daily moon chest claims.
-- Existing DBs: ALTER TABLE matches ADD COLUMN mode TEXT DEFAULT 'classic';
CREATE TABLE IF NOT EXISTS daily_chests (
  player TEXT NOT NULL,
  day TEXT NOT NULL,
  created INTEGER NOT NULL,
  PRIMARY KEY (player, day)
);

-- Phase 2/3 (Dec. 2, 2026): per-mode ratings + Circles.
CREATE TABLE IF NOT EXISTS player_ratings_mode (
  player TEXT NOT NULL, game TEXT NOT NULL, mode TEXT NOT NULL,
  trophies INTEGER NOT NULL DEFAULT 1000, wins INTEGER NOT NULL DEFAULT 0,
  losses INTEGER NOT NULL DEFAULT 0, updated INTEGER NOT NULL,
  PRIMARY KEY (player, game, mode)
);
CREATE TABLE IF NOT EXISTS circles (
  id TEXT PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  owner TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS circle_members (
  circle_id TEXT NOT NULL, player TEXT NOT NULL, joined INTEGER NOT NULL,
  PRIMARY KEY (circle_id, player)
);
