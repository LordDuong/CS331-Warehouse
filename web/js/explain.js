/**
 * Hệ thống giải thích thuật ngữ: tooltip ngắn khi rê chuột và ngăn kéo chi tiết khi bấm
 * vào bất kỳ phần tử nào mang thuộc tính ``data-explain="<key>"`` (MS15 §4.5).
 */

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

export class GlossaryController {
  constructor() {
    this.glossary = {};
    this._tooltip = null;
    this._drawer = null;
    this._backdrop = null;
    this._activeTarget = null;

    this._createDom();
    this._bindDelegatedEvents();
  }

  async load(url = "content/glossary.json") {
    const resp = await fetch(url, { cache: "no-store" });
    if (!resp.ok) {
      throw new Error(`Không tải được từ điển thuật ngữ (${url}, HTTP ${resp.status}).`);
    }
    this.glossary = await resp.json();
    return this.glossary;
  }

  _createDom() {
    const tip = document.createElement("div");
    tip.id = "glossary-tooltip";
    tip.className = "glossary-tooltip hidden";
    tip.setAttribute("role", "tooltip");
    document.body.appendChild(tip);
    this._tooltip = tip;

    const backdrop = document.createElement("div");
    backdrop.id = "glossary-backdrop";
    backdrop.className = "glossary-backdrop hidden";
    backdrop.addEventListener("click", () => this.closeDrawer());
    document.body.appendChild(backdrop);
    this._backdrop = backdrop;

    const drawer = document.createElement("aside");
    drawer.id = "glossary-drawer";
    drawer.className = "glossary-drawer hidden";
    drawer.setAttribute("aria-label", "Giải thích thuật ngữ");
    drawer.innerHTML = `
      <div class="glossary-drawer-head">
        <h3 id="glossary-drawer-title">Thuật ngữ</h3>
        <button id="glossary-drawer-close" type="button" class="btn btn-xs" aria-label="Đóng">✕ Đóng</button>
      </div>
      <div id="glossary-drawer-body" class="glossary-drawer-body"></div>
      <div class="glossary-drawer-foot muted">
        Mẹo: rê chuột lên bất kỳ nhãn gạch chấm nào để xem tóm tắt nhanh, bấm để mở giải thích đầy đủ.
      </div>
    `;
    drawer.querySelector("#glossary-drawer-close").addEventListener("click", () => this.closeDrawer());
    document.body.appendChild(drawer);
    this._drawer = drawer;
  }

  _bindDelegatedEvents() {
    document.addEventListener("mouseover", (ev) => {
      const target = ev.target && ev.target.closest ? ev.target.closest("[data-explain]") : null;
      if (!target) return;
      const key = target.getAttribute("data-explain");
      const entry = this.glossary[key];
      if (!entry) return;
      this._activeTarget = target;
      this._showTooltip(target, entry);
    });

    document.addEventListener("mouseout", (ev) => {
      if (!this._activeTarget) return;
      const related = ev.relatedTarget;
      if (related && this._activeTarget.contains(related)) return;
      this._activeTarget = null;
      this._hideTooltip();
    });

    document.addEventListener("click", (ev) => {
      const target = ev.target && ev.target.closest ? ev.target.closest("[data-explain]") : null;
      if (!target) return;
      // Không chặn checkbox/input nằm bên trong nhãn; chỉ chặn điều hướng mặc định của liên kết
      if (target.tagName === "A") ev.preventDefault();
      const key = target.getAttribute("data-explain");
      if (this.glossary[key]) {
        this._hideTooltip();
        this.openDrawer(key);
      }
    });

    window.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") {
        this.closeDrawer();
        this._hideTooltip();
      }
    });
  }

  _showTooltip(target, entry) {
    const tip = this._tooltip;
    tip.innerHTML = `<strong>${escapeHtml(entry.title)}</strong><div>${escapeHtml(entry.short)}</div><div class="tip-hint">Bấm để xem chi tiết</div>`;
    tip.classList.remove("hidden");

    const rect = target.getBoundingClientRect();
    const tipW = Math.min(320, tip.offsetWidth || 280);
    const tipH = tip.offsetHeight || 72;

    let left = rect.left + rect.width / 2 - tipW / 2;
    left = Math.max(12, Math.min(window.innerWidth - tipW - 12, left));
    let top = rect.top - tipH - 10;
    if (top < 12) {
      top = rect.bottom + 10;
    }

    tip.style.left = `${Math.round(left)}px`;
    tip.style.top = `${Math.round(top)}px`;
  }

  _hideTooltip() {
    if (this._tooltip) {
      this._tooltip.classList.add("hidden");
    }
  }

  openDrawer(key) {
    const entry = this.glossary[key];
    if (!entry) return;
    this._drawer.querySelector("#glossary-drawer-title").textContent = entry.title;
    const body = this._drawer.querySelector("#glossary-drawer-body");
    body.innerHTML = `
      <p class="glossary-short">${escapeHtml(entry.short)}</p>
      <div class="glossary-section">
        <h4>Giải thích dễ hiểu</h4>
        <p>${escapeHtml(entry.long)}</p>
      </div>
      ${
        entry.example
          ? `<div class="glossary-example">
               <h4>Ví dụ trên kho mẫu</h4>
               <p>${escapeHtml(entry.example)}</p>
             </div>`
          : ""
      }
      <div class="glossary-key-tag muted mono">Khóa: ${escapeHtml(key)}</div>
    `;
    this._backdrop.classList.remove("hidden");
    this._drawer.classList.remove("hidden");
  }

  closeDrawer() {
    if (this._drawer) this._drawer.classList.add("hidden");
    if (this._backdrop) this._backdrop.classList.add("hidden");
  }
}
