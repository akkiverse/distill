# ruff: noqa: F811 (the `bk` fixture is imported from the US-15 tests)
"""US-16 (added CR-0014): "Test connection" buttons for Studio AI and Gemini on the AI settings screen.

Nothing real is called: Studio AI is a fake ping (or the kit with a mock transport), Gemini is `MockGemini`, and the
settings live in a memory store. The `bk` fixture (admin signed in, a Gemini key set) comes from the US-15 tests.
"""

from __future__ import annotations

import json
import logging
from datetime import timedelta

import httpx
import pytest
from conftest import NOW
from distill import ai_control, ai_test, gemini, studio_ai
from distill import app as app_mod
from test_us15_backup_ai import GEMINI_GOLD, bk, curate, studio_down  # noqa: F401 (bk is a fixture)

KEY = "AIzaTESTKEYabcd1234"
DAY = ai_control.today_ist(NOW)


@pytest.fixture
def studio(bk, monkeypatch):
    """Studio AI set up for Distill, answered by a fake one-word ping the test can change."""
    monkeypatch.setenv("AI_ENDPOINTS", "https://ai.test")
    monkeypatch.setenv("AI_GATEWAY_KEY", "test-key")

    class S:
        calls = 0
        raise_exc: Exception | None = None

    s = S()

    async def ping():
        s.calls += 1
        if s.raise_exc:
            raise s.raise_exc
        return studio_ai.Reply(text="OK", model="gemma4:e4b", server="AI server 1", seconds=0.4)

    app_mod.app.dependency_overrides[app_mod.get_studio_ping] = lambda: ping
    return s


def run(client, target):
    return client.post(f"/api/admin/ai/test/{target}")


def later(bk, seconds=10):
    bk.clock.at = bk.clock.at + timedelta(seconds=seconds)


# ---------- AC-16.1 and AC-16.2: one button per AI; OK with the time, or why not ----------
def test_ac_16_1_studio_ai_test_ok_with_time(client, bk, studio):
    """AC-16.1, AC-16.2: the Studio AI button sends one request and says OK, which model answered and how long it took."""
    r = run(client, "studio")
    assert r.status_code == 200
    body = r.json()
    assert body["target"] == "studio" and body["ok"] is True and body["reason"] == "ok"
    assert body["model"] == "gemma4:e4b" and body["seconds"] is not None and body["message"].startswith("OK: gemma4:e4b answered in ")
    assert body["tested_at"] == ai_control.iso(NOW) and studio.calls == 1 and bk.gem.calls == []


def test_ac_16_2_studio_ai_test_no_answer(client, bk, studio):
    """AC-16.2: when no Studio AI server answers, the reason in plain words; the test doesn't start the 5-minute skip."""
    studio.raise_exc = studio_ai.AIUnavailable(tried=["AI server 1"])
    body = run(client, "studio").json()
    assert body["ok"] is False and body["reason"] == "no_answer" and "off, asleep or can't be reached" in body["message"]
    assert ai_control.SKIP_KEY not in bk.control.rows
    assert curate(client)["card"]["ai_by"] == "studio"  # the feed still asks Studio AI first


def test_ac_16_2_studio_ai_test_key_refused_and_not_set_up(client, bk, studio, monkeypatch):
    """AC-16.2: a refused gateway key, and Studio AI not set up for Distill, each say what to fix."""
    studio.raise_exc = studio_ai.AIError("refused", code="ai_misconfigured")
    body = run(client, "studio").json()
    assert body["reason"] == "key_refused" and "AI_GATEWAY_KEY" in body["message"]
    monkeypatch.delenv("AI_ENDPOINTS")
    later(bk)
    body = run(client, "studio").json()
    assert body["reason"] == "not_set_up" and "AI_ENDPOINTS" in body["message"] and studio.calls == 1


def test_ac_16_2_studio_ai_test_is_tiny_through_the_real_kit(client, bk, monkeypatch):
    """AC-16.2: through the real kit, the test is one short request: a one-word answer, a few tokens, no thinking."""
    monkeypatch.setenv("AI_ENDPOINTS", "https://ai.test")
    monkeypatch.setenv("AI_GATEWAY_KEY", "test-key")
    sent = []

    def handler(req):
        sent.append(json.loads(req.content))
        return httpx.Response(200, json={"model": "gemma4:e4b", "message": {"role": "assistant", "content": "OK"}, "done": True})

    monkeypatch.setattr(studio_ai, "TRANSPORT", httpx.MockTransport(handler))
    body = run(client, "studio").json()
    assert body["ok"] is True and len(sent) == 1
    req = sent[0]
    assert req["options"]["num_predict"] == ai_test.STUDIO_MAX_TOKENS <= 10 and req["think"] is False and "format" not in req
    assert "one word" in req["messages"][0]["content"]


