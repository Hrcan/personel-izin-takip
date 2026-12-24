(() => {
  const state = {
    teams: [],
    employees: [],
    teamLeaves: [],
    teamConflicts: [],
    selectedTeamId: null,
    selectedEmployeeId: null,
    year: new Date().getFullYear(),
    monthIndex: new Date().getMonth(),
    activeTab: "calendar"
  };

  const els = {
    teamSelect: document.getElementById("teamSelect"),
    employeeSelect: document.getElementById("employeeSelect"),
    startDate: document.getElementById("startDate"),
    endDate: document.getElementById("endDate"),
    leaveType: document.getElementById("leaveType"),
    leaveNote: document.getElementById("leaveNote"),
    dayCountInfo: document.getElementById("dayCountInfo"),
    overlapPreview: document.getElementById("overlapPreview"),
    leaveForm: document.getElementById("leaveForm"),
    submitBtn: document.getElementById("submitBtn"),
    activeUserPill: document.getElementById("activeUserPill"),
    teamCalendarTitle: document.getElementById("teamCalendarTitle"),
    teamCalendarSubtitle: document.getElementById("teamCalendarSubtitle"),
    monthLabel: document.getElementById("monthLabel"),
    calendarContainer: document.getElementById("calendarContainer"),
    teamLeavesBody: document.getElementById("teamLeavesBody"),
    myLeavesBody: document.getElementById("myLeavesBody"),
    prevMonthBtn: document.getElementById("prevMonthBtn"),
    nextMonthBtn: document.getElementById("nextMonthBtn"),
    todayBtn: document.getElementById("todayBtn")
  };

  async function init() {
    const today = toIsoDate(new Date());
    els.startDate.value = today;
    els.endDate.value = today;
    updateDayCount();

    bindEvents();
    await loadTeams();
  }

  function bindEvents() {
    els.teamSelect.addEventListener("change", async () => {
      state.selectedTeamId = Number(els.teamSelect.value) || null;
      state.selectedEmployeeId = null;
      localStorage.setItem("izin_teamId", state.selectedTeamId || "");
      localStorage.removeItem("izin_employeeId");
      await loadEmployeesForTeam();
      await loadTeamLeaves();
      updateActiveUserHeader();
    });

    els.employeeSelect.addEventListener("change", () => {
      state.selectedEmployeeId = Number(els.employeeSelect.value) || null;
      localStorage.setItem("izin_employeeId", state.selectedEmployeeId || "");
      updateActiveUserHeader();
      renderAllViews();
      checkOverlapPreview();
    });

    els.startDate.addEventListener("change", () => {
      if (!els.endDate.value || els.endDate.value < els.startDate.value) {
        els.endDate.value = els.startDate.value;
      }
      updateDayCount();
      checkOverlapPreview();
    });

    els.endDate.addEventListener("change", () => {
      updateDayCount();
      checkOverlapPreview();
    });

    els.leaveForm.addEventListener("submit", handleCreateLeave);

    els.prevMonthBtn.addEventListener("click", () => shiftMonth(-1));
    els.nextMonthBtn.addEventListener("click", () => shiftMonth(1));
    els.todayBtn.addEventListener("click", () => {
      const now = new Date();
      state.year = now.getFullYear();
      state.monthIndex = now.getMonth();
      loadTeamLeaves();
    });

    document.querySelectorAll(".tab-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        state.activeTab = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b === btn));
        ["calendar", "teamList", "myLeaves"].forEach(t => {
          document.getElementById(`tab-${t}`).style.display = t === state.activeTab ? "block" : "none";
        });
      });
    });
  }

  function shiftMonth(delta) {
    const dt = new Date(state.year, state.monthIndex + delta, 1);
    state.year = dt.getFullYear();
    state.monthIndex = dt.getMonth();
    loadTeamLeaves();
  }

  function updateDayCount() {
    const days = daysBetweenInclusive(els.startDate.value, els.endDate.value);
    els.dayCountInfo.textContent = days > 0 ? `Seçilen süre: ${days} gün` : "Geçerli bir tarih aralığı seçiniz.";
  }

  async function loadTeams() {
    try {
      state.teams = await apiFetch("/api/teams");
      els.teamSelect.innerHTML = `<option value="">Ekip seçiniz...</option>` +
        state.teams.map(t => `<option value="${t.id}">${escHtml(t.name)} (${t.employeeCount} kişi)</option>`).join("");

      const savedTeamId = Number(localStorage.getItem("izin_teamId"));
      const defaultTeam = state.teams.find(t => t.id === savedTeamId) || state.teams[0];
      if (defaultTeam) {
        state.selectedTeamId = defaultTeam.id;
        els.teamSelect.value = String(defaultTeam.id);
        await loadEmployeesForTeam();
        await loadTeamLeaves();
        updateActiveUserHeader();
      }
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  async function loadEmployeesForTeam() {
    if (!state.selectedTeamId) {
      state.employees = [];
      els.employeeSelect.innerHTML = `<option value="">Önce ekip seçiniz</option>`;
      els.employeeSelect.disabled = true;
      return;
    }

    try {
      state.employees = await apiFetch(`/api/employees?teamId=${state.selectedTeamId}`);
      els.employeeSelect.disabled = false;
      els.employeeSelect.innerHTML = `<option value="">Adınızı seçiniz...</option>` +
        state.employees.map(e =>
          `<option value="${e.id}">${escHtml(e.fullName)}${e.title ? " — " + escHtml(e.title) : ""}</option>`
        ).join("");

      const savedEmpId = Number(localStorage.getItem("izin_employeeId"));
      if (savedEmpId && state.employees.some(e => e.id === savedEmpId)) {
        state.selectedEmployeeId = savedEmpId;
        els.employeeSelect.value = String(savedEmpId);
      }
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  async function loadTeamLeaves() {
    els.monthLabel.textContent = formatMonthLabel(state.year, state.monthIndex);

    if (!state.selectedTeamId) {
      state.teamLeaves = [];
      state.teamConflicts = [];
      renderAllViews();
      return;
    }

    const ym = toYearMonth(new Date(state.year, state.monthIndex, 1));
    try {
      const data = await apiFetch(`/api/leaves?teamId=${state.selectedTeamId}&month=${ym}`);
      state.teamLeaves = data.leaves || [];
      state.teamConflicts = data.conflicts || [];
      renderAllViews();
      checkOverlapPreview();
    } catch (err) {
      showToast(err.message, "danger");
    }
  }

  function updateActiveUserHeader() {
    const team = state.teams.find(t => t.id === state.selectedTeamId);
    const emp = state.employees.find(e => e.id === state.selectedEmployeeId);

    if (team) {
      els.teamCalendarTitle.innerHTML = `<span class="team-dot" style="background:${escHtml(team.color)};margin-right:6px;"></span>${escHtml(team.name)} İzin Takvimi`;
      els.teamCalendarSubtitle.textContent = `Sadece ${team.name} üyelerinin izinleri görüntülenir (${team.employeeCount} kişi)`;
    } else {
      els.teamCalendarTitle.textContent = "Ekip İzin Takvimi";
      els.teamCalendarSubtitle.textContent = "Görüntülemek için sol taraftan ekibinizi seçin";
    }

    if (emp) {
      els.activeUserPill.innerHTML = `Seçili Personel: <strong>${escHtml(emp.fullName)}</strong>${emp.isAdmin ? ' <span class="badge badge-admin">Admin</span>' : ""}`;
    } else {
      els.activeUserPill.textContent = "Personel seçilmedi";
    }
  }

  function checkOverlapPreview() {
    const start = els.startDate.value;
    const end = els.endDate.value;
    if (!start || !end || end < start || !state.selectedTeamId) {
      els.overlapPreview.style.display = "none";
      return;
    }

    const overlapping = state.teamLeaves.filter(l =>
      l.status !== "Reddedildi" &&
      l.employeeId !== state.selectedEmployeeId &&
      l.startDate <= end &&
      l.endDate >= start
    );

    if (overlapping.length === 0) {
      els.overlapPreview.style.display = "none";
      return;
    }

    const names = [...new Set(overlapping.map(o => o.employeeName))];
    els.overlapPreview.style.display = "block";
    els.overlapPreview.innerHTML = `<strong>Bilgi — Tarih Çakışması:</strong> Seçtiğiniz tarihlerde ekibinizden <strong>${escHtml(names.join(", "))}</strong> da izinli görünüyor. Talebiniz kaydedilebilir ancak Admin Panelinde çakışma uyarısı oluşacaktır.`;
  }

  function renderAllViews() {
    renderMonthlyCalendar(els.calendarContainer, {
      year: state.year,
      monthIndex: state.monthIndex,
      leaves: state.teamLeaves,
      conflicts: state.teamConflicts,
      currentEmployeeId: state.selectedEmployeeId,
      showTeamName: false
    });

    renderTeamList();
    renderMyLeaves();
  }

  function renderTeamList() {
    const active = state.teamLeaves.filter(l => l.status !== "Reddedildi");
    if (active.length === 0) {
      els.teamLeavesBody.innerHTML = `<tr><td colspan="5" class="empty-state">Bu ay için ekip izin kaydı bulunmuyor.</td></tr>`;
      return;
    }

    els.teamLeavesBody.innerHTML = active.map(l => `
      <tr>
        <td>
          <strong>${escHtml(l.employeeName)}</strong>
          ${l.employeeIsAdmin ? '<span class="badge badge-admin" style="margin-left:4px;">Admin</span>' : ""}
          <div class="muted">${escHtml(l.employeeTitle)}</div>
        </td>
        <td>${formatDateTR(l.startDate)} – ${formatDateTR(l.endDate)}</td>
        <td>${l.dayCount} gün</td>
        <td>${escHtml(l.leaveType)}</td>
        <td>${statusBadgeHtml(l.status)}</td>
      </tr>
    `).join("");
  }

  function renderMyLeaves() {
    if (!state.selectedEmployeeId) {
      els.myLeavesBody.innerHTML = `<tr><td colspan="6" class="empty-state">Kendi izinlerinizi görmek için sol taraftan adınızı seçin.</td></tr>`;
      return;
    }

    const mine = state.teamLeaves.filter(l => l.employeeId === state.selectedEmployeeId);
    if (mine.length === 0) {
      els.myLeavesBody.innerHTML = `<tr><td colspan="6" class="empty-state">Bu ay için kayıtlı izniniz bulunmuyor.</td></tr>`;
      return;
    }

    els.myLeavesBody.innerHTML = mine.map(l => `
      <tr>
        <td><strong>${formatDateTR(l.startDate)} – ${formatDateTR(l.endDate)}</strong></td>
        <td>${l.dayCount} gün</td>
        <td>${escHtml(l.leaveType)}</td>
        <td>${escHtml(l.note || "—")}</td>
        <td>${statusBadgeHtml(l.status)}</td>
        <td>
          ${l.status === "Beklemede"
            ? `<button type="button" class="btn btn-ghost-danger btn-sm" data-cancel-id="${l.id}">İptal Et</button>`
            : `<span class="muted">—</span>`}
        </td>
      </tr>
    `).join("");

    els.myLeavesBody.querySelectorAll("[data-cancel-id]").forEach(btn => {
      btn.addEventListener("click", async () => {
        const id = btn.dataset.cancelId;
        if (!confirm("Bu izin talebini iptal etmek istiyor musunuz?")) return;
        try {
          await apiFetch(`/api/leaves/${id}`, { method: "DELETE" });
          showToast("İzin talebiniz iptal edildi.", "success");
          await loadTeamLeaves();
        } catch (err) {
          showToast(err.message, "danger");
        }
      });
    });
  }

  async function handleCreateLeave(e) {
    e.preventDefault();
    if (!state.selectedEmployeeId) {
      showToast("Lütfen önce ekibinizi ve adınızı seçin.", "warning");
      return;
    }

    els.submitBtn.disabled = true;
    try {
      const res = await apiFetch("/api/leaves", {
        method: "POST",
        body: JSON.stringify({
          employeeId: state.selectedEmployeeId,
          startDate: els.startDate.value,
          endDate: els.endDate.value,
          leaveType: els.leaveType.value,
          note: els.leaveNote.value
        })
      });

      els.leaveNote.value = "";
      if (res.conflicts && res.conflicts.length > 0) {
        showToast(`İzin talebiniz kaydedildi ancak ${res.conflicts.length} günde ekip içi çakışma uyarısı oluştu.`, "warning");
      } else {
        showToast("İzin talebiniz başarıyla kaydedildi.", "success");
      }

      // Takvimi seçilen izin ayına getir
      const [y, m] = els.startDate.value.split("-").map(Number);
      state.year = y;
      state.monthIndex = m - 1;
      await loadTeamLeaves();
    } catch (err) {
      showToast(err.message, "danger");
    } finally {
      els.submitBtn.disabled = false;
    }
  }

  init();
})();
