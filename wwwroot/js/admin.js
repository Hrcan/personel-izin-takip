(() => {
  const state = {
    teams: [],
    employees: [],
    leaves: [],
    conflicts: [],
    year: new Date().getFullYear(),
    monthIndex: new Date().getMonth(),
    activeTab: "leaves",
    leaveTeamFilter: "",
    leaveStatusFilter: "",
    empSearch: "",
    empTeamFilter: "",
    empRoleFilter: ""
  };

  const els = {
    kpiTeams: document.getElementById("kpiTeams"),
    kpiEmployees: document.getElementById("kpiEmployees"),
    kpiAdminsMeta: document.getElementById("kpiAdminsMeta"),
    kpiPending: document.getElementById("kpiPending"),
    kpiMonthMeta: document.getElementById("kpiMonthMeta"),
    kpiConflicts: document.getElementById("kpiConflicts"),
    kpiConflictCard: document.getElementById("kpiConflictCard"),
    kpiConflictMeta: document.getElementById("kpiConflictMeta"),
    conflictPanel: document.getElementById("conflictPanel"),
    conflictPanelSummary: document.getElementById("conflictPanelSummary"),
    conflictList: document.getElementById("conflictList"),
    filterLeaveTeam: document.getElementById("filterLeaveTeam"),
    filterLeaveStatus: document.getElementById("filterLeaveStatus"),
    adminMonthLabel: document.getElementById("adminMonthLabel"),
    adminCalendarContainer: document.getElementById("adminCalendarContainer"),
    adminLeavesBody: document.getElementById("adminLeavesBody"),
    empSearchInput: document.getElementById("empSearchInput"),
    filterEmpTeam: document.getElementById("filterEmpTeam"),
    filterEmpRole: document.getElementById("filterEmpRole"),
    employeesTableBody: document.getElementById("employeesTableBody"),
    teamsGrid: document.getElementById("teamsGrid")
  };

  async function init() {
    bindEvents();
    await reloadAll();
  }

  function bindEvents() {
    document.getElementById("refreshAllBtn").addEventListener("click", reloadAll);
    document.getElementById("exportCsvBtn").addEventListener("click", () => {
      const ym = toYearMonth(new Date(state.year, state.monthIndex, 1));
      const params = new URLSearchParams({ month: ym });
      if (state.leaveTeamFilter) params.set("teamId", state.leaveTeamFilter);
      window.location.href = `/api/export/leaves.csv?${params.toString()}`;
    });

    // Sekmeler
    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        state.activeTab = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b === btn));
        ["leaves", "employees", "teams"].forEach(t => {
          document.getElementById(`tab-${t}`).style.display = t === state.activeTab ? "block" : "none";
        });
      });
    });

    // Takvim ve izin filtreleri
    document.getElementById("adminPrevMonth").addEventListener("click", () => shiftMonth(-1));
    document.getElementById("adminNextMonth").addEventListener("click", () => shiftMonth(1));
    document.getElementById("adminTodayBtn").addEventListener("click", () => {
      const now = new Date();
      state.year = now.getFullYear();
      state.monthIndex = now.getMonth();
      loadLeaves();
    });

    els.filterLeaveTeam.addEventListener("change", () => {
      state.leaveTeamFilter = els.filterLeaveTeam.value;
      loadLeaves();
    });

    els.filterLeaveStatus.addEventListener("change", () => {
      state.leaveStatusFilter = els.filterLeaveStatus.value;
      loadLeaves();
    });

    // Personel filtreleri
    els.empSearchInput.addEventListener("input", () => {
      state.empSearch = els.empSearchInput.value.trim().toLowerCase();
      renderEmployeesTable();
    });
    els.filterEmpTeam.addEventListener("change", () => {
      state.empTeamFilter = els.filterEmpTeam.value;
      renderEmployeesTable();
    });
    els.filterEmpRole.addEventListener("change", () => {
      state.empRoleFilter = els.filterEmpRole.value;
      renderEmployeesTable();
    });

    // Modal açma/kapatma
    document.querySelectorAll("[data-close-modal]").forEach(btn => {
      btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
    });
    document.querySelectorAll(".modal-backdrop").forEach(bg => {
      bg.addEventListener("click", e => {
        if (e.target === bg) bg.classList.remove("open");
      });
    });

    document.getElementById("addEmployeeBtn").addEventListener("click", () => openEmployeeModal(null));
    document.getElementById("addTeamBtn").addEventListener("click", () => openTeamModal(null));

    document.getElementById("employeeForm").addEventListener("submit", handleSaveEmployee);
    document.getElementById("teamForm").addEventListener("submit", handleSaveTeam);
    document.getElementById("editLeaveForm").addEventListener("submit", handleSaveLeaveEdit);
  }

  function openModal(id) {
    document.getElementById(id).classList.add("open");
  }

  function closeModal(id) {
    document.getElementById(id).classList.remove("open");
  }

  function shiftMonth(delta) {
    const dt = new Date(state.year, state.monthIndex + delta, 1);
    state.year = dt.getFullYear();
    state.monthIndex = dt.getMonth();
    loadLeaves();
  }

  async function reloadAll() {
    try {
      const [teams, employees] = await Promise.all([
        apiFetch("/api/teams"),
        apiFetch("/api/employees")
      ]);
      state.teams = teams;
      state.employees = employees;

      populateTeamDropdowns();
      renderEmployeesTable();
      renderTeamsGrid();
      await loadLeaves();
      updateKpis();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  function populateTeamDropdowns() {
    const optsAll = `<option value="">Tüm Ekipler</option>` +
      state.teams.map(t => `<option value="${t.id}">${escHtml(t.name)} (${t.employeeCount})</option>`).join("");

    els.filterLeaveTeam.innerHTML = optsAll;
    els.filterLeaveTeam.value = state.leaveTeamFilter;

    els.filterEmpTeam.innerHTML = optsAll;
    els.filterEmpTeam.value = state.empTeamFilter;

    const empModalSelect = document.getElementById("empTeamId");
    empModalSelect.innerHTML = state.teams.map(t => `<option value="${t.id}">${escHtml(t.name)}</option>`).join("");
  }

  async function loadLeaves() {
    els.adminMonthLabel.textContent = formatMonthLabel(state.year, state.monthIndex);
    els.kpiMonthMeta.textContent = formatMonthLabel(state.year, state.monthIndex);

    const ym = toYearMonth(new Date(state.year, state.monthIndex, 1));
    const params = new URLSearchParams({ month: ym });
    if (state.leaveTeamFilter) params.set("teamId", state.leaveTeamFilter);
    if (state.leaveStatusFilter) params.set("status", state.leaveStatusFilter);

    try {
      const [leavesRes, conflictsRes] = await Promise.all([
        apiFetch(`/api/leaves?${params.toString()}`),
        apiFetch(`/api/conflicts?month=${ym}${state.leaveTeamFilter ? `&teamId=${state.leaveTeamFilter}` : ""}`)
      ]);
      state.leaves = leavesRes.leaves || [];
      state.conflicts = conflictsRes || [];

      renderConflictPanel();
      renderAdminCalendar();
      renderLeavesTable();
      updateKpis();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  function updateKpis() {
    els.kpiTeams.textContent = String(state.teams.length);
    els.kpiEmployees.textContent = String(state.employees.length);
    const adminCount = state.employees.filter(e => e.isAdmin).length;
    els.kpiAdminsMeta.textContent = `${adminCount} admin yetkili personel`;

    const pendingCount = state.leaves.filter(l => l.status === "Beklemede").length;
    els.kpiPending.textContent = String(pendingCount);

    const conflictCount = state.conflicts.length;
    els.kpiConflicts.textContent = String(conflictCount);
    els.kpiConflictCard.classList.toggle("kpi-danger", conflictCount > 0);
    els.kpiConflictMeta.textContent = conflictCount > 0
      ? "Müdahale / inceleme gerekiyor"
      : "Bu ay çakışma bulunmuyor";
  }

  function renderConflictPanel() {
    if (state.conflicts.length === 0) {
      els.conflictPanel.style.display = "none";
      return;
    }

    els.conflictPanel.style.display = "block";
    els.conflictPanelSummary.textContent = `${state.conflicts.length} günde aynı ekip içinde birden fazla izin çakışması var!`;

    els.conflictList.innerHTML = state.conflicts.map(c => `
      <div class="conflict-item">
        <div class="conflict-item-top">
          <span>
            <span class="team-dot" style="background:${escHtml(c.teamColor)};margin-right:6px;"></span>
            ${escHtml(c.teamName)}
          </span>
          <span>${formatDateTR(c.date)} (${c.count} kişi / Limit: ${c.maxAllowed})</span>
        </div>
        <div class="conflict-people">
          ${c.entries.map(en => `
            <div class="conflict-person-row">
              <div>
                <strong>${escHtml(en.employeeName)}</strong>
                <div class="muted">${formatDateTR(en.startDate)} – ${formatDateTR(en.endDate)} · ${escHtml(en.leaveType)}</div>
              </div>
              <div class="actions-cell">
                ${statusBadgeHtml(en.status)}
                ${en.status !== "Onaylandı" ? `<button type="button" class="btn btn-success btn-sm" data-quick-status="Onaylandı" data-leave-id="${en.leaveId}">Onayla</button>` : ""}
                ${en.status !== "Reddedildi" ? `<button type="button" class="btn btn-ghost-danger btn-sm" data-quick-status="Reddedildi" data-leave-id="${en.leaveId}">Reddet</button>` : ""}
              </div>
            </div>
          `).join("")}
        </div>
      </div>
    `).join("");

    els.conflictList.querySelectorAll("[data-quick-status]").forEach(btn => {
      btn.addEventListener("click", () => updateLeaveStatus(Number(btn.dataset.leaveId), btn.dataset.quickStatus));
    });
  }

  function renderAdminCalendar() {
    renderMonthlyCalendar(els.adminCalendarContainer, {
      year: state.year,
      monthIndex: state.monthIndex,
      leaves: state.leaves,
      conflicts: state.conflicts,
      showTeamName: !state.leaveTeamFilter
    });
  }

  function renderLeavesTable() {
    if (state.leaves.length === 0) {
      els.adminLeavesBody.innerHTML = `<tr><td colspan="7" class="empty-state">Seçili filtrelere uygun izin kaydı bulunamadı.</td></tr>`;
      return;
    }

    const conflictingLeaveIds = new Set();
    for (const c of state.conflicts) {
      for (const e of c.entries) conflictingLeaveIds.add(e.leaveId);
    }

    els.adminLeavesBody.innerHTML = state.leaves.map(l => {
      const hasConflict = conflictingLeaveIds.has(l.id);
      return `
        <tr class="${hasConflict ? "row-conflict" : ""}">
          <td>
            <span class="team-dot" style="background:${escHtml(l.teamColor)};margin-right:6px;"></span>
            ${escHtml(l.teamName)}
          </td>
          <td>
            <strong>${escHtml(l.employeeName)}</strong>
            ${l.employeeIsAdmin ? '<span class="badge badge-admin" style="margin-left:4px;">Admin</span>' : ""}
            ${hasConflict ? ' <span class="badge badge-conflict" style="margin-left:4px;">Çakışma</span>' : ""}
            <div class="muted">${escHtml(l.employeeTitle)}</div>
          </td>
          <td>${formatDateTR(l.startDate)} – ${formatDateTR(l.endDate)}</td>
          <td>${l.dayCount} gün</td>
          <td>
            <div>${escHtml(l.leaveType)}</div>
            ${l.note ? `<div class="muted">${escHtml(l.note)}</div>` : ""}
          </td>
          <td>${statusBadgeHtml(l.status)}</td>
          <td>
            <div class="actions-cell">
              ${l.status !== "Onaylandı" ? `<button type="button" class="btn btn-success btn-sm" data-status="Onaylandı" data-id="${l.id}">Onayla</button>` : ""}
              ${l.status !== "Reddedildi" ? `<button type="button" class="btn btn-secondary btn-sm" data-status="Reddedildi" data-id="${l.id}">Reddet</button>` : ""}
              <button type="button" class="btn btn-secondary btn-sm" data-edit-leave="${l.id}">Düzenle</button>
              <button type="button" class="btn btn-ghost-danger btn-sm" data-del-leave="${l.id}">Sil</button>
            </div>
          </td>
        </tr>
      `;
    }).join("");

    els.adminLeavesBody.querySelectorAll("[data-status]").forEach(btn => {
      btn.addEventListener("click", () => updateLeaveStatus(Number(btn.dataset.id), btn.dataset.status));
    });
    els.adminLeavesBody.querySelectorAll("[data-edit-leave]").forEach(btn => {
      btn.addEventListener("click", () => openEditLeaveModal(Number(btn.dataset.editLeave)));
    });
    els.adminLeavesBody.querySelectorAll("[data-del-leave]").forEach(btn => {
      btn.addEventListener("click", () => deleteLeave(Number(btn.dataset.delLeave)));
    });
  }

  async function updateLeaveStatus(id, status) {
    try {
      await apiFetch(`/api/leaves/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status })
      });
      showToast(`İzin durumu "${status}" olarak güncellendi.`, "success");
      await loadLeaves();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  async function deleteLeave(id) {
    if (!confirm("Bu izin kaydını kalıcı olarak silmek istiyor musunuz?")) return;
    try {
      await apiFetch(`/api/leaves/${id}`, { method: "DELETE" });
      showToast("İzin kaydı silindi.", "success");
      await loadLeaves();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  function openEditLeaveModal(id) {
    const lv = state.leaves.find(l => l.id === id);
    if (!lv) return;
    document.getElementById("editLeaveId").value = String(lv.id);
    document.getElementById("editLeavePersonLabel").textContent = `${lv.employeeName} — ${lv.teamName}`;
    document.getElementById("editLeaveStart").value = lv.startDate;
    document.getElementById("editLeaveEnd").value = lv.endDate;
    document.getElementById("editLeaveType").value = lv.leaveType;
    document.getElementById("editLeaveStatus").value = lv.status;
    document.getElementById("editLeaveNote").value = lv.note || "";
    openModal("leaveModal");
  }

  async function handleSaveLeaveEdit(e) {
    e.preventDefault();
    const id = Number(document.getElementById("editLeaveId").value);
    try {
      await apiFetch(`/api/leaves/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          startDate: document.getElementById("editLeaveStart").value,
          endDate: document.getElementById("editLeaveEnd").value,
          leaveType: document.getElementById("editLeaveType").value,
          status: document.getElementById("editLeaveStatus").value,
          note: document.getElementById("editLeaveNote").value
        })
      });
      closeModal("leaveModal");
      showToast("İzin kaydı güncellendi.", "success");
      await loadLeaves();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  // --- PERSONEL YÖNETİMİ ---
  function renderEmployeesTable() {
    const filtered = state.employees.filter(e => {
      if (state.empTeamFilter && String(e.teamId) !== state.empTeamFilter) return false;
      if (state.empRoleFilter === "admin" && !e.isAdmin) return false;
      if (state.empRoleFilter === "staff" && e.isAdmin) return false;
      if (state.empSearch) {
        const hay = `${e.fullName} ${e.title} ${e.teamName}`.toLowerCase();
        if (!hay.includes(state.empSearch)) return false;
      }
      return true;
    });

    if (filtered.length === 0) {
      els.employeesTableBody.innerHTML = `<tr><td colspan="5" class="empty-state">Kriterlere uygun personel bulunamadı.</td></tr>`;
      return;
    }

    els.employeesTableBody.innerHTML = filtered.map(e => `
      <tr>
        <td><strong>${escHtml(e.fullName)}</strong></td>
        <td>${escHtml(e.title || "—")}</td>
        <td>
          <span class="team-dot" style="background:${escHtml(e.teamColor)};margin-right:6px;"></span>
          ${escHtml(e.teamName)}
        </td>
        <td>
          ${e.isAdmin
            ? `<span class="badge badge-admin">Admin / Yönetici</span>`
            : `<span class="muted">Standart Personel</span>`}
        </td>
        <td>
          <div class="actions-cell">
            <button type="button" class="btn btn-secondary btn-sm" data-edit-emp="${e.id}">Düzenle</button>
            <button type="button" class="btn btn-ghost-danger btn-sm" data-del-emp="${e.id}">Sil</button>
          </div>
        </td>
      </tr>
    `).join("");

    els.employeesTableBody.querySelectorAll("[data-edit-emp]").forEach(btn => {
      btn.addEventListener("click", () => {
        const emp = state.employees.find(x => x.id === Number(btn.dataset.editEmp));
        openEmployeeModal(emp);
      });
    });

    els.employeesTableBody.querySelectorAll("[data-del-emp]").forEach(btn => {
      btn.addEventListener("click", () => deleteEmployee(Number(btn.dataset.delEmp)));
    });
  }

  function openEmployeeModal(emp) {
    document.getElementById("employeeModalTitle").textContent = emp ? "Personel Düzenle" : "Yeni Personel Ekle";
    document.getElementById("empId").value = emp ? String(emp.id) : "";
    document.getElementById("empFullName").value = emp ? emp.fullName : "";
    document.getElementById("empTitle").value = emp ? emp.title : "";
    document.getElementById("empTeamId").value = emp ? String(emp.teamId) : (state.teams[0]?.id || "");
    document.getElementById("empIsAdmin").checked = emp ? emp.isAdmin : false;
    openModal("employeeModal");
  }

  async function handleSaveEmployee(e) {
    e.preventDefault();
    const id = document.getElementById("empId").value;
    const payload = {
      fullName: document.getElementById("empFullName").value,
      title: document.getElementById("empTitle").value,
      teamId: Number(document.getElementById("empTeamId").value),
      isAdmin: document.getElementById("empIsAdmin").checked
    };

    try {
      if (id) {
        await apiFetch(`/api/employees/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        showToast("Personel bilgileri güncellendi.", "success");
      } else {
        await apiFetch("/api/employees", { method: "POST", body: JSON.stringify(payload) });
        showToast("Yeni personel eklendi.", "success");
      }
      closeModal("employeeModal");
      await reloadAll();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  async function deleteEmployee(id) {
    const emp = state.employees.find(e => e.id === id);
    if (!confirm(`"${emp?.fullName}" adlı personeli ve tüm izin kayıtlarını silmek istiyor musunuz?`)) return;
    try {
      await apiFetch(`/api/employees/${id}`, { method: "DELETE" });
      showToast("Personel silindi.", "success");
      await reloadAll();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  // --- EKİP YÖNETİMİ ---
  function renderTeamsGrid() {
    if (state.teams.length === 0) {
      els.teamsGrid.innerHTML = `<div class="empty-state">Henüz ekip eklenmemiş.</div>`;
      return;
    }

    els.teamsGrid.innerHTML = state.teams.map(t => `
      <div class="team-card" style="border-top-color:${escHtml(t.color)}">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
          <strong style="font-size:16px;">${escHtml(t.name)}</strong>
          <span class="team-dot" style="background:${escHtml(t.color)};width:14px;height:14px;"></span>
        </div>
        <div class="team-stats">
          <div>
            <div class="team-stat-num">${t.employeeCount}</div>
            <div class="team-stat-lbl">Personel</div>
          </div>
          <div>
            <div class="team-stat-num">${t.adminCount}</div>
            <div class="team-stat-lbl">Admin</div>
          </div>
          <div>
            <div class="team-stat-num">${t.maxConcurrentLeaves}</div>
            <div class="team-stat-lbl">Günlük Limit</div>
          </div>
        </div>
        <div class="muted">Aktif izin kaydı: <strong>${t.activeLeaveCount}</strong></div>
        <div class="actions-cell">
          <button type="button" class="btn btn-secondary btn-sm" data-edit-team="${t.id}">Düzenle</button>
          <button type="button" class="btn btn-ghost-danger btn-sm" data-del-team="${t.id}">Sil</button>
        </div>
      </div>
    `).join("");

    els.teamsGrid.querySelectorAll("[data-edit-team]").forEach(btn => {
      btn.addEventListener("click", () => {
        const team = state.teams.find(x => x.id === Number(btn.dataset.editTeam));
        openTeamModal(team);
      });
    });

    els.teamsGrid.querySelectorAll("[data-del-team]").forEach(btn => {
      btn.addEventListener("click", () => deleteTeam(Number(btn.dataset.delTeam)));
    });
  }

  function openTeamModal(team) {
    document.getElementById("teamModalTitle").textContent = team ? "Ekip Düzenle" : "Yeni Ekip Ekle";
    document.getElementById("teamId").value = team ? String(team.id) : "";
    document.getElementById("teamName").value = team ? team.name : "";
    document.getElementById("teamColor").value = team ? team.color : "#2563eb";
    document.getElementById("teamMaxConcurrent").value = team ? String(team.maxConcurrentLeaves) : "1";
    openModal("teamModal");
  }

  async function handleSaveTeam(e) {
    e.preventDefault();
    const id = document.getElementById("teamId").value;
    const payload = {
      name: document.getElementById("teamName").value,
      color: document.getElementById("teamColor").value,
      maxConcurrentLeaves: Number(document.getElementById("teamMaxConcurrent").value) || 1
    };

    try {
      if (id) {
        await apiFetch(`/api/teams/${id}`, { method: "PUT", body: JSON.stringify(payload) });
        showToast("Ekip güncellendi.", "success");
      } else {
        await apiFetch("/api/teams", { method: "POST", body: JSON.stringify(payload) });
        showToast("Yeni ekip oluşturuldu.", "success");
      }
      closeModal("teamModal");
      await reloadAll();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  async function deleteTeam(id) {
    const team = state.teams.find(t => t.id === id);
    if (!confirm(`"${team?.name}" ekibini silmek istiyor musunuz?`)) return;
    try {
      await apiFetch(`/api/teams/${id}`, { method: "DELETE" });
      showToast("Ekip silindi.", "success");
      await reloadAll();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  init();
})();
