import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { loadLiveData } from "./services/live";
import "./styles.css";

// Load live Supabase data before first paint (bounded so a slow network
// never blocks boot — demo placeholders simply stay in place).
const boot = Promise.race([
  loadLiveData(),
  new Promise<boolean>((resolve) => setTimeout(() => resolve(false), 6000)),
]);

boot.finally(() => {
  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </React.StrictMode>,
  );

  // PWA service worker — enables offline shell on Android.
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js").catch(() => {
        /* offline support is a progressive enhancement */
      });
    });
  }
});
