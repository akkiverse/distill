"""US-15 (added CR-0013): Gemini stands in when Studio AI doesn't answer, within the founder's limits.

Nothing real is called: Studio AI is the conftest mock (or the kit with a mock transport), Gemini is `MockGemini`, and the
settings live in a memory store (plus one test of the real SQL on a throwaway Postgres).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from conftest import NOW, MockCurator, MockSource, article
from distill import ai_control, backup, gemini, prompts, studio_ai
from distill import app as app_mod
from distill.ai_control import MemoryControl
from distill.backup import Backup, RoutedCurator, RoutedDetailer
from distill.curator import StudioAICurator
from distill.detail import StudioAIDetailer
from distill.models import Card

GOLD = article(1, "Gold rises to Rs 76,200 per 10 g", "Gold rose 1.5% from Rs 75,075 on Monday as buyers returned.")
RAIN = article(2, "Monsoon session of Parliament ends", "The session passed 12 bills in 18 sittings.")
CHIPS = article(3, "New chip plant opens in Gujarat", "The plant will employ 2,000 people.")

GEMINI_GOLD = {
    "relevance": 0.9,
    "summary": "Gold rose 1.5% to Rs 76,200 per 10 g.",
    "key_points": ["Gold is at Rs 76,200 per 10 g.", "It was Rs 75,075 before."],
    "key_figures": [{"label": "Today", "value": 76200, "unit": "INR/10 g"}, {"label": "Made up", "value": 99999, "unit": "INR"}],
    "story_key": "gold-price-india",
    "cover": "Gold on the move",
    "visual_kind": "change",
    "visual_title": "Gold price",
    "visual_unit": "INR/10 g",
    "visual_points": [{"label": "Before", "value": 75075}, {"label": "Now", "value": 76200}],
    "visual_steps": [],
}

ARTICLE_TEXT = ("The Reserve Bank of India kept its main lending rate at 6.5% on Friday. " * 300).strip()  # about 21,000 characters
DETAIL_ANSWER = {
    "summary": "The Reserve Bank of India kept its main lending rate at 6.5% on Friday.",
    "points": ["The lending rate stays at 6.5%.", "The decision came on Friday."],
}


@dataclass
class MockGemini:
    """Answers like Gemini would. `answers` are used in order (a dict, a GeminiAnswer or a GeminiError); then `default`."""

    answers: list = field(default_factory=list)
    default: object = None
    calls: list[dict] = field(default_factory=list)
    delay: float = 0.0
    running: int = 0
    most_at_once: int = 0

    async def generate(self, *, model, system, user, schema, max_tokens, seconds):
        self.calls.append({"model": model, "system": system, "user": user, "schema": schema, "max_tokens": max_tokens, "seconds": seconds})
        self.running += 1
        self.most_at_once = max(self.most_at_once, self.running)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            item = self.answers.pop(0) if self.answers else self.default
        finally:
            self.running -= 1
        if isinstance(item, Exception):
            raise item
        if isinstance(item, gemini.GeminiAnswer):
            return item
        return gemini.GeminiAnswer(text="", data=item, finish="STOP", model=model, input_tokens=120, output_tokens=80, thinking_tokens=5)


@dataclass
class MockDetailer:
    answer: dict | None = None
    raise_exc: Exception | None = None
    texts: list[str] = field(default_factory=list)

    async def write(self, title, source_name, text):
        self.texts.append(text)
        if self.raise_exc:
            raise self.raise_exc
        return self.answer or DETAIL_ANSWER


@dataclass
class MockReader:
    text: str = ARTICLE_TEXT
    calls: list[str] = field(default_factory=list)

    async def read(self, url):
        self.calls.append(url)
        return self.text


class Clock:
    def __init__(self) -> None:
        self.at = NOW

    def __call__(self):
        return self.at


@pytest.fixture
def bk(env, monkeypatch):
    """Studio AI (a mock) plus Gemini (a mock) behind the router, with settings in memory."""
    backup.reset()

    class B:
        control = MemoryControl()
        gem = MockGemini(default=GEMINI_GOLD)
        clock = Clock()
        studio_up = True
        checks = 0
        slept: list = []  # noqa: RUF012
        studio = MockCurator()
        detailer = MockDetailer()
        reader = MockReader()
        role = "admin"
        studio_online = True

    b = B()

    async def check():
        b.checks += 1
        return b.studio_up

    async def sleep(s):
        b.slept.append(s)

    def make_backup():
        return Backup(b.control, b.gem, check=check, clock=b.clock, sleep=sleep)

    async def studio_status(quick=False, timeout=None):  # noqa: ASYNC109 (the kit's signature)
        return {"configured": True, "online": b.studio_online}

    b.make = make_backup
    o = app_mod.app.dependency_overrides
    o[app_mod.get_curator] = lambda: RoutedCurator(b.studio, make_backup())
    o[app_mod.get_detailer] = lambda: RoutedDetailer(b.detailer, make_backup())
    o[app_mod.get_reader] = lambda: b.reader
    o[app_mod.get_backup] = make_backup
    o[app_mod.get_studio_status] = lambda: studio_status
    o[app_mod.get_user_role] = lambda: b.role
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTESTKEYabcd1234")
    yield b
    backup.reset()


def curate(client, a=GOLD, sections=("finance",), keywords=()):
    return client.post("/api/feed/curate", json={"article": a.model_dump(), "sections": list(sections), "keywords": list(keywords)}).json()


def batch(client, arts, sections=("finance",), keywords=()):
    return client.post(
        "/api/feed/curate-batch", json={"articles": [a.model_dump() for a in arts], "sections": list(sections), "keywords": list(keywords)}
    ).json()


def detail(client, url="https://news.example.com/rbi"):
    return client.post("/api/feed/detail", json={"url": url, "title": "RBI holds rates", "source_name": "Mock Times"}).json()


def studio_down(bk):
    bk.studio_up = False
    bk.studio.raise_exc = studio_ai.AIUnavailable()


# ---------- AC-15.1: Studio AI first, a 5-second check, skipped for 5 minutes after it fails ----------
def test_ac_15_1_studio_ai_first_and_gemini_not_called(client, bk):
    """AC-15.1: while Studio AI answers, it makes the card exactly as before and Gemini is never called."""
    r = curate(client)
    assert r["ai_status"] == "ok" and r["card"]["ai_by"] == "studio" and r["card"]["summary"] == f"Summary of {GOLD.title}."
    assert bk.studio.calls == [GOLD.id] and bk.gem.calls == []


def test_ac_15_1_check_once_a_minute_while_studio_answers(client, bk):
    """AC-15.1: the short check runs at most once a minute while Studio AI answers, not before every story."""
    for a in (GOLD, RAIN, CHIPS):
        curate(client, a)
    assert bk.checks == 1 and len(bk.studio.calls) == 3


def test_ac_15_1_check_uses_5_seconds_and_kit_defaults_stay(monkeypatch):
    """AC-15.1: Distill's own check waits 5 seconds; the shared kit's defaults are unchanged for other apps."""
    seen = {}

    async def status(quick=False, timeout=None):  # noqa: ASYNC109 (the kit's signature)
        seen.update(quick=quick, timeout=timeout)
        return {"online": True}

    monkeypatch.setattr(studio_ai, "status", status)
    assert asyncio.run(backup.studio_check()) is True
    assert seen == {"quick": True, "timeout": 5.0}
    assert (
        studio_ai.DEFAULT_CONNECT_SECONDS == 20.0 and studio_ai.DEFAULT_TIMEOUT_SECONDS == 90.0 and studio_ai.DEFAULT_STATUS_SECONDS == 12.0
    )


def test_ac_15_1_studio_skipped_for_5_minutes_on_every_server(client, bk):
    """AC-15.1: after the check fails, Gemini answers straight away for 5 minutes, also on other server instances
    (the skip is in the database), and then Studio AI is tried again on its own."""
    bk.studio_up = False
    assert curate(client)["card"]["ai_by"] == "gemini"
    skip = bk.control.rows[ai_control.SKIP_KEY]
    assert skip["until"] == ai_control.iso(NOW + timedelta(minutes=5))
    curate(client, RAIN)
    assert bk.checks == 1 and bk.studio.calls == []  # no new check, no Studio AI call
    backup.reset()  # another server instance: nothing in its memory
    curate(client, CHIPS)
    assert bk.checks == 1 and bk.studio.calls == []  # it read the skip from the database
    backup.reset()
    bk.clock.at = NOW + timedelta(minutes=5, seconds=1)
    bk.studio_up = True
    r = curate(client, CHIPS)
    assert bk.checks == 2 and r["card"]["ai_by"] == "studio"  # back on Studio AI with no manual switch


def test_ac_15_1_studio_failing_mid_call_hands_over_to_gemini(client, bk):
    """AC-15.1: a Studio AI call with no answer (connection error, timeout, 5xx) goes to Gemini and starts the skip."""
    bk.studio.raise_exc = studio_ai.AIUnavailable()
    r = curate(client)
    assert r["ai_status"] == "ok" and r["card"]["ai_by"] == "gemini" and len(bk.gem.calls) == 1
    assert ai_control.SKIP_KEY in bk.control.rows


def test_ac_15_1_studio_answers_through_the_real_kit_unchanged(client, bk, monkeypatch):
    """AC-15.1: through the real kit, the same model settings and prompt go to Studio AI as before, and a server that
    can't be reached (connection error) hands over to Gemini."""
    monkeypatch.setenv("AI_ENDPOINTS", "https://ai.test")
    monkeypatch.setenv("AI_GATEWAY_KEY", "test-key")
    monkeypatch.setattr(studio_ai, "_shared", None, raising=False)
    sent = []

    def handler(req):
        sent.append(req)
        raise httpx.ConnectError("no route")

    monkeypatch.setattr(studio_ai, "TRANSPORT", httpx.MockTransport(handler))
    bk.studio = StudioAICurator()
    r = curate(client)
    assert r["card"]["ai_by"] == "gemini"
    import json

    body = json.loads(sent[0].content)
    assert body["messages"][0]["content"] == prompts.SYSTEM and body["format"] == prompts.SCHEMA and body["options"]["temperature"] == 0


