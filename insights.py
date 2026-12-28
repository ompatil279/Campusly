"""Private rollups of recorded activity. Never interpret a handoff as a payment."""
from fastapi import Request


def install(app,db,user):
    @app.get("/insights")
    def insights(req:Request):
        with db() as q:
            u=user(q,req)["id"]
            def rows(sql,*args):
                return q(sql,args).fetchall()
            return dict(
                products=rows("""SELECT l.id,l.title,
                    (SELECT count(*) FROM viewed v WHERE v.l=l.id AND v.u!=l.owner) views,
                    (SELECT count(DISTINCT u) FROM (
                        SELECT u FROM interests WHERE l=l.id UNION SELECT u FROM favorites WHERE l=l.id
                        UNION SELECT u FROM deals WHERE l=l.id) WHERE u!=l.owner) interested
                    FROM listings l WHERE owner=? AND kind IN ('Sale','Rental','Service')
                    ORDER BY views DESC,l.id DESC""",u),
                orders=rows("""SELECT d.id,l.title,l.kind,l.category,d.stage,d.price,
                    d.stamp,d.finished,l.owner=? selling,s.demo_amount,
                    (SELECT min(stamp)-d.stamp FROM deal_chat WHERE d=d.id AND u=l.owner) reply
                    FROM deals d JOIN listings l ON d.l=l.id LEFT JOIN service_orders s ON d.id=s.d
                    WHERE (l.owner=? OR d.u=?) AND l.kind IN ('Sale','Rental','Service')
                    ORDER BY d.stamp DESC""",u,u,u),
                watch=rows("""SELECT l.id,l.title,t.target FROM price_targets t JOIN listings l ON t.l=l.id
                    JOIN users s ON l.owner=s.id WHERE t.u=? AND NOT hidden AND NOT s.suspended
                    AND NOT EXISTS(SELECT 1 FROM blocks WHERE (u=? AND b=l.owner) OR (b=? AND u=l.owner))""",u,u,u),
                proposals=rows("""SELECT v.created,v.status FROM versions v JOIN rooms r ON r.id=v.r
                    WHERE v.author=? AND r.c=?""",u,u),
                work=rows("""SELECT json_extract(v.terms,'$.title') title,
                    json_extract(v.terms,'$.budget') amount,json_extract(v.terms,'$.currency') currency,
                    (SELECT max(stamp) FROM approvals WHERE v=v.id) agreed,
                    (SELECT min(created) FROM audit WHERE ref=r.id AND action='complete') finished,
                    (SELECT body FROM reviews WHERE r=r.id AND target=? AND u=p.owner) review
                    FROM rooms r JOIN spaces s ON r.id=s.r JOIN projects p ON p.id=s.p
                    JOIN versions v ON s.v=v.id WHERE r.c=?""",u,u))
