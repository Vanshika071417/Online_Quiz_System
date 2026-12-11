// Main Application Controller & View Router

window.currentView = "login";

window.switchView = function(viewName) {
  const currentUser = window.authManager ? window.authManager.getCurrentUser() : null;

  // 1. Unauthenticated Guard: Redirect any unauthorized attempt to login screen
  if (!currentUser) {
    viewName = "login";
  } else if (viewName === "login") {
    // If authenticated user attempts to visit login screen, route to their default view
    const role = (currentUser.role || "student").toLowerCase();
    if (role === "admin") {
      viewName = "admin-panel";
    } else if (role === "faculty" || role === "instructor" || role === "examiner" || role === "teacher") {
      viewName = "examiner";
    } else {
      viewName = "student-lobby";
    }
  } else {
    // 2. Role-based Access Guards (mirrors desktop application)
    const role = (currentUser.role || "student").toLowerCase();
    if (role === "student" || role === "learner") {
      if (viewName === "examiner" || viewName === "builder" || viewName === "admin-panel") {
        if (typeof window.showToast === "function") {
          window.showToast("Access Restricted: That area is reserved for faculty and admin accounts.", "danger");
        }
        viewName = "student-lobby";
      }
    } else if (role === "faculty" || role === "instructor" || role === "examiner" || role === "teacher") {
      if (viewName === "student-lobby" || viewName === "exam-arena" || viewName === "admin-panel") {
        if (typeof window.showToast === "function") {
          window.showToast("Faculty Mode: That area is not enabled for examiner accounts.", "info");
        }
        viewName = "examiner";
      }
    }
  }

  window.currentView = viewName;
  document.querySelectorAll(".view-section").forEach(sec => {
    sec.classList.remove("active");
  });

  const target = document.getElementById(`view-${viewName}`);
  if (target) {
    target.classList.add("active");
  }

  // Update navbar role tabs
  const studentBtn = document.getElementById("tabBtnStudent");
  const examinerBtn = document.getElementById("tabBtnExaminer");
  const groupsBtn = document.getElementById("tabBtnGroups");
  const adminBtn = document.getElementById("tabBtnAdmin");

  if (viewName === "student-lobby" || viewName === "exam-arena" || viewName === "result") {
    studentBtn?.classList.add("active");
    examinerBtn?.classList.remove("active");
    groupsBtn?.classList.remove("active");
    adminBtn?.classList.remove("active");
  } else if (viewName === "examiner" || viewName === "builder") {
    examinerBtn?.classList.add("active");
    studentBtn?.classList.remove("active");
    groupsBtn?.classList.remove("active");
    adminBtn?.classList.remove("active");
    if (viewName === "examiner" && window.examinerStudio) {
      window.examinerStudio.renderQuizCatalog();
      window.examinerStudio.loadSubmissionsRoster();
    }
  } else if (viewName === "groups") {
    groupsBtn?.classList.add("active");
    studentBtn?.classList.remove("active");
    examinerBtn?.classList.remove("active");
    adminBtn?.classList.remove("active");
    window.groupsManager?.init();
  } else if (viewName === "admin-panel") {
    adminBtn?.classList.add("active");
    studentBtn?.classList.remove("active");
    examinerBtn?.classList.remove("active");
    groupsBtn?.classList.remove("active");
    if (window.adminPanel) {
      window.adminPanel.loadAllData();
    }
  } else if (viewName === "login") {
    studentBtn?.classList.remove("active");
    examinerBtn?.classList.remove("active");
    groupsBtn?.classList.remove("active");
    adminBtn?.classList.remove("active");
  }

  window.scrollTo({ top: 0, behavior: "smooth" });
};

// -------------------------------------------------------------
// Authentication Portal Handlers (Web Mirror of Desktop App)
// -------------------------------------------------------------

window.switchAuthTab = function(tab) {
  const tabSignIn = document.getElementById("authTabSignIn");
  const tabRegister = document.getElementById("authTabRegister");
  const formSignIn = document.getElementById("authFormSignIn");
  const formRegister = document.getElementById("authFormRegister");
  const loginStatus = document.getElementById("loginStatusMsg");
  const regStatus = document.getElementById("regStatusMsg");

  if (loginStatus) loginStatus.textContent = "";
  if (regStatus) regStatus.textContent = "";

  if (tab === "signin") {
    tabSignIn?.classList.add("active");
    tabRegister?.classList.remove("active");
    if (formSignIn) formSignIn.style.display = "block";
    if (formRegister) formRegister.style.display = "none";
  } else {
    tabRegister?.classList.add("active");
    tabSignIn?.classList.remove("active");
    if (formSignIn) formSignIn.style.display = "none";
    if (formRegister) formRegister.style.display = "block";
  }
};

window.togglePasswordVisibility = function(inputId, btnId) {
  const input = document.getElementById(inputId);
  const btn = document.getElementById(btnId);
  if (!input) return;

  if (input.type === "password") {
    input.type = "text";
    if (btn) btn.textContent = "🙈";
  } else {
    input.type = "password";
    if (btn) btn.textContent = "👁️";
  }
};

window.quickLoginDemo = async function(username, password) {
  const usernameInput = document.getElementById("loginUsername");
  const passwordInput = document.getElementById("loginPassword");
  if (usernameInput) usernameInput.value = username;
  if (passwordInput) passwordInput.value = password;

  const statusMsg = document.getElementById("loginStatusMsg");
  if (statusMsg) {
    statusMsg.style.color = "var(--accent-cyan)";
    statusMsg.textContent = `⚡ Authenticating ${username}...`;
  }

  try {
    const user = await window.authManager.login(username, password);
    if (statusMsg) statusMsg.textContent = "";
    const role = (user.role || "student").toLowerCase();
    if (role === "admin") {
      window.switchView("admin-panel");
    } else if (role === "faculty" || role === "instructor" || role === "examiner" || role === "teacher") {
      window.switchView("examiner");
    } else {
      window.switchView("student-lobby");
      window.checkPendingQrQuiz?.();
    }
    window.checkPendingGroupInvite?.();
    window.showToast?.(`Welcome back, ${user.full_name}! ID: ${user.member_code || user.role.toUpperCase()}`, "success");
  } catch (err) {
    if (statusMsg) {
      statusMsg.style.color = "#ef4444";
      statusMsg.textContent = err.message || "Failed to authenticate.";
    }
  }
};

