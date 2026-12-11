// Examiner & Question Bank Management

class ExaminerStudio {
  constructor() {
    this.currentEditingQuiz = null;
    this.currentQuestionIndex = 0;
    this.allSubmissions = [];
    this.activeQrQuiz = null;
  }

  escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  init() {
    this.renderStats();
    this.renderQuizCatalog();
    this.loadSubmissionsRoster();
  }

  renderStats() {
    const quizzes = quizStorage.getQuizzes();
    const attempts = quizStorage.getAttempts();

    const totalQuestions = quizzes.reduce((sum, q) => sum + (q.questions?.length || 0), 0);
    const passCount = attempts.filter(a => a.passed).length;
    const passRate = attempts.length > 0 ? Math.round((passCount / attempts.length) * 100) : 0;

    const elQuizzes = document.getElementById("statTotalQuizzes");
    const elQuestions = document.getElementById("statTotalQuestions");
    const elAttempts = document.getElementById("statTotalAttempts");
    const elPassRate = document.getElementById("statPassRate");

    if (elQuizzes) elQuizzes.textContent = quizzes.length;
    if (elQuestions) elQuestions.textContent = totalQuestions;
    if (elAttempts) elAttempts.textContent = attempts.length;
    if (elPassRate) elPassRate.textContent = `${passRate}%`;
  }

  renderQuizCatalog() {
    const container = document.getElementById("examinerQuizList");
    if (!container) return;

    const allQuizzes = quizStorage.getQuizzes();
    const searchQuery = (document.getElementById("examinerQuizSearch")?.value || "").trim().toLowerCase();
    const quizzes = searchQuery
      ? allQuizzes.filter(q =>
          (q.title || "").toLowerCase().includes(searchQuery) ||
          (q.category || "").toLowerCase().includes(searchQuery) ||
          (q.joinCode || "").toLowerCase().includes(searchQuery)
        )
      : allQuizzes;
    container.innerHTML = "";

    if (quizzes.length === 0) {
      container.innerHTML = `
        <div class="card" style="text-align:center; padding:3rem 1rem; grid-column:1/-1;">
          <p style="color:var(--text-muted); margin-bottom:1rem;">${searchQuery ? 'No quizzes matched your search.' : 'No quizzes created yet.'}</p>
          ${searchQuery ? '' : `<button class="btn btn-primary" onclick="examinerStudio.openCreateQuizModal()">+ Create Your First Quiz</button>`}
        </div>
      `;
      return;
    }

    quizzes.forEach(quiz => {
      const card = document.createElement("div");
      card.className = "card quiz-admin-card";
      const code = quiz.joinCode || "QZ-1001";
      const sched = window.getQuizScheduleStatus
        ? window.getQuizScheduleStatus(quiz)
        : { state: "always", badge: "", badgeClass: "", detail: "" };
      const schedBadgeHtml = sched.state !== "always"
        ? `<span class="badge ${sched.badgeClass}">${sched.badge}</span>`
        : "";
      const schedInfoHtml = sched.state !== "always"
        ? `<div style="font-size:0.78rem; color:var(--text-muted); margin-top:0.45rem; font-weight:600;">📅 ${this.escapeHtml(sched.detail)}</div>`
        : "";
      card.innerHTML = `
        <div>
          <div class="quiz-card-head">
            <span class="badge badge-cyan">${quiz.category || 'General'}</span>
            ${schedBadgeHtml}
            <span class="badge badge-indigo" style="cursor:pointer;" onclick="navigator.clipboard.writeText('${code}'); window.showToast('Copied Code: ${code} to clipboard!', 'success')" title="Click to Copy Join Code">🔑 CODE: ${code} 📋</span>
          </div>
          <h3 style="font-size:1.15rem; margin-bottom:0.4rem; color:var(--text-main);">${quiz.title}</h3>
          <p style="font-size:0.85rem; color:var(--text-muted); line-height:1.4;">${quiz.description || 'No description provided.'}</p>
          <div class="quiz-meta-row">
            <span>⏱️ ${quiz.durationMinutes} mins</span>
            <span>❓ ${quiz.questions.length} Questions</span>
            <span>🎯 Pass: ${quiz.passingScore}%</span>
          </div>
          ${schedInfoHtml}
        </div>
        <div class="quiz-card-actions">
          <button class="btn btn-secondary btn-sm" onclick="navigator.clipboard.writeText('${code}'); window.showToast('Copied Join Code: ${code} for students!', 'success')">📋 Copy Code</button>
          <button class="btn btn-cyan btn-sm" onclick="examinerStudio.openQrShareModal('${quiz.id}')">📱 QR Code</button>
          <button class="btn btn-secondary btn-sm" onclick="examinerStudio.editQuiz('${quiz.id}')">✏️ Edit</button>
          <button class="btn btn-secondary btn-sm" onclick="examinerStudio.exportQuestionPaper('${quiz.id}')">🖨️ Paper</button>
          <button class="btn btn-secondary btn-sm" onclick="examinerStudio.exportQuiz('${quiz.id}')">💾 Export</button>
          <button class="btn btn-danger btn-sm" onclick="examinerStudio.deleteQuiz('${quiz.id}')">🗑️ Delete</button>
        </div>
      `;
      container.appendChild(card);
    });
  }

