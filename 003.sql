CREATE TABLE meeting_polls(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 r INTEGER NOT NULL REFERENCES spaces(r),
 author INTEGER NOT NULL REFERENCES users,
 subject TEXT NOT NULL,
 minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 480),
 slots TEXT NOT NULL,
 expires INTEGER NOT NULL,
 revision INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX polls_by_team ON meeting_polls(r,expires);
CREATE TABLE availability(
 poll INTEGER NOT NULL REFERENCES meeting_polls(id) ON DELETE CASCADE,
 u INTEGER NOT NULL REFERENCES users,
 answers TEXT NOT NULL,
 PRIMARY KEY(poll,u)
);
CREATE TRIGGER forget_availability AFTER DELETE ON team BEGIN
 DELETE FROM availability WHERE u=OLD.u AND poll IN
 (SELECT id FROM meeting_polls WHERE r=OLD.r);
END;