window.handleWebSignInSubmit = async function(e) {
  if (e && e.preventDefault) e.preventDefault();
  const username = document.getElementById("loginUsername")?.value.trim();
  const password = document.getElementById("loginPassword")?.value.trim();
  const statusMsg = document.getElementById("loginStatusMsg");
  const submitBtn = document.getElementById("signInSubmitBtn");

  if (statusMsg) {
    statusMsg.style.color = "var(--accent-cyan)";
    statusMsg.textContent = "Authenticating credentials...";
  }
  if (submitBtn) submitBtn.disabled = true;

  try {
    const user = await window.authManager.login(username, password);
    if (statusMsg) statusMsg.textContent = "";
    const role = (user.role || "student").toLowerCase();
    if (role === "admin") {
      window.switchView("admin-panel");
    } else if (role === "faculty" || role === "instructor" || role === "examiner" || role === "teacher") {
      window.switchView("examiner");
    } else {
      window.switchView("student-lobby");
      window.checkPendingQrQuiz?.();
    }
    window.checkPendingGroupInvite?.();
    window.showToast?.(`Welcome back, ${user.full_name}! ID: ${user.member_code || ""}`, "success");
  } catch (err) {
    if (statusMsg) {
      statusMsg.style.color = "#ef4444";
      statusMsg.textContent = err.message || "Invalid credentials.";
    }
  } finally {
    if (submitBtn) submitBtn.disabled = false;
  }
};

window.handleWebRegisterSubmit = async function(e) {
  if (e && e.preventDefault) e.preventDefault();
  const fullName = document.getElementById("regFullName")?.value.trim();
  const username = document.getElementById("regUsername")?.value.trim();
  const password = document.getElementById("regPassword")?.value.trim();
  const role = document.getElementById("regRole")?.value || "student";
  const dept = document.getElementById("regDept")?.value.trim() || "Computer Science";
  const statusMsg = document.getElementById("regStatusMsg");
  const submitBtn = document.getElementById("regSubmitBtn");

  if (statusMsg) {
    statusMsg.style.color = "var(--accent-cyan)";
    statusMsg.textContent = "Creating account...";
  }
  if (submitBtn) submitBtn.disabled = true;

  try {
    const user = await window.authManager.register(username, password, role, fullName, dept);
    if (statusMsg) statusMsg.textContent = "";
    const userRole = (user.role || "student").toLowerCase();
    if (userRole === "faculty" || userRole === "instructor" || userRole === "examiner" || userRole === "teacher") {
      window.switchView("examiner");
    } else {
      window.switchView("student-lobby");
      window.checkPendingQrQuiz?.();
    }
    window.checkPendingGroupInvite?.();
    window.showToast?.(`Account registered! Welcome, ${user.full_name} (${user.member_code || ""}).`, "success");
  } catch (err) {
    if (statusMsg) {
      statusMsg.style.color = "#ef4444";
      statusMsg.textContent = err.message || "Registration failed.";
    }
  } finally {
    if (submitBtn) submitBtn.disabled = false;
  }
};

