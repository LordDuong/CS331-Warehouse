/**
 * View 4: "Thí nghiệm" (Part F) — hiển thị 7 bảng tổng hợp CSV có sắp xếp cột và 21 biểu đồ PNG
 * đã sao chép vào ``web/bundle/results/`` bởi ``web/build.py`` (MS15 §4.6, MS17). Trang không chạy
 * lại thí nghiệm trên trình duyệt.
 */

const EXPERIMENTS = [
  {
    id: "exp1_search",
    title: "Exp 1 — Tìm đường Base (5 thuật toán)",
    highlight:
      "Kiểm tra UCS = A* có 0 sai lệch trên 3.150 lượt và nhận diện 100% ca không tới được; ở lưới 50×50 có trọng số, A* mở rộng TB 333,64 node so với UCS 1.234,74 (giảm 3,70×).",
    csv: "bundle/results/exp1_search_summary.csv",
    charts: [
      { file: "bundle/results/exp1_search_expanded.png", caption: "Số node mở rộng theo kích thước lưới" },
      { file: "bundle/results/exp1_search_cost_ratio.png", caption: "Tỷ số chi phí so với tối ưu (UCS)" },
      { file: "bundle/results/exp1_search_time.png", caption: "Thời gian chạy thuật toán (ms)" },
    ],
  },
  {
    id: "exp2_csp",
    title: "Exp 2 — Xếp lịch CSP Base (3 phương pháp)",
    highlight:
      "Mâu thuẫn kết luận giữa 3 phương pháp bằng 0 (2 lượt timeout trên 1.440 lượt); số lời gọi đệ quy cực đại giảm từ 1.719.325 (bt) xuống 991.564 (bt_mrv_fc).",
    csv: "bundle/results/exp2_csp_summary.csv",
    charts: [
      { file: "bundle/results/exp2_csp_calls.png", caption: "Số lời gọi đệ quy CSP" },
      { file: "bundle/results/exp2_csp_time.png", caption: "Thời gian giải CSP (ms)" },
      { file: "bundle/results/exp2_csp_status.png", caption: "Phân bố trạng thái khả thi / vô nghiệm / timeout" },
    ],
  },
  {
    id: "exp1p_energy_search",
    title: "Exp 1+ — Tìm đường trên trạng thái (ô, pin)",
    highlight:
      "UCS = A* trên (ô, pin) có 0 sai lệch trên 21.600 lượt; bật cả hai cắt tỉa giảm node mở rộng TB của A* từ 1.870,94 xuống 407,79 (giảm 4,59×, tỷ số trạng thái chỉ 1,78× M1).",
    csv: "bundle/results/exp1p_energy_search_summary.csv",
    charts: [
      { file: "bundle/results/exp1p_energy_search_expanded.png", caption: "Node mở rộng theo chế độ cắt tỉa" },
      { file: "bundle/results/exp1p_energy_search_state_ratio.png", caption: "Tỷ số trạng thái (ô, pin) so với lưới thường" },
      { file: "bundle/results/exp1p_energy_search_outcomes.png", caption: "Phân bố 4 kết cục theo mức pin" },
    ],
  },
  {
    id: "exp2p_energy_csp",
    title: "Exp 2+ — Xếp lịch CSP Base + pin",
    highlight:
      "0 mâu thuẫn giữa 3 phương pháp trên 1.080 lượt (6 timeout); lời gọi TB giảm mạnh từ 10.223,4 (bt) xuống 105,7 (bt_mrv_fc), trung vị từ 27,0 xuống 14,0.",
    csv: "bundle/results/exp2p_energy_csp_summary.csv",
    charts: [
      { file: "bundle/results/exp2p_energy_csp_calls.png", caption: "Số lời gọi đệ quy CSP có pin" },
      { file: "bundle/results/exp2p_energy_csp_time.png", caption: "Thời gian giải CSP có pin (ms)" },
      { file: "bundle/results/exp2p_energy_csp_status.png", caption: "Tỷ lệ trạng thái theo họ tham số" },
      { file: "bundle/results/exp2p_energy_csp_diagnosis.png", caption: "Phân bố nguyên nhân chẩn đoán 5 bước" },
    ],
  },
  {
    id: "exp3p_threshold",
    title: "Exp 3+ — Ngưỡng dung lượng pin B_max",
    highlight:
      "Trên 30 instance Base-feasible, vùng chuyển pha khó nhất nằm quanh α = 1,75 (dễ – khó – dễ) và cả 5 mốc kiểm chứng demo (27/28, x = 1/2/3) đều khớp số tính tay.",
    csv: "bundle/results/exp3p_threshold_summary.csv",
    charts: [
      { file: "bundle/results/exp3p_threshold_feasible.png", caption: "Tỷ lệ khả thi theo hệ số pin α" },
      { file: "bundle/results/exp3p_threshold_calls.png", caption: "Số lời gọi CSP (đỉnh khó tại α = 1,75)" },
    ],
  },
  {
    id: "exp4p_ablation",
    title: "Exp 4+ — Bật/tắt ràng buộc (ablation)",
    highlight:
      "Pin mang qua slot là ràng buộc khó nhất: bật refill đưa tỷ lệ khả thi từ 33,3% lên 100,0% (+66,7 điểm %, trung vị quay lui về 0), trong khi tắt partial_check làm tăng mạnh quay lui (trung vị 99,5 vs 31,5).",
    csv: "bundle/results/exp4p_ablation_summary.csv",
    charts: [
      { file: "bundle/results/exp4p_ablation_solved.png", caption: "Tỷ lệ khả thi theo từng biến thể" },
      { file: "bundle/results/exp4p_ablation_cost.png", caption: "Chi phí giải (quay lui & thời gian) theo biến thể" },
    ],
  },
  {
    id: "exp5p_fleet",
    title: "Exp 5+ — Quy mô đội robot, trạm sạc, vị trí trạm & thuật toán chặng",
    highlight:
      "Chủ kho nhìn nhanh 4 câu hỏi: (A) 6 task/4 slot cần ≥ 2 robot, pin TB giảm từ 3,25× (2R/0K) xuống 2,75× (2R/1–2K) và 2,00× (3R/2K); (B) 1 trạm cho 2 robot đủ khi tải nhẹ (85% ở N=2, α=1,5) nhưng sụt mạnh khi đầy tải — ở α=1,5 thêm trạm thứ 2 tốt hơn sạc nhanh ρ=2 (43% vs 36% TB); (C) chỉ các ô gần hành lang depot–pickup (độ vòng ≤ 4,5 phút) mới khả thi 31,1%, xa hơn gần như 0%; (D) dùng BFS/Greedy/DFS làm mất 21–71 điểm % khả thi so với UCS/A*.",
    csv: "bundle/results/exp5p_fleet_summary.csv",
    charts: [
      { file: "bundle/results/exp5p_fleet_fleet.png", caption: "Phần A — Pin tối thiểu (× chuyến đi-về TB) và tỷ lệ khả thi theo số robot × số trạm" },
      { file: "bundle/results/exp5p_fleet_sharing.png", caption: "Phần B — Dùng chung trạm sạc cho 2 robot khi khối lượng N tăng (α = 1,5 và 2,5)" },
      { file: "bundle/results/exp5p_fleet_placement.png", caption: "Phần C — Bản đồ vị trí đặt 1 trạm sạc và tỷ lệ khả thi theo độ vòng TB" },
      { file: "bundle/results/exp5p_fleet_algorithms.png", caption: "Phần D — Ảnh hưởng của 5 thuật toán tìm chặng tới tỷ lệ khả thi theo α" },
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
        const cmp = bothNum ? na - nb : String(va).localeCompare(String(vb), "vi");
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
      th.title = "Bấm để sắp xếp cột này";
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
    this._buildDom();
  }

  _buildDom() {
    const navButtons = EXPERIMENTS.map(
      (exp) => `<a href="#exp-card-${exp.id}" class="btn btn-sm">${escapeHtml(exp.title.split("—")[0].trim())}</a>`
    ).join("");

    this.container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Thí nghiệm (Exp 1, 2, 1+, 2+, 3+, 4+, 5+)</h2>
            <p class="card-subtitle">
              Kết quả bản đầy đủ (<code>seed = 0</code>) sao chép từ <code>results/</code>.
              Bấm tiêu đề cột bất kỳ để sắp xếp; bấm vào hình để phóng to. Trang không chạy lại thí nghiệm.
            </p>
          </div>
          <div class="exp-jump-nav">${navButtons}</div>
        </div>
      </div>

      <div id="experiments-cards" class="exp-cards-stack"></div>

      <div id="exp-lightbox" class="exp-lightbox hidden" role="dialog" aria-modal="true">
        <div class="exp-lightbox-inner">
          <button id="exp-lightbox-close" type="button" class="btn btn-sm">✕ Đóng</button>
          <img id="exp-lightbox-img" alt="Biểu đồ thí nghiệm phóng to">
          <div id="exp-lightbox-cap" class="muted"></div>
        </div>
      </div>
    `;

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
      card.innerHTML = `
        <h3 class="card-title">${escapeHtml(exp.title)}</h3>
        <p class="exp-highlight">${escapeHtml(exp.highlight)}</p>
        <div class="exp-charts-grid"></div>
        <details class="exp-csv-details" open>
          <summary><strong>Bảng tổng hợp CSV</strong> (<span class="mono">${escapeHtml(exp.csv.split("/").pop())}</span> — bấm tiêu đề cột để sắp xếp)</summary>
          <div class="data-table-wrap exp-csv-wrap" style="margin-top:8px;">
            <p class="muted">Đang tải bảng CSV...</p>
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
            csvWrap.innerHTML = '<p class="muted">Bảng CSV trống.</p>';
            return;
          }
          buildSortableTable(csvWrap, rows[0], rows.slice(1));
        })
        .catch(() => {
          csvWrap.innerHTML =
            '<p class="muted">Chưa có dữ liệu trong <code>web/bundle/results/</code>. Hãy chạy lại <code>uv run python web/build.py</code>.</p>';
        });
    }
  }

  _openLightbox(src, caption) {
    const lb = this.container.querySelector("#exp-lightbox");
    this.container.querySelector("#exp-lightbox-img").src = src;
    this.container.querySelector("#exp-lightbox-cap").textContent = caption;
    lb.classList.remove("hidden");
  }

  scrollToExperiment(expId) {
    const target = this.container.querySelector(`#exp-card-${expId}`);
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }
}
