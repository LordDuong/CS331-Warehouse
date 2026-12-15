/**
 * Hiển thị khu vực kết quả lập lịch: trạng thái, chẩn đoán, thống kê, bảng, biểu đồ và
 * truy vấn độc lập 'Tìm đường có pin' (MS15 §4.3).
 */

import {
  buildTaskColorMap,
  renderBatteryChart,
  renderEnergyPathSvg,
  renderGanttChart,
} from "./charts.js";

export const STATUS_VI = {
  solved: "Khả thi",
  infeasible: "Vô nghiệm (đã chứng minh)",
  timeout: "Hết thời gian — chưa kết luận",
};

const ACTIVITY_VI = {
  task: "Làm task",
  charge: "Chỉ sạc",
  idle: "Nghỉ",
};

const ALGO_VI = {
  bfs: "BFS",
  dfs: "DFS",
  ucs: "UCS",
  greedy: "Greedy",
  astar: "A*",
};

const OUTCOME_VI = {
  no_charge: "Tới được, không cần sạc",
  with_charge: "Tới được nhờ sạc",
  no_path: "Không có đường",
  insufficient_battery: "Có đường nhưng không đủ pin",
};

const STATUS_EXPLAIN = {
  solved: "status_solved",
  infeasible: "status_infeasible",
  timeout: "status_timeout",
};

const MODE_EXPLAIN = {
  direct: "mode_direct",
  pre: "mode_pre",
  post: "mode_post",
};

const DIAG_STEP_EXPLAIN = {
  1: "diag_step1",
  2: "diag_step2",
  3: "diag_step3",
  4: "diag_step4",
  5: "diag_step5",
};

const CHECK_EXPLAIN = ["check_1", "check_2", "check_3", "check_4", "check_5", "check_6"];

export const DIAGNOSIS_INFO = {
  task_domain_empty: { step: null, label: "có task rỗng miền" },
  pairwise_conflict: { step: null, label: "xung đột C1/C2" },
  task_time_or_base: { step: 1, label: "thiếu thời gian hoặc vi phạm ràng buộc Base" },
  task_battery: { step: 2, label: "thiếu pin cho riêng task" },
  base_infeasible: { step: 3, label: "nguyên nhân thuộc Base" },
  station_shortage: { step: 4, label: "thiếu trạm sạc" },
  chain_battery: { step: 5, label: "thiếu pin theo chuỗi slot" },
  inconclusive: { step: null, label: "hết thời gian — chưa kết luận" },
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
  return val < 0.1 ? "< 0,1 ms" : `${val.toFixed(2)} ms`;
}

export function formatStepComparison(mode, step, plan) {
  const shortStatus = {
    solved: "Khả thi",
    infeasible: "Vô nghiệm",
    timeout: "Hết thời gian",
  };

  const describe = (status, code, stepNum, tasks, noStations) => {
    const base = shortStatus[status] || status;
    const parts = [];
    if (code) {
      const info = DIAGNOSIS_INFO[code] || { step: null, label: code };
      const shownStep = stepNum !== null && typeof stepNum !== "undefined" ? stepNum : info.step;
      if (shownStep !== null) {
        parts.push(`bước ${shownStep} — ${info.label}`);
      } else if (mode === "energy") {
        parts.push(info.label);
      }
    }
    if (tasks && tasks.length > 0) {
      parts.push(`task ${tasks.join(", ")}`);
    }
    if (mode === "energy" && noStations) {
      parts.push("không có trạm sạc");
    }
    return parts.length > 0 ? `${base} (${parts.join("; ")})` : base;
  };

  const expected = describe(
    step.expect_status,
    step.expect_code,
    null,
    step.expect_tasks,
    step.expect_no_stations
  );
  const actual =
    plan.status !== "solved" && plan.diagnosis
      ? describe(
          plan.status,
          plan.diagnosis.code,
          plan.diagnosis.step,
          plan.diagnosis.tasks,
          plan.diagnosis.no_stations
        )
      : describe(plan.status, null, null, [], false);

  let matched = plan.status === step.expect_status;
  if (matched && step.expect_code !== null) {
    matched = Boolean(
      plan.diagnosis &&
        plan.diagnosis.code === step.expect_code &&
        (mode !== "energy" || plan.diagnosis.no_stations === Boolean(step.expect_no_stations))
    );
  }
  if (matched && step.expect_tasks && step.expect_tasks.length > 0) {
    matched = Boolean(
      plan.diagnosis &&
        Array.isArray(plan.diagnosis.tasks) &&
        plan.diagnosis.tasks.length === step.expect_tasks.length &&
        plan.diagnosis.tasks.every((t, i) => t === step.expect_tasks[i])
    );
  }

  return {
    matched,
    text: `Kỳ vọng: ${expected}  •  Thực tế: ${actual}  ${matched ? "✓" : "✗"}`,
  };
}