window.showToast = function(message, type = "info") {
  const container = document.getElementById("toastContainer");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span>${type === 'success' ? '✅' : (type === 'danger' ? '⚠️' : 'ℹ️')}</span>
    <span>${message}</span>
  `;

  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(50px)";
    setTimeout(() => toast.remove(), 300);
  }, 4000);
};

// Format & Evaluate Optional Quiz Live/End Schedule
window.formatScheduleTime = function(val) {
  if (!val) return "";
  const d = new Date(String(val).trim().replace(" ", "T"));
  if (isNaN(d.getTime())) return String(val);
  return d.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
};

window.getQuizScheduleStatus = function(quiz) {
  const rawFrom = (quiz?.liveFrom || "").trim();
  const rawUntil = (quiz?.liveUntil || "").trim();
  const startDt = rawFrom ? new Date(rawFrom.replace(" ", "T")) : null;
  const endDt = rawUntil ? new Date(rawUntil.replace(" ", "T")) : null;
  const startMs = startDt && !isNaN(startDt.getTime()) ? startDt.getTime() : null;
  const endMs = endDt && !isNaN(endDt.getTime()) ? endDt.getTime() : null;

  if (!startMs && !endMs) {
    return { state: "always", canStart: true, badge: "", badgeClass: "", detail: "Always Live", startMs: null, endMs: null };
  }
  const nowMs = Date.now();
  if (startMs && nowMs < startMs) {
    return {
      state: "upcoming",
      canStart: false,
      badge: "🕒 Upcoming",
      badgeClass: "badge-warning",
      detail: `Opens ${window.formatScheduleTime(rawFrom)}`,
      startMs,
      endMs
    };
  }
  if (endMs && nowMs > endMs) {
    return {
      state: "ended",
      canStart: false,
      badge: "⛔ Ended",
      badgeClass: "badge-danger",
      detail: `Closed ${window.formatScheduleTime(rawUntil)}`,
      startMs,
      endMs
    };
  }
  const detail = endMs
    ? `Ends ${window.formatScheduleTime(rawUntil)}`
    : `Live since ${window.formatScheduleTime(rawFrom)}`;
  return {
    state: "live",
    canStart: true,
    badge: "🟢 Live Now",
    badgeClass: "badge-success",
    detail,
    startMs,
    endMs
  };
};

// Render Student Quiz Cards
function renderStudentCatalog() {
  const container = document.getElementById("studentQuizCatalog");
  if (!container) return;

  const quizzes = quizStorage.getQuizzes();
  container.innerHTML = "";

  quizzes.forEach(quiz => {
    const sched = window.getQuizScheduleStatus(quiz);
    const schedBadgeHtml = sched.state !== "always"
      ? `<span class="badge ${sched.badgeClass}">${sched.badge}</span>`
      : "";
    const schedDetailHtml = sched.state !== "always"
      ? `<div style="font-size:0.78rem; color:var(--text-muted); margin-top:0.55rem; font-weight:600;">📅 ${sched.detail}</div>`
      : "";
    const btnHtml = sched.canStart
      ? `<button class="btn btn-cyan" onclick="openStartExamModal('${quiz.id}')">Start Quiz ⚡</button>`
      : `<button class="btn btn-secondary" disabled style="opacity:0.65; cursor:not-allowed;">${sched.state === "upcoming" ? `🕒 ${sched.detail}` : "⛔ Quiz Ended"}</button>`;

    const card = document.createElement("div");
    card.className = "card card-interactive quiz-card";
    card.innerHTML = `
      <div>
        <div class="quiz-card-tags">
          <span class="badge badge-cyan">${quiz.category || 'Engineering'}</span>
          ${schedBadgeHtml}
          ${(quiz.tags || []).slice(0, 2).map(t => `<span class="badge badge-indigo">${t}</span>`).join('')}
        </div>
        <h3 class="quiz-card-title">${quiz.title}</h3>
        <p class="quiz-card-desc">${quiz.description || 'Test your proficiency with challenging questions.'}</p>
        <div class="quiz-info-chips">
          <div class="info-chip"><span>❓</span> ${quiz.questions.length} Questions</div>
          <div class="info-chip"><span>⏱️</span> ${quiz.durationMinutes} Minutes</div>
          <div class="info-chip"><span>🎯</span> Pass: ${quiz.passingScore}%</div>
        </div>
        ${schedDetailHtml}
      </div>
      ${btnHtml}
    `;
    container.appendChild(card);
  });
}

// Start Exam Modal
let pendingExamQuizId = null;

window.openStartExamModal = function(quizId) {
  pendingExamQuizId = quizId;
  const quizzes = quizStorage.getQuizzes();
  const quiz = quizzes.find(q => q.id === quizId);
  if (!quiz) return;

  const sched = window.getQuizScheduleStatus(quiz);
  if (!sched.canStart) {
    window.showToast(
      sched.state === "upcoming"
        ? `This quiz is not live yet (${sched.detail}).`
        : `This quiz has ended (${sched.detail}).`,
      "warning"
    );
    return;
  }

  document.getElementById("startModalQuizTitle").textContent = quiz.title;
  document.getElementById("startModalDuration").textContent = `${quiz.durationMinutes} mins`;
  document.getElementById("startModalQuestions").textContent = `${quiz.questions.length}`;

  const modal = document.getElementById("startExamModal");
  if (modal) modal.classList.add("open");
};

window.closeStartExamModal = function() {
  const modal = document.getElementById("startExamModal");
  if (modal) modal.classList.remove("open");
};

window.confirmAndBeginExam = function() {
  const nameInput = document.getElementById("candidateNameInput");
  const name = nameInput.value.trim() || "Candidate";
  const fullscreenCheck = document.getElementById("fullscreenCheckbox");

  const quizzes = quizStorage.getQuizzes();
  const found = quizzes.find(q => q.id === pendingExamQuizId);
  if (!found) return;

  const sched = window.getQuizScheduleStatus(found);
  if (!sched.canStart) {
    closeStartExamModal();
    window.showToast(
      sched.state === "upcoming"
        ? `Quiz is not live yet (${sched.detail}).`
        : `Quiz window has closed (${sched.detail}).`,
      "warning"
    );
    return;
  }

  if (fullscreenCheck && fullscreenCheck.checked) {
    if (document.documentElement.requestFullscreen) {
      document.documentElement.requestFullscreen().catch(() => {});
    }
  }

  const quiz = JSON.parse(JSON.stringify(found));
  const shuffleCheck = document.getElementById("shuffleQuestionsCheckbox");
  if (shuffleCheck && shuffleCheck.checked && Array.isArray(quiz.questions)) {
    for (let i = quiz.questions.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [quiz.questions[i], quiz.questions[j]] = [quiz.questions[j], quiz.questions[i]];
    }
  }

  closeStartExamModal();
  document.getElementById("examHeaderQuizTitle").textContent = quiz.title;
  quizEngine.startQuiz(quiz, name);
  window.switchView("exam-arena");
  window.showToast(`Welcome ${name}! Quiz started.`, "success");
};

// Leaderboard & Student Attempt History Modal
window._lbCache = [];
window._lbActiveTab = "leaderboard";

window.openLeaderboardHistoryModal = async function() {
  const modal = document.getElementById("leaderboardHistoryModal");
  if (!modal) return;
  modal.classList.add("open");
  const bodyEl = document.getElementById("leaderboardHistoryBody");
  if (bodyEl) {
    bodyEl.innerHTML = `<div style="text-align:center; padding:2rem; color:var(--text-muted);">⏳ Loading leaderboard &amp; attempt history...</div>`;
  }

  let attempts = (window.quizStorage?.getAttempts() || []).slice();
  if (window.cloudSync?.isEnabled()) {
    try {
      const synced = await window.cloudSync.pullAttempts();
      if (Array.isArray(synced)) attempts = synced.slice();
    } catch (e) {}
  }
  try {
    const res = await fetch("/api/teacher/reports");
    if (res.ok) {
      const serverRows = await res.json();
      const byId = new Map();
      attempts.forEach(a => byId.set(a.id, a));
      serverRows.forEach(r => byId.set(r.id, r));
      attempts = Array.from(byId.values());
    }
  } catch (e) { /* offline fallback */ }

  window._lbCache = attempts;
  window.switchLeaderboardTab(window._lbActiveTab || "leaderboard");
};

window.closeLeaderboardHistoryModal = function() {
  document.getElementById("leaderboardHistoryModal")?.classList.remove("open");
};

window.switchLeaderboardTab = function(tab) {
  window._lbActiveTab = tab;
  const btnLb = document.getElementById("lbTabBtnLeaderboard");
  const btnHist = document.getElementById("lbTabBtnHistory");
  if (btnLb && btnHist) {
    btnLb.className = tab === "leaderboard" ? "btn btn-cyan btn-sm" : "btn btn-secondary btn-sm";
    btnHist.className = tab === "history" ? "btn btn-cyan btn-sm" : "btn btn-secondary btn-sm";
  }

  const bodyEl = document.getElementById("leaderboardHistoryBody");
  if (!bodyEl) return;
  const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const attempts = window._lbCache || [];

  if (tab === "leaderboard") {
    const ranked = [...attempts].sort((a, b) => (b.percentage - a.percentage) || (b.score - a.score)).slice(0, 15);
    if (ranked.length === 0) {
      bodyEl.innerHTML = `<div style="text-align:center; padding:2rem; color:var(--text-muted);">No quiz submissions yet. Complete a quiz to claim #1 on the leaderboard!</div>`;
      return;
    }
    bodyEl.innerHTML = `
      <div class="table-responsive">
        <table class="roster-table">
          <thead>
            <tr>
              <th>Rank</th>
              <th>Student</th>
              <th>Quiz</th>
              <th>Marks</th>
              <th>Attempted</th>
              <th>Score</th>
            </tr>
          </thead>
          <tbody>
            ${ranked.map((r, i) => {
              const medal = i === 0 ? "🥇" : (i === 1 ? "🥈" : (i === 2 ? "🥉" : `#${i + 1}`));
              const totalQ = Number(r.totalQuestions || 0);
              const attQ = typeof r.attemptedQuestions === "number" ? r.attemptedQuestions : totalQ;
              return `
                <tr>
                  <td><strong>${medal}</strong></td>
                  <td><strong>${esc(r.studentName || r.candidateName || "Candidate")}</strong></td>
                  <td>${esc(r.quizTitle || "Quiz")}</td>
                  <td>${r.score ?? 0} / ${totalQ}</td>
                  <td>${attQ} / ${totalQ}</td>
                  <td><strong style="color:${r.passed ? '#10b981' : '#ef4444'};">${r.percentage ?? 0}%</strong></td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
    `;
  } else {
    const user = window.authManager ? window.authManager.getCurrentUser() : null;
    const uname = (user?.username || "").toLowerCase();
    const fname = (user?.full_name || "").toLowerCase();
    const mine = attempts.filter(a => {
      const s = (a.studentName || a.candidateName || "").toLowerCase();
      return !user || (fname && s === fname) || (uname && s === uname) || s === "candidate";
    }).sort((a, b) => new Date(b.submittedAt || 0) - new Date(a.submittedAt || 0));

    if (mine.length === 0) {
      bodyEl.innerHTML = `<div style="text-align:center; padding:2rem; color:var(--text-muted);">You haven't completed any quizzes yet.</div>`;
      return;
    }
    bodyEl.innerHTML = `
      <div class="table-responsive">
        <table class="roster-table">
          <thead>
            <tr>
              <th>Quiz</th>
              <th>Marks</th>
              <th>Attempted</th>
              <th>Result</th>
              <th>Date</th>
              <th>Certificate</th>
            </tr>
          </thead>
          <tbody>
            ${mine.map(r => {
              const totalQ = Number(r.totalQuestions || 0);
              const attQ = typeof r.attemptedQuestions === "number" ? r.attemptedQuestions : totalQ;
              const sName = String(r.studentName || r.candidateName || "Candidate").replace(/'/g, "\\'");
              const qTitle = String(r.quizTitle || "Quiz").replace(/'/g, "\\'");
              return `
                <tr>
                  <td><strong>${esc(r.quizTitle || "Quiz")}</strong></td>
                  <td>${r.score ?? 0} / ${totalQ}</td>
                  <td>${attQ} / ${totalQ}</td>
                  <td><span class="badge ${r.passed ? 'badge-success' : 'badge-danger'}">${r.percentage ?? 0}% ${r.passed ? 'PASSED' : 'FAILED'}</span></td>
                  <td style="font-size:0.8rem; color:var(--text-muted);">${r.submittedAt ? esc(new Date(r.submittedAt).toLocaleString()) : "Recent"}</td>
                  <td><button class="btn btn-secondary btn-sm" onclick="generateCertificate('${sName}', '${qTitle}', ${r.percentage ?? 0})">📜 Cert</button></td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
    `;
  }
};

// Cloud Settings Modal
window.updateCloudStatusBanner = function(text = null, isOk = true) {
  const banner = document.getElementById("cloudStatusBanner");
  if (!banner) return;
  const cfg = quizStorage.getCloudConfig() || {};
  const lastSync = cfg.lastSyncAt ? ` • Last synced ${new Date(cfg.lastSyncAt).toLocaleTimeString()}` : "";
  banner.textContent = text || `🟢 Firebase RTDB connected: ${cfg.databaseUrl || ""}${lastSync}`;
  banner.style.color = isOk ? "var(--accent-success)" : "var(--accent-danger)";
  banner.style.borderColor = isOk ? "rgba(16, 185, 129, 0.35)" : "rgba(239, 68, 68, 0.35)";
  banner.style.background = isOk ? "rgba(16, 185, 129, 0.12)" : "rgba(239, 68, 68, 0.10)";
};

window.openCloudSettingsModal = function() {
  const user = window.authManager?.getCurrentUser();
  if (!user || (user.role || "").toLowerCase() !== "admin") {
    window.showToast?.("Cloud Sync Settings are restricted to Administrators.", "warning");
    return;
  }
  const modal = document.getElementById("cloudSettingsModal");
  const config = quizStorage.getCloudConfig();
  if (config) {
    document.getElementById("cloudProjectId").value = config.databaseUrl || config.projectId || "";
    document.getElementById("cloudApiKey").value = config.apiKey || "";
  }
  window.updateCloudStatusBanner();
  if (modal) modal.classList.add("open");
};

window.closeCloudSettingsModal = function() {
  const modal = document.getElementById("cloudSettingsModal");
  if (modal) modal.classList.remove("open");
};

window.testCloudConnection = async function() {
  const databaseUrl = document.getElementById("cloudProjectId").value.trim();
  const apiKey = document.getElementById("cloudApiKey").value.trim();
  quizStorage.setCloudConfig({ databaseUrl, apiKey, enabled: true });
  window.updateCloudStatusBanner("⏳ Testing Firebase Realtime Database connection...", true);
  const res = await window.cloudSync.testConnection();
  if (res.ok) {
    window.updateCloudStatusBanner(`🟢 Connected to ${res.url} (${res.latencyMs} ms)`, true);
    window.showToast(`Firebase RTDB connected (${res.latencyMs} ms)!`, "success");
  } else {
    window.updateCloudStatusBanner(`🔴 Connection failed: ${res.error}`, false);
    window.showToast(`Firebase connection error: ${res.error}`, "danger");
  }
};

window.syncCloudNow = async function() {
  window.updateCloudStatusBanner("🔄 Syncing quizzes, attempts, users & groups with Firebase...", true);
  const res = await window.cloudSync.syncAll();
  if (res.ok) {
    renderStudentCatalog();
    examinerStudio.init();
    window.groupsManager?.render();
    window.adminPanel?.loadAllData();
    const c = res.counts || {};
    window.updateCloudStatusBanner(`🟢 Synced ${c.quizzes || 0} quizzes, ${c.attempts || 0} attempts, ${c.groups || 0} groups`, true);
    window.showToast("Cloud sync complete!", "success");
  } else {
    window.updateCloudStatusBanner(`🔴 Sync failed: ${res.error}`, false);
    window.showToast(`Sync failed: ${res.error}`, "danger");
  }
};

window.resetDefaultCloudConfig = function() {
  const cfg = window.cloudSync.resetDefaultConfig();
  document.getElementById("cloudProjectId").value = cfg.databaseUrl;
  document.getElementById("cloudApiKey").value = "";
  window.updateCloudStatusBanner(`🟢 Reset to default Firebase URL: ${cfg.databaseUrl}`, true);
  window.showToast("Restored default Firebase Realtime Database URL.", "info");
};

window.saveCloudConfig = async function() {
  const databaseUrl = document.getElementById("cloudProjectId").value.trim();
  const apiKey = document.getElementById("cloudApiKey").value.trim();
  quizStorage.setCloudConfig({ databaseUrl, apiKey, enabled: true });
  window.showToast("Firebase configuration saved — syncing...", "success");
  await window.syncCloudNow();
  closeCloudSettingsModal();
};

// Join By Code (Mobile & Desktop Web)
window.joinByCodeWeb = async function() {
  const code = (document.getElementById("joinCodeInputWeb")?.value || "").trim().toUpperCase();
  if (!code) {
    window.showToast("Please enter a 6-character Quiz Code (e.g. QZ-1001)", "warning");
    return;
  }
  const quizzes = quizStorage.getQuizzes();
  let found = quizzes.find(q => (q.joinCode && q.joinCode.toUpperCase() === code) || q.id.toUpperCase() === code);

  if (!found) {
    try {
      const res = await fetch(`/api/quizzes/code/${encodeURIComponent(code)}`);
      if (res.ok) {
        const remoteQuiz = await res.json();
        quizStorage.saveQuiz(remoteQuiz);
        found = remoteQuiz;
      }
    } catch (e) {
      /* network lookup fallback */
    }
  }

  if (!found && window.cloudSync?.isEnabled()) {
    found = await window.cloudSync.fetchQuizByCode(code);
  }

  if (found) {
    const sched = window.getQuizScheduleStatus(found);
    if (!sched.canStart) {
      window.showToast(
        sched.state === "upcoming"
          ? `"${found.title}" is not live yet (${sched.detail}).`
          : `"${found.title}" has already ended (${sched.detail}).`,
        "warning"
      );
      return;
    }
    window.showToast(`Found Quiz: "${found.title}"`, "success");
    openStartExamModal(found.id);
  } else {
    window.showToast(`Quiz with code '${code}' not found. Check code with your teacher.`, "danger");
  }
};

// Handle QR Code Deep-Link Auto-Join (?code=QZ-XXXX&student=Name)
window.checkPendingQrQuiz = function() {
  const pendingCode = sessionStorage.getItem("pending_qr_code");
  if (!pendingCode) return;

  const pendingStudent = sessionStorage.getItem("pending_qr_student") || "";
  sessionStorage.removeItem("pending_qr_code");
  sessionStorage.removeItem("pending_qr_student");

  const joinInput = document.getElementById("joinCodeInputWeb");
  if (joinInput) joinInput.value = pendingCode;

  const nameInput = document.getElementById("candidateNameInput");
  const currentUser = window.authManager ? window.authManager.getCurrentUser() : null;
  if (nameInput) {
    nameInput.value = pendingStudent || currentUser?.full_name || "Candidate";
  }

  window.joinByCodeWeb();
};

// Student Panel QR Code Scanner (Camera + Image Upload + Manual Link/Code)
window._qrStream = null;
window._qrRafId = null;
window._qrScanning = false;

window._setQrStatus = function(msg) {
  const el = document.getElementById("qrScannerStatus");
  if (el) el.textContent = msg;
};

window.stopQrCameraScanner = function() {
  window._qrScanning = false;
  if (window._qrRafId) {
    cancelAnimationFrame(window._qrRafId);
    window._qrRafId = null;
  }
  if (window._qrStream) {
    try {
      window._qrStream.getTracks().forEach(t => t.stop());
    } catch (e) {}
    window._qrStream = null;
  }
  const video = document.getElementById("qrScannerVideo");
  if (video) video.srcObject = null;
};

window.openQrScannerModal = function() {
  const modal = document.getElementById("qrScannerModal");
  const manualIn = document.getElementById("qrManualPayloadInput");
  const fileIn = document.getElementById("qrScanFileInput");
  if (manualIn) manualIn.value = "";
  if (fileIn) fileIn.value = "";
  if (modal) modal.classList.add("open");
  window.startQrCameraScanner();
};

window.closeQrScannerModal = function() {
  window.stopQrCameraScanner();
  document.getElementById("qrScannerModal")?.classList.remove("open");
};

window._decodeCanvasQr = async function(canvas) {
  if (typeof window.jsQR === "function") {
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    if (ctx && canvas.width > 0 && canvas.height > 0) {
      const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const hit = window.jsQR(imgData.data, imgData.width, imgData.height);
      if (hit && hit.data) return hit.data;
    }
  }
  if ("BarcodeDetector" in window) {
    try {
      const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
      const codes = await detector.detect(canvas);
      if (codes && codes.length > 0 && codes[0].rawValue) {
        return codes[0].rawValue;
      }
    } catch (e) {}
  }
  return null;
};

window.startQrCameraScanner = async function() {
  window.stopQrCameraScanner();
  const video = document.getElementById("qrScannerVideo");
  const canvas = document.getElementById("qrScannerCanvas");
  if (!video || !canvas) return;

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    window._setQrStatus("📷 Camera unavailable on this browser. Use 🖼️ Upload QR Image or paste the QR link below.");
    return;
  }

  window._setQrStatus("📷 Starting camera — point at a Quiz or Group QR code...");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    window._qrStream = stream;
    video.srcObject = stream;
    await video.play().catch(() => {});
    window._qrScanning = true;
    window._setQrStatus("🟢 Camera active — hold QR code steady in frame.");

    const tick = async () => {
      if (!window._qrScanning) return;
      if (video.readyState >= 2 && video.videoWidth > 0 && video.videoHeight > 0) {
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        if (ctx) {
          ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
          const decoded = await window._decodeCanvasQr(canvas);
          if (decoded) {
            window.handleScannedQrPayload(decoded);
            return;
          }
        }
      }
      if (window._qrScanning) {
        window._qrRafId = requestAnimationFrame(tick);
      }
    };
    window._qrRafId = requestAnimationFrame(tick);
  } catch (err) {
    window._setQrStatus("📷 Camera permission blocked or no camera detected. Use 🖼️ Upload QR Image or paste the link below.");
  }
};

window.handleQrImageUpload = function(file) {
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    const img = new Image();
    img.onload = async () => {
      const canvas = document.getElementById("qrScannerCanvas");
      if (!canvas) return;
      canvas.width = img.width;
      canvas.height = img.height;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(img, 0, 0);
      const decoded = await window._decodeCanvasQr(canvas);
      if (decoded) {
        window.handleScannedQrPayload(decoded);
      } else {
        window._setQrStatus("⚠️ Could not detect a QR code in that image. Try a clearer image or paste the code.");
        window.showToast?.("No QR code found in the uploaded image.", "warning");
      }
    };
    img.src = reader.result;
  };
  reader.readAsDataURL(file);
};

window.submitManualQrPayload = function() {
  const val = (document.getElementById("qrManualPayloadInput")?.value || "").trim();
  if (!val) {
    window.showToast?.("Paste a Quiz/Group QR link or code first.", "warning");
    return;
  }
  window.handleScannedQrPayload(val);
};

window.handleScannedQrPayload = async function(rawText) {
  const raw = String(rawText || "").trim();
  if (!raw) return;
  window.closeQrScannerModal();

  let quizCode = "";
  let studentName = "";
  let groupCode = "";

  try {
    const url = /^https?:\/\//i.test(raw) ? new URL(raw) : (raw.includes("?") ? new URL(raw, window.location.origin) : null);
    if (url) {
      quizCode = (url.searchParams.get("code") || "").trim().toUpperCase();
      studentName = (url.searchParams.get("student") || "").trim();
      groupCode = (url.searchParams.get("group") || "").trim().toUpperCase();
    }
  } catch (e) {}

  if (!quizCode && !groupCode) {
    const upper = raw.toUpperCase();
    if (upper.startsWith("GRP-")) {
      groupCode = upper;
    } else {
      quizCode = upper;
    }
  }

  if (groupCode) {
    window.switchView("groups");
    await window.groupsManager?.joinGroupByCode(groupCode);
    return;
  }

  const nameInput = document.getElementById("candidateNameInput");
  if (studentName && nameInput) {
    nameInput.value = studentName;
  }
  const joinInput = document.getElementById("joinCodeInputWeb");
  if (joinInput) joinInput.value = quizCode;
  await window.joinByCodeWeb();
};

// AI Quiz Generator Modals & Handlers
window.openAIGeneratorModal = function() {
  const modal = document.getElementById("aiGeneratorModal");
  if (modal) modal.classList.add("open");
};

window.closeAIGeneratorModal = function() {
  const modal = document.getElementById("aiGeneratorModal");
  if (modal) modal.classList.remove("open");
};

window.confirmGenerateWithAI = async function() {
  const topic = (document.getElementById("aiTopicInput")?.value || "General Science").trim();
  const count = parseInt(document.getElementById("aiCountSelect")?.value || "5", 10);
  const diff = document.getElementById("aiDiffSelect")?.value || "Medium";

  window.showToast(`🤖 Generating ${count} questions for "${topic}"...`, "info");
  closeAIGeneratorModal();

  try {
    const res = await fetch("/api/ai-generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, numQuestions: count, difficulty: diff })
    });
    if (res.ok) {
      const data = await res.json();
      const newQuiz = {
        id: "quiz-ai-" + Date.now(),
        joinCode: "QZ-" + Math.floor(1000 + Math.random() * 9000),
        title: `${topic} (${diff})`,
        category: "AI Generated",
        description: `Curriculum quiz for ${topic} at ${diff} difficulty level.`,
        durationMinutes: 10,
        passingScore: 70,
        tags: [topic.split(" ")[0], diff, "AI"],
        questions: data.questions
      };
      quizStorage.saveQuiz(newQuiz);
      window.showToast(`Quiz created with Join Code: ${newQuiz.joinCode}!`, "success");
      examinerStudio.init();
      renderStudentCatalog();
    } else {
      throw new Error("API error");
    }
  } catch (err) {
    // Local offline generation fallback (matches requested question count)
    const fallbackTemplates = [
      {
        text: `In ${topic}, which principle is fundamental to ensure high performance and maintainability (${diff} level)?`,
        options: [
          `Standard design patterns, decoupling, and proper validation in ${topic}`,
          "Hardcoding all state directly into global variables",
          "Disabling error handling routines",
          "Bypassing network security protocols"
        ],
        correct: 0,
        explanation: `Systematic decoupling, design patterns, and validation ensure stability in ${topic}.`
      },
      {
        text: `When debugging or optimizing ${topic} workflows, what should be verified first?`,
        options: [
          "Removing automated tests to speed up deployment",
          "Input validation, edge-case bounds, and bottleneck measurements",
          "Ignoring error logs in production",
          "Duplicating business logic across every module"
        ],
        correct: 1,
        explanation: `Measuring bottlenecks and validating boundary inputs prevents silent failures in ${topic}.`
      },
      {
        text: `Which architectural practice best improves reliability in ${topic} systems?`,
        options: [
          "Tightly coupling UI state with raw storage internals",
          "Sharing mutable credentials in plain text",
          "Modular separation of concerns with deterministic state transitions",
          "Disabling schema validation checks"
        ],
        correct: 2,
        explanation: `Separation of concerns and deterministic transitions keep ${topic} systems predictable.`
      },
      {
        text: `What is a key benefit of automated verification for ${topic} (${diff} level)?`,
        options: [
          "Early defect detection and consistent quality across releases",
          "Eliminating the need for documentation",
          "Increasing latency on every request",
          "Preventing users from accessing offline caches"
        ],
        correct: 0,
        explanation: `Automated verification catches regressions early and enforces quality standards.`
      },
      {
        text: `In ${topic}, why is idempotency or defensive state handling important?`,
        options: [
          "It allows duplicate requests to corrupt records",
          "It ensures repeated operations produce consistent, safe outcomes",
          "It disables caching headers completely",
          "It removes authentication checks"
        ],
        correct: 1,
        explanation: `Idempotent and defensive state handling protects data integrity under retries.`
      }
    ];
    const generatedQuestions = Array.from({ length: count }, (_, idx) => {
      const tpl = fallbackTemplates[idx % fallbackTemplates.length];
      return {
        id: `q-${idx + 1}`,
        text: idx >= fallbackTemplates.length ? `[${topic} #${idx + 1}] ${tpl.text}` : tpl.text,
        code: null,
        options: [...tpl.options],
        correct: tpl.correct,
        explanation: tpl.explanation
      };
    });
    const newQuiz = {
      id: "quiz-ai-" + Date.now(),
      joinCode: "QZ-" + Math.floor(1000 + Math.random() * 9000),
      title: `${topic} (${diff})`,
      category: "AI Generated",
      description: `Comprehensive quiz for ${topic}.`,
      durationMinutes: 10,
      passingScore: 70,
      tags: [topic.split(" ")[0], diff],
      questions: generatedQuestions
    };
    quizStorage.saveQuiz(newQuiz);
    window.showToast(`Quiz created with Join Code: ${newQuiz.joinCode}!`, "success");
    examinerStudio.init();
    renderStudentCatalog();
  }
};

