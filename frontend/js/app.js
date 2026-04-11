/**
 * RECTIF-AI — Frontend Application Logic
 * Handles file upload, API communication, results display,
 * Health Score, Smart Recommendations, Chatbot, Fraud Detection,
 * Correction Guidance, and session history.
 */

// ─── Configuration ──────────────────────────────────────
const API_BASE = window.location.origin;
let sessionId = null;
let selectedFiles = [];
let currentLang = "en";

// ─── DOM Elements ───────────────────────────────────────
const uploadZone = document.getElementById("upload-zone");
const fileInput = document.getElementById("file-input");
const fileList = document.getElementById("file-list");
const uploadActions = document.getElementById("upload-actions");
const uploadBtn = document.getElementById("upload-btn");
const clearBtn = document.getElementById("clear-btn");
const serverStatus = document.getElementById("server-status");
const resultsSection = document.getElementById("results-section");

// ─── Server Health Check ────────────────────────────────
async function checkServer() {
    try {
        const res = await fetch(`${API_BASE}/api/session/create`, { method: "POST" });
        if (res.ok) {
            serverStatus.classList.add("online");
            serverStatus.classList.remove("offline");
            serverStatus.querySelector("span:last-child").textContent = "System Online";
        }
    } catch {
        serverStatus.classList.add("offline");
        serverStatus.classList.remove("online");
        serverStatus.querySelector("span:last-child").textContent = "Server Offline";
    }
}

// Check server on load, then every 15s
checkServer();
setInterval(checkServer, 15000);

// Load session history on page load
loadSessionHistory();

// ─── Drag & Drop ────────────────────────────────────────
uploadZone.addEventListener("click", () => fileInput.click());

uploadZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    uploadZone.classList.add("drag-over");
});

uploadZone.addEventListener("dragleave", () => {
    uploadZone.classList.remove("drag-over");
});

uploadZone.addEventListener("drop", (e) => {
    e.preventDefault();
    uploadZone.classList.remove("drag-over");
    const files = Array.from(e.dataTransfer.files);
    addFiles(files);
});

fileInput.addEventListener("change", () => {
    addFiles(Array.from(fileInput.files));
    fileInput.value = ""; // Reset so the same file can be added again
});