# ---------- AC-15.2: Gemini only when Studio AI doesn't answer; the same checks ----------
def test_ac_15_2_bad_studio_answer_is_not_sent_to_gemini(client, bk):
    """AC-15.2: a bad Studio AI answer is handled as before (headline-only, "error") and never goes to Gemini."""
    bk.studio.raise_exc = studio_ai.AIError("bad", code="ai_bad_answer")
    r = curate(client)
    assert r["ai_status"] == "error" and bk.gem.calls == []
    bk.studio.raise_exc = None
    bk.studio.verdicts = {GOLD.id: {"relevance": "lots"}}
    r = curate(client)
    assert r["ai_status"] == "error" and bk.gem.calls == []


def test_ac_15_2_gemini_answers_get_the_same_checks(client, bk):
    """AC-15.2: Gemini's cards pass the same checks: invented numbers dropped, cover theme and diagram checked."""
    studio_down(bk)
    c = curate(client)["card"]
    assert [f["value"] for f in c["key_figures"]] == [76200]  # 99999 isn't in the story
    assert c["cover"] == "Gold on the move"
    assert c["visual"]["kind"] == "change" and [p["value"] for p in c["visual"]["points"]] == [75075, 76200]
    assert c["summary"] and len(c["key_points"]) == 2


def test_ac_15_2_gemini_writes_detailed_summaries(client, bk):
    """AC-15.2, AC-15.7: detailed summaries come from Gemini too, from at most 8,000 characters of the article,
    while Studio AI is still given the article as before."""
    bk.gem.default = DETAIL_ANSWER
    r = detail(client)
    assert r["status"] == "ready" and bk.detailer.texts == [ARTICLE_TEXT] and bk.gem.calls == []
    bk.studio_up = False
    backup.reset()
    r = detail(client, "https://news.example.com/other")
    assert r["status"] == "ready" and r["points"] == DETAIL_ANSWER["points"]
    sent = bk.gem.calls[0]["user"]
    assert sent.endswith(ARTICLE_TEXT[:8000]) and ARTICLE_TEXT[:8001] not in sent
    assert bk.gem.calls[0]["system"] == prompts.DETAIL_SYSTEM