/**
 * Hiển thị toàn bộ khu vực kết quả của một chế độ (`base` hoặc `energy`).
 */
export function renderResultsSection(rootEl, mode, instance, plan, selectedAlgo) {
  rootEl.innerHTML = "";
  if (!plan) {
    rootEl.innerHTML = '<div class="card"><p class="muted">Chưa có kết quả lập lịch.</p></div>';
    return;
  }

  const card = document.createElement("div");
  card.className = "card";
  card.id = `${mode}-results-card`;

  // 1. Tiêu đề + huy hiệu trạng thái
  const headerRow = document.createElement("div");
  headerRow.className = "results-header-row";
  const badgeClass =
    plan.status === "solved"
      ? "plan-badge-solved"
      : plan.status === "infeasible"
        ? "plan-badge-infeasible"
        : "plan-badge-timeout";
  const badgeIcon = plan.status === "solved" ? "✅" : plan.status === "infeasible" ? "⛔" : "⏱️";

  const statusExplain = STATUS_EXPLAIN[plan.status] || "status_solved";
  headerRow.innerHTML = `
    <div>
      <h3 class="card-title">Kết quả lập lịch (${mode === "base" ? "Base" : "Base + pin"})</h3>
      <p class="card-subtitle">
        Thuật toán bảng chặng: <strong>${escapeHtml(ALGO_VI[plan.algo] || plan.algo)}</strong> ·
        Biến CSP: <strong>${escapeHtml(plan.stats.n_variables ?? "—")}</strong>
        ${mode === "energy" ? ` (${escapeHtml(plan.stats.n_x_vars)} X + ${escapeHtml(plan.stats.n_y_vars)} Y)` : ""}
      </p>
    </div>
    <div id="${mode}-status-badge" class="plan-badge ${badgeClass}" data-explain="${statusExplain}">
      <span>${badgeIcon}</span>
      <span>${escapeHtml(STATUS_VI[plan.status] || plan.status)}</span>
    </div>
  `;
  card.appendChild(headerRow);

  // Cảnh báo C12 fallback (Base + pin)
  if (plan.algo_fallback) {
    const fb = document.createElement("div");
    fb.className = "alert alert-info";
    fb.id = `${mode}-fallback-banner`;
    fb.innerHTML = `Chế độ <strong>Base + pin</strong> yêu cầu bảng chặng tối ưu (UCS hoặc A*, quy ước C12): đã tự động dùng <strong>A*</strong> thay cho <strong>${escapeHtml(ALGO_VI[selectedAlgo] || selectedAlgo)}</strong>.`;
    card.appendChild(fb);
  }

  // Cảnh báo thuật toán không tối ưu ở Base
  if (mode === "base" && ["bfs", "dfs", "greedy"].includes(plan.algo)) {
    const warn = document.createElement("div");
    warn.className = "alert alert-warn";
    warn.textContent =
      "Lưu ý: BFS, DFS và Greedy không bảo đảm tìm đường ngắn nhất theo chi phí phút (τ) trên lưới có ô chậm (~), nên chuyến đi-về có thể dài hơn và làm kế hoạch trở thành vô nghiệm.";
    card.appendChild(warn);
  }

  // 2. Chẩn đoán vô nghiệm / timeout
  if (plan.diagnosis) {
    const diag = plan.diagnosis;
    const diagBox = document.createElement("div");
    diagBox.id = `${mode}-diagnosis-box`;
    diagBox.className = `alert ${plan.status === "timeout" ? "alert-warn" : "alert-error"}`;
    const parts = [];
    const diagExplainKey = DIAG_STEP_EXPLAIN[diag.step] || null;
    if (diag.step !== null && typeof diag.step !== "undefined") {
      const stepSpan = diagExplainKey
        ? `<span data-explain="${diagExplainKey}">Bước ${diag.step}/5</span>`
        : `Bước ${diag.step}/5`;
      parts.push(`<div><strong>Chẩn đoán (${stepSpan} — mã <code>${escapeHtml(diag.code)}</code>):</strong></div>`);
    } else {
      parts.push(`<div><strong>Chẩn đoán (mã <code>${escapeHtml(diag.code)}</code>):</strong></div>`);
    }
    parts.push(`<div style="white-space: pre-line; margin-top: 4px;">${escapeHtml(diag.message)}</div>`);
    if (diag.tasks && diag.tasks.length > 0) {
      parts.push(`<div style="margin-top: 6px;"><strong>Task liên quan (được khoanh đỏ trên bản đồ):</strong> ${escapeHtml(diag.tasks.join(", "))}</div>`);
    }
    if (diag.no_stations) {
      parts.push('<div style="margin-top: 4px;"><strong>Trạm sạc:</strong> Không có trạm sạc nào đang hoạt động.</div>');
    }
    diagBox.innerHTML = parts.join("");
    card.appendChild(diagBox);
  }

  // 3. Dải chỉ số thống kê
  const stats = plan.stats || {};
  const statsStrip = document.createElement("div");
  statsStrip.className = "stats-strip";
  statsStrip.id = `${mode}-stats-strip`;
  statsStrip.innerHTML = `
    <div class="stat-card">
      <div class="stat-label"><span data-explain="calls">Lời gọi CSP</span></div>
      <div class="stat-value" id="${mode}-stat-calls">${escapeHtml(stats.calls ?? 0)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label"><span data-explain="backtracks">Số lần quay lui</span></div>
      <div class="stat-value" id="${mode}-stat-backtracks">${escapeHtml(stats.backtracks ?? 0)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label"><span data-explain="time_ms">Thời gian giải CSP</span></div>
      <div class="stat-value" id="${mode}-stat-time">${escapeHtml(formatMs(stats.time_ms))}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label"><span data-explain="time_ms">Thời gian bảng chặng</span></div>
      <div class="stat-value">${escapeHtml(formatMs(stats.legs_time_ms))}</div>
    </div>
  `;
  card.appendChild(statsStrip);

  const clockCaption = document.createElement("p");
  clockCaption.className = "muted";
  clockCaption.style.margin = "-8px 0 12px";
  clockCaption.innerHTML =
    "Lưu ý: đồng hồ trình duyệt (<code>perf_counter</code>) có độ phân giải thô ở mức 0,1 ms; để so sánh tốc độ chính xác giữa các phương pháp, xem Exp 1 / Exp 2 (CPython, <code>results/</code>) ở tab <strong>Thí nghiệm</strong>.";
  card.appendChild(clockCaption);

  // 4. Hộp "Vì sao?" (từ plan.explain + liên kết sang từ điển chẩn đoán Bước 1..5)
  if (Array.isArray(plan.explain) && plan.explain.length > 0) {
    const expBox = document.createElement("div");
    expBox.className = "explain-box";
    expBox.id = `${mode}-explain-box`;
    const listItems = plan.explain
      .map((item) => {
        const cls = item.kind === "summary" ? ' class="explain-summary"' : "";
        return `<li${cls}>${escapeHtml(item.text)}</li>`;
      })
      .join("");
    const diagLinkKey = plan.diagnosis ? DIAG_STEP_EXPLAIN[plan.diagnosis.step] : null;
    const diagLinkHtml = diagLinkKey
      ? `<div class="explain-diag-link-row">
           <button type="button" class="btn btn-xs explain-link-btn" data-explain="${diagLinkKey}">
             📖 Giải thích chi tiết Chẩn đoán Bước ${plan.diagnosis.step}
           </button>
         </div>`
      : "";
    expBox.innerHTML = `<h4>Vì sao có kết quả này?</h4><ul class="explain-list">${listItems}</ul>${diagLinkHtml}`;
    card.appendChild(expBox);
  }

  // 5. Biểu đồ Gantt + (Kiểm tra 6 tiêu chí ở Base | Biểu đồ pin ở Energy)
  const chartsRow = document.createElement("div");
  chartsRow.className = "results-two-col";

  const ganttWrap = document.createElement("div");
  ganttWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Biểu đồ Gantt</h4>';
  const ganttBox = document.createElement("div");
  ganttBox.className = "chart-box";
  ganttBox.id = `${mode}-gantt-chart`;
  renderGanttChart(ganttBox, instance, plan, mode);
  ganttWrap.appendChild(ganttBox);
  chartsRow.appendChild(ganttWrap);

  const rightChartWrap = document.createElement("div");
  if (mode === "base") {
    rightChartWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Kiểm tra lịch độc lập (6 điều kiện Base)</h4>';
    const checksDiv = document.createElement("div");
    checksDiv.id = "base-validation-panel";
    if (plan.status === "solved" && Array.isArray(plan.checks) && plan.checks.length > 0) {
      const ul = document.createElement("ul");
      ul.className = "checks-list";
      plan.checks.forEach((chk, idx) => {
        const li = document.createElement("li");
        li.className = `check-item ${chk.ok ? "ok" : "fail"}`;
        const chkKey = CHECK_EXPLAIN[idx];
        const labelHtml = chkKey
          ? `<strong data-explain="${chkKey}">${escapeHtml(chk.label)}</strong>`
          : `<strong>${escapeHtml(chk.label)}</strong>`;
        li.innerHTML = `
          <span>${chk.ok ? "✅" : "❌"}</span>
          <div>
            ${labelHtml}
            ${chk.detail ? `<div class="muted">${escapeHtml(chk.detail)}</div>` : ""}
          </div>
        `;
        ul.appendChild(li);
      });
      checksDiv.appendChild(ul);
    } else {
      checksDiv.innerHTML = '<p class="muted">Chỉ chạy kiểm tra độc lập khi tìm được thời gian biểu khả thi.</p>';
    }
    rightChartWrap.appendChild(checksDiv);
  } else {
    rightChartWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Biểu đồ pin theo robot</h4>';
    const batBox = document.createElement("div");
    batBox.className = "chart-box";
    batBox.id = "energy-battery-chart";
    renderBatteryChart(batBox, instance, plan);
    rightChartWrap.appendChild(batBox);
  }
  chartsRow.appendChild(rightChartWrap);
  card.appendChild(chartsRow);

  // 6. Thời gian biểu chi tiết
  const ttWrap = document.createElement("div");
  ttWrap.style.marginTop = "16px";
  ttWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Thời gian biểu (robot × slot)</h4>';
  const ttBox = document.createElement("div");
  ttBox.className = "data-table-wrap";
  ttBox.id = `${mode}-timetable-wrap`;
  if (plan.status === "solved" && plan.timetable.length > 0) {
    const taskColors = buildTaskColorMap(instance);
    const isEnergy = mode === "energy";
    const rowsHtml = plan.timetable
      .map((row) => {
        const taskHtml = row.task_id
          ? `<span class="task-badge" style="background:${taskColors.get(row.task_id) || "#2563EB"}">${escapeHtml(row.task_id)}</span>`
          : "—";
        const batStr =
          row.battery_start !== null && row.battery_end !== null
            ? `${row.battery_start} → ${row.battery_end}`
            : "—";
        if (isEnergy) {
          const actLabel = ACTIVITY_VI[row.activity] || row.activity;
          const actHtml =
            row.activity === "charge"
              ? `<span data-explain="activity_charge">${escapeHtml(actLabel)}</span>`
              : escapeHtml(actLabel);
          const modeKey = MODE_EXPLAIN[row.mode];
          const modeHtml =
            row.mode !== "none"
              ? modeKey
                ? `<span data-explain="${modeKey}">${escapeHtml(row.mode)}</span>`
                : escapeHtml(row.mode)
              : "—";
          return `<tr data-slot="${row.slot}">
            <td>Slot ${row.slot}</td>
            <td><strong>${escapeHtml(row.robot)}</strong></td>
            <td>${actHtml}</td>
            <td>${taskHtml}</td>
            <td>${modeHtml}</td>
            <td>${row.station ? escapeHtml(row.station) : "—"}</td>
            <td class="mono">${row.start}′</td>
            <td class="mono">${row.end}′</td>
            <td class="mono">${row.charge_minutes}′</td>
            <td class="mono">${escapeHtml(batStr)}</td>
          </tr>`;
        }
        return `<tr data-slot="${row.slot}">
          <td>Slot ${row.slot}</td>
          <td><strong>${escapeHtml(row.robot)}</strong></td>
          <td>${escapeHtml(ACTIVITY_VI[row.activity] || row.activity)}</td>
          <td>${taskHtml}</td>
          <td class="mono">${row.start}′</td>
          <td class="mono">${row.end}′</td>
          <td class="mono">${row.end - row.start}′</td>
        </tr>`;
      })
      .join("");

    ttBox.innerHTML = isEnergy
      ? `<table class="data-table"><thead><tr>
           <th><span data-explain="slot">Slot</span></th><th>Robot</th><th>Hoạt động</th><th>Task</th><th>Chế độ</th>
           <th><span data-explain="station">Trạm</span></th><th>Bắt đầu</th><th>Kết thúc</th><th>Sạc</th>
           <th><span data-explain="battery">Pin (đầu → cuối)</span></th>
         </tr></thead><tbody>${rowsHtml}</tbody></table>`
      : `<table class="data-table"><thead><tr>
           <th><span data-explain="slot">Slot</span></th><th>Robot</th><th>Hoạt động</th><th>Task</th>
           <th>Bắt đầu</th><th>Kết thúc</th><th>Thời lượng</th>
         </tr></thead><tbody>${rowsHtml}</tbody></table>`;
  } else {
    ttBox.innerHTML = '<p class="muted">Không có thời gian biểu khả thi để hiển thị.</p>';
  }
  ttWrap.appendChild(ttBox);
  card.appendChild(ttWrap);

  // 7. Bảng chặng (Round trip ở Base | Ma trận chặng + Bảng chế độ ở Energy)
  if (mode === "base") {
    const rtWrap = document.createElement("div");
    rtWrap.style.marginTop = "16px";
    rtWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Bảng chuyến đi-về (round trip)</h4>';
    const rtBox = document.createElement("div");
    rtBox.className = "data-table-wrap";
    rtBox.id = "base-round-trip-table";
    const rtRows = (plan.round_trip || [])
      .map(
        (r) => `<tr>
          <td><strong>${escapeHtml(r.task)}</strong></td>
          <td class="mono">${r.outward !== null ? `${r.outward}′` : "—"}</td>
          <td class="mono">${r.return !== null ? `${r.return}′` : "—"}</td>
          <td class="mono"><strong>${r.round_trip !== null ? `${r.round_trip}′` : "—"}</strong></td>
          <td>${r.feasible_slots && r.feasible_slots.length ? r.feasible_slots.map((s) => `Slot ${s}`).join(", ") : "—"}</td>
        </tr>`
      )
      .join("");
    rtBox.innerHTML = `<table class="data-table"><thead><tr>
      <th>Task</th><th>Chiều đi</th><th>Chiều về</th><th><span data-explain="round_trip">Tổng đi-về</span></th><th><span data-explain="slot">Slot khả thi</span></th>
    </tr></thead><tbody>${rtRows}</tbody></table>`;
    rtWrap.appendChild(rtBox);
    card.appendChild(rtWrap);
  } else {
    const tablesRow = document.createElement("div");
    tablesRow.className = "results-two-col";
    tablesRow.style.marginTop = "16px";

    // Ma trận chặng
    const legWrap = document.createElement("div");
    legWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Ma trận chặng (thời gian / pin)</h4>';
    const legBox = document.createElement("div");
    legBox.className = "data-table-wrap";
    legBox.id = "energy-leg-matrix";
    const ptIds = Object.keys(plan.points || {});
    const legMap = new Map();
    for (const lg of plan.legs || []) {
      legMap.set(`${lg.from}|${lg.to}`, lg);
    }
    const headerCells = ptIds.map((p) => `<th>${escapeHtml(p)}</th>`).join("");
    const bodyRows = ptIds
      .map((u) => {
        const tds = ptIds
          .map((v) => {
            const lg = legMap.get(`${u}|${v}`);
            const text =
              lg && lg.time !== null && lg.energy !== null ? `${lg.time}′/${lg.energy}p` : "—";
            return `<td class="mono">${escapeHtml(text)}</td>`;
          })
          .join("");
        return `<tr><th>${escapeHtml(u)}</th>${tds}</tr>`;
      })
      .join("");
    legBox.innerHTML = `<table class="data-table"><thead><tr><th>Từ \\ Đến</th>${headerCells}</tr></thead><tbody>${bodyRows}</tbody></table>`;
    legWrap.appendChild(legBox);
    tablesRow.appendChild(legWrap);

    // Bảng chế độ hoạt động
    const modeWrap = document.createElement("div");
    modeWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Bảng chế độ hoạt động (mode_table)</h4>';
    const modeBox = document.createElement("div");
    modeBox.className = "data-table-wrap";
    modeBox.id = "energy-mode-table";
    const mRows = (plan.mode_table || [])
      .map((row) => {
        const modeKey = MODE_EXPLAIN[row.mode];
        const modeCell = modeKey
          ? `<span data-explain="${modeKey}">${escapeHtml(row.mode)}</span>`
          : escapeHtml(row.mode);
        return `<tr>
          <td><strong>${escapeHtml(row.task)}</strong></td>
          <td>${modeCell}</td>
          <td>${row.station !== null ? escapeHtml(row.station) : "—"}</td>
          <td class="mono">${row.tau !== null ? `${row.tau}′` : "—"}</td>
          <td class="mono">${row.E1 !== null ? row.E1 : "—"}</td>
          <td class="mono">${row.E2 !== null ? row.E2 : "—"}</td>
          <td>${row.fits_slots && row.fits_slots.length ? row.fits_slots.join(", ") : "—"}</td>
        </tr>`;
      })
      .join("");
    modeBox.innerHTML = `<table class="data-table"><thead><tr>
      <th>Task</th><th>Chế độ</th><th><span data-explain="station">Trạm</span></th><th>τ</th><th>E1</th><th>E2</th><th><span data-explain="slot">Slot vừa τ</span></th>
    </tr></thead><tbody>${mRows}</tbody></table>`;
    modeWrap.appendChild(modeBox);
    tablesRow.appendChild(modeWrap);

    card.appendChild(tablesRow);
  }

  rootEl.appendChild(card);
}

