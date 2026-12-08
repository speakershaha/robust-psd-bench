"use strict";

const studies = [
  {
    id: "m1", tab: "Geometry", title: "Round-1 burst geometry", dir: "pilot-01",
    extra: ["locked_model.json"],
    command: [
      "rpsd run configs/round01_pilot.json --output runs/showcase-m1",
      "rpsd plot runs/showcase-m1 --output runs/showcase-m1/geometry.png",
    ].join("\n"),
  },
  {
    id: "m2", tab: "Baselines", title: "Paired prior baselines", dir: "bench-v0.1",
    command: "rpsd bench configs/q1_baselines.yaml --output runs/showcase-m2 --plot runs/showcase-m2/baselines_comparison.png",
  },
  {
    id: "m3", tab: "Stress matrix", title: "Stress matrix and matched masks", dir: "stress-v0.3",
    command: "rpsd stress configs/m3_stress.yaml --output runs/showcase-m3 --plot-dir runs/showcase-m3",
  },
  {
    id: "m4", tab: "Hydrophones", title: "NOAA / Navy SanctSound hydrophones", dir: "real-v0.4",
    extra: ["provenance.json"],
    command: [
      "python scripts/fetch_real_data.py --manifest configs/real_data_manifest.yaml --out data/raw",
      "rpsd real configs/m4_real_semi_synth.yaml --data-dir data/raw --output runs/showcase-m4 --plot runs/showcase-m4/real_sensor_comparison.png",
    ].join("\n"),
  },
  {
    id: "m5", tab: "Coverage", title: "Short-record 95% interval coverage", dir: "q2-coverage-v0.5",
    command: "rpsd coverage configs/m5_q2_coverage.yaml --output runs/showcase-m5 --plot runs/showcase-m5/q2_ci_coverage.png",
  },
];

const methods = {
  mean: { label: "Mean Welch", color: "#0072b2" },
  median: { label: "Median Welch", color: "#bc4c00", dash: "7 4" },
  median_mean: { label: "FINDCHIRP (median_mean)", color: "#8d4b79", dash: "2 4" },
  schwock_oracle: { label: "Schwock Oracle", color: "#008060", dash: "10 4 2 4" },
  blind_mad: { label: "Blind MAD-Schwock", color: "#806300", dash: "4 3" },
  utosf: { label: "UTOSF", color: "#332288" },
  oracle_support: { label: "Schwock Support Oracle", color: "#475569", dash: "3 5" },
};
const core = Object.keys(methods).slice(0, 6);
const baseline = core.slice(0, 5);
const blind = ["median", "blind_mad", "utosf"];
const nominalTarget = 0.95;
const metricLabels = { mae: "MAE (dB)", signed: "Signed error (dB)" };
const byId = (id) => document.getElementById(id);
const number = (value, digits = 4) => Number.isFinite(value) ? value.toFixed(digits) : "—";
const tickLabel = (value) => String(Number(value.toPrecision(8)));
const interval = (bounds) => bounds ? "[" + bounds.map((value) => number(value)).join(", ") + "]" : "—";
const percent = (value, digits = 2) => number(value * 100, digits) + "%";
const average = (values) => values.reduce((sum, value) => sum + value, 0) / values.length;
const span = (values, digits = 4) => number(Math.min(...values), digits) + " to " + number(Math.max(...values), digits);
const wrap = (element) => typeof element === "string" || typeof element === "number"
  ? document.createTextNode(element)
  : element;

function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.append(...children.map(wrap));
  return node;
}

function svgEl(tag, attributes, label) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (label !== undefined) node.textContent = label;
  return node;
}

function button(text, action, attributes = {}) {
  const node = el("button", { type: "button", ...attributes }, text);
  node.addEventListener("click", action);
  return node;
}

function select(label, choices, initial, onChange) {
  const input = el("select", {}, ...choices.map(([value, text]) => el("option", { value }, text)));
  input.value = initial;
  input.addEventListener("change", () => onChange(input.value));
  return el("label", {}, label, input);
}

function checkbox(label, checked, onChange) {
  const input = el("input", { type: "checkbox" });
  input.checked = checked;
  input.addEventListener("change", () => onChange(input.checked));
  return el("label", {}, input, label);
}

function copyControl(command) {
  return button("Copy command", async (event) => {
    const control = event.currentTarget;
    try {
      await navigator.clipboard.writeText(command);
      control.textContent = "Copied";
      byId("clipboard-status").textContent = "Reproduction command copied.";
      setTimeout(() => { control.textContent = "Copy command"; }, 1800);
    } catch {
      const field = el("textarea", { "aria-label": "Reproduction command", rows: "3", readonly: "" });
      field.value = command;
      control.after(field);
      field.focus();
      field.select();
      field.addEventListener("blur", () => field.remove(), { once: true });
      byId("clipboard-status").textContent = "Command selected. Use your keyboard to copy it.";
    }
  }, { class: "copy" });
}

function table(title, columns, rows, rowAttributes = () => ({})) {
  const header = el("tr", {}, ...columns.map((value) => el("th", { scope: "col" }, value)));
  const body = rows.map(([label, ...cells], index) => el("tr", rowAttributes(index),
    el("th", { scope: "row" }, label), ...cells.map((value) => el("td", {}, value))));
  const grid = el("table", {}, el("caption", { class: "visually-hidden" }, title),
    el("thead", {}, header), el("tbody", {}, ...body));
  return el("div", { class: "table-scroll", tabindex: "0", role: "region", "aria-label": title }, grid);
}

function block(title, ...children) {
  return el("div", { class: "figure-block" }, el("h4", {}, title), ...children);
}

function disclosure(title, ...children) {
  return el("details", {}, el("summary", {}, title), ...children);
}

async function readJson(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(url + " returned HTTP " + response.status);
  return response.json();
}

