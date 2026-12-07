-- Exécuté une seule fois à la création du volume pgdata
CREATE TABLE IF NOT EXISTS states (
  id        BIGSERIAL PRIMARY KEY,
  device_id TEXT NOT NULL,
  room      TEXT NOT NULL,
  type      TEXT NOT NULL,
  value     JSONB NOT NULL,
  ts        TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_states_device_ts ON states (device_id, ts DESC);

CREATE TABLE IF NOT EXISTS commands (
  id        BIGSERIAL PRIMARY KEY,
  device_id TEXT NOT NULL,
  value     JSONB NOT NULL,
  source    TEXT NOT NULL DEFAULT 'dashboard',  -- dashboard | automation
  ts        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS events (
  id        BIGSERIAL PRIMARY KEY,
  device_id TEXT,
  kind      TEXT NOT NULL,      -- motion, door_open, alarm, mode_change, error...
  detail    JSONB,
  ts        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Device shadow : état désiré vs état rapporté
CREATE TABLE IF NOT EXISTS shadow (
  device_id TEXT PRIMARY KEY,
  desired   JSONB,
  reported  JSONB,
  updated   TIMESTAMPTZ NOT NULL DEFAULT now()
);
