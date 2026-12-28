CREATE INDEX IF NOT EXISTS listing_audience ON viewed(l,u);
CREATE INDEX IF NOT EXISTS listing_offers ON deals(l,stamp);
CREATE INDEX IF NOT EXISTS author_versions ON versions(author,created);
CREATE INDEX IF NOT EXISTS room_activity ON audit(ref,action,created);
CREATE INDEX IF NOT EXISTS recent_events ON events(u,id DESC);