async function readArchive() {
  const pilotPath = studies[0].dir + "/summary.json";
  let base = "./results/";
  let pilot;
  try {
    pilot = await readJson(base + pilotPath);
  } catch {
    base = "../results/";
    pilot = await readJson(base + pilotPath);
  }
  const data = await Promise.all(studies.map(async (study) => {
    const files = ["summary.json", "run.json", ...(study.extra || [])];
    const values = await Promise.all(files.map((file) =>
      study.id === "m1" && file === "summary.json" ? pilot : readJson(base + study.dir + "/" + file)));
    return { ...study, base: base + study.dir + "/", files, summary: values[0], run: values[1], extraData: values[2] };
  }));
  return data;
}

function archiveFigure(study, files, caption, open = false) {
  const image = el("img", { alt: files[0][1], loading: "lazy" });
  const figure = el("figure", {}, image, el("figcaption", {}, caption));
  const details = disclosure(files.length > 1 ? "Official archived figures" : "Official archived figure");
  const show = (index) => {
    image.alt = files[index][1];
    image.src = study.base + files[index][0];
  };
  let selected = "0";
  if (files.length > 1) {
    const options = files.map(([, label], i) => [String(i), label]);
    details.append(el("div", { class: "controls" }, select("Figure", options, selected, (index) => {
      selected = index;
      show(index);
    })));
  }
  details.append(figure);
  details.addEventListener("toggle", () => {
    if (details.open && !image.hasAttribute("src")) show(selected);
  });
  details.open = open;
  return details;
}

function plotSurface(container, width, height, label) {
  const svg = svgEl("svg", { viewBox: "0 0 " + width + " " + height, role: "group", "aria-label": label });
  const tooltip = el("div", { class: "tooltip", hidden: "", "aria-hidden": "true" });
  const plot = el("div", { class: "plot" }, svg, tooltip);
  container.append(plot);
  return { svg, tooltip, plot };
}

function tooltipTarget(target, surface, label, x, y, onEnter, onLeave) {
  const { plot, tooltip } = surface;
  target.setAttribute("tabindex", "0");
  target.setAttribute("aria-label", label.replaceAll("\n", ", "));
  function show() {
    tooltip.textContent = label;
    tooltip.hidden = false;
    const left = Math.max(0, Math.min(x + 9, plot.clientWidth - tooltip.offsetWidth));
    const top = Math.max(0, y - tooltip.offsetHeight - 9);
    tooltip.style.left = left + "px";
    tooltip.style.top = top + "px";
    onEnter?.();
  }
  function hide() {
    tooltip.hidden = true;
    onLeave?.();
  }
  target.addEventListener("pointerenter", show);
  target.addEventListener("pointerleave", () => {
    if (document.activeElement !== target) hide();
  });
  target.addEventListener("focus", show);
  target.addEventListener("blur", hide);
  target.addEventListener("click", show);
  target.addEventListener("keydown", (event) => {
    if (event.key === "Escape") hide();
  });
}

function line(svg, x1, y1, x2, y2, attrs = {}) {
  svg.append(svgEl("line", { x1, y1, x2, y2, ...attrs }));
}

function plotText(svg, x, y, content, attrs = {}) {
  svg.append(svgEl("text", { x, y, ...attrs }, content));
}

function plotPath(svg, points, attrs) {
  svg.append(svgEl("path", { d: "M" + points.map(([x, y]) => x + "," + y).join(" L"), ...attrs }));
}

function axisRange(values) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const raw = (max - min || 1) / 5;
  const order = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].find((candidate) => candidate >= raw / order) * order;
  const first = Math.floor(min / step);
  const last = Math.max(first + 1, Math.ceil(max / step));
  return Array.from({ length: last - first + 1 }, (_, i) => (i + first) * step);
}

