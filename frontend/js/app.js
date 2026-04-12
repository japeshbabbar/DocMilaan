/**
 * RECTIF-AI — Frontend Application Logic
 * Handles file upload, API communication, results display,
 * Health Score, Smart Recommendations, Chatbot, Fraud Detection,
 * Correction Guidance, and session history.
 */

// ─── Configuration ──────────────────────────────────────
const API_BASE = window.location.protocol === 'file:' ? 'http://127.0.0.1:8000' : window.location.origin;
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
// const serverStatus = document.getElementById("server-status");
const resultsSection = document.getElementById("results-container");
const healthPanel = document.getElementById("health-panel");

// ─── Server Health Check ────────────────────────────────
async function checkServer() {
    try {
        await fetch(`${API_BASE}/api/session/create`, { method: "POST" });
    } catch {
        console.warn("Server offline");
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
        clearBtn.style.display = "none";
        uploadBtn.innerHTML = `
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-right: 4px; vertical-align: text-bottom;">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            Upload Documents
        `;
        return;
    }

    clearBtn.style.display = "block";
    uploadBtn.innerHTML = `
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-right: 4px; vertical-align: text-bottom;">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
            <polyline points="17 8 12 3 7 8"/>
            <line x1="12" y1="3" x2="12" y2="15"/>
        </svg>
        Verify and Upload
    `;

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
    if (selectedFiles.length === 0) {
        // If there are no files, act as the upload trigger
        fileInput.click();
        return;
    }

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
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-right: 4px; vertical-align: text-bottom;">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17 8 12 3 7 8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
            Verify and Upload
        `;
    }
});

// ─── New Session Button ────────────────────────────────
const newSessionBtn = document.getElementById("new-session-btn");
if(newSessionBtn) {
    newSessionBtn.addEventListener("click", () => {
        sessionId = null;
        selectedFiles = [];
        renderFileList();
        if(resultsSection) resultsSection.style.display = "none";
        for (let i = 1; i <= 4; i++) {
            const el = document.getElementById(`step-${i}`);
            if(el) el.classList.remove("active", "completed");
        }
        const s1 = document.getElementById("step-1");
        if(s1) s1.classList.add("active");
    });
}

// ─── Step Indicator ────────────────────────────────────
function setActiveStep(step) {
    for (let i = 1; i <= 4; i++) {
        const el = document.getElementById(`step-${i}`);
        if(!el) continue;
        el.classList.remove("active", "completed");
        if (i < step) el.classList.add("completed");
        if (i === step) el.classList.add("active");
    }
}

// ─── Display Results ───────────────────────────────────
function displayResults(data) {
    window.currentReportData = data; 
    
    // Hide empty state
    const emptyState = document.getElementById("empty-state");
    if(emptyState) emptyState.style.display = "none";
    
    if(resultsSection) {
        resultsSection.style.display = "block";
    }

    const pipelineResults = data.documents || [];
    const flags = data.flags || [];

    // Show PDF download button & Health Panel
    const pdfBtn = document.getElementById("download-pdf-btn");
    if (sessionId && pdfBtn) {
        pdfBtn.style.display = "inline-flex";
    }
    if (healthPanel) {
        healthPanel.style.display = "block";
    }

    // Attempt Stats Update (if elements exist)
    const statTotal = document.getElementById("stat-total");
    if (statTotal) statTotal.textContent = pipelineResults.length;

    // Document Results Layout
    const resultsContainer = document.getElementById("document-results");
    if (resultsContainer) {
        resultsContainer.innerHTML = pipelineResults
            .map((result) => {
                const docType = formatDocType(result.document_type);
                const hasMissing = result.missing_fields.length > 0;
                const badgeClass = hasMissing ? "badge-warning" : "badge-success";
                const badgeText = hasMissing ? "Needs Review" : "Verified";
                
                const fraud = result.fraud_analysis || {};
                const fraudLevel = (fraud.risk_level || "LOW").toUpperCase();
                const isFraud = fraudLevel !== "LOW";
                
                const fieldsHtml = Object.entries(result.fields)
                    .map(
                        ([key, val]) => `
                        <tr>
                            <td class="field-name">${formatFieldName(key)}</td>
                            <td class="field-value">${val || "—"}</td>
                        </tr>
                    `
                    ).join("");

                return `
                    <div class="panel" style="margin-bottom: 24px;">
                        <div class="panel-header">
                            <h3 class="panel-title">${docType} <span style="font-size:12px; font-weight:normal; color:var(--text-muted);">ID: ${result.document_id}</span></h3>
                            <div style="display:flex; gap:12px; align-items:center;">
                                <span class="badge ${badgeClass}">${badgeText}</span>
                                ${isFraud ? `<span class="badge badge-danger">High Risk</span>` : `<span class="badge badge-success">Low Risk</span>`}
                                <button class="btn btn-secondary preview-btn" data-doc-id="${result.document_id}">👁️ View Audit</button>
                            </div>
                        </div>
                        <div class="panel-body" style="padding: 0;">
                            <table class="data-table">
                                <tbody>
                                    ${fieldsHtml}
                                </tbody>
                            </table>
                            ${hasMissing ? `<div style="padding:12px 16px; background:#fffbea; color:#b45309; font-size:13px; border-top:1px solid var(--border-light);">⚠️ <strong>Missing Fields:</strong> ${result.missing_fields.map(formatFieldName).join(", ")}</div>` : ''}
                        </div>
                    </div>
                `;
            })
            .join("");
    }

    // Flags
    const flagsContainer = document.getElementById("validation-flags");
    if (flagsContainer) {
        if (flags.length > 0) {
            flagsContainer.innerHTML =
                `<h3 style="margin: 20px 0 12px; font-size: 1rem;">🚩 Workflow Alerts</h3>` +
                flags
                    .map((flag) => {
                        const isDanger = flag.severity === "critical" || flag.severity === "high";
                        const isWarning = flag.severity === "medium";
                        const bgClass = isDanger ? "alert-danger" : isWarning ? "alert-warning" : "alert-primary";
                        const icon = isDanger ? "🛑" : "⚠️";
                        
                        return `
                            <div class="alert ${bgClass}">
                                <div class="alert-icon">${icon}</div>
                                <div class="alert-content">
                                    <h4>${flag.severity.toUpperCase()} ALERT: ${flag.flag_type}</h4>
                                    <p>${flag.message}</p>
                                    <p style="font-size:11px; margin-top:4px;">Affected: ${(flag.documents_involved || []).join(", ")}</p>
                                </div>
                            </div>
                        `;
                    })
                    .join("");
        } else {
            flagsContainer.innerHTML = "";
        }
    }

    // Bypass elements that were removed from the enterprise dashboard
    const statusContainer = document.getElementById("overall-status");
    if (statusContainer) statusContainer.style.display = "none";

    if (typeof updateChecklist === "function") {
        try { updateChecklist(pipelineResults); } catch(e){}
    }

    // Health Score & Compliance metrics
    if (typeof renderHealthScore === "function") renderHealthScore(data.health_score);
    
    // We intentionally don't render Recommendations globally here anymore. They are rendered contextually inside the modal.

    if (typeof renderCompliance === "function") renderCompliance(data.compliance);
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
    if (container) container.style.display = "flex";

    const score = healthData.score || 0;
    const grade = healthData.grade || "F";
    const breakdown = healthData.breakdown || {};
    const suggestions = healthData.suggestions || [];

    // Animate gauge arc
    const arc = document.getElementById("gauge-arc");
    let gaugeColor = "#ef4444"; // red
    if (score >= 80) gaugeColor = "#10b981"; // green
    else if (score >= 60) gaugeColor = "#f59e0b"; // yellow
    else if (score >= 40) gaugeColor = "#f97316"; // orange

    if (arc) {
        const circumference = 534; // 2 * PI * 85
        const offset = circumference - (score / 100) * circumference;
        setTimeout(() => { arc.style.strokeDashoffset = offset; }, 100);
        arc.style.stroke = gaugeColor;
    }

    // Animate score counter
    const scoreEl = document.getElementById("gauge-score");
    if (scoreEl) {
        let current = 0;
        const step = Math.ceil(score / 40) || 1;
        const counter = setInterval(() => {
            current = Math.min(current + step, score);
            scoreEl.textContent = current;
            if (current >= score) clearInterval(counter);
        }, 30);
    }

    const gradeEl = document.getElementById("gauge-grade");
    if (gradeEl) {
        gradeEl.textContent = grade;
        gradeEl.style.color = gaugeColor;
    }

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
    if (suggestionsEl) {
        suggestionsEl.innerHTML = suggestions.map(s => `
            <div class="suggestion-item"><span>${s}</span></div>
        `).join("");
    }
}

// ─── Smart Recommendations ──────────────────────────────
function renderRecommendations(recommendations, containerOverride) {
    const container = containerOverride || document.getElementById("smart-recommendations");
    if (!container) return;
    
    if (!recommendations || recommendations.length === 0) {
        container.style.display = "none";
        return;
    }

    container.style.display = "block";
    container.innerHTML = `
        <h4 style="margin: 0 0 16px; font-size: 14px; border-bottom: 1px solid #cbd5e1; padding-bottom: 8px;">🧠 AI Actions Required</h4>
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
                ? `<a href="${guidance.portal_url}" target="_blank" class="btn btn-primary" style="margin-top: 12px; width: 100%;">🌐 Execute Fix Online →</a>`
                : "";

            return `
                <div class="alert alert-warning" style="flex-direction: column; gap: 12px;">
                    <div>
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <strong>${rec.incorrect_document_label || rec.incorrect_document} — ${formatFieldName(rec.field)} Mismatch</strong>
                            <span class="badge badge-warning">${confPercent}% confidence</span>
                        </div>
                        <p style="font-size: 13px; margin-top: 6px;">${rec.reason || ""}</p>
                    </div>
                    
                    <div class="accordion">
                        <div class="accordion-header" onclick="this.nextElementSibling.classList.toggle('open')">
                            <span>📋 View Correction Workflow</span>
                            <span>▼</span>
                        </div>
                        <div class="accordion-content">
                            ${stepsHtml}
                            <table class="data-table" style="margin-top: 12px;">
                                <tbody>
                                    <tr><td>Portal</td><td>${guidance.portal_name || "N/A"}</td></tr>
                                    <tr><td>Fees</td><td>${guidance.fees || "N/A"}</td></tr>
                                    <tr><td>Processing</td><td>${guidance.processing_time || "N/A"}</td></tr>
                                    <tr><td>Offline</td><td>${guidance.offline_option || "N/A"}</td></tr>
                                </tbody>
                            </table>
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
    
    if (typeof marked !== 'undefined') {
        div.innerHTML = marked.parse(text);
    } else {
        div.innerHTML = `<p>${text.replace(/\n/g, '<br>')}</p>`;
    }
    
    document.getElementById("chatbot-messages").appendChild(div);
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
    
    // Populate Extracted Content Table
    const tableBody = document.querySelector("#preview-extracted-table tbody");
    if (tableBody) {
        tableBody.innerHTML = Object.entries(docData.fields || {}).map(([key, val]) => {
            const hasMissing = docData.missing_fields && docData.missing_fields.includes(key);
            const status = hasMissing ? '<span class="badge badge-warning">Missing</span>' : '<span class="badge badge-success">OK</span>';
            return `<tr><td class="field-name">${formatFieldName(key)}</td><td class="field-value">${val || "—"}</td><td>${status}</td></tr>`;
        }).join("");
    }

    // Populate Target Recommendations
    const recContainer = document.getElementById("preview-smart-recommendations");
    if (recContainer && window.currentReportData.smart_recommendations) {
        const docRecs = window.currentReportData.smart_recommendations.filter(r => 
            r.incorrect_document === docData.document_type || r.incorrect_document_label === docData.document_type || docData.document_id.includes(r.incorrect_document)
        );
        if(docRecs.length > 0) {
            recContainer.style.display = "block";
            renderRecommendations(docRecs, recContainer);
        } else {
            recContainer.style.display = "none";
            recContainer.innerHTML = "";
        }
    }
    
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
