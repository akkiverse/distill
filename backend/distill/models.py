"""Request and response models (Pydantic v2). The shapes match docs/spec/SPEC.md "Data model"."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AiStatus = Literal["ok", "offline", "not_configured", "error"]
AiBy = Literal["studio", "gemini"]  # which AI made a card (AC-15.3, added CR-0013)
DetailState = Literal["ready", "unavailable"]  # AC-13.4 (added CR-0011)


class Section(BaseModel):
    id: str
    name: str


class Article(BaseModel):
    """A story as a news source gave it: headline and snippet only, never the full text."""

    id: str
    title: str
    snippet: str = ""
    url: str
    source_name: str
    published_at: str | None = None  # ISO 8601, UTC
    section: str  # the section id it was fetched for ("keyword" for keyword searches)
    via: str = ""  # which adapter found it (rss, google-news, gdelt, ...)


class KeyFigure(BaseModel):
    label: str = Field(max_length=80)
    value: float
    unit: str = Field(default="", max_length=24)


class VisualPoint(BaseModel):
    label: str = Field(default="", max_length=40)
    value: float


class Visual(BaseModel):
    """The AI's diagram for a story (AC-11.5, added CR-0008): bars, change (before, after), trend (in time order) or steps."""

    kind: Literal["bars", "change", "trend", "steps"]
    title: str = Field(default="", max_length=70)
    unit: str = Field(default="", max_length=24)
    points: list[VisualPoint] = Field(default_factory=list, max_length=8)
    steps: list[str] = Field(default_factory=list, max_length=5)


class Card(BaseModel):
    id: str
    topic_section: str
    title: str
    source_name: str
    source_url: str
    published_at: str | None = None
    fetched_at: str
    summary: str = Field(default="", max_length=400)
    key_points: list[str] = Field(default_factory=list, max_length=4)
    key_figures: list[KeyFigure] = Field(default_factory=list)
    story_key: str = ""
    relevance: float = 1.0
    saved: bool = False
    saved_changed_at: str | None = None
    ai_status: AiStatus = "ok"
    replaced_at: str | None = None  # when a newer report on the same story replaced an older card (AC-8.6, added CR-0004)
    cover: str = Field(default="", max_length=40)  # the AI's short theme for the cover band (AC-11.4, added CR-0008)
    visual: Visual | None = None  # the AI's diagram (AC-11.5, added CR-0008)
    # US-13 (added CR-0011): the detailed summary written from the article. All absent on cards made by v0.7.0.
    detail_status: DetailState | None = None  # None: not asked yet (or the AI was away); asked once, kept for good
    detail_summary: str = Field(default="", max_length=900)  # the longer summary, about 4 to 5 sentences (AC-13.5)
    detail_points: list[str] = Field(default_factory=list, max_length=10)  # up to 10 bullet points (AC-13.6)
    detail_tries: int = 0  # unusable AI answers so far; after 2 the story keeps its short summary (AC-13.4)
    ai_by: AiBy | None = None  # AC-15.3 (added CR-0013): "studio" or "gemini"; absent on cards made by v0.9.0 and on headline-only cards


class Topics(BaseModel):
    sections: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    updated_at: str | None = None


Theme = Literal["system", "light", "dark"]


class Settings(BaseModel):
    last_refreshed_at: str | None = None
    theme: Theme = "system"
    theme_changed_at: str | None = None  # when the reader last chose a theme (AC-11.3, added CR-0008); absent in v0.5.1 copies
    # AC-12.6, AC-12.7 (added CR-0010): the news sources this person switched off, and when they last changed them.
    # Absent in copies saved by v0.6.1 and earlier: every source on.
    sources_off: list[str] | None = Field(default=None, max_length=300)
    sources_changed_at: str | None = None


StripSetting = Literal["every", "feed", "off"]

WATCHLIST_VERSION = 2  # CR-0006
MAX_ITEMS = 20  # AC-9.2 (changed CR-0006)
MAX_PINNED = 6  # AC-10.3


class Watchlist(BaseModel):
    """The price watchlist (US-9, added CR-0005; version 2 in CR-0006): market keys in display order.

    `keys` holds the first 10 items, as v0.4.0 saved them (and can still read them); `more` holds items 11 to 20.
    `pinned` (in strip order), `strip` and `version` are absent in copies saved by v0.4.0, which `upgrade_watchlist`
    (rules.py) upgrades on load (AC-10.12).
    """

    keys: list[str] = Field(default_factory=list, max_length=10)
    more: list[str] | None = Field(default=None, max_length=10)
    pinned: list[str] | None = Field(default=None, max_length=MAX_PINNED)
    strip: StripSetting | None = None
    version: int | None = None
    updated_at: str | None = None

    def all_keys(self) -> list[str]:
        return list(dict.fromkeys([*self.keys, *(self.more or [])]))[:MAX_ITEMS]


class UserState(BaseModel):
    """Everything kept for one person: synced through the Store, mirrored in the browser."""

    version: int = 1
    topics: Topics = Field(default_factory=Topics)
    cards: list[Card] = Field(default_factory=list)
    settings: Settings = Field(default_factory=Settings)
    watchlist: Watchlist = Field(default_factory=Watchlist)  # absent in copies saved before v0.4.0 (CR-0005)
    updated_at: str | None = None


class RefreshRequest(BaseModel):
    sections: list[str] = Field(min_length=1, max_length=12)
    keywords: list[str] = Field(default_factory=list, max_length=10)
    known_story_keys: list[str] = Field(default_factory=list, max_length=500)
    known_urls: list[str] = Field(default_factory=list, max_length=500)
    curate: bool = False  # True: also curate here (one call); the app curates card by card instead
    sources_off: list[str] = Field(default_factory=list, max_length=300)  # AC-12.7; used only for a signed-in person


class RefreshResponse(BaseModel):
    articles: list[Article]
    failed_sources: list[str]
    cards: list[Card] = Field(default_factory=list)
    ai_status: AiStatus | None = None
    fetched_at: str


class CurateRequest(BaseModel):
    article: Article
    sections: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class CurateResponse(BaseModel):
    card: Card | None  # None: the AI judged the story not useful (relevance below 0.5)
    ai_status: AiStatus


class CurateBatchRequest(BaseModel):
    """AC-15.6 (added CR-0013): all new stories from one refresh, for one Gemini call when Gemini stands in."""

    articles: list[Article] = Field(min_length=1, max_length=15)
    sections: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class CurateBatchItem(BaseModel):
    article_id: str
    card: Card | None
    ai_status: AiStatus


class CurateBatchResponse(BaseModel):
    """mode "studio": Studio AI is answering; nothing here, so the app curates story by story as before (AC-15.1).
    "gemini": every story answered here from one call. "offline" / "error": headline-only cards for every story."""

    mode: Literal["studio", "gemini", "offline", "error"]
    results: list[CurateBatchItem] = Field(default_factory=list)


class MergeRequest(BaseModel):
    cards: list[Card] = Field(default_factory=list)
    new_cards: list[Card] = Field(default_factory=list)


class MergeResponse(BaseModel):
    cards: list[Card]


class StateResponse(BaseModel):
    state: UserState
    synced_at: str
