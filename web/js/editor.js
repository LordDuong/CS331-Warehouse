/**
 * Thành phần trình sửa kho dùng chung cho View 1 (Base) và View 2 (Base + pin) (MS15 §4.3).
 * Mỗi view giữ một bản thể độc lập với lịch sử undo/redo (tối đa 100 bước), trạng thái
 * kiểm hợp lệ tức thì, kịch bản demo và kết quả lập lịch riêng.
 */

import { RobotAnimator } from "./anim.js";
import {
  buildTaskColorMap,
  renderBatteryChart,
  renderGanttChart,
  renderRobotOverlay,
  renderWarehouseGrid,
  updateChartPlayhead,
} from "./charts.js";
import { CancelledError } from "./pyodide_client.js";
import {
  formatStepComparison,
  renderAlgoCompareTable,
  renderEnergyPathCompareTable,
  renderEnergyPathOutput,
  renderResultsSection,
} from "./results.js";

const ALGO_DISPLAY = {
  bfs: "BFS",
  dfs: "DFS",
  ucs: "UCS",
  greedy: "Greedy",
  astar: "A*",
};
const NON_OPTIMAL_ALGOS = new Set(["bfs", "dfs", "greedy"]);

const MAX_HISTORY = 100;

function deepClone(obj) {
  return JSON.parse(JSON.stringify(obj));
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function findTerrainChar(instance, targetKind, fallback) {
  const terrain = instance.terrain || {};
  for (const [ch, kind] of Object.entries(terrain)) {
    if (kind === targetKind) return ch;
  }
  return fallback;
}

function diffGridCells(beforeInst, afterInst) {
  const gA = beforeInst.grid || [];
  const gB = afterInst.grid || [];
  if (gA.length !== gB.length || (gA[0] && gB[0] && gA[0].length !== gB[0].length)) {
    return [];
  }
  const changed = [];
  for (let r = 0; r < gA.length; r++) {
    for (let c = 0; c < gA[r].length; c++) {
      if (gA[r][c] !== gB[r][c]) {
        changed.push([r, c]);
      }
    }
  }
  return changed;
}

function nextFreeTaskId(instance) {
  const used = new Set(["depot"]);
  for (const t of instance.tasks || []) used.add(t.id);
  for (const s of (instance.energy && instance.energy.stations) || []) used.add(s.id);
  for (let code = 65; code <= 90; code++) {
    const ch = String.fromCharCode(code);
    if (!used.has(ch)) return ch;
  }
  let idx = 1;
  while (used.has(`T${idx}`)) idx++;
  return `T${idx}`;
}

function nextFreeStationId(instance) {
  const used = new Set(["depot"]);
  for (const t of instance.tasks || []) used.add(t.id);
  for (const s of (instance.energy && instance.energy.stations) || []) used.add(s.id);
  const preferred = ["K", "L", "M", "N", "P", "Q", "S"];
  for (const ch of preferred) {
    if (!used.has(ch)) return ch;
  }
  let idx = 1;
  while (used.has(`K${idx}`)) idx++;
  return `K${idx}`;
}

function nextFreeRobotId(instance) {
  const used = new Set((instance.robots || []).map((r) => r.id));
  let idx = 1;
  while (used.has(`R${idx}`)) idx++;
  return `R${idx}`;
}

function normalizeUploadedInstance(parsed) {
  if (!parsed.terrain) parsed.terrain = { "#": "shelf", ".": "normal", "~": "slow" };
  if (!parsed.cost) parsed.cost = { normal: 1, slow: 5 };
  const m = Array.isArray(parsed.slots) ? parsed.slots.length : 0;
  const allSlots = Array.from({ length: m }, (_, i) => i + 1);
  const allRobotIds = (parsed.robots || []).map((r) => r.id);
  for (const r of parsed.robots || []) {
    if (!Array.isArray(r.available)) r.available = [...allSlots];
  }
  for (const t of parsed.tasks || []) {
    if (!Array.isArray(t.eligible)) t.eligible = [...allRobotIds];
    if (!Array.isArray(t.window)) t.window = [1, Math.max(1, m)];
    if (!Array.isArray(t.after)) t.after = [];
  }
  if (parsed.energy) {
    if (typeof parsed.energy.rho !== "number") parsed.energy.rho = 1;
    if (typeof parsed.energy.mu !== "number") parsed.energy.mu = 0;
    if (typeof parsed.energy.refill !== "boolean") parsed.energy.refill = false;
    if (!Array.isArray(parsed.energy.stations)) parsed.energy.stations = [];
    for (const s of parsed.energy.stations) {
      if (typeof s.active !== "boolean") s.active = true;
    }
  }
  return parsed;
}

export class WarehouseWorkspace {
  constructor({ mode, container, client, getGlobalConfig }) {
    this.mode = mode; // "base" | "energy"
    this.container = container;
    this.client = client;
    this.getGlobalConfig = getGlobalConfig;

    this.defaultInstance = null;
    this.steps = [];
    this.instance = null;

    this.undoStack = [];
    this.redoStack = [];
    this.activeStepId = null;
    this.highlightCells = [];
    this.tool = "shelf";
    this.selectedTaskId = null;

    this.autoReplan = true;
    this.showRoutes = true;
    this.showEnergyLayer = false;
    this.energyLayerMatrix = null;

    this.valid = true;
    this.validationError = "";
    this.planResult = null;
    this.energyPathResult = null;
    this.energyPathCells = null;
    this.compareData = null;
    this.compareStale = false;
    this.previewAlgo = null;
    this.algoMatrixData = null;
    this.epCompareRows = null;
    this.epCompareSelectedAlgo = null;

    this._editSeq = 0;
    this._planSeq = 0;
    this._validateTimer = null;
    this._isPainting = false;
    this._strokeBefore = null;
    this._strokeChanged = false;
    this._boundMouseUp = () => this._finishStroke();

    this.lastFrame = null;

    this._buildDom();
    if (this.mode === "energy") {
      this._initTopBarNonOptimalBadge();
      this._loadAlgoMatrix();
    }
    this.animator = new RobotAnimator({
      mode: this.mode,
      controlsRoot: this._el("anim-controls"),
      onFrame: (frame) => this._onAnimationFrame(frame),
    });
  }

  _id(suffix) {
    return `${this.mode}-${suffix}`;
  }

  _el(suffix) {
    return this.container.querySelector(`#${this._id(suffix)}`);
  }

  _buildDom() {
    const isEnergy = this.mode === "energy";
    const title = isEnergy
      ? "Extended — Planning with batteries and charging stations"
      : "Standard — Path search and CSP scheduling";

    // Các bảng sửa slot / robot / (pin, trạm) / task, dùng chung cho cả hai view
    const editorCardsHtml = `
          <div class="sub-card">
            <div class="sub-card-head">
              <h4><span data-explain="slot">Slot lengths</span> (min)</h4>
              <div style="display:flex; gap:6px;">
                <button id="${this._id("btn-add-slot")}" type="button" class="btn btn-xs">+ Add slot</button>
                <button id="${this._id("btn-del-slot")}" type="button" class="btn btn-xs">− Remove last</button>
              </div>
            </div>
            <div id="${this._id("slots-editor")}" class="slots-strip"></div>
          </div>

          <div class="sub-card">
            <div class="sub-card-head">
              <h4>Robots</h4>
              <button id="${this._id("btn-add-robot")}" type="button" class="btn btn-xs">+ Add robot</button>
            </div>
            ${
              isEnergy
                ? `<div class="energy-params-row">
                     <label class="inline-field">Shared <span data-explain="b_max">B_max</span> (and <span data-explain="b0">b₀</span>):
                       <input id="energy-bmax-all" type="number" min="1" value="26">
                     </label>
                     <button id="energy-btn-bmax-all" type="button" class="btn btn-xs">Apply to all robots</button>
                   </div>`
                : ""
            }
            <div id="${this._id("robots-editor")}" class="data-table-wrap"></div>
          </div>

          ${
            isEnergy
              ? `<div class="sub-card">
                   <div class="sub-card-head">
                     <h4><span data-explain="battery">Battery settings</span> &amp; <span data-explain="station">charging stations</span></h4>
                   </div>
                   <div class="energy-params-row">
                     <label class="inline-field"><span data-explain="rho">Charging rate ρ</span>: <input id="energy-input-rho" type="number" min="1" value="1"></label>
                     <label class="inline-field"><span data-explain="mu">Reserve μ</span>: <input id="energy-input-mu" type="number" min="0" value="0"></label>
                     <label class="inline-field"><input id="energy-input-refill" type="checkbox"> <span data-explain="refill">Refill (back to B_max at the start of each slot)</span></label>
                   </div>
                   <div id="energy-stations-editor" class="data-table-wrap"></div>
                 </div>`
              : ""
          }

          <div class="sub-card">
            <div class="sub-card-head">
              <h4>Tasks (use the Task tool on the map to add or select)</h4>
            </div>
            <div id="${this._id("tasks-editor")}" class="data-table-wrap"></div>
          </div>
    `;

    // Biểu đồ (Gantt, thêm biểu đồ pin ở Extended) nằm cạnh bản đồ; các bảng sửa nằm trong popup.
    const editorTitle = isEnergy
      ? "Edit slots, robots, battery &amp; tasks"
      : "Edit slots, robots &amp; tasks";
    const rightColumnHtml = `<div class="card">
          <div class="card-header">
            <h3 class="card-title">Gantt chart</h3>
            <button id="${this._id("btn-open-editor")}" type="button" class="btn btn-primary btn-sm" aria-haspopup="dialog">✎ ${editorTitle}</button>
          </div>
          <div id="${this._id("gantt-chart")}" class="chart-box">
            <p class="muted">No planning result yet.</p>
          </div>
          ${
            isEnergy
              ? `<h3 class="card-title" style="margin:16px 0 10px;">Battery level by robot</h3>
                 <div id="energy-battery-chart" class="chart-box">
                   <p class="muted">No planning result yet.</p>
                 </div>`
              : `<div id="${this._id("plan-summary")}" class="plan-summary"></div>`
          }
        </div>

        <div id="${this._id("editor-modal")}" class="editor-modal hidden">
          <div class="editor-modal-panel" role="dialog" aria-modal="true" aria-labelledby="${this._id("editor-title")}" tabindex="-1">
            <div class="editor-modal-head">
              <h3 id="${this._id("editor-title")}" class="card-title">${editorTitle}</h3>
              <button id="${this._id("btn-close-editor")}" type="button" class="btn btn-sm">✕ Close</button>
            </div>
            <div class="editor-modal-body side-tables">${editorCardsHtml}</div>
            <div class="editor-modal-foot">
              <div id="${this._id("editor-validation")}" class="validation-box validation-ok" role="status">✓ Warehouse data is valid.</div>
            </div>
          </div>
        </div>`;

    this.container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">${title}</h2>
          </div>
          <div style="display:flex; gap:8px; align-items:center;">
            <button id="${this._id("btn-reset")}" type="button" class="btn btn-sm">↺ Reset to default</button>
          </div>
        </div>
        <div id="${this._id("demo-steps")}" class="demo-steps-grid"></div>
        <div id="${this._id("step-banner")}" class="step-banner hidden"></div>
      </div>

      <div class="workspace-grid">
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">Warehouse map &amp; drawing tools</h3>
            <div style="display:flex; gap:6px; align-items:center;">
              <button id="${this._id("btn-undo")}" type="button" class="btn btn-xs" disabled title="Undo (Ctrl+Z)">↶ Undo</button>
              <button id="${this._id("btn-redo")}" type="button" class="btn btn-xs" disabled title="Redo (Ctrl+Y)">↷ Redo</button>
              <button id="${this._id("btn-blank")}" type="button" class="btn btn-xs">New blank warehouse</button>
              <button id="${this._id("btn-toggle-random")}" type="button" class="btn btn-xs">🎲 Random warehouse</button>
            </div>
          </div>

          <div class="toolbar-row" id="${this._id("tool-bar")}">
            <button type="button" class="btn btn-sm active-tool" data-tool="shelf">Shelf #</button>
            <button type="button" class="btn btn-sm" data-tool="normal">Normal cell .</button>
            <button type="button" class="btn btn-sm" data-tool="slow">Slow cell ~</button>
            <span class="toolbar-sep"></span>
            <button type="button" class="btn btn-sm" data-tool="depot">Depot</button>
            <button type="button" class="btn btn-sm" data-tool="task">Task</button>
            ${isEnergy ? '<button type="button" class="btn btn-sm" data-tool="station">Station</button>' : ""}
            <button type="button" class="btn btn-sm" data-tool="erase">Erase point</button>
            <span class="toolbar-sep"></span>
            <label class="inline-field">Rows <input id="${this._id("resize-rows")}" type="number" min="2" max="30" value="8"></label>
            <label class="inline-field">Columns <input id="${this._id("resize-cols")}" type="number" min="2" max="30" value="9"></label>
            <button id="${this._id("btn-resize")}" type="button" class="btn btn-xs">Resize</button>
          </div>

          <div id="${this._id("random-panel")}" class="random-panel hidden">
            <label class="inline-field">Seed <input id="${this._id("rand-seed")}" type="number" min="0" value="0"></label>
            <label class="inline-field">Size (8–20) <input id="${this._id("rand-size")}" type="number" min="8" max="20" value="10"></label>
            <label class="inline-field">Task <input id="${this._id("rand-tasks")}" type="number" min="1" max="20" value="${isEnergy ? 4 : 6}"></label>
            <label class="inline-field">Robot <input id="${this._id("rand-robots")}" type="number" min="1" max="8" value="2"></label>
            <label class="inline-field">Slot <input id="${this._id("rand-slots")}" type="number" min="1" max="10" value="3"></label>
            ${isEnergy ? `<label class="inline-field">Stations <input id="${this._id("rand-stations")}" type="number" min="0" max="6" value="1"></label>` : ""}
            <button id="${this._id("btn-rand-run")}" type="button" class="btn btn-primary btn-sm">Generate</button>
            <button id="${this._id("btn-rand-next")}" type="button" class="btn btn-sm">Seed +1</button>
          </div>

          <div class="grid-stage">
            <div id="${this._id("preview-banner")}" class="preview-banner hidden">
              <span id="${this._id("preview-label")}"></span>
              <button id="${this._id("btn-preview-restore")}" type="button" class="btn btn-xs">Back to the current plan</button>
            </div>
            <svg id="${this._id("svg-grid")}" class="warehouse-svg" aria-label="Interactive warehouse map"></svg>
            <div id="${this._id("anim-controls")}" style="width:100%;"></div>
            <div id="${this._id("route-legend")}" class="route-legend"></div>
          </div>

          <div id="${this._id("validation-box")}" class="validation-box validation-ok">
            ✓ Warehouse data is valid.
          </div>

          <div class="plan-action-bar">
            <div class="plan-action-left">
              <button id="${this._id("btn-plan")}" type="button" class="btn btn-primary">▶ Plan</button>
              <label class="inline-field">
                <input id="${this._id("chk-auto-replan")}" type="checkbox" checked>
                Auto re-plan
              </label>
              <label class="inline-field">
                <input id="${this._id("chk-show-routes")}" type="checkbox" checked>
                Show routes
              </label>
              ${
                isEnergy
                  ? `<label class="inline-field">
                       <input id="${this._id("chk-energy-layer")}" type="checkbox">
                       <span data-explain="energy_map">Energy map layer</span>
                     </label>`
                  : ""
              }
            </div>
            <div class="plan-action-right">
              <button id="${this._id("btn-download-json")}" type="button" class="btn btn-sm">⬇ Download JSON</button>
              <button id="${this._id("btn-upload-json")}" type="button" class="btn btn-sm">⬆ Load JSON</button>
              <input id="${this._id("file-upload")}" type="file" accept=".json,application/json" class="hidden">
            </div>
          </div>
          <div id="${this._id("io-error")}" class="alert alert-error hidden" style="margin-top:8px;"></div>
        </div>

        ${rightColumnHtml}
      </div>

      <div id="${this._id("results-root")}"></div>

      <div class="card" id="${this._id("algo-compare")}">
        <div class="card-header">
          <div>
            <h3 class="card-title">Compare the 5 algorithms on this warehouse</h3>
            <p class="card-subtitle">Runs the current warehouse with BFS, DFS, UCS, Greedy and A* (same CSP method and time limit). Click a row to see its routes on the map.</p>
          </div>
          <button id="${this._id("btn-compare-algos")}" type="button" class="btn btn-primary btn-sm">⚖ Run all 5 algorithms</button>
        </div>
        <div id="${this._id("compare-error")}" class="alert alert-error hidden"></div>
        <div id="${this._id("compare-table-root")}">
          <p class="muted">Click <strong>Run all 5 algorithms</strong> to compare BFS, DFS, UCS, Greedy and A* on the current warehouse.</p>
        </div>
      </div>

      ${
        isEnergy
          ? `<details class="card algo-matrix-card" id="energy-algo-matrix">
               <summary class="algo-matrix-summary">
                 <strong>Which algorithms work with batteries?</strong>
                 <span class="muted">The 5 search algorithms and the CSP methods side by side (the ones selected in the top bar are highlighted)</span>
               </summary>
               <div id="energy-algo-matrix-body" class="algo-matrix-body">
                 <p class="muted">Loading the algorithm comparison table...</p>
               </div>
             </details>`
          : ""
      }

      ${
        isEnergy
          ? `<div class="card" id="energy-path-card">
               <div class="card-header">
                 <div>
                   <h3 class="card-title">Battery-aware path search (standalone query)</h3>
                   <p class="card-subtitle">Solves subproblem 1b over (cell, battery) states with energy-map and dominance pruning, independently of the scheduler.</p>
                 </div>
               </div>
               <div class="ep-form-grid" id="energy-ep-form">
                 <label class="ep-field">Start
                   <select id="energy-ep-start"></select>
                 </label>
                 <label class="ep-field ep-custom-start hidden">Row S
                   <input id="energy-ep-start-r" type="number" min="0" value="3">
                 </label>
                 <label class="ep-field ep-custom-start hidden">Column S
                   <input id="energy-ep-start-c" type="number" min="0" value="4">
                 </label>
                 <label class="ep-field">Goal
                   <select id="energy-ep-goal"></select>
                 </label>
                 <label class="ep-field ep-custom-goal hidden">Row G
                   <input id="energy-ep-goal-r" type="number" min="0" value="7">
                 </label>
                 <label class="ep-field ep-custom-goal hidden">Column G
                   <input id="energy-ep-goal-c" type="number" min="0" value="4">
                 </label>
                 <label class="ep-field">Initial battery (b_start)
                   <input id="energy-ep-bstart" type="number" min="0" value="5">
                 </label>
                 <label class="ep-field">B_max (from robot)
                   <select id="energy-ep-robot"></select>
                 </label>
                 <label class="ep-field">Algorithm
                   <select id="energy-ep-algo">
                     <option value="astar" selected>A*</option>
                     <option value="ucs">UCS</option>
                     <option value="bfs">BFS</option>
                     <option value="dfs">DFS</option>
                     <option value="greedy">Greedy</option>
                   </select>
                 </label>
                 <label class="inline-field" style="padding-bottom:6px;">
                   <input id="energy-ep-prune-map" type="checkbox" checked> <span data-explain="prune_energy_map">Energy-map pruning</span>
                 </label>
                 <label class="inline-field" style="padding-bottom:6px;">
                   <input id="energy-ep-prune-dom" type="checkbox" checked> <span data-explain="prune_dominance">Dominance pruning</span>
                 </label>
                 <button id="energy-ep-submit" type="button" class="btn btn-primary">🔍 Find battery-aware path</button>
                 <button id="energy-ep-compare" type="button" class="btn">Run all 5</button>
               </div>
               <div id="energy-ep-error" class="alert alert-error hidden"></div>
               <div id="energy-ep-compare-table"></div>
               <div id="energy-ep-output"></div>
             </div>`
          : ""
      }
    `;

    this._bindEvents();
  }

  _bindEvents() {
    // Công cụ vẽ
    this._el("tool-bar").addEventListener("click", (ev) => {
      const btn = ev.target.closest("button[data-tool]");
      if (!btn) return;
      this.tool = btn.dataset.tool;
      this._el("tool-bar")
        .querySelectorAll("button[data-tool]")
        .forEach((b) => b.classList.toggle("active-tool", b === btn));
    });

    // Tương tác chuột trên lưới SVG (click & kéo vẽ địa hình)
    const svg = this._el("svg-grid");
    svg.addEventListener("mousedown", (ev) => {
      if (ev.button !== 0 || !this.instance) return;
      const cellEl = ev.target.closest(".grid-hit-cell");
      if (!cellEl) return;
      ev.preventDefault();
      const r = Number(cellEl.dataset.row);
      const c = Number(cellEl.dataset.col);

      if (this.tool === "shelf" || this.tool === "normal" || this.tool === "slow") {
        this._isPainting = true;
        this._strokeBefore = deepClone(this.instance);
        this._strokeChanged = false;
        this._paintTerrainCell(r, c);
      } else {
        this._applyPointTool(r, c);
      }
    });

    svg.addEventListener("mouseover", (ev) => {
      if (!this._isPainting || !this.instance) return;
      const cellEl = ev.target.closest(".grid-hit-cell");
      if (!cellEl) return;
      const r = Number(cellEl.dataset.row);
      const c = Number(cellEl.dataset.col);
      this._paintTerrainCell(r, c);
    });

    window.addEventListener("mouseup", this._boundMouseUp);

    // Undo / Redo / Reset / Blank / Resize
    this._el("btn-undo").addEventListener("click", () => this.undo());
    this._el("btn-redo").addEventListener("click", () => this.redo());
    this._el("btn-reset").addEventListener("click", () => this.resetToDefault());
    this._el("btn-blank").addEventListener("click", () => this._createBlankWarehouse());
    this._el("btn-resize").addEventListener("click", () => this._resizeGrid());

    // Sinh kho ngẫu nhiên
    this._el("btn-toggle-random").addEventListener("click", () => {
      this._el("random-panel").classList.toggle("hidden");
    });
    this._el("btn-rand-run").addEventListener("click", () => this._generateRandom(false));
    this._el("btn-rand-next").addEventListener("click", () => this._generateRandom(true));

    // So sánh 5 thuật toán & quay về kế hoạch hiện tại
    this._el("btn-compare-algos").addEventListener("click", () => this._runCompareAlgorithms());
    this._el("btn-preview-restore").addEventListener("click", () => this._restoreCurrentPlanPreview());

    // Lập lịch & tuỳ chọn
    this._el("btn-plan").addEventListener("click", () => this.runPlan());
    this._el("chk-auto-replan").addEventListener("change", (ev) => {
      this.autoReplan = ev.target.checked;
      if (this.autoReplan && this.valid) {
        this.runPlan();
      }
    });
    this._el("chk-show-routes").addEventListener("change", (ev) => {
      this.showRoutes = ev.target.checked;
      this._renderGrid();
    });

    if (this.mode === "energy") {
      this._el("chk-energy-layer").addEventListener("change", async (ev) => {
        this.showEnergyLayer = ev.target.checked;
        if (this.showEnergyLayer) {
          await this._refreshEnergyLayer();
        } else {
          this.energyLayerMatrix = null;
          this._renderGrid();
        }
      });
    }

    // JSON tải xuống / tải lên
    this._el("btn-download-json").addEventListener("click", () => this._downloadJson());
    this._el("btn-upload-json").addEventListener("click", () => this._el("file-upload").click());
    this._el("file-upload").addEventListener("change", (ev) => this._handleUploadJson(ev));

    // Slot & Robot
    this._el("btn-add-slot").addEventListener("click", () => this._addSlot());
    this._el("btn-del-slot").addEventListener("click", () => this._removeLastSlot());
    this._el("btn-add-robot").addEventListener("click", () => this._addRobot());

    this._bindEditorModal();

    // Thông số pin (View 2)
    if (this.mode === "energy") {
      this.container.querySelector("#energy-btn-bmax-all").addEventListener("click", () => {
        const val = parseInt(this.container.querySelector("#energy-bmax-all").value, 10);
        if (!Number.isInteger(val)) return;
        this._mutateInstance((inst) => {
          for (const r of inst.robots) {
            r.B_max = val;
            r.b0 = val;
          }
        });
      });

      this.container.querySelector("#energy-input-rho").addEventListener("change", (ev) => {
        const val = parseInt(ev.target.value, 10);
        this._mutateInstance((inst) => {
          inst.energy.rho = Number.isNaN(val) ? 1 : val;
        });
      });

      this.container.querySelector("#energy-input-mu").addEventListener("change", (ev) => {
        const val = parseInt(ev.target.value, 10);
        this._mutateInstance((inst) => {
          inst.energy.mu = Number.isNaN(val) ? 0 : val;
        });
      });

      this.container.querySelector("#energy-input-refill").addEventListener("change", (ev) => {
        this._mutateInstance((inst) => {
          inst.energy.refill = Boolean(ev.target.checked);
        });
      });

      // Form Tìm đường có pin
      this.container.querySelector("#energy-ep-start").addEventListener("change", () => {
        this._syncEnergyPathCustomVisibility();
      });
      this.container.querySelector("#energy-ep-goal").addEventListener("change", () => {
        this._syncEnergyPathCustomVisibility();
      });
      this.container.querySelector("#energy-ep-submit").addEventListener("click", () => {
        this._runEnergyPathQuery();
      });
      this.container.querySelector("#energy-ep-compare").addEventListener("click", () => {
        this._runEnergyPathCompare();
      });
    }
  }

  // ---------- Popup sửa slot / robot / (pin, trạm) / task ----------

  _bindEditorModal() {
    const modal = this._el("editor-modal");
    this._el("btn-open-editor").addEventListener("click", () => this._openEditorModal());
    this._el("btn-close-editor").addEventListener("click", () => this._closeEditorModal());
    // Chỉ đóng khi nhấn chuột xuống đúng nền mờ, không đóng khi kéo chọn chữ ra ngoài khung
    modal.addEventListener("mousedown", (ev) => {
      if (ev.target === modal) {
        ev.preventDefault();
        this._closeEditorModal();
      }
    });
    document.addEventListener("keydown", (ev) => {
      if (modal.classList.contains("hidden")) return;
      // Ngăn kéo thuật ngữ mở đè lên popup: để Esc đóng ngăn kéo trước
      const drawer = document.getElementById("glossary-drawer");
      if (drawer && !drawer.classList.contains("hidden")) return;
      if (ev.key === "Escape") {
        this._closeEditorModal();
      } else if (ev.key === "Tab") {
        this._keepFocusInModal(ev, modal);
      }
    });
  }

  _keepFocusInModal(ev, modal) {
    const items = [...modal.querySelectorAll("button:not(:disabled), input:not(:disabled)")];
    const first = items[0];
    const last = items[items.length - 1];
    const active = document.activeElement;
    const outside = !modal.contains(active);
    if (ev.shiftKey && (outside || active === first)) {
      ev.preventDefault();
      last.focus();
    } else if (!ev.shiftKey && (outside || active === last)) {
      ev.preventDefault();
      first.focus();
    }
  }

  _openEditorModal() {
    const modal = this._el("editor-modal");
    modal.classList.remove("hidden");
    document.body.classList.add("modal-open");
    modal.querySelector(".editor-modal-panel").focus();
    const selected = modal.querySelector("tr.row-selected");
    if (selected) selected.scrollIntoView({ block: "nearest" });
  }

  _closeEditorModal() {
    this._el("editor-modal").classList.add("hidden");
    document.body.classList.remove("modal-open");
    this._el("btn-open-editor").focus();
  }

  initFromCatalog(section) {
    this.defaultInstance = deepClone(section.instance);
    this.steps = section.steps || [];
    this.instance = deepClone(section.instance);
    this.undoStack = [];
    this.redoStack = [];
    this.activeStepId = null;
    this.highlightCells = [];
    this.compareData = null;
    this.compareStale = false;
    this.previewAlgo = null;
    this.epCompareRows = null;
    this.epCompareSelectedAlgo = null;
    this._renderPreviewBanner();
    this._renderCompareSection();

    this._renderDemoSteps();
    this._syncAllUi();
    this._updateUndoButtons();
    return this.validateAndPlan({ immediate: true });
  }

  _renderDemoSteps() {
    const wrap = this._el("demo-steps");
    wrap.innerHTML = "";
    for (const step of this.steps) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.id = `${this.mode}-step-${step.id}`;
      btn.className = "btn demo-step-btn";
      btn.textContent = step.title;
      btn.dataset.stepId = step.id;
      btn.addEventListener("click", () => this.applyDemoStep(step.id));
      wrap.appendChild(btn);
    }
  }

  _updateStepButtons() {
    this._el("demo-steps")
      .querySelectorAll("button[data-step-id]")
      .forEach((btn) => {
        btn.classList.toggle("active-step", btn.dataset.stepId === this.activeStepId);
      });
  }

  _renderStepBanner() {
    const banner = this._el("step-banner");
    const step = this.steps.find((s) => s.id === this.activeStepId);
    if (!step) {
      banner.classList.add("hidden");
      banner.innerHTML = "";
      return;
    }
    banner.classList.remove("hidden");
    let cmpHtml = "";
    banner.classList.remove("mismatch");
    if (this.planResult) {
      const cmp = formatStepComparison(this.mode, step, this.planResult);
      if (!cmp.matched) banner.classList.add("mismatch");
      cmpHtml = `<div class="step-banner-cmp" id="${this._id("step-comparison")}">${escapeHtml(cmp.text)}</div>`;
    }
    banner.innerHTML = `
      <div class="step-banner-head">Running: ${escapeHtml(step.title)}</div>
      <div>${escapeHtml(step.note)}</div>
      ${cmpHtml}
    `;
  }

  applyDemoStep(stepId) {
    const step = this.steps.find((s) => s.id === stepId);
    if (!step || !this.defaultInstance) return;
    this._pushUndo(deepClone(this.instance));
    this.instance = deepClone(step.instance);
    this.activeStepId = step.id;
    this.highlightCells = diffGridCells(this.defaultInstance, this.instance);
    this.selectedTaskId = null;
    this.energyPathResult = null;
    this._invalidateCompare();
    this._clearIoError();
    this._syncAllUi();
    return this.validateAndPlan({ immediate: true });
  }

  resetToDefault() {
    if (!this.defaultInstance) return;
    this._pushUndo(deepClone(this.instance));
    this.instance = deepClone(this.defaultInstance);
    this.activeStepId = null;
    this.highlightCells = [];
    this.selectedTaskId = null;
    this.energyPathResult = null;
    this._invalidateCompare();
    this._clearIoError();
    this._syncAllUi();
    return this.validateAndPlan({ immediate: true });
  }

  _pushUndo(snapshot) {
    if (!snapshot) return;
    this.undoStack.push(snapshot);
    if (this.undoStack.length > MAX_HISTORY) {
      this.undoStack.shift();
    }
    this.redoStack = [];
    this._updateUndoButtons();
  }

  _updateUndoButtons() {
    this._el("btn-undo").disabled = this.undoStack.length === 0;
    this._el("btn-redo").disabled = this.redoStack.length === 0;
  }

  undo() {
    if (this.undoStack.length === 0) return;
    this.redoStack.push(deepClone(this.instance));
    this.instance = this.undoStack.pop();
    this.activeStepId = null;
    this.highlightCells = [];
    this._invalidateCompare();
    this._updateUndoButtons();
    this._syncAllUi();
    this.validateAndPlan({ immediate: false });
  }

  redo() {
    if (this.redoStack.length === 0) return;
    this.undoStack.push(deepClone(this.instance));
    this.instance = this.redoStack.pop();
    this.activeStepId = null;
    this.highlightCells = [];
    this._invalidateCompare();
    this._updateUndoButtons();
    this._syncAllUi();
    this.validateAndPlan({ immediate: false });
  }

  _mutateInstance(mutator, { highlight = [], immediate = false } = {}) {
    if (!this.instance) return;
    this._pushUndo(deepClone(this.instance));
    mutator(this.instance);
    this.activeStepId = null;
    this.highlightCells = highlight;
    this._invalidateCompare();
    this._clearIoError();
    this._syncAllUi();
    this.validateAndPlan({ immediate });
  }

  _paintTerrainCell(r, c) {
    const targetKind = this.tool;
    const fallback = targetKind === "shelf" ? "#" : targetKind === "slow" ? "~" : ".";
    const ch = findTerrainChar(this.instance, targetKind, fallback);
    const rowStr = this.instance.grid[r];
    if (!rowStr || rowStr[c] === ch) return;
    this.instance.grid[r] = rowStr.slice(0, c) + ch + rowStr.slice(c + 1);
    this._strokeChanged = true;
    this.activeStepId = null;
    this.highlightCells = [[r, c]];
    this._updateStepButtons();
    this._renderStepBanner();
    this._renderGrid();
  }

  _finishStroke() {
    if (!this._isPainting) return;
    this._isPainting = false;
    const before = this._strokeBefore;
    const changed = this._strokeChanged;
    this._strokeBefore = null;
    this._strokeChanged = false;
    if (changed && before) {
      this._pushUndo(before);
      this._invalidateCompare();
      this._clearIoError();
      this.validateAndPlan({ immediate: false });
    }
  }

  _applyPointTool(r, c) {
    const inst = this.instance;
    if (this.tool === "depot") {
      this._mutateInstance(
        (cur) => {
          cur.depot = [r, c];
        },
        { highlight: [[r, c]] }
      );
      return;
    }

    if (this.tool === "task") {
      const existing = (inst.tasks || []).find((t) => t.pickup[0] === r && t.pickup[1] === c);
      if (existing) {
        this.selectedTaskId = existing.id;
        this._renderGrid();
        this._renderTasksTable();
        // Bảng task nằm trong popup: mở ra để thấy dòng vừa chọn
        this._openEditorModal();
        return;
      }
      const newId = nextFreeTaskId(inst);
      this._mutateInstance(
        (cur) => {
          cur.tasks.push({
            id: newId,
            pickup: [r, c],
            eligible: cur.robots.map((rb) => rb.id),
            window: [1, Math.max(1, cur.slots.length)],
            after: [],
          });
          this.selectedTaskId = newId;
        },
        { highlight: [[r, c]] }
      );
      return;
    }

    if (this.tool === "station" && this.mode === "energy") {
      const stations = (inst.energy && inst.energy.stations) || [];
      const existingIdx = stations.findIndex((s) => s.cell[0] === r && s.cell[1] === c);
      if (existingIdx >= 0) {
        this._mutateInstance(
          (cur) => {
            cur.energy.stations[existingIdx].active = !cur.energy.stations[existingIdx].active;
          },
          { highlight: [[r, c]] }
        );
        return;
      }
      const newSid = nextFreeStationId(inst);
      this._mutateInstance(
        (cur) => {
          cur.energy.stations.push({ id: newSid, cell: [r, c], active: true });
        },
        { highlight: [[r, c]] }
      );
      return;
    }

    if (this.tool === "erase") {
      const taskIdx = (inst.tasks || []).findIndex((t) => t.pickup[0] === r && t.pickup[1] === c);
      if (taskIdx >= 0) {
        const removedId = inst.tasks[taskIdx].id;
        this._mutateInstance((cur) => {
          cur.tasks.splice(taskIdx, 1);
          for (const t of cur.tasks) {
            t.after = (t.after || []).filter((dep) => dep !== removedId);
          }
          if (this.selectedTaskId === removedId) this.selectedTaskId = null;
        });
        return;
      }
      if (this.mode === "energy" && inst.energy && Array.isArray(inst.energy.stations)) {
        const stIdx = inst.energy.stations.findIndex((s) => s.cell[0] === r && s.cell[1] === c);
        if (stIdx >= 0) {
          this._mutateInstance((cur) => {
            cur.energy.stations.splice(stIdx, 1);
          });
        }
      }
    }
  }

  _resizeGrid() {
    const newRows = Math.max(2, Math.min(30, parseInt(this._el("resize-rows").value, 10) || 8));
    const newCols = Math.max(2, Math.min(30, parseInt(this._el("resize-cols").value, 10) || 9));
    this._el("resize-rows").value = String(newRows);
    this._el("resize-cols").value = String(newCols);
    this.planResult = null;
    this.energyPathResult = null;

    this._mutateInstance((cur) => {
      const normalCh = findTerrainChar(cur, "normal", ".");
      const oldGrid = cur.grid || [];
      const nextGrid = [];
      for (let r = 0; r < newRows; r++) {
        let rowStr = "";
        for (let c = 0; c < newCols; c++) {
          rowStr += oldGrid[r] && c < oldGrid[r].length ? oldGrid[r][c] : normalCh;
        }
        nextGrid.push(rowStr);
      }
      cur.grid = nextGrid;

      // Giữ các điểm còn nằm trong khung mới; dời depot vào góc hợp lệ nếu vượt biên
      const [dr, dc] = cur.depot;
      if (dr >= newRows || dc >= newCols) {
        const nr = Math.min(dr, newRows - 1);
        const nc = Math.min(dc, newCols - 1);
        cur.depot = [nr, nc];
        cur.grid[nr] = cur.grid[nr].slice(0, nc) + normalCh + cur.grid[nr].slice(nc + 1);
      }

      const keptTasks = (cur.tasks || []).filter(
        (t) => t.pickup[0] >= 0 && t.pickup[0] < newRows && t.pickup[1] >= 0 && t.pickup[1] < newCols
      );
      const keptIds = new Set(keptTasks.map((t) => t.id));
      for (const t of keptTasks) {
        t.after = (t.after || []).filter((dep) => keptIds.has(dep));
      }
      cur.tasks = keptTasks;

      if (cur.energy && Array.isArray(cur.energy.stations)) {
        cur.energy.stations = cur.energy.stations.filter(
          (s) => s.cell[0] >= 0 && s.cell[0] < newRows && s.cell[1] >= 0 && s.cell[1] < newCols
        );
      }
    });
  }

  _createBlankWarehouse() {
    const rows = Math.max(2, Math.min(30, parseInt(this._el("resize-rows").value, 10) || 8));
    const cols = Math.max(2, Math.min(30, parseInt(this._el("resize-cols").value, 10) || 8));
    const emptyRow = ".".repeat(cols);
    const grid = Array.from({ length: rows }, () => emptyRow);
    const isEnergy = this.mode === "energy";

    const blank = {
      name: isEnergy ? "blank_extended" : "blank_standard",
      grid,
      terrain: { "#": "shelf", ".": "normal", "~": "slow" },
      cost: { normal: 1, slow: 5 },
      depot: [0, 0],
      slots: [16, 12, 16],
      robots: isEnergy
        ? [
            { id: "R1", available: [1, 2, 3], B_max: 26, b0: 26 },
            { id: "R2", available: [1, 2, 3], B_max: 26, b0: 26 },
          ]
        : [
            { id: "R1", available: [1, 2, 3] },
            { id: "R2", available: [1, 2, 3] },
          ],
      tasks: [
        {
          id: "A",
          pickup: [0, Math.min(1, cols - 1)],
          eligible: ["R1", "R2"],
          window: [1, 3],
          after: [],
        },
      ],
    };

    if (isEnergy) {
      blank.energy = {
        enabled: true,
        rho: 1,
        mu: 0,
        refill: false,
        stations: [{ id: "K", cell: [Math.min(1, rows - 1), 0], active: true }],
      };
    }

    this._pushUndo(deepClone(this.instance));
    this.instance = blank;
    this.activeStepId = null;
    this.highlightCells = [];
    this.selectedTaskId = null;
    this.planResult = null;
    this.energyPathResult = null;
    this._invalidateCompare();
    this._clearIoError();
    this._syncAllUi();
    this.validateAndPlan({ immediate: true });
  }

  async _generateRandom(incrementSeed) {
    const seedInput = this._el("rand-seed");
    let seed = parseInt(seedInput.value, 10) || 0;
    if (incrementSeed) {
      seed += 1;
      seedInput.value = String(seed);
    }
    const size = Math.max(8, Math.min(20, parseInt(this._el("rand-size").value, 10) || 10));
    const nTasks = Math.max(1, parseInt(this._el("rand-tasks").value, 10) || 4);
    const nRobots = Math.max(1, parseInt(this._el("rand-robots").value, 10) || 2);
    const nSlots = Math.max(1, parseInt(this._el("rand-slots").value, 10) || 3);
    const nStations =
      this.mode === "energy" ? Math.max(0, parseInt(this._el("rand-stations").value, 10) || 0) : 0;

    this._el("rand-size").value = String(size);
    this._clearIoError();

    try {
      const res = await this.client.call(
        "random_instance",
        this.mode,
        seed,
        size,
        nTasks,
        nRobots,
        nSlots,
        nStations
      );
      this._pushUndo(deepClone(this.instance));
      this.instance = res.instance;
      this.activeStepId = null;
      this.highlightCells = [];
      this.selectedTaskId = null;
      this.planResult = null;
      this.energyPathResult = null;
      this._syncAllUi();
      await this.validateAndPlan({ immediate: true });
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return;
      this._showIoError(err.message || String(err));
    }
  }

  _addSlot() {
    this._mutateInstance((cur) => {
      const nextLen = cur.slots.length > 0 ? cur.slots[cur.slots.length - 1] : 16;
      cur.slots.push(nextLen);
      const newSlotNum = cur.slots.length;
      for (const r of cur.robots) {
        if (!r.available.includes(newSlotNum)) {
          r.available.push(newSlotNum);
          r.available.sort((a, b) => a - b);
        }
      }
    });
  }

  _removeLastSlot() {
    if (!this.instance || this.instance.slots.length <= 1) return;
    this._mutateInstance((cur) => {
      cur.slots.pop();
      const m = cur.slots.length;
      for (const r of cur.robots) {
        r.available = r.available.filter((s) => s <= m);
      }
      for (const t of cur.tasks) {
        const e = Math.min(t.window[0], m);
        const l = Math.min(Math.max(e, t.window[1]), m);
        t.window = [e, l];
      }
    });
  }

  _addRobot() {
    this._mutateInstance((cur) => {
      const rid = nextFreeRobotId(cur);
      const allSlots = cur.slots.map((_, i) => i + 1);
      if (this.mode === "energy") {
        const refBmax = cur.robots[0] && cur.robots[0].B_max ? cur.robots[0].B_max : 26;
        cur.robots.push({ id: rid, available: allSlots, B_max: refBmax, b0: refBmax });
      } else {
        cur.robots.push({ id: rid, available: allSlots });
      }
    });
  }

  _downloadJson() {
    if (!this.instance) return;
    const text = `${JSON.stringify(this.instance, null, 2)}\n`;
    const blob = new Blob([text], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${this.instance.name || `warehouse_${this.mode}`}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async _handleUploadJson(ev) {
    const file = ev.target.files && ev.target.files[0];
    ev.target.value = "";
    if (!file) return;
    this._clearIoError();

    let text = "";
    try {
      text = await file.text();
    } catch (err) {
      this._showIoError(`Could not read the JSON file: ${err.message || err}`);
      return;
    }

    let parsed = null;
    try {
      parsed = JSON.parse(text);
    } catch (err) {
      this._showIoError(`The uploaded file is not valid JSON: ${err.message}`);
      return;
    }

    try {
      await this.client.call("check_instance", text);
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return;
      this._showIoError(`Invalid instance file (the current warehouse is kept):\n${err.message || err}`);
      return;
    }

    if (this.mode === "energy" && (!parsed.energy || parsed.energy.enabled !== true)) {
      this._showIoError(
        "The Extended tab needs an instance whose 'energy' block is on (enabled: true). The current warehouse is kept."
      );
      return;
    }

    this._pushUndo(deepClone(this.instance));
    this.instance = normalizeUploadedInstance(parsed);
    this.activeStepId = null;
    this.highlightCells = [];
    this.selectedTaskId = null;
    this.planResult = null;
    this.energyPathResult = null;
    this._invalidateCompare();
    this._syncAllUi();
    await this.validateAndPlan({ immediate: true });
  }

  _showIoError(msg) {
    const box = this._el("io-error");
    box.textContent = msg;
    box.style.whiteSpace = "pre-line";
    box.classList.remove("hidden");
  }

  _clearIoError() {
    const box = this._el("io-error");
    box.textContent = "";
    box.classList.add("hidden");
  }

  _syncAllUi() {
    if (!this.instance) return;
    const rows = this.instance.grid.length;
    const cols = rows > 0 ? this.instance.grid[0].length : 0;
    this._el("resize-rows").value = String(rows);
    this._el("resize-cols").value = String(cols);

    this._updateStepButtons();
    this._renderStepBanner();
    this._renderSlotsEditor();
    this._renderRobotsTable();
    if (this.mode === "energy") {
      this._renderEnergyEditor();
      this._syncEnergyPathOptions();
    }
    this._renderTasksTable();
    this._renderGrid();
  }

  _renderGrid() {
    if (!this.instance) return;
    const displayPlan = this._activeGridPlan();
    const diagTasks =
      displayPlan && displayPlan.diagnosis ? displayPlan.diagnosis.tasks || [] : [];
    renderWarehouseGrid(
      this._el("svg-grid"),
      this._el("route-legend"),
      this.instance,
      {
        mode: this.mode,
        plan: displayPlan,
        showRoutes: this.showRoutes,
        energyLayer: this.showEnergyLayer ? this.energyLayerMatrix : null,
        highlightCells: this.highlightCells,
        diagTasks,
        selectedTaskId: this.selectedTaskId,
      }
    );
    if (!this.previewAlgo && this.lastFrame) {
      renderRobotOverlay(this._el("svg-grid"), this.instance, this.lastFrame, this.mode);
    }
  }

  _renderSlotsEditor() {
    const wrap = this._el("slots-editor");
    wrap.innerHTML = "";
    this._el("btn-del-slot").disabled = this.instance.slots.length <= 1;

    this.instance.slots.forEach((len, idx) => {
      const chip = document.createElement("label");
      chip.className = "slot-chip";
      chip.innerHTML = `<span>Slot ${idx + 1}</span>`;
      const inp = document.createElement("input");
      inp.type = "number";
      inp.min = "1";
      inp.value = String(len);
      inp.addEventListener("change", () => {
        const v = parseInt(inp.value, 10);
        this._mutateInstance((cur) => {
          cur.slots[idx] = Number.isNaN(v) ? 0 : v;
        });
      });
      chip.appendChild(inp);
      wrap.appendChild(chip);
    });
  }

  _renderRobotsTable() {
    const wrap = this._el("robots-editor");
    const isEnergy = this.mode === "energy";
    const m = this.instance.slots.length;

    if (isEnergy && this.instance.robots[0] && typeof this.instance.robots[0].B_max === "number") {
      this.container.querySelector("#energy-bmax-all").value = String(this.instance.robots[0].B_max);
    }

    const table = document.createElement("table");
    table.className = "data-table";
    table.innerHTML = `<thead><tr>
      <th>Robot</th>
      <th><span data-explain="available">Available slots</span></th>
      ${isEnergy ? '<th><span data-explain="b_max">B_max</span></th><th><span data-explain="b0">b₀</span></th>' : ""}
      <th></th>
    </tr></thead>`;

    const tbody = document.createElement("tbody");
    this.instance.robots.forEach((robot, rIdx) => {
      const tr = document.createElement("tr");

      // Mã robot
      const tdId = document.createElement("td");
      tdId.innerHTML = `<strong>${escapeHtml(robot.id)}</strong>`;
      tr.appendChild(tdId);

      // Checkbox slot sẵn sàng
      const tdAvail = document.createElement("td");
      const list = document.createElement("div");
      list.className = "check-list";
      const availSet = new Set(robot.available || []);
      for (let s = 1; s <= m; s++) {
        const lbl = document.createElement("label");
        lbl.className = "check-pill";
        const chk = document.createElement("input");
        chk.type = "checkbox";
        chk.checked = availSet.has(s);
        chk.addEventListener("change", () => {
          this._mutateInstance((cur) => {
            const set = new Set(cur.robots[rIdx].available || []);
            if (chk.checked) set.add(s);
            else set.delete(s);
            cur.robots[rIdx].available = [...set].sort((a, b) => a - b);
          });
        });
        lbl.appendChild(chk);
        lbl.appendChild(document.createTextNode(`S${s}`));
        list.appendChild(lbl);
      }
      tdAvail.appendChild(list);
      tr.appendChild(tdAvail);

      if (isEnergy) {
        const tdBmax = document.createElement("td");
        const inBmax = document.createElement("input");
        inBmax.type = "number";
        inBmax.min = "1";
        inBmax.value = String(robot.B_max ?? 26);
        inBmax.addEventListener("change", () => {
          const val = parseInt(inBmax.value, 10);
          this._mutateInstance((cur) => {
            cur.robots[rIdx].B_max = Number.isNaN(val) ? 0 : val;
          });
        });
        tdBmax.appendChild(inBmax);
        tr.appendChild(tdBmax);

        const tdB0 = document.createElement("td");
        const inB0 = document.createElement("input");
        inB0.type = "number";
        inB0.min = "0";
        inB0.value = String(robot.b0 ?? 26);
        inB0.addEventListener("change", () => {
          const val = parseInt(inB0.value, 10);
          this._mutateInstance((cur) => {
            cur.robots[rIdx].b0 = Number.isNaN(val) ? 0 : val;
          });
        });
        tdB0.appendChild(inB0);
        tr.appendChild(tdB0);
      }

      const tdDel = document.createElement("td");
      const btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "btn btn-xs";
      btnDel.textContent = "×";
      btnDel.title = `Remove robot ${robot.id}`;
      btnDel.disabled = this.instance.robots.length <= 1;
      btnDel.addEventListener("click", () => {
        this._mutateInstance((cur) => {
          const rid = cur.robots[rIdx].id;
          cur.robots.splice(rIdx, 1);
          for (const t of cur.tasks) {
            t.eligible = (t.eligible || []).filter((id) => id !== rid);
          }
        });
      });
      tdDel.appendChild(btnDel);
      tr.appendChild(tdDel);

      tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    wrap.innerHTML = "";
    wrap.appendChild(table);
  }

  _renderEnergyEditor() {
    const energy = this.instance.energy;
    if (!energy) return;
    this.container.querySelector("#energy-input-rho").value = String(energy.rho ?? 1);
    this.container.querySelector("#energy-input-mu").value = String(energy.mu ?? 0);
    this.container.querySelector("#energy-input-refill").checked = Boolean(energy.refill);

    const wrap = this.container.querySelector("#energy-stations-editor");
    const stations = energy.stations || [];
    if (stations.length === 0) {
      wrap.innerHTML = '<p class="muted">No charging stations yet. Pick the <strong>Station</strong> tool and click a normal cell on the map to place one.</p>';
      return;
    }

    const height = this.instance.grid.length;
    const width = height > 0 ? this.instance.grid[0].length : 0;
    const table = document.createElement("table");
    table.className = "data-table";
    table.innerHTML = "<thead><tr><th>Station</th><th>Row</th><th>Column</th><th>On</th><th></th></tr></thead>";
    const tbody = document.createElement("tbody");

    stations.forEach((st, idx) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td><strong>${escapeHtml(st.id)}</strong></td>`;

      const tdR = document.createElement("td");
      const inR = document.createElement("input");
      inR.type = "number";
      inR.min = "0";
      inR.max = String(Math.max(0, height - 1));
      inR.value = String(st.cell[0]);
      inR.addEventListener("change", () => {
        const val = parseInt(inR.value, 10);
        this._mutateInstance((cur) => {
          cur.energy.stations[idx].cell[0] = Number.isNaN(val) ? 0 : val;
        });
      });
      tdR.appendChild(inR);
      tr.appendChild(tdR);

      const tdC = document.createElement("td");
      const inC = document.createElement("input");
      inC.type = "number";
      inC.min = "0";
      inC.max = String(Math.max(0, width - 1));
      inC.value = String(st.cell[1]);
      inC.addEventListener("change", () => {
        const val = parseInt(inC.value, 10);
        this._mutateInstance((cur) => {
          cur.energy.stations[idx].cell[1] = Number.isNaN(val) ? 0 : val;
        });
      });
      tdC.appendChild(inC);
      tr.appendChild(tdC);

      const tdAct = document.createElement("td");
      const chk = document.createElement("input");
      chk.type = "checkbox";
      chk.checked = Boolean(st.active);
      chk.addEventListener("change", () => {
        this._mutateInstance((cur) => {
          cur.energy.stations[idx].active = chk.checked;
        });
      });
      tdAct.appendChild(chk);
      tr.appendChild(tdAct);

      const tdDel = document.createElement("td");
      const btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "btn btn-xs";
      btnDel.textContent = "×";
      btnDel.addEventListener("click", () => {
        this._mutateInstance((cur) => {
          cur.energy.stations.splice(idx, 1);
        });
      });
      tdDel.appendChild(btnDel);
      tr.appendChild(tdDel);

      tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    wrap.innerHTML = "";
    wrap.appendChild(table);
  }

  _renderTasksTable() {
    const wrap = this._el("tasks-editor");
    const tasks = this.instance.tasks || [];
    if (tasks.length === 0) {
      wrap.innerHTML = '<p class="muted">No tasks yet. Pick the <strong>Task</strong> tool and click the map to add one.</p>';
      return;
    }

    const taskColors = buildTaskColorMap(this.instance);
    const diagSet = new Set(
      this.planResult && this.planResult.diagnosis ? this.planResult.diagnosis.tasks || [] : []
    );
    const m = this.instance.slots.length;
    const robotIds = (this.instance.robots || []).map((r) => r.id);

    const table = document.createElement("table");
    table.className = "data-table";
    table.innerHTML = `<thead><tr>
      <th>Task</th><th>Pickup cell</th><th><span data-explain="eligible">Eligible robots</span></th>
      <th><span data-explain="window">Window [e, l]</span></th><th><span data-explain="precedence">After</span></th><th></th>
    </tr></thead>`;
    const tbody = document.createElement("tbody");

    tasks.forEach((task, tIdx) => {
      const tr = document.createElement("tr");
      if (this.selectedTaskId === task.id) tr.classList.add("row-selected");
      if (diagSet.has(task.id)) tr.classList.add("row-diag");
      tr.addEventListener("click", (ev) => {
        if (ev.target.closest("input, button, label")) return;
        this.selectedTaskId = task.id;
        this._renderGrid();
        this._renderTasksTable();
      });

      const tdId = document.createElement("td");
      tdId.innerHTML = `<span class="task-badge" style="background:${taskColors.get(task.id) || "#2563EB"}">${escapeHtml(task.id)}</span>`;
      tr.appendChild(tdId);

      const tdPos = document.createElement("td");
      tdPos.className = "mono";
      tdPos.textContent = `[${task.pickup[0]}, ${task.pickup[1]}]`;
      tr.appendChild(tdPos);

      // Eligible robots
      const tdElig = document.createElement("td");
      const eligList = document.createElement("div");
      eligList.className = "check-list";
      const eligSet = new Set(task.eligible || []);
      for (const rid of robotIds) {
        const lbl = document.createElement("label");
        lbl.className = "check-pill";
        const chk = document.createElement("input");
        chk.type = "checkbox";
        chk.checked = eligSet.has(rid);
        chk.addEventListener("change", () => {
          this._mutateInstance((cur) => {
            const set = new Set(cur.tasks[tIdx].eligible || []);
            if (chk.checked) set.add(rid);
            else set.delete(rid);
            cur.tasks[tIdx].eligible = robotIds.filter((id) => set.has(id));
          });
        });
        lbl.appendChild(chk);
        lbl.appendChild(document.createTextNode(rid));
        eligList.appendChild(lbl);
      }
      tdElig.appendChild(eligList);
      tr.appendChild(tdElig);

      // Window [e, l]
      const tdWin = document.createElement("td");
      tdWin.style.whiteSpace = "nowrap";
      const inE = document.createElement("input");
      inE.type = "number";
      inE.min = "1";
      inE.max = String(m);
      inE.style.width = "42px";
      inE.value = String(task.window[0]);
      inE.addEventListener("change", () => {
        const v = parseInt(inE.value, 10);
        this._mutateInstance((cur) => {
          cur.tasks[tIdx].window[0] = Number.isNaN(v) ? 1 : v;
        });
      });
      const inL = document.createElement("input");
      inL.type = "number";
      inL.min = "1";
      inL.max = String(m);
      inL.style.width = "42px";
      inL.value = String(task.window[1]);
      inL.addEventListener("change", () => {
        const v = parseInt(inL.value, 10);
        this._mutateInstance((cur) => {
          cur.tasks[tIdx].window[1] = Number.isNaN(v) ? m : v;
        });
      });
      tdWin.appendChild(inE);
      tdWin.appendChild(document.createTextNode(" – "));
      tdWin.appendChild(inL);
      tr.appendChild(tdWin);

      // Làm sau (after)
      const tdAfter = document.createElement("td");
      const afterList = document.createElement("div");
      afterList.className = "check-list";
      const afterSet = new Set(task.after || []);
      const others = tasks.filter((o) => o.id !== task.id);
      if (others.length === 0) {
        afterList.innerHTML = '<span class="muted">—</span>';
      } else {
        for (const other of others) {
          const lbl = document.createElement("label");
          lbl.className = "check-pill";
          const chk = document.createElement("input");
          chk.type = "checkbox";
          chk.checked = afterSet.has(other.id);
          chk.addEventListener("change", () => {
            this._mutateInstance((cur) => {
              const set = new Set(cur.tasks[tIdx].after || []);
              if (chk.checked) set.add(other.id);
              else set.delete(other.id);
              cur.tasks[tIdx].after = cur.tasks
                .map((x) => x.id)
                .filter((id) => id !== task.id && set.has(id));
            });
          });
          lbl.appendChild(chk);
          lbl.appendChild(document.createTextNode(other.id));
          afterList.appendChild(lbl);
        }
      }
      tdAfter.appendChild(afterList);
      tr.appendChild(tdAfter);

      // Xoá task
      const tdDel = document.createElement("td");
      const btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.className = "btn btn-xs";
      btnDel.textContent = "×";
      btnDel.title = `Remove task ${task.id}`;
      btnDel.addEventListener("click", () => {
        this._mutateInstance((cur) => {
          const removedId = cur.tasks[tIdx].id;
          cur.tasks.splice(tIdx, 1);
          for (const t of cur.tasks) {
            t.after = (t.after || []).filter((dep) => dep !== removedId);
          }
          if (this.selectedTaskId === removedId) this.selectedTaskId = null;
        });
      });
      tdDel.appendChild(btnDel);
      tr.appendChild(tdDel);

      tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    wrap.innerHTML = "";
    wrap.appendChild(table);
  }

  _setValidationState(ok, message = "") {
    this.valid = ok;
    this.validationError = message;
    this._el("btn-plan").disabled = !ok;
    // Popup sửa dữ liệu che hộp kiểm hợp lệ ở dưới bản đồ nên có bản sao riêng
    for (const box of [this._el("validation-box"), this._el("editor-validation")]) {
      box.className = `validation-box ${ok ? "validation-ok" : "validation-err"}`;
      box.textContent = ok ? "✓ Warehouse data is valid." : message;
    }
  }

  validateAndPlan({ immediate = false } = {}) {
    if (!this.instance) return Promise.resolve();
    const seq = ++this._editSeq;
    if (this._validateTimer) {
      clearTimeout(this._validateTimer);
      this._validateTimer = null;
    }

    const execute = async () => {
      const jsonStr = JSON.stringify(this.instance);
      try {
        await this.client.call("check_instance", jsonStr);
        if (seq !== this._editSeq) return;
        if (this.mode === "energy" && (!this.instance.energy || !this.instance.energy.enabled)) {
          this._setValidationState(false, "Extended mode requires energy.enabled = true.");
          return;
        }
        this._setValidationState(true);
        if (this.mode === "energy" && this.showEnergyLayer) {
          await this._refreshEnergyLayer();
        }
        if (this.autoReplan || immediate) {
          await this.runPlan();
        }
      } catch (err) {
        if (err instanceof CancelledError || err.cancelled) return;
        if (seq !== this._editSeq) return;
        this._setValidationState(false, err.message || String(err));
      }
    };

    if (immediate) {
      return execute();
    }
    return new Promise((resolve) => {
      this._validateTimer = setTimeout(async () => {
        this._validateTimer = null;
        await execute();
        resolve();
      }, 200);
    });
  }

  async _refreshEnergyLayer() {
    if (!this.instance || !this.valid) return;
    try {
      const res = await this.client.call("energy_layer", JSON.stringify(this.instance));
      this.energyLayerMatrix = res.matrix;
      this._renderGrid();
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return;
      this.energyLayerMatrix = null;
      this._renderGrid();
    }
  }

  async runPlan() {
    if (!this.instance || !this.valid) return null;
    const seq = ++this._planSeq;
    const { algo, method, timeLimitS } = this.getGlobalConfig();
    const jsonStr = JSON.stringify(this.instance);

    try {
      const res = await this.client.call("plan", jsonStr, this.mode, algo, method, timeLimitS);
      if (seq !== this._planSeq) return null;
      this.planResult = res;
      this.previewAlgo = null;
      this._renderPreviewBanner();
      if (this.compareData) {
        this._renderCompareSection();
      }
      if (this.mode === "energy") {
        this._syncAlgoMatrixHighlight();
      }
      this._renderStepBanner();
      this._renderGrid();
      this._renderTasksTable();
      renderResultsSection(
        this._el("results-root"),
        this.mode,
        this.instance,
        res,
        algo,
        this._el("plan-summary")
      );
      renderGanttChart(this._el("gantt-chart"), this.instance, res, this.mode);
      if (this.mode === "energy") {
        renderBatteryChart(this._el("battery-chart"), this.instance, res);
      }
      this.animator.setPlan(this.instance, res);
      return res;
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) {
        const root = this._el("plan-summary") || this._el("results-root");
        const msg = document.createElement("div");
        msg.className = "alert alert-warn";
        msg.textContent = "Planning was stopped at your request. The warehouse data is unchanged.";
        root.prepend(msg);
        return null;
      }
      if (seq !== this._planSeq) return null;
      this._setValidationState(false, err.message || String(err));
      return null;
    }
  }

  // ---------- Form "Tìm đường có pin" (View 2) ----------

  _pointOptionsForEnergyPath() {
    const inst = this.instance;
    const opts = [{ value: "depot", label: `Depot [${inst.depot[0]}, ${inst.depot[1]}]`, cell: inst.depot }];
    for (const t of inst.tasks || []) {
      opts.push({ value: `task:${t.id}`, label: `Task ${t.id} [${t.pickup[0]}, ${t.pickup[1]}]`, cell: t.pickup });
    }
    for (const s of (inst.energy && inst.energy.stations) || []) {
      const stLabel = s.active ? "on" : "off";
      opts.push({
        value: `station:${s.id}`,
        label: `Station ${s.id} [${s.cell[0]}, ${s.cell[1]}] (${stLabel})`,
        cell: s.cell,
      });
    }
    opts.push({ value: "__custom__", label: "Custom coordinates", cell: null });
    return opts;
  }

  _syncEnergyPathOptions() {
    if (this.mode !== "energy" || !this.instance) return;
    const startSel = this.container.querySelector("#energy-ep-start");
    const goalSel = this.container.querySelector("#energy-ep-goal");
    const robotSel = this.container.querySelector("#energy-ep-robot");
    const opts = this._pointOptionsForEnergyPath();

    const prevStart = startSel.value;
    const prevGoal = goalSel.value;
    const prevRobot = robotSel.value;

    const fill = (sel, preferred) => {
      sel.innerHTML = "";
      for (const o of opts) {
        const opt = document.createElement("option");
        opt.value = o.value;
        opt.textContent = o.label;
        sel.appendChild(opt);
      }
      if (opts.some((o) => o.value === preferred)) {
        sel.value = preferred;
      }
    };

    const defaultGoal = this.instance.tasks && this.instance.tasks[0] ? `task:${this.instance.tasks[0].id}` : "depot";
    fill(startSel, prevStart || "depot");
    fill(goalSel, prevGoal || defaultGoal);

    robotSel.innerHTML = "";
    for (const r of this.instance.robots || []) {
      const opt = document.createElement("option");
      opt.value = r.id;
      opt.textContent = `${r.id} (B_max = ${r.B_max})`;
      robotSel.appendChild(opt);
    }
    if ((this.instance.robots || []).some((r) => r.id === prevRobot)) {
      robotSel.value = prevRobot;
    }

    const height = this.instance.grid.length;
    const width = height > 0 ? this.instance.grid[0].length : 0;
    for (const id of ["#energy-ep-start-r", "#energy-ep-goal-r"]) {
      this.container.querySelector(id).max = String(Math.max(0, height - 1));
    }
    for (const id of ["#energy-ep-start-c", "#energy-ep-goal-c"]) {
      this.container.querySelector(id).max = String(Math.max(0, width - 1));
    }

    this._syncEnergyPathCustomVisibility();
    if (!this.energyPathResult) {
      renderEnergyPathOutput(this.container.querySelector("#energy-ep-output"), this.instance, null);
    }
  }

  _syncEnergyPathCustomVisibility() {
    const startCustom = this.container.querySelector("#energy-ep-start").value === "__custom__";
    const goalCustom = this.container.querySelector("#energy-ep-goal").value === "__custom__";
    this.container
      .querySelectorAll(".ep-custom-start")
      .forEach((el) => el.classList.toggle("hidden", !startCustom));
    this.container
      .querySelectorAll(".ep-custom-goal")
      .forEach((el) => el.classList.toggle("hidden", !goalCustom));
  }

  _resolveEpCell(selectValue, rInputId, cInputId) {
    if (selectValue === "__custom__") {
      return [
        parseInt(this.container.querySelector(rInputId).value, 10) || 0,
        parseInt(this.container.querySelector(cInputId).value, 10) || 0,
      ];
    }
    const found = this._pointOptionsForEnergyPath().find((o) => o.value === selectValue);
    return found && found.cell ? found.cell : this.instance.depot;
  }

  async _runEnergyPathQuery() {
    const errBox = this.container.querySelector("#energy-ep-error");
    errBox.classList.add("hidden");
    errBox.textContent = "";

    const startCell = this._resolveEpCell(
      this.container.querySelector("#energy-ep-start").value,
      "#energy-ep-start-r",
      "#energy-ep-start-c"
    );
    const goalCell = this._resolveEpCell(
      this.container.querySelector("#energy-ep-goal").value,
      "#energy-ep-goal-r",
      "#energy-ep-goal-c"
    );
    const bStart = parseInt(this.container.querySelector("#energy-ep-bstart").value, 10);
    const algo = this.container.querySelector("#energy-ep-algo").value;
    const pruneMap = this.container.querySelector("#energy-ep-prune-map").checked;
    const pruneDom = this.container.querySelector("#energy-ep-prune-dom").checked;
    const rid = this.container.querySelector("#energy-ep-robot").value;
    const robot = (this.instance.robots || []).find((r) => r.id === rid) || this.instance.robots[0];
    const bMax = robot && typeof robot.B_max === "number" ? robot.B_max : 26;

    try {
      const res = await this.client.call(
        "energy_path",
        JSON.stringify(this.instance),
        startCell[0],
        startCell[1],
        Number.isNaN(bStart) ? 0 : bStart,
        goalCell[0],
        goalCell[1],
        algo,
        pruneMap,
        pruneDom,
        bMax
      );
      this.energyPathResult = res;
      this.energyPathCells = { start: startCell, goal: goalCell };
      renderEnergyPathOutput(
        this.container.querySelector("#energy-ep-output"),
        this.instance,
        res,
        startCell,
        goalCell
      );
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return;
      errBox.textContent = err.message || String(err);
      errBox.classList.remove("hidden");
    }
  }

  // ---------- Đồng bộ hoạt hình robot (Phase 2) ----------

  _onAnimationFrame(frame) {
    this.lastFrame = frame;
    renderRobotOverlay(this._el("svg-grid"), this.instance, frame, this.mode);

    const minute = frame ? frame.minute : 0;
    updateChartPlayhead(this.container.querySelector(`#${this.mode}-gantt-chart`), minute);
    if (this.mode === "energy") {
      updateChartPlayhead(this.container.querySelector("#energy-battery-chart"), minute);
    }

    const ttWrap = this.container.querySelector(`#${this.mode}-timetable-wrap`);
    if (ttWrap) {
      const activeSlot = frame ? String(frame.activeSlot) : null;
      ttWrap.querySelectorAll("tbody tr[data-slot]").forEach((tr) => {
        tr.classList.toggle("row-active-slot", activeSlot !== null && tr.dataset.slot === activeSlot);
      });
    }
  }

  // ---------- MS16: so sánh 5 thuật toán, bảng khả dụng và đánh dấu thanh đỉnh ----------

  _initTopBarNonOptimalBadge() {
    const algoSel = document.getElementById("global-algo");
    const methodSel = document.getElementById("global-method");
    const viewEnergy = document.getElementById("view-energy");
    if (!algoSel || !viewEnergy) return;

    let badge = document.getElementById("global-algo-nonopt-badge");
    if (!badge) {
      badge = document.createElement("span");
      badge.id = "global-algo-nonopt-badge";
      badge.className = "algo-nonopt-badge hidden";
      badge.textContent = "not time-optimal";
      const label = algoSel.closest("label") || algoSel.parentElement;
      if (label) {
        label.appendChild(badge);
      }
    }

    const sync = () => {
      const isEnergyVisible = !viewEnergy.classList.contains("hidden");
      const isNonOpt = NON_OPTIMAL_ALGOS.has(algoSel.value);
      badge.classList.toggle("hidden", !(isEnergyVisible && isNonOpt));
      this._syncAlgoMatrixHighlight();
    };

    algoSel.addEventListener("change", sync);
    if (methodSel) {
      methodSel.addEventListener("change", sync);
    }
    const observer = new MutationObserver(sync);
    observer.observe(viewEnergy, { attributes: true, attributeFilter: ["class"] });
    sync();
  }

  async _loadAlgoMatrix() {
    try {
      const resp = await fetch("content/algo_matrix.json", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      this.algoMatrixData = await resp.json();
      this._renderAlgoMatrix();
    } catch (err) {
      const body = this.container.querySelector("#energy-algo-matrix-body");
      if (body) {
        body.innerHTML = `<p class="muted">Could not load the algorithm comparison table: ${escapeHtml(err.message || err)}</p>`;
      }
    }
  }

  _renderAlgoMatrix() {
    const body = this.container.querySelector("#energy-algo-matrix-body");
    if (!body || !this.algoMatrixData) return;
    const { columns = [], rows = [] } = this.algoMatrixData;
    const headCells = columns.map((col) => `<th>${escapeHtml(col)}</th>`).join("");
    const bodyRows = rows
      .map((row) => {
        const tds = columns
          .map((col) => `<td>${escapeHtml((row.cells && row.cells[col]) ?? "—")}</td>`)
          .join("");
        return `<tr data-matrix-kind="${escapeHtml(row.kind)}" data-matrix-key="${escapeHtml(row.key)}">
          <td><strong>${escapeHtml(row.label)}</strong></td>
          ${tds}
        </tr>`;
      })
      .join("");
    body.innerHTML = `
      <div class="data-table-wrap">
        <table class="data-table algo-matrix-table">
          <thead><tr><th>Algorithm / Method</th>${headCells}</tr></thead>
          <tbody>${bodyRows}</tbody>
        </table>
      </div>
    `;
    this._syncAlgoMatrixHighlight();
  }

  _syncAlgoMatrixHighlight() {
    const body = this.container.querySelector("#energy-algo-matrix-body");
    if (!body) return;
    const { algo, method } = this.getGlobalConfig();
    body.querySelectorAll("tbody tr[data-matrix-key]").forEach((tr) => {
      const kind = tr.dataset.matrixKind;
      const key = tr.dataset.matrixKey;
      const active = (kind === "search" && key === algo) || (kind === "csp" && key === method);
      tr.classList.toggle("row-selected", active);
    });
  }

  _invalidateCompare() {
    this.previewAlgo = null;
    this._renderPreviewBanner();
    if (this.compareData) {
      this.compareStale = true;
      this._renderCompareSection();
    }
    if (this.mode === "energy") {
      this.epCompareRows = null;
      this.epCompareSelectedAlgo = null;
      const epCmpBox = this.container.querySelector("#energy-ep-compare-table");
      if (epCmpBox) epCmpBox.innerHTML = "";
    }
  }

  _activeGridPlan() {
    if (!this.previewAlgo || !this.compareData || this.compareStale) {
      return this.planResult;
    }
    const row = (this.compareData.rows || []).find((r) => r.algo === this.previewAlgo);
    if (!row) return this.planResult;
    return {
      status: row.status,
      routes: (this.compareData.routes && this.compareData.routes[this.previewAlgo]) || [],
      timetable: (this.compareData.timetables && this.compareData.timetables[this.previewAlgo]) || [],
      outward_paths:
        (this.compareData.outward_paths && this.compareData.outward_paths[this.previewAlgo]) || {},
      diagnosis: row.diagnosis_code
        ? { code: row.diagnosis_code, tasks: row.diagnosis_tasks || [] }
        : null,
    };
  }

  _renderPreviewBanner() {
    const banner = this._el("preview-banner");
    const label = this._el("preview-label");
    if (!banner || !label) return;
    if (!this.previewAlgo) {
      banner.classList.add("hidden");
      label.textContent = "";
      return;
    }
    label.textContent = `Showing the routes of: ${ALGO_DISPLAY[this.previewAlgo] || this.previewAlgo}`;
    banner.classList.remove("hidden");
  }

  _selectCompareAlgo(algo) {
    if (!this.compareData || this.compareStale) return;
    this.previewAlgo = algo;
    this._renderPreviewBanner();
    this._renderCompareSection();
    this._renderGrid();
  }

  _restoreCurrentPlanPreview() {
    this.previewAlgo = null;
    this._renderPreviewBanner();
    this._renderCompareSection();
    this._renderGrid();
  }

  _renderCompareSection() {
    const root = this._el("compare-table-root");
    if (!root) return;
    renderAlgoCompareTable(root, this.mode, this.compareData, {
      selectedAlgo: this.previewAlgo,
      stale: this.compareStale,
      onSelectAlgo: (algo) => this._selectCompareAlgo(algo),
    });
  }

  async _runCompareAlgorithms() {
    if (!this.instance || !this.valid) return;
    const errBox = this._el("compare-error");
    errBox.classList.add("hidden");
    errBox.textContent = "";
    const btn = this._el("btn-compare-algos");
    const { method, timeLimitS } = this.getGlobalConfig();

    btn.disabled = true;
    try {
      const res = await this.client.call(
        "compare_plan_algorithms",
        JSON.stringify(this.instance),
        this.mode,
        method,
        timeLimitS
      );
      this.compareData = res;
      this.compareStale = false;
      this.previewAlgo = null;
      this._renderPreviewBanner();
      this._renderCompareSection();
      this._renderGrid();
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return;
      errBox.textContent = err.message || String(err);
      errBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
    }
  }

  async _runEnergyPathCompare() {
    const errBox = this.container.querySelector("#energy-ep-error");
    errBox.classList.add("hidden");
    errBox.textContent = "";

    const startCell = this._resolveEpCell(
      this.container.querySelector("#energy-ep-start").value,
      "#energy-ep-start-r",
      "#energy-ep-start-c"
    );
    const goalCell = this._resolveEpCell(
      this.container.querySelector("#energy-ep-goal").value,
      "#energy-ep-goal-r",
      "#energy-ep-goal-c"
    );
    const bStart = parseInt(this.container.querySelector("#energy-ep-bstart").value, 10);
    const pruneMap = this.container.querySelector("#energy-ep-prune-map").checked;
    const pruneDom = this.container.querySelector("#energy-ep-prune-dom").checked;
    const rid = this.container.querySelector("#energy-ep-robot").value;
    const robot = (this.instance.robots || []).find((r) => r.id === rid) || this.instance.robots[0];
    const bMax = robot && typeof robot.B_max === "number" ? robot.B_max : 26;

    const btn = this.container.querySelector("#energy-ep-compare");
    btn.disabled = true;
    try {
      const res = await this.client.call(
        "compare_energy_paths",
        JSON.stringify(this.instance),
        startCell[0],
        startCell[1],
        Number.isNaN(bStart) ? 0 : bStart,
        goalCell[0],
        goalCell[1],
        pruneMap,
        pruneDom,
        bMax
      );
      this.epCompareRows = res.rows || [];
      this.energyPathCells = { start: startCell, goal: goalCell };
      const firstRow =
        this.epCompareRows.find((r) => r.algo === "astar") || this.epCompareRows[0] || null;
      this.epCompareSelectedAlgo = firstRow ? firstRow.algo : null;
      this._renderEnergyPathCompareSection();
      if (firstRow) {
        this.energyPathResult = firstRow;
        renderEnergyPathOutput(
          this.container.querySelector("#energy-ep-output"),
          this.instance,
          firstRow,
          startCell,
          goalCell
        );
      }
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return;
      errBox.textContent = err.message || String(err);
      errBox.classList.remove("hidden");
    } finally {
      btn.disabled = false;
    }
  }

  _renderEnergyPathCompareSection() {
    const box = this.container.querySelector("#energy-ep-compare-table");
    if (!box) return;
    renderEnergyPathCompareTable(box, this.epCompareRows || [], {
      selectedAlgo: this.epCompareSelectedAlgo,
      onSelectRow: (row) => {
        this.epCompareSelectedAlgo = row.algo;
        this.energyPathResult = row;
        this._renderEnergyPathCompareSection();
        if (this.energyPathCells) {
          renderEnergyPathOutput(
            this.container.querySelector("#energy-ep-output"),
            this.instance,
            row,
            this.energyPathCells.start,
            this.energyPathCells.goal
          );
        }
      },
    });
  }
}
