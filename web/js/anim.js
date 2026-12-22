/**
 * Bộ điều khiển hoạt hình robot theo phút trên View 1 (Base) và View 2 (Base + pin) (MS15 §4.4).
 * Chỉ đọc danh sách sự kiện ``plan.events`` từ Python bridge và nội suy tọa độ hiển thị cho mượt.
 */

export function sampleRobotStates(instance, plan, minute) {
  const result = [];
  if (!plan || plan.status !== "solved" || !plan.events) {
    return result;
  }

  const robots = instance.robots || [];
  const mu = instance.energy ? Number(instance.energy.mu || 0) : 0;

  for (const robot of robots) {
    const evs = plan.events[robot.id] || [];
    if (evs.length === 0) continue;

    let idx = 0;
    for (let i = 0; i < evs.length; i++) {
      if (evs[i].t <= minute) {
        idx = i;
      } else {
        break;
      }
    }

    const ev = evs[idx];
    const next = idx + 1 < evs.length ? evs[idx + 1] : null;

    let row = ev.cell[0];
    let col = ev.cell[1];
    let battery = ev.battery;
    let isCharging = ev.phase === "charge";
    let activeTask = ev.phase === "end" ? null : ev.task;

    // Nội suy vị trí và pin mượt giữa hai sự kiện kế tiếp trong cùng một slot
    if (
      next &&
      next.t > ev.t &&
      ev.slot === next.slot &&
      ev.phase !== "end" &&
      next.phase !== "start"
    ) {
      const alpha = Math.max(0, Math.min(1, (minute - ev.t) / (next.t - ev.t)));
      row = ev.cell[0] + (next.cell[0] - ev.cell[0]) * alpha;
      col = ev.cell[1] + (next.cell[1] - ev.cell[1]) * alpha;
      if (ev.battery !== null && next.battery !== null) {
        battery = ev.battery + (next.battery - ev.battery) * alpha;
      }
      if (next.phase === "charge" && alpha > 0) {
        isCharging = true;
      }
    }

    // Nếu robot đang ở đầu slot nghỉ (không có sự kiện tiếp theo trong cùng slot), không hiện task
    if (ev.phase === "start" && (!next || next.slot !== ev.slot)) {
      activeTask = null;
      isCharging = false;
    }

    result.push({
      id: robot.id,
      row,
      col,
      battery,
      bMax: robot.B_max ?? null,
      mu,
      isCharging,
      task: activeTask,
      slot: ev.slot,
      phase: ev.phase,
    });
  }

  return result;
}

export function collectedTaskIds(plan, minute) {
  const picked = new Set();
  if (!plan || plan.status !== "solved" || !plan.events) {
    return picked;
  }
  for (const evs of Object.values(plan.events)) {
    for (const ev of evs) {
      if (ev.t > minute) break;
      if ((ev.phase === "pickup" || ev.phase === "end") && ev.task) {
        picked.add(ev.task);
      }
    }
  }
  return picked;
}

export function activeSlotAtMinute(instance, minute) {
  const slots = instance.slots || [];
  let acc = 0;
  for (let i = 0; i < slots.length; i++) {
    const end = acc + slots[i];
    if (minute >= acc && minute < end) {
      return i + 1;
    }
    acc = end;
  }
  return slots.length > 0 ? slots.length : null;
}

export class RobotAnimator {
  constructor({ mode, controlsRoot, onFrame }) {
    this.mode = mode;
    this.controlsRoot = controlsRoot;
    this.onFrame = onFrame;

    this.instance = null;
    this.plan = null;
    this.horizon = 0;
    this.minute = 0;
    this.speed = 2;
    this.playing = false;
    this._rafId = null;
    this._lastTs = null;

    this._buildDom();
  }

  _id(suffix) {
    return `${this.mode}-anim-${suffix}`;
  }

  _el(suffix) {
    return this.controlsRoot.querySelector(`#${this._id(suffix)}`);
  }