# ---------- AC-15.3: which AI made each card ----------
def test_ac_15_3_each_card_records_its_ai(client, bk):
    """AC-15.3: "studio" or "gemini" on each summarised card; nothing on a headline-only card."""
    assert curate(client)["card"]["ai_by"] == "studio"
    studio_down(bk)
    assert curate(client, RAIN)["card"]["ai_by"] == "gemini"
    bk.control.rows[ai_control.PAUSE_KEY] = {"until": ai_control.iso(NOW + timedelta(minutes=10)), "reason": "x", "at": ai_control.iso(NOW)}
    ai_control.forget_cache()
    r = curate(client, CHIPS)
    assert r["ai_status"] == "offline" and r["card"]["ai_by"] is None


# ---------- AC-15.4: neither AI: headline-only cards and the offline note ----------
def test_ac_15_4_both_away_gives_headline_cards_without_calls(client, bk):
    """AC-15.4: with Studio AI away and Gemini paused, cards are headline-only ("offline") and Gemini isn't called."""
    studio_down(bk)
    bk.control.rows[ai_control.PAUSE_KEY] = {"until": ai_control.iso(NOW + timedelta(minutes=10)), "reason": "x", "at": ai_control.iso(NOW)}
    for a in (GOLD, RAIN):
        r = curate(client, a)
        assert r["ai_status"] == "offline" and r["card"]["summary"] == ""
    assert bk.gem.calls == []
    assert detail(client)["status"] == "offline"


def test_ac_15_4_switched_off_or_no_key_means_offline(client, bk):
    """AC-15.4: Gemini switched off on the admin screen, or no Gemini at all: headline-only as today."""
    studio_down(bk)
    bk.control.rows[ai_control.SETTINGS_KEY] = {"backup_on": False}
    assert curate(client)["ai_status"] == "offline" and bk.gem.calls == []
    curator = RoutedCurator(None, Backup(MemoryControl(), None))
    with pytest.raises(studio_ai.AIUnavailable):
        asyncio.run(curator.judge(GOLD, ["finance"], []))


def test_ac_15_4_status_says_online_while_gemini_can_answer(client, bk):
    """AC-15.4: /api/ai/status keeps its shape and says online while Gemini can stand in, so readers see no offline note."""
    bk.studio_online = False
    r = client.get("/api/ai/status").json()
    assert r == {"configured": True, "online": True}
    bk.control.rows[ai_control.SETTINGS_KEY] = {"backup_on": False}
    ai_control.forget_cache()
    assert client.get("/api/ai/status").json() == {"configured": True, "online": False}
    bk.studio_online = True
    assert client.get("/api/ai/status").json() == {"configured": True, "online": True}


