const TR_MONTHS = [
  "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
  "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
];

const TR_DAYS_SHORT = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"];

function escHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    throw new Error(data?.error || `Sunucu hatası (${res.status})`);
  }
  return data;
}

function showToast(message, type = "info") {
  let container = document.getElementById("toastContainer");
  if (!container) {
    container = document.createElement("div");
    container.id = "toastContainer";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function toIsoDate(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function toYearMonth(date) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  return `${y}-${m}`;
}

function formatDateTR(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.split("-");
  return `${d}.${m}.${y}`;
}

function formatMonthLabel(year, monthIndex) {
  return `${TR_MONTHS[monthIndex]} ${year}`;
}

function statusBadgeHtml(status) {
  if (status === "Onaylandı") return `<span class="badge badge-approved">Onaylandı</span>`;
  if (status === "Reddedildi") return `<span class="badge badge-rejected">Reddedildi</span>`;
  return `<span class="badge badge-pending">Beklemede</span>`;
}

function daysBetweenInclusive(startIso, endIso) {
  if (!startIso || !endIso) return 0;
  const s = new Date(startIso + "T00:00:00");
  const e = new Date(endIso + "T00:00:00");
  const diff = Math.round((e - s) / 86400000) + 1;
  return diff > 0 ? diff : 0;
}

/**
 * Aylık takvim ızgarası üretir.
 */
function renderMonthlyCalendar(container, { year, monthIndex, leaves, conflicts = [], currentEmployeeId = null, showTeamName = false }) {
  const firstDay = new Date(year, monthIndex, 1);
  const startDow = (firstDay.getDay() + 6) % 7; // Pazartesi = 0
  const daysInMonth = new Date(year, monthIndex + 1, 0).getDate();
  const todayIso = toIsoDate(new Date());

  // Çakışmaları tarih bazlı haritala
  const conflictMap = new Map();
  for (const c of conflicts) {
    if (!conflictMap.has(c.date)) conflictMap.set(c.date, []);
    conflictMap.get(c.date).push(c);
  }

  // Reddedilmemiş izinleri tarih bazlı haritala
  const activeLeaves = leaves.filter(l => l.status !== "Reddedildi");

  let html = `<div class="calendar-grid">`;
  for (const dow of TR_DAYS_SHORT) {
    html += `<div class="cal-dow">${dow}</div>`;
  }

  const totalCells = Math.ceil((startDow + daysInMonth) / 7) * 7;
  for (let i = 0; i < totalCells; i++) {
    const dayNum = i - startDow + 1;
    const cellDate = new Date(year, monthIndex, dayNum);
    const isOtherMonth = cellDate.getMonth() !== monthIndex;
    const iso = toIsoDate(cellDate);
    const dow = i % 7;
    const isWeekend = dow === 5 || dow === 6;
    const isToday = iso === todayIso;

    const dayLeaves = activeLeaves.filter(l => l.startDate <= iso && l.endDate >= iso);
    const dayConflicts = conflictMap.get(iso) || [];

    const classes = ["cal-cell"];
    if (isOtherMonth) classes.push("other-month");
    if (isWeekend) classes.push("weekend");
    if (isToday) classes.push("today");
    if (dayConflicts.length > 0 && !isOtherMonth) classes.push("has-conflict");

    html += `<div class="${classes.join(" ")}">`;
    html += `<div class="cal-day-head"><span>${cellDate.getDate()}</span>`;
    if (dayConflicts.length > 0 && !isOtherMonth) {
      const totalPeople = dayConflicts.reduce((acc, c) => acc + c.count, 0);
      html += `<span class="cal-conflict-tag" title="Aynı gün birden fazla izin çakışması">! ${totalPeople} kişi</span>`;
    }
    html += `</div>`;

    if (!isOtherMonth) {
      for (const lv of dayLeaves.slice(0, 4)) {
        const isMe = currentEmployeeId && lv.employeeId === currentEmployeeId;
        const pillClasses = ["cal-pill"];
        if (isMe) pillClasses.push("is-me");
        if (lv.status === "Beklemede") pillClasses.push("is-pending");
        const label = showTeamName ? `${lv.employeeName} (${lv.teamName.split(" ")[0]})` : lv.employeeName;
        const title = `${lv.employeeName} — ${lv.teamName} | ${lv.leaveType} (${lv.status}) | ${formatDateTR(lv.startDate)} - ${formatDateTR(lv.endDate)}`;
        html += `<div class="${pillClasses.join(" ")}" style="border-left-color:${escHtml(lv.teamColor)}" title="${escHtml(title)}">${escHtml(label)}</div>`;
      }
      if (dayLeaves.length > 4) {
        html += `<div class="muted" style="font-size:11px;padding-left:4px">+${dayLeaves.length - 4} kişi daha</div>`;
      }
    }

    html += `</div>`;
  }

  html += `</div>`;
  container.innerHTML = html;
}
