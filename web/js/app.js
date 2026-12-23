// Entry point of the page: tabs, global options and startup.

import { WarehouseWorkspace } from "./editor.js";
import { ExperimentsView } from "./experiments_view.js";
import { GlossaryController } from "./explain.js";
import { PyodideClient } from "./pyodide_client.js";
import { SearchReplayView } from "./search_replay.js";

const TABS = ["base", "energy", "search", "experiments"];
const METHOD_EXPLAIN = {
  bt: "method_bt",
  bt_mrv: "method_mrv",
  bt_mrv_fc: "method_fc",
};

const globalAlgoEl = document.getElementById("global-algo");
const globalMethodEl = document.getElementById("global-method");
const globalMethodLabelEl = document.getElementById("global-method-label");
const globalTimeLimitEl = document.getElementById("global-time-limit");
const globalTimeLimitValEl = document.getElementById("global-time-limit-val");
const stopBtnEl = document.getElementById("btn-stop-worker");
const statusPillEl = document.getElementById("pyodide-status");
const statusTextEl = document.getElementById("pyodide-status-text");
const loadingWrapEl = document.getElementById("loading-bar-wrap");
const loadingFillEl = document.getElementById("loading-bar-fill");
const loadingTextEl = document.getElementById("loading-bar-text");
const globalErrEl = document.getElementById("global-error-banner");

let activeTab = "base";
let pyodideReady = false;

// Return the algorithm, solver and time limit chosen in the top bar.
function getGlobalConfig() {
  return {
    algo: globalAlgoEl.value,
    method: globalMethodEl.value,
    timeLimitS: Number(globalTimeLimitEl.value) || 10,
  };
}

// Show the loading and running status.
function updateStatusUi({ state, source, version, loadMs, busy, error }) {
  stopBtnEl.disabled = !busy && state !== "loading";

  if (state === "loading") {
    statusPillEl.className = "status-pill status-loading";
    statusTextEl.textContent = "Starting Pyodide...";
    loadingWrapEl.classList.remove("hidden");
    return;
  }

  if (state === "error") {
    statusPillEl.className = "status-pill status-error";
    statusTextEl.textContent = "Pyodide error";
    loadingWrapEl.classList.add("hidden");
    if (error) {
      globalErrEl.textContent = `Could not start Python in the browser: ${error}`;
      globalErrEl.classList.remove("hidden");
    }
    return;
  }

  if (state === "ready") {
    pyodideReady = true;
    loadingWrapEl.classList.add("hidden");
    globalErrEl.classList.add("hidden");
    const srcLabel = source === "offline" ? "offline copy" : "CDN";
    if (busy) {
      statusPillEl.className = "status-pill status-busy";
      statusTextEl.textContent = `Running Python (${srcLabel})...`;
    } else {
      statusPillEl.className = "status-pill status-ready";
      const sec = typeof loadMs === "number" ? ` · ${(loadMs / 1000).toFixed(1)}s` : "";
      statusTextEl.textContent = `Pyodide ${version || "314.0.8"} · ${srcLabel}${sec}`;
    }
  }
}

const client = new PyodideClient({
  onProgress: ({ percent, message }) => {
    loadingWrapEl.classList.remove("hidden");
    loadingFillEl.style.width = `${Math.max(4, Math.min(100, percent))}%`;
    loadingTextEl.textContent = message;
  },
  onStatusChange: updateStatusUi,
});

const glossary = new GlossaryController();

const workspaces = {
  base: new WarehouseWorkspace({
    mode: "base",
    container: document.getElementById("view-base"),
    client,
    getGlobalConfig,
  }),
  energy: new WarehouseWorkspace({
    mode: "energy",
    container: document.getElementById("view-energy"),
    client,
    getGlobalConfig,
  }),
};

const searchView = new SearchReplayView({
  container: document.getElementById("view-search"),
  client,
  getBaseInstance: () => workspaces.base.instance,
});

const experimentsView = new ExperimentsView({
  container: document.getElementById("view-experiments"),
});