def test_ac_15_4_status_without_gemini_is_as_before(client, env, monkeypatch):
    """AC-15.4, AC-15.12: with no Gemini key, /api/ai/status answers exactly what Studio AI's status says."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("AI_ENDPOINTS", raising=False)
    assert client.get("/api/ai/status").json() == {"configured": False, "online": False}
    assert client.get("/api/ai/studio-status").json() == {"configured": False, "online": False}


# ---------- AC-15.5: low-cost Gemini calls ----------
def test_ac_15_5_thinking_and_temperature_per_model():
    """AC-15.5: minimal thinking where the model allows; temperature 0 only for models that still use it (ADR-0010)."""
    f = gemini.thinking_and_temperature
    assert f("gemini-3.5-flash-lite") == {"thinking_config": {"thinking_level": "minimal"}}
    assert f("gemini-3.6-flash") == {"thinking_config": {"thinking_level": "minimal"}}
    assert f("gemini-3-pro-preview") == {"thinking_config": {"thinking_level": "low"}}
    assert f("gemini-2.5-flash-lite") == {"thinking_config": {"thinking_budget": 0}, "temperature": 0}
    assert f("gemini-2.5-pro") == {"thinking_config": {"thinking_budget": 128}, "temperature": 0}
    assert f("gemini-2.0-flash") == {"temperature": 0}


class _FakeModels:
    def __init__(self, outcome):
        self.outcome = outcome
        self.seen = {}

    async def generate_content(self, *, model, contents, config):
        self.seen = {"model": model, "contents": contents, "config": config}
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def _fake_client(monkeypatch, outcome):
    from google import genai

    models = _FakeModels(outcome)
    made = {}

    class FakeClient:
        def __init__(self, api_key, http_options):
            made.update(api_key=api_key, timeout=http_options.timeout)

            class Aio:
                pass

            self.aio = Aio()
            self.aio.models = models

    monkeypatch.setattr(genai, "Client", FakeClient)
    return models, made


def test_ac_15_5_google_adapter_builds_a_low_cost_request(monkeypatch):
    """AC-15.5: the official package's async client; system prompt apart; JSON with a schema; minimal thinking; the
    output limit; no temperature for Gemini 3.5; token use read from the answer."""
    from google.genai import types

    resp = types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=[types.Part(text='{"a": 1}')]), finish_reason="STOP")],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=300, candidates_token_count=40, thoughts_token_count=7
        ),
    )
    models, made = _fake_client(monkeypatch, resp)
    out = asyncio.run(
        gemini.GoogleGemini("k-123").generate(
            model="gemini-3.5-flash-lite", system="SYS", user="USER", schema={"type": "object"}, max_tokens=600, seconds=30
        )
    )
    cfg = models.seen["config"]
    assert models.seen["model"] == "gemini-3.5-flash-lite" and models.seen["contents"] == "USER"
    assert (
        cfg.system_instruction == "SYS" and cfg.response_mime_type == "application/json" and cfg.response_json_schema == {"type": "object"}
    )
    assert cfg.max_output_tokens == 600 and cfg.temperature is None and cfg.thinking_config.thinking_level == types.ThinkingLevel.MINIMAL
    assert made == {"api_key": "k-123", "timeout": 30000}
    assert out.data == {"a": 1} and (out.input_tokens, out.output_tokens, out.thinking_tokens) == (300, 40, 7) and out.finish == "STOP"


@pytest.mark.parametrize(
    ("code", "status", "kind"),
    [(429, "RESOURCE_EXHAUSTED", "spend_limit"), (402, "PAYMENT_REQUIRED", "spend_limit"), (503, "UNAVAILABLE", "server"),
     (500, "INTERNAL", "server"), (504, "DEADLINE_EXCEEDED", "unreachable"), (404, "NOT_FOUND", "refused"), (400, "INVALID_ARGUMENT", "refused")],
)  # fmt: skip
def test_ac_15_5_google_errors_are_sorted(monkeypatch, code, status, kind):
    """AC-15.5, AC-15.8: Gemini's errors are sorted into pause, one retry, or give up."""
    from google.genai import errors

    cls = errors.ServerError if code >= 500 else errors.ClientError
    _fake_client(monkeypatch, cls(code, {"error": {"code": code, "message": "nope", "status": status}}))
    with pytest.raises(gemini.GeminiError) as got:
        asyncio.run(
            gemini.GoogleGemini("k").generate(model="gemini-3.5-flash-lite", system="s", user="u", schema={}, max_tokens=10, seconds=5)
        )
    assert got.value.kind == kind and got.value.status == code


def test_ac_15_5_output_limits(client, bk):
    """AC-15.5: at most 600 output tokens for one story, 2,500 for a batch and 1,200 for a detailed summary."""
    studio_down(bk)
    curate(client)
    batch(client, [RAIN, CHIPS])
    bk.gem.default = DETAIL_ANSWER
    detail(client)
    assert [c["max_tokens"] for c in bk.gem.calls] == [600, 2500, 1200]
    assert bk.gem.calls[0]["schema"] == prompts.GEMINI_SCHEMA and bk.gem.calls[1]["schema"] == prompts.GEMINI_BATCH_SCHEMA
    assert all(c["model"] == "gemini-3.5-flash-lite" for c in bk.gem.calls)


