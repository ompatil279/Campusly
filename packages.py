"""Provider-defined tiers with immutable booking snapshots."""


def build(d, text, amount, valid):
    tiers = {}
    for name in ("Basic", "Standard", "Premium", "Custom"):
        key = name.lower()
        price = d["price"] if key == "basic" else d.get(key)
        if not price:
            valid(not any(d.get(key + "_" + f) for f in ("delivery","scope","revisions","extra","fee")),
                  "Add a price for " + name)
            continue
        extra = text(d, key+"_extra", 100, True)
        fee = amount(d[key+"_fee"]) if d.get(key+"_fee") else 0
        valid(bool(extra) == bool(fee), "Include both extra and fee for " + name)
        tiers[name] = dict(price=amount(price), delivery=text(d,key+"_delivery",80),
                           scope=text(d,key+"_scope",500), revisions=amount(d.get(key+"_revisions"),0),
                           extra=extra, fee=fee)
    return tiers


def select(d, tiers, basic, text, amount, valid):
    name = text(d, "package", 15)
    valid(name in tiers, "Select an available package")
    terms = dict(tiers[name], name=name)
    if name == "Basic":
        terms["price"] = basic
    extra = d.get("extra", "No")
    valid(extra == "No" or (extra == "Yes" and terms["fee"]), "Extra unavailable")
    if extra == "No":
        terms.update(extra="", fee=0)
    total = amount(terms["price"] + terms["fee"])
    valid(total == amount(d.get("price")), "Check the package total", 409)
    return terms, total
