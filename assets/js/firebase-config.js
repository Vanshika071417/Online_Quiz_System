// Storage & Firebase Realtime Database Cloud Sync Layer
// Supports Local-First Offline persistence + real-time Firebase RTDB synchronization across Web & Desktop

const DEFAULT_FIREBASE_RTDB_URL = "https://quiz-40602-default-rtdb.asia-southeast1.firebasedatabase.app";

const STORAGE_KEYS = {
  QUIZZES: "online_quiz_quizzes_v1",
  ATTEMPTS: "online_quiz_attempts_v1",
  ACTIVE_EXAM: "online_quiz_active_session_v1",
  CLOUD_CONFIG: "online_quiz_cloud_config_v1"
};

const REGISTERED_USERS_KEY = "quizsphere_registered_users";
const GROUPS_STORAGE_KEY = "quizsphere_groups_v1";
const DEMO_USERNAMES = new Set(["admin", "faculty", "student"]);

class FirebaseCloudSync {
  constructor() {
    this._syncInFlight = null;
    this.lastSyncAt = null;
    this.lastError = null;
  }

  normalizeBaseUrl(raw) {
    let val = String(raw || "").trim();
    if (!val) return DEFAULT_FIREBASE_RTDB_URL;
    if (!/^https?:\/\//i.test(val)) {
      if (!val.includes(".")) {
        val = `https://${val}-default-rtdb.firebaseio.com`;
      } else {
        val = `https://${val}`;
      }
    }
    return val.replace(/\/+$/, "");
  }

  getConfig() {
    try {
      const raw = localStorage.getItem(STORAGE_KEYS.CLOUD_CONFIG);
      if (raw) {
        const parsed = JSON.parse(raw);
        const urlSource = parsed.databaseUrl || parsed.projectId || DEFAULT_FIREBASE_RTDB_URL;
        return {
          databaseUrl: this.normalizeBaseUrl(urlSource),
          projectId: this.normalizeBaseUrl(urlSource),
          apiKey: String(parsed.apiKey || "").trim(),
          enabled: parsed.enabled !== false,
          connectedAt: parsed.connectedAt || null,
          lastSyncAt: parsed.lastSyncAt || this.lastSyncAt || null
        };
      }
    } catch (e) {}
    return {
      databaseUrl: DEFAULT_FIREBASE_RTDB_URL,
      projectId: DEFAULT_FIREBASE_RTDB_URL,
      apiKey: "",
      enabled: true,
      connectedAt: null,
      lastSyncAt: this.lastSyncAt || null
    };
  }

  saveConfig({ databaseUrl, projectId, apiKey, enabled = true }) {
    const normalized = this.normalizeBaseUrl(databaseUrl || projectId || DEFAULT_FIREBASE_RTDB_URL);
    const config = {
      databaseUrl: normalized,
      projectId: normalized,
      apiKey: String(apiKey || "").trim(),
      enabled: enabled !== false,
      connectedAt: new Date().toISOString(),
      lastSyncAt: this.lastSyncAt || null
    };
    localStorage.setItem(STORAGE_KEYS.CLOUD_CONFIG, JSON.stringify(config));
    return config;
  }

  resetDefaultConfig() {
    const config = {
      databaseUrl: DEFAULT_FIREBASE_RTDB_URL,
      projectId: DEFAULT_FIREBASE_RTDB_URL,
      apiKey: "",
      enabled: true,
      connectedAt: new Date().toISOString(),
      lastSyncAt: this.lastSyncAt || null
    };
    localStorage.setItem(STORAGE_KEYS.CLOUD_CONFIG, JSON.stringify(config));
    return config;
  }

  isEnabled() {
    const cfg = this.getConfig();
    return Boolean(cfg.enabled && cfg.databaseUrl);
  }

