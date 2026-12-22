/**
 * Các hàm vẽ SVG thuần cho bản đồ kho, Gantt, biểu đồ pin và đường đi có pin (MS15 §4.3).
 * Chỉ hiển thị dữ liệu do Python bridge trả về, không tính toán thuật toán tìm đường/CSP/pin.
 */

const SVG_NS = "http://www.w3.org/2000/svg";

const FALLBACK_ROUTE_COLORS = [
  "#2563EB",
  "#EA580C",
  "#059669",
  "#9333EA",
  "#DC2626",
  "#0891B2",
  "#CA8A04",
  "#DB2777",
];

const TERRAIN_FILL = {
  shelf: "#475569",
  slow: "#F6C873",
  normal: "#FFFFFF",
};

const CHARGE_TRAVEL_COLOR = "#0D9488";
const CHARGE_FILL_COLOR = "#FDE68A";
const CHARGE_EDGE_COLOR = "#B45309";
const STATION_ACTIVE_COLOR = "#7C3AED";
const STATION_INACTIVE_COLOR = "#94A3B8";

export function getRouteColors() {
  const styles = getComputedStyle(document.documentElement);
  return FALLBACK_ROUTE_COLORS.map((fallback, idx) => {
    const val = styles.getPropertyValue(`--route-${idx}`).trim();
    return val || fallback;
  });
}

export function buildTaskColorMap(instance) {
  const palette = getRouteColors();
  const map = new Map();
  (instance.tasks || []).forEach((task, idx) => {
    map.set(task.id, palette[idx % palette.length]);
  });
  return map;
}

function svgEl(tag, attrs = {}, text = null) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== null && typeof v !== "undefined") {
      el.setAttribute(k, String(v));
    }
  }
  if (text !== null) {
    el.textContent = text;
  }
  return el;
}

function lerpHex(hexA, hexB, t) {
  const clamped = Math.max(0, Math.min(1, t));
  const parse = (h) => [
    parseInt(h.slice(1, 3), 16),
    parseInt(h.slice(3, 5), 16),
    parseInt(h.slice(5, 7), 16),
  ];
  const [r1, g1, b1] = parse(hexA);
  const [r2, g2, b2] = parse(hexB);
  const r = Math.round(r1 + (r2 - r1) * clamped);
  const g = Math.round(g1 + (g2 - g1) * clamped);
  const b = Math.round(b1 + (b2 - b1) * clamped);
  return `rgb(${r}, ${g}, ${b})`;
}

function energyHeatColor(value, maxVal) {
  const ratio = maxVal > 0 ? Math.min(1, value / maxVal) : 0;
  if (ratio <= 0.5) {
    return lerpHex("#E0F2FE", "#FEF3C7", ratio * 2);
  }
  return lerpHex("#FEF3C7", "#FECACA", (ratio - 0.5) * 2);
}

/**
 * Vẽ lưới kho SVG tương tác cùng địa hình, lớp energy map, lộ trình, điểm nhấn và hit-targets.
 */