// ─── File Management ────────────────────────────────────
function addFiles(files) {
    const allowedExtensions = [".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".bmp"];

    files.forEach((file) => {
        const ext = "." + file.name.split(".").pop().toLowerCase();
        if (!allowedExtensions.includes(ext)) {
            alert(`File type "${ext}" not supported. Allowed: ${allowedExtensions.join(", ")}`);
            return;
        }
        if (file.size > 10 * 1024 * 1024) {
            alert(`File "${file.name}" is too large (max 10MB).`);
            return;
        }
        // Avoid duplicates
        if (!selectedFiles.find((f) => f.name === file.name && f.size === file.size)) {
            selectedFiles.push(file);
        }
    });

    renderFileList();
}

function removeFile(index) {
    selectedFiles.splice(index, 1);
    renderFileList();
}

function renderFileList() {
    if (selectedFiles.length === 0) {
        fileList.innerHTML = "";
        uploadActions.style.display = "none";
        return;
    }

    uploadActions.style.display = "flex";

    fileList.innerHTML = selectedFiles
        .map((file, i) => {
            const ext = file.name.split(".").pop().toLowerCase();
            const isPdf = ext === "pdf";
            const size = (file.size / 1024).toFixed(1);
            const sizeLabel = file.size > 1024 * 1024
                ? (file.size / 1024 / 1024).toFixed(1) + " MB"
                : size + " KB";

            return `
                <div class="file-item">
                    <div class="file-info">
                        <div class="file-icon ${isPdf ? "pdf" : "image"}">${isPdf ? "PDF" : ext.toUpperCase()}</div>
                        <div>
                            <div class="file-name">${file.name}</div>
                            <div class="file-size">${sizeLabel}</div>
                        </div>
                    </div>
                    <button class="file-remove" onclick="removeFile(${i})" title="Remove">✕</button>
                </div>
            `;
        })
        .join("");
}

// ─── Clear All ──────────────────────────────────────────
clearBtn.addEventListener("click", () => {
    selectedFiles = [];
    renderFileList();
});

// ─── Upload & Verify ───────────────────────────────────
uploadBtn.addEventListener("click", async () => {
    if (selectedFiles.length === 0) return;

    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<span class="spinner"></span> Processing...';

    try {
        // Step 1: Create session
        setActiveStep(1);
        const sessionRes = await fetch(`${API_BASE}/api/session/create`, { method: "POST" });
        const sessionData = await sessionRes.json();
        sessionId = sessionData.session_id;

        // Step 2: Upload files
        setActiveStep(2);
        const formData = new FormData();
        selectedFiles.forEach((file) => formData.append("files", file));

        const uploadRes = await fetch(`${API_BASE}/api/upload-multiple/${sessionId}`, {
            method: "POST",
            body: formData,
        });
        const uploadData = await uploadRes.json();

        // Step 3: Run verification pipeline
        setActiveStep(3);
        const verifyRes = await fetch(`${API_BASE}/api/verify/${sessionId}`, { method: "POST" });
        const verifyData = await verifyRes.json();

        // Step 4: Display results
        setActiveStep(4);
        displayResults(verifyData);

        // Refresh session history
        loadSessionHistory();

    } catch (error) {
        console.error("Pipeline error:", error);
        alert("Error connecting to the server. Make sure the backend is running.");
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            Upload & Verify
        `;
    }
});

// ─── New Session Button ────────────────────────────────
document.getElementById("new-session-btn").addEventListener("click", () => {
    sessionId = null;
    selectedFiles = [];
    renderFileList();
    resultsSection.style.display = "none";
    // Reset steps
    for (let i = 1; i <= 4; i++) {
        const el = document.getElementById(`step-${i}-indicator`);
        el.classList.remove("active", "completed");
    }
    document.getElementById("step-1-indicator").classList.add("active");
    // Scroll to top
    document.getElementById("upload-section").scrollIntoView({ behavior: "smooth" });
});

// ─── Step Indicator ────────────────────────────────────
function setActiveStep(step) {
    for (let i = 1; i <= 4; i++) {
        const el = document.getElementById(`step-${i}-indicator`);
        el.classList.remove("active", "completed");
        if (i < step) el.classList.add("completed");
        if (i === step) el.classList.add("active");
    }
}

// ─── Display Results ───────────────────────────────────
function displayResults(data) {
    window.currentReportData = data; // Save for modal
    resultsSection.style.display = "block";
    resultsSection.scrollIntoView({ behavior: "smooth" });

    const pipelineResults = data.documents || [];
    const flags = data.flags || [];
    const report = data || {};

    // Processing time
    const processingTimeEl = document.getElementById("processing-time");
    const processingTimeValue = document.getElementById("processing-time-value");
    if (data.processing_time_ms) {
        const timeStr = data.processing_time_ms > 1000
            ? `${(data.processing_time_ms / 1000).toFixed(1)}s`
            : `${data.processing_time_ms}ms`;
        processingTimeValue.textContent = timeStr;
        processingTimeEl.style.display = "inline-flex";
    }

    // Show PDF download button
    const pdfBtn = document.getElementById("download-pdf-btn");
    if (sessionId) {
        pdfBtn.style.display = "inline-flex";
    }

    // Stats
    document.getElementById("stat-total").textContent = pipelineResults.length;
    document.getElementById("stat-verified").textContent =
        pipelineResults.filter((r) => r.missing_fields.length === 0).length;
    document.getElementById("stat-warnings").textContent =
        flags.filter((f) => f.severity === "medium" || f.severity === "low").length;
    document.getElementById("stat-errors").textContent =
        flags.filter((f) => f.severity === "high" || f.severity === "critical").length;

    // Document Results
    const resultsContainer = document.getElementById("document-results");
    resultsContainer.innerHTML = pipelineResults
        .map((result) => {
            const docType = formatDocType(result.document_type);
            const hasMissing = result.missing_fields.length > 0;
            const badgeClass = hasMissing ? "badge-warning" : "badge-success";
            const badgeText = hasMissing ? "Needs Review" : "Verified";
            const confPercent = Math.round((result.confidence || 0) * 100);

            const fieldsHtml = Object.entries(result.fields)
                .map(
                    ([key, val]) => `
                    <div class="field-item">
                        <div class="field-label">${formatFieldName(key)}</div>
                        <div class="field-value">${val || "—"}</div>
                    </div>
                `
                )
                .join("");

            const missingHtml = result.missing_fields.length
                ? `<p style="color: var(--warning); font-size: 0.82rem; margin-top: 12px;">
                    ⚠️ Missing: ${result.missing_fields.map(formatFieldName).join(", ")}</p>`
                : "";

            // Fraud badge
            const fraud = result.fraud_analysis || {};
            const fraudLevel = (fraud.risk_level || "LOW").toLowerCase();
            const fraudScore = Math.round((fraud.fraud_risk_score || 0) * 100);
            const fraudBadgeHtml = `<span class="fraud-badge ${fraudLevel}">🛡️ ${fraud.risk_level || "LOW"} ${fraudScore}%</span>`;

            return `
                <div class="result-item">
                    <div class="result-header">
                        <span class="result-title">📄 ID: ${result.document_id} — <strong>${docType}</strong> 
                            <a href="#" class="override-link" data-doc-id="${result.document_id}" style="font-size: 0.75rem; color: var(--accent); margin-left: 8px;">(Override)</a>
                            <button class="btn btn-secondary preview-btn" data-doc-id="${result.document_id}" style="margin-left: 12px; padding: 4px 8px; font-size: 0.75rem; background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.2); border-radius: 4px; cursor: pointer; color: #fff;">👁️ View Highlights</button>
                        </span>
                        <div class="result-meta">
                            ${fraudBadgeHtml}
                            <span class="confidence-badge">${confPercent}% conf</span>
                            <span class="result-badge ${badgeClass}">${badgeText}</span>
                        </div>
                    </div>
                    <div class="result-fields">${fieldsHtml}</div>
                    ${missingHtml}
                </div>
            `;
        })
        .join("");

    // Flags
    const flagsContainer = document.getElementById("validation-flags");
    if (flags.length > 0) {
        flagsContainer.innerHTML =
            `<h3 style="margin: 20px 0 12px; font-size: 1rem;">🚩 Validation Flags</h3>` +
            flags
                .map((flag) => {
                    const icon =
                        flag.severity === "critical" || flag.severity === "high" ? "🔴" :
                        flag.severity === "medium" ? "🟡" : "🔵";
                    return `
                        <div class="flag-item flag-${flag.severity}">
                            <span class="flag-icon">${icon}</span>
                            <div>
                                <div class="flag-message">${flag.message}</div>
                                <div class="flag-severity" style="color: ${
                                    flag.severity === "critical" || flag.severity === "high"
                                        ? "var(--danger)"
                                        : flag.severity === "medium"
                                        ? "var(--warning)"
                                        : "var(--accent-primary)"
                                }">${flag.severity} — ${flag.flag_type}</div>
                            </div>
                        </div>
                    `;
                })
                .join("");
    } else {
        flagsContainer.innerHTML = "";
    }

    // Overall Status
    const statusContainer = document.getElementById("overall-status");
    const status = report.overall_status || "PENDING";
    const score = (report.verification_score || 0).toFixed(0);
    const statusClass =
        status === "APPROVED" ? "status-verified" :
        status === "REVIEW_REQUIRED" ? "status-review" : "status-rejected";
    const statusEmoji =
        status === "APPROVED" ? "✅" :
        status === "REVIEW_REQUIRED" ? "⚠️" : "❌";

    statusContainer.innerHTML = `
        <div class="overall-status ${statusClass}">
            <div class="overall-title">${statusEmoji} ${formatStatus(status)}</div>
            <div class="overall-sub">Confidence Score: ${score}%</div>
        </div>
    `;

    // Update checklist
    updateChecklist(pipelineResults);

    // ─── NEW: Health Score Gauge ───
    renderHealthScore(data.health_score);

    // ─── NEW: Smart Recommendations ───
    renderRecommendations(data.smart_recommendations);

    // ─── NEW: Delhi Government Compliance ───
    renderCompliance(data.compliance);
}

// ─── PDF Download ──────────────────────────────────────
document.getElementById("download-pdf-btn").addEventListener("click", async () => {
    if (!sessionId) return;
    const btn = document.getElementById("download-pdf-btn");
    btn.disabled = true;
    btn.textContent = "Generating...";

    try {
        const res = await fetch(`${API_BASE}/api/report/${sessionId}/pdf`);
        if (!res.ok) throw new Error("PDF generation failed");

        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `RECTIF-AI_Report_${sessionId}.pdf`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    } catch (e) {
        console.error("PDF download error:", e);
        alert("Failed to generate PDF. Please try again.");
    } finally {
        btn.disabled = false;
        btn.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="7 10 12 15 17 10"/>
                <line x1="12" y1="15" x2="12" y2="3"/>
            </svg>
            Download PDF
        `;
    }
});