// Accessibility & Theme Controls: Professional Light (Default), Dark, High Contrast, Font Resize, Minimalist Mode
window.webFontScale = 1.0;

function updateThemeButtonUI(isDark) {
  const icon = document.getElementById("themeToggleIcon");
  const text = document.getElementById("themeToggleText");
  if (icon && text) {
    if (isDark) {
      icon.textContent = "🌙";
      text.textContent = "Dark";
    } else {
      icon.textContent = "☀️";
      text.textContent = "Light";
    }
  }
}

window.toggleWebTheme = function() {
  document.body.classList.toggle("dark-theme");
  const isDark = document.body.classList.contains("dark-theme");
  localStorage.setItem("quiz_theme", isDark ? "dark" : "light");
  updateThemeButtonUI(isDark);
  window.showToast?.(isDark ? "Dark Theme Activated" : "Professional Light Theme (Default)", "info");
};

window.toggleDisplayMenu = function(event) {
  if (event && event.stopPropagation) event.stopPropagation();
  const pop = document.getElementById("displayMenuPopover");
  const btn = document.getElementById("displayMenuBtn");
  if (!pop) return;
  const isOpen = pop.classList.toggle("open");
  if (btn) btn.setAttribute("aria-expanded", isOpen ? "true" : "false");
};