export function renderWarehouseGrid(svg, legendContainer, instance, options = {}) {
  const {
    mode = "base",
    plan = null,
    showRoutes = true,
    energyLayer = null,
    highlightCells = [],
    diagTasks = [],
    selectedTaskId = null,
  } = options;

  const rows = instance.grid || [];
  const height = rows.length;
  const width = height > 0 ? rows[0].length : 0;
  const terrain = instance.terrain || { "#": "shelf", ".": "normal", "~": "slow" };

  const cellSize = width > 20 || height > 20 ? 24 : width > 14 || height > 14 ? 32 : 44;
  const padLeft = 28;
  const padTop = 26;
  const padRight = 14;
  const padBottom = 14;
  const totalW = padLeft + width * cellSize + padRight;
  const totalH = padTop + height * cellSize + padBottom;

  svg.innerHTML = "";
  svg.setAttribute("viewBox", `0 0 ${totalW} ${totalH}`);
  svg.setAttribute("width", String(Math.min(totalW, 680)));
  svg.setAttribute("height", String(Math.round((Math.min(totalW, 680) * totalH) / Math.max(totalW, 1))));
  svg.dataset.cellSize = String(cellSize);
  svg.dataset.padLeft = String(padLeft);
  svg.dataset.padTop = String(padTop);

  const taskColors = buildTaskColorMap(instance);
  const highlightSet = new Set(highlightCells.map(([r, c]) => `${r},${c}`));
  const diagTaskSet = new Set(diagTasks || []);

  // Tính max cho lớp energy map nếu bật
  let energyMax = 0;
  if (Array.isArray(energyLayer)) {
    for (const rowVals of energyLayer) {
      for (const val of rowVals) {
        if (typeof val === "number" && val > energyMax) {
          energyMax = val;
        }
      }
    }
  }

  // Nhãn cột (trên) và hàng (trái)
  const axisGroup = svgEl("g", { class: "grid-axes" });
  const axisFont = cellSize < 28 ? 9 : 11;
  for (let c = 0; c < width; c++) {
    axisGroup.appendChild(
      svgEl(
        "text",
        {
          x: padLeft + c * cellSize + cellSize / 2,
          y: padTop - 8,
          "text-anchor": "middle",
          "font-size": axisFont,
          fill: "#64748B",
          "font-family": "ui-monospace, monospace",
        },
        String(c)
      )
    );
  }
  for (let r = 0; r < height; r++) {
    axisGroup.appendChild(
      svgEl(
        "text",
        {
          x: padLeft - 8,
          y: padTop + r * cellSize + cellSize / 2 + 4,
          "text-anchor": "end",
          "font-size": axisFont,
          fill: "#64748B",
          "font-family": "ui-monospace, monospace",
        },
        String(r)
      )
    );
  }
  svg.appendChild(axisGroup);

  // Lớp ô địa hình
  const cellsGroup = svgEl("g", { class: "grid-cells" });
  for (let r = 0; r < height; r++) {
    const rowStr = rows[r];
    for (let c = 0; c < width; c++) {
      const ch = rowStr[c];
      const kind = terrain[ch] || "normal";
      const x = padLeft + c * cellSize;
      const y = padTop + r * cellSize;

      let fill = TERRAIN_FILL[kind] || "#FFFFFF";
      const energyVal =
        Array.isArray(energyLayer) && energyLayer[r] ? energyLayer[r][c] : undefined;
      if (kind !== "shelf" && typeof energyVal === "number") {
        fill = energyHeatColor(energyVal, energyMax);
      }

      cellsGroup.appendChild(
        svgEl("rect", {
          x,
          y,
          width: cellSize,
          height: cellSize,
          fill,
          stroke: "#CBD5E1",
          "stroke-width": 1,
        })
      );

      // Ký hiệu ô chậm nhẹ khi hiển thị
      if (kind === "slow") {
        cellsGroup.appendChild(
          svgEl(
            "text",
            {
              x: x + cellSize - 4,
              y: y + 11,
              "text-anchor": "end",
              "font-size": Math.max(9, Math.round(cellSize * 0.25)),
              fill: "#92400E",
              "font-weight": "700",
            },
            "~"
          )
        );
      }

      // Số năng lượng tới trạm gần nhất khi bật lớp energy map
      if (Array.isArray(energyLayer) && kind !== "shelf") {
        const label = typeof energyVal === "number" ? String(energyVal) : "∞";
        cellsGroup.appendChild(
          svgEl(
            "text",
            {
              x: x + 4,
              y: y + cellSize - 4,
              "font-size": Math.max(8, Math.round(cellSize * 0.24)),
              fill: typeof energyVal === "number" ? "#334155" : "#94A3B8",
              "font-family": "ui-monospace, monospace",
            },
            label
          )
        );
      }

      // Tô nhấn ô vừa thay đổi / bước 4b (6, 6)
      if (highlightSet.has(`${r},${c}`)) {
        cellsGroup.appendChild(
          svgEl("rect", {
            x: x + 2,
            y: y + 2,
            width: cellSize - 4,
            height: cellSize - 4,
            fill: "none",
            stroke: "#EF4444",
            "stroke-width": 2.5,
            "stroke-dasharray": "4,2",
            rx: 3,
          })
        );
      }
    }
  }
  svg.appendChild(cellsGroup);

  // Lớp lộ trình
  const legendItems = [];
  const routesGroup = svgEl("g", { class: "grid-routes" });
  const chargePoints = [];

  if (showRoutes && plan) {
    if (plan.status === "solved") {
      const routeByKey = new Map();
      for (const rt of plan.routes || []) {
        routeByKey.set(`${rt.robot}|${rt.slot}`, rt);
      }
      const taskRowMap = new Map();
      for (const row of plan.timetable || []) {
        if (row.activity === "task" && row.task_id) {
          taskRowMap.set(row.task_id, row);
        }
      }

      const drawList = [];
      for (const task of instance.tasks || []) {
        const row = taskRowMap.get(task.id);
        if (!row) continue;
        const rt = routeByKey.get(`${row.robot}|${row.slot}`);
        if (!rt || !rt.cells || rt.cells.length < 2) continue;
        const modeDesc =
          mode === "energy" && row.mode !== "direct" && row.station
            ? `, ${row.mode} ${row.station}`
            : "";
        drawList.push({
          label: `Task ${task.id} (${row.robot}, Slot ${row.slot}${modeDesc})`,
          color: taskColors.get(task.id) || "#2563EB",
          cells: rt.cells,
          chargeAt: rt.charge_at,
          dashed: false,
        });
      }
      for (const row of plan.timetable || []) {
        if (row.activity !== "charge") continue;
        const rt = routeByKey.get(`${row.robot}|${row.slot}`);
        if (!rt || !rt.cells || rt.cells.length < 2) continue;
        drawList.push({
          label: `Charge ${row.station} (${row.robot}, Slot ${row.slot})`,
          color: CHARGE_TRAVEL_COLOR,
          cells: rt.cells,
          chargeAt: rt.charge_at,
          dashed: false,
        });
      }

      const nRoutes = drawList.length;
      drawList.forEach((item, idx) => {
        const offset = nRoutes > 1 ? (idx - (nRoutes - 1) / 2) * Math.min(4.5, cellSize * 0.11) : 0;
        const pts = item.cells
          .map(([r, c]) => {
            const cx = padLeft + c * cellSize + cellSize / 2 + offset;
            const cy = padTop + r * cellSize + cellSize / 2 + offset;
            return `${cx.toFixed(1)},${cy.toFixed(1)}`;
          })
          .join(" ");

        routesGroup.appendChild(
          svgEl("polyline", {
            points: pts,
            fill: "none",
            stroke: item.color,
            "stroke-width": cellSize < 28 ? 2.2 : 3.2,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "stroke-opacity": 0.88,
          })
        );

        if (
          typeof item.chargeAt === "number" &&
          item.chargeAt >= 0 &&
          item.chargeAt < item.cells.length
        ) {
          chargePoints.push(item.cells[item.chargeAt]);
        }

        legendItems.push({ label: item.label, color: item.color, dashed: false });
      });
    } else if (plan.outward_paths) {
      const entries = (instance.tasks || []).filter((t) => plan.outward_paths[t.id]);
      const nRoutes = entries.length;
      entries.forEach((task, idx) => {
        const cells = plan.outward_paths[task.id];
        if (!cells || cells.length < 2) return;
        const offset = nRoutes > 1 ? (idx - (nRoutes - 1) / 2) * Math.min(4, cellSize * 0.1) : 0;
        const pts = cells
          .map(([r, c]) => {
            const cx = padLeft + c * cellSize + cellSize / 2 + offset;
            const cy = padTop + r * cellSize + cellSize / 2 + offset;
            return `${cx.toFixed(1)},${cy.toFixed(1)}`;
          })
          .join(" ");
        const color = taskColors.get(task.id) || "#2563EB";
        routesGroup.appendChild(
          svgEl("polyline", {
            points: pts,
            fill: "none",
            stroke: color,
            "stroke-width": 2.4,
            "stroke-dasharray": "5,4",
            "stroke-opacity": 0.8,
          })
        );
        legendItems.push({ label: `Task ${task.id} (outbound)`, color, dashed: true });
      });
    }
  }
  svg.appendChild(routesGroup);

  // Lớp điểm đánh dấu (Depot, Trạm sạc, Task)
  const markersGroup = svgEl("g", { class: "grid-markers" });
  const badgeR = Math.max(8, Math.round(cellSize * 0.34));
  const badgeFont = Math.max(9, Math.round(cellSize * 0.28));

  // Depot
  if (Array.isArray(instance.depot) && instance.depot.length === 2) {
    const [dr, dc] = instance.depot;
    if (dr >= 0 && dr < height && dc >= 0 && dc < width) {
      const cx = padLeft + dc * cellSize + cellSize / 2;
      const cy = padTop + dr * cellSize + cellSize / 2;
      markersGroup.appendChild(
        svgEl("rect", {
          x: cx - badgeR,
          y: cy - badgeR,
          width: badgeR * 2,
          height: badgeR * 2,
          rx: 4,
          fill: "#0F172A",
          stroke: "#FFFFFF",
          "stroke-width": 1.8,
        })
      );
      markersGroup.appendChild(
        svgEl(
          "text",
          {
            x: cx,
            y: cy + badgeFont * 0.36,
            "text-anchor": "middle",
            "font-size": badgeFont,
            "font-weight": "700",
            fill: "#FFFFFF",
          },
          "D"
        )
      );
    }
  }

  // Trạm sạc (Base + pin)
  const stations = instance.energy && Array.isArray(instance.energy.stations)
    ? instance.energy.stations
    : [];
  const chargeCellSet = new Set(chargePoints.map(([r, c]) => `${r},${c}`));
  for (const st of stations) {
    if (!Array.isArray(st.cell) || st.cell.length !== 2) continue;
    const [sr, sc] = st.cell;
    if (sr < 0 || sr >= height || sc < 0 || sc >= width) continue;
    const cx = padLeft + sc * cellSize + cellSize / 2;
    const cy = padTop + sr * cellSize + cellSize / 2;
    const isActive = Boolean(st.active);
    const d = badgeR + 1;
    const diamond = `${cx},${cy - d} ${cx + d},${cy} ${cx},${cy + d} ${cx - d},${cy}`;
    markersGroup.appendChild(
      svgEl("polygon", {
        points: diamond,
        fill: isActive ? STATION_ACTIVE_COLOR : "#E2E8F0",
        stroke: isActive ? "#FFFFFF" : STATION_INACTIVE_COLOR,
        "stroke-width": 1.8,
        "stroke-dasharray": isActive ? null : "3,2",
      })
    );
    markersGroup.appendChild(
      svgEl(
        "text",
        {
          x: cx,
          y: cy + badgeFont * 0.35,
          "text-anchor": "middle",
          "font-size": Math.max(8, badgeFont - 1),
          "font-weight": "700",
          fill: isActive ? "#FFFFFF" : "#475569",
        },
        st.id
      )
    );
    if (chargeCellSet.has(`${sr},${sc}`)) {
      markersGroup.appendChild(
        svgEl(
          "text",
          {
            x: padLeft + sc * cellSize + cellSize - 3,
            y: padTop + sr * cellSize + 12,
            "text-anchor": "end",
            "font-size": Math.max(11, Math.round(cellSize * 0.3)),
          },
          "⚡"
        )
      );
    }
  }

  // Các ô lấy hàng của Task
  for (const task of instance.tasks || []) {
    if (!Array.isArray(task.pickup) || task.pickup.length !== 2) continue;
    const [tr, tc] = task.pickup;
    if (tr < 0 || tr >= height || tc < 0 || tc >= width) continue;
    const cx = padLeft + tc * cellSize + cellSize / 2;
    const cy = padTop + tr * cellSize + cellSize / 2;
    const color = taskColors.get(task.id) || "#2563EB";

    // Vòng đỏ nổi bật cho task bị chẩn đoán vô nghiệm
    if (diagTaskSet.has(task.id)) {
      markersGroup.appendChild(
        svgEl("circle", {
          cx,
          cy,
          r: badgeR + 5,
          fill: "rgba(220, 38, 38, 0.16)",
          stroke: "#DC2626",
          "stroke-width": 2.8,
          class: "diag-task-ring",
          "data-diag-task": task.id,
        })
      );
    }

    // Vòng chọn khi người dùng bấm chọn task
    if (selectedTaskId === task.id) {
      markersGroup.appendChild(
        svgEl("circle", {
          cx,
          cy,
          r: badgeR + 3,
          fill: "none",
          stroke: "#0F172A",
          "stroke-width": 2,
          "stroke-dasharray": "3,2",
        })
      );
    }

    markersGroup.appendChild(
      svgEl("circle", {
        cx,
        cy,
        r: badgeR,
        fill: color,
        stroke: "#FFFFFF",
        "stroke-width": 1.8,
      })
    );
    markersGroup.appendChild(
      svgEl(
        "text",
        {
          x: cx,
          y: cy + badgeFont * 0.35,
          "text-anchor": "middle",
          "font-size": task.id.length > 2 ? Math.max(8, badgeFont - 2) : badgeFont,
          "font-weight": "700",
          fill: "#FFFFFF",
        },
        task.id
      )
    );
  }
  svg.appendChild(markersGroup);

  // Lớp hit-target trong suốt trên cùng để click & kéo vẽ mượt mà
  const hitGroup = svgEl("g", { class: "grid-hits" });
  for (let r = 0; r < height; r++) {
    for (let c = 0; c < width; c++) {
      hitGroup.appendChild(
        svgEl("rect", {
          x: padLeft + c * cellSize,
          y: padTop + r * cellSize,
          width: cellSize,
          height: cellSize,
          fill: "transparent",
          "data-row": r,
          "data-col": c,
          class: "grid-hit-cell",
        })
      );
    }
  }
  svg.appendChild(hitGroup);

  // Lớp hoạt hình robot và dấu ✓ task đã lấy (không chặn sự kiện chuột)
  svg.appendChild(svgEl("g", { class: "grid-anim-overlay", "pointer-events": "none" }));

  // Chú giải lộ trình
  if (legendContainer) {
    legendContainer.innerHTML = "";
    for (const item of legendItems) {
      const span = document.createElement("span");
      span.className = "legend-item";
      const sw = document.createElement("span");
      sw.className = "legend-swatch";
      if (item.dashed) {
        sw.style.borderTop = `3px dashed ${item.color}`;
        sw.style.height = "0";
      } else {
        sw.style.background = item.color;
      }
      span.appendChild(sw);
      span.appendChild(document.createTextNode(item.label));
      legendContainer.appendChild(span);
    }
  }
}