// ─── Session History ───────────────────────────────────
async function loadSessionHistory() {
    try {
        const res = await fetch(`${API_BASE}/api/sessions`);
        if (!res.ok) return;
        const data = await res.json();
        const sessions = data.sessions || [];

        const container = document.getElementById("session-history-list");

        if (sessions.length === 0) {
            container.innerHTML = '<p class="empty-state">No past sessions yet. Upload documents to create your first session.</p>';
            return;
        }

        container.innerHTML = sessions.map((s) => {
            const status = s.overall_status || "PENDING";
            const statusClass =
                status === "APPROVED" ? "sh-approved" :
                status === "REVIEW_REQUIRED" ? "sh-review" :
                status === "REJECTED" ? "sh-rejected" : "sh-pending";
            const statusIcon =
                status === "APPROVED" ? "✅" :
                status === "REVIEW_REQUIRED" ? "⚠️" :
                status === "REJECTED" ? "❌" : "⏳";
            const score = s.confidence_score != null ? `${s.confidence_score}%` : "—";
            const date = s.created_at ? new Date(s.created_at).toLocaleString() : "—";

            return `
                <div class="session-item ${statusClass}" data-session="${s.session_id}">
                    <div class="session-item-left">
                        <span class="session-icon">${statusIcon}</span>
                        <div>
                            <div class="session-id">${s.session_id}</div>
                            <div class="session-date">${date} • ${s.total_documents} doc(s)</div>
                        </div>
                    </div>
                    <div class="session-item-right">
                        <span class="session-score">${score}</span>
                        <span class="session-status-label">${formatStatus(status)}</span>
                    </div>
                </div>
            `;
        }).join("");

        // Click to reload a past session's report
        container.querySelectorAll(".session-item").forEach((el) => {
            el.addEventListener("click", async () => {
                const sid = el.dataset.session;
                try {
                    const res = await fetch(`${API_BASE}/api/session/${sid}/report`);
                    if (!res.ok) return;
                    const reportData = await res.json();
                    sessionId = sid;
                    setActiveStep(4);
                    displayResults(reportData);
                } catch (e) {
                    console.error("Failed to load session report:", e);
                }
            });
        });

    } catch (e) {
        console.error("Failed to load session history:", e);
    }
}