window.closeDisplayMenu = function() {
  const pop = document.getElementById("displayMenuPopover");
  const btn = document.getElementById("displayMenuBtn");
  if (pop) pop.classList.remove("open");
  if (btn) btn.setAttribute("aria-expanded", "false");
};

document.addEventListener("click", (e) => {
  const wrap = document.querySelector(".display-menu-wrap");
  if (wrap && !wrap.contains(e.target)) {
    window.closeDisplayMenu();
  }
});

window.toggleWebHighContrast = function() {
  document.body.classList.toggle("high-contrast");
  const isHighContrast = document.body.classList.contains("high-contrast");
  localStorage.setItem("quiz_high_contrast", isHighContrast ? "1" : "0");
  window.showToast?.(isHighContrast ? "High Contrast Mode: Enabled (WCAG AAA)" : "High Contrast Mode: Disabled", "info");
};

window.adjustWebFontSize = function(delta) {
  window.webFontScale = Math.min(1.4, Math.max(0.85, (window.webFontScale || 1.0) + delta * 0.1));
  document.documentElement.style.fontSize = `${window.webFontScale * 16}px`;
  localStorage.setItem("quiz_font_scale", window.webFontScale.toString());
  window.showToast?.(`Font Scale: ${Math.round(window.webFontScale * 100)}%`, "info");
};

