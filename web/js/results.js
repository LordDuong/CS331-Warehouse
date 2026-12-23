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

export const STATUS_LABELS = {
  solved: "Feasible",
  infeasible: "Infeasible (proven)",
  timeout: "Time limit reached — inconclusive",
};

const ACTIVITY_LABELS = {
  task: "Task",
  charge: "Charge only",
  idle: "Idle",
};

const ALGO_LABELS = {
  bfs: "BFS",
  dfs: "DFS",
  ucs: "UCS",
  greedy: "Greedy",
  astar: "A*",
};

const OUTCOME_LABELS = {
  no_charge: "Reachable, no charging needed",
  with_charge: "Reachable with charging",
  no_path: "No path",
  insufficient_battery: "Path exists, but not enough battery",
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
  task_domain_empty: { step: null, label: "a task has an empty domain" },
  pairwise_conflict: { step: null, label: "C1/C2 conflict" },
  task_time_or_base: { step: 1, label: "not enough time, or a Standard constraint is violated" },
  task_battery: { step: 2, label: "not enough battery for a single task" },
  base_infeasible: { step: 3, label: "the cause is in the Standard problem" },
  station_shortage: { step: 4, label: "not enough charging stations" },
  chain_battery: { step: 5, label: "not enough battery across the chain of slots" },
  inconclusive: { step: null, label: "time limit reached — inconclusive" },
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
  return val < 0.1 ? "< 0.1 ms" : `${val.toFixed(2)} ms`;
}

