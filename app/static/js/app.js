const form = document.querySelector("#review-form");
const fileInput = document.querySelector("#file-input");
const dropZone = document.querySelector("#drop-zone");
const selectedFiles = document.querySelector("#selected-files");
const useOllama = document.querySelector("#use-ollama");
const ollamaModel = document.querySelector("#ollama-model");
const ollamaStatus = document.querySelector("#ollama-status");
const reviewButton = document.querySelector("#review-button");
const loadingState = document.querySelector("#loading-state");
const loadingCopy = document.querySelector("#loading-copy");
const errorBanner = document.querySelector("#error-banner");
const results = document.querySelector("#results");

let activeFiles = [];
let latestReport = null;

function humanSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function setFiles(files) {
  activeFiles = [...files];
  if (!activeFiles.length) {
    selectedFiles.classList.add("hidden");
    return;
  }
  const names = activeFiles.slice(0, 4).map((file) => `${file.name} (${humanSize(file.size)})`);
  if (activeFiles.length > 4) names.push(`+ ${activeFiles.length - 4} more`);
  selectedFiles.textContent = names.join("  ·  ");
  selectedFiles.classList.remove("hidden");
}

fileInput.addEventListener("change", () => setFiles(fileInput.files));
["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("dragging");
  });
});
["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("dragging");
  });
});
dropZone.addEventListener("drop", (event) => setFiles(event.dataTransfer.files));

async function checkOllama() {
  try {
    const response = await fetch("/api/ollama/status");
    const status = await response.json();
    if (status.available) {
      ollamaStatus.textContent = status.models.length
        ? `${status.models.length} local model${status.models.length === 1 ? "" : "s"} available`
        : "Ollama is running; pull a model to begin";
      if (status.models.length && !status.models.includes(ollamaModel.value)) {
        ollamaModel.value = status.models[0];
      }
    } else {
      ollamaStatus.textContent = "Optional · Ollama is not running";
    }
  } catch (_error) {
    ollamaStatus.textContent = "Optional · status unavailable";
  }
}

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.classList.remove("hidden");
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderSummary(summary) {
  const items = [
    ["Files reviewed", summary.files],
    ["Lines scanned", summary.lines.toLocaleString()],
    ["Total findings", summary.issues],
    ["Avg. complexity", summary.average_complexity],
  ];
  const grid = document.querySelector("#summary-grid");
  grid.replaceChildren();
  items.forEach(([label, value]) => {
    const card = element("div", "summary-card");
    card.append(element("span", "", label), element("strong", "", value));
    grid.append(card);
  });
}

function renderFindings(findings, filter = "all") {
  const list = document.querySelector("#finding-list");
  list.replaceChildren();
  const visible = filter === "all" ? findings : findings.filter((finding) => finding.severity === filter);
  if (!visible.length) {
    list.append(element("div", "empty-state", filter === "all" ? "No findings. This code looks clean." : `No ${filter} findings.`));
    return;
  }
  visible.forEach((finding) => {
    const card = element("article", "finding-card");
    card.append(element("div", `severity-bar ${finding.severity}`));
    const body = element("div");
    const top = element("div", "finding-top");
    const heading = element("div");
    heading.append(
      element("div", "finding-title", finding.title),
      element("div", "finding-location", `${finding.file}:${finding.line}`),
    );
    top.append(heading, element("span", "rule-badge", finding.rule));
    body.append(
      top,
      element("p", "", finding.message),
      element("div", "suggestion", `Fix: ${finding.suggestion}`),
    );
    card.append(body);
    list.append(card);
  });
}

function renderMetrics(metrics) {
  const list = document.querySelector("#metric-list");
  list.replaceChildren();
  const maximum = Math.max(...metrics.map((metric) => metric.complexity), 1);
  [...metrics].sort((a, b) => b.complexity - a.complexity).forEach((metric) => {
    const card = element("article", "metric-card");
    const head = element("div", "metric-head");
    head.append(
      element("strong", "", metric.file),
      element("div", "metric-stats", `${metric.lines} lines · complexity ${metric.complexity} · ${metric.functions.length} functions`),
    );
    const track = element("div", "complexity-track");
    const fill = element("span");
    fill.style.width = `${Math.max(4, (metric.complexity / maximum) * 100)}%`;
    track.append(fill);
    card.append(head, track);
    list.append(card);
  });
}

function renderSimilarities(similarities) {
  const list = document.querySelector("#similarity-list");
  list.replaceChildren();
  if (!similarities.length) {
    list.append(element("div", "empty-state", "No strongly similar files were detected."));
    return;
  }
  similarities.forEach((match) => {
    const card = element("article", "similarity-card");
    const files = element("div", "similarity-files");
    files.append(element("span", "", match.file_a), element("span", "", "↔"), element("span", "", match.file_b));
    card.append(files, element("div", "similarity-score", `${Math.round(match.score * 100)}% similar`));
    list.append(card);
  });
}

function renderCounts(summary) {
  ["critical", "high", "medium", "low"].forEach((severity) => {
    document.querySelector(`#count-${severity}`).textContent = summary[severity] || 0;
  });
  const infoCount = latestReport.findings.filter((finding) => finding.severity === "info").length;
  document.querySelector("#count-info").textContent = infoCount;
  document.querySelector("#count-all").textContent = summary.issues;
}

function renderReport(report) {
  latestReport = report;
  renderSummary(report.summary);
  renderFindings(report.findings);
  renderMetrics(report.metrics);
  renderSimilarities(report.similarities);
  document.querySelector("#documentation-output").textContent = report.documentation;
  document.querySelector("#ai-output").textContent = report.ai_review || report.ai_error || "Enable Ollama before running the review to get a contextual AI assessment.";
  renderCounts(report.summary);
  document.querySelectorAll(".filter").forEach((button) => button.classList.toggle("active", button.dataset.filter === "all"));
  results.classList.remove("hidden");
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorBanner.classList.add("hidden");
  results.classList.add("hidden");
  if (!activeFiles.length) {
    showError("Choose at least one source file or ZIP archive to review.");
    return;
  }

  const data = new FormData();
  activeFiles.forEach((file) => data.append("files", file, file.webkitRelativePath || file.name));
  data.append("use_ollama", String(useOllama.checked));
  data.append("ollama_model", ollamaModel.value.trim());
  reviewButton.disabled = true;
  loadingCopy.textContent = useOllama.checked ? "Running static analysis and local AI review…" : "Running static analysis…";
  loadingState.classList.remove("hidden");

  try {
    const response = await fetch("/api/analyze", { method: "POST", body: data });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Review failed.");
    renderReport(payload);
  } catch (error) {
    showError(error.message || "Could not connect to the review service.");
  } finally {
    reviewButton.disabled = false;
    loadingState.classList.add("hidden");
  }
});

document.querySelectorAll(".filter").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".filter").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    if (latestReport) renderFindings(latestReport.findings, button.dataset.filter);
  });
});

document.querySelectorAll(".tab").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((item) => item.classList.add("hidden"));
    button.classList.add("active");
    document.querySelector(`#panel-${button.dataset.tab}`).classList.remove("hidden");
  });
});

document.querySelector("#export-button").addEventListener("click", () => {
  if (!latestReport) return;
  const blob = new Blob([JSON.stringify(latestReport, null, 2)], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = `locallens-review-${new Date().toISOString().slice(0, 10)}.json`;
  link.click();
  URL.revokeObjectURL(link.href);
});

checkOllama();