window.toggleWebMinimalistLayout = function() {
  document.body.classList.toggle("minimalist-mode");
  const isMinimal = document.body.classList.contains("minimalist-mode");
  localStorage.setItem("quiz_minimalist_mode", isMinimal ? "1" : "0");
  window.showToast?.(isMinimal ? "Minimalist Focus Mode: ON" : "Standard Layout Restored", "info");
};

// App Initialization
document.addEventListener("DOMContentLoaded", () => {
  // Theme initialization: Default is Light Theme for all
  const savedTheme = localStorage.getItem("quiz_theme") || "light";
  if (savedTheme === "dark") {
    document.body.classList.add("dark-theme");
    updateThemeButtonUI(true);
  } else {
    document.body.classList.remove("dark-theme");
    updateThemeButtonUI(false);
  }

  // Restore accessibility preferences
  if (localStorage.getItem("quiz_high_contrast") === "1") {
    document.body.classList.add("high-contrast");
  }
  const savedScale = parseFloat(localStorage.getItem("quiz_font_scale"));
  if (savedScale && savedScale >= 0.85 && savedScale <= 1.4) {
    window.webFontScale = savedScale;
    document.documentElement.style.fontSize = `${savedScale * 16}px`;
  }
  if (localStorage.getItem("quiz_minimalist_mode") === "1") {
    document.body.classList.add("minimalist-mode");
  }

  renderStudentCatalog();
  examinerStudio.init();
  if (window.adminPanel) {
    window.adminPanel.init();
  }

  // Background Firebase Realtime Database sync on startup
  if (window.cloudSync?.isEnabled()) {
    window.cloudSync.syncAll().then(res => {
      if (res && res.ok) {
        renderStudentCatalog();
        examinerStudio.init();
        window.groupsManager?.render();
        window.adminPanel?.loadAllData();
      }
    }).catch(() => {});
  }

  // Search in student catalog
  const searchInput = document.getElementById("quizSearchInput");
  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      document.querySelectorAll("#studentQuizCatalog .quiz-card").forEach(card => {
        const title = card.querySelector(".quiz-card-title")?.textContent.toLowerCase() || "";
        const desc = card.querySelector(".quiz-card-desc")?.textContent.toLowerCase() || "";
        if (title.includes(q) || desc.includes(q)) {
          card.style.display = "flex";
        } else {
          card.style.display = "none";
        }
      });
    });
  }

  // Capture QR code deep-link parameters (?code=QZ-XXXX&student=Name or ?group=GRP-XXXX)
  const urlParams = new URLSearchParams(window.location.search);
  const qrCodeParam = (urlParams.get("code") || "").trim().toUpperCase();
  const qrStudentParam = (urlParams.get("student") || "").trim();
  const groupCodeParam = (urlParams.get("group") || "").trim().toUpperCase();
  if (qrCodeParam) {
    sessionStorage.setItem("pending_qr_code", qrCodeParam);
    if (qrStudentParam) {
      sessionStorage.setItem("pending_qr_student", qrStudentParam);
    }
  }
  if (groupCodeParam) {
    sessionStorage.setItem("pending_group_code", groupCodeParam);
  }
  if (qrCodeParam || groupCodeParam) {
    const cleanUrl = window.location.pathname + window.location.hash;
    window.history.replaceState({}, document.title, cleanUrl);
  }

  window.checkPendingGroupInvite = async function() {
    const pendingGroup = sessionStorage.getItem("pending_group_code");
    if (!pendingGroup || !window.groupsManager) return;
    sessionStorage.removeItem("pending_group_code");
    window.switchView("groups");
    await window.groupsManager.joinGroupByCode(pendingGroup);
  };

  // Initialize Authentication State & View Session
  if (window.authManager) {
    window.authManager.updateNavSessionState();
    const user = window.authManager.getCurrentUser();
    if (!user) {
      window.switchView("login");
      if (qrCodeParam) {
        window.showToast?.(`Sign in as a student to start QR Quiz (${qrCodeParam}).`, "info");
      } else if (groupCodeParam) {
        window.showToast?.(`Sign in to join Group (${groupCodeParam}).`, "info");
      }
    } else {
      const role = (user.role || "student").toLowerCase();
      if (groupCodeParam) {
        window.checkPendingGroupInvite();
      } else if (role === "admin") {
        window.switchView("admin-panel");
      } else if (role === "faculty" || role === "instructor" || role === "examiner" || role === "teacher") {
        window.switchView("examiner");
      } else {
        window.switchView("student-lobby");
        window.checkPendingQrQuiz?.();
      }
    }
  } else {
    window.switchView("login");
  }

  // Register Service Worker for PWA
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  }
});