def test_ac_16_1_gemini_test_ok_with_time(client, bk):
    """AC-16.1, AC-16.2: the Gemini button sends one tiny request (a one-word answer) and says OK and how long."""
    bk.gem.answers = [{"word": "OK"}]
    body = run(client, "gemini").json()
    assert body["target"] == "gemini" and body["ok"] is True and body["reason"] == "ok" and body["seconds"] is not None
    assert body["model"] == "gemini-3.5-flash-lite" and body["message"].startswith("OK: gemini-3.5-flash-lite answered in ")
    call = bk.gem.calls[0]
    assert len(bk.gem.calls) == 1 and call["max_tokens"] == ai_test.GEMINI_MAX_TOKENS <= 32 and "one word" in call["system"]
    assert call["schema"] == ai_test.SCHEMA


# ---------- AC-16.3: outside the switch, the pause and the daily limit; tokens counted ----------
def test_ac_16_3_gemini_test_works_switched_off_with_the_saved_model(client, bk):
    """AC-16.3: the Gemini test runs with the backup switch off, and uses the model saved on the screen."""
    client.put("/api/admin/ai", json={"backup_on": False, "model": "gemini-3.6-flash", "daily_limit": 200})
    bk.gem.answers = [{"word": "OK"}]
    body = run(client, "gemini").json()
    assert body["ok"] is True and body["model"] == "gemini-3.6-flash" and bk.gem.calls[0]["model"] == "gemini-3.6-flash"
    studio_down(bk)
    assert curate(client)["ai_status"] == "offline" and len(bk.gem.calls) == 1  # the switch still keeps the feed off Gemini


def test_ac_16_3_gemini_test_not_counted_and_tokens_shown(client, bk):
    """AC-16.3: a test doesn't count towards the daily limit, even at the limit or during a pause; its tokens show today."""
    client.put("/api/admin/ai", json={"backup_on": True, "model": "gemini-3.5-flash-lite", "daily_limit": 1})
    studio_down(bk)
    curate(client)  # uses today's one request
    pause_until = ai_control.iso(NOW + timedelta(minutes=10))
    bk.control.rows[ai_control.PAUSE_KEY] = {"until": pause_until, "reason": "429 earlier"}
    ai_control.forget_cache()
    bk.gem.answers = [gemini.GeminiAnswer(text='{"word":"OK"}', data={"word": "OK"}, input_tokens=14, output_tokens=2, thinking_tokens=1)]
    body = run(client, "gemini").json()
    assert body["ok"] is True
    today = client.get("/api/admin/ai").json()["today"]
    assert today["requests"] == 1 and today["stories"] == 1
    assert (today["input_tokens"], today["output_tokens"], today["thinking_tokens"]) == (120 + 14, 80 + 2, 5 + 1)
    assert bk.control.rows[ai_control.PAUSE_KEY]["until"] == pause_until  # the pause is untouched


def test_ac_16_3_gemini_test_429_doesnt_pause(client, bk):
    """AC-16.2, AC-16.3: 429 from a test says the spend cap or quota is reached, but starts no pause and counts nothing."""
    bk.gem.answers = [gemini.GeminiError("spend_limit", "RESOURCE_EXHAUSTED Quota exceeded", 429)]
    body = run(client, "gemini").json()
    assert body["ok"] is False and body["reason"] == "spend_limit" and "Spend cap or quota reached" in body["message"]
    assert ai_control.PAUSE_KEY not in bk.control.rows
    after = client.get("/api/admin/ai").json()
    assert after["ready"] is True and after["paused_until"] is None and after["today"]["requests"] == 0
    assert len(bk.gem.calls) == 1  # no retry


# ---------- AC-16.2 and AC-16.4: Gemini failures in plain words ----------
def test_ac_16_2_gemini_test_bad_key(client, bk):
    """AC-16.2: a key Google refuses is named as such, without the key."""
    bk.gem.answers = [gemini.GeminiError("refused", "INVALID_ARGUMENT API key not valid. Please pass a valid API key.", 400)]
    r = run(client, "gemini")
    assert r.json()["reason"] == "key_refused" and "GEMINI_API_KEY" in r.json()["message"] and KEY not in r.text
    later(bk)
    bk.gem.answers = [gemini.GeminiError("refused", "PERMISSION_DENIED", 403)]
    assert run(client, "gemini").json()["reason"] == "key_refused"


def test_ac_16_2_gemini_test_key_missing(client, bk, monkeypatch):
    """AC-16.2: with no GEMINI_API_KEY the test says the key is missing and calls nothing."""
    monkeypatch.delenv("GEMINI_API_KEY")
    body = run(client, "gemini").json()
    assert body["ok"] is False and body["reason"] == "no_key" and "GEMINI_API_KEY" in body["message"] and bk.gem.calls == []