def test_ac_15_5_schemas_are_flat():
    """AC-15.5: no object inside an object at the top of the answer; the diagram's fields are flat."""
    props = prompts.GEMINI_SCHEMA["properties"]
    assert all(p["type"] != "object" for p in props.values())
    assert prompts.unflatten(GEMINI_GOLD)["visual"]["kind"] == "change"


def test_ac_15_5_at_most_three_requests_at_once(bk):
    """AC-15.5: at most 3 Gemini requests at once."""
    bk.gem.delay = 0.02
    b = bk.make()

    async def run():
        await asyncio.gather(*(b.ask(system="s", user="u", schema={}, max_tokens=10) for _ in range(7)))

    asyncio.run(run())
    assert len(bk.gem.calls) == 7 and bk.gem.most_at_once == 3


def test_ac_15_5_token_use_logged_and_counted_never_the_key(client, bk, caplog):
    """AC-15.5: input, output and thinking tokens are logged after every call and added to the day's totals; the key never."""
    studio_down(bk)
    with caplog.at_level(logging.INFO):
        curate(client)
    text = caplog.text
    assert "120 input, 80 output, 5 thinking tokens" in text and "AIzaTESTKEYabcd1234" not in text
    used = bk.control.days[ai_control.today_ist(NOW).isoformat()]
    assert (used.requests, used.input_tokens, used.output_tokens, used.thinking_tokens, used.stories) == (1, 120, 80, 5, 1)


# ---------- AC-15.6: one call for a whole refresh ----------
def test_ac_15_6_batch_is_one_call_mapped_back_by_id(client, bk):
    """AC-15.6: every new story from one refresh in one Gemini call, each with an id; the answers are mapped back;
    a story below 0.5 (only id and relevance) is dropped; a story missing from the reply gets a headline-only card."""
    studio_down(bk)
    bk.gem.default = {"stories": [{"id": "2", "relevance": 0.2}, {"id": "1", **GEMINI_GOLD}]}
    r = batch(client, [GOLD, RAIN, CHIPS])
    assert len(bk.gem.calls) == 1 and r["mode"] == "gemini"
    by = {x["article_id"]: x for x in r["results"]}
    assert by[GOLD.id]["card"]["ai_by"] == "gemini" and by[GOLD.id]["card"]["title"] == GOLD.title
    assert by[RAIN.id] == {"article_id": RAIN.id, "card": None, "ai_status": "ok"}
    assert by[CHIPS.id]["ai_status"] == "error" and by[CHIPS.id]["card"]["summary"] == ""
    user = bk.gem.calls[0]["user"]
    assert "id: 1\n" in user and "id: 3\n" in user and GOLD.title in user and CHIPS.title in user
    assert bk.gem.calls[0]["system"] == prompts.GEMINI_BATCH_SYSTEM


def test_ac_15_6_batch_while_studio_answers_changes_nothing(client, bk):
    """AC-15.6, AC-15.1: while Studio AI answers, the batch route answers "studio" with nothing, and calls no AI."""
    r = batch(client, [GOLD, RAIN])
    assert r == {"mode": "studio", "results": []} and bk.gem.calls == [] and bk.studio.calls == []


def test_ac_15_6_cut_off_answer_keeps_complete_stories(client, bk):
    """AC-15.6: an answer cut off by the token limit keeps the complete stories; the cut-off one is headline-only."""
    import json

    studio_down(bk)
    full = json.dumps({"stories": [{"id": "1", **GEMINI_GOLD}, {"id": "2", **GEMINI_GOLD, "summary": "The session ended."}]})
    cut = full[: full.rfind('"cover"')]
    bk.gem.default = gemini.GeminiAnswer(text=cut, data=None, finish="MAX_TOKENS")
    r = batch(client, [GOLD, RAIN])
    by = {x["article_id"]: x for x in r["results"]}
    assert by[GOLD.id]["ai_status"] == "ok" and by[RAIN.id]["ai_status"] == "error" and len(bk.gem.calls) == 1


def test_ac_15_6_unknown_and_repeated_ids_are_ignored(client, bk):
    """AC-15.6: ids that weren't sent, or come twice, can't put an answer on another story."""
    studio_down(bk)
    bk.gem.default = {"stories": [{"id": "1", **GEMINI_GOLD}, {"id": "1", **GEMINI_GOLD, "summary": "Again."}, {"id": "9", **GEMINI_GOLD}]}
    r = batch(client, [GOLD])
    assert [x["card"]["summary"] for x in r["results"]] == [GEMINI_GOLD["summary"]]


def test_ac_15_6_unusable_batch_answer_gives_headline_cards(client, bk):
    """AC-15.6: an answer with no usable stories gives headline-only cards ("error"), with no extra calls."""
    studio_down(bk)
    bk.gem.default = gemini.GeminiAnswer(text="not json", data=None, finish="STOP")
    r = batch(client, [GOLD, RAIN])
    assert r["mode"] == "error" and {x["ai_status"] for x in r["results"]} == {"error"} and len(bk.gem.calls) == 1