function chart(container, options, enabled = new Map()) {
  container.replaceChildren();
  const { series, categories, yLabel, xLabel, title, reference = 0, axisFormat = tickLabel,
    pointFormat = number, kind = "line", onPoint } = options;
  const legend = el("div", { class: "legend", role: "group", "aria-label": title + " series" });
  const canvas = el("div");
  for (const item of series) {
    if (!enabled.has(item.key)) enabled.set(item.key, true);
    const control = button(item.label, () => {
      enabled.set(item.key, !enabled.get(item.key));
      control.setAttribute("aria-pressed", enabled.get(item.key));
      draw();
    }, { "aria-pressed": enabled.get(item.key) });
    control.prepend(el("span", {
      class: item.dash ? "swatch dashed" : "swatch", style: "--series: " + item.color, "aria-hidden": "true",
    }));
    legend.append(control);
  }
  container.append(legend, canvas);
  let moveGuide = () => {};
  function draw() {
    canvas.replaceChildren();
    const visible = series.filter((item) => enabled.get(item.key));
    const values = series.flatMap((item) => item.points.flatMap((point) => [point.value, ...(point.ci || [])]));
    const domain = options.ticks || axisRange([...values, reference]);
    const width = Math.max(240, Math.round(canvas.clientWidth));
    const height = width < 500 ? 285 : 330;
    const left = 55, right = width - 17, top = 24, bottom = height - 52;
    const x = (i) => left + (i + 0.5) * (right - left) / categories.length;
    const y = (value) => bottom - (value - domain[0]) * (bottom - top) / (domain.at(-1) - domain[0]);
    const surface = plotSurface(canvas, width, height, title);
    const { svg } = surface;

    for (const tick of domain) {
      line(svg, left, y(tick), right, y(tick), { class: "gridline" });
      plotText(svg, left - 7, y(tick) + 4, axisFormat(tick), { "text-anchor": "end" });
    }
    line(svg, left, y(reference), right, y(reference), { class: "reference" });
    if (options.referenceLabel) {
      plotText(svg, right - 3, y(reference) - 7, options.referenceLabel, { "text-anchor": "end" });
    }
    categories.forEach((label, i) => plotText(svg, x(i), bottom + 17, label, { "text-anchor": "middle" }));
    plotText(svg, (left + right) / 2, height - 8, xLabel, { class: "axis-label", "text-anchor": "middle" });
    plotText(svg, 12, (top + bottom) / 2, yLabel, {
      class: "axis-label", "text-anchor": "middle", transform: "rotate(-90 12 " + (top + bottom) / 2 + ")",
    });
    const guide = svgEl("line", { class: "guide", y1: top, y2: bottom });
    svg.append(guide);
    moveGuide = (index) => {
      guide.style.display = index === undefined ? "none" : "";
      if (index === undefined) return;
      guide.setAttribute("x1", x(index));
      guide.setAttribute("x2", x(index));
    };
    moveGuide(options.highlight);

    for (const item of visible) {
      if (kind === "line" && item.points.every((point) => point.ci)) {
        const upper = item.points.map((point, i) => [x(i), y(point.ci[1])]);
        const lower = item.points.map((point, i) => [x(i), y(point.ci[0])]).reverse();
        plotPath(svg, [...upper, ...lower], { fill: item.color, "fill-opacity": 0.17 });
      }
      if (kind === "line") {
        plotPath(svg, item.points.map((point, i) => [x(i), y(point.value)]), {
          fill: "none", stroke: item.color, "stroke-width": 2, "stroke-dasharray": item.dash || "none",
        });
      }
    }
    for (const [seriesIndex, item] of visible.entries()) {
      item.points.forEach((point, i) => {
        const offset = kind !== "line" ? (seriesIndex - (visible.length - 1) / 2) * 13 : 0;
        const px = x(i) + offset;
        const py = y(point.value);
        if (kind === "interval") {
          const [low, high] = point.ci.map(y);
          const ink = { stroke: item.color, "stroke-width": 2 };
          line(svg, px, low, px, high, ink);
          line(svg, px - 4, low, px + 4, low, ink);
          line(svg, px - 4, high, px + 4, high, ink);
        }
        const marker = svgEl("circle", {
          cx: px, cy: py, r: 5, fill: item.color, stroke: "#fffefa", "stroke-width": 1.5, class: "marker",
        });
        const label = [xLabel + " " + categories[i], item.label, yLabel + " " + pointFormat(point.value)];
        if (point.ci) label.push("95% CI " + interval(point.ci));
        if (point.note) label.push(point.note);
        svg.append(marker);
        tooltipTarget(marker, surface, label.join("\n"), px, py,
          () => { moveGuide(i); onPoint?.(i); },
          () => { moveGuide(options.highlight); onPoint?.(options.highlight); });
      });
    }
    if (!visible.length) {
      plotText(svg, (left + right) / 2, (top + bottom) / 2, "Select a series to show its data", { "text-anchor": "middle" });
    }
  }
  draw();
  resizable.set(container, draw);
  return (index) => moveGuide(index);
}

const resizable = new Map();
let resizeTimer;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    for (const [container, draw] of resizable) if (container.clientWidth) draw();
  }, 120);
});

function seriesFor(keys, points, overrides = {}) {
  return keys.map((key) => ({ key, ...methods[key], ...overrides[key], points: points(key) }));
}

function metricSelect(onChange) {
  return select("Error metric", Object.entries(metricLabels), "mae", onChange);
}

function pilotPanel(panel, study) {
  const { summary, extraData: model } = study;
  const graph = el("div", { class: "chart" });
  const enabled = new Map();
  function draw(metric) {
    chart(graph, {
      title: "Round-1 geometry by burst length",
      categories: summary.test_conditions.map((row) => row.length),
      series: seriesFor(["mean", "median"], (key) => summary.test_conditions.map((row) => ({
        value: row[key + "_" + metric + "_db"],
      }))),
      xLabel: "Burst length (samples)", yLabel: metricLabels[metric],
    }, enabled);
  }
  panel.append(
    el("p", {}, "Burst length changes while sample duty and injected energy are held fixed within each record. Zero marks the clean control."),
    el("p", { class: "callout" }, "Median Welch, one-sample minus 256-sample bursts: ",
      el("strong", { class: "tabular" }, number(summary.paired_gap_db) + " dB"),
      " (95% paired record-bootstrap CI " + interval(summary.paired_bootstrap_95_db) + "). The locked occupancy diagnostic reduced prediction MAE on unseen lengths by ",
      el("strong", { class: "tabular" }, number(summary.unseen_gain_db) + " dB"), "."),
    el("div", { class: "controls" }, metricSelect(draw)),
    graph,
    disclosure("Locked occupancy model",
      table("Locked occupancy model", ["Selected feature", "Taper threshold", "Intercept", "Slope", "Validation MAE (dB)"], [[
        model.selected.key, number(model.selected.threshold), number(model.selected.intercept),
        number(model.selected.slope), number(model.selected.validation_mae_db),
      ]]),
      el("p", {}, "Unseen-length prediction MAE: duty only " + number(summary.unseen_baseline_mae_db)
        + " dB, locked diagnostic " + number(summary.unseen_diagnostic_mae_db) + " dB.")),
    archiveFigure(study, [["geometry.png", "Round-1 geometry and held-out occupancy diagnostic"]],
      "Official Round-1 geometry and diagnostic figure."));
  draw("mae");
}