  generateNewJoinCode() {
    const code = "QZ-" + Math.floor(1000 + Math.random() * 9000);
    const input = document.getElementById("builderJoinCode");
    if (input) {
      input.value = code;
      window.showToast?.(`Generated new Join Code: ${code}`, "info");
    }
  }

  openCreateQuizModal() {
    const randomCode = "QZ-" + Math.floor(1000 + Math.random() * 9000);
    this.currentEditingQuiz = {
      id: "quiz-" + Date.now(),
      joinCode: randomCode,
      teacherName: "Prof. Alan Turing",
      title: "",
      category: "Computer Science",
      description: "",
      durationMinutes: 15,
      passingScore: 70,
      liveFrom: "",
      liveUntil: "",
      tags: [],
      questions: [
        {
          id: "q-1",
          text: "Sample Question 1",
          code: null,
          options: ["Option A", "Option B", "Option C", "Option D"],
          correct: 0,
          explanation: "Explanation for why Option A is correct."
        }
      ]
    };
    this.currentQuestionIndex = 0;
    this.loadQuizIntoBuilder(this.currentEditingQuiz);
    window.switchView("builder");
  }

  editQuiz(quizId) {
    const quizzes = quizStorage.getQuizzes();
    const quiz = quizzes.find(q => q.id === quizId);
    if (!quiz) return;

    this.currentEditingQuiz = JSON.parse(JSON.stringify(quiz));
    this.currentQuestionIndex = 0;
    this.loadQuizIntoBuilder(this.currentEditingQuiz);
    window.switchView("builder");
  }

  loadQuizIntoBuilder(quiz) {
    document.getElementById("builderQuizTitle").value = quiz.title || "";
    const joinCodeInput = document.getElementById("builderJoinCode");
    if (joinCodeInput) {
      joinCodeInput.value = quiz.joinCode || ("QZ-" + Math.floor(1000 + Math.random() * 9000));
    }
    document.getElementById("builderCategory").value = quiz.category || "";
    document.getElementById("builderDuration").value = quiz.durationMinutes || 15;
    document.getElementById("builderPassing").value = quiz.passingScore || 70;
    document.getElementById("builderDescription").value = quiz.description || "";
    const liveFromEl = document.getElementById("builderLiveFrom");
    const liveUntilEl = document.getElementById("builderLiveUntil");
    if (liveFromEl) {
      liveFromEl.value = quiz.liveFrom ? String(quiz.liveFrom).trim().replace(" ", "T").slice(0, 16) : "";
    }
    if (liveUntilEl) {
      liveUntilEl.value = quiz.liveUntil ? String(quiz.liveUntil).trim().replace(" ", "T").slice(0, 16) : "";
    }

    this.renderBuilderQuestionList();
    this.renderCurrentBuilderQuestion();
  }

  renderBuilderQuestionList() {
    const list = document.getElementById("builderQuestionList");
    if (!list || !this.currentEditingQuiz) return;

    list.innerHTML = "";
    this.currentEditingQuiz.questions.forEach((q, idx) => {
      const item = document.createElement("div");
      item.className = `question-nav-item ${idx === this.currentQuestionIndex ? "active" : ""}`;
      item.onclick = () => {
        this.saveCurrentQuestionForm();
        this.currentQuestionIndex = idx;
        this.renderBuilderQuestionList();
        this.renderCurrentBuilderQuestion();
      };

      item.innerHTML = `
        <span style="font-weight:600; font-size:0.875rem;">Q${idx + 1}: ${(q.text || "Untitled").substring(0, 22)}...</span>
        ${this.currentEditingQuiz.questions.length > 1 ? `
          <button class="btn btn-danger btn-sm btn-icon" style="height:26px; width:26px;" onclick="event.stopPropagation(); examinerStudio.removeQuestion(${idx})">✕</button>
        ` : ''}
      `;
      list.appendChild(item);
    });
  }