// ─── Update Checklist ──────────────────────────────────
function updateChecklist(results) {
    const typesFound = results.map((r) => r.document_type);
    document.querySelectorAll(".checklist-item").forEach((item) => {
        const type = item.dataset.type;
        if (typesFound.includes(type)) {
            item.classList.add("checked");
            item.querySelector(".check-icon").textContent = "✓";
        } else {
            item.classList.remove("checked");
            item.querySelector(".check-icon").textContent = "○";
        }
    });
}

// ─── Formatting Utilities ──────────────────────────────
function formatDocType(type) {
    const map = {
        aadhaar: "Aadhaar Card",
        pan_card: "PAN Card",
        sale_deed: "Sale Deed",
        encumbrance_certificate: "Encumbrance Certificate",
        property_tax_receipt: "Property Tax Receipt",
        passport: "Passport",
        voter_id: "Voter ID",
        khata_certificate: "Khata Certificate",
        unknown: "Unknown Document",
    };
    return map[type] || type;
}

function formatFieldName(field) {
    return field
        .replace(/_/g, " ")
        .replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatStatus(status) {
    const map = {
        APPROVED: "All Documents Verified",
        REVIEW_REQUIRED: "Manual Review Required",
        REJECTED: "Verification Failed",
        PENDING: "Pending Analysis",
    };
    return map[status] || status;
}

// ═══════════════════════════════════════════════════════════
//  RECTIF-AI NEW FEATURES
// ═══════════════════════════════════════════════════════════

// ─── Health Score Gauge ─────────────────────────────────
function renderHealthScore(healthData) {
    if (!healthData) return;
    const container = document.getElementById("health-score-container");
    container.style.display = "flex";

    const score = healthData.score || 0;
    const grade = healthData.grade || "F";
    const breakdown = healthData.breakdown || {};
    const suggestions = healthData.suggestions || [];

    // Animate gauge arc
    const arc = document.getElementById("gauge-arc");
    const circumference = 534; // 2 * PI * 85
    const offset = circumference - (score / 100) * circumference;
    setTimeout(() => { arc.style.strokeDashoffset = offset; }, 100);

    // Color based on score
    let gaugeColor = "#ef4444"; // red
    if (score >= 80) gaugeColor = "#10b981"; // green
    else if (score >= 60) gaugeColor = "#f59e0b"; // yellow
    else if (score >= 40) gaugeColor = "#f97316"; // orange
    arc.style.stroke = gaugeColor;

    // Animate score counter
    const scoreEl = document.getElementById("gauge-score");
    let current = 0;
    const step = Math.ceil(score / 40);
    const counter = setInterval(() => {
        current = Math.min(current + step, score);
        scoreEl.textContent = current;
        if (current >= score) clearInterval(counter);
    }, 30);

    document.getElementById("gauge-grade").textContent = grade;
    document.getElementById("gauge-grade").style.color = gaugeColor;

    // Breakdown bars
    const breakdownEl = document.getElementById("health-breakdown");
    const breakdownLabels = {
        completeness: "Completeness",
        consistency: "Consistency",
        ocr_quality: "OCR Quality",
        field_coverage: "Field Coverage",
    };
    breakdownEl.innerHTML = Object.entries(breakdown).map(([key, val]) => `
        <div class="breakdown-item">
            <span class="breakdown-label">${breakdownLabels[key] || key}</span>
            <div class="breakdown-bar-bg">
                <div class="breakdown-bar-fill" style="width: 0%;" data-target="${val}"></div>
            </div>
            <span class="breakdown-value">${val}%</span>
        </div>
    `).join("");

    // Animate bars
    setTimeout(() => {
        breakdownEl.querySelectorAll(".breakdown-bar-fill").forEach(bar => {
            bar.style.width = bar.dataset.target + "%";
        });
    }, 200);

    // Suggestions
    const suggestionsEl = document.getElementById("health-suggestions");
    suggestionsEl.innerHTML = suggestions.map(s => `
        <div class="suggestion-item"><span>${s}</span></div>
    `).join("");
}

// ─── Smart Recommendations ──────────────────────────────
function renderRecommendations(recommendations) {
    const container = document.getElementById("smart-recommendations");
    if (!recommendations || recommendations.length === 0) {
        container.style.display = "none";
        return;
    }

    container.style.display = "block";
    container.innerHTML = `
        <h3 style="margin: 0 0 16px; font-size: 1rem;">🧠 AI Smart Recommendations</h3>
        ${recommendations.map(rec => {
            const confPercent = Math.round((rec.confidence || 0) * 100);
            const guidance = rec.correction_guidance || {};
            const stepsHtml = (guidance.steps || []).map((step, i) => `
                <div class="correction-step">
                    <div class="correction-step-num">${i + 1}</div>
                    <span>${step}</span>
                </div>
            `).join("");

            const portalBtn = guidance.portal_url
                ? `<a href="${guidance.portal_url}" target="_blank" class="fix-online-btn">🌐 Fix Online →</a>`
                : "";

            return `
                <div class="recommendation-card">
                    <div class="recommendation-header">
                        <span class="recommendation-title">⚠️ ${rec.incorrect_document_label || rec.incorrect_document} — ${formatFieldName(rec.field)} Mismatch</span>
                        <span class="recommendation-confidence">${confPercent}% confidence</span>
                    </div>
                    <p class="recommendation-reason">${rec.reason || ""}</p>
                    ${guidance.explanation ? `<p style="font-size:0.85rem; color: var(--warning); margin-bottom: 12px;">"${guidance.explanation}"</p>` : ""}
                    <div class="correction-accordion">
                        <button class="correction-toggle" onclick="this.nextElementSibling.classList.toggle('open')">
                            📋 How to Fix This →
                        </button>
                        <div class="correction-body">
                            ${stepsHtml}
                            <div class="correction-meta">
                                <div class="correction-meta-item">
                                    <div class="correction-meta-label">Portal</div>
                                    <div class="correction-meta-value">${guidance.portal_name || "N/A"}</div>
                                </div>
                                <div class="correction-meta-item">
                                    <div class="correction-meta-label">Fees</div>
                                    <div class="correction-meta-value">${guidance.fees || "N/A"}</div>
                                </div>
                                <div class="correction-meta-item">
                                    <div class="correction-meta-label">Processing Time</div>
                                    <div class="correction-meta-value">${guidance.processing_time || "N/A"}</div>
                                </div>
                                <div class="correction-meta-item">
                                    <div class="correction-meta-label">Offline Option</div>
                                    <div class="correction-meta-value">${guidance.offline_option || "N/A"}</div>
                                </div>
                            </div>
                            ${portalBtn}
                        </div>
                    </div>
                </div>
            `;
        }).join("")}
    `;
}

// ─── Chatbot ───────────────────────────────────────────
const chatFab = document.getElementById("chatbot-fab");
const chatPanel = document.getElementById("chatbot-panel");
const chatClose = document.getElementById("chatbot-close");
const chatInput = document.getElementById("chatbot-input");
const chatSend = document.getElementById("chatbot-send");
const chatMessages = document.getElementById("chatbot-messages");

chatFab.addEventListener("click", () => {
    chatPanel.style.display = chatPanel.style.display === "none" ? "flex" : "none";
});
chatClose.addEventListener("click", () => {
    chatPanel.style.display = "none";
});

function addChatMessage(text, role) {
    const div = document.createElement("div");
    div.className = `chat-msg ${role}`;
    div.innerHTML = `<p>${text}</p>`;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTypingIndicator() {
    const div = document.createElement("div");
    div.className = "chat-msg bot";
    div.id = "typing-indicator";
    div.innerHTML = `<div class="chat-typing"><span></span><span></span><span></span></div>`;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTypingIndicator() {
    const el = document.getElementById("typing-indicator");
    if (el) el.remove();
}

async function sendChatMessage() {
    const message = chatInput.value.trim();
    if (!message) return;

    addChatMessage(message, "user");
    chatInput.value = "";
    showTypingIndicator();

    try {
        const res = await fetch(`${API_BASE}/api/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: message,
                session_id: sessionId,
                language: currentLang,
            }),
        });
        const data = await res.json();
        removeTypingIndicator();
        addChatMessage(data.reply || "Sorry, I couldn't understand that.", "bot");
    } catch (e) {
        removeTypingIndicator();
        addChatMessage("Connection error. Please check if the server is running.", "bot");
    }
}

chatSend.addEventListener("click", sendChatMessage);
chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendChatMessage();
});

// ─── Delhi Government Compliance ───────────────────────
function renderCompliance(complianceData) {
    const container = document.getElementById("compliance-section");
    if (!complianceData) {
        container.style.display = "none";
        return;
    }

    container.style.display = "block";
    const grade = complianceData.compliance_grade || "?";
    const gradeClass = grade === "A" ? "grade-a" : grade === "B" ? "grade-b" : grade === "C" ? "grade-c" : "grade-f";
    const passed = complianceData.passed_checks || 0;
    const total = complianceData.total_checks || 0;

    const docSections = (complianceData.document_compliance || []).map(doc => {
        if (doc.status === "skipped") return "";
        const statusIcon = doc.status === "compliant" ? "✅" : doc.status === "non_compliant" ? "❌" : "⚠️";
        const checksHtml = (doc.checks || []).map(c => {
            const icon = c.status === "pass" ? "✅" : c.status === "fail" ? "❌" : "⚠️";
            return `<div class="compliance-check-item"><span class="compliance-check-icon">${icon}</span><span>${c.rule}: ${c.detail}</span></div>`;
        }).join("");

        return `
            <div class="compliance-doc-section">
                <div class="compliance-doc-title">
                    ${statusIcon} ${doc.display_name || doc.document_type}
                    <span class="compliance-doc-badge ${doc.status}">${doc.status.replace(/_/g, " ")}</span>
                </div>
                ${checksHtml}
            </div>
        `;
    }).join("");

    // Cross-document issues
    const crossIssues = (complianceData.overall_issues || []).map(c => {
        const icon = c.status === "pass" ? "✅" : c.status === "fail" ? "❌" : "⚠️";
        return `<div class="compliance-check-item"><span class="compliance-check-icon">${icon}</span><span><strong>${c.rule}:</strong> ${c.detail}</span></div>`;
    }).join("");

    // Delhi notes
    const notesHtml = (complianceData.delhi_specific_notes || []).map(note =>
        `<div class="compliance-note-item">${note}</div>`
    ).join("");

    container.innerHTML = `
        <div class="compliance-container">
            <div class="compliance-header">
                <span class="compliance-title">🏛️ Delhi Government Compliance Check</span>
                <span class="compliance-grade-badge ${gradeClass}">Grade ${grade} — ${passed}/${total} passed</span>
            </div>
            <div class="compliance-body">
                ${docSections}
                ${crossIssues ? `<div class="compliance-doc-section"><div class="compliance-doc-title">🔗 Cross-Document Checks</div>${crossIssues}</div>` : ""}
                ${notesHtml ? `<div class="compliance-notes"><div class="compliance-notes-title">📋 Delhi Property Registration Notes</div>${notesHtml}</div>` : ""}
            </div>
        </div>
    `;
}

// ─── Language Toggle ───────────────────────────────────
document.getElementById("lang-toggle").addEventListener("click", () => {
    currentLang = currentLang === "en" ? "hi" : "en";
    document.getElementById("lang-toggle").textContent = currentLang === "en" ? "🌐 EN" : "🌐 HI";
});

// ═══════════════════════════════════════════════════════════
//  FEATURE 2: VISUAL MISMATCH HIGHLIGHTING
// ═══════════════════════════════════════════════════════════
const previewModal = document.getElementById("preview-modal");
const previewCloseBtn = document.getElementById("modal-close");
const previewImage = document.getElementById("preview-image");
const previewOverlay = document.getElementById("preview-overlay");

if (previewCloseBtn) {
    previewCloseBtn.addEventListener("click", () => {
        previewModal.style.display = "none";
    });
}

function normalizeStr(s) {
    return (s || "").toString().toLowerCase().replace(/[^a-z0-9]/g, "");
}

document.addEventListener("click", (e) => {
    if (e.target.classList.contains("preview-btn")) {
        e.preventDefault();
        const docId = e.target.dataset.docId;
        openDocumentPreview(docId);
    }
});

function openDocumentPreview(docId) {
    if (!window.currentReportData || !window.currentReportData.documents) return;
    
    const docData = window.currentReportData.documents.find(d => d.document_id === docId);
    if (!docData) return;
    
    const fileObj = selectedFiles.find(f => f.name === docId);
    if (!fileObj) {
        alert("Original image file not found in memory. Please re-upload.");
        return;
    }
    
    const objectUrl = URL.createObjectURL(fileObj);
    previewImage.src = objectUrl;
    previewOverlay.innerHTML = "";
    previewModal.style.display = "flex";
    
    previewImage.onload = () => {
        const renderBoxes = () => {
            previewOverlay.innerHTML = "";
            const ocrDetails = docData.ocr_details || [];
            if (!ocrDetails.length) return;
            
            const natW = previewImage.naturalWidth;
            const natH = previewImage.naturalHeight;
            const dispW = previewImage.clientWidth;
            const dispH = previewImage.clientHeight;
            
            const scaleX = dispW / natW;
            const scaleY = dispH / natH;
            
            const containerW = previewImage.parentElement.clientWidth;
            const containerH = previewImage.parentElement.clientHeight;
            
            const offsetX = previewImage.offsetLeft;
            const offsetY = previewImage.offsetTop;

            const flags = window.currentReportData.flags || [];
            const fieldsWithFlags = flags
                .filter(f => f.documents_involved && f.documents_involved.includes(docId))
                .map(f => ({ field: f.field, severity: f.severity, message: f.message }));
                
            let fieldsToCheck = Object.values(docData.fields || {}).map(f => normalizeStr(f));
            
            ocrDetails.forEach(detail => {
                if (!detail.bbox || detail.bbox.length !== 4) return;
                
                const boxText = normalizeStr(detail.text);
                if (boxText.length < 3) return; 
                
                let colorClass = "";
                let titleMsg = `OCR: ${detail.text} (Conf: ${Math.round(detail.confidence*100)}%)`;
                
                let isExtracted = false;
                for (let fval of fieldsToCheck) {
                    if (boxText.includes(fval) || fval.includes(boxText)) {
                        isExtracted = true;
                        break;
                    }
                }
                
                let isFlagged = false;
                for (let flag of fieldsWithFlags) {
                    const fieldVal = normalizeStr(docData.fields[flag.field]);
                    if (fieldVal && (boxText.includes(fieldVal) || fieldVal.includes(boxText))) {
                        isFlagged = true;
                        titleMsg += `\n[FLAG] ${flag.message}`;
                        break;
                    }
                }
                
                if (isFlagged) {
                    colorClass = "box-red"; 
                } else if (detail.confidence < 0.70) {
                    colorClass = "box-yellow";
                } else if (isExtracted) {
                    colorClass = "box-green";
                } else {
                    return; // Ignore non-relevant text
                }
                
                const xMin = detail.bbox[0][0];
                const yMin = detail.bbox[0][1];
                const xMax = detail.bbox[2][0];
                const yMax = detail.bbox[2][1];
                
                const left = (xMin * scaleX) + offsetX;
                const top = (yMin * scaleY) + offsetY;
                const width = ((xMax - xMin) * scaleX);
                const height = ((yMax - yMin) * scaleY);
                
                const div = document.createElement("div");
                div.style.position = "absolute";
                div.style.left = `${left}px`;
                div.style.top = `${top}px`;
                div.style.width = `${width}px`;
                div.style.height = `${height}px`;
                div.title = titleMsg;
                
                if (colorClass === "box-red") {
                    div.style.border = "3px solid #ef4444";
                    div.style.backgroundColor = "rgba(239, 68, 68, 0.3)";
                    div.style.boxShadow = "0 0 10px rgba(239, 68, 68, 0.5)";
                } else if (colorClass === "box-green") {
                    div.style.border = "3px solid #10b981";
                    div.style.backgroundColor = "rgba(16, 185, 129, 0.2)";
                } else if (colorClass === "box-yellow") {
                    div.style.border = "3px solid #f59e0b";
                    div.style.backgroundColor = "rgba(245, 158, 11, 0.2)";
                }
                
                previewOverlay.appendChild(div);
            });
        };
        
        renderBoxes();
    };
}