/**
 * Vẽ biểu đồ Gantt SVG từ ``plan.segments`` (đoạn di chuyển màu task, đoạn sạc gạch chéo).
 */
export function renderGanttChart(container, instance, plan, idPrefix) {
  container.innerHTML = "";
  if (!plan || plan.status !== "solved") {
    container.innerHTML = '<p class="muted">No Gantt chart: there is no feasible schedule.</p>';
    return;
  }

  const robots = instance.robots || [];
  const slots = instance.slots || [];
  const horizon = plan.horizon || slots.reduce((a, b) => a + b, 0) || 1;
  const taskColors = buildTaskColorMap(instance);

  const width = 760;
  const padLeft = 64;
  const padRight = 24;
  const padTop = 34;
  const padBottom = 32;
  const rowH = 44;
  const barH = 26;
  const height = padTop + Math.max(robots.length, 1) * rowH + padBottom;
  const plotW = width - padLeft - padRight;
  const xOf = (t) => padLeft + (t / horizon) * plotW;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": "Gantt chart of robot assignments",
  });

  // Mẫu gạch chéo cho đoạn sạc
  const patternId = `${idPrefix}-charge-hatch`;
  const defs = svgEl("defs");
  const pat = svgEl("pattern", {
    id: patternId,
    width: 8,
    height: 8,
    patternUnits: "userSpaceOnUse",
    patternTransform: "rotate(45)",
  });
  pat.appendChild(svgEl("rect", { width: 8, height: 8, fill: CHARGE_FILL_COLOR }));
  pat.appendChild(
    svgEl("line", { x1: 0, y1: 0, x2: 0, y2: 8, stroke: CHARGE_EDGE_COLOR, "stroke-width": 2.5 })
  );
  defs.appendChild(pat);
  svg.appendChild(defs);

  // Vẽ ranh giới slot
  let acc = 0;
  slots.forEach((len, idx) => {
    const x1 = xOf(acc);
    const x2 = xOf(acc + len);
    svg.appendChild(
      svgEl("rect", {
        x: x1,
        y: padTop - 4,
        width: x2 - x1,
        height: robots.length * rowH + 8,
        fill: idx % 2 === 0 ? "#FFFFFF" : "#F8FAFC",
      })
    );
    svg.appendChild(
      svgEl("line", {
        x1,
        y1: padTop - 6,
        x2: x1,
        y2: padTop + robots.length * rowH + 4,
        stroke: "#94A3B8",
        "stroke-dasharray": "4,3",
        "stroke-width": 1,
      })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: (x1 + x2) / 2,
          y: padTop - 12,
          "text-anchor": "middle",
          "font-size": 11,
          "font-weight": "700",
          fill: "#334155",
        },
        `Slot ${idx + 1} (${len}′)`
      )
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: x1,
          y: padTop + robots.length * rowH + 20,
          "text-anchor": "middle",
          "font-size": 10,
          fill: "#64748B",
          "font-family": "ui-monospace, monospace",
        },
        String(acc)
      )
    );
    acc += len;
  });

  // Vạch kết thúc cuối cùng
  const xEnd = xOf(horizon);
  svg.appendChild(
    svgEl("line", {
      x1: xEnd,
      y1: padTop - 6,
      x2: xEnd,
      y2: padTop + robots.length * rowH + 4,
      stroke: "#94A3B8",
      "stroke-dasharray": "4,3",
      "stroke-width": 1,
    })
  );
  svg.appendChild(
    svgEl(
      "text",
      {
        x: xEnd,
        y: padTop + robots.length * rowH + 20,
        "text-anchor": "middle",
        "font-size": 10,
        fill: "#64748B",
        "font-family": "ui-monospace, monospace",
      },
      `${horizon} min`
    )
  );

  // Ánh xạ dòng timetable và đoạn segments
  const rowByKey = new Map();
  for (const row of plan.timetable || []) {
    rowByKey.set(`${row.robot}|${row.slot}`, row);
  }
  const segByKey = new Map();
  for (const item of plan.segments || []) {
    segByKey.set(`${item.robot}|${item.slot}`, item.segments);
  }

  robots.forEach((robot, rIdx) => {
    const cy = padTop + rIdx * rowH + rowH / 2;
    svg.appendChild(
      svgEl(
        "text",
        {
          x: padLeft - 10,
          y: cy + 4,
          "text-anchor": "end",
          "font-size": 12,
          "font-weight": "700",
          fill: "#0F172A",
        },
        robot.id
      )
    );

    for (let slot = 1; slot <= slots.length; slot++) {
      const key = `${robot.id}|${slot}`;
      const row = rowByKey.get(key);
      if (!row || row.activity === "idle") continue;

      const segs = segByKey.get(key) || [{ kind: "travel", start: row.start, end: row.end }];
      const travelColor =
        row.activity === "task"
          ? taskColors.get(row.task_id) || "#2563EB"
          : CHARGE_TRAVEL_COLOR;

      for (const seg of segs) {
        const sx = xOf(seg.start);
        const sw = Math.max(2, xOf(seg.end) - sx);
        if (seg.kind === "charge") {
          svg.appendChild(
            svgEl("rect", {
              x: sx,
              y: cy - barH / 2,
              width: sw,
              height: barH,
              fill: `url(#${patternId})`,
              stroke: CHARGE_EDGE_COLOR,
              "stroke-width": 1.4,
              rx: 3,
            })
          );
          if (sw >= 26) {
            svg.appendChild(
              svgEl(
                "text",
                {
                  x: sx + sw / 2,
                  y: cy + 4,
                  "text-anchor": "middle",
                  "font-size": 10,
                  "font-weight": "700",
                  fill: "#78350F",
                },
                `⚡${seg.end - seg.start}′`
              )
            );
          }
        } else {
          svg.appendChild(
            svgEl("rect", {
              x: sx,
              y: cy - barH / 2,
              width: sw,
              height: barH,
              fill: travelColor,
              stroke: "#FFFFFF",
              "stroke-width": 1,
              rx: 3,
            })
          );
        }
      }

      // Nhãn tổng của thanh hoạt động
      const totalX1 = xOf(row.start);
      const totalX2 = xOf(row.end);
      const totalW = totalX2 - totalX1;
      const barLabel =
        row.activity === "task"
          ? `${row.task_id}${row.charge_minutes > 0 ? ` (${row.mode} ${row.station})` : ""}`
          : `Charge ${row.station}`;

      if (row.charge_minutes === 0 && totalW >= 24) {
        svg.appendChild(
          svgEl(
            "text",
            {
              x: (totalX1 + totalX2) / 2,
              y: cy + 4,
              "text-anchor": "middle",
              "font-size": 11,
              "font-weight": "700",
              fill: "#FFFFFF",
            },
            `${barLabel} (${row.end - row.start}′)`
          )
        );
      } else {
        svg.appendChild(
          svgEl(
            "text",
            {
              x: (totalX1 + totalX2) / 2,
              y: cy - barH / 2 - 3,
              "text-anchor": "middle",
              "font-size": 10,
              "font-weight": "700",
              fill: "#0F172A",
            },
            barLabel
          )
        );
      }
    }
  });

  // Thanh playhead đồng bộ với hoạt hình robot
  const playheadG = svgEl("g", { class: "anim-playhead-group", "pointer-events": "none" });
  playheadG.appendChild(
    svgEl("line", {
      class: "anim-playhead-line",
      x1: xOf(0),
      y1: padTop - 6,
      x2: xOf(0),
      y2: padTop + robots.length * rowH + 6,
      stroke: "#DC2626",
      "stroke-width": 2,
    })
  );
  playheadG.appendChild(
    svgEl("polygon", {
      class: "anim-playhead-cap",
      points: `${xOf(0) - 5},${padTop - 10} ${xOf(0) + 5},${padTop - 10} ${xOf(0)},${padTop - 3}`,
      fill: "#DC2626",
    })
  );
  svg.appendChild(playheadG);
  svg.dataset.padLeft = String(padLeft);
  svg.dataset.plotW = String(plotW);
  svg.dataset.horizon = String(horizon);
  svg.dataset.playheadTop = String(padTop - 10);
  svg.dataset.playheadTip = String(padTop - 3);

  container.appendChild(svg);
}