  renderCurrentBuilderQuestion() {
    if (!this.currentEditingQuiz) return;
    const q = this.currentEditingQuiz.questions[this.currentQuestionIndex];
    if (!q) return;

    document.getElementById("builderCurrentQNum").textContent = this.currentQuestionIndex + 1;
    document.getElementById("builderQuestionPrompt").value = q.text || "";
    document.getElementById("builderQuestionCode").value = q.code || "";
    document.getElementById("builderExplanation").value = q.explanation || "";

    const optionsContainer = document.getElementById("builderOptionsContainer");
    optionsContainer.innerHTML = "";

    q.options.forEach((optText, optIdx) => {
      const row = document.createElement("div");
      row.className = "option-input-row";
      row.innerHTML = `
        <input type="radio" name="builderCorrectOption" class="option-radio" value="${optIdx}" ${q.correct === optIdx ? "checked" : ""}>
        <input type="text" class="form-input builder-opt-input" data-index="${optIdx}" value="${optText}" placeholder="Option ${optIdx + 1}">
      `;
      optionsContainer.appendChild(row);
    });
  }

  saveCurrentQuestionForm() {
    if (!this.currentEditingQuiz) return;
    const q = this.currentEditingQuiz.questions[this.currentQuestionIndex];
    if (!q) return;

    q.text = document.getElementById("builderQuestionPrompt").value || "Untitled Question";
    q.code = document.getElementById("builderQuestionCode").value.trim() || null;
    q.explanation = document.getElementById("builderExplanation").value.trim() || "";

    const optionInputs = document.querySelectorAll(".builder-opt-input");
    q.options = Array.from(optionInputs).map(inp => inp.value || "Option");

    const selectedRadio = document.querySelector('input[name="builderCorrectOption"]:checked');
    if (selectedRadio) {
      q.correct = parseInt(selectedRadio.value, 10);
    }
  }

  addNewQuestion() {
    if (!this.currentEditingQuiz) return;
    this.saveCurrentQuestionForm();

    const newQ = {
      id: "q-" + Date.now(),
      text: "New Question",
      code: null,
      options: ["Option A", "Option B", "Option C", "Option D"],
      correct: 0,
      explanation: ""
    };

    this.currentEditingQuiz.questions.push(newQ);
    this.currentQuestionIndex = this.currentEditingQuiz.questions.length - 1;
    this.renderBuilderQuestionList();
    this.renderCurrentBuilderQuestion();
  }

  removeQuestion(index) {
    if (!this.currentEditingQuiz || this.currentEditingQuiz.questions.length <= 1) return;
    this.currentEditingQuiz.questions.splice(index, 1);
    if (this.currentQuestionIndex >= this.currentEditingQuiz.questions.length) {
      this.currentQuestionIndex = this.currentEditingQuiz.questions.length - 1;
    }
    this.renderBuilderQuestionList();
    this.renderCurrentBuilderQuestion();
  }

  clearScheduleInputs() {
    const lf = document.getElementById("builderLiveFrom");
    const lu = document.getElementById("builderLiveUntil");
    if (lf) lf.value = "";
    if (lu) lu.value = "";
    window.showToast?.("Quiz schedule cleared (Always Live).", "info");
  }

  saveFullQuiz() {
    if (!this.currentEditingQuiz) return;
    this.saveCurrentQuestionForm();

    const liveFrom = (document.getElementById("builderLiveFrom")?.value || "").trim();
    const liveUntil = (document.getElementById("builderLiveUntil")?.value || "").trim();
    if (liveFrom && liveUntil) {
      const startMs = new Date(liveFrom.replace(" ", "T")).getTime();
      const endMs = new Date(liveUntil.replace(" ", "T")).getTime();
      if (!isNaN(startMs) && !isNaN(endMs) && endMs <= startMs) {
        window.showToast?.("End At time must be strictly after Go Live At time.", "danger");
        return;
      }
    }

    const title = document.getElementById("builderQuizTitle").value.trim() || "Untitled Quiz";
    const joinCodeInput = document.getElementById("builderJoinCode");
    const joinCode = (joinCodeInput?.value.trim() || ("QZ-" + Math.floor(1000 + Math.random() * 9000))).toUpperCase();

    this.currentEditingQuiz.title = title;
    this.currentEditingQuiz.joinCode = joinCode;
    this.currentEditingQuiz.teacherName = "Prof. Alan Turing";
    this.currentEditingQuiz.category = document.getElementById("builderCategory").value.trim() || "General";
    this.currentEditingQuiz.durationMinutes = parseInt(document.getElementById("builderDuration").value, 10) || 10;
    this.currentEditingQuiz.passingScore = parseInt(document.getElementById("builderPassing").value, 10) || 60;
    this.currentEditingQuiz.description = document.getElementById("builderDescription").value.trim();
    this.currentEditingQuiz.liveFrom = liveFrom;
    this.currentEditingQuiz.liveUntil = liveUntil;

    quizStorage.saveQuiz(this.currentEditingQuiz);

    // Sync to backend SQLite
    fetch("/api/quizzes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(this.currentEditingQuiz)
    }).catch(() => {});

