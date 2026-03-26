const baseUrlEl = document.getElementById("baseUrl");
const apiKeyEl = document.getElementById("apiKey");
const questionEl = document.getElementById("question");
const evidenceEl = document.getElementById("evidence");
const dropZoneEl = document.getElementById("dropZone");
const fileInputEl = document.getElementById("fileInput");
const appendFilesBtnEl = document.getElementById("appendFilesBtn");
const sampleBtnEl = document.getElementById("sampleBtn");
const includeReasoningEl = document.getElementById("includeReasoning");
const topKEl = document.getElementById("topK");
const rerankKEl = document.getElementById("rerankK");
const runBtn = document.getElementById("runBtn");
const resetBtn = document.getElementById("resetBtn");
const statusEl = document.getElementById("status");

const answerTextEl = document.getElementById("answerText");
const citationChipsEl = document.getElementById("citationChips");
const verificationTextEl = document.getElementById("verificationText");
const verdictBadgeEl = document.getElementById("verdictBadge");
const confidenceFillEl = document.getElementById("confidenceFill");
const evidenceListEl = document.getElementById("evidenceList");
const traceTimelineEl = document.getElementById("traceTimeline");
const traceTextEl = document.getElementById("traceText");

const SAMPLE_QUESTION = "What causes evaporation at the liquid surface?";
const SAMPLE_EVIDENCE = [
  {
    id: "E1",
    text: "Evaporation happens when molecules at a liquid surface gain enough energy to escape into vapor.",
    source: "ScienceQA",
    score: 0.91,
  },
  {
    id: "E2",
    text: "Wind can accelerate evaporation by removing humid air at the interface.",
    source: "ScienceQA",
    score: 0.86,
  },
  {
    id: "E3",
    text: "Higher temperature increases average molecular kinetic energy at the liquid surface.",
    source: "ScienceQA",
    score: 0.89,
  },
];

questionEl.value = SAMPLE_QUESTION;

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.classList.toggle("fail", isError);
}

function setVerificationHeader(verdict, confidence) {
  const normalized = String(verdict || "unknown").toLowerCase();
  verdictBadgeEl.textContent = `VERDICT: ${String(verdict || "unknown").toUpperCase()}`;
  verdictBadgeEl.className = `badge verdict-${normalized}`;

  let confidenceNumber = Number(confidence);
  if (!Number.isFinite(confidenceNumber)) {
    confidenceNumber = 0;
  }
  confidenceNumber = Math.max(0, Math.min(1, confidenceNumber));
  confidenceFillEl.style.width = `${Math.round(confidenceNumber * 100)}%`;
}

function renderTimeline(trace) {
  const timings = trace && typeof trace === "object" && trace.timing_ms && typeof trace.timing_ms === "object"
    ? trace.timing_ms
    : null;

  if (!timings) {
    traceTimelineEl.textContent = "No timing breakdown yet.";
    return;
  }

  const entries = Object.entries(timings)
    .filter(([, v]) => Number.isFinite(Number(v)))
    .map(([k, v]) => [k, Number(v)]);

  if (entries.length === 0) {
    traceTimelineEl.textContent = "No timing breakdown yet.";
    return;
  }

  const maxMs = Math.max(...entries.map(([, ms]) => ms), 1);
  const frag = document.createDocumentFragment();

  entries.forEach(([name, ms]) => {
    const row = document.createElement("div");
    row.className = "timeline-row";

    const label = document.createElement("div");
    label.textContent = name;

    const bar = document.createElement("div");
    bar.className = "timeline-bar";
    const fill = document.createElement("div");
    fill.className = "timeline-fill";
    fill.style.width = `${Math.max(4, Math.round((ms / maxMs) * 100))}%`;
    bar.appendChild(fill);

    const value = document.createElement("div");
    value.textContent = `${ms.toFixed(1)} ms`;

    row.appendChild(label);
    row.appendChild(bar);
    row.appendChild(value);
    frag.appendChild(row);
  });

  traceTimelineEl.innerHTML = "";
  traceTimelineEl.appendChild(frag);
}

function loadSampleData() {
  questionEl.value = SAMPLE_QUESTION;
  evidenceEl.value = JSON.stringify(SAMPLE_EVIDENCE, null, 2);
  setStatus("Loaded sample dataset.");
}

