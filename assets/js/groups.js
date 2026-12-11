/**
 * QuizSphere Pro 2.0 - Classroom Groups / Servers & In-Chat Quiz System
 * Works both online (FastAPI + SQLite) and offline-first (GitHub Pages / localStorage).
 */
(function(window) {
  'use strict';

  const STORAGE_KEY = "quizsphere_groups_v1";

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function isTeacherOrAdmin(user) {
    const r = (user?.role || "student").toLowerCase();
    return ["faculty", "teacher", "examiner", "instructor", "admin"].includes(r);
  }

  function getDefaultStore() {
    const now = new Date().toISOString();
    return {
      groups: [
        {
          id: "grp-cs101",
          name: "CS-101 Software Engineering Hub",
          subject: "Software Engineering",
          description: "Official class server for quizzes, live announcements, and Q&A.",
          inviteCode: "GRP-1001",
          teacherId: "usr-fac-1",
          teacherCode: "TCH-1001",
          teacherName: "Prof. Alan Turing",
          createdAt: now,
          members: [
            { userId: "usr-fac-1", memberCode: "TCH-1001", fullName: "Prof. Alan Turing", role: "faculty", joinedAt: now },
            { userId: "usr-stu-1", memberCode: "STU-1001", fullName: "Alex Mercer", role: "student", joinedAt: now }
          ]
        }
      ],
      messages: {
        "grp-cs101": [
          {
            id: "gmsg-seed-1",
            groupId: "grp-cs101",
            senderId: "usr-fac-1",
            senderCode: "TCH-1001",
            senderName: "Prof. Alan Turing",
            senderRole: "faculty",
            msgType: "announcement",
            content: "Welcome to CS-101! Share invite code GRP-1001 with classmates so everyone stays in this group and receives quizzes right here.",
            pinned: true,
            meta: {},
            createdAt: now
          },
          {
            id: "gmsg-seed-2",
            groupId: "grp-cs101",
            senderId: "usr-fac-1",
            senderCode: "TCH-1001",
            senderName: "Prof. Alan Turing",
            senderRole: "faculty",
            msgType: "quiz",
            content: "New Quiz Assigned! Click Start Quiz below to begin.",
            quizId: "quiz-web-dev",
            quizJoinCode: "QZ-1001",
            quizTitle: "Full Stack Web & System Architecture",
            pinned: false,
            meta: { durationMinutes: 10, questionCount: 5, passingScore: 70 },
            createdAt: now
          }
        ]
      }
    };
  }

  class GroupsManager {
    constructor() {
      this.activeGroupId = null;
      this.composeAsAnnouncement = false;
      this.quizModalTab = "existing";
    }

    getStore() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed && Array.isArray(parsed.groups)) return parsed;
        }
      } catch (e) {}
      const def = getDefaultStore();
      this.saveStore(def);
      return def;
    }

    saveStore(store) {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
      } catch (e) {}
    }

    getCurrentUser() {
      return window.authManager ? window.authManager.getCurrentUser() : null;
    }

    getUserGroups(store) {
      const user = this.getCurrentUser();
      if (!user) return [];
      const role = (user.role || "student").toLowerCase();
      if (role === "admin") return store.groups;
      return store.groups.filter(g =>
        g.teacherId === user.id ||
        (g.members || []).some(m => m.userId === user.id || (user.member_code && m.memberCode === user.member_code))
      );
    }

    async init() {
      const user = this.getCurrentUser();
      if (!user) return;
      this.applyRoleUI(user);

      // Try syncing from backend if server is active
      try {
        const res = await fetch(`/api/groups?user_id=${encodeURIComponent(user.id)}&role=${encodeURIComponent(user.role || "student")}`);
        if (res.ok) {
          const serverGroups = await res.json();
          if (Array.isArray(serverGroups) && serverGroups.length > 0) {
            const store = this.getStore();
            serverGroups.forEach(sg => {
              const idx = store.groups.findIndex(g => g.id === sg.id || g.inviteCode === sg.inviteCode);
              if (idx >= 0) store.groups[idx] = sg;
              else store.groups.unshift(sg);
            });
            this.saveStore(store);
          }
        }
      } catch (e) { /* offline / GitHub Pages fallback */ }

      // Also pull latest groups from Firebase RTDB if enabled
      if (window.cloudSync?.isEnabled()) {
        await window.cloudSync.pullGroups();
      }

      const store = this.getStore();
      const myGroups = this.getUserGroups(store);
      if (!this.activeGroupId || !myGroups.some(g => g.id === this.activeGroupId)) {
        this.activeGroupId = myGroups.length > 0 ? myGroups[0].id : null;
      }

      if (this.activeGroupId) {
        await this.syncGroupMessages(this.activeGroupId);
      }
      this.render();
    }

    applyRoleUI(user) {
      const isStaff = isTeacherOrAdmin(user);
      const createBtn = document.getElementById("btnOpenCreateGroupModal");
      const teacherTools = document.getElementById("groupTeacherComposerTools");
      const myIdBadge = document.getElementById("groupsMyIdBadge");

      if (createBtn) createBtn.style.display = isStaff ? "inline-flex" : "none";
      if (teacherTools) teacherTools.style.display = isStaff ? "flex" : "none";
      if (myIdBadge) {
        const label = (user.role || "").toLowerCase() === "admin" ? "Admin ID" : (isStaff ? "Teacher ID" : "Student ID");
        myIdBadge.textContent = `${label}: ${user.member_code || "—"}`;
      }
    }

    async syncGroupMessages(groupId) {
      try {
        const res = await fetch(`/api/groups/${encodeURIComponent(groupId)}/messages`);
        if (res.ok) {
          const msgs = await res.json();
          if (Array.isArray(msgs)) {
            const store = this.getStore();
            store.messages[groupId] = msgs;
            this.saveStore(store);
          }
        }
      } catch (e) { /* offline fallback */ }
      if (window.cloudSync?.isEnabled()) {
        await window.cloudSync.pullGroupMessages(groupId);
      }
    }

    async selectGroup(groupId) {
      this.activeGroupId = groupId;
      await this.syncGroupMessages(groupId);
      this.render();
    }

    render() {
      const user = this.getCurrentUser();
      if (!user) return;
      this.applyRoleUI(user);

      // Also pull latest groups from Firebase RTDB if enabled
      if (window.cloudSync?.isEnabled()) {
        await window.cloudSync.pullGroups();
      }

      const store = this.getStore();
      const myGroups = this.getUserGroups(store);
      this.renderSidebar(myGroups);

      const activeGroup = myGroups.find(g => g.id === this.activeGroupId) || null;
      this.renderActiveWorkspace(activeGroup, store);
    }

    renderSidebar(myGroups) {
      const listEl = document.getElementById("groupsSidebarList");
      if (!listEl) return;

      if (myGroups.length === 0) {
        listEl.innerHTML = `
          <div style="padding: 1.5rem 0.75rem; text-align: center; color: var(--text-muted); font-size: 0.85rem;">
            You haven't joined any groups yet.<br>Enter a group invite code above (e.g. <code>GRP-1001</code>).
          </div>
        `;
        return;
      }

      listEl.innerHTML = myGroups.map(g => {
        const isActive = g.id === this.activeGroupId;
        const count = (g.members || []).length || g.memberCount || 1;
        return `
          <button type="button" class="group-list-item ${isActive ? 'active' : ''}" onclick="groupsManager.selectGroup('${escapeHtml(g.id)}')">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; width:100%;">
              <strong style="font-size:0.9rem; text-align:left; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtml(g.name)}</strong>
              <span class="badge badge-cyan" style="font-size:0.68rem; flex-shrink:0;">${escapeHtml(g.inviteCode)}</span>
            </div>
            <div style="display:flex; justify-content:space-between; width:100%; font-size:0.75rem; color:var(--text-muted); margin-top:0.2rem;">
              <span>${escapeHtml(g.subject || 'General')}</span>
              <span>👥 ${count}</span>
            </div>
          </button>
        `;
      }).join("");
    }

    renderActiveWorkspace(group, store) {
      const emptyEl = document.getElementById("groupWorkspaceEmpty");
      const activeEl = document.getElementById("groupWorkspaceActive");
      if (!group) {
        if (emptyEl) emptyEl.style.display = "block";
        if (activeEl) activeEl.style.display = "none";
        return;
      }
      if (emptyEl) emptyEl.style.display = "none";
      if (activeEl) activeEl.style.display = "flex";

      const user = this.getCurrentUser();
      const isStaff = isTeacherOrAdmin(user);
      const count = (group.members || []).length || group.memberCount || 1;

      document.getElementById("activeGroupName").textContent = group.name;
      document.getElementById("activeGroupMeta").textContent = `${group.subject || "General"} • Host: ${group.teacherName} (${group.teacherCode || "TCH-1001"})`;
      const codeBtn = document.getElementById("activeGroupInviteBadge");
      if (codeBtn) codeBtn.textContent = `🔑 ${group.inviteCode} 📋`;
      const membersBtn = document.getElementById("activeGroupMembersBtn");
      if (membersBtn) membersBtn.textContent = `👥 Members (${count})`;

      const leaveBtn = document.getElementById("activeGroupLeaveBtn");
      if (leaveBtn) {
        leaveBtn.style.display = group.teacherId === user.id ? "none" : "inline-flex";
      }

      const msgs = store.messages[group.id] || [];

      // Pinned notices bar
      const pinnedBar = document.getElementById("groupPinnedBar");
      const pinnedMsgs = msgs.filter(m => m.pinned);
      if (pinnedBar) {
        if (pinnedMsgs.length > 0) {
          const latest = pinnedMsgs[pinnedMsgs.length - 1];
          pinnedBar.style.display = "flex";
          pinnedBar.innerHTML = `
            <span>📌 <strong>Pinned:</strong> ${escapeHtml(latest.content || latest.quizTitle || "Announcement")}</span>
            <span style="font-size:0.75rem; color:var(--text-muted); white-space:nowrap;">${pinnedMsgs.length} pinned</span>
          `;
        } else {
          pinnedBar.style.display = "none";
        }
      }

      // Chat feed
      const feedEl = document.getElementById("groupChatFeed");
      if (!feedEl) return;

      if (msgs.length === 0) {
        feedEl.innerHTML = `
          <div style="text-align:center; padding:2.5rem 1rem; color:var(--text-muted);">
            No messages yet in <strong>${escapeHtml(group.name)}</strong>. Say hello or post a quiz!
          </div>
        `;
        return;
      }

      feedEl.innerHTML = msgs.map(m => this.renderMessageCard(m, user, isStaff)).join("");
      feedEl.scrollTop = feedEl.scrollHeight;
    }

    renderMessageCard(m, user, isStaff) {
      const timeStr = m.createdAt ? new Date(m.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : "";
      const roleLower = (m.senderRole || "student").toLowerCase();
      const roleTag = roleLower === "admin" ? "ADMIN" : (["faculty", "teacher", "examiner", "instructor"].includes(roleLower) ? "TEACHER" : "STUDENT");
      const idTag = m.senderCode ? `<span class="group-id-chip">${escapeHtml(m.senderCode)}</span>` : "";
      const pinBtn = isStaff
        ? `<button type="button" class="btn btn-secondary btn-sm" style="padding:0.15rem 0.45rem; font-size:0.7rem;" onclick="groupsManager.togglePinMessage('${escapeHtml(m.id)}')" title="Pin / Unpin">${m.pinned ? "📌 Unpin" : "📌 Pin"}</button>`
        : (m.pinned ? `<span class="badge badge-warning" style="font-size:0.68rem;">📌 Pinned</span>` : "");

      let bodyHtml = `<div style="color:var(--text-main); font-size:0.92rem; line-height:1.45; white-space:pre-wrap;">${escapeHtml(m.content)}</div>`;

      if (m.msgType === "quiz") {
        const meta = m.meta || {};
        const storedQuiz = quizStorage.getQuizzes().find(
          q => q.id === m.quizId || (m.quizJoinCode && (q.joinCode || "").toUpperCase() === m.quizJoinCode.toUpperCase())
        );
        const schedTarget = {
          liveFrom: storedQuiz?.liveFrom || meta.liveFrom || "",
          liveUntil: storedQuiz?.liveUntil || meta.liveUntil || ""
        };
        const sched = window.getQuizScheduleStatus
          ? window.getQuizScheduleStatus(schedTarget)
          : { state: "always", canStart: true, badge: "", badgeClass: "", detail: "" };
        const schedBadge = sched.state !== "always"
          ? `<span class="badge ${sched.badgeClass}">${sched.badge}</span>`
          : "";
        const schedLine = sched.state !== "always"
          ? `<div style="font-size:0.75rem; color:var(--text-muted); margin-top:0.2rem; font-weight:600;">📅 ${escapeHtml(sched.detail)}</div>`
          : "";
        const startBtnHtml = sched.canStart
          ? `<button type="button" class="btn btn-cyan btn-sm" onclick="groupsManager.startQuizFromGroup('${escapeHtml(m.quizId || "")}', '${escapeHtml(m.quizJoinCode || "")}')" style="white-space:nowrap;">Start Quiz ⚡</button>`
          : `<button type="button" class="btn btn-secondary btn-sm" disabled style="white-space:nowrap; opacity:0.65; cursor:not-allowed;">${sched.state === "upcoming" ? "🕒 Upcoming" : "⛔ Ended"}</button>`;
        bodyHtml = `
          ${m.content ? `<div style="color:var(--text-muted); font-size:0.85rem; margin-bottom:0.5rem;">${escapeHtml(m.content)}</div>` : ""}
          <div class="group-quiz-card">
            <div>
              <div style="display:flex; gap:0.4rem; align-items:center; flex-wrap:wrap; margin-bottom:0.35rem;">
                <span class="badge badge-indigo">📝 IN-CHAT QUIZ</span>
                <span class="badge badge-cyan">CODE: ${escapeHtml(m.quizJoinCode || "QZ-1001")}</span>
                ${schedBadge}
              </div>
              <div style="font-weight:700; font-size:1.02rem; color:var(--text-main);">${escapeHtml(m.quizTitle || "Class Quiz")}</div>
              <div style="font-size:0.78rem; color:var(--text-muted); margin-top:0.2rem;">
                ⏱️ ${meta.durationMinutes || 10} mins &bull; ❓ ${meta.questionCount || "?"} Questions &bull; 🎯 Pass: ${meta.passingScore || 70}%
              </div>
              ${schedLine}
            </div>
            ${startBtnHtml}
          </div>
        `;
      } else if (m.msgType === "poll") {
        const meta = m.meta || {};
        const options = Array.isArray(meta.options) ? meta.options : [];
        const votes = meta.votes || {};
        const totalVotes = Object.keys(votes).length;
        const myVote = votes[user.id];

        const optsHtml = options.map((opt, idx) => {
          const count = Object.values(votes).filter(v => v === idx).length;
          const pct = totalVotes > 0 ? Math.round((count / totalVotes) * 100) : 0;
          const isMine = myVote === idx;
          return `
            <button type="button" class="group-poll-option ${isMine ? 'voted' : ''}" onclick="groupsManager.voteInPoll('${escapeHtml(m.id)}', ${idx})">
              <div class="group-poll-fill" style="width:${pct}%;"></div>
              <span style="position:relative; z-index:1; font-weight:${isMine ? '700' : '500'};">${isMine ? '✅ ' : ''}${escapeHtml(opt)}</span>
              <span style="position:relative; z-index:1; font-size:0.78rem; font-weight:700;">${count} (${pct}%)</span>
            </button>
          `;
        }).join("");

        bodyHtml = `
          <div style="font-weight:700; color:var(--text-main); margin-bottom:0.5rem;">📊 ${escapeHtml(m.content)}</div>
          <div style="display:flex; flex-direction:column; gap:0.4rem;">${optsHtml}</div>
          <div style="font-size:0.74rem; color:var(--text-muted); margin-top:0.35rem;">${totalVotes} vote(s)</div>
        `;
      }

      const cardClass = m.msgType === "announcement" ? "group-msg-card announcement" : "group-msg-card";
      return `
        <div class="${cardClass}">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap; margin-bottom:0.35rem;">
            <div style="display:flex; align-items:center; gap:0.45rem; flex-wrap:wrap;">
              <strong style="font-size:0.88rem; color:var(--text-main);">${escapeHtml(m.senderName || "User")}</strong>
              <span class="badge ${roleTag === 'TEACHER' ? 'badge-indigo' : 'badge-cyan'}" style="font-size:0.65rem;">${roleTag}</span>
              ${idTag}
              ${m.msgType === "announcement" ? `<span class="badge badge-warning" style="font-size:0.65rem;">📢 ANNOUNCEMENT</span>` : ""}
            </div>
            <div style="display:flex; align-items:center; gap:0.4rem;">
              ${pinBtn}
              <span style="font-size:0.72rem; color:var(--text-dim);">${escapeHtml(timeStr)}</span>
            </div>
          </div>
          ${bodyHtml}
        </div>
      `;
    }

    openCreateGroupModal() {
      const user = this.getCurrentUser();
      if (!isTeacherOrAdmin(user)) {
        window.showToast?.("Only Teachers or Admins can create a Group.", "warning");
        return;
      }
      document.getElementById("createGroupNameInput").value = "";
      document.getElementById("createGroupSubjectInput").value = "";
      document.getElementById("createGroupDescInput").value = "";
      document.getElementById("createGroupModal")?.classList.add("open");
    }

    closeCreateGroupModal() {
      document.getElementById("createGroupModal")?.classList.remove("open");
    }

    async submitCreateGroup(e) {
      if (e && e.preventDefault) e.preventDefault();
      const user = this.getCurrentUser();
      if (!user || !isTeacherOrAdmin(user)) return;

      const name = (document.getElementById("createGroupNameInput")?.value || "").trim();
      const subject = (document.getElementById("createGroupSubjectInput")?.value || "General").trim();
      const description = (document.getElementById("createGroupDescInput")?.value || "").trim();
      if (!name) {
        window.showToast?.("Please enter a Group / Server name.", "warning");
        return;
      }

      let groupObj = {
        id: "grp-" + Date.now(),
        name,
        subject: subject || "General",
        description,
        inviteCode: "GRP-" + Math.floor(1000 + Math.random() * 9000),
        teacherId: user.id,
        teacherCode: user.member_code || "TCH-1001",
        teacherName: user.full_name,
        createdAt: new Date().toISOString(),
        members: [
          {
            userId: user.id,
            memberCode: user.member_code || "TCH-1001",
            fullName: user.full_name,
            role: user.role,
            joinedAt: new Date().toISOString()
          }
        ]
      };

      try {
        const res = await fetch("/api/groups", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: groupObj.name,
            subject: groupObj.subject,
            description: groupObj.description,
            teacherId: user.id,
            teacherCode: user.member_code || "TCH-1001",
            teacherName: user.full_name
          })
        });
        if (res.ok) {
          const created = await res.json();
          groupObj.id = created.id;
          groupObj.inviteCode = created.inviteCode;
        }
      } catch (err) { /* offline fallback */ }

      const store = this.getStore();
      store.groups.unshift(groupObj);
      const welcomeMsg = {
        id: "gmsg-" + Date.now(),
        groupId: groupObj.id,
        senderId: user.id,
        senderCode: user.member_code || "TCH-1001",
        senderName: user.full_name,
        senderRole: user.role,
        msgType: "announcement",
        content: `Welcome to ${groupObj.name}! Share invite code ${groupObj.inviteCode} with your students to join.`,
        pinned: true,
        meta: {},
        createdAt: new Date().toISOString()
      };
      store.messages[groupObj.id] = [welcomeMsg];
      this.saveStore(store);
      if (window.cloudSync?.isEnabled()) {
        window.cloudSync.pushGroup(groupObj);
        window.cloudSync.pushGroupMessage(groupObj.id, welcomeMsg);
      }
      this.activeGroupId = groupObj.id;
      this.closeCreateGroupModal();
      this.render();
      window.showToast?.(`Group "${groupObj.name}" created! Invite Code: ${groupObj.inviteCode}`, "success");
    }

    async joinGroupByCode(explicitCode = null) {
      const user = this.getCurrentUser();
      if (!user) return;
      const input = document.getElementById("joinGroupCodeInput");
      const code = (explicitCode || input?.value || "").trim().toUpperCase();
      if (!code) {
        window.showToast?.("Enter a Group Invite Code (e.g. GRP-1001).", "warning");
        return;
      }

      const store = this.getStore();
      let grp = store.groups.find(g => (g.inviteCode || "").toUpperCase() === code);

      try {
        const res = await fetch("/api/groups/join", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            inviteCode: code,
            userId: user.id,
            memberCode: user.member_code || "",
            fullName: user.full_name,
            role: user.role || "student"
          })
        });
        if (res.ok) {
          const info = await res.json();
          if (!grp) {
            await this.init();
            this.activeGroupId = info.groupId;
            this.render();
            if (input) input.value = "";
            window.showToast?.(`Joined group "${info.groupName}"!`, "success");
            return;
          }
        }
      } catch (e) { /* offline fallback */ }

      if (!grp && window.cloudSync?.isEnabled()) {
        const cloudGrp = await window.cloudSync.fetchGroupByCode(code);
        if (cloudGrp) {
          const freshStore = this.getStore();
          grp = freshStore.groups.find(g => g.id === cloudGrp.id || (g.inviteCode || "").toUpperCase() === code) || cloudGrp;
          if (!freshStore.groups.some(g => g.id === grp.id)) freshStore.groups.unshift(grp);
          store.groups = freshStore.groups;
          grp = store.groups.find(g => g.id === grp.id);
        }
      }

      if (!grp) {
        window.showToast?.(`No group found with code '${code}'.`, "danger");
        return;
      }

      grp.members = grp.members || [];
      const already = grp.members.some(m => m.userId === user.id || (user.member_code && m.memberCode === user.member_code));
      let joinMsg = null;
      if (!already) {
        grp.members.push({
          userId: user.id,
          memberCode: user.member_code || "STU-1001",
          fullName: user.full_name,
          role: user.role || "student",
          joinedAt: new Date().toISOString()
        });
        store.messages[grp.id] = store.messages[grp.id] || [];
        joinMsg = {
          id: "gmsg-join-" + Date.now(),
          groupId: grp.id,
          senderId: user.id,
          senderCode: user.member_code || "",
          senderName: user.full_name,
          senderRole: user.role || "student",
          msgType: "text",
          content: `Joined the group (${user.member_code || "Student"}).`,
          pinned: false,
          meta: {},
          createdAt: new Date().toISOString()
        };
        store.messages[grp.id].push(joinMsg);
      }
      this.saveStore(store);
      if (window.cloudSync?.isEnabled()) {
        window.cloudSync.pushGroup(grp);
        if (joinMsg) window.cloudSync.pushGroupMessage(grp.id, joinMsg);
        await window.cloudSync.pullGroupMessages(grp.id);
      }
      this.activeGroupId = grp.id;
      if (input) input.value = "";
      this.render();
      window.showToast?.(already ? `Opened "${grp.name}".` : `Joined "${grp.name}"! You will stay in this group.`, "success");
    }

    async leaveActiveGroup() {
      const user = this.getCurrentUser();
      if (!user || !this.activeGroupId) return;
      if (!confirm("Leave this group? You can rejoin anytime using its invite code.")) return;
      await this.removeMember(user.id, true);
    }

    async removeMember(targetUserId, isSelf = false) {
      if (!this.activeGroupId) return;
      try {
        await fetch(`/api/groups/${encodeURIComponent(this.activeGroupId)}/leave`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ userId: targetUserId })
        });
      } catch (e) {}

      const store = this.getStore();
      const grp = store.groups.find(g => g.id === this.activeGroupId);
      if (grp && Array.isArray(grp.members)) {
        grp.members = grp.members.filter(m => m.userId !== targetUserId);
        this.saveStore(store);
        if (window.cloudSync?.isEnabled()) {
          window.cloudSync.pushGroup(grp);
        }
      }
      if (isSelf) {
        this.activeGroupId = null;
        window.showToast?.("You left the group.", "info");
      } else {
        window.showToast?.("Member removed from group.", "info");
        this.openMembersModal();
      }
      this.render();
    }

    toggleAnnouncementMode() {
      this.composeAsAnnouncement = !this.composeAsAnnouncement;
      const btn = document.getElementById("btnToggleAnnouncementMode");
      if (btn) {
        btn.className = this.composeAsAnnouncement ? "btn btn-warning btn-sm" : "btn btn-secondary btn-sm";
        btn.textContent = this.composeAsAnnouncement ? "📢 Announcement: ON" : "📢 Announcement";
      }
    }

    async sendChatMessage(e) {
      if (e && e.preventDefault) e.preventDefault();
      const user = this.getCurrentUser();
      if (!user || !this.activeGroupId) return;
      const input = document.getElementById("groupChatInput");
      const text = (input?.value || "").trim();
      if (!text) return;

      const msgType = (this.composeAsAnnouncement && isTeacherOrAdmin(user)) ? "announcement" : "text";
      await this.postMessage({
        msgType,
        content: text,
        pinned: false
      });
      if (input) input.value = "";
      if (this.composeAsAnnouncement) this.toggleAnnouncementMode();
    }

    async postMessage(fields) {
      const user = this.getCurrentUser();
      if (!user || !this.activeGroupId) return;
      const msg = {
        id: "gmsg-" + Date.now() + "-" + Math.floor(Math.random() * 90 + 10),
        groupId: this.activeGroupId,
        senderId: user.id,
        senderCode: user.member_code || "",
        senderName: user.full_name,
        senderRole: user.role || "student",
        msgType: fields.msgType || "text",
        content: fields.content || "",
        quizId: fields.quizId || "",
        quizJoinCode: fields.quizJoinCode || "",
        quizTitle: fields.quizTitle || "",
        pinned: !!fields.pinned,
        meta: fields.meta || {},
        createdAt: new Date().toISOString()
      };

      try {
        const res = await fetch(`/api/groups/${encodeURIComponent(this.activeGroupId)}/messages`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(msg)
        });
        if (res.ok) {
          const data = await res.json();
          if (data.id) msg.id = data.id;
        }
      } catch (e) {}

      const store = this.getStore();
      store.messages[this.activeGroupId] = store.messages[this.activeGroupId] || [];
      store.messages[this.activeGroupId].push(msg);
      this.saveStore(store);
      if (window.cloudSync?.isEnabled()) {
        window.cloudSync.pushGroupMessage(this.activeGroupId, msg);
      }
      this.render();
    }

    async togglePinMessage(msgId) {
      if (!this.activeGroupId) return;
      try {
        await fetch(`/api/groups/${encodeURIComponent(this.activeGroupId)}/messages/${encodeURIComponent(msgId)}/pin`, { method: "POST" });
      } catch (e) {}
      const store = this.getStore();
      const msgs = store.messages[this.activeGroupId] || [];
      const target = msgs.find(m => m.id === msgId);
      if (target) {
        target.pinned = !target.pinned;
        this.saveStore(store);
        if (window.cloudSync?.isEnabled()) {
          window.cloudSync.pushGroupMessage(this.activeGroupId, target);
        }
        this.render();
      }
    }

    async voteInPoll(msgId, optionIndex) {
      const user = this.getCurrentUser();
      if (!user || !this.activeGroupId) return;
      try {
        await fetch(`/api/groups/${encodeURIComponent(this.activeGroupId)}/messages/${encodeURIComponent(msgId)}/vote`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ userId: user.id, optionIndex })
        });
      } catch (e) {}

      const store = this.getStore();
      const msgs = store.messages[this.activeGroupId] || [];
      const target = msgs.find(m => m.id === msgId);
      if (target) {
        target.meta = target.meta || {};
        target.meta.votes = target.meta.votes || {};
        target.meta.votes[user.id] = optionIndex;
        this.saveStore(store);
        if (window.cloudSync?.isEnabled()) {
          window.cloudSync.pushGroupMessage(this.activeGroupId, target);
        }
        this.render();
      }
    }

    copyActiveInviteCode() {
      const store = this.getStore();
      const grp = store.groups.find(g => g.id === this.activeGroupId);
      if (!grp) return;
      navigator.clipboard.writeText(grp.inviteCode);
      window.showToast?.(`Copied Group Invite Code: ${grp.inviteCode}`, "success");
    }

    openGroupQrModal() {
      const store = this.getStore();
      const grp = store.groups.find(g => g.id === this.activeGroupId);
      if (!grp) return;
      const origin = (window.location.origin && window.location.origin !== "null") ? window.location.origin : "http://localhost:8000";
      const basePath = window.location.pathname || "/";
      const url = new URL(basePath, origin);
      url.searchParams.set("group", grp.inviteCode);
      const shareUrl = url.toString();

      document.getElementById("groupQrTitle").textContent = grp.name;
      document.getElementById("groupQrCodeBadge").textContent = `INVITE CODE: ${grp.inviteCode}`;
      document.getElementById("groupQrShareInput").value = shareUrl;
      document.getElementById("groupQrImg").src = `https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=${encodeURIComponent(shareUrl)}`;
      document.getElementById("groupQrModal")?.classList.add("open");
    }

    closeGroupQrModal() {
      document.getElementById("groupQrModal")?.classList.remove("open");
    }

    copyGroupQrLink() {
      const val = document.getElementById("groupQrShareInput")?.value;
      if (!val) return;
      navigator.clipboard.writeText(val);
      window.showToast?.("Group QR invite link copied!", "success");
    }

    openMembersModal() {
      const store = this.getStore();
      const grp = store.groups.find(g => g.id === this.activeGroupId);
      if (!grp) return;
      const user = this.getCurrentUser();
      const isStaff = isTeacherOrAdmin(user);
      const members = grp.members || [];

      document.getElementById("groupMembersTitle").textContent = `👥 ${grp.name} — Members (${members.length})`;
      const bodyEl = document.getElementById("groupMembersBody");
      if (bodyEl) {
        bodyEl.innerHTML = members.length === 0 ? `<p style="color:var(--text-muted);">No members found.</p>` : `
          <div style="display:flex; flex-direction:column; gap:0.55rem;">
            ${members.map(m => {
              const rLow = (m.role || "student").toLowerCase();
              const isHost = m.userId === grp.teacherId;
              return `
                <div class="card" style="padding:0.75rem 1rem; display:flex; justify-content:space-between; align-items:center; gap:0.75rem; flex-wrap:wrap;">
                  <div>
                    <div style="font-weight:700; color:var(--text-main);">${escapeHtml(m.fullName)} ${isHost ? '👑' : ''}</div>
                    <div style="display:flex; gap:0.4rem; align-items:center; margin-top:0.2rem;">
                      <span class="badge ${rLow === 'student' ? 'badge-cyan' : 'badge-indigo'}" style="font-size:0.68rem;">${escapeHtml(rLow.toUpperCase())}</span>
                      <span class="group-id-chip">${escapeHtml(m.memberCode || "ID-N/A")}</span>
                    </div>
                  </div>
                  ${(isStaff && !isHost && m.userId !== user.id) ? `<button type="button" class="btn btn-danger btn-sm" onclick="groupsManager.removeMember('${escapeHtml(m.userId)}')">Remove</button>` : ""}
                </div>
              `;
            }).join("")}
          </div>
        `;
      }
      document.getElementById("groupMembersModal")?.classList.add("open");
    }

    closeMembersModal() {
      document.getElementById("groupMembersModal")?.classList.remove("open");
    }

    // Teacher: Post / Create Quiz inside Group Chat
    openGroupQuizModal() {
      const user = this.getCurrentUser();
      if (!isTeacherOrAdmin(user) || !this.activeGroupId) return;
      const selectEl = document.getElementById("groupExistingQuizSelect");
      if (selectEl) {
        const quizzes = quizStorage.getQuizzes();
        selectEl.innerHTML = quizzes.map(q =>
          `<option value="${escapeHtml(q.id)}">${escapeHtml(q.title)} (${escapeHtml(q.joinCode || 'QZ-1001')} • ${q.questions.length} Qs)</option>`
        ).join("");
      }
      const qlf = document.getElementById("gqQuickLiveFrom");
      const qlu = document.getElementById("gqQuickLiveUntil");
      if (qlf) qlf.value = "";
      if (qlu) qlu.value = "";
      this.switchGroupQuizTab("existing");
      document.getElementById("groupQuizModal")?.classList.add("open");
    }

    closeGroupQuizModal() {
      document.getElementById("groupQuizModal")?.classList.remove("open");
    }

    switchGroupQuizTab(tab) {
      this.quizModalTab = tab;
      ["existing", "quick", "ai"].forEach(t => {
        const panel = document.getElementById(`groupQuizPanel-${t}`);
        const btn = document.getElementById(`groupQuizTab-${t}`);
        if (panel) panel.style.display = t === tab ? "block" : "none";
        if (btn) btn.className = t === tab ? "btn btn-cyan btn-sm" : "btn btn-secondary btn-sm";
      });
    }

    async submitGroupQuizPost() {
      const user = this.getCurrentUser();
      if (!user || !this.activeGroupId) return;

      let chosenQuiz = null;
      if (this.quizModalTab === "existing") {
        const qid = document.getElementById("groupExistingQuizSelect")?.value;
        chosenQuiz = quizStorage.getQuizzes().find(q => q.id === qid);
      } else if (this.quizModalTab === "quick") {
        const title = (document.getElementById("gqQuickTitle")?.value || "").trim();
        const qText = (document.getElementById("gqQuickQuestion")?.value || "").trim();
        const optA = (document.getElementById("gqQuickOptA")?.value || "").trim() || "Option A";
        const optB = (document.getElementById("gqQuickOptB")?.value || "").trim() || "Option B";
        const optC = (document.getElementById("gqQuickOptC")?.value || "").trim() || "Option C";
        const optD = (document.getElementById("gqQuickOptD")?.value || "").trim() || "Option D";
        const correct = parseInt(document.getElementById("gqQuickCorrect")?.value || "0", 10);
        const duration = parseInt(document.getElementById("gqQuickDuration")?.value || "10", 10);
        const liveFrom = (document.getElementById("gqQuickLiveFrom")?.value || "").trim();
        const liveUntil = (document.getElementById("gqQuickLiveUntil")?.value || "").trim();
        if (liveFrom && liveUntil) {
          const sMs = new Date(liveFrom.replace(" ", "T")).getTime();
          const eMs = new Date(liveUntil.replace(" ", "T")).getTime();
          if (!isNaN(sMs) && !isNaN(eMs) && eMs <= sMs) {
            window.showToast?.("End At time must be after Go Live At time.", "danger");
            return;
          }
        }
        if (!title || !qText) {
          window.showToast?.("Enter both a Quiz Title and Question.", "warning");
          return;
        }
        chosenQuiz = {
          id: "quiz-grp-" + Date.now(),
          joinCode: "QZ-" + Math.floor(1000 + Math.random() * 9000),
          teacherName: user.full_name,
          title,
          category: "Group Quiz",
          description: `Posted directly in group chat by ${user.full_name}.`,
          durationMinutes: duration || 10,
          passingScore: 70,
          liveFrom,
          liveUntil,
          tags: ["Group", "Live"],
          questions: [{ id: "q-1", text: qText, code: null, options: [optA, optB, optC, optD], correct, explanation: "Created inside Group Chat." }]
        };
        quizStorage.saveQuiz(chosenQuiz);
        fetch("/api/quizzes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(chosenQuiz) }).catch(() => {});
        window.renderStudentCatalog?.();
      } else if (this.quizModalTab === "ai") {
        const topic = (document.getElementById("gqAiTopic")?.value || "General Computer Science").trim();
        const count = parseInt(document.getElementById("gqAiCount")?.value || "5", 10);
        const diff = document.getElementById("gqAiDiff")?.value || "Medium";
        let questions = null;
        try {
          const res = await fetch("/api/ai-generate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ topic, numQuestions: count, difficulty: diff })
          });
          if (res.ok) {
            const data = await res.json();
            questions = data.questions;
          }
        } catch (e) {}
        if (!questions || questions.length === 0) {
          questions = Array.from({ length: count }, (_, idx) => ({
            id: `q-${idx + 1}`,
            text: `[${topic}] Question ${idx + 1}: Which practice best ensures quality and reliability at ${diff} level?`,
            code: null,
            options: [
              `Applying structured design patterns and validation in ${topic}`,
              "Disabling error handling globally",
              "Hardcoding secrets in client scripts",
              "Skipping edge-case checks"
            ],
            correct: 0,
            explanation: `Structured design and validation ensure reliability in ${topic}.`
          }));
        }
        chosenQuiz = {
          id: "quiz-grp-ai-" + Date.now(),
          joinCode: "QZ-" + Math.floor(1000 + Math.random() * 9000),
          teacherName: user.full_name,
          title: `${topic} (${diff})`,
          category: "AI Group Quiz",
          description: `AI-generated quiz posted in group chat by ${user.full_name}.`,
          durationMinutes: 10,
          passingScore: 70,
          tags: [topic.split(" ")[0], diff, "Group"],
          questions
        };
        quizStorage.saveQuiz(chosenQuiz);
        fetch("/api/quizzes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(chosenQuiz) }).catch(() => {});
        window.renderStudentCatalog?.();
      }

      if (!chosenQuiz) {
        window.showToast?.("Select or create a quiz first.", "warning");
        return;
      }

      const note = (document.getElementById("groupQuizNoteInput")?.value || "").trim() || "New Quiz Assigned! Click Start Quiz below.";
      await this.postMessage({
        msgType: "quiz",
        content: note,
        quizId: chosenQuiz.id,
        quizJoinCode: chosenQuiz.joinCode || "QZ-1001",
        quizTitle: chosenQuiz.title,
        meta: {
          durationMinutes: chosenQuiz.durationMinutes || 10,
          questionCount: (chosenQuiz.questions || []).length,
          passingScore: chosenQuiz.passingScore || 70,
          liveFrom: chosenQuiz.liveFrom || "",
          liveUntil: chosenQuiz.liveUntil || ""
        }
      });

      this.closeGroupQuizModal();
      window.showToast?.(`Quiz "${chosenQuiz.title}" posted in group chat!`, "success");
    }

    async startQuizFromGroup(quizId, joinCode) {
      const quizzes = quizStorage.getQuizzes();
      let found = quizzes.find(q => q.id === quizId || (joinCode && (q.joinCode || "").toUpperCase() === joinCode.toUpperCase()));
      if (!found && joinCode) {
        try {
          const res = await fetch(`/api/quizzes/code/${encodeURIComponent(joinCode)}`);
          if (res.ok) {
            found = await res.json();
            quizStorage.saveQuiz(found);
          }
        } catch (e) {}
      }
      if (!found && joinCode && window.cloudSync?.isEnabled()) {
        found = await window.cloudSync.fetchQuizByCode(joinCode);
      }
      if (!found) {
        window.showToast?.("Quiz could not be loaded. Check with your teacher.", "danger");
        return;
      }
      window.openStartExamModal(found.id);
    }

    openGroupPollModal() {
      const user = this.getCurrentUser();
      if (!isTeacherOrAdmin(user) || !this.activeGroupId) return;
      document.getElementById("groupPollQuestion").value = "";
      document.getElementById("groupPollOpt1").value = "";
      document.getElementById("groupPollOpt2").value = "";
      document.getElementById("groupPollOpt3").value = "";
      document.getElementById("groupPollModal")?.classList.add("open");
    }

    closeGroupPollModal() {
      document.getElementById("groupPollModal")?.classList.remove("open");
    }

    async submitGroupPoll(e) {
      if (e && e.preventDefault) e.preventDefault();
      const q = (document.getElementById("groupPollQuestion")?.value || "").trim();
      const opts = [
        document.getElementById("groupPollOpt1")?.value.trim(),
        document.getElementById("groupPollOpt2")?.value.trim(),
        document.getElementById("groupPollOpt3")?.value.trim()
      ].filter(Boolean);
      if (!q || opts.length < 2) {
        window.showToast?.("Enter a poll question and at least 2 options.", "warning");
        return;
      }
      await this.postMessage({
        msgType: "poll",
        content: q,
        meta: { options: opts, votes: {} }
      });
      this.closeGroupPollModal();
      window.showToast?.("Poll posted in group chat!", "success");
    }
  }

  window.groupsManager = new GroupsManager();
})(window);