def test_ac_15_6_refresh_with_curate_batches_on_gemini(client, bk):
    """AC-15.6: /api/feed/refresh with curate: true also uses one Gemini call for the whole refresh."""
    studio_down(bk)
    bk.gem.default = {"stories": [{"id": "1", **GEMINI_GOLD}, {"id": "2", **GEMINI_GOLD, "summary": "Twelve bills passed."}]}
    bk_sources = [MockSource("Mock", [GOLD, RAIN])]
    app_mod.app.dependency_overrides[app_mod.get_source_factory] = lambda: lambda *a, **k: bk_sources
    body = client.post("/api/feed/refresh", json={"sections": ["finance"], "keywords": [], "curate": True}).json()
    assert len(bk.gem.calls) == 1 and body["ai_status"] == "ok" and len(body["cards"]) == 2


# ---------- AC-15.7: detailed summaries and the cache ----------
def test_ac_15_7_detailed_summary_cached_for_the_next_reader(client, bk):
    """AC-15.7: a second reader opening the same story while Gemini stands in causes no call and no page read."""
    studio_down(bk)
    bk.gem.default = DETAIL_ANSWER
    assert detail(client)["status"] == "ready"
    reads = len(bk.reader.calls)
    r = detail(client)
    assert r["status"] == "ready" and r["points"] == DETAIL_ANSWER["points"]
    assert len(bk.gem.calls) == 1 and len(bk.reader.calls) == reads
    key = backup.detail_key("https://news.example.com/rbi")
    assert bk.control.cache[key][0] == NOW + timedelta(hours=36)


def test_ac_15_7_studio_summary_saves_a_gemini_call_later(client, bk):
    """AC-15.7: a detailed summary Studio AI made is kept too, so Gemini needn't make it again while Studio AI is away."""
    assert detail(client)["status"] == "ready" and bk.gem.calls == []
    bk.studio_up = False
    backup.reset()
    assert detail(client)["status"] == "ready" and bk.gem.calls == []


def test_ac_15_7_cache_expires(client, bk):
    """AC-15.7: after 36 hours the cached summary isn't used."""
    studio_down(bk)
    bk.gem.default = DETAIL_ANSWER
    detail(client)
    bk.clock.at = NOW + timedelta(hours=37)
    backup.reset()
    detail(client)
    assert len(bk.gem.calls) == 2


def test_ac_15_7_curation_shared_only_for_the_same_topics(client, bk):
    """AC-15.7: a Gemini curation is reused only for a reader with the same sections and keywords."""
    studio_down(bk)
    curate(client, GOLD, ["finance"], ["gold"])
    curate(client, GOLD, ["finance"], ["Gold"])
    assert len(bk.gem.calls) == 1
    curate(client, GOLD, ["finance"], ["silver"])
    curate(client, GOLD, ["india"], ["gold"])
    assert len(bk.gem.calls) == 3


# ---------- AC-15.8: spend protection ----------
@pytest.mark.parametrize("code", [429, 402])
def test_ac_15_8_spend_limit_pauses_15_minutes_without_retry(client, bk, code):
    """AC-15.8: 429 RESOURCE_EXHAUSTED or 402: no retry; Gemini paused 15 minutes for every server; readers get
    headline-only cards; the admin screen shows the real reason."""
    studio_down(bk)
    bk.gem.answers = [gemini.GeminiError("spend_limit", "RESOURCE_EXHAUSTED Quota exceeded", code)]
    r = curate(client)
    assert r["ai_status"] == "offline" and len(bk.gem.calls) == 1 and bk.slept == []
    pause = bk.control.rows[ai_control.PAUSE_KEY]
    assert pause["until"] == ai_control.iso(NOW + timedelta(minutes=15)) and str(code) in pause["reason"]
    backup.reset()  # another server
    assert curate(client, RAIN)["ai_status"] == "offline" and len(bk.gem.calls) == 1
    admin = client.get("/api/admin/ai").json()
    assert admin["paused_until"] == pause["until"] and str(code) in admin["pause_reason"] and admin["ready"] is False
    bk.clock.at = NOW + timedelta(minutes=15, seconds=1)
    backup.reset()
    assert curate(client, CHIPS)["ai_status"] == "ok" and len(bk.gem.calls) == 2


def test_ac_15_8_server_error_one_retry_after_2_seconds(client, bk):
    """AC-15.8: on 500 or 503, one retry after 2 seconds, then give up."""
    studio_down(bk)
    bk.gem.answers = [gemini.GeminiError("server", "UNAVAILABLE", 503)]
    assert curate(client)["ai_status"] == "ok" and len(bk.gem.calls) == 2 and bk.slept == [2.0]
    bk.gem.answers = [gemini.GeminiError("server", "INTERNAL", 500), gemini.GeminiError("server", "INTERNAL", 500)]
    assert curate(client, RAIN)["ai_status"] == "offline" and len(bk.gem.calls) == 4 and bk.slept == [2.0, 2.0]
    assert ai_control.PAUSE_KEY not in bk.control.rows