function baselinePanel(panel, study) {
  const { summary } = study;
  const rows = summary.test_conditions;
  const keyIndex = rows.findIndex((row) => row.length === 16);
  const keyRow = rows[keyIndex];
  const categories = rows.map((row) => row.length);
  const errorGraph = el("div", { class: "chart" });
  const occupancyGraph = el("div", { class: "chart" });
  const errorEnabled = new Map();
  const ciControl = checkbox("Show 95% MAE bootstrap bands", true, (checked) => {
    showCI = checked;
    drawErrors();
  });
  let metric = "mae";
  let showCI = true;
  let errorGuide;
  let occupancyGuide;
  const columns = ["Burst length", "Estimator", "MAE (dB)", "Signed error (dB)", "MAE 95% CI",
    "Δ vs median 95% CI (dB)", "Saturated fraction"];
  const formatRows = (conditions) => conditions.flatMap((row) => baseline.map((key) => [
    row.length ?? "Overall", methods[key].label, number(row[key + "_mae_db"]), number(row[key + "_signed_db"]),
    interval(row[key + "_ci95_db"]), interval(row[key + "_minus_median_ci95_db"]), number(row[key + "_saturated"]),
  ]));
  const fullTable = table("Baseline estimator results", columns, formatRows([...rows, summary.overall]), (index) =>
    ({ "data-length-index": Math.floor(index / baseline.length) }));
  const occupancyTable = table("Baseline occupancy results", ["Burst length", "p_win", "p̂", "Absolute occupancy error"],
    [...rows, summary.overall].map((row) => [
      row.length ?? "Overall", number(row.p_win), number(row.p_hat), number(row.p_hat_mae),
    ]), (index) => ({ "data-length-index": index }));
  function link(index) {
    errorGuide?.(index);
    occupancyGuide?.(index);
    for (const row of panel.querySelectorAll("[data-length-index]")) {
      row.classList.toggle("is-active", Number(row.dataset.lengthIndex) === index);
    }
  }
  function drawErrors() {
    ciControl.querySelector("input").disabled = metric === "signed";
    errorGuide = chart(errorGraph, {
      title: "Paired baseline error by burst length", categories, highlight: keyIndex, onPoint: link,
      series: seriesFor(baseline, (key) => rows.map((row) => ({
        value: row[key + "_" + metric + "_db"],
        ci: metric === "mae" && showCI ? row[key + "_ci95_db"] : undefined,
      }))),
      xLabel: "Burst length (samples)", yLabel: metricLabels[metric],
    }, errorEnabled);
    link(keyIndex);
  }
  panel.append(
    el("p", {}, "Five estimators share records and injected payloads. The support oracle counts every frame touched by the injection."),
    el("p", { class: "callout" }, "At L = " + keyRow.length + ", band MAE is ",
      el("strong", { class: "tabular" }, number(keyRow.blind_mad_mae_db) + " dB"),
      " for Blind MAD, " + number(keyRow.median_mae_db) + " dB for Median Welch, and "
      + number(keyRow.schwock_oracle_mae_db) + " dB for the support oracle."),
    el("div", { class: "controls" }, metricSelect((value) => { metric = value; drawErrors(); }), ciControl),
    el("p", { class: "muted" }, "Bootstrap bands apply to MAE. Hover or focus a point to highlight the same length across both charts and the tables."),
    errorGraph,
    block("Window occupancy", el("p", { class: "muted" }, "p̂ is the estimated flagged-frame fraction. p_win is the true support fraction."), occupancyGraph),
    disclosure("Complete baseline and occupancy tables", fullTable, occupancyTable),
    archiveFigure(study, [["baselines_comparison.png", "Six-panel paired baseline and window occupancy comparison"]],
      "Official baseline comparison and window-occupancy figure."));
  occupancyGuide = chart(occupancyGraph, {
    title: "Estimated and true occupancy", categories, highlight: keyIndex, onPoint: link,
    series: [
      { key: "hat", label: "p̂ · MAD estimate", color: methods.mean.color, points: rows.map((row) => ({ value: row.p_hat })) },
      { key: "win", label: "p_win · true support", color: methods.median.color, dash: "7 4", points: rows.map((row) => ({ value: row.p_win })) },
    ],
    xLabel: "Burst length (samples)", yLabel: "Frame fraction",
  });
  drawErrors();
}

const phaseModes = {
  blind_mad_minus_median: "Blind MAD − Median",
  utosf_minus_median: "UTOSF − Median",
  occupancy: "p̂ vs p_energy",
};

function heatmap(container, cells, mode) {
  const duties = [...new Set(cells.map((cell) => cell.duty))].sort((a, b) => a - b);
  const strengths = [...new Set(cells.map((cell) => cell.inr_rms))].sort((a, b) => a - b);
  const occupancy = mode === "occupancy";
  const valueOf = (cell) => occupancy ? cell.p_hat - cell.p_energy : cell[mode];
  const largest = Math.max(...cells.map((cell) => Math.abs(valueOf(cell)))) || 1;
  function draw() {
    container.replaceChildren();
    const width = Math.max(240, Math.round(container.clientWidth));
    const height = 277;
    const left = 60, top = 25;
    const cellWidth = (width - left - 10) / strengths.length;
    const cellHeight = (height - top - 41) / duties.length;
    const surface = plotSurface(container, width, height, "Duty versus INR: " + phaseModes[mode]);
    const { svg } = surface;
    const cellX = (i) => left + i * cellWidth;
    const cellY = (i) => top + i * cellHeight;
    strengths.forEach((inr, i) => plotText(svg, cellX(i) + cellWidth / 2, height - 22,
      number(20 * Math.log10(inr), 1), { "text-anchor": "middle" }));
    duties.forEach((duty, i) => plotText(svg, left - 7, cellY(i) + cellHeight / 2 + 4,
      percent(duty, 2), { "text-anchor": "end" }));
    plotText(svg, left, 15, "Duty", { class: "axis-label", "text-anchor": "end" });
    plotText(svg, (width + left) / 2, height - 2, "Active RMS INR (dB)",
      { class: "axis-label", "text-anchor": "middle" });
    for (const cell of cells) {
      const x = cellX(strengths.indexOf(cell.inr_rms));
      const y = cellY(duties.indexOf(cell.duty));
      const value = valueOf(cell);
      const fill = value < 0 ? "#0072b2" : "#bc4c00";
      const opacity = 0.08 + 0.86 * Math.abs(value) / largest;
      const color = opacity > 0.78 ? "#fff" : "#202c31";
      const group = svgEl("g", { class: "marker" });
      group.append(svgEl("rect", {
        x, y, width: cellWidth - 3, height: cellHeight - 3, rx: 3, fill, "fill-opacity": opacity,
      }));
      const label = occupancy ? [number(cell.p_hat, 2), number(cell.p_energy, 2)] : [number(value, 2)];
      label.forEach((text, i) => group.append(svgEl("text", {
        x: x + cellWidth / 2, y: y + cellHeight / 2 + (i - (label.length - 1) / 2) * 14 + 3,
        style: "fill:" + color, "text-anchor": "middle", "pointer-events": "none",
      }, text)));
      svg.append(group);
      const details = [
        "Duty " + percent(cell.duty, 5) + " · RMS INR " + cell.inr_rms,
        "Median / MAD / UTOSF MAE " + [cell.median, cell.blind_mad, cell.utosf].map((v) => number(v)).join(" / ") + " dB",
        "Signed error " + [cell.median_signed, cell.blind_mad_signed, cell.utosf_signed].map((v) => number(v)).join(" / ") + " dB",
        "MAD − Median " + number(cell.blind_mad_minus_median) + " dB",
        "UTOSF − Median " + number(cell.utosf_minus_median) + " dB",
        "p̂ " + number(cell.p_hat) + " · p_energy " + number(cell.p_energy) + " · p_support " + number(cell.p_support),
      ];
      tooltipTarget(group, surface, details.join("\n"), x + cellWidth / 2, y + cellHeight / 2);
    }
  }
  draw();
  resizable.set(container, draw);
}

