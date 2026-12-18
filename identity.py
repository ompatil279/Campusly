"""Optional Google OpenID Connect flow. Existing password identities stay separate."""

import json, os, secrets
from urllib.parse import urlencode
from urllib.request import urlopen
import jwt
from fastapi import HTTPException
from fastapi.responses import RedirectResponse


def ready():
    return bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))


def begin(origin, db, now, digest):
    if not ready():
        raise HTTPException(503, "Google sign-in is not configured")
    state, nonce = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with db() as q:
        q("DELETE FROM oauth_states WHERE expires<=?", (now(),))
        q("INSERT INTO oauth_states VALUES(?,?,?)", (digest(state), nonce, now() + 600))
    params = dict(
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        redirect_uri=origin + "/google/callback",
        scope="openid email profile",
        response_type="code",
        state=state,
        nonce=nonce,
    )
    res = RedirectResponse(
        "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params), 303
    )
    res.set_cookie(
        "oauth",
        state,
        max_age=600,
        httponly=True,
        secure=origin.startswith("https:"),
        samesite="lax",
    )
    return res


def finish(req, code, state, origin, db, now, digest):
    if not ready() or not state or state != req.cookies.get("oauth"):
        raise HTTPException(403, "Invalid authorization state")
    with db() as q:
        row = q(
            "SELECT nonce FROM oauth_states WHERE state=? AND expires>?",
            (digest(state), now()),
        ).fetchone()
        if not row:
            raise HTTPException(403, "Authorization expired")
        q("DELETE FROM oauth_states WHERE state=?", (digest(state),))
    client = os.environ["GOOGLE_CLIENT_ID"]
    params = dict(
        client_id=client,
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        redirect_uri=origin + "/google/callback",
        code=code,
        grant_type="authorization_code",
    )
    try:
        with urlopen(
            "https://oauth2.googleapis.com/token",
            urlencode(params).encode(),
            timeout=10,
        ) as response:
            token = json.load(response)["id_token"]
        keys = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs", timeout=10)
        claims = jwt.decode(
            token,
            keys.get_signing_key_from_jwt(token).key,
            algorithms=["RS256"],
            audience=client,
            issuer=["accounts.google.com", "https://accounts.google.com"],
            options={"require": ["exp", "iat", "sub", "email", "nonce"]},
        )
    except Exception:
        raise HTTPException(403, "Google sign-in could not be verified")
    if claims.get("email_verified") is not True or claims["nonce"] != row["nonce"]:
        raise HTTPException(403, "Invalid Google account")
    email = claims["email"].lower()
    with db() as q:
        user = q(
            "SELECT u,suspended FROM google_accounts JOIN users ON u=id WHERE subject=?",
            (claims["sub"],),
        ).fetchone()
        if user:
            if user["suspended"]:
                raise HTTPException(403, "Suspended account")
            uid = user["u"]
        else:
            if q("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                raise HTTPException(
                    409,
                    "This email already has an account. Use the original sign-in method.",
                )
            uid = q(
                "INSERT INTO users(email,name,password,verified) VALUES(?,?,?,1)",
                (email, (claims.get("name") or "Member")[:60], secrets.token_hex(80)),
            ).lastrowid
            q("INSERT INTO google_accounts VALUES(?,?)", (claims["sub"], uid))
        token = secrets.token_urlsafe(32)
        q("INSERT INTO sessions VALUES(?,?,?)", (digest(token), uid, now() + 2592000))
    res = RedirectResponse("/", 303)
    res.delete_cookie("oauth")
    res.set_cookie(
        "pact",
        token,
        max_age=2592000,
        httponly=True,
        secure=origin.startswith("https:"),
        samesite="lax",
    )
    return res
