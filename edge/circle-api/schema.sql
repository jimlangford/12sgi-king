CREATE TABLE IF NOT EXISTS matches (
  id           TEXT PRIMARY KEY,
  game         TEXT NOT NULL,
  code         TEXT NOT NULL,
  creator      TEXT NOT NULL,
  players      TEXT NOT NULL,              -- JSON array of player ids, in seat order
  player_count INTEGER NOT NULL,
  turn_seat    INTEGER NOT NULL DEFAULT 0,
  rev          INTEGER NOT NULL DEFAULT 0,
  state        TEXT,                       -- opaque to the server
  created      INTEGER NOT NULL,
  updated      INTEGER NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS matches_code    ON matches (game, code);
CREATE INDEX        IF NOT EXISTS matches_open    ON matches (game, player_count, created);
CREATE INDEX        IF NOT EXISTS matches_creator ON matches (creator, created);

-- Facebook players who have signed in with Facebook's signature; their plain "fb:<id>" guest form is refused.
CREATE TABLE IF NOT EXISTS verified_players (
  id             TEXT PRIMARY KEY,
  first_verified INTEGER NOT NULL
);
