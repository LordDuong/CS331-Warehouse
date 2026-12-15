/**
 * View 3: "Tìm đường từng bước" — phát lại từng bước quá trình mở rộng của 5 thuật toán (MS15 §4.4).
 * Gọi ``bridge.compare_search(..., true)`` và ``bridge.random_search_case(...)`` qua Pyodide;
 * JavaScript chỉ dựng khung hình từ mảng ``trace`` và bảng kết quả Python trả về.
 */

import { CancelledError } from "./pyodide_client.js";

const ALGO_ORDER = ["bfs", "dfs", "ucs", "greedy", "astar"];
const ALGO_LABELS = {
  bfs: "BFS",
  dfs: "DFS",
  ucs: "UCS",
  greedy: "Greedy",
  astar: "A*",
};

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatMs(ms) {
  const val = Number(ms || 0);
  return val < 0.1 ? "< 0,1 ms" : `${val.toFixed(3)} ms`;
}

/**
 * Tính trạng thái khung hình tại bước ``stepCount`` từ mảng ``trace``.
 * frontierSize = pushes - expands - skips (đúng bằng độ dài hàng đợi/ngăn xếp/heap theo C16).
 */
function buildFrameState(trace, stepCount) {
  const limit = Math.max(0, Math.min(stepCount, trace.length));
  const frontier = new Set();
  const closed = new Set();
  let pushes = 0;
  let expands = 0;
  let skips = 0;
  let currentExpanded = null;

  for (let i = 0; i < limit; i++) {
    const [kind, r, c] = trace[i];
    const key = `${r},${c}`;
    if (kind === "push") {
      pushes += 1;
      if (!closed.has(key)) {
        frontier.add(key);
      }
    } else if (kind === "expand") {
      expands += 1;
      frontier.delete(key);
      closed.add(key);
      currentExpanded = [r, c];
    } else if (kind === "skip") {
      skips += 1;
      frontier.delete(key);
    }
  }

  return {
    limit,
    finished: limit >= trace.length,
    pushes,
    expands,
    skips,
    frontierSize: pushes - expands - skips,
    frontier,
    closed,
    currentExpanded,
  };
}

/**
 * Vẽ một khung hình phát lại lên phần tử ``<canvas>`` (mượt ngay cả với lưới 50×50).
 */
