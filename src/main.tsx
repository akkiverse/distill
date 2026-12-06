import "@fontsource/sora/latin-600.css";
import "@fontsource/sora/latin-700.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { restoreAfterSignIn } from "./session";
import "./styles.css";

restoreAfterSignIn(); // AC-17.3: back to the screen the reader was on before signing in again

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
