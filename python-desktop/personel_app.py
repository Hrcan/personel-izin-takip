import argparse
import datetime as dt
import json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from db_core import LeaveDatabase, format_date_tr
from ui_widgets import MonthlyCalendarFrame, apply_modern_style, format_month_tr

USER_PREFS_PATH = Path.home() / ".personel_izin_user.json"


APP_VERSION = "1.2.0"


class PersonelApp(tk.Tk):
    def __init__(self, data_dir: str = None):
        super().__init__()
        self.title(f"Personel İzin Takip v{APP_VERSION}")
        self.geometry("1240x760")
        self.minsize(1020, 660)
        apply_modern_style(self)

        self.db = LeaveDatabase(custom_data_dir=data_dir)
        self.teams = []
        self.employees = []
        self.team_leaves = []
        self.team_conflicts = []
        self.selected_team_id = None
        self.selected_employee_id = None

        today = dt.date.today()
        self.cal_year = today.year
        self.cal_month = today.month

        self._build_ui()
        self._load_teams_and_prefs()

    def _build_ui(self):
        # Üst Bar
        top = tk.Frame(self, bg="#0f172a", height=58)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top,
            text="  Personel İzin Takip",
            bg="#0f172a",
            fg="#ffffff",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=12)

        self.lbl_data_dir = tk.Label(
            top,
            text=f"Ortak Dizin: {self.db.data_dir}",
            bg="#0f172a",
            fg="#94a3b8",
            font=("Segoe UI", 9),
        )
        self.lbl_data_dir.pack(side="left", padx=12)

        tk.Button(
            top,
            text="↻ Yenile",
            command=self._refresh_all,
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            cursor="hand2",
        ).pack(side="right", padx=16)

        # Ana İçerik (Sol: Form | Sağ: Ekip Takvimi ve Listeler)
        body = tk.Frame(self, bg="#f1f5f9")
        body.pack(fill="both", expand=True, padx=16, pady=14)

        left = tk.Frame(body, bg="#ffffff", width=340, highlightbackground="#cbd5e1", highlightthickness=1)
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)

        right = tk.Frame(body, bg="#ffffff", highlightbackground="#cbd5e1", highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)

        self._build_left_form(left)
        self._build_right_panel(right)

    def _build_left_form(self, parent):
        pad = tk.Frame(parent, bg="#ffffff")
        pad.pack(fill="both", expand=True, padx=16, pady=14)

        tk.Label(pad, text="İzin Talebi Oluştur", bg="#ffffff", fg="#0f172a", font=("Segoe UI", 13, "bold")).pack(
            anchor="w"
        )
        tk.Label(
            pad,
            text="Ekibini ve adını seç, tarihleri gir.",
            bg="#ffffff",
            fg="#64748b",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 12))

        # Ekip
        tk.Label(pad, text="Ekibiniz", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.cmb_team = ttk.Combobox(pad, state="readonly")
        self.cmb_team.pack(fill="x", pady=(3, 10))
        self.cmb_team.bind("<<ComboboxSelected>>", lambda e: self._on_team_change())

        # Personel
        tk.Label(pad, text="Adınız Soyadınız", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.cmb_emp = ttk.Combobox(pad, state="readonly")
        self.cmb_emp.pack(fill="x", pady=(3, 10))
        self.cmb_emp.bind("<<ComboboxSelected>>", lambda e: self._on_emp_change())

        # Tarihler
        today_iso = dt.date.today().isoformat()
        dates_row = tk.Frame(pad, bg="#ffffff")
        dates_row.pack(fill="x", pady=(0, 4))
        dates_row.grid_columnconfigure(0, weight=1)
        dates_row.grid_columnconfigure(1, weight=1)

        tk.Label(dates_row, text="Başlangıç (YYYY-AA-GG)", bg="#ffffff", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        tk.Label(dates_row, text="Bitiş (YYYY-AA-GG)", bg="#ffffff", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=1, sticky="w"
        )

        self.var_start = tk.StringVar(value=today_iso)
        self.var_end = tk.StringVar(value=today_iso)
        self.ent_start = ttk.Entry(dates_row, textvariable=self.var_start)
        self.ent_start.grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=3)
        self.ent_end = ttk.Entry(dates_row, textvariable=self.var_end)
        self.ent_end.grid(row=1, column=1, sticky="ew", pady=3)

        self.var_start.trace_add("write", lambda *_: self._update_date_preview())
        self.var_end.trace_add("write", lambda *_: self._update_date_preview())

        self.lbl_days = tk.Label(pad, text="Seçilen süre: 1 gün", bg="#ffffff", fg="#64748b", font=("Segoe UI", 9))
        self.lbl_days.pack(anchor="w", pady=(0, 8))

        self.lbl_overlap = tk.Label(
            pad,
            text="",
            bg="#fffbeb",
            fg="#92400e",
            font=("Segoe UI", 9),
            wraplength=290,
            justify="left",
            padx=8,
            pady=6,
            highlightbackground="#fde68a",
            highlightthickness=1,
        )

        # İzin Türü
        tk.Label(pad, text="İzin Türü", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(4, 0))
        self.cmb_type = ttk.Combobox(
            pad,
            state="readonly",
            values=["Yıllık İzin", "Mazeret İzni", "Hastalık İzni", "Ücretsiz İzin"],
        )
        self.cmb_type.current(0)
        self.cmb_type.pack(fill="x", pady=(3, 10))

        # Açıklama
        tk.Label(pad, text="Açıklama (Opsiyonel)", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.txt_note = tk.Text(pad, height=3, font=("Segoe UI", 9), relief="solid", borderwidth=1)
        self.txt_note.pack(fill="x", pady=(3, 12))

        tk.Button(
            pad,
            text="İzin Talebini Kaydet",
            command=self._submit_leave,
            bg="#2563eb",
            fg="#ffffff",
            activebackground="#1d4ed8",
            activeforeground="#ffffff",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            pady=8,
            cursor="hand2",
        ).pack(fill="x")

        tk.Label(
            pad,
            text="Not: Sadece kendi ekibinizin izinlerini görürsünüz.\nAynı tarih çakışmaları Admin Paneline bildirilir.",
            bg="#ffffff",
            fg="#64748b",
            font=("Segoe UI", 8),
            justify="left",
        ).pack(anchor="w", pady=(12, 0))

    def _build_right_panel(self, parent):
        header = tk.Frame(parent, bg="#ffffff")
        header.pack(fill="x", padx=16, pady=(14, 8))

        self.lbl_team_title = tk.Label(
            header, text="Ekip İzin Takvimi", bg="#ffffff", fg="#0f172a", font=("Segoe UI", 13, "bold")
        )
        self.lbl_team_title.pack(side="left")

        nav = tk.Frame(header, bg="#ffffff")
        nav.pack(side="right")

        ttk.Button(nav, text="◀ Önceki", command=lambda: self._shift_month(-1)).pack(side="left", padx=2)
        self.lbl_month = tk.Label(
            nav, text="", bg="#ffffff", fg="#0f172a", font=("Segoe UI", 10, "bold"), width=15
        )
        self.lbl_month.pack(side="left", padx=6)
        ttk.Button(nav, text="Sonraki ▶", command=lambda: self._shift_month(1)).pack(side="left", padx=2)
        ttk.Button(nav, text="Bugün", command=self._go_today).pack(side="left", padx=(6, 0))

        self.nb = ttk.Notebook(parent)
        self.nb.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        # Sekme 1: Takvim
        tab_cal = tk.Frame(self.nb, bg="#ffffff")
        self.nb.add(tab_cal, text="  Takvim Görünümü  ")
        self.cal_widget = MonthlyCalendarFrame(tab_cal)
        self.cal_widget.pack(fill="both", expand=True, padx=4, pady=6)

        legend = tk.Label(
            tab_cal,
            text="Mavi: Kendi izniniz  |  Sarı: Onay bekliyor  |  Yeşil: Onaylandı  |  Kırmızı çerçeve: Aynı gün birden fazla ekip arkadaşı izinli",
            bg="#ffffff",
            fg="#64748b",
            font=("Segoe UI", 8),
        )
        legend.pack(anchor="w", padx=6, pady=(0, 4))

        # Sekme 2: Ekip İzin Listesi
        tab_list = tk.Frame(self.nb, bg="#ffffff")
        self.nb.add(tab_list, text="  Ekip İzin Listesi  ")
        cols = ("personel", "tarih", "gun", "tur", "durum")
        self.tree_team = ttk.Treeview(tab_list, columns=cols, show="headings")
        for c, h, w in [
            ("personel", "Personel", 220),
            ("tarih", "Tarih Aralığı", 180),
            ("gun", "Gün", 60),
            ("tur", "İzin Türü", 120),
            ("durum", "Durum", 100),
        ]:
            self.tree_team.heading(c, text=h)
            self.tree_team.column(c, width=w)
        self.tree_team.pack(fill="both", expand=True, padx=6, pady=6)

        # Sekme 3: Kendi İzinlerim
        tab_mine = tk.Frame(self.nb, bg="#ffffff")
        self.nb.add(tab_mine, text="  Kendi İzinlerim  ")

        mine_bar = tk.Frame(tab_mine, bg="#ffffff")
        mine_bar.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Button(mine_bar, text="Seçili Bekleyen İzni İptal Et", command=self._cancel_my_leave).pack(side="right")

        cols_m = ("id", "tarih", "gun", "tur", "not", "durum")
        self.tree_mine = ttk.Treeview(tab_mine, columns=cols_m, show="headings")
        for c, h, w in [
            ("id", "#", 45),
            ("tarih", "Tarih Aralığı", 170),
            ("gun", "Gün", 55),
            ("tur", "Tür", 110),
            ("not", "Açıklama", 200),
            ("durum", "Durum", 100),
        ]:
            self.tree_mine.heading(c, text=h)
            self.tree_mine.column(c, width=w)
        self.tree_mine.pack(fill="both", expand=True, padx=6, pady=6)

    def _load_prefs(self) -> dict:
        if USER_PREFS_PATH.exists():
            try:
                return json.loads(USER_PREFS_PATH.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_prefs(self):
        try:
            USER_PREFS_PATH.write_text(
                json.dumps({"team_id": self.selected_team_id, "employee_id": self.selected_employee_id}),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _load_teams_and_prefs(self):
        prefs = self._load_prefs()
        self.teams = self.db.get_teams()
        self.cmb_team["values"] = [f"{t['name']} ({t['employee_count']} kişi)" for t in self.teams]

        if not self.teams:
            return

        saved_tid = prefs.get("team_id")
        idx = next((i for i, t in enumerate(self.teams) if t["id"] == saved_tid), 0)
        self.cmb_team.current(idx)
        self.selected_team_id = self.teams[idx]["id"]
        self._load_employees_for_team(saved_emp_id=prefs.get("employee_id"))
        self._load_team_leaves()

    def _on_team_change(self):
        idx = self.cmb_team.current()
        if idx < 0:
            return
        self.selected_team_id = self.teams[idx]["id"]
        self.selected_employee_id = None
        self._save_prefs()
        self._load_employees_for_team()
        self._load_team_leaves()

    def _load_employees_for_team(self, saved_emp_id=None):
        if not self.selected_team_id:
            return
        self.employees = self.db.get_employees(team_id=self.selected_team_id)
        self.cmb_emp["values"] = [
            f"{e['full_name']}" + (f" — {e['title']}" if e["title"] else "") for e in self.employees
        ]
        if saved_emp_id:
            idx = next((i for i, e in enumerate(self.employees) if e["id"] == saved_emp_id), -1)
            if idx >= 0:
                self.cmb_emp.current(idx)
                self.selected_employee_id = self.employees[idx]["id"]
                return
        self.cmb_emp.set("")

    def _on_emp_change(self):
        idx = self.cmb_emp.current()
        if idx >= 0:
            self.selected_employee_id = self.employees[idx]["id"]
            self._save_prefs()
            self._render_views()
            self._update_date_preview()

    def _shift_month(self, delta: int):
        m = self.cal_month + delta
        y = self.cal_year
        if m < 1:
            m = 12
            y -= 1
        elif m > 12:
            m = 1
            y += 1
        self.cal_year, self.cal_month = y, m
        self._load_team_leaves()

    def _go_today(self):
        t = dt.date.today()
        self.cal_year, self.cal_month = t.year, t.month
        self._load_team_leaves()

    def _refresh_all(self):
        self.teams = self.db.get_teams()
        self._load_employees_for_team(saved_emp_id=self.selected_employee_id)
        self._load_team_leaves()

    def _load_team_leaves(self):
        self.lbl_month.config(text=format_month_tr(self.cal_year, self.cal_month))
        team = next((t for t in self.teams if t["id"] == self.selected_team_id), None)
        if team:
            self.lbl_team_title.config(text=f"{team['name']} — İzin Takvimi")
            self.team_leaves = self.db.get_leaves(
                team_id=self.selected_team_id, year=self.cal_year, month=self.cal_month
            )
            self.team_conflicts = self.db.compute_conflicts(
                team_id=self.selected_team_id, year=self.cal_year, month=self.cal_month
            )
        else:
            self.team_leaves = []
            self.team_conflicts = []
        self._render_views()
        self._update_date_preview()

    def _render_views(self):
        self.cal_widget.render(
            self.cal_year,
            self.cal_month,
            self.team_leaves,
            self.team_conflicts,
            current_employee_id=self.selected_employee_id,
            show_team_prefix=False,
        )

        # Ekip listesi
        for item in self.tree_team.get_children():
            self.tree_team.delete(item)
        for lv in self.team_leaves:
            if lv["status"] == "Reddedildi":
                continue
            name = lv["employee_name"] + (" [Admin]" if lv["employee_is_admin"] else "")
            self.tree_team.insert(
                "",
                "end",
                values=(
                    name,
                    f"{format_date_tr(lv['start_date'])} - {format_date_tr(lv['end_date'])}",
                    f"{lv['day_count']} gün",
                    lv["leave_type"],
                    lv["status"],
                ),
            )

        # Kendi izinlerim
        for item in self.tree_mine.get_children():
            self.tree_mine.delete(item)
        if self.selected_employee_id:
            for lv in self.team_leaves:
                if lv["employee_id"] != self.selected_employee_id:
                    continue
                self.tree_mine.insert(
                    "",
                    "end",
                    values=(
                        lv["id"],
                        f"{format_date_tr(lv['start_date'])} - {format_date_tr(lv['end_date'])}",
                        f"{lv['day_count']} gün",
                        lv["leave_type"],
                        lv["note"] or "—",
                        lv["status"],
                    ),
                )

    def _update_date_preview(self):
        s_str = self.var_start.get().strip()
        e_str = self.var_end.get().strip()
        try:
            s = dt.date.fromisoformat(s_str)
            e = dt.date.fromisoformat(e_str)
            days = (e - s).days + 1
            if days <= 0:
                self.lbl_days.config(text="Bitiş tarihi başlangıçtan önce olamaz.", fg="#dc2626")
                self.lbl_overlap.pack_forget()
                return
            self.lbl_days.config(text=f"Seçilen süre: {days} gün", fg="#475569")
        except ValueError:
            self.lbl_days.config(text="Tarih formatı: YYYY-AA-GG (örn. 2026-12-28)", fg="#dc2626")
            self.lbl_overlap.pack_forget()
            return

        overlapping = [
            l["employee_name"]
            for l in self.team_leaves
            if l["status"] != "Reddedildi"
            and l["employee_id"] != self.selected_employee_id
            and l["start_date"] <= e_str
            and l["end_date"] >= s_str
        ]
        names = sorted(set(overlapping))
        if names:
            self.lbl_overlap.config(
                text=f"Çakışma Bilgisi: Seçtiğiniz tarihlerde ekibinizden {', '.join(names)} da izinli görünüyor. Kaydedebilirsiniz, Admin Paneline uyarı düşecektir."
            )
            self.lbl_overlap.pack(fill="x", pady=(0, 8), before=self.cmb_type.master.winfo_children()[-5])
        else:
            self.lbl_overlap.pack_forget()

    def _submit_leave(self):
        if not self.selected_employee_id:
            messagebox.showwarning("Eksik Seçim", "Lütfen önce ekibinizi ve adınızı seçiniz.")
            return
        s_str = self.var_start.get().strip()
        e_str = self.var_end.get().strip()
        note = self.txt_note.get("1.0", "end").strip()
        try:
            _, conflicts = self.db.create_leave(
                employee_id=self.selected_employee_id,
                start_date=s_str,
                end_date=e_str,
                leave_type=self.cmb_type.get(),
                note=note,
            )
            self.txt_note.delete("1.0", "end")
            s_dt = dt.date.fromisoformat(s_str)
            self.cal_year, self.cal_month = s_dt.year, s_dt.month
            self._load_team_leaves()

            if conflicts:
                messagebox.showwarning(
                    "Kaydedildi (Çakışma Uyarısı)",
                    f"İzin talebiniz kaydedildi ancak {len(conflicts)} günde ekip arkadaşınızla çakışma tespit edildi. Admin Panelinde uyarı gösterilecektir.",
                )
            else:
                messagebox.showinfo("Başarılı", "İzin talebiniz başarıyla kaydedildi.")
        except Exception as ex:
            messagebox.showerror("Hata", str(ex))

    def _cancel_my_leave(self):
        sel = self.tree_mine.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "İptal etmek için tablodan bir izin seçiniz.")
            return
        vals = self.tree_mine.item(sel[0], "values")
        leave_id, status = int(vals[0]), vals[5]
        if status != "Beklemede":
            messagebox.showwarning("İptal Edilemez", "Sadece 'Beklemede' durumundaki izinler iptal edilebilir.")
            return
        if not messagebox.askyesno("Onay", "Seçili izin talebini iptal etmek istiyor musunuz?"):
            return
        try:
            self.db.delete_leave(leave_id)
            self._load_team_leaves()
            messagebox.showinfo("İptal Edildi", "İzin talebiniz silindi.")
        except Exception as ex:
            messagebox.showerror("Hata", str(ex))


def main():
    parser = argparse.ArgumentParser(description="Personel İzin Takip Uygulaması")
    parser.add_argument("--data-dir", default=None, help="Ortak veri klasörü yolu")
    args = parser.parse_args()
    app = PersonelApp(data_dir=args.data_dir)
    app.mainloop()


if __name__ == "__main__":
    main()
