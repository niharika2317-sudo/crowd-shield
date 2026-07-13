const totalIncidents = document.getElementById("total-incidents");
const highAlerts = document.getElementById("high-alerts");
const mediumAlerts = document.getElementById("medium-alerts");
const lowAlerts = document.getElementById("low-alerts");
const latestIncident = document.getElementById("latest-incident");
const incidentList = document.getElementById("incident-list");
const activeLocations = document.getElementById("active-locations");
const statusPill = document.getElementById("status-pill");
const riskLevel = document.getElementById("risk-level");
const webcamPreview = document.getElementById("webcam-preview");
const startWebcamButton = document.getElementById("start-webcam");
const analyzeWebcamButton = document.getElementById("analyze-webcam");
const stopWebcamButton = document.getElementById("stop-webcam");
const videoUploadInput = document.getElementById("video-upload");
const analyzeUploadButton = document.getElementById("analyze-upload");
const uploadStatus = document.getElementById("upload-status");

let webcamStream = null;

async function fetchDashboard() {
  const response = await fetch("/api/dashboard");
  return response.json();
}

function setStatus(summary) {
  if (summary.high_alerts > 0) {
    statusPill.textContent = "High Risk Active";
    statusPill.style.background = "rgba(255, 95, 95, 0.12)";
    statusPill.style.color = "#ff5f5f";
    riskLevel.textContent = "Critical";
    riskLevel.style.color = "#ff6666";
    return;
  }
  if (summary.medium_alerts > 0) {
    statusPill.textContent = "Security Review";
    statusPill.style.background = "rgba(255, 191, 105, 0.12)";
    statusPill.style.color = "#ffbf69";
    riskLevel.textContent = "Elevated";
    riskLevel.style.color = "#ffbc5d";
    return;
  }
  statusPill.textContent = "Monitoring";
  statusPill.style.background = "rgba(109, 211, 160, 0.12)";
  statusPill.style.color = "#6dd3a0";
  riskLevel.textContent = "Stable";
  riskLevel.style.color = "#67d7a0";
}

function renderLatest(incident) {
  if (!incident) {
    latestIncident.className = "latest-empty";
    latestIncident.textContent = "No incidents yet. Run one of the demo scenarios to see the agents react.";
    return;
  }

  latestIncident.className = "latest-card";
  latestIncident.innerHTML = `
    <span class="badge severity-${incident.decision.severity.toLowerCase()}">${incident.decision.severity}</span>
    <h3>${incident.decision.primary_behavior.replaceAll("_", " ")}</h3>
    <p>${incident.features.summary}</p>
    <div class="incident-meta">
      <span>${incident.observation.location}</span>
      <span>${new Date(incident.observation.timestamp).toLocaleString()}</span>
    </div>
    <div class="stack">
      ${incident.notifications.map((item) => `<div class="notification-line">${item.recipient}: ${item.status}</div>`).join("")}
    </div>
    <div class="stack">
      ${incident.actions.map((item) => `<div class="action-line">${item.team}: ${item.action}</div>`).join("")}
    </div>
    <div class="stack">
      <div class="notification-line">Confidence: ${(incident.decision.confidence * 100).toFixed(0)}%</div>
      <div class="notification-line">Evidence: ${incident.evidence.saved_to}</div>
    </div>
  `;
}

function renderIncidents(incidents) {
  if (!incidents.length) {
    incidentList.innerHTML = `<div class="incident-card">No incidents recorded yet.</div>`;
    return;
  }

  incidentList.innerHTML = incidents.map((incident) => `
    <article class="incident-card">
      <div class="incident-top">
        <h3>${incident.decision.primary_behavior.replaceAll("_", " ")}</h3>
        <span class="badge severity-${incident.decision.severity.toLowerCase()}">${incident.decision.severity}</span>
      </div>
      <p>${incident.decision.reason}</p>
      <div class="incident-meta">
        <span>${incident.observation.location}</span>
        <span>${incident.observation.source_camera}</span>
        <span>${new Date(incident.observation.timestamp).toLocaleString()}</span>
      </div>
      <div class="stack">
        ${incident.notifications.map((item) => `<div class="notification-line">Notify ${item.recipient}: ${item.status}</div>`).join("")}
      </div>
    </article>
  `).join("");
}

