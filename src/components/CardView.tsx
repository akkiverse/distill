import { memo, useEffect, useRef } from "react";
import { sectionLabel, useCardContext } from "../state";
import { clock, hasTime, publishedLabel, timeAgo } from "../time";
import type { Card } from "../types";
import { Cover } from "./Cover";
import { drawable } from "./Diagram";
import { Figures } from "./FigureChart";
import { IconBookmark } from "./Icons";
import { PointSlides } from "./PointSlides";

const HEADLINE_ONLY: Record<string, string> = {
  offline: "Headline only: AI was offline when this was fetched.",
  not_configured: "Headline only: AI summaries aren't set up yet.",
  error: "Headline only: the AI couldn't summarise this one.",
};

export function SaveButton({ card }: { card: Card }) {
  const { toggleSave } = useCardContext();
  return (
    <button type="button" className="icon-btn save-btn" aria-pressed={card.saved} onClick={(e) => { e.stopPropagation(); void toggleSave(card.id); }}
      aria-label={card.saved ? `Unsave “${card.title}”` : `Save “${card.title}”`}>
      <IconBookmark filled={card.saved} />
    </button>
  );
}

/** AC-8.1, AC-8.2, AC-8.6: the source's publish time in Indian time, the time ago, and "Updated" after a replacement. */
export function WhenPublished({ card }: { card: Card }) {
  const published = hasTime(card.published_at);
  return (
    <span className="when">
      {published ? (
        <>
          <time dateTime={card.published_at!} className="published">{publishedLabel(card.published_at)}</time>
          <span aria-hidden="true">·</span>
          <span>{timeAgo(card.published_at)}</span>
        </>
      ) : (
        <>
          <span className="published">{publishedLabel(null)}</span>
          <span aria-hidden="true">·</span>
          <span>fetched {timeAgo(card.fetched_at)}</span>
        </>
      )}
      {hasTime(card.replaced_at) && <span className="updated-tag">Updated {clock(Date.parse(card.replaced_at))}</span>}
    </span>
  );
}

export const PREPARING = "Detailed points are being prepared"; // AC-13.8
export const NOT_AVAILABLE = "Detailed summary not available for this source"; // AC-13.4

/** AC-13.4, AC-13.8, AC-13.9: what a summarised card without its detailed points says about them. */
export function DetailNote({ card }: { card: Card }) {
  const { aiOnline, detailOff } = useCardContext();
  if (card.detail_status === "ready" || card.ai_status !== "ok" || !card.summary) return null;
  if (card.detail_status === "unavailable") return <p className="detail-note">{NOT_AVAILABLE}</p>;
  if (aiOnline === false || detailOff) return null; // AC-13.9: with the AI away, the card is just as before
  return <p className="detail-note preparing">{PREPARING}</p>;
}

export const hasDetail = (card: Card) => card.detail_status === "ready" && (card.detail_points?.length ?? 0) > 0;

/**
 * One story. In the Feed (`feed`), a story with its detailed summary shows it as bullet-point slides only (AC-13.6);
 * elsewhere (Saved) the card looks as before, with the longer summary in place of the short one (AC-13.5).
 */
function CardViewInner({ card, index = 0, feed = false }: CardProps) {
  const { sections } = useCardContext();
  const summarised = card.ai_status === "ok" && !!card.summary;
  const detailed = summarised && hasDetail(card);
  // AC-17.7: a card slides in the first time it is drawn in a visit, not again when the reader comes back to it.
  const enter = useRef(!drawn.has(card.id));
  useEffect(() => {
    drawn.add(card.id);
  }, [card.id]);
  const cls = `card${summarised ? "" : " plain"}${enter.current ? " enter" : ""}`;
  return (
    <article className={cls} style={enter.current ? { animationDelay: `${Math.min(index, 6) * 40}ms` } : undefined} data-testid="card">
      {summarised && <Cover card={card} />}
      <div className="card-meta">
        <span className="source">{card.source_name}</span>
        <span className="topic">{sectionLabel(card.topic_section, sections)}</span>
        <WhenPublished card={card} />
      </div>
      <h2 className="card-title">
        <a href={`#/post/${card.id}`} className="card-link">{card.title}</a>
      </h2>
      {detailed && feed ? (
        <>
          <p className="ai-label">AI summary</p>
          <PointSlides points={card.detail_points!} title={card.title} href={`#/post/${card.id}`} />
          {!drawable(card.visual) && <Figures figures={card.key_figures} />}
        </>
      ) : summarised ? (
        <>
          <p className="ai-label">AI summary</p>
          <p className="summary">{detailed && card.detail_summary ? card.detail_summary : card.summary}</p>
          <ul className="points">{card.key_points.map((p, i) => <li key={i}>{p}</li>)}</ul>
          {!drawable(card.visual) && <Figures figures={card.key_figures} />}
          {feed && <DetailNote card={card} />}
        </>
      ) : (
        <p className="headline-only">{HEADLINE_ONLY[card.ai_status] ?? HEADLINE_ONLY.offline}</p>
      )}
      <div className="card-foot">
        <a href={card.source_url} target="_blank" rel="noopener noreferrer" className="quiet-link">Open at {card.source_name}</a>
        <SaveButton card={card} />
      </div>
    </article>
  );
}

interface CardProps {
  card: Card;
  index?: number;
  feed?: boolean;
}

/** Cards already drawn in this visit (AC-17.7). */
const drawn = new Set<string>();

/**
 * AC-17.6: a card is redrawn only when its own story changes (or its place among the first few, which sets the entrance
 * delay), never because another card, the refresh progress or a sync changed.
 */
export const CardView = memo(CardViewInner, (a, b) =>
  a.card === b.card && !!a.feed === !!b.feed && Math.min(a.index ?? 0, 6) === Math.min(b.index ?? 0, 6),
);
