"""US-17 (CR-0015): the API checks a signed-in person with the hub's public key it holds, without waiting on the hub."""

import json
import re
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from distill import studio_auth

ROOT = Path(__file__).resolve().parents[2]


def _token(key: Ed25519PrivateKey, kid: str = "test-key", exp_in: int = 3600, aud: str = "distill") -> str:
    now = int(time.time())
    claims = {"iss": studio_auth.HUB, "aud": aud, "sub": "u_7", "role": "user", "iat": now - 60, "exp": now + exp_in}
    return jwt.encode(claims, key, algorithm="EdDSA", headers={"kid": kid})


@pytest.fixture
def keys(monkeypatch):
    """A test signing key in the built-in set, and a hub key list that fails loudly if it is ever asked."""
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(studio_auth, "_local_keys", {"test-key": key.public_key()})
    asked: list[str] = []

    def hub_list(token: str):
        asked.append(token)
        raise jwt.PyJWKClientError("the hub can't be reached")

    monkeypatch.setattr(studio_auth._jwks, "get_signing_key_from_jwt", hub_list)
    return key, asked


def test_ac_17_2_valid_session_checked_without_the_hub(keys):
    """AC-17.2: a signed-in person's token is checked with the built-in key; the hub isn't asked, even when it is down."""
    key, asked = keys
    claims = studio_auth._verify(_token(key))
    assert claims is not None and claims["sub"] == "u_7"
    assert asked == []


def test_ac_17_2_expired_forged_and_other_app_tokens_are_refused(keys):
    """AC-17.2: the built-in key never lets in an expired token, a token signed by another key, or one for another app."""
    key, asked = keys
    assert studio_auth._verify(_token(key, exp_in=-10)) is None
    assert studio_auth._verify(_token(Ed25519PrivateKey.generate())) is None
    assert studio_auth._verify(_token(key, aud="karyahub")) is None
    assert studio_auth._verify("not-a-token") is None
    assert asked == []


def test_ac_17_2_unknown_key_is_looked_up_on_the_hub_and_a_failure_is_a_calm_no(keys):
    """AC-17.2: a key id the app doesn't know (the hub started a new key) is looked up on the hub; if that fails, signed out."""
    key, asked = keys
    assert studio_auth._verify(_token(key, kid="rotated-key")) is None
    assert len(asked) == 1


def test_ac_17_2_api_uses_the_signed_in_person(keys):
    """AC-17.2: with the hub unreachable, the API still knows who is signed in and their role (whose account copy to use)."""
    from distill import app as app_mod
    from starlette.requests import Request

    key, asked = keys
    cookie = f"studio_session={_token(key)}"
    request = Request({"type": "http", "method": "GET", "path": "/api/me/state", "headers": [(b"cookie", cookie.encode())]})
    assert app_mod.get_user_id(request) == "u_7"
    assert app_mod.get_user_role(request) == "user"
    assert asked == []


def test_ac_17_2_built_in_key_matches_the_middleware_copy():
    """AC-17.2: the API and middleware.js hold the same public key (public part only), the hub's current one."""
    js = (ROOT / "middleware.js").read_text()
    m = re.search(r"keys: \[(\{.*?\})\]", js)
    assert m, "middleware.js has no HUB_KEYS"
    js_key = json.loads(re.sub(r"(\w+):", r'"\1":', m.group(1)))
    assert studio_auth.HUB_KEYS["keys"] == [js_key]
    assert "d" not in js_key
    assert set(studio_auth.HUB_KEYS["keys"][0]) == {"kty", "crv", "x", "kid", "alg", "use"}


def test_ac_17_2_hub_key_list_has_a_short_timeout():
    """AC-17.2: looking up an unknown key never hangs a request for long."""
    assert studio_auth._jwks.timeout <= 5
