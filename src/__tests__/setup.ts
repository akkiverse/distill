import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";

beforeEach(() => {
  if (typeof window === "undefined") return; // Node-only tests (the sign-in middleware, CR-0015)
  localStorage.clear();
  window.location.hash = "";
  window.scrollTo = () => undefined;
});
afterEach(() => cleanup());