async function refreshDashboard() {
  const summary = await fetchDashboard();
  totalIncidents.textContent = summary.total_incidents;
  highAlerts.textContent = summary.high_alerts;
  mediumAlerts.textContent = summary.medium_alerts;
  lowAlerts.textContent = summary.low_alerts;
  activeLocations.textContent = summary.active_locations.length
    ? `Active locations: ${summary.active_locations.join(", ")}`
    : "No active locations yet";

  setStatus(summary);
  renderLatest(summary.recent_incidents[0]);
  renderIncidents(summary.recent_incidents);
}

async function triggerScenario(scenario) {
  await fetch(`/api/events/demo/${scenario}`, {
    method: "POST",
  });
  await refreshDashboard();
}

async function startWebcam() {
  if (webcamStream) {
    return;
  }
  webcamStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
  webcamPreview.srcObject = webcamStream;
}

function stopWebcam() {
  if (!webcamStream) {
    return;
  }

  webcamStream.getTracks().forEach((track) => track.stop());
  webcamStream = null;
  webcamPreview.srcObject = null;
}

function captureFrameData() {
  if (!webcamStream) {
    throw new Error("Start the webcam first.");
  }

  const canvas = document.createElement("canvas");
  canvas.width = webcamPreview.videoWidth || 640;
  canvas.height = webcamPreview.videoHeight || 360;
  const context = canvas.getContext("2d");
  context.drawImage(webcamPreview, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.92);
}

async function analyzeWebcam() {
  if (!webcamStream) {
    await startWebcam();
  }

  const response = await fetch("/api/events/analyze/webcam", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      frame_data: captureFrameData(),
      source_camera: "browser-webcam",
    }),
  });

  if (!response.ok) {
    const payload = await response.json();
    throw new Error(payload.detail || "Webcam analysis failed.");
  }

  await refreshDashboard();
}

async function analyzeUpload() {
  const file = videoUploadInput.files?.[0];
  if (!file) {
    uploadStatus.textContent = "Select a video file first.";
    uploadStatus.classList.add("error-text");
    return;
  }

  uploadStatus.textContent = `Uploading ${file.name}...`;
  uploadStatus.classList.remove("error-text");

  const formData = new FormData();
  formData.append("file", file);
  formData.append("source_camera", "uploaded-video");

  const response = await fetch("/api/events/analyze/upload", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const payload = await response.json();
    uploadStatus.textContent = payload.detail || "Video analysis failed.";
    uploadStatus.classList.add("error-text");
    return;
  }

  uploadStatus.textContent = `${file.name} analyzed successfully.`;
  uploadStatus.classList.remove("error-text");
  await refreshDashboard();
}

document.querySelectorAll("[data-scenario]").forEach((button) => {
  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      await triggerScenario(button.dataset.scenario);
    } finally {
      button.disabled = false;
    }
  });
});

startWebcamButton.addEventListener("click", async () => {
  startWebcamButton.disabled = true;
  try {
    await startWebcam();
  } finally {
    startWebcamButton.disabled = false;
  }
});

analyzeWebcamButton.addEventListener("click", async () => {
  analyzeWebcamButton.disabled = true;
  try {
    await analyzeWebcam();
  } catch (error) {
    uploadStatus.textContent = error.message;
    uploadStatus.classList.add("error-text");
  } finally {
    analyzeWebcamButton.disabled = false;
  }
});

stopWebcamButton.addEventListener("click", () => {
  stopWebcam();
});

analyzeUploadButton.addEventListener("click", async () => {
  analyzeUploadButton.disabled = true;
  try {
    await analyzeUpload();
  } finally {
    analyzeUploadButton.disabled = false;
  }
});

refreshDashboard();
setInterval(refreshDashboard, 5000);