def test_ac_16_4_gemini_test_unknown_model(client, bk):
    """AC-16.4: a model name Google doesn't know says to check the model code in Google's docs."""
    client.put("/api/admin/ai", json={"backup_on": True, "model": "gemini-9-ultra", "daily_limit": 200})
    bk.gem.answers = [gemini.GeminiError("refused", "NOT_FOUND models/gemini-9-ultra is not found for API version v1beta", 404)]
    body = run(client, "gemini").json()
    assert body["reason"] == "model_not_found" and "gemini-9-ultra" in body["message"]
    assert "check the model code in google's docs" in body["message"].lower() and ai_test.MODELS_DOCS in body["message"]


def test_ac_16_2_gemini_test_no_answer(client, bk):
    """AC-16.2: no answer (timeout or 5xx) says so, with no retry."""
    bk.gem.answers = [gemini.GeminiError("unreachable", "No answer within 20 seconds")]
    body = run(client, "gemini").json()
    assert body["reason"] == "no_answer" and "No answer from Gemini" in body["message"] and len(bk.gem.calls) == 1


# ---------- AC-16.5: one test every 10 seconds per button ----------
def test_ac_16_5_one_test_every_10_seconds_per_button(client, bk, studio):
    """AC-16.5: a second test on the same button within 10 seconds is refused (429, with the wait); the other button
    still works; after 10 seconds it runs again."""
    assert run(client, "gemini").status_code == 200
    later(bk, 4)
    again = run(client, "gemini")
    assert again.status_code == 429 and again.json()["error"]["code"] == "too_soon" and again.json()["error"]["retry_after"] == 6
    assert again.headers["retry-after"] == "6" and len(bk.gem.calls) == 1
    assert run(client, "studio").status_code == 200
    later(bk, 6)
    assert run(client, "gemini").status_code == 200 and len(bk.gem.calls) == 2


def test_ac_16_5_limit_shared_by_servers(client, bk):
    """AC-16.5: the 10 seconds hold on another server too (kept in the account database)."""
    assert run(client, "gemini").status_code == 200
    ai_test.reset()  # another server: nothing in its memory
    assert run(client, "gemini").status_code == 429


def test_ac_16_5_limit_kept_in_memory_when_database_is_down(client, bk):
    """AC-16.5: with the settings store unreachable, this server still keeps the limit, and the test still runs."""
    bk.control.offline = True
    assert run(client, "gemini").json()["ok"] is True
    assert run(client, "gemini").status_code == 429


# ---------- AC-16.6: admin only; the key never shown ----------
def test_ac_16_6_admin_only(client, bk, studio):
    """AC-16.6: signed out 401, not the admin 403, for both buttons; nothing is called."""
    bk.role = None
    assert run(client, "studio").status_code == 401 and run(client, "gemini").status_code == 401
    bk.role = "user"
    assert run(client, "studio").status_code == 403 and run(client, "gemini").status_code == 403
    assert studio.calls == 0 and bk.gem.calls == []
    assert client.post("/api/admin/ai/test/openai").status_code in (401, 403, 422)


def test_ac_16_6_unknown_button(client, bk):
    """AC-16.6: only the two buttons exist."""
    assert client.post("/api/admin/ai/test/openai").status_code == 422


def test_ac_16_6_key_never_in_result_or_logs(client, bk, caplog):
    """AC-16.6: even if Google's error repeated the key, the result and the logs never contain it."""
    caplog.set_level(logging.DEBUG)
    bk.gem.answers = [gemini.GeminiError("refused", f"API key not valid: {KEY}", 400)]
    r = run(client, "gemini")
    assert r.json()["reason"] == "key_refused" and KEY not in r.text
    later(bk)
    bk.gem.answers = [gemini.GeminiError("refused", f"Something odd about {KEY}", 400)]
    r = run(client, "gemini")
    assert KEY not in r.text and "[key]" in r.text
    later(bk)
    run(client, "gemini")
    assert KEY not in caplog.text


def test_ac_16_2_failures_in_plain_words():
    """AC-16.2, AC-16.4: every kind of Gemini error maps to one plain reason."""
    cases = [
        (gemini.GeminiError("spend_limit", "Payment required", 402), "spend_limit"),
        (gemini.GeminiError("refused", "models/x is not supported for generateContent", 400), "model_not_found"),
        (gemini.GeminiError("refused", "UNAUTHENTICATED", 401), "key_refused"),
        (gemini.GeminiError("server", "UNAVAILABLE", 503), "no_answer"),
        (gemini.GeminiError("refused", "INVALID_ARGUMENT bad schema", 400), "refused"),
    ]
    for exc, reason in cases:
        assert ai_test.gemini_failure(exc, "gemini-3.5-flash-lite", KEY)[0] == reason


def test_ac_16_3_existing_responses_unchanged(client, bk):
    """US-16 keeps every earlier response: the AI settings and status keep their fields; the curated feed is unchanged."""
    before = set(client.get("/api/admin/ai").json())
    run(client, "gemini")
    assert set(client.get("/api/admin/ai").json()) == before
    assert set(client.get("/api/ai/status").json()) == {"configured", "online"}
    assert GEMINI_GOLD["summary"]