/**
 * Vẽ biểu đồ pin theo thời gian từ ``plan.events`` (đường nét đứt μ, nét chấm B_max).
 */
export function renderBatteryChart(container, instance, plan) {
  container.innerHTML = "";
  if (!plan || plan.status !== "solved" || !plan.events) {
    container.innerHTML = '<p class="muted">No battery chart: there is no feasible schedule.</p>';
    return;
  }

  const robots = instance.robots || [];
  const slots = instance.slots || [];
  const horizon = plan.horizon || slots.reduce((a, b) => a + b, 0) || 1;
  const mu = instance.energy ? Number(instance.energy.mu || 0) : 0;
  const maxBMax = Math.max(1, ...robots.map((r) => Number(r.B_max || 0)));
  const yMax = Math.max(maxBMax + 2, mu + 2);
  const palette = getRouteColors();

  const width = 760;
  const height = 250;
  const padLeft = 52;
  const padRight = 24;
  const padTop = 28;
  const padBottom = 38;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const xOf = (t) => padLeft + (t / horizon) * plotW;
  const yOf = (b) => padTop + plotH - (b / yMax) * plotH;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${width} ${height}`,
    role: "img",
    "aria-label": "Battery level of each robot over time",
  });

  // Lưới nền ngang
  const yTicks = 5;
  for (let i = 0; i <= yTicks; i++) {
    const val = Math.round((yMax * i) / yTicks);
    const y = yOf(val);
    svg.appendChild(
      svgEl("line", { x1: padLeft, y1: y, x2: width - padRight, y2: y, stroke: "#E2E8F0", "stroke-width": 1 })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: padLeft - 8,
          y: y + 4,
          "text-anchor": "end",
          "font-size": 10,
          fill: "#64748B",
          "font-family": "ui-monospace, monospace",
        },
        String(val)
      )
    );
  }

  // Ranh giới slot
  let acc = 0;
  slots.forEach((len, idx) => {
    const x = xOf(acc);
    svg.appendChild(
      svgEl("line", {
        x1: x,
        y1: padTop,
        x2: x,
        y2: padTop + plotH,
        stroke: "#CBD5E1",
        "stroke-dasharray": "3,3",
      })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: xOf(acc + len / 2),
          y: padTop - 8,
          "text-anchor": "middle",
          "font-size": 10,
          fill: "#475569",
          "font-weight": "700",
        },
        `Slot ${idx + 1}`
      )
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x,
          y: padTop + plotH + 16,
          "text-anchor": "middle",
          "font-size": 10,
          fill: "#64748B",
          "font-family": "ui-monospace, monospace",
        },
        String(acc)
      )
    );
    acc += len;
  });
  svg.appendChild(
    svgEl(
      "text",
      {
        x: xOf(horizon),
        y: padTop + plotH + 16,
        "text-anchor": "middle",
        "font-size": 10,
        fill: "#64748B",
        "font-family": "ui-monospace, monospace",
      },
      `${horizon}′`
    )
  );

  // Đường μ (nét đứt đỏ)
  const yMu = yOf(mu);
  svg.appendChild(
    svgEl("line", {
      x1: padLeft,
      y1: yMu,
      x2: width - padRight,
      y2: yMu,
      stroke: "#DC2626",
      "stroke-width": 1.6,
      "stroke-dasharray": "6,4",
    })
  );
  svg.appendChild(
    svgEl(
      "text",
      {
        x: width - padRight - 4,
        y: yMu - 4,
        "text-anchor": "end",
        "font-size": 10,
        "font-weight": "700",
        fill: "#DC2626",
      },
      `μ = ${mu}`
    )
  );

  // Đường B_max (nét chấm)
  const uniqueBMax = [...new Set(robots.map((r) => Number(r.B_max || 0)))];
  for (const bVal of uniqueBMax) {
    const yB = yOf(bVal);
    svg.appendChild(
      svgEl("line", {
        x1: padLeft,
        y1: yB,
        x2: width - padRight,
        y2: yB,
        stroke: "#475569",
        "stroke-width": 1.4,
        "stroke-dasharray": "2,4",
      })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: width - padRight - 4,
          y: yB - 4,
          "text-anchor": "end",
          "font-size": 10,
          "font-weight": "700",
          fill: "#475569",
        },
        `B_max = ${bVal}`
      )
    );
  }

  // Đường pin từng robot từ plan.events
  const dashPatterns = [null, "7,3", "4,2,1,2", "2,2"];
  robots.forEach((robot, rIdx) => {
    const evs = plan.events[robot.id] || [];
    if (!evs.length) return;
    const color = palette[rIdx % palette.length];
    const dash = dashPatterns[rIdx % dashPatterns.length];

    const pts = [];
    for (let i = 0; i < evs.length; i++) {
      const ev = evs[i];
      if (ev.battery === null || typeof ev.battery === "undefined") continue;
      // Nếu slot trước kết thúc sớm hơn T_j của slot sau, vẽ đoạn ngang giữ mức pin cho tới T_j
      if (pts.length > 0 && ev.phase === "start" && ev.t > pts[pts.length - 1][0]) {
        pts.push([ev.t, pts[pts.length - 1][1]]);
      }
      pts.push([ev.t, ev.battery]);
    }
    if (pts.length > 0 && pts[pts.length - 1][0] < horizon) {
      pts.push([horizon, pts[pts.length - 1][1]]);
    }

    const polyStr = pts.map(([t, b]) => `${xOf(t).toFixed(1)},${yOf(b).toFixed(1)}`).join(" ");
    svg.appendChild(
      svgEl("polyline", {
        points: polyStr,
        fill: "none",
        stroke: color,
        "stroke-width": rIdx === 0 ? 2.6 : 2.1,
        "stroke-dasharray": dash,
        "stroke-linejoin": "round",
      })
    );

    // Chấm tròn tại các mốc start / end / charge cuối
    for (const ev of evs) {
      if (ev.phase === "start" || ev.phase === "end") {
        svg.appendChild(
          svgEl("circle", {
            cx: xOf(ev.t),
            cy: yOf(ev.battery),
            r: 3.2,
            fill: color,
            stroke: "#FFFFFF",
            "stroke-width": 1,
          })
        );
      }
    }
  });

  // Thanh playhead đồng bộ với hoạt hình robot
  const playheadG = svgEl("g", { class: "anim-playhead-group", "pointer-events": "none" });
  playheadG.appendChild(
    svgEl("line", {
      class: "anim-playhead-line",
      x1: xOf(0),
      y1: padTop,
      x2: xOf(0),
      y2: padTop + plotH,
      stroke: "#DC2626",
      "stroke-width": 2,
    })
  );
  playheadG.appendChild(
    svgEl("polygon", {
      class: "anim-playhead-cap",
      points: `${xOf(0) - 5},${padTop - 7} ${xOf(0) + 5},${padTop - 7} ${xOf(0)},${padTop}`,
      fill: "#DC2626",
    })
  );
  svg.appendChild(playheadG);
  svg.dataset.padLeft = String(padLeft);
  svg.dataset.plotW = String(plotW);
  svg.dataset.horizon = String(horizon);
  svg.dataset.playheadTop = String(padTop - 7);
  svg.dataset.playheadTip = String(padTop);

  container.appendChild(svg);

  // Chú giải robot
  const legend = document.createElement("div");
  legend.className = "route-legend";
  robots.forEach((robot, rIdx) => {
    const span = document.createElement("span");
    span.className = "legend-item";
    const sw = document.createElement("span");
    sw.className = "legend-swatch";
    sw.style.background = palette[rIdx % palette.length];
    span.appendChild(sw);
    span.appendChild(document.createTextNode(`${robot.id} (b₀=${robot.b0}, B_max=${robot.B_max})`));
    legend.appendChild(span);
  });
  container.appendChild(legend);
}

/**
 * Vẽ mini-map SVG cho kết quả truy vấn độc lập 'Tìm đường có pin' (M2).
 */
export function renderEnergyPathSvg(container, instance, res, startCell, goalCell) {
  container.innerHTML = "";
  const rows = instance.grid || [];
  const height = rows.length;
  const width = height > 0 ? rows[0].length : 0;
  const terrain = instance.terrain || { "#": "shelf", ".": "normal", "~": "slow" };

  const cellSize = width > 16 || height > 16 ? 24 : 34;
  const pad = 18;
  const totalW = pad * 2 + width * cellSize;
  const totalH = pad * 2 + height * cellSize;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${totalW} ${totalH}`,
    role: "img",
    "aria-label": "Route map of the battery-aware path",
  });

  for (let r = 0; r < height; r++) {
    for (let c = 0; c < width; c++) {
      const kind = terrain[rows[r][c]] || "normal";
      svg.appendChild(
        svgEl("rect", {
          x: pad + c * cellSize,
          y: pad + r * cellSize,
          width: cellSize,
          height: cellSize,
          fill: TERRAIN_FILL[kind] || "#FFFFFF",
          stroke: "#CBD5E1",
          "stroke-width": 1,
        })
      );
    }
  }

  // Trạm sạc
  const stations = (instance.energy && instance.energy.stations) || [];
  for (const st of stations) {
    const [sr, sc] = st.cell;
    const cx = pad + sc * cellSize + cellSize / 2;
    const cy = pad + sr * cellSize + cellSize / 2;
    const r = cellSize * 0.34;
    svg.appendChild(
      svgEl("polygon", {
        points: `${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}`,
        fill: st.active ? STATION_ACTIVE_COLOR : "#E2E8F0",
        stroke: st.active ? "#FFFFFF" : STATION_INACTIVE_COLOR,
        "stroke-width": 1.4,
      })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: cx,
          y: cy + 3.5,
          "text-anchor": "middle",
          "font-size": 9,
          "font-weight": "700",
          fill: st.active ? "#FFFFFF" : "#475569",
        },
        st.id
      )
    );
  }

  // Lộ trình tìm thấy
  if (res.found && Array.isArray(res.path) && res.path.length > 0) {
    const pts = res.path
      .map(([r, c]) => `${(pad + c * cellSize + cellSize / 2).toFixed(1)},${(pad + r * cellSize + cellSize / 2).toFixed(1)}`)
      .join(" ");
    svg.appendChild(
      svgEl("polyline", {
        points: pts,
        fill: "none",
        stroke: "#2563EB",
        "stroke-width": 3.2,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
      })
    );

    // Đánh dấu ô sạc từ states (khi hai trạng thái liên tiếp cùng tọa độ)
    const states = res.states || [];
    const chargedCells = new Set();
    for (let i = 1; i < states.length; i++) {
      const [prevCell] = states[i - 1];
      const [curCell] = states[i];
      if (prevCell[0] === curCell[0] && prevCell[1] === curCell[1]) {
        chargedCells.add(`${curCell[0]},${curCell[1]}`);
      }
    }
    for (const key of chargedCells) {
      const [cr, cc] = key.split(",").map(Number);
      svg.appendChild(
        svgEl(
          "text",
          {
            x: pad + cc * cellSize + cellSize - 3,
            y: pad + cr * cellSize + 12,
            "text-anchor": "end",
            "font-size": 12,
          },
          "⚡"
        )
      );
    }
  }

  // Điểm đầu S và đích G
  const drawPin = (cell, label, fill) => {
    const [r, c] = cell;
    if (r < 0 || r >= height || c < 0 || c >= width) return;
    const cx = pad + c * cellSize + cellSize / 2;
    const cy = pad + r * cellSize + cellSize / 2;
    svg.appendChild(
      svgEl("circle", { cx, cy, r: cellSize * 0.3, fill, stroke: "#FFFFFF", "stroke-width": 1.6 })
    );
    svg.appendChild(
      svgEl(
        "text",
        {
          x: cx,
          y: cy + 3.5,
          "text-anchor": "middle",
          "font-size": 10,
          "font-weight": "700",
          fill: "#FFFFFF",
        },
        label
      )
    );
  };
  drawPin(startCell, "S", "#0F172A");
  drawPin(goalCell, "G", "#059669");

  container.appendChild(svg);
}

