"""The public projection never returns account IDs, photos or descriptions."""

KINDS = ("Sale", "Service", "Team", "Opportunity")


def titles(q, day):
    result = {}
    for kind in KINDS:
        result[kind] = [
            row["title"]
            for row in q(
                """SELECT l.title FROM previews v JOIN listings l ON v.listing=l.id
                JOIN users u ON u.id=l.owner WHERE u.suspended=0 AND l.hidden=0
                AND l.state='Open' AND l.expires>=? AND l.kind=?
                ORDER BY (SELECT count(*) FROM favorites f WHERE f.l=l.id) DESC,
                l.id DESC LIMIT 3""",
                (day, kind),
            ).fetchall()
        ]
    result["Project"] = [
        row["title"]
        for row in q(
            """SELECT json_extract(p.terms,'$.title') AS title FROM previews v
            JOIN projects p ON p.id=v.project JOIN users u ON u.id=p.owner
            WHERE u.suspended=0 AND p.state='Published' AND p.invite IS NULL
            AND json_extract(p.terms,'$.deadline')>=? ORDER BY p.id DESC LIMIT 3""",
            (day,),
        ).fetchall()
    ]
    return result