  _buildDom() {
    this.controlsRoot.innerHTML = `
      <div class="anim-bar hidden" id="${this._id("bar")}">
        <div class="anim-controls-left">
          <button id="${this._id("play")}" type="button" class="btn btn-primary btn-sm">▶ Play</button>
          <button id="${this._id("prev")}" type="button" class="btn btn-sm" title="Back 1 minute">−1′</button>
          <button id="${this._id("next")}" type="button" class="btn btn-sm" title="Forward 1 minute">+1′</button>
          <button id="${this._id("reset")}" type="button" class="btn btn-sm" title="Back to minute 0">⏮ 0′</button>
          <label class="inline-field">Speed
            <select id="${this._id("speed")}">
              <option value="0.5">×0.5</option>
              <option value="1">×1</option>
              <option value="2" selected>×2</option>
              <option value="4">×4</option>
              <option value="8">×8</option>
            </select>
          </label>
        </div>
        <div class="anim-scrubber-wrap">
          <input id="${this._id("scrubber")}" type="range" min="0" max="1" step="0.05" value="0">
          <span id="${this._id("time")}" class="anim-time mono">t = 0.0 / 0 min</span>
        </div>
      </div>
    `;

    this._el("play").addEventListener("click", () => this.togglePlay());
    this._el("prev").addEventListener("click", () => this.stepBy(-1));
    this._el("next").addEventListener("click", () => this.stepBy(1));
    this._el("reset").addEventListener("click", () => {
      this.pause();
      this.setMinute(0);
    });
    this._el("speed").addEventListener("change", (ev) => {
      this.speed = Number(ev.target.value) || 2;
    });
    this._el("scrubber").addEventListener("input", (ev) => {
      this.pause();
      this.setMinute(Number(ev.target.value) || 0);
    });
  }

  setPlan(instance, plan) {
    this.pause();
    this.instance = instance;
    this.plan = plan;
    const bar = this._el("bar");

    if (!plan || plan.status !== "solved" || !plan.horizon) {
      this.horizon = 0;
      this.minute = 0;
      bar.classList.add("hidden");
      this._emit();
      return;
    }

    this.horizon = Number(plan.horizon);
    this.minute = 0;
    const scrubber = this._el("scrubber");
    scrubber.max = String(this.horizon);
    scrubber.value = "0";
    bar.classList.remove("hidden");
    this._updateReadout();
    this._emit();
  }

  togglePlay() {
    if (this.playing) {
      this.pause();
      return;
    }
    if (!this.plan || this.plan.status !== "solved" || this.horizon <= 0) return;
    if (this.minute >= this.horizon - 1e-6) {
      this.minute = 0;
    }
    this.playing = true;
    this._lastTs = null;
    this._el("play").textContent = "⏸ Pause";
    this._rafId = requestAnimationFrame((ts) => this._tick(ts));
  }

  pause() {
    this.playing = false;
    if (this._rafId !== null) {
      cancelAnimationFrame(this._rafId);
      this._rafId = null;
    }
    this._lastTs = null;
    const btn = this._el("play");
    if (btn) btn.textContent = "▶ Play";
  }

  stepBy(deltaMinutes) {
    if (!this.plan || this.plan.status !== "solved") return;
    this.pause();
    const snapped =
      deltaMinutes > 0
        ? Math.min(this.horizon, Math.floor(this.minute + 1e-6) + 1)
        : Math.max(0, Math.ceil(this.minute - 1e-6) - 1);
    this.setMinute(snapped);
  }

  setMinute(t) {
    this.minute = Math.max(0, Math.min(this.horizon, Number(t) || 0));
    this._el("scrubber").value = String(this.minute);
    this._updateReadout();
    this._emit();
  }

  _tick(ts) {
    if (!this.playing) return;
    if (this._lastTs === null) {
      this._lastTs = ts;
    }
    const dtSec = Math.min(0.1, (ts - this._lastTs) / 1000);
    this._lastTs = ts;

    this.minute += dtSec * this.speed;
    if (this.minute >= this.horizon) {
      this.minute = this.horizon;
      this._el("scrubber").value = String(this.minute);
      this._updateReadout();
      this._emit();
      this.pause();
      return;
    }

    this._el("scrubber").value = String(this.minute);
    this._updateReadout();
    this._emit();
    this._rafId = requestAnimationFrame((nextTs) => this._tick(nextTs));
  }

  _updateReadout() {
    const slot = this.instance ? activeSlotAtMinute(this.instance, this.minute) : null;
    const slotLabel = slot !== null ? ` · Slot ${slot}` : "";
    this._el("time").textContent = `t = ${this.minute.toFixed(1)} / ${this.horizon} min${slotLabel}`;
  }

  _emit() {
    if (!this.plan || this.plan.status !== "solved" || !this.instance) {
      this.onFrame(null);
      return;
    }
    this.onFrame({
      minute: this.minute,
      horizon: this.horizon,
      robots: sampleRobotStates(this.instance, this.plan, this.minute),
      pickedTasks: collectedTaskIds(this.plan, this.minute),
      activeSlot: activeSlotAtMinute(this.instance, this.minute),
    });
  }
}