/**
 * Cập nhật lớp hoạt hình trên bản đồ kho SVG: vị trí robot (kèm nhãn task & thanh pin ở View 2)
 * và dấu ✓ trên các task đã được lấy ở thời điểm hiện tại (MS15 §4.4).
 */
export function renderRobotOverlay(svg, instance, frame, mode) {
  const overlay = svg && svg.querySelector(".grid-anim-overlay");
  if (!overlay) return;
  overlay.innerHTML = "";
  if (!frame || !instance) return;

  const cellSize = Number(svg.dataset.cellSize) || 44;
  const padLeft = Number(svg.dataset.padLeft) || 28;
  const padTop = Number(svg.dataset.padTop) || 26;
  const palette = getRouteColors();

  // 1. Dấu ✓ xanh lá cạnh các ô lấy hàng của task đã hoàn tất lấy hàng
  const picked = frame.pickedTasks || new Set();
  for (const task of instance.tasks || []) {
    if (!picked.has(task.id)) continue;
    const [tr, tc] = task.pickup;
    const bx = padLeft + tc * cellSize + cellSize - 6;
    const by = padTop + tr * cellSize + 8;
    overlay.appendChild(
      svgEl("circle", {
        cx: bx,
        cy: by,
        r: Math.max(6, Math.min(9, cellSize * 0.22)),
        fill: "#059669",
        stroke: "#FFFFFF",
        "stroke-width": 1.4,
      })
    );
    overlay.appendChild(
      svgEl(
        "text",
        {
          x: bx,
          y: by + 3.2,
          "text-anchor": "middle",
          "font-size": Math.max(8, Math.min(11, cellSize * 0.26)),
          "font-weight": "700",
          fill: "#FFFFFF",
        },
        "✓"
      )
    );
  }

  // 2. Vẽ từng robot (nếu hai robot gần như trùng vị trí thì tách lệch nhẹ ngang cho dễ nhìn)
  const robots = frame.robots || [];
  robots.forEach((rb, idx) => {
    let overlapIdx = 0;
    let overlapCount = 0;
    robots.forEach((other, j) => {
      if (Math.hypot(other.row - rb.row, other.col - rb.col) < 0.35) {
        if (j < idx) overlapIdx += 1;
        overlapCount += 1;
      }
    });
    const shiftX =
      overlapCount > 1 ? (overlapIdx - (overlapCount - 1) / 2) * Math.min(18, cellSize * 0.45) : 0;

    const cx = padLeft + rb.col * cellSize + cellSize / 2 + shiftX;
    const cy = padTop + rb.row * cellSize + cellSize / 2;
    const color = palette[idx % palette.length];
    const g = svgEl("g", { class: "anim-robot", "data-robot": rb.id });

    const label = rb.task ? `${rb.id}·${rb.task}` : rb.isCharging ? `${rb.id}⚡` : rb.id;
    const pillW = Math.max(26, label.length * 6.5 + 10);
    const pillH = 17;

    g.appendChild(
      svgEl("rect", {
        x: cx - pillW / 2,
        y: cy - pillH / 2 - (mode === "energy" ? 4 : 0),
        width: pillW,
        height: pillH,
        rx: 8,
        fill: color,
        stroke: "#FFFFFF",
        "stroke-width": 1.8,
      })
    );
    g.appendChild(
      svgEl(
        "text",
        {
          x: cx,
          y: cy + 3.5 - (mode === "energy" ? 4 : 0),
          "text-anchor": "middle",
          "font-size": 10,
          "font-weight": "700",
          fill: "#FFFFFF",
        },
        label
      )
    );

    // View 2: thanh pin nhỏ kèm con số (vàng hổ phách khi sạc, đỏ khi pin ≤ μ + 2)
    if (mode === "energy" && rb.battery !== null && typeof rb.battery === "number") {
      const bVal = Math.round(rb.battery);
      const bMax = Math.max(1, Number(rb.bMax || bVal || 1));
      const ratio = Math.max(0, Math.min(1, rb.battery / bMax));
      const barW = 30;
      const barH = 7;
      const bx = cx - barW / 2;
      const by = cy + 6;

      let fillColor = "#10B981";
      if (rb.isCharging) {
        fillColor = "#F59E0B";
      } else if (rb.battery <= rb.mu + 2) {
        fillColor = "#DC2626";
      }

      g.appendChild(
        svgEl("rect", {
          x: bx,
          y: by,
          width: barW,
          height: barH,
          rx: 2,
          fill: "#E2E8F0",
          stroke: "#0F172A",
          "stroke-width": 0.9,
        })
      );
      g.appendChild(
        svgEl("rect", {
          x: bx + 0.5,
          y: by + 0.5,
          width: Math.max(0, (barW - 1) * ratio),
          height: barH - 1,
          rx: 1.5,
          fill: fillColor,
        })
      );
      g.appendChild(
        svgEl(
          "text",
          {
            x: bx + barW + 3,
            y: by + 6.5,
            "font-size": 9,
            "font-weight": "700",
            fill: rb.battery <= rb.mu + 2 && !rb.isCharging ? "#DC2626" : "#0F172A",
            "font-family": "ui-monospace, monospace",
          },
          String(bVal)
        )
      );
    }

    overlay.appendChild(g);
  });
}

/**
 * Di chuyển thanh playhead dọc trên biểu đồ Gantt và biểu đồ pin theo phút ``minute``.
 */
export function updateChartPlayhead(container, minute) {
  if (!container) return;
  const svg = container.querySelector("svg");
  if (!svg || !svg.dataset.horizon) return;

  const padLeft = Number(svg.dataset.padLeft) || 0;
  const plotW = Number(svg.dataset.plotW) || 0;
  const horizon = Number(svg.dataset.horizon) || 1;
  const topY = Number(svg.dataset.playheadTop) || 0;
  const tipY = Number(svg.dataset.playheadTip) || 7;
  const clamped = Math.max(0, Math.min(horizon, Number(minute) || 0));
  const x = padLeft + (clamped / horizon) * plotW;

  const line = svg.querySelector(".anim-playhead-line");
  if (line) {
    line.setAttribute("x1", x.toFixed(1));
    line.setAttribute("x2", x.toFixed(1));
  }
  const cap = svg.querySelector(".anim-playhead-cap");
  if (cap) {
    cap.setAttribute(
      "points",
      `${(x - 5).toFixed(1)},${topY} ${(x + 5).toFixed(1)},${topY} ${x.toFixed(1)},${tipY}`
    );
  }
}