def test_ac_15_8_other_errors_no_retry_and_shown_to_admin(client, bk):
    """AC-15.8, AC-15.11: other errors (wrong model, refused key) aren't retried; the admin screen shows the last error."""
    studio_down(bk)
    bk.gem.answers = [gemini.GeminiError("refused", "NOT_FOUND models/gemini-9 is not found", 404)]
    assert curate(client)["ai_status"] == "offline" and len(bk.gem.calls) == 1
    admin = client.get("/api/admin/ai").json()
    assert admin["last_error"].startswith("404: NOT_FOUND") and admin["last_error_at"] == ai_control.iso(NOW)


def test_ac_15_8_daily_limit(client, bk):
    """AC-15.8: the daily request limit (a batch counts as one); at the limit, headline-only cards and no call."""
    studio_down(bk)
    bk.control.rows[ai_control.SETTINGS_KEY] = {"daily_limit": 2}
    bk.gem.default = {"stories": [{"id": "1", **GEMINI_GOLD}]}
    batch(client, [GOLD, RAIN, CHIPS])  # one request for three stories
    bk.gem.default = GEMINI_GOLD
    curate(client, RAIN, ["india"])
    assert len(bk.gem.calls) == 2
    assert curate(client, CHIPS, ["india"])["ai_status"] == "offline" and len(bk.gem.calls) == 2
    bk.studio_online = False
    assert client.get("/api/ai/status").json()["online"] is False  # neither can answer: the offline note shows
    bk.clock.at = NOW + timedelta(days=1)
    backup.reset()
    assert curate(client, CHIPS, ["india"])["ai_status"] == "ok"


def test_ac_15_8_unreadable_settings_mean_no_gemini(client, bk):
    """AC-15.8: if the settings can't be read, the limit can't be kept, so Gemini isn't used (headline-only)."""
    studio_down(bk)
    bk.control.offline = True
    assert curate(client)["ai_status"] == "offline" and bk.gem.calls == []


# ---------- AC-15.9 to AC-15.11: the AI settings screen ----------
def test_ac_15_9_admin_only(client, bk):
    """AC-15.9: the AI settings API follows the News sources sign-in rule: signed out 401, not the admin 403."""
    bk.role = None
    assert client.get("/api/admin/ai").status_code == 401
    bk.role = "user"
    assert client.get("/api/admin/ai").status_code == 403
    assert client.put("/api/admin/ai", json={"backup_on": False, "model": "gemini-3.5-flash-lite", "daily_limit": 5}).status_code == 403
    bk.role = "admin"
    assert client.get("/api/admin/ai").status_code == 200


def test_ac_15_9_switch_off_stops_gemini(client, bk):
    """AC-15.9: the Backup AI switch (On by default); Off means Gemini is never called."""
    assert client.get("/api/admin/ai").json()["backup_on"] is True
    r = client.put("/api/admin/ai", json={"backup_on": False, "model": "gemini-3.5-flash-lite", "daily_limit": 200}).json()
    assert r["backup_on"] is False and r["ready"] is False and r["not_ready_reason"] == "switched_off" and r["updated_at"]
    studio_down(bk)
    assert curate(client)["ai_status"] == "offline" and bk.gem.calls == []


def test_ac_15_10_key_shown_only_as_its_last_four(client, bk, monkeypatch):
    """AC-15.10: the key comes only from GEMINI_API_KEY; the screen shows only that it is set and its last four characters."""
    r = client.get("/api/admin/ai")
    assert r.json()["key_set"] is True and r.json()["key_hint"] == "1234" and "AIzaTESTKEYabcd1234" not in r.text
    monkeypatch.delenv("GEMINI_API_KEY")
    r = client.get("/api/admin/ai").json()
    assert r["key_set"] is False and r["key_hint"] == ""


def test_ac_15_10_model_name_default_and_editable(client, bk):
    """AC-15.10: the model name is gemini-3.5-flash-lite by default, can be changed, and is checked before saving."""
    assert client.get("/api/admin/ai").json()["model"] == "gemini-3.5-flash-lite"
    bad = client.put("/api/admin/ai", json={"backup_on": True, "model": "Gemini 3!", "daily_limit": 200})
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "bad_model"
    ok = client.put("/api/admin/ai", json={"backup_on": True, "model": "gemini-3.6-flash", "daily_limit": 50}).json()
    assert ok["model"] == "gemini-3.6-flash" and ok["daily_limit"] == 50
    studio_down(bk)
    curate(client)
    assert bk.gem.calls[0]["model"] == "gemini-3.6-flash"
    assert client.put("/api/admin/ai", json={"backup_on": True, "model": "gemini-3.6-flash", "daily_limit": 9999}).status_code == 422