function stressPanel(panel, study) {
  const { summary, run } = study;
  const matrixGraph = el("div", { class: "chart" });
  const matrixTable = el("div");
  const phaseGraph = el("div", { class: "chart" });
  const phaseNote = el("p", { class: "muted" });
  const matched = el("div", { class: "chart" });
  const enabled = new Map();
  let [background] = run.config.backgrounds;
  let [arrival] = run.config.arrivals;
  let metric = "mae";
  let support = false;
  const overrides = { schwock_oracle: { label: "Schwock Energy Oracle" } };
  function drawMatrix() {
    const selection = summary.matrix[background + "_" + arrival];
    const lengths = Object.keys(selection.lengths);
    const keys = support ? [...core, "oracle_support"] : core;
    chart(matrixGraph, {
      title: "Stress matrix by burst length", categories: lengths,
      series: seriesFor(keys, (key) => lengths.map((length) => ({
        value: selection.lengths[length][key + (metric === "signed" ? "_signed" : "")],
      })), overrides),
      xLabel: "Burst length (samples)", yLabel: metricLabels[metric],
    }, enabled);
    matrixTable.replaceChildren(table("Overall stress matrix errors", ["Estimator", "MAE (dB)", "95% MAE CI (dB)", "Signed error (dB)"],
      keys.map((key) => [
        (overrides[key] || methods[key]).label, number(selection.overall[key]), interval(selection.overall_ci95[key]),
        number(selection.overall[key + "_signed"]),
      ])));
  }
  function drawPhase(mode) {
    phaseNote.textContent = mode === "occupancy"
      ? "Each cell shows p̂ above p_energy. Blue indicates p̂ below the energy-defined fraction. Orange indicates p̂ above it."
      : "Each cell shows the change in MAE (dB) from Median Welch. Blue indicates lower error and orange indicates higher error.";
    heatmap(phaseGraph, summary.phase, mode);
  }
  const masks = Object.entries(summary.paired);
  const maskLabel = ([frames, row]) => frames + "/" + Math.round(Number(frames) / row.p_support);
  panel.append(
    el("p", {}, "Vary the background and burst arrival process. The energy oracle counts frames crossing the configured tapered-power threshold."),
    el("div", { class: "controls" },
      select("Background", run.config.backgrounds.map((key) => [key, key]), background, (value) => { background = value; drawMatrix(); }),
      select("Arrival process", run.config.arrivals.map((key) => [key, key]), arrival, (value) => { arrival = value; drawMatrix(); }),
      metricSelect((value) => { metric = value; drawMatrix(); }),
      checkbox("Overlay support oracle", support, (checked) => { support = checked; drawMatrix(); })),
    matrixGraph,
    block("Overall errors", el("p", { class: "muted" }, "Intervals are recorded for the six primary estimators."), matrixTable),
    block("Duty × INR failure phase",
      el("div", { class: "controls" }, select("Cell metric", Object.entries(phaseModes), "blind_mad_minus_median", drawPhase)),
      phaseNote, phaseGraph),
    block("Matched-mask control",
      el("p", {}, "Each pair shares the exact support mask, payload energy, and active sample count. Negative differences indicate lower MAE with concentrated placement."),
      matched,
      table("Matched-mask paired differences", ["Mask", "Estimator", "Concentrated (dB)", "Dispersed (dB)", "Δ MAE (dB)", "95% paired CI"],
        masks.flatMap((mask) => blind.map((key) => {
          const result = mask[1][key];
          return [maskLabel(mask), methods[key].label, number(result.concentrated), number(result.dispersed),
            number(result.gap), interval(result.ci95)];
        })))),
    archiveFigure(study, [
      ["stress_backgrounds.png", "Stress errors across backgrounds and arrival processes"],
      ["failure_mode_heatmap.png", "Duty by INR failure-mode heatmaps"],
      ["matched_pwin_control.png", "Matched-mask paired differences and intervals"],
    ], "Figures archived with the stress experiment."));
  drawMatrix();
  drawPhase("blind_mad_minus_median");
  chart(matched, {
    title: "Matched-mask concentrated minus dispersed", kind: "interval", categories: masks.map(maskLabel),
    series: seriesFor(blind, (key) => masks.map(([, row]) => ({
      value: row[key].gap, ci: row[key].ci95,
      note: "Concentrated " + number(row[key].concentrated) + " dB · dispersed " + number(row[key].dispersed) + " dB",
    }))),
    xLabel: "Contaminated frames", yLabel: "Δ MAE (dB)",
  });
}

