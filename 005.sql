CREATE TABLE board_versions(
 r INTEGER PRIMARY KEY REFERENCES spaces(r),
 version INTEGER NOT NULL
);
CREATE TABLE board_objects(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 r INTEGER NOT NULL REFERENCES spaces(r),
 author INTEGER NOT NULL REFERENCES users,
 version INTEGER NOT NULL,
 content TEXT NOT NULL
);
CREATE INDEX board_updates ON board_objects(r,version);