def test_ac_15_11_screen_shows_todays_use_and_studio(client, bk):
    """AC-15.11: today's Gemini requests, tokens and stories, and whether Studio AI answers now (and its skip)."""
    studio_down(bk)
    curate(client)
    bk.studio_online = False
    r = client.get("/api/admin/ai").json()
    assert r["today"] == {
        "day": "2026-11-25", "requests": 1, "daily_limit": 200, "input_tokens": 120, "output_tokens": 80, "thinking_tokens": 5, "stories": 1,
    }  # fmt: skip
    assert r["studio"] == {"configured": True, "online": False, "skipped_until": ai_control.iso(NOW + timedelta(minutes=5))}
    assert r["last_ok_at"] == ai_control.iso(NOW) and r["saved_in_database"] is False


def test_ac_15_11_settings_unreachable_on_save(client, bk):
    """AC-15.11: if the settings can't be saved, nothing changes and the admin is told to try again."""
    bk.control.offline = True
    r = client.put("/api/admin/ai", json={"backup_on": False, "model": "gemini-3.5-flash-lite", "daily_limit": 200})
    assert r.status_code == 503 and r.json()["error"]["code"] == "ai_settings_offline"


# ---------- AC-15.12: everything else works as before ----------
def test_ac_15_12_without_a_key_everything_is_as_before(monkeypatch):
    """AC-15.12: with no GEMINI_API_KEY, the live curator and detailer are the plain Studio AI ones, as in v0.9.0."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("AI_ENDPOINTS", "https://ai.test")
    assert type(backup.live_curator()) is StudioAICurator and type(backup.live_detailer()) is StudioAIDetailer
    monkeypatch.delenv("AI_ENDPOINTS")
    assert backup.live_curator() is None and backup.live_detailer() is None
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTESTKEYabcd1234")
    assert isinstance(backup.live_curator(), RoutedCurator) and isinstance(backup.live_detailer(), RoutedDetailer)


def test_ac_15_12_batch_route_with_plain_studio_curator(client, env):
    """AC-15.12: with the plain Studio AI curator, the batch route says "studio" and the app curates story by story."""
    r = client.post("/api/feed/curate-batch", json={"articles": [GOLD.model_dump()], "sections": ["finance"]}).json()
    assert r == {"mode": "studio", "results": []} and env.curator.calls == []


def test_ac_15_12_response_shapes_unchanged(client, bk):
    """AC-15.12: every response the app already uses keeps its fields; cards only gain the optional ai_by."""
    r = curate(client)
    assert set(r) == {"card", "ai_status"}
    v090_fields = set(Card.model_fields) - {"ai_by"}
    assert set(r["card"]) == v090_fields | {"ai_by"}
    assert set(detail(client)) == {"status", "summary", "points"}
    assert set(client.get("/api/ai/status").json()) == {"configured", "online"}


def test_ac_15_12_cards_from_v0_9_0_and_back():
    """AC-15.12: cards saved by v0.9.0 (no ai_by) load; v0.9.0 reads a new card by ignoring ai_by."""
    old = {
        "id": "a",
        "topic_section": "finance",
        "title": "T",
        "source_name": "S",
        "source_url": "https://x.example/a",
        "fetched_at": "2026-11-25T09:00:00Z",
    }
    assert Card.model_validate(old).ai_by is None
    new = Card.model_validate({**old, "ai_by": "gemini"}).model_dump(mode="json")
    assert Card.model_validate({k: v for k, v in new.items() if k != "ai_by"}).title == "T"


# ---------- the real SQL ----------
async def test_ac_15_8_postgres_state_shared_by_servers(pg_admin_url):
    """AC-15.8, AC-15.7, AC-15.1: settings, pause, the atomic daily count, token totals and the cache in Postgres."""
    import psycopg

    with psycopg.connect(pg_admin_url, autocommit=True) as conn:
        conn.execute("drop table if exists distill_ai_usage, distill_ai_cache")
    a = ai_control.PostgresControl(pg_admin_url)
    b = ai_control.PostgresControl(pg_admin_url)  # another server
    await a.save(ai_control.SETTINGS_KEY, {"backup_on": False, "model": "gemini-3.5-flash-lite", "daily_limit": 3})
    assert (await b.load(ai_control.SETTINGS_KEY))["backup_on"] is False
    day = ai_control.today_ist(NOW)
    got = await asyncio.gather(*(c.reserve(day, 3) for c in (a, b, a, b, a)))
    assert sorted(got) == [False, False, True, True, True]
    assert await a.reserve(day, 0) is False
    await b.add_usage(day, input_tokens=10, output_tokens=4, thinking_tokens=1, stories=2)
    await a.add_usage(day, input_tokens=5)
    u = await a.usage(day)
    assert (u.requests, u.input_tokens, u.output_tokens, u.thinking_tokens, u.stories) == (3, 15, 4, 1, 2)
    now = datetime.now(UTC)  # the database drops entries older than its own clock
    await a.cache_put("detail:x", "detail", {"summary": "s", "points": ["a", "b"]}, now + timedelta(hours=36))
    assert await b.cache_get("detail:x", now) == {"summary": "s", "points": ["a", "b"]}
    assert await b.cache_get("detail:x", now + timedelta(hours=37)) is None
    with pytest.raises(ai_control.ControlUnavailable):
        await ai_control.PostgresControl("postgresql://nobody@127.0.0.1:9/none", connect_timeout=1).load("x")