function drawReplayCanvas(canvas, searchCase, algoResult, stepCount) {
  const rows = searchCase.grid || [];
  const height = rows.length;
  const width = height > 0 ? rows[0].length : 0;
  const terrain = searchCase.terrain || { "#": "shelf", ".": "normal", "~": "slow" };
  const trace = (algoResult && algoResult.trace) || [];
  const frame = buildFrameState(trace, stepCount);

  const maxSide = Math.max(height, width, 1);
  const targetPx = maxSide >= 40 ? 500 : maxSide >= 20 ? 440 : 380;
  const cellPx = Math.max(8, Math.floor(targetPx / maxSide));
  const pad = 12;
  const cssW = pad * 2 + width * cellPx;
  const cssH = pad * 2 + height * cellPx;
  const dpr = window.devicePixelRatio || 1;

  canvas.style.width = `${cssW}px`;
  canvas.style.height = `${cssH}px`;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }

  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  ctx.fillStyle = "#F8FAFC";
  ctx.fillRect(0, 0, cssW, cssH);

  // Vẽ từng ô: địa hình + trạng thái frontier (nhạt) / closed (đậm hơn)
  for (let r = 0; r < height; r++) {
    const rowStr = rows[r];
    for (let c = 0; c < width; c++) {
      const x = pad + c * cellPx;
      const y = pad + r * cellPx;
      const kind = terrain[rowStr[c]] || "normal";
      const key = `${r},${c}`;

      if (kind === "shelf") {
        ctx.fillStyle = "#475569";
      } else if (kind === "slow") {
        ctx.fillStyle = "#F6C873";
      } else {
        ctx.fillStyle = "#FFFFFF";
      }
      ctx.fillRect(x, y, cellPx, cellPx);

      if (frame.closed.has(key)) {
        ctx.fillStyle = kind === "slow" ? "rgba(37, 99, 235, 0.48)" : "#60A5FA";
        ctx.fillRect(x, y, cellPx, cellPx);
      } else if (frame.frontier.has(key)) {
        ctx.fillStyle = kind === "slow" ? "rgba(14, 165, 233, 0.35)" : "#BAE6FD";
        ctx.fillRect(x, y, cellPx, cellPx);
      }

      if (cellPx >= 12) {
        ctx.strokeStyle = "#CBD5E1";
        ctx.lineWidth = 0.7;
        ctx.strokeRect(x, y, cellPx, cellPx);
      }
    }
  }

  // Ô vừa mở rộng: viền nổi bật
  if (frame.currentExpanded) {
    const [er, ec] = frame.currentExpanded;
    const x = pad + ec * cellPx;
    const y = pad + er * cellPx;
    ctx.strokeStyle = "#EA580C";
    ctx.lineWidth = Math.max(2, Math.min(3.5, cellPx * 0.16));
    ctx.strokeRect(x + 1, y + 1, cellPx - 2, cellPx - 2);
  }

  // Cuối quá trình phát lại: vẽ đường đi tìm thấy
  if (frame.finished && algoResult && algoResult.found && algoResult.path.length > 0) {
    ctx.beginPath();
    algoResult.path.forEach(([r, c], idx) => {
      const cx = pad + c * cellPx + cellPx / 2;
      const cy = pad + r * cellPx + cellPx / 2;
      if (idx === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    });
    ctx.strokeStyle = "#15803D";
    ctx.lineWidth = Math.max(2.5, Math.min(5, cellPx * 0.24));
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.stroke();
  }

  // Đánh dấu S (xuất phát) và G (đích)
  const drawPin = ([r, c], label, fill) => {
    if (r < 0 || r >= height || c < 0 || c >= width) return;
    const cx = pad + c * cellPx + cellPx / 2;
    const cy = pad + r * cellPx + cellPx / 2;
    const rad = Math.max(4, Math.min(13, cellPx * 0.36));
    ctx.beginPath();
    ctx.arc(cx, cy, rad, 0, Math.PI * 2);
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.strokeStyle = "#FFFFFF";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    if (cellPx >= 16) {
      ctx.fillStyle = "#FFFFFF";
      ctx.font = `700 ${Math.max(9, Math.round(cellPx * 0.32))}px system-ui, sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, cx, cy + 0.5);
    }
  };

  drawPin(searchCase.start, "S", "#0F172A");
  drawPin(searchCase.goal, "G", "#DC2626");

  return { frame, pad, cellPx, width, height };
}

export class SearchReplayView {
  constructor({ container, client, getBaseInstance }) {
    this.container = container;
    this.client = client;
    this.getBaseInstance = getBaseInstance;

    this.source = "current"; // "current" | "random"
    this.clickTarget = null; // null | "start" | "goal"
    this.currentStartCell = [3, 4];
    this.currentGoalCell = [7, 4];
    this.randomCase = null;
    this.randomLabel = "";

    this.activeCase = null;
    this.caseLabel = "";
    this.results = null;

    this.compareMode = true; // true = 2 thuật toán song song, false = 1 thuật toán
    this.leftAlgo = "bfs";
    this.rightAlgo = "astar";

    this.stepIndex = 0;
    this.maxSteps = 0;
    this.speed = 12; // sự kiện / giây
    this.playing = false;
    this._rafId = null;
    this._lastTs = null;
    this._accSteps = 0;
    this._canvasMeta = { left: null, right: null };

    this._buildDom();
  }

  _el(id) {
    return this.container.querySelector(`#${id}`);
  }

  _buildDom() {
    const algoOptions = ALGO_ORDER.map(
      (a) => `<option value="${a}">${ALGO_LABELS[a]}</option>`
    ).join("");

    this.container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Tìm đường từng bước — So sánh 5 thuật toán (Module 1)</h2>
            <p class="card-subtitle">
              Quan sát trực tiếp thứ tự mở rộng (<span data-explain="closed">closed</span>),
              hàng đợi biên (<span data-explain="frontier">frontier</span>) và chi phí tối ưu
              (<span data-explain="optimal">optimal</span>) chạy trên chính mã <code>warehouse/search.py</code>.
            </p>
          </div>
          <div style="display:flex; gap:8px; align-items:center;">
            <label class="inline-field">
              <input id="search-src-current" type="radio" name="search-source" value="current" checked>
              Kho hiện tại (Tab 1)
            </label>
            <label class="inline-field">
              <input id="search-src-random" type="radio" name="search-source" value="random">
              Kho ngẫu nhiên (Exp 1)
            </label>
          </div>
        </div>

        <div id="search-current-panel" class="random-panel">
          <label class="inline-field">Điểm đầu (S)
            <select id="search-start-select" style="width:auto;"></select>
          </label>
          <label class="inline-field">Điểm đích (G)
            <select id="search-goal-select" style="width:auto;"></select>
          </label>
          <button id="search-pick-start" type="button" class="btn btn-xs">🎯 Bấm ô chọn S</button>
          <button id="search-pick-goal" type="button" class="btn btn-xs">🎯 Bấm ô chọn G</button>
          <button id="search-run-current" type="button" class="btn btn-primary btn-sm">▶ Chạy lại từ Tab 1</button>
          <span id="search-pick-hint" class="muted"></span>
        </div>

        <div id="search-random-panel" class="random-panel hidden">
          <label class="inline-field">Kích thước
            <select id="search-rand-size" style="width:auto;">
              <option value="10">10 × 10</option>
              <option value="20" selected>20 × 20</option>
              <option value="50">50 × 50</option>
            </select>
          </label>
          <label class="inline-field">Mật độ vật cản
            <select id="search-rand-density" style="width:auto;">
              <option value="0.1">0.1</option>
              <option value="0.2" selected>0.2</option>
              <option value="0.3">0.3</option>
            </select>
          </label>
          <label class="inline-field">
            <input id="search-rand-weighted" type="checkbox" checked> Chi phí không đều (15% ô chậm)
          </label>
          <label class="inline-field">
            <input id="search-rand-walled" type="checkbox"> Đích bị vây kín
          </label>
          <label class="inline-field">Seed
            <input id="search-rand-seed" type="number" min="0" value="0" style="width:82px;">
          </label>
          <button id="search-rand-gen" type="button" class="btn btn-primary btn-sm">🎲 Sinh kho ngẫu nhiên</button>
          <button id="search-rand-next" type="button" class="btn btn-sm">Seed kế tiếp</button>
          <div class="muted" style="flex-basis:100%;">
            Nhập đúng <code>seed</code>, kích thước, mật độ vật cản và loại chi phí từ một dòng trong
            <code>results/exp1_search_raw.csv</code> sẽ dựng lại chính xác ca thí nghiệm Exp 1 đó.
            Ví dụ: <code>100100</code> = 10 × 10, chi phí đều, mật độ 0.1.
            Với chế độ <em>đích bị vây kín</em>, thử <code>105000</code>.
          </div>
        </div>

        <div id="search-error-box" class="alert alert-error hidden"></div>
      </div>

      <div class="card">
        <div class="search-toolbar">
          <div style="display:flex; flex-wrap:wrap; gap:10px; align-items:center;">
            <label class="inline-field">
              <input id="search-compare-toggle" type="checkbox" checked> So sánh 2 thuật toán song song
            </label>
            <label class="inline-field">Thuật toán 1
              <select id="search-algo-left" style="width:auto;">${algoOptions}</select>
            </label>
            <label class="inline-field" id="search-algo-right-wrap">Thuật toán 2
              <select id="search-algo-right" style="width:auto;">${algoOptions}</select>
            </label>
          </div>
          <div class="search-legend">
            <span class="legend-item"><span class="swatch-box" style="background:#BAE6FD;"></span><span data-explain="frontier">Frontier (đã đẩy)</span></span>
            <span class="legend-item"><span class="swatch-box" style="background:#60A5FA;"></span><span data-explain="closed">Closed (đã mở)</span></span>
            <span class="legend-item"><span class="swatch-box" style="background:#FFFFFF;border:2px solid #EA580C;"></span>Ô vừa mở</span>
            <span class="legend-item"><span class="swatch-box" style="background:#15803D;"></span>Đường đi</span>
          </div>
        </div>

        <div class="anim-bar" style="margin:10px 0 14px;">
          <div class="anim-controls-left">
            <button id="search-btn-play" type="button" class="btn btn-primary btn-sm">▶ Chạy</button>
            <button id="search-btn-prev" type="button" class="btn btn-sm">−1 bước</button>
            <button id="search-btn-next" type="button" class="btn btn-sm">+1 bước</button>
            <button id="search-btn-reset" type="button" class="btn btn-sm">⏮ Đầu</button>
            <button id="search-btn-end" type="button" class="btn btn-sm">⏭ Cuối</button>
            <label class="inline-field">Tốc độ
              <select id="search-speed" style="width:auto;">
                <option value="2">2 bước/s</option>
                <option value="6">6 bước/s</option>
                <option value="12" selected>12 bước/s</option>
                <option value="35">35 bước/s</option>
                <option value="120">120 bước/s</option>
              </select>
            </label>
          </div>
          <div class="anim-scrubber-wrap">
            <input id="search-scrubber" type="range" min="0" max="0" step="1" value="0">
            <span id="search-step-readout" class="anim-time mono">Bước 0 / 0</span>
          </div>
        </div>

        <p id="search-case-label" class="muted" style="margin:0 0 10px;"></p>

        <div id="search-panes" class="search-panes">
          <div class="search-pane" id="search-pane-left">
            <div class="search-pane-head">
              <strong id="search-left-title">BFS</strong>
              <span id="search-left-counters" class="mono muted"></span>
            </div>
            <div class="search-canvas-wrap">
              <canvas id="search-canvas-left"></canvas>
            </div>
            <div id="search-left-final" class="search-final-line muted"></div>
          </div>

          <div class="search-pane" id="search-pane-right">
            <div class="search-pane-head">
              <strong id="search-right-title">A*</strong>
              <span id="search-right-counters" class="mono muted"></span>
            </div>
            <div class="search-canvas-wrap">
              <canvas id="search-canvas-right"></canvas>
            </div>
            <div id="search-right-final" class="search-final-line muted"></div>
          </div>
        </div>
      </div>

      <div class="card">
        <h3 class="card-title" style="margin-bottom:8px;">Bảng so sánh đủ 5 thuật toán</h3>
        <div id="search-compare-table" class="data-table-wrap"></div>
        <p class="muted" style="margin:8px 0 0;">
          Lưu ý: đồng hồ trình duyệt (<code>perf_counter</code>) có độ phân giải thô ở mức 0,1 ms;
          để so sánh tốc độ chính xác, hãy xem Exp 1 / Exp 2 (chạy trên CPython, <code>results/</code>) trong tab <strong>Thí nghiệm</strong>.
        </p>
      </div>
    `;

    this._el("search-algo-left").value = this.leftAlgo;
    this._el("search-algo-right").value = this.rightAlgo;
    this._bindEvents();
  }

  _bindEvents() {
    this._el("search-src-current").addEventListener("change", () => {
      this.source = "current";
      this._el("search-current-panel").classList.remove("hidden");
      this._el("search-random-panel").classList.add("hidden");
      this.syncFromBaseAndRun();
    });

    this._el("search-src-random").addEventListener("change", () => {
      this.source = "random";
      this.clickTarget = null;
      this._updatePickButtons();
      this._el("search-current-panel").classList.add("hidden");
      this._el("search-random-panel").classList.remove("hidden");
      if (this.randomCase) {
        this._runCase(this.randomCase, this.randomLabel);
      } else {
        this.generateRandomCase(false);
      }
    });

    this._el("search-start-select").addEventListener("change", () => this._onPointSelectChange());
    this._el("search-goal-select").addEventListener("change", () => this._onPointSelectChange());
    this._el("search-run-current").addEventListener("click", () => this.syncFromBaseAndRun());

    this._el("search-pick-start").addEventListener("click", () => {
      this.clickTarget = this.clickTarget === "start" ? null : "start";
      this._updatePickButtons();
    });
    this._el("search-pick-goal").addEventListener("click", () => {
      this.clickTarget = this.clickTarget === "goal" ? null : "goal";
      this._updatePickButtons();
    });

    this._el("search-rand-walled").addEventListener("change", (ev) => {
      const walled = ev.target.checked;
      this._el("search-rand-density").disabled = walled;
      this._el("search-rand-weighted").disabled = walled;
    });
    this._el("search-rand-gen").addEventListener("click", () => this.generateRandomCase(false));
    this._el("search-rand-next").addEventListener("click", () => this.generateRandomCase(true));

    this._el("search-compare-toggle").addEventListener("change", (ev) => {
      this.compareMode = ev.target.checked;
      this._el("search-pane-right").classList.toggle("hidden", !this.compareMode);
      this._el("search-algo-right-wrap").classList.toggle("hidden", !this.compareMode);
      this._recomputeMaxSteps();
      this._renderFrames();
    });

    this._el("search-algo-left").addEventListener("change", (ev) => {
      this.leftAlgo = ev.target.value;
      this._recomputeMaxSteps();
      this._renderFrames();
    });
    this._el("search-algo-right").addEventListener("change", (ev) => {
      this.rightAlgo = ev.target.value;
      this._recomputeMaxSteps();
      this._renderFrames();
    });

    this._el("search-btn-play").addEventListener("click", () => this.togglePlay());
    this._el("search-btn-prev").addEventListener("click", () => {
      this.pause();
      this.setStep(this.stepIndex - 1);
    });
    this._el("search-btn-next").addEventListener("click", () => {
      this.pause();
      this.setStep(this.stepIndex + 1);
    });
    this._el("search-btn-reset").addEventListener("click", () => {
      this.pause();
      this.setStep(0);
    });
    this._el("search-btn-end").addEventListener("click", () => {
      this.pause();
      this.setStep(this.maxSteps);
    });
    this._el("search-speed").addEventListener("change", (ev) => {
      this.speed = Number(ev.target.value) || 12;
    });
    this._el("search-scrubber").addEventListener("input", (ev) => {
      this.pause();
      this.setStep(parseInt(ev.target.value, 10) || 0);
    });

    // Click lên canvas để chọn điểm S hoặc G khi đang ở nguồn kho hiện tại
    const bindCanvasClick = (side) => {
      const canvas = this._el(`search-canvas-${side}`);
      canvas.addEventListener("click", (ev) => {
        if (this.source !== "current" || !this.clickTarget || !this._canvasMeta[side]) return;
        const meta = this._canvasMeta[side];
        const rect = canvas.getBoundingClientRect();
        const scaleX = parseFloat(canvas.style.width) / rect.width;
        const scaleY = parseFloat(canvas.style.height) / rect.height;
        const x = (ev.clientX - rect.left) * scaleX;
        const y = (ev.clientY - rect.top) * scaleY;
        const c = Math.floor((x - meta.pad) / meta.cellPx);
        const r = Math.floor((y - meta.pad) / meta.cellPx);
        if (r < 0 || r >= meta.height || c < 0 || c >= meta.width) return;

        if (this.clickTarget === "start") {
          this.currentStartCell = [r, c];
        } else {
          this.currentGoalCell = [r, c];
        }
        this.clickTarget = null;
        this._updatePickButtons();
        this._syncPointSelectors();
        this.syncFromBaseAndRun();
      });
    };
    bindCanvasClick("left");
    bindCanvasClick("right");
  }

  _updatePickButtons() {
    this._el("search-pick-start").classList.toggle("active-tool", this.clickTarget === "start");
    this._el("search-pick-goal").classList.toggle("active-tool", this.clickTarget === "goal");
    const hint = this._el("search-pick-hint");
    if (this.clickTarget === "start") {
      hint.textContent = "Hãy bấm vào một ô trên bản đồ để đặt điểm xuất phát S.";
    } else if (this.clickTarget === "goal") {
      hint.textContent = "Hãy bấm vào một ô trên bản đồ để đặt điểm đích G.";
    } else {
      hint.textContent = "";
    }
  }

  _syncPointSelectors() {
    const inst = this.getBaseInstance();
    if (!inst) return;
    const opts = [{ value: "depot", label: `Depot [${inst.depot[0]}, ${inst.depot[1]}]`, cell: inst.depot }];
    for (const t of inst.tasks || []) {
      opts.push({ value: `task:${t.id}`, label: `Task ${t.id} [${t.pickup[0]}, ${t.pickup[1]}]`, cell: t.pickup });
    }

    const fill = (sel, currentCell) => {
      sel.innerHTML = "";
      let matched = null;
      for (const o of opts) {
        const opt = document.createElement("option");
        opt.value = o.value;
        opt.textContent = o.label;
        sel.appendChild(opt);
        if (o.cell[0] === currentCell[0] && o.cell[1] === currentCell[1]) {
          matched = o.value;
        }
      }
      if (!matched) {
        const customOpt = document.createElement("option");
        customOpt.value = `cell:${currentCell[0]},${currentCell[1]}`;
        customOpt.textContent = `Ô [${currentCell[0]}, ${currentCell[1]}]`;
        sel.appendChild(customOpt);
        sel.value = customOpt.value;
      } else {
        sel.value = matched;
      }
    };

    fill(this._el("search-start-select"), this.currentStartCell);
    fill(this._el("search-goal-select"), this.currentGoalCell);
  }

  _resolveSelectCell(selVal, inst, fallback) {
    if (selVal === "depot") return [...inst.depot];
    if (selVal.startsWith("task:")) {
      const tid = selVal.slice(5);
      const t = (inst.tasks || []).find((x) => x.id === tid);
      if (t) return [...t.pickup];
    }
    if (selVal.startsWith("cell:")) {
      const [r, c] = selVal.slice(5).split(",").map(Number);
      if (!Number.isNaN(r) && !Number.isNaN(c)) return [r, c];
    }
    return [...fallback];
  }

  _onPointSelectChange() {
    const inst = this.getBaseInstance();
    if (!inst) return;
    this.currentStartCell = this._resolveSelectCell(
      this._el("search-start-select").value,
      inst,
      inst.depot
    );
    const defaultGoal = inst.tasks && inst.tasks[0] ? inst.tasks[0].pickup : inst.depot;
    this.currentGoalCell = this._resolveSelectCell(
      this._el("search-goal-select").value,
      inst,
      defaultGoal
    );
    this.syncFromBaseAndRun();
  }

  async syncFromBaseAndRun({ startCell = null, goalCell = null } = {}) {
    const inst = this.getBaseInstance();
    if (!inst) return null;

    const h = inst.grid.length;
    const w = h > 0 ? inst.grid[0].length : 0;
    const inBounds = (cell) => cell && cell[0] >= 0 && cell[0] < h && cell[1] >= 0 && cell[1] < w;

    if (startCell) this.currentStartCell = [...startCell];
    else if (!inBounds(this.currentStartCell)) this.currentStartCell = [...inst.depot];

    const fallbackGoal = inst.tasks && inst.tasks[0] ? inst.tasks[0].pickup : inst.depot;
    if (goalCell) this.currentGoalCell = [...goalCell];
    else if (!inBounds(this.currentGoalCell)) this.currentGoalCell = [...fallbackGoal];

    this._syncPointSelectors();

    const searchCase = {
      grid: [...inst.grid],
      terrain: { ...inst.terrain },
      cost: { ...inst.cost },
      start: [...this.currentStartCell],
      goal: [...this.currentGoalCell],
    };
    const label = `Kho hiện tại (${inst.name || "Base"}): [${searchCase.start[0]}, ${searchCase.start[1]}] → [${searchCase.goal[0]}, ${searchCase.goal[1]}]`;
    return this._runCase(searchCase, label);
  }

  async generateRandomCase(incrementSeed, overrideParams = null) {
    const sizeSel = this._el("search-rand-size");
    const densSel = this._el("search-rand-density");
    const weightChk = this._el("search-rand-weighted");
    const wallChk = this._el("search-rand-walled");
    const seedInp = this._el("search-rand-seed");

    if (overrideParams) {
      if (typeof overrideParams.size !== "undefined") sizeSel.value = String(overrideParams.size);
      if (typeof overrideParams.density !== "undefined") densSel.value = String(overrideParams.density);
      if (typeof overrideParams.weighted !== "undefined") weightChk.checked = Boolean(overrideParams.weighted);
      if (typeof overrideParams.walled !== "undefined") wallChk.checked = Boolean(overrideParams.walled);
      if (typeof overrideParams.seed !== "undefined") seedInp.value = String(overrideParams.seed);
      densSel.disabled = wallChk.checked;
      weightChk.disabled = wallChk.checked;
    }

    let seed = parseInt(seedInp.value, 10) || 0;
    if (incrementSeed) {
      seed += 1;
      seedInp.value = String(seed);
    }
    const size = parseInt(sizeSel.value, 10) || 20;
    const density = parseFloat(densSel.value) || 0.2;
    const weighted = Boolean(weightChk.checked);
    const walled = Boolean(wallChk.checked);

    this._clearError();
    try {
      const res = await this.client.call("random_search_case", size, density, weighted, seed, walled);
      this.randomCase = res.case;
      this.randomLabel = res.label || `Kho ngẫu nhiên ${size}×${size} (seed=${seed})`;
      return this._runCase(this.randomCase, this.randomLabel);
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return null;
      this._showError(err.message || String(err));
      return null;
    }
  }

  /**
   * Mở sẵn một ca minh họa (dùng bởi nút "Xem trên trang" ở tab Hỏi đáp bảo vệ).
   */
  async showPreset(preset = {}) {
    if (preset.leftAlgo && ALGO_ORDER.includes(preset.leftAlgo)) {
      this.leftAlgo = preset.leftAlgo;
      this._el("search-algo-left").value = this.leftAlgo;
    }
    if (preset.rightAlgo && ALGO_ORDER.includes(preset.rightAlgo)) {
      this.rightAlgo = preset.rightAlgo;
      this._el("search-algo-right").value = this.rightAlgo;
    }
    if (preset.random) {
      this.source = "random";
      this._el("search-src-random").checked = true;
      this._el("search-current-panel").classList.add("hidden");
      this._el("search-random-panel").classList.remove("hidden");
      await this.generateRandomCase(false, preset.random);
    } else {
      this.source = "current";
      this._el("search-src-current").checked = true;
      this._el("search-current-panel").classList.remove("hidden");
      this._el("search-random-panel").classList.add("hidden");
      await this.syncFromBaseAndRun({
        startCell: preset.start || null,
        goalCell: preset.goal || null,
      });
    }
    if (preset.jumpToEnd) {
      this.setStep(this.maxSteps);
    }
  }

  async _runCase(searchCase, label) {
    this.pause();
    this._clearError();
    try {
      const res = await this.client.call("compare_search", JSON.stringify(searchCase), true);
      this.activeCase = searchCase;
      this.caseLabel = label;
      this.results = res.results;
      this._el("search-case-label").textContent = label;
      this._recomputeMaxSteps();
      this.setStep(this.maxSteps);
      this._renderComparisonTable();
      return res;
    } catch (err) {
      if (err instanceof CancelledError || err.cancelled) return null;
      this._showError(err.message || String(err));
      return null;
    }
  }

  _recomputeMaxSteps() {
    if (!this.results) {
      this.maxSteps = 0;
      this._el("search-scrubber").max = "0";
      return;
    }
    const lenL = (this.results[this.leftAlgo]?.trace || []).length;
    const lenR = this.compareMode ? (this.results[this.rightAlgo]?.trace || []).length : 0;
    this.maxSteps = Math.max(lenL, lenR);
    this._el("search-scrubber").max = String(this.maxSteps);
    if (this.stepIndex > this.maxSteps) {
      this.stepIndex = this.maxSteps;
    }
  }

  setStep(idx) {
    this.stepIndex = Math.max(0, Math.min(this.maxSteps, Math.floor(idx)));
    this._el("search-scrubber").value = String(this.stepIndex);
    this._el("search-step-readout").textContent = `Bước ${this.stepIndex} / ${this.maxSteps}`;
    this._renderFrames();
  }

  togglePlay() {
    if (this.playing) {
      this.pause();
      return;
    }
    if (!this.results || this.maxSteps <= 0) return;
    if (this.stepIndex >= this.maxSteps) {
      this.setStep(0);
    }
    this.playing = true;
    this._lastTs = null;
    this._accSteps = 0;
    this._el("search-btn-play").textContent = "⏸ Tạm dừng";
    this._rafId = requestAnimationFrame((ts) => this._tick(ts));
  }

  pause() {
    this.playing = false;
    if (this._rafId !== null) {
      cancelAnimationFrame(this._rafId);
      this._rafId = null;
    }
    this._lastTs = null;
    const btn = this._el("search-btn-play");
    if (btn) btn.textContent = "▶ Chạy";
  }

  _tick(ts) {
    if (!this.playing) return;
    if (this._lastTs === null) this._lastTs = ts;
    const dt = Math.min(0.1, (ts - this._lastTs) / 1000);
    this._lastTs = ts;
    this._accSteps += dt * this.speed;

    if (this._accSteps >= 1) {
      const advance = Math.floor(this._accSteps);
      this._accSteps -= advance;
      const nextStep = Math.min(this.maxSteps, this.stepIndex + advance);
      this.setStep(nextStep);
      if (nextStep >= this.maxSteps) {
        this.pause();
        return;
      }
    }
    this._rafId = requestAnimationFrame((nextTs) => this._tick(nextTs));
  }

  _renderFrames() {
    if (!this.activeCase || !this.results) return;
    this._renderOnePane("left", this.leftAlgo);
    if (this.compareMode) {
      this._renderOnePane("right", this.rightAlgo);
    }
  }

  _renderOnePane(side, algo) {
    const res = this.results[algo];
    if (!res) return;
    const canvas = this._el(`search-canvas-${side}`);
    const meta = drawReplayCanvas(canvas, this.activeCase, res, this.stepIndex);
    this._canvasMeta[side] = meta;

    const { frame } = meta;
    this._el(`search-${side}-title`).textContent = ALGO_LABELS[algo] || algo;
    this._el(`search-${side}-counters`).textContent =
      `Mở rộng: ${frame.expands}/${res.expanded} · Frontier: ${frame.frontierSize} · Sự kiện: ${frame.limit}/${(res.trace || []).length}`;

    const finalEl = this._el(`search-${side}-final`);
    finalEl.textContent = res.found
      ? `Kết quả cuối: Tìm thấy · ${res.moves} bước · Chi phí ${res.cost} phút · Mở rộng ${res.expanded} node · ${formatMs(res.time_ms)}`
      : `Kết quả cuối: Không tìm thấy đường · Mở rộng ${res.expanded} node · ${formatMs(res.time_ms)}`;
  }

  _renderComparisonTable() {
    const wrap = this._el("search-compare-table");
    if (!this.results) {
      wrap.innerHTML = "";
      return;
    }
    const ucsRes = this.results.ucs;
    const ucsCost = ucsRes && ucsRes.found ? ucsRes.cost : null;

    const rowsHtml = ALGO_ORDER.map((algo) => {
      const res = this.results[algo];
      if (!res) return "";
      let optStr = "—";
      if (res.found && res.cost !== null && ucsCost !== null) {
        optStr = res.cost === ucsCost ? "✓" : `✗ (+${res.cost - ucsCost} phút)`;
      }
      return `<tr>
        <td><strong>${escapeHtml(ALGO_LABELS[algo] || algo)}</strong></td>
        <td>${res.found ? "Có" : "Không"}</td>
        <td class="mono">${res.found && res.moves !== null ? res.moves : "—"}</td>
        <td class="mono">${res.found && res.cost !== null ? res.cost : "—"}</td>
        <td>${escapeHtml(optStr)}</td>
        <td class="mono">${res.expanded}</td>
        <td class="mono">${escapeHtml(formatMs(res.time_ms))}</td>
      </tr>`;
    }).join("");

    wrap.innerHTML = `<table class="data-table"><thead><tr>
      <th>Thuật toán</th>
      <th>Tìm thấy</th>
      <th><span data-explain="moves">Số bước</span></th>
      <th><span data-explain="cost">Chi phí (phút)</span></th>
      <th><span data-explain="optimal">Tối ưu</span></th>
      <th><span data-explain="expanded">Node mở rộng</span></th>
      <th><span data-explain="time_ms">Thời gian (ms)</span></th>
    </tr></thead><tbody>${rowsHtml}</tbody></table>`;
  }

  _showError(msg) {
    const box = this._el("search-error-box");
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  _clearError() {
    const box = this._el("search-error-box");
    box.textContent = "";
    box.classList.add("hidden");
  }
}
