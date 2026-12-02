"use strict";

const node = (id) => document.getElementById(id);
const bySource = { wazuh: "Wazuh", suricata: "Suricata" };
const factorLabels = {
  source_severity: "Source severity", category_impact: "Category impact", mitre_techniques: "MITRE technique context",
  entity_context: "Endpoint context", network_context: "Network context",
};
const formatTime = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
let savedExamples;
let viewVersion = 0;
let currentAlert;

function el(tag, text, cssClass) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (cssClass) item.className = cssClass;
  return item;
}

function inspect(alert, budget) {
  currentAlert = alert.id;
  for (const row of node("queue-list").querySelectorAll("button")) {
    row.setAttribute("aria-pressed", String(row.dataset.alertId === alert.id));
  }
  node("alert-title").textContent = alert.title;
  node("alert-meta").textContent = `${bySource[alert.source]} · ${alert.category} · ${formatTime.format(new Date(alert.observed_at))} UTC`;
  node("alert-status").textContent = alert.selected
    ? `Rank ${alert.rank} is within the ${budget}-slot review budget.`
    : `Rank ${alert.rank} falls outside the ${budget}-slot review budget.`;
  node("alert-priority").textContent = alert.priority.toFixed(2);
  node("alert-uncertainty").textContent = `${Math.round(alert.uncertainty * 100)}%`;
  node("factors").replaceChildren(...alert.factors.map((factor) => {
    const row = el("div");
    const name = el("dt", factorLabels[factor.name] || "Score contribution");
    const measure = el("meter");
    measure.max = 10;
    measure.value = factor.amount;
    measure.setAttribute("aria-hidden", "true");
    row.append(name, measure, el("dd", factor.amount.toFixed(2)));
    return row;
  }));
  node("detail-body").hidden = false;
}

function showQueue(result) {
  node("candidates").textContent = result.candidate_count;
  node("selected").textContent = result.selected_count;
  node("outside").textContent = result.candidate_count - result.selected_count;
  node("queue-list").replaceChildren(...result.alerts.map((alert) => {
    const item = el("li");
    const button = el("button", undefined, "alert-row");
    button.type = "button";
    button.dataset.alertId = alert.id;
    const identity = el("span", undefined, "identity");
    identity.append(el("strong", alert.title), el("small", bySource[alert.source]));
    button.append(el("span", String(alert.rank), "rank"), identity,
      el("span", alert.priority.toFixed(2), "priority"),
      el("span", alert.selected ? "Queued" : "Outside budget", alert.selected ? "row-state in" : "row-state"));
    button.addEventListener("click", () => inspect(alert, result.budget));
    item.append(button);
    return item;
  }));
  inspect(result.alerts.find((alert) => alert.id === currentAlert) || result.alerts[0], result.budget);
  node("status").textContent = `${result.selected_count} of ${result.candidate_count} alerts queued for review.`;
}

function loadExamples() {
  savedExamples ??= fetch("./examples.json", { credentials: "omit" })
    .then((response) => {
      if (!response.ok) throw new Error("example data unavailable");
      return response.json();
    })
    .then((data) => {
      if (data.schema !== 1 || data.data !== "synthetic" || data.computation !== "precomputed_offline" ||
          data.scoring !== "deterministic_fallback") throw new Error("unexpected example format");
      return data.scenarios;
    })
    .catch((error) => {
      savedExamples = undefined;
      throw error;
    });
  return savedExamples;
}

async function loadQueue() {
  const reading = ++viewVersion;
  const scenario = node("scenario").value;
  const budget = node("budget").value;
  node("results").setAttribute("aria-busy", "true");
  node("error").hidden = true;
  node("status").textContent = "Loading the precomputed review queue.";
  node("queue-list").replaceChildren();
  node("detail-body").hidden = true;
  node("alert-meta").textContent = "Select an alert to inspect its priority.";
  for (const counters of ["candidates", "selected", "outside"]) node(counters).textContent = "—";
  try {
    const examples = await loadExamples();
    const result = examples[scenario]?.[budget];
    if (!result?.alerts?.length) throw new Error("example not found");
    if (reading === viewVersion) showQueue(result);
  } catch {
    if (reading !== viewVersion) return;
    node("error-text").textContent = "The example queue could not be loaded. Try again.";
    node("error").hidden = false;
  } finally {
    if (reading === viewVersion) node("results").setAttribute("aria-busy", "false");
  }
}

node("scenario").addEventListener("change", loadQueue);
node("budget").addEventListener("change", loadQueue);
node("retry").addEventListener("click", loadQueue);
loadQueue();