  safeKey(id) {
    return String(id || "item").replace(/[.#$\[\]/]/g, "_");
  }

  buildEndpoint(path = "", queryParams = "") {
    const cfg = this.getConfig();
    const cleanPath = String(path || "").replace(/^\/+/, "").replace(/\/+$/, "");
    const suffix = cleanPath ? `/quizsphere/${cleanPath}.json` : `/quizsphere.json`;
    const params = [];
    if (queryParams) params.push(queryParams);
    if (cfg.apiKey && !cfg.apiKey.startsWith("AIza")) {
      params.push(`auth=${encodeURIComponent(cfg.apiKey)}`);
    }
    const qs = params.length > 0 ? `?${params.join("&")}` : "";
    return `${cfg.databaseUrl}${suffix}${qs}`;
  }

  async request(path, method = "GET", body = null, queryParams = "") {
    if (!this.isEnabled()) {
      return { ok: false, status: 0, data: null, error: "Cloud sync disabled" };
    }
    const url = this.buildEndpoint(path, queryParams);
    const opts = { method };
    if (body !== null && method !== "GET" && method !== "DELETE") {
      opts.headers = { "Content-Type": "application/json" };
      opts.body = JSON.stringify(body);
    }
    try {
      const res = await fetch(url, opts);
      const text = await res.text();
      let data = null;
      try {
        data = text ? JSON.parse(text) : null;
      } catch (e) {
        data = text;
      }
      if (!res.ok) {
        const errMsg = (data && data.error) ? String(data.error) : `HTTP ${res.status}`;
        this.lastError = errMsg;
        return { ok: false, status: res.status, data, error: errMsg };
      }
      this.lastError = null;
      return { ok: true, status: res.status, data, error: null };
    } catch (err) {
      this.lastError = err.message || "Network error";
      return { ok: false, status: 0, data: null, error: this.lastError };
    }
  }

  async testConnection() {
    const cfg = this.getConfig();
    const t0 = performance.now();
    const res = await this.request("quizzes", "GET", null, "shallow=true");
    const latencyMs = Math.max(1, Math.round(performance.now() - t0));
    if (res.ok) {
      this.lastSyncAt = new Date().toISOString();
      return { ok: true, latencyMs, url: cfg.databaseUrl, error: null };
    }
    return { ok: false, latencyMs, url: cfg.databaseUrl, error: res.error || `HTTP ${res.status}` };
  }

  // Push helpers (non-blocking)
  async pushQuiz(quiz) {
    if (!quiz || !quiz.id) return;
    return this.request(`quizzes/${this.safeKey(quiz.id)}`, "PUT", quiz);
  }

  async deleteQuiz(quizId) {
    if (!quizId) return;
    return this.request(`quizzes/${this.safeKey(quizId)}`, "DELETE");
  }

  async pushAttempt(attempt) {
    if (!attempt || !attempt.id) return;
    return this.request(`attempts/${this.safeKey(attempt.id)}`, "PUT", attempt);
  }

  async pushUser(user) {
    if (!user || !user.id) return;
    return this.request(`users/${this.safeKey(user.id)}`, "PUT", user);
  }

  async pushGroup(group) {
    if (!group || !group.id) return;
    return this.request(`groups/${this.safeKey(group.id)}`, "PUT", group);
  }

  async pushGroupMessage(groupId, msg) {
    if (!groupId || !msg || !msg.id) return;
    return this.request(`group_messages/${this.safeKey(groupId)}/${this.safeKey(msg.id)}`, "PUT", msg);
  }

  // Merge helpers
  _mergeQuizzesData(cloudQuizzesObj) {
    let localQuizzes = [];
    try {
      localQuizzes = JSON.parse(localStorage.getItem(STORAGE_KEYS.QUIZZES) || "[]");
    } catch (e) {}
    if (!Array.isArray(localQuizzes) || localQuizzes.length === 0) {
      localQuizzes = Array.isArray(window.DEFAULT_QUIZZES) ? [...window.DEFAULT_QUIZZES] : [];
    }

    const cloudList = cloudQuizzesObj && typeof cloudQuizzesObj === "object"
      ? Object.values(cloudQuizzesObj).filter(q => q && q.id)
      : [];

    const mergedMap = new Map();
    localQuizzes.forEach(q => {
      if (q && q.id) mergedMap.set(q.id, q);
    });
    const localOnly = [];
    const cloudIds = new Set(cloudList.map(q => q.id));
    localQuizzes.forEach(q => {
      if (q && q.id && !cloudIds.has(q.id)) localOnly.push(q);
    });
    cloudList.forEach(cq => {
      mergedMap.set(cq.id, cq);
    });

    const merged = Array.from(mergedMap.values());
    localStorage.setItem(STORAGE_KEYS.QUIZZES, JSON.stringify(merged));
    localOnly.forEach(q => this.pushQuiz(q));
    return merged;
  }

  _mergeAttemptsData(cloudAttemptsObj) {
    let localAttempts = [];
    try {
      localAttempts = JSON.parse(localStorage.getItem(STORAGE_KEYS.ATTEMPTS) || "[]");
    } catch (e) {}
    if (!Array.isArray(localAttempts)) localAttempts = [];

    const cloudList = cloudAttemptsObj && typeof cloudAttemptsObj === "object"
      ? Object.values(cloudAttemptsObj).filter(a => a && a.id)
      : [];

    const mergedMap = new Map();
    const cloudIds = new Set(cloudList.map(a => a.id));
    const localOnly = [];
    localAttempts.forEach(a => {
      if (a && a.id) {
        mergedMap.set(a.id, a);
        if (!cloudIds.has(a.id)) localOnly.push(a);
      }
    });
    cloudList.forEach(ca => {
      mergedMap.set(ca.id, ca);
    });

    const merged = Array.from(mergedMap.values()).sort((a, b) => {
      const ta = new Date(a.submittedAt || 0).getTime() || 0;
      const tb = new Date(b.submittedAt || 0).getTime() || 0;
      return tb - ta;
    });
    localStorage.setItem(STORAGE_KEYS.ATTEMPTS, JSON.stringify(merged));
    localOnly.forEach(a => this.pushAttempt(a));
    return merged;
  }

  _mergeUsersData(cloudUsersObj) {
    let localUsers = [];
    try {
      localUsers = JSON.parse(localStorage.getItem(REGISTERED_USERS_KEY) || "[]");
    } catch (e) {}
    if (!Array.isArray(localUsers)) localUsers = [];

    const cloudList = cloudUsersObj && typeof cloudUsersObj === "object"
      ? Object.values(cloudUsersObj).filter(u => u && u.username && !DEMO_USERNAMES.has(String(u.username).toLowerCase()))
      : [];

    const byUsername = new Map();
    const cloudUsernames = new Set(cloudList.map(u => String(u.username).toLowerCase()));
    const localOnly = [];

    localUsers.forEach(u => {
      if (u && u.username && !DEMO_USERNAMES.has(String(u.username).toLowerCase())) {
        const key = String(u.username).toLowerCase();
        byUsername.set(key, u);
        if (!cloudUsernames.has(key)) localOnly.push(u);
      }
    });
    cloudList.forEach(cu => {
      byUsername.set(String(cu.username).toLowerCase(), cu);
    });

    const merged = Array.from(byUsername.values());
    localStorage.setItem(REGISTERED_USERS_KEY, JSON.stringify(merged));
    localOnly.forEach(u => this.pushUser(u));
    return merged;
  }

  _mergeGroupsData(cloudGroupsObj, cloudMessagesRootObj = null) {
    let store = null;
    let hadLocal = false;
    try {
      const raw = localStorage.getItem(GROUPS_STORAGE_KEY);
      if (raw) {
        store = JSON.parse(raw);
        hadLocal = Boolean(store && Array.isArray(store.groups));
      }
    } catch (e) {}
    if (!store || !Array.isArray(store.groups)) {
      store = { groups: [], messages: {} };
    }
    store.messages = store.messages || {};

    const cloudGroups = cloudGroupsObj && typeof cloudGroupsObj === "object"
      ? Object.values(cloudGroupsObj).filter(g => g && g.id)
      : [];

    if (!hadLocal && cloudGroups.length === 0 && !cloudMessagesRootObj) {
      return store;
    }

    const groupMap = new Map();
    const cloudGroupIds = new Set(cloudGroups.map(g => g.id));
    const localOnlyGroups = [];

    store.groups.forEach(lg => {
      if (lg && lg.id) {
        groupMap.set(lg.id, lg);
        if (!cloudGroupIds.has(lg.id)) localOnlyGroups.push(lg);
      }
    });

    cloudGroups.forEach(cg => {
      const existing = groupMap.get(cg.id);
      if (existing) {
        const memMap = new Map();
        (existing.members || []).forEach(m => m && m.userId && memMap.set(m.userId, m));
        (cg.members || []).forEach(m => m && m.userId && memMap.set(m.userId, m));
        groupMap.set(cg.id, { ...existing, ...cg, members: Array.from(memMap.values()) });
      } else {
        groupMap.set(cg.id, cg);
      }
    });

    store.groups = Array.from(groupMap.values());
    localOnlyGroups.forEach(g => this.pushGroup(g));

    if (cloudMessagesRootObj && typeof cloudMessagesRootObj === "object") {
      Object.entries(cloudMessagesRootObj).forEach(([gId, msgObj]) => {
        if (!msgObj || typeof msgObj !== "object") return;
        const msgMap = new Map();
        (store.messages[gId] || []).forEach(m => m && m.id && msgMap.set(m.id, m));
        Object.values(msgObj).forEach(cm => {
          if (cm && cm.id) msgMap.set(cm.id, cm);
        });
        store.messages[gId] = Array.from(msgMap.values()).sort((a, b) => {
          const ta = new Date(a.createdAt || 0).getTime() || 0;
          const tb = new Date(b.createdAt || 0).getTime() || 0;
          return ta - tb;
        });
      });
    }

    localStorage.setItem(GROUPS_STORAGE_KEY, JSON.stringify(store));
    return store;
  }

  async pullQuizzes() {
    const res = await this.request("quizzes", "GET");
    if (!res.ok) return null;
    return this._mergeQuizzesData(res.data);
  }

  async pullAttempts() {
    const res = await this.request("attempts", "GET");
    if (!res.ok) return null;
    return this._mergeAttemptsData(res.data);
  }

  async pullUsers() {
    const res = await this.request("users", "GET");
    if (!res.ok) return null;
    return this._mergeUsersData(res.data);
  }

  async pullGroups() {
    const res = await this.request("groups", "GET");
    if (!res.ok) return null;
    return this._mergeGroupsData(res.data);
  }

  async pullGroupMessages(groupId) {
    if (!groupId) return null;
    const res = await this.request(`group_messages/${this.safeKey(groupId)}`, "GET");
    if (!res.ok) return null;
    let store = null;
    try {
      store = JSON.parse(localStorage.getItem(GROUPS_STORAGE_KEY) || "null");
    } catch (e) {}
    if (!store || !Array.isArray(store.groups)) store = { groups: [], messages: {} };
    store.messages = store.messages || {};

    const cloudMsgs = res.data && typeof res.data === "object" ? Object.values(res.data).filter(m => m && m.id) : [];
    const cloudIds = new Set(cloudMsgs.map(m => m.id));
    const msgMap = new Map();
    const localOnly = [];
    (store.messages[groupId] || []).forEach(lm => {
      if (lm && lm.id) {
        msgMap.set(lm.id, lm);
        if (!cloudIds.has(lm.id)) localOnly.push(lm);
      }
    });
    cloudMsgs.forEach(cm => msgMap.set(cm.id, cm));

    store.messages[groupId] = Array.from(msgMap.values()).sort((a, b) => {
      const ta = new Date(a.createdAt || 0).getTime() || 0;
      const tb = new Date(b.createdAt || 0).getTime() || 0;
      return ta - tb;
    });
    localStorage.setItem(GROUPS_STORAGE_KEY, JSON.stringify(store));
    localOnly.forEach(m => this.pushGroupMessage(groupId, m));
    return store.messages[groupId];
  }

  async fetchQuizByCode(code) {
    const clean = String(code || "").trim().toUpperCase();
    if (!clean) return null;
    const quizzes = await this.pullQuizzes();
    if (!Array.isArray(quizzes)) return null;
    return quizzes.find(q => (q.joinCode && q.joinCode.toUpperCase() === clean) || String(q.id).toUpperCase() === clean) || null;
  }

  async fetchGroupByCode(inviteCode) {
    const clean = String(inviteCode || "").trim().toUpperCase();
    if (!clean) return null;
    const store = await this.pullGroups();
    if (!store || !Array.isArray(store.groups)) return null;
    return store.groups.find(g => (g.inviteCode || "").toUpperCase() === clean) || null;
  }

  async syncAll() {
    if (!this.isEnabled()) return { ok: false, error: "Cloud sync disabled" };
    if (this._syncInFlight) return this._syncInFlight;

    this._syncInFlight = (async () => {
      const res = await this.request("", "GET");
      if (!res.ok) {
        return { ok: false, error: res.error || "Failed to connect to Firebase" };
      }
      const root = (res.data && typeof res.data === "object") ? res.data : {};
      const quizzes = this._mergeQuizzesData(root.quizzes || null);
      const attempts = this._mergeAttemptsData(root.attempts || null);
      const users = this._mergeUsersData(root.users || null);
      const groupsStore = this._mergeGroupsData(root.groups || null, root.group_messages || null);

      this.lastSyncAt = new Date().toISOString();
      try {
        const cfg = this.getConfig();
        cfg.lastSyncAt = this.lastSyncAt;
        localStorage.setItem(STORAGE_KEYS.CLOUD_CONFIG, JSON.stringify(cfg));
      } catch (e) {}

      window.dispatchEvent(new CustomEvent("quizsphere:cloud-synced", {
        detail: {
          quizzes: quizzes.length,
          attempts: attempts.length,
          users: users.length,
          groups: groupsStore.groups.length
        }
      }));

      return {
        ok: true,
        counts: {
          quizzes: quizzes.length,
          attempts: attempts.length,
          users: users.length,
          groups: groupsStore.groups.length
        },
        syncedAt: this.lastSyncAt
      };
    })();

    try {
      return await this._syncInFlight;
    } finally {
      this._syncInFlight = null;
    }
  }
}

class QuizStorage {
  constructor() {
    this.initStorage();
  }

  initStorage() {
    if (!localStorage.getItem(STORAGE_KEYS.QUIZZES)) {
      localStorage.setItem(STORAGE_KEYS.QUIZZES, JSON.stringify(DEFAULT_QUIZZES));
    } else {
      try {
        const existing = JSON.parse(localStorage.getItem(STORAGE_KEYS.QUIZZES));
        let modified = false;
        existing.forEach((q, idx) => {
          if (!q.joinCode) {
            q.joinCode = `QZ-${1001 + idx * 1001}`;
            modified = true;
          }
          if (!q.teacherName) {
            q.teacherName = "Prof. Alan Turing";
            modified = true;
          }
        });
        if (modified) {
          localStorage.setItem(STORAGE_KEYS.QUIZZES, JSON.stringify(existing));
        }
      } catch (e) {}
    }
    if (!localStorage.getItem(STORAGE_KEYS.ATTEMPTS)) {
      localStorage.setItem(STORAGE_KEYS.ATTEMPTS, JSON.stringify([]));
    }
  }

  getQuizzes() {
    try {
      const data = localStorage.getItem(STORAGE_KEYS.QUIZZES);
      return data ? JSON.parse(data) : DEFAULT_QUIZZES;
    } catch (e) {
      console.error("Failed to load quizzes", e);
      return DEFAULT_QUIZZES;
    }
  }

  saveQuiz(quiz, { skipCloud = false } = {}) {
    const quizzes = this.getQuizzes();
    const existingIndex = quizzes.findIndex(q => q.id === quiz.id);
    if (existingIndex >= 0) {
      quizzes[existingIndex] = quiz;
    } else {
      quizzes.unshift(quiz);
    }
    localStorage.setItem(STORAGE_KEYS.QUIZZES, JSON.stringify(quizzes));
    if (!skipCloud && window.cloudSync) {
      window.cloudSync.pushQuiz(quiz);
    }
    return quizzes;
  }

  deleteQuiz(quizId, { skipCloud = false } = {}) {
    const quizzes = this.getQuizzes().filter(q => q.id !== quizId);
    localStorage.setItem(STORAGE_KEYS.QUIZZES, JSON.stringify(quizzes));
    if (!skipCloud && window.cloudSync) {
      window.cloudSync.deleteQuiz(quizId);
    }
    return quizzes;
  }

  getAttempts() {
    try {
      const data = localStorage.getItem(STORAGE_KEYS.ATTEMPTS);
      return data ? JSON.parse(data) : [];
    } catch (e) {
      return [];
    }
  }

  saveAttempt(attempt, { skipCloud = false } = {}) {
    const attempts = this.getAttempts();
    const idx = attempts.findIndex(a => a.id === attempt.id);
    if (idx >= 0) {
      attempts[idx] = attempt;
    } else {
      attempts.unshift(attempt);
    }
    localStorage.setItem(STORAGE_KEYS.ATTEMPTS, JSON.stringify(attempts));
    if (!skipCloud && window.cloudSync) {
      window.cloudSync.pushAttempt(attempt);
    }
    return attempts;
  }

  saveActiveExamState(session) {
    localStorage.setItem(STORAGE_KEYS.ACTIVE_EXAM, JSON.stringify(session));
  }

  getActiveExamState() {
    const data = localStorage.getItem(STORAGE_KEYS.ACTIVE_EXAM);
    return data ? JSON.parse(data) : null;
  }

  clearActiveExamState() {
    localStorage.removeItem(STORAGE_KEYS.ACTIVE_EXAM);
  }

  getCloudConfig() {
    return window.cloudSync ? window.cloudSync.getConfig() : null;
  }

  setCloudConfig(config) {
    if (window.cloudSync) {
      return window.cloudSync.saveConfig(config);
    }
    localStorage.setItem(STORAGE_KEYS.CLOUD_CONFIG, JSON.stringify(config));
    return config;
  }
}

window.cloudSync = new FirebaseCloudSync();
const quizStorage = new QuizStorage();
window.quizStorage = quizStorage;