/**
 * Hiển thị kết quả truy vấn độc lập 'Tìm đường có pin' (View 2).
 */
export function renderEnergyPathOutput(container, instance, res, startCell, goalCell) {
  container.innerHTML = "";
  if (!res) {
    container.innerHTML =
      '<p class="muted">Mặc định: Depot → Task A, pin đầu 5, A*, bật cả hai cắt tỉa (khi trạm K bật → <em>Tới được nhờ sạc</em>, 19 phút, sạc 7 phút). Bấm <strong>Tìm đường có pin</strong> để chạy.</p>';
    return;
  }

  const outcomeLabel = OUTCOME_VI[res.outcome] || res.outcome;
  const outcomeExplain = Object.hasOwn(OUTCOME_VI, res.outcome) ? res.outcome : null;
  const outcomeHtml = outcomeExplain
    ? `<strong data-explain="${outcomeExplain}">${escapeHtml(outcomeLabel)}</strong>`
    : `<strong>${escapeHtml(outcomeLabel)}</strong>`;
  const alertDiv = document.createElement("div");
  alertDiv.id = "energy-ep-outcome";
  alertDiv.className = `alert ${res.found ? "alert-ok" : "alert-error"}`;
  alertDiv.innerHTML = res.found
    ? `${outcomeHtml} — Tổng thời gian: <strong>${res.cost} phút</strong> (sạc <strong>${res.charge_minutes} phút</strong>, ${res.moves} bước, thuật toán ${escapeHtml(ALGO_VI[res.algo] || res.algo)}).`
    : `${outcomeHtml} — Không tìm thấy lộ trình từ [${startCell[0]}, ${startCell[1]}] tới [${goalCell[0]}, ${goalCell[1]}] (${escapeHtml(ALGO_VI[res.algo] || res.algo)}).`;
  container.appendChild(alertDiv);

  const grid = document.createElement("div");
  grid.className = "ep-result-grid";

  const statsDiv = document.createElement("div");
  statsDiv.className = "stats-strip";
  statsDiv.innerHTML = `
    <div class="stat-card"><div class="stat-label"><span data-explain="cost">Tổng thời gian</span></div><div class="stat-value">${res.cost !== null ? `${res.cost}′` : "—"}</div></div>
    <div class="stat-card"><div class="stat-label">Thời gian sạc</div><div class="stat-value">${res.charge_minutes}′</div></div>
    <div class="stat-card"><div class="stat-label"><span data-explain="moves">Số bước đi</span></div><div class="stat-value">${res.moves !== null ? res.moves : "—"}</div></div>
    <div class="stat-card"><div class="stat-label"><span data-explain="expanded">Node mở rộng</span></div><div class="stat-value">${res.expanded}</div></div>
    <div class="stat-card"><div class="stat-label">Trạng thái sinh</div><div class="stat-value">${res.states_generated}</div></div>
    <div class="stat-card"><div class="stat-label"><span data-explain="time_ms">Thời gian chạy</span></div><div class="stat-value">${escapeHtml(formatMs(res.time_ms))}</div></div>
  `;
  grid.appendChild(statsDiv);

  const mapDiv = document.createElement("div");
  mapDiv.className = "chart-box";
  renderEnergyPathSvg(mapDiv, instance, res, startCell, goalCell);
  grid.appendChild(mapDiv);

  container.appendChild(grid);
}
