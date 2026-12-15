/**
 * View 5: "Hỏi đáp bảo vệ" — nạp ``web/content/qa.json`` trích từ §9.2 của 14 nhật ký cột mốc
 * (MS00..MS12, MS14), hỗ trợ tìm kiếm, lọc theo thành viên TV1..TV5, mở/thu gọn và "Xem trên trang"
 * (MS15 §4.5).
 */

const MEMBERS = ["ALL", "TV1", "TV2", "TV3", "TV4", "TV5"];

const MEMBER_ROLES = {
  TV1: "TV1 — Tìm đường & M2",
  TV2: "TV2 — Bộ giải CSP & Exp 2/2+",
  TV3: "TV3 — Mô hình pin, CSP pin & Exp 3+/4+",
  TV4: "TV4 — Dữ liệu, Planner, Bộ sinh & Tái lập",
  TV5: "TV5 — Giao diện, Kiểm tra lịch & Đóng gói",
};

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function normalizeVi(str) {
  return String(str || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replaceAll("đ", "d");
}

export class QaView {
  constructor({ container, onShowPreset }) {
    this.container = container;
    this.onShowPreset = onShowPreset;
    this.entries = [];
    this.selectedMember = "ALL";
    this.query = "";
    this._buildDom();
  }

  _el(id) {
    return this.container.querySelector(`#${id}`);
  }

  _buildDom() {
    this.container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Hỏi đáp bảo vệ (tổng hợp §9.2 các cột mốc MS00–MS14)</h2>
            <p class="card-subtitle">
              Mọi câu hỏi, câu trả lời và số liệu đều trích từ các tài liệu viết cột mốc đã được duyệt trong <code>docs/milestones/</code>.
            </p>
          </div>
          <div style="display:flex; gap:6px;">
            <button id="qa-expand-all" type="button" class="btn btn-sm">Mở tất cả</button>
            <button id="qa-collapse-all" type="button" class="btn btn-sm">Thu gọn tất cả</button>
          </div>
        </div>

        <div class="qa-controls">
          <input id="qa-search" type="search" class="qa-search-input"
                 placeholder="Tìm theo từ khóa (ví dụ: heuristic, refill, C4, MRV, 16 phút, energy map...)">
          <div id="qa-member-filters" class="qa-member-filters"></div>
        </div>
        <div id="qa-count-line" class="muted" style="margin-top:8px;"></div>
      </div>

      <div id="qa-list" class="qa-list"></div>
    `;

    this._el("qa-search").addEventListener("input", (ev) => {
      this.query = ev.target.value || "";
      this._renderList();
    });

    this._el("qa-expand-all").addEventListener("click", () => {
      this._el("qa-list")
        .querySelectorAll("details.qa-card")
        .forEach((d) => {
          d.open = true;
        });
    });

    this._el("qa-collapse-all").addEventListener("click", () => {
      this._el("qa-list")
        .querySelectorAll("details.qa-card")
        .forEach((d) => {
          d.open = false;
        });
    });
  }

  async load(url = "content/qa.json") {
    const resp = await fetch(url, { cache: "no-store" });
    if (!resp.ok) {
      throw new Error(`Không tải được danh sách hỏi đáp (${url}, HTTP ${resp.status}).`);
    }
    this.entries = await resp.json();
    this._renderMemberFilters();
    this._renderList();
    return this.entries;
  }

  _renderMemberFilters() {
    const wrap = this._el("qa-member-filters");
    wrap.innerHTML = "";
    const counts = { ALL: this.entries.length };
    for (const m of MEMBERS.slice(1)) {
      counts[m] = this.entries.filter((e) => e.member === m).length;
    }

    for (const member of MEMBERS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `btn btn-sm ${this.selectedMember === member ? "active-tool" : ""}`;
      btn.dataset.member = member;
      btn.textContent = member === "ALL" ? `Tất cả (${counts.ALL})` : `${member} (${counts[member]})`;
      if (MEMBER_ROLES[member]) {
        btn.title = MEMBER_ROLES[member];
      }
      btn.addEventListener("click", () => {
        this.selectedMember = member;
        this._renderMemberFilters();
        this._renderList();
      });
      wrap.appendChild(btn);
    }
  }

  _filteredEntries() {
    const qNorm = normalizeVi(this.query.trim());
    return this.entries.filter((item) => {
      if (this.selectedMember !== "ALL" && item.member !== this.selectedMember) {
        return false;
      }
      if (!qNorm) return true;
      const hay = normalizeVi(`${item.id} ${item.member} ${item.topic} ${item.question} ${item.answer}`);
      return hay.includes(qNorm);
    });
  }

  _renderList() {
    const filtered = this._filteredEntries();
    const roleHint =
      this.selectedMember !== "ALL" && MEMBER_ROLES[this.selectedMember]
        ? ` · ${MEMBER_ROLES[this.selectedMember]}`
        : "";
    this._el("qa-count-line").textContent =
      `Hiển thị ${filtered.length} / ${this.entries.length} câu hỏi${roleHint}.`;

    const listEl = this._el("qa-list");
    listEl.innerHTML = "";

    if (filtered.length === 0) {
      listEl.innerHTML = '<div class="card"><p class="muted">Không tìm thấy câu hỏi nào khớp bộ lọc.</p></div>';
      return;
    }

    for (const item of filtered) {
      const details = document.createElement("details");
      details.className = "qa-card";
      details.id = `qa-item-${item.id}`;

      const summary = document.createElement("summary");
      summary.className = "qa-summary";
      summary.innerHTML = `
        <span class="qa-member-badge qa-member-${escapeHtml(item.member.toLowerCase())}">${escapeHtml(item.member)}</span>
        <span class="qa-topic-tag">${escapeHtml(item.topic)}</span>
        <span class="qa-question-text">${escapeHtml(item.question)}</span>
      `;
      details.appendChild(summary);

      const body = document.createElement("div");
      body.className = "qa-body";
      body.innerHTML = `
        <p class="qa-answer">${escapeHtml(item.answer)}</p>
        <div class="qa-meta-row">
          <span class="muted mono">Nguồn: ${escapeHtml(item.source)}</span>
        </div>
      `;

      if (item.show) {
        const showBtn = document.createElement("button");
        showBtn.type = "button";
        showBtn.className = "btn btn-primary btn-xs";
        showBtn.textContent = "▶ Xem trên trang";
        showBtn.addEventListener("click", () => {
          if (this.onShowPreset) {
            this.onShowPreset(item.show);
          }
        });
        body.querySelector(".qa-meta-row").appendChild(showBtn);
      }

      details.appendChild(body);
      listEl.appendChild(details);
    }
  }
}