    window.showToast?.(`Quiz saved! Student Join Code: ${joinCode}`, "success");
    this.init();
    renderStudentCatalog();
    window.switchView("examiner");
  }

  deleteQuiz(quizId) {
    if (confirm("Are you sure you want to delete this quiz? This action cannot be undone.")) {
      quizStorage.deleteQuiz(quizId);
      window.showToast?.("Quiz deleted.", "warning");
      this.init();
      renderStudentCatalog();
    }
  }

  exportQuiz(quizId) {
    const quizzes = quizStorage.getQuizzes();
    const quiz = quizzes.find(q => q.id === quizId);
    if (!quiz) return;

    const blob = new Blob([JSON.stringify(quiz, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${quiz.title.toLowerCase().replace(/[^a-z0-9]/g, "-")}-quiz.json`;
    a.click();
    URL.revokeObjectURL(url);
    window.showToast?.("Quiz exported as JSON", "success");
  }

  buildQuestionPaperHtml(quiz, includeAnswerKey = true) {
    const questions = Array.isArray(quiz.questions) ? quiz.questions : [];
    const qBlocks = questions.map((q, idx) => {
      const opts = (q.options || []).map((opt, oi) =>
        `<li style="margin:4px 0;"><strong>${String.fromCharCode(65 + oi)}.</strong> ${this.escapeHtml(opt)}</li>`
      ).join("");
      const codeHtml = q.code ? `<pre style="background:#f1f5f9;padding:10px;border-radius:6px;overflow-x:auto;">${this.escapeHtml(q.code)}</pre>` : "";
      return `
        <div style="margin-bottom:18px; page-break-inside:avoid;">
          <div style="font-weight:700; margin-bottom:6px;">Q${idx + 1}. ${this.escapeHtml(q.text)}</div>
          ${codeHtml}
          <ul style="list-style:none; padding-left:14px; margin:6px 0;">${opts}</ul>
        </div>
      `;
    }).join("");

    const keySection = includeAnswerKey ? `
      <div style="margin-top:30px; padding-top:16px; border-top:2px solid #cbd5e1; page-break-before:auto;">
        <h2 style="font-size:16px; margin-bottom:10px;">Answer Key</h2>
        <ol style="padding-left:20px;">
          ${questions.map((q, idx) => {
            const letter = String.fromCharCode(65 + (q.correct || 0));
            const ansText = (q.options && q.options[q.correct]) ? q.options[q.correct] : "";
            return `<li style="margin:4px 0;"><strong>Q${idx + 1}: ${letter}</strong> — ${this.escapeHtml(ansText)}</li>`;
          }).join("")}
        </ol>
      </div>
    ` : "";

    return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>${this.escapeHtml(quiz.title)} — Question Paper</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 820px; margin: 32px auto; padding: 0 20px; color: #0f172a; line-height: 1.5; }
    @media print { .no-print { display: none; } }
  </style>
</head>
<body>
  <div class="no-print" style="margin-bottom:16px;">
    <button onclick="window.print()" style="padding:8px 14px; background:#4f46e5; color:#fff; border:none; border-radius:6px; cursor:pointer; font-weight:700;">🖨️ Print / Save PDF</button>
  </div>
  <h1 style="margin:0 0 6px;">${this.escapeHtml(quiz.title)}</h1>
  <div style="color:#475569; font-size:14px; margin-bottom:18px; border-bottom:2px solid #0f172a; padding-bottom:10px;">
    Category: <strong>${this.escapeHtml(quiz.category || "General")}</strong> &bull;
    Join Code: <strong>${this.escapeHtml(quiz.joinCode || "QZ-1001")}</strong> &bull;
    Duration: <strong>${quiz.durationMinutes || 15} mins</strong> &bull;
    Total Questions: <strong>${questions.length}</strong> &bull;
    Pass: <strong>${quiz.passingScore || 70}%</strong>
  </div>
  ${qBlocks}
  ${keySection}
</body>
</html>`;
  }

  exportQuestionPaper(quizId) {
    const quizzes = quizStorage.getQuizzes();
    const quiz = quizzes.find(q => q.id === quizId);
    if (!quiz) return;
    const includeKey = confirm("Include Answer Key at the end of the printable Question Paper?");
    const html = this.buildQuestionPaperHtml(quiz, includeKey);
    const blob = new Blob([html], { type: "text/html;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(quiz.title || "quiz").toLowerCase().replace(/[^a-z0-9]/g, "-")}-question-paper.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    window.showToast?.("Printable Question Paper HTML downloaded!", "success");
  }

  importQuiz(file) {
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const quiz = JSON.parse(e.target.result);
        if (!quiz.title || !Array.isArray(quiz.questions)) {
          throw new Error("Invalid quiz schema");
        }
        quiz.id = "quiz-" + Date.now();
        if (!quiz.joinCode) {
          quiz.joinCode = "QZ-" + Math.floor(1000 + Math.random() * 9000);
        }
        quizStorage.saveQuiz(quiz);
        window.showToast?.(`Imported "${quiz.title}" (Code: ${quiz.joinCode}) successfully!`, "success");
        this.init();
        renderStudentCatalog();
      } catch (err) {
        window.showToast?.("Failed to import quiz. Invalid JSON format.", "danger");
      }
    };
    reader.readAsText(file);
  }

  // =========================================================================
  // STUDENT SUBMISSIONS & GRADEBOOK ROSTER MANAGEMENT
  // =========================================================================
  async loadSubmissionsRoster() {
    if (window.cloudSync?.isEnabled()) {
      try {
        await window.cloudSync.pullAttempts();
      } catch (e) {}
    }
    let localAttempts = quizStorage.getAttempts() || [];

    // Also attempt to fetch server reports if backend is available
    try {
      const res = await fetch("/api/teacher/reports");
      if (res.ok) {
        const serverReports = await res.json();
        // Merge and deduplicate by id
        const map = new Map();
        localAttempts.forEach(a => map.set(a.id, a));
        serverReports.forEach(r => {
          map.set(r.id, {
            id: r.id,
            quizId: r.quizId,
            quizTitle: r.quizTitle,
            joinCode: r.joinCode,
            studentName: r.studentName,
            candidateName: r.studentName,
            score: r.score,
            totalQuestions: r.totalQuestions,
            attemptedQuestions: r.attemptedQuestions,
            unansweredQuestions: r.unansweredQuestions,
            wrongAnswers: r.wrongAnswers,
            answers: r.answers || {},
            percentage: r.percentage,
            passed: r.passed,
            cheatViolations: r.cheatViolations,
            submittedAt: r.submittedAt
          });
        });
        localAttempts = Array.from(map.values());
      }
    } catch (e) {
      /* offline fallback */
    }

    // Sort by newest first
    const parseTime = d => {
      if (!d) return 0;
      const t = new Date(typeof d === 'string' ? d.replace(' ', 'T') : d).getTime();
      return isNaN(t) ? 0 : t;
    };
    localAttempts.sort((a, b) => parseTime(b.submittedAt) - parseTime(a.submittedAt));
    this.allSubmissions = localAttempts;

    // Populate filter dropdown
    const filterSelect = document.getElementById("rosterQuizFilter");
    if (filterSelect) {
      const quizzes = quizStorage.getQuizzes();
      const currentVal = filterSelect.value || "ALL";
      filterSelect.innerHTML = `<option value="ALL">All Quizzes (${this.allSubmissions.length})</option>`;
      quizzes.forEach(q => {
        const opt = document.createElement("option");
        opt.value = q.joinCode || q.id;
        opt.textContent = `${q.title.substring(0, 24)} (${q.joinCode || 'Code'})`;
        filterSelect.appendChild(opt);
      });
      if (Array.from(filterSelect.options).some(o => o.value === currentVal)) {
        filterSelect.value = currentVal;
      }
    }

    this.filterSubmissions();
    this.renderStats();
  }

  filterSubmissions() {
    const tbody = document.getElementById("studentSubmissionsTableBody");
    if (!tbody) return;

    const quizFilter = document.getElementById("rosterQuizFilter")?.value || "ALL";
    const searchQuery = (document.getElementById("rosterSearchStudent")?.value || "").trim().toLowerCase();

    const filtered = this.allSubmissions.filter(item => {
      const matchesQuiz = quizFilter === "ALL" || (item.joinCode && item.joinCode.toUpperCase() === quizFilter.toUpperCase()) || item.quizId === quizFilter;
      const sName = (item.studentName || item.candidateName || "").toLowerCase();
      const qTitle = (item.quizTitle || "").toLowerCase();
      const matchesSearch = !searchQuery || sName.includes(searchQuery) || qTitle.includes(searchQuery);
      return matchesQuiz && matchesSearch;
    });

    tbody.innerHTML = "";

    if (filtered.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="10" style="text-align:center; padding:2.5rem 1rem; color:var(--text-muted);">
            No student submissions found. Share the <strong>Quiz Join Code</strong> or <strong>QR Code</strong> with students to take the quiz.
          </td>
        </tr>
      `;
      return;
    }

    filtered.forEach(sub => {
      const row = document.createElement("tr");
      const name = sub.studentName || sub.candidateName || "Candidate";
      const title = sub.quizTitle || "Quiz";
      const code = sub.joinCode || "QZ-1001";
      const totalQ = Number(sub.totalQuestions || 0);
      const score = Number(sub.score || 0);
      const attemptedQ = this.getAttemptedCount(sub);
      const skippedQ = Math.max(0, totalQ - attemptedQ);
      const passed = sub.passed;
      const dateStr = sub.submittedAt ? new Date(sub.submittedAt).toLocaleString() : "Just now";
      const violations = sub.cheatViolations || 0;

      row.innerHTML = `
        <td><strong style="color:var(--text-main); font-size:0.95rem;">👤 ${this.escapeHtml(name)}</strong></td>
        <td><span style="color:var(--text-muted);">${this.escapeHtml(title)}</span></td>
        <td><span class="badge badge-cyan" style="font-weight:700;">${this.escapeHtml(code)}</span></td>
        <td><strong style="color:var(--text-main);">${score} / ${totalQ}</strong></td>
        <td>
          <strong style="color:var(--text-main);">${attemptedQ} / ${totalQ}</strong>
          ${skippedQ > 0 ? `<div style="font-size:0.72rem; color:var(--text-muted);">${skippedQ} skipped</div>` : ""}
        </td>
        <td><strong style="color:${passed ? '#059669' : '#dc2626'};">${sub.percentage}%</strong></td>
        <td>
          <span class="badge ${passed ? 'badge-success' : 'badge-danger'}">
            ${passed ? 'PASSED 🏆' : 'FAILED'}
          </span>
        </td>
        <td>
          ${violations > 0 ? `<span style="color:#d97706; font-weight:700;">⚠️ ${violations}</span>` : `<span style="color:var(--text-dim);">0</span>`}
        </td>
        <td><span style="color:var(--text-dim); font-size:0.8rem;">${this.escapeHtml(dateStr)}</span></td>
        <td>
          <div style="display:flex; gap:0.35rem; flex-wrap:wrap;">
            <button class="btn btn-cyan btn-sm" onclick="examinerStudio.openAttemptDetailModal('${this.escapeHtml(sub.id)}')" title="View Score & Question Breakdown">
              📊 Details
            </button>
            <button class="btn btn-secondary btn-sm" onclick="generateCertificate('${name.replace(/'/g, "\\'")}', '${title.replace(/'/g, "\\'")}', ${sub.percentage})" title="Download Student Certificate">
              📜 Cert
            </button>
          </div>
        </td>
      `;
      tbody.appendChild(row);
    });
  }

  getAttemptedCount(sub) {
    const totalQ = Number(sub.totalQuestions || 0);
    if (typeof sub.attemptedQuestions === "number" && !Number.isNaN(sub.attemptedQuestions)) {
      return Math.min(totalQ, Math.max(0, sub.attemptedQuestions));
    }
    if (sub.answers && typeof sub.answers === "object") {
      const answered = Object.values(sub.answers).filter(v => v !== undefined && v !== null).length;
      if (answered > 0 || Number(sub.score || 0) === 0) {
        return Math.min(totalQ, answered);
      }
    }
    return totalQ;
  }

  openQrShareModal(quizId) {
    const quizzes = quizStorage.getQuizzes();
    const quiz = quizzes.find(q => q.id === quizId);
    if (!quiz) return;

    this.activeQrQuiz = quiz;
    const titleEl = document.getElementById("qrModalQuizTitle");
    const codeEl = document.getElementById("qrModalJoinCode");
    const studentInput = document.getElementById("qrStudentNameInput");

    if (titleEl) titleEl.textContent = quiz.title;
    if (codeEl) codeEl.textContent = `CODE: ${quiz.joinCode || "QZ-1001"}`;
    if (studentInput) studentInput.value = "";

    this.updateQrCodePreview();
    document.getElementById("quizQrModal")?.classList.add("open");
  }

  closeQrShareModal() {
    document.getElementById("quizQrModal")?.classList.remove("open");
  }

  buildQrShareUrl() {
    if (!this.activeQrQuiz) return "";
    const code = this.activeQrQuiz.joinCode || "QZ-1001";
    const student = (document.getElementById("qrStudentNameInput")?.value || "").trim();
    const origin = (window.location.origin && window.location.origin !== "null")
      ? window.location.origin
      : "http://localhost:8000";
    const basePath = window.location.pathname || "/";
    const url = new URL(basePath, origin);
    url.searchParams.set("code", code);
    if (student) {
      url.searchParams.set("student", student);
    }
    return url.toString();
  }

  updateQrCodePreview() {
    if (!this.activeQrQuiz) return;
    const code = this.activeQrQuiz.joinCode || "QZ-1001";
    const student = (document.getElementById("qrStudentNameInput")?.value || "").trim();
    const shareUrl = this.buildQrShareUrl();

    const linkInput = document.getElementById("qrShareLinkInput");
    if (linkInput) linkInput.value = shareUrl;

    const imgEl = document.getElementById("qrCodePreviewImg");
    if (imgEl) {
      const origin = (window.location.origin && window.location.origin !== "null")
        ? window.location.origin
        : "http://localhost:8000";
      const apiParams = new URLSearchParams({ base_url: origin });
      if (student) apiParams.set("student", student);
      const localQrEndpoint = `/api/quizzes/code/${encodeURIComponent(code)}/qr?${apiParams.toString()}`;
      const fallbackUrl = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(shareUrl)}`;
      const isStaticHost = window.location.hostname.endsWith("github.io") || window.location.protocol === "file:";

      if (isStaticHost) {
        imgEl.onerror = null;
        imgEl.src = fallbackUrl;
      } else {
        imgEl.onerror = () => {
          if (imgEl.src !== fallbackUrl) {
            imgEl.src = fallbackUrl;
          }
        };
        imgEl.src = localQrEndpoint;
      }
    }
  }

  copyQrShareLink() {
    const shareUrl = document.getElementById("qrShareLinkInput")?.value || this.buildQrShareUrl();
    if (!shareUrl) return;
    navigator.clipboard.writeText(shareUrl);
    window.showToast?.("Quiz QR share link copied to clipboard!", "success");
  }

  async downloadQrImage() {
    if (!this.activeQrQuiz) return;
    const imgEl = document.getElementById("qrCodePreviewImg");
    const src = imgEl?.src;
    if (!src) return;
    const code = (this.activeQrQuiz.joinCode || "QZ-1001").toLowerCase();
    try {
      const res = await fetch(src);
      if (!res.ok) throw new Error("QR image fetch failed");
      const blob = await res.blob();
      const blobUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `quiz-qr-${code}.png`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
      window.showToast?.("Quiz QR PNG downloaded!", "success");
    } catch (e) {
      window.open(src, "_blank");
      window.showToast?.("Opened QR image in new tab.", "info");
    }
  }

  openAttemptDetailModal(attemptId) {
    const sub = this.allSubmissions.find(s => s.id === attemptId);
    if (!sub) return;

    const name = sub.studentName || sub.candidateName || "Candidate";
    const title = sub.quizTitle || "Quiz";
    const code = sub.joinCode || "QZ-1001";
    const totalQ = Number(sub.totalQuestions || 0);
    const score = Number(sub.score || 0);
    const attemptedQ = this.getAttemptedCount(sub);
    const wrongQ = Math.max(0, attemptedQ - score);
    const skippedQ = Math.max(0, totalQ - attemptedQ);
    const dateStr = sub.submittedAt ? new Date(sub.submittedAt).toLocaleString() : "Just now";

    const titleEl = document.getElementById("teacherAttemptDetailTitle");
    if (titleEl) titleEl.textContent = `📊 ${name} — Submission Details`;

    const certBtn = document.getElementById("teacherAttemptDetailCertBtn");
    if (certBtn) {
      certBtn.onclick = () => generateCertificate(name, title, sub.percentage);
    }

    const quizzes = quizStorage.getQuizzes();
    const quiz = quizzes.find(
      q => (sub.quizId && q.id === sub.quizId) || (q.joinCode && q.joinCode.toUpperCase() === code.toUpperCase())
    );
    const answers = sub.answers || {};
    const hasAnswers = Object.keys(answers).length > 0;

    let breakdownHtml = "";
    if (quiz && Array.isArray(quiz.questions) && quiz.questions.length > 0 && hasAnswers) {
      breakdownHtml = quiz.questions.map((q, idx) => {
        const selected = answers[q.id];
        const isSkipped = selected === undefined || selected === null;
        const isCorrect = !isSkipped && selected === q.correct;
        const badgeClass = isCorrect ? "badge-success" : (isSkipped ? "badge-warning" : "badge-danger");
        const badgeText = isCorrect ? "Correct" : (isSkipped ? "Skipped" : "Wrong");
        const chosenText = !isSkipped && q.options[selected] !== undefined ? q.options[selected] : "Not Attempted";
        const correctText = q.options[q.correct] !== undefined ? q.options[q.correct] : "";

        return `
          <div class="card" style="padding:0.85rem; margin-bottom:0.75rem; border-left:4px solid ${isCorrect ? 'var(--accent-success)' : (isSkipped ? 'var(--accent-warning)' : 'var(--accent-danger)')};">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
              <strong style="font-size:0.875rem;">Question ${idx + 1}</strong>
              <span class="badge ${badgeClass}">${badgeText}</span>
            </div>
            <div style="font-size:0.875rem; color:var(--text-main); margin-bottom:0.4rem;">${this.escapeHtml(q.text)}</div>
            <div style="font-size:0.8rem; color:var(--text-muted);">
              Student Answer: <strong style="color:${isCorrect ? '#10b981' : (isSkipped ? '#d97706' : '#ef4444')};">${this.escapeHtml(chosenText)}</strong>
              &nbsp;&bull;&nbsp;
              Correct Answer: <strong style="color:#10b981;">${this.escapeHtml(correctText)}</strong>
            </div>
          </div>
        `;
      }).join("");
    } else {
      breakdownHtml = `
        <div style="padding:1rem; background:var(--bg-tertiary); border-radius:var(--radius-sm); font-size:0.85rem; color:var(--text-muted);">
          Per-question response breakdown is captured automatically for new submissions.
        </div>
      `;
    }

    const bodyEl = document.getElementById("teacherAttemptDetailBody");
    if (bodyEl) {
      bodyEl.innerHTML = `
        <div style="margin-bottom:1rem;">
          <div style="font-size:1.05rem; font-weight:700; color:var(--text-main);">${this.escapeHtml(title)}</div>
          <div style="font-size:0.825rem; color:var(--text-muted); margin-top:0.2rem;">
            Code: <strong style="color:var(--accent-cyan);">${this.escapeHtml(code)}</strong> &bull; Submitted: ${this.escapeHtml(dateStr)}
          </div>
        </div>

        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(120px, 1fr)); gap:0.75rem; margin-bottom:1.25rem;">
          <div class="card" style="padding:0.75rem; text-align:center;">
            <div style="font-size:0.72rem; color:var(--text-muted);">Marks Scored</div>
            <div style="font-size:1.25rem; font-weight:800; color:var(--text-main);">${score} / ${totalQ}</div>
          </div>
          <div class="card" style="padding:0.75rem; text-align:center;">
            <div style="font-size:0.72rem; color:var(--text-muted);">Attempted</div>
            <div style="font-size:1.25rem; font-weight:800; color:var(--accent-cyan);">${attemptedQ} / ${totalQ}</div>
          </div>
          <div class="card" style="padding:0.75rem; text-align:center;">
            <div style="font-size:0.72rem; color:var(--text-muted);">Wrong / Skipped</div>
            <div style="font-size:1.1rem; font-weight:700; color:#ef4444;">${wrongQ} <span style="color:var(--text-muted); font-size:0.85rem;">/ ${skippedQ}</span></div>
          </div>
          <div class="card" style="padding:0.75rem; text-align:center;">
            <div style="font-size:0.72rem; color:var(--text-muted);">Percentage</div>
            <div style="font-size:1.25rem; font-weight:800; color:${sub.passed ? '#10b981' : '#ef4444'};">${sub.percentage}%</div>
          </div>
          <div class="card" style="padding:0.75rem; text-align:center;">
            <div style="font-size:0.72rem; color:var(--text-muted);">Violations</div>
            <div style="font-size:1.25rem; font-weight:800; color:${(sub.cheatViolations || 0) > 0 ? '#d97706' : 'var(--text-dim)'};">${sub.cheatViolations || 0}</div>
          </div>
        </div>

        <h4 style="font-size:0.95rem; font-weight:700; color:var(--text-main); margin-bottom:0.75rem;">Question-by-Question Breakdown</h4>
        ${breakdownHtml}
      `;
    }

    document.getElementById("teacherAttemptDetailModal")?.classList.add("open");
  }

  closeAttemptDetailModal() {
    document.getElementById("teacherAttemptDetailModal")?.classList.remove("open");
  }

  exportSubmissionsCSV() {
    if (!this.allSubmissions || this.allSubmissions.length === 0) {
      window.showToast?.("No student submissions to export.", "warning");
      return;
    }

    const headers = ["Student Name", "Quiz Title", "Join Code", "Marks Scored", "Attempted Questions", "Skipped Questions", "Total Questions", "Percentage", "Status", "Violations", "Submitted At"];
    const rows = this.allSubmissions.map(s => {
      const totalQ = Number(s.totalQuestions || 0);
      const attemptedQ = this.getAttemptedCount(s);
      const skippedQ = Math.max(0, totalQ - attemptedQ);
      return [
        `"${(s.studentName || s.candidateName || 'Candidate').replace(/"/g, '""')}"`,
        `"${(s.quizTitle || 'Quiz').replace(/"/g, '""')}"`,
        `"${s.joinCode || 'QZ-1001'}"`,
        s.score,
        attemptedQ,
        skippedQ,
        totalQ,
        `${s.percentage}%`,
        s.passed ? "PASSED" : "FAILED",
        s.cheatViolations || 0,
        `"${s.submittedAt || ''}"`
      ];
    });

    const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map(e => e.join(","))].join("\n");
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `student-submissions-gradebook-${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.showToast?.("Class Submissions Gradebook CSV downloaded!", "success");
  }

  exportBackupSnapshot() {
    const snapshot = {
      exportedAt: new Date().toISOString(),
      quizzes: quizStorage.getQuizzes(),
      attempts: quizStorage.getAttempts()
    };
    const blob = new Blob([JSON.stringify(snapshot, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `quizsphere-backup-${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    window.showToast?.("Data backup snapshot JSON downloaded!", "success");
  }
}

window.examinerStudio = new ExaminerStudio();
var examinerStudio = window.examinerStudio;
