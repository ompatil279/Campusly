-- interests retains one authoritative total per participant for feed and capacity.
CREATE TABLE group_lines(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 l INTEGER NOT NULL REFERENCES listings,
 u INTEGER NOT NULL REFERENCES users,
 qty INTEGER NOT NULL CHECK(qty>0),
 size TEXT NOT NULL, colour TEXT NOT NULL, custom TEXT NOT NULL,
 stage TEXT NOT NULL DEFAULT 'Queued' CHECK(stage IN ('Queued','Packed','Collected'))
);
CREATE INDEX group_lines_by_buyer ON group_lines(l,u,id);
INSERT INTO group_lines(l,u,qty,size,colour,custom)
 SELECT t.l,t.u,t.qty,coalesce(c.size,''),coalesce(c.colour,''),coalesce(c.custom,'')
 FROM interests t JOIN listings x ON x.id=t.l
 LEFT JOIN group_choices c ON c.l=t.l AND c.u=t.u
 WHERE x.kind='Group buy' AND t.kind='join';
DROP TABLE group_choices;

CREATE TABLE group_revisions(
 l INTEGER PRIMARY KEY REFERENCES listings,
 revision INTEGER NOT NULL,
 require_version INTEGER NOT NULL
);