function parseEvidenceJson() {
  try {
    const parsed = JSON.parse(evidenceEl.value);
    if (!Array.isArray(parsed)) {
      throw new Error("Evidence must be a JSON array");
    }
    return parsed;
  } catch (err) {
    throw new Error(`Evidence JSON is invalid: ${err.message}`);
  }
}

function normalizeTextRecord(raw, fallbackId) {
  return {
    id: raw.id || fallbackId,
    text: String(raw.text || "").trim(),
    source: raw.source || "uploaded-file",
    score: typeof raw.score === "number" ? raw.score : 0.8,
  };
}

async function extractEvidenceFromFile(file) {
  const text = await file.text();
  const name = file.name || "upload";
  const lower = name.toLowerCase();

  if (lower.endsWith(".json")) {
    const parsed = JSON.parse(text);
    if (Array.isArray(parsed)) {
      return parsed.map((item, idx) => normalizeTextRecord(item, `${name}-E${idx + 1}`)).filter((x) => x.text);
    }
    return [normalizeTextRecord(parsed, `${name}-E1`)].filter((x) => x.text);
  }

  if (lower.endsWith(".jsonl")) {
    const rows = text
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line, idx) => normalizeTextRecord(JSON.parse(line), `${name}-E${idx + 1}`))
      .filter((x) => x.text);
    return rows;
  }

  const chunks = text
    .split(/\n\s*\n+/)
    .map((chunk) => chunk.trim())
    .filter(Boolean)
    .slice(0, 20)
    .map((chunk, idx) => ({
      id: `${name}-E${idx + 1}`,
      text: chunk,
      source: name,
      score: 0.75,
    }));
  return chunks;
}

async function appendSelectedFiles(files) {
  if (!files || files.length === 0) {
    setStatus("No files selected.", true);
    return;
  }

  let current;
  try {
    current = parseEvidenceJson();
  } catch (err) {
    setStatus(err.message, true);
    return;
  }

  const newRows = [];
  for (const file of files) {
    try {
      const rows = await extractEvidenceFromFile(file);
      newRows.push(...rows);
    } catch (err) {
      setStatus(`Failed to parse ${file.name}: ${err.message}`, true);
      return;
    }
  }

  const merged = [...current, ...newRows];
  evidenceEl.value = JSON.stringify(merged, null, 2);
  setStatus(`Appended ${newRows.length} evidence item(s) from ${files.length} file(s).`);
}

function extractCitationIds(answer) {
  if (!answer) return [];
  const matches = answer.match(/\[([A-Za-z0-9_\-:.]+)\]/g) || [];
  const ids = matches.map((m) => m.slice(1, -1));
  return [...new Set(ids)];
}

function scrollToEvidence(evidenceId) {
  const card = document.querySelector(`[data-evidence-id="${CSS.escape(evidenceId)}"]`);
  if (!card) return;

  document.querySelectorAll(".evidence-card.active").forEach((el) => el.classList.remove("active"));
  card.classList.add("active");
  card.scrollIntoView({ behavior: "smooth", block: "center" });
}

function renderCitationChips(answer) {
  citationChipsEl.innerHTML = "";
  const ids = extractCitationIds(answer);
  if (ids.length === 0) {
    return;
  }

  const frag = document.createDocumentFragment();
  ids.forEach((id) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip-btn";
    btn.textContent = `[${id}]`;
    btn.addEventListener("click", () => scrollToEvidence(id));
    frag.appendChild(btn);
  });
  citationChipsEl.appendChild(frag);
}

function renderEvidence(evidence) {
  if (!Array.isArray(evidence) || evidence.length === 0) {
    evidenceListEl.textContent = "No evidence returned.";
    return;
  }

  const fragment = document.createDocumentFragment();
  evidenceListEl.innerHTML = "";

  evidence.forEach((item, idx) => {
    const id = item.id || `E${idx + 1}`;
    const src = item.source || "unknown";
    const score = typeof item.score === "number" ? item.score.toFixed(3) : "n/a";
    const text = item.text || "";
    const card = document.createElement("article");
    card.className = "evidence-card";
    card.setAttribute("data-evidence-id", id);
    card.innerHTML = `<div class="evidence-head"><span class="evidence-id">[${id}]</span> source=${src} score=${score}</div><div>${text}</div>`;
    fragment.appendChild(card);
  });

  evidenceListEl.appendChild(fragment);
}

