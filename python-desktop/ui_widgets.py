import calendar
import datetime as dt
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional

from db_core import TR_DAYS, TR_MONTHS


def apply_modern_style(root: tk.Tk):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg="#f1f5f9")
    style.configure("TFrame", background="#f1f5f9")
    style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
    style.configure("Top.TFrame", background="#0f172a")
    style.configure("TopAdmin.TFrame", background="#1e1b4b")

    style.configure("TLabel", background="#f1f5f9", foreground="#0f172a", font=("Segoe UI", 10))
    style.configure("Card.TLabel", background="#ffffff", foreground="#0f172a", font=("Segoe UI", 10))
    style.configure("Muted.TLabel", background="#ffffff", foreground="#64748b", font=("Segoe UI", 9))
    style.configure("Title.TLabel", background="#ffffff", foreground="#0f172a", font=("Segoe UI", 12, "bold"))

    style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))
    style.configure("TButton", font=("Segoe UI", 9), padding=(8, 4))
    style.configure("Treeview", font=("Segoe UI", 9), rowheight=26)
    style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))


class MonthlyCalendarFrame(tk.Frame):
    """Aylık görsel izin takvimi ızgarası (çakışma vurgulu)."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg="#cbd5e1", **kwargs)
        self._cells: List[tk.Widget] = []

    def render(
        self,
        year: int,
        month: int,
        leaves: List[dict],
        conflicts: List[dict],
        current_employee_id: Optional[int] = None,
        show_team_prefix: bool = False,
    ):
        for w in self.winfo_children():
            w.destroy()

        for col in range(7):
            self.grid_columnconfigure(col, weight=1, uniform="calcol")

        # Gün başlıkları
        for col, day_name in enumerate(TR_DAYS):
            hdr = tk.Label(
                self,
                text=day_name,
                bg="#e2e8f0",
                fg="#334155",
                font=("Segoe UI", 9, "bold"),
                pady=5,
            )
            hdr.grid(row=0, column=col, sticky="nsew", padx=(0, 1), pady=(0, 1))

        conflict_map: Dict[str, List[dict]] = {}
        for c in conflicts:
            conflict_map.setdefault(c["date"], []).append(c)

        active_leaves = [l for l in leaves if l["status"] != "Reddedildi"]
        today_iso = dt.date.today().isoformat()

        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdatescalendar(year, month)

        for r_idx, week in enumerate(weeks, start=1):
            self.grid_rowconfigure(r_idx, weight=1, minsize=86)
            for c_idx, cell_date in enumerate(week):
                iso = cell_date.isoformat()
                is_other = cell_date.month != month
                is_weekend = c_idx in (5, 6)
                is_today = iso == today_iso
                day_conflicts = [] if is_other else conflict_map.get(iso, [])
                day_leaves = (
                    []
                    if is_other
                    else [l for l in active_leaves if l["start_date"] <= iso <= l["end_date"]]
                )

                bg = "#ffffff"
                if is_other:
                    bg = "#f8fafc"
                elif day_conflicts:
                    bg = "#fef2f2"
                elif is_today:
                    bg = "#eff6ff"
                elif is_weekend:
                    bg = "#fafafa"

                cell = tk.Frame(
                    self,
                    bg=bg,
                    highlightthickness=2 if day_conflicts else 0,
                    highlightbackground="#ef4444" if day_conflicts else bg,
                )
                cell.grid(row=r_idx, column=c_idx, sticky="nsew", padx=(0, 1), pady=(0, 1))

                top_row = tk.Frame(cell, bg=bg)
                top_row.pack(fill="x", padx=4, pady=(3, 2))

                day_fg = "#94a3b8" if is_other else ("#1d4ed8" if is_today else "#0f172a")
                tk.Label(
                    top_row,
                    text=str(cell_date.day),
                    bg=bg,
                    fg=day_fg,
                    font=("Segoe UI", 9, "bold"),
                ).pack(side="left")

                if day_conflicts:
                    total_p = sum(c["count"] for c in day_conflicts)
                    tk.Label(
                        top_row,
                        text=f"! {total_p} kişi",
                        bg="#dc2626",
                        fg="#ffffff",
                        font=("Segoe UI", 7, "bold"),
                        padx=4,
                    ).pack(side="right")

                for lv in day_leaves[:3]:
                    is_me = current_employee_id is not None and lv["employee_id"] == current_employee_id
                    pill_bg = "#bfdbfe" if is_me else ("#fef3c7" if lv["status"] == "Beklemede" else "#dcfce7")
                    pill_fg = "#1e3a8a" if is_me else ("#92400e" if lv["status"] == "Beklemede" else "#166534")
                    text = lv["employee_name"]
                    if show_team_prefix:
                        short_team = lv["team_name"].split(" ")[0]
                        text = f"{lv['employee_name']} ({short_team})"
                    if len(text) > 22:
                        text = text[:20] + "…"
                    tk.Label(
                        cell,
                        text=text,
                        bg=pill_bg,
                        fg=pill_fg,
                        font=("Segoe UI", 8, "bold" if is_me else "normal"),
                        anchor="w",
                        padx=4,
                    ).pack(fill="x", padx=3, pady=1)

                if len(day_leaves) > 3:
                    tk.Label(
                        cell,
                        text=f"+{len(day_leaves) - 3} kişi daha",
                        bg=bg,
                        fg="#64748b",
                        font=("Segoe UI", 7),
                        anchor="w",
                        padx=4,
                    ).pack(fill="x", padx=3)


def format_month_tr(year: int, month: int) -> str:
    return f"{TR_MONTHS[month - 1]} {year}"