// Pause every replay.
function pauseAllAnimations() {
  workspaces.base.animator.pause();
  workspaces.energy.animator.pause();
  searchView.pause();
}

// Show one tab and hide the others.
function switchTab(tabName) {
  if (!TABS.includes(tabName)) return;
  if (tabName !== activeTab) {
    pauseAllAnimations();
  }
  activeTab = tabName;
  for (const name of TABS) {
    const btn = document.getElementById(`tab-btn-${name}`);
    const panel = document.getElementById(`view-${name}`);
    const isActive = name === tabName;
    if (btn) {
      btn.classList.toggle("active", isActive);
      btn.setAttribute("aria-selected", String(isActive));
    }
    if (panel) {
      panel.classList.toggle("hidden", !isActive);
    }
  }

  if (tabName === "search" && pyodideReady && searchView.source === "current") {
    searchView.syncFromBaseAndRun();
  } else if (tabName === "experiments") {
    experimentsView.ensureLoaded();
  }
}

document.getElementById("tab-nav").addEventListener("click", (ev) => {
  const btn = ev.target.closest("button[data-tab]");
  if (!btn) return;
  switchTab(btn.dataset.tab);
});

globalTimeLimitEl.addEventListener("input", () => {
  globalTimeLimitValEl.textContent = `${globalTimeLimitEl.value}s`;
});

// Link the solver label to its glossary entry.
function syncMethodExplainKey() {
  if (!globalMethodLabelEl) return;
  globalMethodLabelEl.setAttribute("data-explain", METHOD_EXPLAIN[globalMethodEl.value] || "method_fc");
}

// Plan again after a global option changes.
function replanVisibleWorkspaces() {
  if (workspaces.base.instance && workspaces.base.valid) {
    workspaces.base.runPlan();
  }
  if (workspaces.energy.instance && workspaces.energy.valid) {
    workspaces.energy.runPlan();
  }
}

globalAlgoEl.addEventListener("change", replanVisibleWorkspaces);
globalMethodEl.addEventListener("change", () => {
  syncMethodExplainKey();
  replanVisibleWorkspaces();
});
globalTimeLimitEl.addEventListener("change", replanVisibleWorkspaces);
syncMethodExplainKey();

stopBtnEl.addEventListener("click", async () => {
  loadingFillEl.style.width = "10%";
  loadingTextEl.textContent = "Restarting the Pyodide Web Worker...";
  try {
    await client.stopAndRestart();
  } catch (err) {
    globalErrEl.textContent = `Could not restart the worker: ${err.message || err}`;
    globalErrEl.classList.remove("hidden");
  }
});

window.addEventListener("keydown", (ev) => {
  const tag = ev.target && ev.target.tagName;
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
  const ws = workspaces[activeTab];
  if (!ws) return;

  if ((ev.ctrlKey || ev.metaKey) && !ev.altKey) {
    const key = ev.key.toLowerCase();
    if (key === "z" && !ev.shiftKey) {
      ev.preventDefault();
      ws.undo();
    } else if (key === "y" || (key === "z" && ev.shiftKey)) {
      ev.preventDefault();
      ws.redo();
    }
  }
});

// Load the glossary and start Pyodide.
async function bootstrap() {
  const contentPromise = glossary.load("content/glossary.json").catch(() => null);
  try {
    const readyInfo = await client.start();
    const catalog = await client.call("demo_catalog");
    await workspaces.base.initFromCatalog(catalog.base);
    await workspaces.energy.initFromCatalog(catalog.energy);
    await contentPromise;
    if (activeTab === "search") {
      await searchView.syncFromBaseAndRun();
    }
    window.__warehouseApp = {
      readyInfo,
      workspaces,
      searchView,
      experimentsView,
      glossary,
      switchTab,
    };
  } catch (err) {
    globalErrEl.textContent = `Could not load the initial data: ${err.message || err}`;
    globalErrEl.classList.remove("hidden");
  }
}

bootstrap();
