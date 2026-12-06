import { useEffect, useRef, useState } from "react";
import { watchAiStatus } from "./ai-status.js";
import { IconBookmark, IconFeed, IconPrices, IconSettings, IconTopics, IconX } from "./components/Icons";
import { Strip } from "./components/Strip";
import { ThemeSwitch } from "./components/ThemeSwitch";
import { useMe } from "./me";
import { PricesProvider } from "./prices";
import { AdminAI } from "./screens/AdminAI";
import { AdminSources } from "./screens/AdminSources";
import { Feed } from "./screens/Feed";
import { Item } from "./screens/Item";
import { Post } from "./screens/Post";
import { Saved } from "./screens/Saved";
import { Settings } from "./screens/Settings";
import { Topics } from "./screens/Topics";
import { Watchlist } from "./screens/Watchlist";
import { DistillProvider, useDistill } from "./state";
import { pinnedKeys, stripSetting } from "./watch";

export function useHashRoute(): string {
  const [route, setRoute] = useState(() => window.location.hash.replace(/^#/, "") || "/");
  useEffect(() => {
    const on = () => {
      setRoute(window.location.hash.replace(/^#/, "") || "/");
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}

const NAV = [
  { href: "#/", route: "/", label: "Feed", Icon: IconFeed },
  { href: "#/watchlist", route: "/watchlist", label: "Watchlist", Icon: IconPrices }, // replaces Prices (CR-0006)
  { href: "#/saved", route: "/saved", label: "Saved", Icon: IconBookmark },
  { href: "#/topics", route: "/topics", label: "Topics", Icon: IconTopics },
];

function Shell() {
  const route = useHashRoute();
  const { notice, dismissNotice, sync, state } = useDistill();
  const banner = useRef<HTMLDivElement>(null);
  const who = useMe();
  const me = who?.signedIn ? who.name : null;

  useEffect(() => {
    const stop = watchAiStatus({ mount: banner.current, text: "AI is offline right now. New stories show as headlines until it's back." });
    return stop;
  }, []);

  let screen;
  const onWatchlist = route === "/watchlist" || route === "/watchlist/add" || route === "/prices"; // the v0.4.0 Prices link opens it
  const onItem = route.startsWith("/item/");
  if (route.startsWith("/post/")) screen = <Post id={decodeURIComponent(route.slice(6))} />;
  else if (onWatchlist) screen = <Watchlist adding={route === "/watchlist/add"} />;
  else if (onItem) screen = <Item k={decodeURIComponent(route.slice(6))} />;
  else if (route === "/saved") screen = <Saved />;
  else if (route === "/topics") screen = <Topics />;
  else if (route === "/settings") screen = <Settings />; // US-12 (CR-0010)
  else if (route === "/admin/sources") screen = <AdminSources />;
  else if (route === "/admin/ai") screen = <AdminAI />; // US-15 (CR-0013)
  else screen = <Feed />;
  const active = route.startsWith("/post/") ? "/" : onWatchlist || onItem ? "/watchlist" : route === "/settings" || route.startsWith("/admin/") ? "/topics" : route;
  const isFeed = active === "/";

  // AC-10.1, AC-10.11: the strip on every screen, on the Feed only, or off; prices are read only while some are on screen (AC-9.9).
  const setting = stripSetting(state.watchlist);
  const stripOn = pinnedKeys(state.watchlist).length > 0 && (setting === "every" || (setting === "feed" && isFeed));
  const reading = stripOn || onWatchlist || onItem;
  const wide = onWatchlist || route === "/admin/sources";

  return (
    <div className="shell">
      <a className="skip" href="#main">Skip to content</a>
      <div ref={banner} />
      <header className="top">
        <a href="#/" className="wordmark" aria-label="Distill, your feed">
          <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
            <defs><linearGradient id="mark-grad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="var(--teal)" /><stop offset="1" stopColor="var(--cyan)" /></linearGradient></defs>
            <path d="M5 4h14l-5 8v6l-4 2v-8z" fill="url(#mark-grad)" />
          </svg>
          Distill
        </a>
        <nav className="nav-top" aria-label="Main">
          {NAV.map(({ href, route: r, label }) => (
            <a key={r} href={href} aria-current={active === r ? "page" : undefined}>{label}</a>
          ))}
        </nav>
        <div className="who">
          <ThemeSwitch />
          {sync === "pending" && <span className="sync-dot" title="Changes will sync when the connection is back">Not synced yet</span>}
          <a className="icon-btn" href="#/settings" aria-label="Settings" title="Settings" aria-current={route === "/settings" ? "page" : undefined}><IconSettings /></a>
          {me && <><span className="small muted">{me}</span> <a className="small" href="/auth/logout">Sign out</a></>}
        </div>
      </header>
      <PricesProvider active={reading}>
        {stripOn && <div className={onWatchlist ? "strip-slot on-watchlist" : "strip-slot"}><Strip showLink={isFeed} /></div>}
        <main id="main" tabIndex={-1}><div className={wide ? "page wide" : "page"}>{screen}</div></main>
      </PricesProvider>
      {notice && (
        <div className="toast" role="status">
          <span>{notice}</span>
          <button type="button" className="icon-btn" aria-label="Dismiss" onClick={dismissNotice}><IconX /></button>
        </div>
      )}
      <footer className="foot">
        <a href="https://idea-studio-akkiverse.vercel.app">Part of Idea Studio by AkkiVerse</a>
      </footer>
      <nav className="nav-bottom" aria-label="Main">
        {NAV.map(({ href, route: r, label, Icon }) => (
          <a key={r} href={href} aria-current={active === r ? "page" : undefined}><Icon /><span>{label}</span></a>
        ))}
      </nav>
    </div>
  );
}

export function App() {
  return (
    <DistillProvider>
      <Shell />
    </DistillProvider>
  );
}