function driftBars(container, pairs, station) {
  function draw() {
    container.replaceChildren();
    const width = Math.max(240, Math.round(container.clientWidth));
    const height = 155;
    const left = 51, right = width - 9, top = 14, bottom = 112;
    const ticks = axisRange([0, ...pairs.map((pair) => pair.natural_drift_db)]);
    const y = (value) => bottom - value * (bottom - top) / ticks.at(-1);
    const step = (right - left) / pairs.length;
    const surface = plotSurface(container, width, height, station + " natural drift by segment pair");
    for (const tick of ticks) {
      line(surface.svg, left, y(tick), right, y(tick), { class: "gridline" });
      plotText(surface.svg, left - 6, y(tick) + 4, tickLabel(tick), { "text-anchor": "end" });
    }
    plotText(surface.svg, 13, 64, "Drift (dB)", {
      class: "axis-label", "text-anchor": "middle", transform: "rotate(-90 13 64)",
    });
    plotText(surface.svg, (left + right) / 2, height - 8, "Segment pairs in recording order", {
      class: "axis-label", "text-anchor": "middle",
    });
    pairs.forEach((pair, index) => {
      const x = left + step * index;
      const py = y(pair.natural_drift_db);
      const bar = svgEl("rect", {
        x, y: py, width: step * 0.82, height: bottom - py, fill: methods.mean.color, class: "marker",
      });
      surface.svg.append(bar);
      tooltipTarget(bar, surface, [
        "Pair " + (index + 1) + " · start sample " + pair.start_sample,
        "Natural drift " + number(pair.natural_drift_db) + " dB",
        "Background in-band RMS " + number(pair.background_band_rms),
      ].join("\n"), x + step / 2, py);
    });
  }
  draw();
  resizable.set(container, draw);
}

function stationBrowser(provenance) {
  const { manifest, pairs, recording_screens: screens } = provenance;
  const stations = [...new Set(manifest.recordings.map((recording) => recording.station_or_site))];
  const grouped = stations.map((station) => ({
    station,
    recordings: manifest.recordings.filter((recording) => recording.station_or_site === station),
    pairs: pairs.filter((pair) => pair.station === station),
  }));
  const allInr = (rows) => rows.flatMap((pair) => Object.values(pair.injection).map((item) => item.whole_record_inband_inr_db));
  const summary = table("SanctSound station provenance", [
    "Site", "Sample rate", "License", "SHA-256 prefix", "Segment pairs", "Drift mean (dB)",
    "Drift min–max (dB)", "Mean in-band RMS", "Mean whole-record INR (dB)",
  ], grouped.map(({ station, recordings, pairs: sitePairs }) => {
    const drift = sitePairs.map((pair) => pair.natural_drift_db);
    return [
      station, recordings.map((row) => row.fs_hz / 1000 + " kHz").join(", "),
      recordings.map((row) => row.license).join(", "),
      el("code", {}, recordings.map((row) => row.sha256.slice(0, 12)).join(", ")),
      sitePairs.length, number(average(drift)), span(drift), number(average(sitePairs.map((pair) => pair.background_band_rms))),
      number(average(allInr(sitePairs))),
    ];
  }));
  const stationNav = el("div", { class: "stations", role: "group", "aria-label": "Filter by station" });
  const detail = el("div", { id: "station-detail" });
  const graph = el("div", { class: "chart" });
  for (const group of grouped) {
    stationNav.append(button(group.station, () => show(group), {
      "aria-pressed": "false", "aria-controls": detail.id,
    }));
  }
  function show({ station, recordings, pairs: sitePairs }) {
    for (const control of stationNav.children) control.setAttribute("aria-pressed", control.textContent === station);
    detail.replaceChildren(
      el("h4", {}, station + " recording and segment pairs"),
      ...recordings.map((row) => {
        const screen = screens[row.id];
        return disclosure("Recording metadata · " + row.id,
          el("p", {}, row.attribution),
          el("p", {}, row.fs_hz + " Hz · " + row.format.toUpperCase() + " · " + row.bytes + " bytes · " + row.license
            + " · session " + row.session_group),
          el("p", {}, "SHA-256 ", el("code", { class: "hash" }, row.sha256)),
          el("p", {}, screen.accepted_pairs + " accepted pairs · " + screen.skipped_flat_pairs.length
            + " flat pairs skipped · " + screen.trailing_samples + " trailing samples"),
          el("p", {}, el("a", { href: row.url }, "Original recording")));
      }),
      graph,
      disclosure("All segment-pair metadata",
        table(station + " segment-pair metadata", ["Start sample", "Session", "Natural drift (dB)", "Background in-band RMS",
          "Whole-record INR by injected length (dB)"], sitePairs.map((pair) => [
          pair.start_sample, pair.session_group, number(pair.natural_drift_db), number(pair.background_band_rms),
          Object.entries(pair.injection).map(([length, value]) =>
            "L=" + length + " " + number(value.whole_record_inband_inr_db, 3)).join(" · "),
        ]))));
    driftBars(graph, sitePairs, station);
  }
  const browser = block("Browse the source recordings",
    el("p", {}, grouped.length + " stations supply " + pairs.length + " measured segment pairs. The table averages whole-record INR across available injected lengths and segment pairs within each station."),
    el("p", {}, el("a", { href: manifest.license_evidence }, "NOAA archive and license")),
    summary, stationNav, detail);
  return { browser, initialize: () => show(grouped[0]) };
}