export function formatStepComparison(mode, step, plan) {
  const shortStatus = {
    solved: "Feasible",
    infeasible: "Infeasible",
    timeout: "Timeout",
  };

  const describe = (status, code, stepNum, tasks, noStations) => {
    const base = shortStatus[status] || status;
    const parts = [];
    if (code) {
      const info = DIAGNOSIS_INFO[code] || { step: null, label: code };
      const shownStep = stepNum !== null && typeof stepNum !== "undefined" ? stepNum : info.step;
      if (shownStep !== null) {
        parts.push(`step ${shownStep} — ${info.label}`);
      } else if (mode === "energy") {
        parts.push(info.label);
      }
    }
    if (tasks && tasks.length > 0) {
      parts.push(`task ${tasks.join(", ")}`);
    }
    if (mode === "energy" && noStations) {
      parts.push("no charging station");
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
    text: `Expected: ${expected}  •  Actual: ${actual}  ${matched ? "✓" : "✗"}`,
  };
}

const ALGO_NON_OPTIMAL_DESC = {
  bfs: "finds the path with the fewest moves, not the fastest one",
  dfs: "optimises neither moves nor time and often takes very long detours",
  greedy: "follows the heuristic h only, so the fastest path is not guaranteed",
};

const DIAG_CODE_EXPLAIN = {
  task_time_or_base: "diag_step1",
  task_battery: "diag_step2",
  base_infeasible: "diag_step3",
  station_shortage: "diag_step4",
  chain_battery: "diag_step5",
};

/**
 * Tạo hộp cảnh báo chất lượng bảng chặng (C17) dùng chung cho Tab 1 (Base) và Tab 2 (Base + pin).
 */
export function buildLegQualityAlert(mode, plan) {
  const lq = plan && plan.leg_quality;
  if (!lq || lq.optimal) return null;

  const box = document.createElement("div");
  box.id = `${mode}-leg-quality`;
  box.className = mode === "energy" ? "alert alert-info leg-quality-alert" : "alert alert-warn leg-quality-alert";

  const algoName = ALGO_LABELS[lq.algo] || lq.algo;
  const desc = ALGO_NON_OPTIMAL_DESC[lq.algo] || "does not guarantee the fastest path in minutes";
  const intro =
    mode === "energy"
      ? `<p class="lq-intro"><strong data-explain="leg_quality">Leg table built with ${escapeHtml(algoName)}:</strong> it ${escapeHtml(desc)}. Because <code>e = τ</code>, a longer leg also uses more battery. The result is correct for this leg table; "infeasible" here does not prove that the warehouse itself is infeasible.</p>`
      : `<p class="lq-intro"><strong data-explain="leg_quality">Note (${escapeHtml(algoName)}):</strong> it ${escapeHtml(desc)}. On a grid with slow cells (<code>~</code>), round trips can be longer and make the plan infeasible.</p>`;

  const diffs = (lq.round_trips || []).filter(
    (rt) =>
      rt.algo_minutes !== null &&
      rt.optimal_minutes !== null &&
      rt.algo_minutes - rt.optimal_minutes > 0
  );

  let tableHtml = "";
  if (diffs.length > 0) {
    const rowsHtml = diffs
      .map((rt) => {
        const diff = rt.algo_minutes - rt.optimal_minutes;
        return `<tr>
          <td><strong>${escapeHtml(rt.task)}</strong></td>
          <td class="mono">${rt.algo_minutes}′</td>
          <td class="mono">${rt.optimal_minutes}′</td>
          <td class="mono"><strong>+${diff}′</strong></td>
        </tr>`;
      })
      .join("");
    tableHtml = `
      <div class="data-table-wrap lq-table-wrap">
        <table class="data-table lq-table">
          <thead>
            <tr>
              <th>Task</th>
              <th>Round trip (${escapeHtml(algoName)})</th>
              <th>Fastest round trip (A*)</th>
              <th>Difference</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
  } else {
    tableHtml = '<p class="lq-ok-note">Every round trip is optimal.</p>';
  }

  let triHtml = "";
  if (mode === "energy") {
    const nTri = Number(lq.n_triangle_violations || 0);
    if (nTri > 0) {
      const items = (lq.triangle_violations || [])
        .map(
          (v) =>
            `<li>Going through station <strong>${escapeHtml(v.k)}</strong> is faster than going directly <code>${escapeHtml(v.u)} → ${escapeHtml(v.v)}</code>: ${v.via_station}′ &lt; ${v.direct}′</li>`
        )
        .join("");
      const truncatedNote =
        nTri > (lq.triangle_violations || []).length
          ? `<p class="muted" style="margin:4px 0 0;">Showing the first ${(lq.triangle_violations || []).length} of ${nTri} triples.</p>`
          : "";
      triHtml = `
        <details class="lq-tri-details">
          <summary><span data-explain="triangle_violation">Triangle inequality violations</span>: <strong>${nTri}</strong> (going through a station is faster than going directly)</summary>
          <ul class="lq-tri-list">${items}</ul>
          ${truncatedNote}
        </details>
      `;
    } else {
      triHtml =
        '<p class="lq-tri-zero"><span data-explain="triangle_violation">Triangle inequality violations</span>: <strong>0</strong> (none on this warehouse).</p>';
    }
  }

  box.innerHTML = `${intro}${tableHtml}${triHtml}`;
  return box;
}

/**
 * Hiển thị toàn bộ khu vực kết quả của một chế độ (`base` hoặc `energy`).
 */
export function renderResultsSection(rootEl, mode, instance, plan, _selectedAlgo) {
  rootEl.innerHTML = "";
  if (!plan) {
    rootEl.innerHTML = '<div class="card"><p class="muted">No planning result yet.</p></div>';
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
      <h3 class="card-title">Planning result (${mode === "base" ? "Standard" : "Extended"})</h3>
      <p class="card-subtitle">
        Leg table algorithm: <strong>${escapeHtml(ALGO_LABELS[plan.algo] || plan.algo)}</strong> ·
        CSP variables: <strong>${escapeHtml(plan.stats.n_variables ?? "—")}</strong>
        ${mode === "energy" ? ` (${escapeHtml(plan.stats.n_x_vars)} X + ${escapeHtml(plan.stats.n_y_vars)} Y)` : ""}
      </p>
    </div>
    <div id="${mode}-status-badge" class="plan-badge ${badgeClass}" data-explain="${statusExplain}">
      <span>${badgeIcon}</span>
      <span>${escapeHtml(STATUS_LABELS[plan.status] || plan.status)}</span>
    </div>
  `;
  card.appendChild(headerRow);

  // Cảnh báo chất lượng bảng chặng (C12 sửa đổi, C17) khi thuật toán không tối ưu
  const lqAlert = buildLegQualityAlert(mode, plan);
  if (lqAlert) {
    card.appendChild(lqAlert);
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
        ? `<span data-explain="${diagExplainKey}">Step ${diag.step}/5</span>`
        : `Step ${diag.step}/5`;
      parts.push(`<div><strong>Diagnosis (${stepSpan} — code <code>${escapeHtml(diag.code)}</code>):</strong></div>`);
    } else {
      parts.push(`<div><strong>Diagnosis (code <code>${escapeHtml(diag.code)}</code>):</strong></div>`);
    }
    parts.push(`<div style="white-space: pre-line; margin-top: 4px;">${escapeHtml(diag.message)}</div>`);
    if (diag.tasks && diag.tasks.length > 0) {
      parts.push(`<div style="margin-top: 6px;"><strong>Tasks involved (circled in red on the map):</strong> ${escapeHtml(diag.tasks.join(", "))}</div>`);
    }
    if (diag.no_stations) {
      parts.push('<div style="margin-top: 4px;"><strong>Charging stations:</strong> none is active.</div>');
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
      <div class="stat-label"><span data-explain="calls">CSP calls</span></div>
      <div class="stat-value" id="${mode}-stat-calls">${escapeHtml(stats.calls ?? 0)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label"><span data-explain="backtracks">Backtracks</span></div>
      <div class="stat-value" id="${mode}-stat-backtracks">${escapeHtml(stats.backtracks ?? 0)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label"><span data-explain="time_ms">CSP solving time</span></div>
      <div class="stat-value" id="${mode}-stat-time">${escapeHtml(formatMs(stats.time_ms))}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label"><span data-explain="time_ms">Leg table time</span></div>
      <div class="stat-value">${escapeHtml(formatMs(stats.legs_time_ms))}</div>
    </div>
  `;
  card.appendChild(statsStrip);

  const clockCaption = document.createElement("p");
  clockCaption.className = "muted";
  clockCaption.style.margin = "-8px 0 12px";
  clockCaption.innerHTML =
    "Note: the browser clock (<code>perf_counter</code>) only resolves about 0.1 ms; to compare the methods accurately, see Exp 1 / Exp 2 (CPython, <code>results/</code>) in the <strong>Experiments</strong> tab.";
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
             📖 More about diagnosis step ${plan.diagnosis.step}
           </button>
         </div>`
      : "";
    expBox.innerHTML = `<h4>Why this result?</h4><ul class="explain-list">${listItems}</ul>${diagLinkHtml}`;
    card.appendChild(expBox);
  }

  // 5. Kiểm tra 6 tiêu chí ở Base (Gantt của Base nằm cạnh bản đồ, do editor.js vẽ) |
  //    Biểu đồ Gantt + biểu đồ pin ở Energy
  const chartsRow = document.createElement("div");
  chartsRow.className = mode === "base" ? "results-one-col" : "results-two-col";

  if (mode === "energy") {
    const ganttWrap = document.createElement("div");
    ganttWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Gantt chart</h4>';
    const ganttBox = document.createElement("div");
    ganttBox.className = "chart-box";
    ganttBox.id = `${mode}-gantt-chart`;
    renderGanttChart(ganttBox, instance, plan, mode);
    ganttWrap.appendChild(ganttBox);
    chartsRow.appendChild(ganttWrap);
  }

  const rightChartWrap = document.createElement("div");
  if (mode === "base") {
    rightChartWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Independent schedule check (6 Standard conditions)</h4>';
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
      checksDiv.innerHTML = '<p class="muted">The independent check only runs when a feasible timetable is found.</p>';
    }
    rightChartWrap.appendChild(checksDiv);
  } else {
    rightChartWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Battery level by robot</h4>';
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
  ttWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Timetable (robot × slot)</h4>';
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
          const actLabel = ACTIVITY_LABELS[row.activity] || row.activity;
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
          <td>${escapeHtml(ACTIVITY_LABELS[row.activity] || row.activity)}</td>
          <td>${taskHtml}</td>
          <td class="mono">${row.start}′</td>
          <td class="mono">${row.end}′</td>
          <td class="mono">${row.end - row.start}′</td>
        </tr>`;
      })
      .join("");

    ttBox.innerHTML = isEnergy
      ? `<table class="data-table"><thead><tr>
           <th><span data-explain="slot">Slot</span></th><th>Robot</th><th>Activity</th><th>Task</th><th>Mode</th>
           <th><span data-explain="station">Station</span></th><th>Start</th><th>End</th><th>Charge</th>
           <th><span data-explain="battery">Battery (start → end)</span></th>
         </tr></thead><tbody>${rowsHtml}</tbody></table>`
      : `<table class="data-table"><thead><tr>
           <th><span data-explain="slot">Slot</span></th><th>Robot</th><th>Activity</th><th>Task</th>
           <th>Start</th><th>End</th><th>Duration</th>
         </tr></thead><tbody>${rowsHtml}</tbody></table>`;
  } else {
    ttBox.innerHTML = '<p class="muted">There is no feasible timetable to show.</p>';
  }
  ttWrap.appendChild(ttBox);
  card.appendChild(ttWrap);

  // 7. Bảng chặng (Round trip ở Base | Ma trận chặng + Bảng chế độ ở Energy)
  if (mode === "base") {
    const rtWrap = document.createElement("div");
    rtWrap.style.marginTop = "16px";
    rtWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Round trips</h4>';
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
      <th>Task</th><th>Outbound</th><th>Return</th><th><span data-explain="round_trip">Round trip</span></th><th><span data-explain="slot">Slots that fit</span></th>
    </tr></thead><tbody>${rtRows}</tbody></table>`;
    rtWrap.appendChild(rtBox);
    card.appendChild(rtWrap);
  } else {
    const tablesRow = document.createElement("div");
    tablesRow.className = "results-two-col";
    tablesRow.style.marginTop = "16px";

    // Ma trận chặng
    const legWrap = document.createElement("div");
    legWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Leg matrix (time / battery)</h4>';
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
              lg && lg.time !== null && lg.energy !== null ? `${lg.time}′/${lg.energy}` : "—";
            return `<td class="mono">${escapeHtml(text)}</td>`;
          })
          .join("");
        return `<tr><th>${escapeHtml(u)}</th>${tds}</tr>`;
      })
      .join("");
    legBox.innerHTML = `<table class="data-table"><thead><tr><th>From \\ To</th>${headerCells}</tr></thead><tbody>${bodyRows}</tbody></table>`;
    legWrap.appendChild(legBox);
    tablesRow.appendChild(legWrap);

    // Bảng chế độ hoạt động
    const modeWrap = document.createElement("div");
    modeWrap.innerHTML = '<h4 style="margin: 0 0 8px;">Activity modes (mode_table)</h4>';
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
      <th>Task</th><th>Mode</th><th><span data-explain="station">Station</span></th><th>τ</th><th>E1</th><th>E2</th><th><span data-explain="slot">Slots that fit τ</span></th>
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
      '<p class="muted">Default: Depot → Task A, initial battery 5, A*, both prunings on (with station K on → <em>Reachable with charging</em>, 19 min, 7 min of charging). Click <strong>Find battery-aware path</strong> to run it.</p>';
    return;
  }

  const outcomeLabel = OUTCOME_LABELS[res.outcome] || res.outcome;
  const outcomeExplain = Object.hasOwn(OUTCOME_LABELS, res.outcome) ? res.outcome : null;
  const outcomeHtml = outcomeExplain
    ? `<strong data-explain="${outcomeExplain}">${escapeHtml(outcomeLabel)}</strong>`
    : `<strong>${escapeHtml(outcomeLabel)}</strong>`;
  const alertDiv = document.createElement("div");
  alertDiv.id = "energy-ep-outcome";
  alertDiv.className = `alert ${res.found ? "alert-ok" : "alert-error"}`;
  alertDiv.innerHTML = res.found
    ? `${outcomeHtml} — Total time: <strong>${res.cost} min</strong> (charging <strong>${res.charge_minutes} min</strong>, ${res.moves} moves, algorithm ${escapeHtml(ALGO_LABELS[res.algo] || res.algo)}).`
    : `${outcomeHtml} — No route from [${startCell[0]}, ${startCell[1]}] to [${goalCell[0]}, ${goalCell[1]}] (${escapeHtml(ALGO_LABELS[res.algo] || res.algo)}).`;
  container.appendChild(alertDiv);

  const grid = document.createElement("div");
  grid.className = "ep-result-grid";

  const statsDiv = document.createElement("div");
  statsDiv.className = "stats-strip";
  statsDiv.innerHTML = `
    <div class="stat-card"><div class="stat-label"><span data-explain="cost">Total time</span></div><div class="stat-value">${res.cost !== null ? `${res.cost}′` : "—"}</div></div>
    <div class="stat-card"><div class="stat-label">Charging time</div><div class="stat-value">${res.charge_minutes}′</div></div>
    <div class="stat-card"><div class="stat-label"><span data-explain="moves">Moves</span></div><div class="stat-value">${res.moves !== null ? res.moves : "—"}</div></div>
    <div class="stat-card"><div class="stat-label"><span data-explain="expanded">Expanded nodes</span></div><div class="stat-value">${res.expanded}</div></div>
    <div class="stat-card"><div class="stat-label">States generated</div><div class="stat-value">${res.states_generated}</div></div>
    <div class="stat-card"><div class="stat-label"><span data-explain="time_ms">Running time</span></div><div class="stat-value">${escapeHtml(formatMs(res.time_ms))}</div></div>
  `;
  grid.appendChild(statsDiv);

  const mapDiv = document.createElement("div");
  mapDiv.className = "chart-box";
  renderEnergyPathSvg(mapDiv, instance, res, startCell, goalCell);
  grid.appendChild(mapDiv);

  container.appendChild(grid);
}