function renderVerification(verification) {
  if (!verification || typeof verification !== "object") {
    setVerificationHeader("unknown", 0);
    verificationTextEl.textContent = "No verification payload returned.";
    return;
  }

  const verdict = verification.verdict || "unknown";
  const confidence = verification.confidence ?? "n/a";
  setVerificationHeader(verdict, verification.confidence);
  const checks = Array.isArray(verification.claim_checks) ? verification.claim_checks : [];

  const header = `Verdict: ${verdict}\nConfidence: ${confidence}`;
  if (checks.length === 0) {
    verificationTextEl.textContent = `${header}\n\nNo claim checks.`;
    return;
  }

  const details = checks
    .map((c, i) => {
      const ids = Array.isArray(c.evidence_ids) ? c.evidence_ids.join(", ") : "none";
      return `${i + 1}. ${c.claim || "(no claim)"}\n   status=${c.status || "unknown"}, evidence_ids=[${ids}]`;
    })
    .join("\n");

  verificationTextEl.textContent = `${header}\n\n${details}`;
}

async function runQuery() {
  try {
    const evidence = parseEvidenceJson();

    const payload = {
      question: questionEl.value.trim(),
      evidence,
      options: {
        include_reasoning: includeReasoningEl.checked,
        top_k: Number(topKEl.value),
        rerank_k: Number(rerankKEl.value),
      },
    };

    const base = baseUrlEl.value.trim().replace(/\/$/, "");
    const headers = { "Content-Type": "application/json" };
    const key = apiKeyEl.value.trim();
    if (key) headers["x-api-key"] = key;

    setStatus("Query running...");
    runBtn.disabled = true;

    const response = await fetch(`${base}/query`, {
      method: "POST",
      headers,
      body: JSON.stringify(payload),
    });

    const text = await response.text();
    let body = {};
    try {
      body = text ? JSON.parse(text) : {};
    } catch {
      body = { raw: text };
    }

    if (!response.ok) {
      answerTextEl.textContent = JSON.stringify(body, null, 2);
      citationChipsEl.innerHTML = "";
      renderTimeline(body.trace || {});
      verificationTextEl.textContent = "No verification due to API error.";
      evidenceListEl.textContent = "No evidence due to API error.";
      traceTextEl.textContent = JSON.stringify(body.trace || body, null, 2);
      setStatus(`Request failed: HTTP ${response.status}`, true);
      return;
    }

    answerTextEl.textContent = body.answer || "(empty answer)";
    renderCitationChips(body.answer || "");
    renderVerification(body.verification);
    renderEvidence(body.evidence);
    renderTimeline(body.trace || {});
    traceTextEl.textContent = JSON.stringify(body.trace || {}, null, 2);
    setStatus("Complete.");
  } catch (err) {
    setStatus(`Network error: ${err.message}`, true);
  } finally {
    runBtn.disabled = false;
  }
}

function resetForm() {
  questionEl.value = "";
  answerTextEl.textContent = "No response yet.";
  citationChipsEl.innerHTML = "";
  setVerificationHeader("n/a", 0);
  verificationTextEl.textContent = "No verification yet.";
  evidenceListEl.textContent = "No evidence returned yet.";
  traceTimelineEl.textContent = "No timing breakdown yet.";
  traceTextEl.textContent = "No trace yet.";
  setStatus("Ready.");
}

dropZoneEl.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZoneEl.classList.add("drag");
});

dropZoneEl.addEventListener("dragleave", () => {
  dropZoneEl.classList.remove("drag");
});

dropZoneEl.addEventListener("drop", async (event) => {
  event.preventDefault();
  dropZoneEl.classList.remove("drag");
  await appendSelectedFiles(event.dataTransfer.files);
});

dropZoneEl.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    fileInputEl.click();
  }
});

appendFilesBtnEl.addEventListener("click", async () => {
  await appendSelectedFiles(fileInputEl.files);
});

sampleBtnEl.addEventListener("click", loadSampleData);

runBtn.addEventListener("click", runQuery);
resetBtn.addEventListener("click", resetForm);

loadSampleData();
setVerificationHeader("n/a", 0);