function realPanel(panel, study) {
  const { summary, extraData } = study;
  const graph = el("div", { class: "chart" });
  const estimates = el("div");
  const enabled = new Map();
  const { browser, initialize } = stationBrowser(extraData);
  let showCI = true;
  let reference = "paired";
  const refs = [["paired", "Paired Reference"], ["adjacent", "Adjacent Reference"]];
  function draw() {
    const { overall, lengths } = summary[reference];
    const categories = Object.keys(lengths);
    chart(graph, {
      title: "Hydrophone error against " + reference + " reference", categories,
      series: seriesFor(core, (key) => categories.map((length) => ({
        value: lengths[length][key].mae_db, ci: showCI ? lengths[length][key].ci95 : undefined,
      }))),
      xLabel: "Burst length (samples)", yLabel: "MAE (dB)",
    }, enabled);
    estimates.replaceChildren(table("Overall hydrophone errors and differences", [
      "Estimator", "MAE (dB)", "95% site bootstrap CI", "Δ vs Median Welch (dB)", "95% paired Δ CI",
    ], core.map((key) => {
      const row = overall[key];
      const delta = overall[key + "_minus_median"];
      return [methods[key].label, number(row.mae_db), interval(row.ci95),
        number(delta?.delta_db ?? row.mae_db - overall.median.mae_db), interval(delta?.ci95)];
    }), (index) => ({ class: core[index] === "utosf" ? "is-key" : "" })),
    disclosure("Per-length MAE and paired differences",
      table("Per-length hydrophone errors and differences", [
        "Burst length", "Estimator", "MAE (dB)", "95% site bootstrap CI", "Δ vs Median Welch (dB)", "95% paired Δ CI",
      ], categories.flatMap((length) => core.map((key) => {
        const row = lengths[length];
        const delta = row[key + "_minus_median"];
        return [length, methods[key].label, number(row[key].mae_db), interval(row[key].ci95),
          number(delta?.delta_db ?? row[key].mae_db - row.median.mae_db), interval(delta?.ci95)];
      })))));
  }
  panel.append(
    el("p", {}, "Synthetic bursts are injected into measured hydrophone backgrounds. The paired reference uses the same segment before injection. The adjacent reference uses the next measured segment."),
    el("p", { class: "callout" }, "UTOSF overall MAE: ",
      el("strong", { class: "tabular" }, number(summary.paired.overall.utosf.mae_db) + " dB paired / "
        + number(summary.adjacent.overall.utosf.mae_db) + " dB adjacent"),
      ". Mean natural drift across segment pairs is " + number(summary.natural_drift_db) + " dB."),
    el("div", { class: "controls" }, select("Reference", refs, reference, (value) => { reference = value; draw(); }),
      checkbox("Show 95% station bootstrap bands", showCI, (checked) => { showCI = checked; draw(); })),
    graph,
    block("Estimator comparison",
      el("p", { class: "muted" }, "Differences are estimator MAE minus Median Welch MAE. The archive reports paired difference intervals for Blind MAD and UTOSF."),
      estimates),
    browser,
    archiveFigure(study, [["real_sensor_comparison.png", "Hydrophone errors by burst length and relative gain by station"]],
      "The per-station relative-gain subplot is the original archived visualization. The station browser summarizes recording provenance and observed drift.", true));
  draw();
  initialize();
}

const coverageMethods = [
  { key: "nominal", label: "Nominal", color: methods.mean.color },
  { key: "equivalent_dof", label: "Equivalent DoF", color: methods.median.color },
  { key: "empirical_calibrated", label: "Empirical Calibrated", color: methods.schwock_oracle.color },
];

function coveragePanel(panel, study) {
  const { summary } = study;
  const graph = el("div", { class: "chart" });
  const results = el("div");
  const context = el("p", { class: "callout" });
  const experiment = Object.keys(summary);
  let process = "ar2_r095";
  let band = "peak";
  let target = "conv";
  const bands = [["peak", "Peak " + summary[process].peak_hz + " Hz"],
    ["flat", "Flat " + Math.min(...summary[process].flat_hz) + "–" + Math.max(...summary[process].flat_hz) + " Hz"]];
  const enabled = new Map();
  function draw() {
    const row = summary[process];
    const overlap = Object.entries(row.overlaps);
    const series = coverageMethods.map((method) => ({
      ...method,
      points: overlap.map(([, result]) => {
        const stats = result[method.key][band];
        return { value: stats[target], note: "Median width " + number(stats.median_width_db, 3) + " dB" };
      }),
    }));
    const observed = series.flatMap((item) => item.points.map((point) => point.value));
    const first = Math.floor(Math.min(0.85, ...observed) * 20);
    const ticks = Array.from({ length: 21 - first }, (_, i) => (i + first) / 20);
    chart(graph, {
      title: "Observed 95% confidence interval coverage", kind: "points", series,
      categories: overlap.map(([key]) => key + "%"), xLabel: "Frame overlap", yLabel: "Observed coverage",
      ticks, reference: nominalTarget, referenceLabel: "95% target",
      axisFormat: (value) => percent(value, 0), pointFormat: (value) => percent(value, 4),
    }, enabled);
    const [highestOverlap, highestResult] = overlap.at(-1);
    context.replaceChildren("At " + highestOverlap + "% overlap, ",
      el("strong", { class: "tabular" }, highestResult.k + " → " + number(highestResult.k_eff, 3)),
      " frames counting overlap dependence. The convolved peak is " + number(row.peak_smoothing_db, 3)
      + " dB relative to the true spectrum.");
    results.replaceChildren(table("Observed coverage and median interval width", [
      "Overlap", "K → K_eff", "Method", "Coverage", "Median interval width (dB)",
    ], overlap.flatMap(([key, result]) => coverageMethods.map((method) => [
      key + "%", result.k + " → " + number(result.k_eff, 3), method.label,
      percent(result[method.key][band][target], 4), number(result[method.key][band].median_width_db, 3),
    ]))));
  }
  panel.append(
    el("p", {}, "Each method constructs pointwise intervals for short Gaussian records. Coverage uses the same interval endpoints for the Hann-convolved and true targets. Flat-band coverage averages the per-bin hit rates."),
    context,
    el("div", { class: "controls" },
      select("Process", experiment.map((key) => [key, key]), process, (value) => { process = value; draw(); }),
      select("Frequency band", bands, band, (value) => { band = value; draw(); }),
      select("Target", [["conv", "Convolved"], ["true", "True"]], target, (value) => { target = value; draw(); })),
    graph, results,
    archiveFigure(study, [["q2_ci_coverage.png", "Pointwise peak coverage under both target definitions"]],
      "Official overlap and interval coverage figure."));
  draw();
}