/**
 * Hiển thị bảng so sánh 5 thuật toán lập lịch (MS16 §4.4–§4.5).
 */
export function renderAlgoCompareTable(
  container,
  mode,
  compareData,
  { selectedAlgo = null, stale = false, onSelectAlgo = null } = {}
) {
  container.innerHTML = "";
  if (!compareData || !Array.isArray(compareData.rows)) {
    container.innerHTML =
      '<p class="muted">Click <strong>Run all 5 algorithms</strong> to compare BFS, DFS, UCS, Greedy and A* on the current warehouse.</p>';
    return;
  }

  const wrap = document.createElement("div");
  wrap.className = `data-table-wrap${stale ? " compare-stale" : ""}`;

  if (stale) {
    const notice = document.createElement("div");
    notice.className = "compare-stale-banner";
    notice.textContent = "The warehouse has changed — run again";
    wrap.appendChild(notice);
  }

  const shortStatus = {
    solved: { label: "Feasible", cls: "badge-mini-solved" },
    infeasible: { label: "Infeasible", cls: "badge-mini-infeasible" },
    timeout: { label: "Timeout", cls: "badge-mini-timeout" },
  };

  const table = document.createElement("table");
  table.className = "data-table compare-table";

  if (mode === "energy") {
    table.innerHTML = `<thead><tr>
      <th>Algorithm</th>
      <th>Status</th>
      <th>Diagnosis</th>
      <th>Travel (= battery)</th>
      <th>Charging</th>
      <th>Charges</th>
      <th><span data-explain="leg_quality">Extra vs A*</span></th>
      <th><span data-explain="triangle_violation">Δ violations</span></th>
      <th><span data-explain="calls">Calls</span></th>
      <th><span data-explain="time_ms">Time</span></th>
      <th>Routes</th>
    </tr></thead>`;
  } else {
    table.innerHTML = `<thead><tr>
      <th>Algorithm</th>
      <th>Status</th>
      <th>Travel</th>
      <th><span data-explain="round_trip">Round trip per task</span></th>
      <th><span data-explain="leg_quality">Extra vs A*</span></th>
      <th><span data-explain="calls">Calls</span></th>
      <th><span data-explain="time_ms">Time</span></th>
      <th>Routes</th>
    </tr></thead>`;
  }

  const tbody = document.createElement("tbody");
  for (const row of compareData.rows) {
    const tr = document.createElement("tr");
    tr.className = "compare-row";
    tr.dataset.algo = row.algo;
    if (selectedAlgo === row.algo) {
      tr.classList.add("row-selected");
    }

    const st = shortStatus[row.status] || { label: row.status, cls: "" };
    const stExplain = STATUS_EXPLAIN[row.status] || "status_solved";
    const statusHtml = `<span class="badge-mini ${st.cls}" data-explain="${stExplain}">${escapeHtml(st.label)}</span>`;
    const algoLabel = ALGO_LABELS[row.algo] || row.algo;
    const optTag = row.optimal ? "" : ' <span class="opt-tag">not optimal</span>';

    if (mode === "energy") {
      let diagHtml = "—";
      if (row.diagnosis_code) {
        const dKey = DIAG_CODE_EXPLAIN[row.diagnosis_code];
        const codeSpan = dKey
          ? `<code data-explain="${dKey}">${escapeHtml(row.diagnosis_code)}</code>`
          : `<code>${escapeHtml(row.diagnosis_code)}</code>`;
        const tasksStr =
          Array.isArray(row.diagnosis_tasks) && row.diagnosis_tasks.length > 0
            ? ` (${escapeHtml(row.diagnosis_tasks.join(", "))})`
            : "";
        diagHtml = `${codeSpan}${tasksStr}`;
      }
      tr.innerHTML = `
        <td><strong>${escapeHtml(algoLabel)}</strong>${optTag}</td>
        <td>${statusHtml}</td>
        <td>${diagHtml}</td>
        <td class="mono">${row.travel_minutes !== null ? `${row.travel_minutes}′` : "—"}</td>
        <td class="mono">${row.charge_minutes !== null ? `${row.charge_minutes}′` : "—"}</td>
        <td class="mono">${row.n_charges !== null ? row.n_charges : "—"}</td>
        <td class="mono">${row.extra_minutes > 0 ? `+${row.extra_minutes}′` : "0′"}</td>
        <td class="mono">${row.n_triangle_violations}</td>
        <td class="mono">${row.calls}</td>
        <td class="mono">${escapeHtml(formatMs(row.time_ms))}</td>
        <td><button type="button" class="btn btn-xs btn-view-route" data-algo="${escapeHtml(row.algo)}">Show on map</button></td>
      `;
    } else {
      const rtPairs = Object.entries(row.round_trips || {})
        .map(([tid, mins]) => `${tid}:${mins !== null ? `${mins}′` : "—"}`)
        .join(", ");
      tr.innerHTML = `
        <td><strong>${escapeHtml(algoLabel)}</strong>${optTag}</td>
        <td>${statusHtml}</td>
        <td class="mono">${row.travel_minutes !== null ? `${row.travel_minutes}′` : "—"}</td>
        <td class="mono">${escapeHtml(rtPairs || "—")}</td>
        <td class="mono">${row.extra_minutes > 0 ? `+${row.extra_minutes}′` : "0′"}</td>
        <td class="mono">${row.calls}</td>
        <td class="mono">${escapeHtml(formatMs(row.time_ms))}</td>
        <td><button type="button" class="btn btn-xs btn-view-route" data-algo="${escapeHtml(row.algo)}">Show on map</button></td>
      `;
    }

    if (typeof onSelectAlgo === "function") {
      tr.addEventListener("click", () => {
        if (!stale) onSelectAlgo(row.algo);
      });
    }
    tbody.appendChild(tr);
  }

  table.appendChild(tbody);
  wrap.appendChild(table);
  container.appendChild(wrap);
}

