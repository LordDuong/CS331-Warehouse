/**
 * View 4: "Experiments" (Part F) — mỗi thí nghiệm một tab con (Exp 1–4), hiển thị 4 bảng tổng hợp CSV có sắp xếp cột và 14 biểu đồ PNG
 * đã sao chép vào ``web/bundle/results/`` bởi ``web/build.py`` (MS15 §4.6, MS17). Trang không chạy
 * lại thí nghiệm trên trình duyệt.
 */

const EXPERIMENTS = [
  {
    id: "exp1_search",
    title: "Exp 1 — Path search, Standard (5 algorithms)",
    highlight:
      "UCS and A* agree on every run (0 mismatches over 3,150 runs) and 100% of unreachable cases are detected. On weighted 50×50 grids A* expands 333.64 nodes on average versus 1,234.74 for UCS (3.70× fewer).",
    csv: "bundle/results/exp1_search_summary.csv",
    charts: [
      { file: "bundle/results/exp1_search_expanded.png", caption: "Expanded nodes by grid size" },
      { file: "bundle/results/exp1_search_cost_ratio.png", caption: "Cost ratio to the optimum (UCS)" },
      { file: "bundle/results/exp1_search_time.png", caption: "Algorithm running time (ms)" },
    ],
  },
  {
    id: "exp2_csp",
    title: "Exp 2 — CSP scheduling, Standard (3 methods)",
    highlight:
      "The 3 methods never contradict each other (2 timeouts over 1,440 runs). The maximum number of recursive calls drops from 1,719,325 (bt) to 991,564 (bt_mrv_fc).",
    csv: "bundle/results/exp2_csp_summary.csv",
    charts: [
      { file: "bundle/results/exp2_csp_calls.png", caption: "Recursive CSP calls" },
      { file: "bundle/results/exp2_csp_time.png", caption: "CSP solving time (ms)" },
      { file: "bundle/results/exp2_csp_status.png", caption: "Share of feasible / infeasible / timeout" },
    ],
  },
  {
    id: "exp2p_energy_csp",
    title: "Exp 3 — CSP scheduling, Extended (3 methods)",
    highlight:
      "0 contradictions between the 3 methods over 1,080 runs (6 timeouts). Mean calls drop sharply from 10,223.4 (bt) to 105.7 (bt_mrv_fc); the median drops from 27.0 to 14.0.",
    csv: "bundle/results/exp2p_energy_csp_summary.csv",
    charts: [
      { file: "bundle/results/exp2p_energy_csp_calls.png", caption: "Recursive calls of the battery-aware CSP" },
      { file: "bundle/results/exp2p_energy_csp_time.png", caption: "Solving time of the battery-aware CSP (ms)" },
      { file: "bundle/results/exp2p_energy_csp_status.png", caption: "Status shares by parameter family" },
      { file: "bundle/results/exp2p_energy_csp_diagnosis.png", caption: "Causes found by the 5-step diagnosis" },
    ],
  },
  {
    id: "exp3p_battery",
    title: "Exp 4 — Battery threshold, fleet size & station sharing",
    highlight:
      "Three battery questions on the same code: (A) on 30 Standard-feasible instances the hardest region lies around α = 1.75 (easy – hard – easy), and all 5 demo checkpoints (27/28, x = 1/2/3) match the hand-computed values; (B) 6 tasks in 4 slots need at least 2 robots, and the median minimum battery drops from 3.25× (2 robots, no station) to ≤ 2.75× (2 robots, 1–2 stations) and ≤ 2.00× (3 robots, 2 stations); (C) one station for 2 robots is enough under light load (85% at N = 2, α = 1.5) but drops sharply at full load. At α = 1.5 a second station beats fast charging with ρ = 2 (43% vs 36% on average).",
    csv: "bundle/results/exp3p_battery_summary.csv",
    charts: [
      { file: "bundle/results/exp3p_battery_threshold.png", caption: "Part A — Feasible share by battery factor α, and demo checkpoints" },
      { file: "bundle/results/exp3p_battery_hardness.png", caption: "Part A — CSP calls and time by α (hardest at α = 1.75)" },
      { file: "bundle/results/exp3p_battery_fleet.png", caption: "Part B — Minimum battery (× mean round trip) and feasible share by robots × stations" },
      { file: "bundle/results/exp3p_battery_sharing.png", caption: "Part C — Two robots sharing stations as the workload N grows (α = 1.5 and 2.5)" },
    ],
  },
];

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