function finding(study) {
  const data = study.summary;
  if (study.id === "m1") {
    return {
      value: number(data.paired_gap_db) + " dB",
      text: "Median Welch MAE gap, single-sample versus long bursts. Paired 95% CI " + interval(data.paired_bootstrap_95_db) + " dB.",
      fields: "paired_gap_db, paired_bootstrap_95_db",
    };
  }
  if (study.id === "m2") {
    const row = data.test_conditions.find((condition) => condition.length === 16);
    return {
      value: number(row.blind_mad_mae_db) + " dB",
      text: "Blind MAD MAE at L = " + row.length + ", versus " + number(row.median_mae_db) + " dB for Median Welch.",
      fields: "test_conditions[length=16].{blind_mad,median}_mae_db",
    };
  }
  if (study.id === "m3") {
    const row = data.paired["16"];
    return {
      value: number(row.median.gap) + " dB",
      text: "Concentrated minus dispersed Median Welch MAE at " + percent(row.p_support) + " frame occupancy.",
      fields: "paired.16.{median.gap,p_support}",
    };
  }
  if (study.id === "m4") {
    return {
      value: number(data.paired.overall.utosf.mae_db) + " dB",
      text: "UTOSF paired-reference MAE, with " + number(data.adjacent.overall.utosf.mae_db) + " dB against the adjacent reference.",
      fields: "{paired,adjacent}.overall.utosf.mae_db",
    };
  }
  const row = data.ar2_r095.overlaps["75"];
  return {
    value: percent(row.nominal.peak.conv) + " → " + percent(row.equivalent_dof.peak.conv),
    text: "Convolved peak coverage from nominal to equivalent DoF for the narrow resonance at 75% overlap.",
    fields: "ar2_r095.overlaps.75.{nominal,equivalent_dof}.peak.conv",
  };
}

function fingerprint(run) {
  const config = run.config || {};
  const seeds = {
    ...(run.bootstrap_seed === undefined ? {} : { bootstrap: run.bootstrap_seed }),
    ...(config.bootstrap_seed === undefined ? {} : { bootstrap: config.bootstrap_seed }),
    ...(config.seed === undefined ? {} : { experiment: config.seed }),
    ...config.seeds,
  };
  for (const split of ["train", "validation", "test"]) {
    if (config[split]?.start !== undefined) seeds[split + " start"] = config[split].start;
  }
  return [
    "Python " + run.python, "NumPy " + run.numpy, "SciPy " + run.scipy,
    "Seeds " + Object.entries(seeds).map(([label, seed]) => label + " " + seed).join(", "),
  ].join(" · ");
}

function commandBlock(title, command, ...context) {
  return el("article", { class: "run" }, el("h3", {}, title), ...context,
    el("pre", {}, el("code", {}, command)), copyControl(command));
}

function setup(data) {
  const renderers = [pilotPanel, baselinePanel, stressPanel, realPanel, coveragePanel];
  const tabs = byId("tabs");
  const panels = byId("panels");
  const chosen = data.findIndex((study) => location.hash === "#" + study.id);
  const built = new Set();
  function activate(index, { focus = false, reveal = false, updateUrl = true } = {}) {
    const study = data[index];
    for (const [i, tab] of Array.from(tabs.children).entries()) {
      tab.setAttribute("aria-selected", i === index);
      tab.tabIndex = i === index ? 0 : -1;
      panels.children[i].hidden = i !== index;
    }
    const panel = panels.children[index];
    if (!built.has(index)) {
      renderers[index](panel, study);
      built.add(index);
    } else {
      for (const [container, draw] of resizable) if (panel.contains(container)) draw();
    }
    if (updateUrl) history.replaceState(null, "", "#" + study.id);
    if (focus) tabs.children[index].focus({ preventScroll: true });
    if (reveal) byId("explore").scrollIntoView();
  }

  for (const [index, study] of data.entries()) {
    const short = study.id.toUpperCase();
    const tab = button(short + " · " + study.tab, () => activate(index), {
      id: "tab-" + study.id, class: "tab", role: "tab",
      "aria-controls": study.id, "aria-selected": "false", tabindex: "-1",
    });
    tab.addEventListener("keydown", (event) => {
      const keys = { ArrowRight: (index + 1) % data.length, ArrowLeft: (index + data.length - 1) % data.length,
        Home: 0, End: data.length - 1 };
      if (!Object.hasOwn(keys, event.key)) return;
      event.preventDefault();
      activate(keys[event.key], { focus: true });
    });
    tabs.append(tab);
    panels.append(el("article", { class: "panel", id: study.id, role: "tabpanel",
      "aria-labelledby": tab.id, tabindex: "0", hidden: "" }, el("h3", {}, study.title)));

    const note = finding(study);
    const title = el("a", { href: "#" + study.id, class: "finding-link" }, short + " · " + study.tab);
    title.addEventListener("click", (event) => {
      event.preventDefault();
      activate(index, { focus: true, reveal: true });
    });
    byId("findings").append(el("article", { class: "finding" },
      el("div", {}, title, el("strong", {}, note.value)), el("p", {}, note.text),
      el("div", { class: "finding-source" },
        el("a", { href: study.base + "summary.json" }, el("code", {}, "results/" + study.dir + "/summary.json")),
        el("code", {}, note.fields)), copyControl(study.command)));
    byId("runs").append(commandBlock(short + " · " + study.tab, study.command,
      el("p", { class: "muted" }, fingerprint(study.run)),
      el("ul", {}, ...study.files.map((file) => el("li", {},
        el("a", { href: study.base + file }, el("code", {}, "results/" + study.dir + "/" + file)))))));
  }
  byId("runs").append(commandBlock("Report audit", "rpsd audit configs/report_claims.yaml",
    el("p", {}, "Compare the repository’s reported claims with the archived results.")));
  byId("showcase").hidden = false;
  activate(chosen === -1 ? 0 : chosen, { updateUrl: false });
  if (chosen >= 0) byId("explore").scrollIntoView();
}

readArchive().then((data) => {
  setup(data);
  byId("load-status").hidden = true;
}).catch((error) => {
  byId("showcase").hidden = true;
  byId("load-status").textContent = "The archived results could not be loaded. " + error.message
    + ". For a local checkout, serve the repository root over HTTP and open /site/.";
});