/**
 * Hiển thị bảng so sánh 5 thuật toán cho truy vấn 1b 'Tìm đường có pin' (MS16 §4.4).
 */
export function renderEnergyPathCompareTable(
  container,
  rows,
  { selectedAlgo = null, onSelectRow = null } = {}
) {
  container.innerHTML = "";
  if (!Array.isArray(rows) || rows.length === 0) return;

  const wrap = document.createElement("div");
  wrap.className = "data-table-wrap";
  wrap.style.marginBottom = "12px";

  const table = document.createElement("table");
  table.className = "data-table compare-table";
  table.innerHTML = `<thead><tr>
    <th>Algorithm</th>
    <th>Result</th>
    <th><span data-explain="cost">Total minutes</span></th>
    <th>Charging minutes</th>
    <th><span data-explain="moves">Moves</span></th>
    <th><span data-explain="expanded">Expanded nodes</span></th>
    <th>States generated</th>
    <th><span data-explain="time_ms">Time</span></th>
  </tr></thead>`;

  const tbody = document.createElement("tbody");
  for (const row of rows) {
    const tr = document.createElement("tr");
    tr.className = "compare-row";
    tr.dataset.algo = row.algo;
    if (selectedAlgo === row.algo) {
      tr.classList.add("row-selected");
    }
    const outcomeLabel = OUTCOME_LABELS[row.outcome] || row.outcome;
    const outcomeExplain = Object.hasOwn(OUTCOME_LABELS, row.outcome) ? row.outcome : null;
    const outcomeHtml = outcomeExplain
      ? `<span data-explain="${outcomeExplain}">${escapeHtml(outcomeLabel)}</span>`
      : escapeHtml(outcomeLabel);
    tr.innerHTML = `
      <td><strong>${escapeHtml(ALGO_LABELS[row.algo] || row.algo)}</strong></td>
      <td>${outcomeHtml}</td>
      <td class="mono">${row.cost !== null ? `${row.cost}′` : "—"}</td>
      <td class="mono">${row.charge_minutes}′</td>
      <td class="mono">${row.moves !== null ? row.moves : "—"}</td>
      <td class="mono">${row.expanded}</td>
      <td class="mono">${row.states_generated}</td>
      <td class="mono">${escapeHtml(formatMs(row.time_ms))}</td>
    `;
    if (typeof onSelectRow === "function") {
      tr.addEventListener("click", () => onSelectRow(row));
    }
    tbody.appendChild(tr);
  }

  table.appendChild(tbody);
  wrap.appendChild(table);
  container.appendChild(wrap);
}
