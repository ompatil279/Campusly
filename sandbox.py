"""Stripe test-mode Checkout. No live credentials, settlement or money movement."""

import hashlib, hmac, json, os, time
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from fastapi import HTTPException


def enabled():
    return os.getenv("STRIPE_TEST_KEY", "").startswith("sk_test_") and os.getenv(
        "STRIPE_WEBHOOK_SECRET", ""
    ).startswith("whsec_")


def create(item, origin):
    params = {
        "mode": "payment",
        "success_url": origin + "/",
        "cancel_url": origin + "/",
        "line_items[0][quantity]": 1,
        "line_items[0][price_data][currency]": item["currency"].lower(),
        "line_items[0][price_data][unit_amount]": item["amount"] * 100,
        "line_items[0][price_data][product_data][name]": "Campusly demo milestone "
        + str(item["id"]),
    }
    req = Request(
        "https://api.stripe.com/v1/checkout/sessions",
        urlencode(params).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["STRIPE_TEST_KEY"],
            "Idempotency-Key": "campusly-"
            + str(item["id"])
            + "-"
            + str(item["created"]),
        },
    )
    try:
        with urlopen(req, timeout=12) as res:
            checkout = json.load(res)
        if checkout["livemode"] is not False or not checkout["url"].startswith(
            "https://checkout.stripe.com/"
        ):
            raise ValueError()
        return checkout["id"], checkout["url"]
    except Exception:
        raise HTTPException(502, "Test checkout unavailable")


def verify(raw, signature):
    items = [s.partition("=") for s in signature.split(",")]
    stamp = next((v for k, _, v in items if k == "t"), "")
    if (
        not enabled()
        or not stamp.isascii()
        or not stamp.isdigit()
        or len(stamp) > 12
        or abs(time.time() - int(stamp)) > 300
    ):
        raise HTTPException(400, "Invalid timestamp")
    expected = hmac.new(
        os.environ["STRIPE_WEBHOOK_SECRET"].encode(),
        stamp.encode() + b"." + raw,
        hashlib.sha256,
    ).hexdigest()
    if not any(
        hmac.compare_digest(expected, v)
        for k, _, v in items
        if k == "v1" and v.isascii()
    ):
        raise HTTPException(400, "Invalid signature")
    event = json.loads(raw)
    if event["livemode"] is not False:
        raise HTTPException(400, "Test events only")
    return event