/**
 * Phân tích CSV RFC-4180 cơ bản (hỗ trợ dấu ngoặc kép).
 */
function parseCsv(text) {
  const rows = [];
  let row = [];
  let cur = "";
  let inQuotes = false;

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          cur += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        cur += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(cur);
      cur = "";
    } else if (ch === "\r") {
      // bỏ qua CR
    } else if (ch === "\n") {
      row.push(cur);
      if (row.some((cell) => cell.length > 0)) {
        rows.push(row);
      }
      row = [];
      cur = "";
    } else {
      cur += ch;
    }
  }
  if (cur.length > 0 || row.length > 0) {
    row.push(cur);
    if (row.some((cell) => cell.length > 0)) {
      rows.push(row);
    }
  }
  return rows;
}

function buildSortableTable(container, headers, dataRows) {
  let sortCol = null;
  let sortAsc = true;

  const render = () => {
    const sorted = [...dataRows];
    if (sortCol !== null) {
      sorted.sort((a, b) => {
        const va = a[sortCol] ?? "";
        const vb = b[sortCol] ?? "";
        const na = Number(va);
        const nb = Number(vb);
        const bothNum = va !== "" && vb !== "" && Number.isFinite(na) && Number.isFinite(nb);
        const cmp = bothNum ? na - nb : String(va).localeCompare(String(vb), "en");
        return sortAsc ? cmp : -cmp;
      });
    }

    const table = document.createElement("table");
    table.className = "data-table exp-table";
    const thead = document.createElement("thead");
    const hr = document.createElement("tr");
    headers.forEach((colName, idx) => {
      const th = document.createElement("th");
      th.className = "sortable-th";
      const arrow = sortCol === idx ? (sortAsc ? " ▲" : " ▼") : " ⇅";
      th.textContent = `${colName}${arrow}`;
      th.title = "Click to sort by this column";
      th.addEventListener("click", () => {
        if (sortCol === idx) {
          sortAsc = !sortAsc;
        } else {
          sortCol = idx;
          sortAsc = true;
        }
        render();
      });
      hr.appendChild(th);
    });
    thead.appendChild(hr);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    for (const r of sorted) {
      const tr = document.createElement("tr");
      headers.forEach((_, idx) => {
        const td = document.createElement("td");
        const val = r[idx] ?? "";
        if (val !== "" && Number.isFinite(Number(val))) {
          td.className = "mono";
        }
        td.textContent = val;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);

    container.innerHTML = "";
    container.appendChild(table);
  };

  render();
}

export class ExperimentsView {
  constructor({ container }) {
    this.container = container;
    this._loaded = false;
    this.activeExp = EXPERIMENTS[0].id;
    this._buildDom();
  }

  _buildDom() {
    const navButtons = EXPERIMENTS.map(
      (exp) =>
        `<button id="exp-tab-${exp.id}" type="button" class="exp-tab-btn" role="tab" data-exp="${exp.id}" aria-controls="exp-card-${exp.id}">${escapeHtml(exp.title.split("—")[0].trim())}</button>`
    ).join("");

    this.container.innerHTML = `
      <div class="exp-tab-nav" role="tablist" aria-label="Experiments">${navButtons}</div>

      <div id="experiments-cards" class="exp-cards-stack"></div>

      <div id="exp-lightbox" class="exp-lightbox hidden" role="dialog" aria-modal="true">
        <div class="exp-lightbox-inner">
          <button id="exp-lightbox-close" type="button" class="btn btn-sm">✕ Close</button>
          <img id="exp-lightbox-img" alt="Enlarged experiment chart">
          <div id="exp-lightbox-cap" class="muted"></div>
        </div>
      </div>
    `;

    this._tabButtons = [...this.container.querySelectorAll(".exp-tab-btn")];
    this._tabButtons.forEach((btn, idx) => {
      btn.addEventListener("click", () => this.showExperiment(btn.dataset.exp));
      btn.addEventListener("keydown", (ev) => {
        const delta = { ArrowRight: 1, ArrowLeft: -1 }[ev.key];
        if (!delta) return;
        ev.preventDefault();
        const count = this._tabButtons.length;
        const next = this._tabButtons[(idx + delta + count) % count];
        this.showExperiment(next.dataset.exp);
        next.focus();
      });
    });

    const topBar = document.querySelector(".top-bar");
    if (topBar) {
      new ResizeObserver(() => {
        this.container.style.setProperty("--top-bar-h", `${topBar.offsetHeight}px`);
      }).observe(topBar);
    }

    const lightbox = this.container.querySelector("#exp-lightbox");
    lightbox.addEventListener("click", (ev) => {
      if (ev.target === lightbox) lightbox.classList.add("hidden");
    });
    this.container.querySelector("#exp-lightbox-close").addEventListener("click", () => {
      lightbox.classList.add("hidden");
    });
  }

  async ensureLoaded() {
    if (this._loaded) return;
    this._loaded = true;

    const stack = this.container.querySelector("#experiments-cards");
    stack.innerHTML = "";

    for (const exp of EXPERIMENTS) {
      const card = document.createElement("article");
      card.className = "card exp-card";
      card.id = `exp-card-${exp.id}`;
      card.setAttribute("role", "tabpanel");
      card.setAttribute("aria-labelledby", `exp-tab-${exp.id}`);
      card.innerHTML = `
        <h3 class="card-title">${escapeHtml(exp.title)}</h3>
        <p class="exp-highlight">${escapeHtml(exp.highlight)}</p>
        <div class="exp-charts-grid"></div>
        <details class="exp-csv-details" open>
          <summary><strong>Summary table (CSV)</strong> (<span class="mono">${escapeHtml(exp.csv.split("/").pop())}</span> — click a column header to sort)</summary>
          <div class="data-table-wrap exp-csv-wrap" style="margin-top:8px;">
            <p class="muted">Loading the CSV table...</p>
          </div>
        </details>
      `;

      const chartsGrid = card.querySelector(".exp-charts-grid");
      for (const ch of exp.charts) {
        const fig = document.createElement("figure");
        fig.className = "exp-figure";
        const img = document.createElement("img");
        img.src = ch.file;
        img.alt = ch.caption;
        img.loading = "lazy";
        img.addEventListener("click", () => this._openLightbox(ch.file, `${exp.title} — ${ch.caption}`));
        const cap = document.createElement("figcaption");
        cap.textContent = ch.caption;
        fig.appendChild(img);
        fig.appendChild(cap);
        chartsGrid.appendChild(fig);
      }

      stack.appendChild(card);

      // Nạp CSV song song không chặn giao diện
      const csvWrap = card.querySelector(".exp-csv-wrap");
      fetch(exp.csv, { cache: "no-store" })
        .then((resp) => {
          if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
          return resp.text();
        })
        .then((text) => {
          const rows = parseCsv(text);
          if (rows.length < 2) {
            csvWrap.innerHTML = '<p class="muted">The CSV table is empty.</p>';
            return;
          }
          buildSortableTable(csvWrap, rows[0], rows.slice(1));
        })
        .catch(() => {
          csvWrap.innerHTML =
            '<p class="muted">No data in <code>web/bundle/results/</code> yet. Run <code>uv run python web/build.py</code> again.</p>';
        });
    }
    this.showExperiment(this.activeExp);
  }

  /** Chỉ hiện thí nghiệm được chọn; tab đang mở được giữ khi chuyển qua lại các màn hình khác. */
  showExperiment(expId) {
    this.activeExp = expId;
    for (const btn of this._tabButtons) {
      const active = btn.dataset.exp === expId;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", String(active));
      btn.tabIndex = active ? 0 : -1;
    }
    for (const card of this.container.querySelectorAll(".exp-card")) {
      card.classList.toggle("hidden", card.id !== `exp-card-${expId}`);
    }
    if (window.scrollY > 0) window.scrollTo(0, 0);
  }

  _openLightbox(src, caption) {
    const lb = this.container.querySelector("#exp-lightbox");
    this.container.querySelector("#exp-lightbox-img").src = src;
    this.container.querySelector("#exp-lightbox-cap").textContent = caption;
    lb.classList.remove("hidden");
  }
}
