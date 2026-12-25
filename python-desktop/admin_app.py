import argparse
import datetime as dt
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from db_core import LeaveDatabase, format_date_tr
from ui_widgets import MonthlyCalendarFrame, apply_modern_style, format_month_tr


APP_VERSION = "1.2.0"


class AdminApp(tk.Tk):
    def __init__(self, data_dir: str = None):
        super().__init__()
        self.title(f"Admin Paneli — Personel İzin Takip v{APP_VERSION}")
        self.geometry("1340x820")
        self.minsize(1100, 700)
        apply_modern_style(self)

        self.db = LeaveDatabase(custom_data_dir=data_dir)
        self.teams = []
        self.employees = []
        self.leaves = []
        self.conflicts = []

        today = dt.date.today()
        self.cal_year = today.year
        self.cal_month = today.month

        self._build_ui()
        self._reload_all()

    def _build_ui(self):
        # Üst Bar
        top = tk.Frame(self, bg="#1e1b4b", height=58)
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Label(
            top,
            text="  İzin Yönetimi — Admin Paneli",
            bg="#1e1b4b",
            fg="#ffffff",
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=12)

        tk.Label(
            top,
            text=f"Ortak Dizin: {self.db.data_dir}",
            bg="#1e1b4b",
            fg="#c7d2fe",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=12)

        tk.Button(
            top,
            text="↻ Yenile",
            command=self._reload_all,
            bg="#4f46e5",
            fg="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            cursor="hand2",
        ).pack(side="right", padx=(6, 16))

        tk.Button(
            top,
            text="Excel (CSV) İndir",
            command=self._export_csv,
            bg="#059669",
            fg="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            cursor="hand2",
        ).pack(side="right", padx=6)

        # KPI Satırı
        kpi_row = tk.Frame(self, bg="#f1f5f9")
        kpi_row.pack(fill="x", padx=16, pady=(12, 8))
        for i in range(4):
            kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        self.kpi_teams = self._make_kpi(kpi_row, 0, "TOPLAM EKİP", "0", "Aktif ekip")
        self.kpi_emps = self._make_kpi(kpi_row, 1, "TOPLAM PERSONEL", "0", "0 admin")
        self.kpi_pending = self._make_kpi(kpi_row, 2, "BEKLEYEN TALEPLER", "0", "Seçili ay")
        self.kpi_conflicts = self._make_kpi(kpi_row, 3, "ÇAKIŞAN GÜN SAYISI", "0", "Aynı tarihte çoklu izin", danger=True)

        # Çakışma Uyarı Paneli
        self.conflict_frame = tk.Frame(self, bg="#fef2f2", highlightbackground="#ef4444", highlightthickness=2)
        c_head = tk.Frame(self.conflict_frame, bg="#fef2f2")
        c_head.pack(fill="x", padx=12, pady=(8, 4))

        self.lbl_conflict_title = tk.Label(
            c_head,
            text="ÇAKIŞMA UYARISI",
            bg="#fef2f2",
            fg="#991b1b",
            font=("Segoe UI", 11, "bold"),
        )
        self.lbl_conflict_title.pack(side="left")

        ttk.Button(c_head, text="Seçili Çakışmayı Onayla", command=lambda: self._quick_conflict_status("Onaylandı")).pack(
            side="right", padx=4
        )
        ttk.Button(c_head, text="Seçili Çakışmayı Reddet", command=lambda: self._quick_conflict_status("Reddedildi")).pack(
            side="right", padx=4
        )

        self.tree_conflicts = ttk.Treeview(
            self.conflict_frame,
            columns=("leave_id", "tarih", "ekip", "personel", "aralik", "durum", "ozet"),
            show="headings",
            height=4,
        )
        for col, head, w in [
            ("leave_id", "İzin #", 60),
            ("tarih", "Çakışan Gün", 105),
            ("ekip", "Ekip", 200),
            ("personel", "Personel", 180),
            ("aralik", "İzin Aralığı", 170),
            ("durum", "Durum", 95),
            ("ozet", "Çakışma Detayı", 200),
        ]:
            self.tree_conflicts.heading(col, text=head)
            self.tree_conflicts.column(col, width=w)
        self.tree_conflicts.pack(fill="x", padx=12, pady=(0, 8))

        # Sekmeler
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=16, pady=(4, 14))

        self._build_leaves_tab()
        self._build_employees_tab()
        self._build_teams_tab()

    def _make_kpi(self, parent, col, label, val, sub, danger=False):
        bg = "#fff5f5" if danger else "#ffffff"
        bd = "#fca5a5" if danger else "#cbd5e1"
        card = tk.Frame(parent, bg=bg, highlightbackground=bd, highlightthickness=1, padx=14, pady=10)
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0))
        tk.Label(card, text=label, bg=bg, fg="#64748b", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        v_lbl = tk.Label(card, text=val, bg=bg, fg="#b91c1c" if danger else "#0f172a", font=("Segoe UI", 20, "bold"))
        v_lbl.pack(anchor="w")
        s_lbl = tk.Label(card, text=sub, bg=bg, fg="#64748b", font=("Segoe UI", 9))
        s_lbl.pack(anchor="w")
        return (card, v_lbl, s_lbl)

    # --- SEKME 1: İZİNLER & TAKVİM ---
    def _build_leaves_tab(self):
        tab = tk.Frame(self.nb, bg="#ffffff")
        self.nb.add(tab, text="  İzinler & Takvim  ")

        bar = tk.Frame(tab, bg="#ffffff")
        bar.pack(fill="x", padx=12, pady=8)

        tk.Label(bar, text="Ekip:", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.cmb_lv_team = ttk.Combobox(bar, state="readonly", width=28)
        self.cmb_lv_team.pack(side="left", padx=(4, 12))
        self.cmb_lv_team.bind("<<ComboboxSelected>>", lambda e: self._load_leaves())

        tk.Label(bar, text="Durum:", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.cmb_lv_status = ttk.Combobox(
            bar, state="readonly", width=14, values=["Tümü", "Beklemede", "Onaylandı", "Reddedildi"]
        )
        self.cmb_lv_status.current(0)
        self.cmb_lv_status.pack(side="left", padx=(4, 12))
        self.cmb_lv_status.bind("<<ComboboxSelected>>", lambda e: self._load_leaves())

        nav = tk.Frame(bar, bg="#ffffff")
        nav.pack(side="right")
        ttk.Button(nav, text="◀ Önceki", command=lambda: self._shift_month(-1)).pack(side="left", padx=2)
        self.lbl_month = tk.Label(nav, text="", bg="#ffffff", font=("Segoe UI", 10, "bold"), width=15)
        self.lbl_month.pack(side="left", padx=6)
        ttk.Button(nav, text="Sonraki ▶", command=lambda: self._shift_month(1)).pack(side="left", padx=2)
        ttk.Button(nav, text="Bugün", command=self._go_today).pack(side="left", padx=(6, 0))

        paned = ttk.PanedWindow(tab, orient="vertical")
        paned.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        cal_wrap = tk.Frame(paned, bg="#ffffff")
        self.cal_widget = MonthlyCalendarFrame(cal_wrap)
        self.cal_widget.pack(fill="both", expand=True)
        paned.add(cal_wrap, weight=3)

        tbl_wrap = tk.Frame(paned, bg="#ffffff")
        act = tk.Frame(tbl_wrap, bg="#ffffff")
        act.pack(fill="x", pady=(6, 4))
        tk.Label(act, text="İzin Kayıtları", bg="#ffffff", font=("Segoe UI", 10, "bold")).pack(side="left")
        ttk.Button(act, text="Sil", command=self._delete_selected_leave).pack(side="right", padx=3)
        ttk.Button(act, text="Düzenle", command=self._edit_selected_leave).pack(side="right", padx=3)
        ttk.Button(act, text="Reddet", command=lambda: self._set_selected_leave_status("Reddedildi")).pack(
            side="right", padx=3
        )
        ttk.Button(act, text="Onayla", command=lambda: self._set_selected_leave_status("Onaylandı")).pack(
            side="right", padx=3
        )

        cols = ("id", "ekip", "personel", "tarih", "gun", "tur", "durum", "not")
        self.tree_leaves = ttk.Treeview(tbl_wrap, columns=cols, show="headings", height=7)
        for c, h, w in [
            ("id", "#", 45),
            ("ekip", "Ekip", 190),
            ("personel", "Personel", 180),
            ("tarih", "Tarih Aralığı", 170),
            ("gun", "Gün", 55),
            ("tur", "Tür", 110),
            ("durum", "Durum", 95),
            ("not", "Açıklama", 200),
        ]:
            self.tree_leaves.heading(c, text=h)
            self.tree_leaves.column(c, width=w)
        self.tree_leaves.tag_configure("conflict", background="#fee2e2")
        self.tree_leaves.pack(fill="both", expand=True)
        paned.add(tbl_wrap, weight=2)

    # --- SEKME 2: PERSONEL YÖNETİMİ ---
    def _build_employees_tab(self):
        tab = tk.Frame(self.nb, bg="#ffffff")
        self.nb.add(tab, text="  Personel Yönetimi  ")

        bar = tk.Frame(tab, bg="#ffffff")
        bar.pack(fill="x", padx=12, pady=10)

        tk.Label(bar, text="Ara:", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.var_emp_search = tk.StringVar()
        self.var_emp_search.trace_add("write", lambda *_: self._render_employees())
        ttk.Entry(bar, textvariable=self.var_emp_search, width=22).pack(side="left", padx=(4, 12))

        tk.Label(bar, text="Ekip:", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.cmb_emp_team = ttk.Combobox(bar, state="readonly", width=26)
        self.cmb_emp_team.pack(side="left", padx=(4, 12))
        self.cmb_emp_team.bind("<<ComboboxSelected>>", lambda e: self._render_employees())

        tk.Label(bar, text="Rol:", bg="#ffffff", font=("Segoe UI", 9, "bold")).pack(side="left")
        self.cmb_emp_role = ttk.Combobox(
            bar, state="readonly", width=18, values=["Tüm Roller", "Sadece Adminler", "Standart Personel"]
        )
        self.cmb_emp_role.current(0)
        self.cmb_emp_role.pack(side="left", padx=(4, 12))
        self.cmb_emp_role.bind("<<ComboboxSelected>>", lambda e: self._render_employees())

        ttk.Button(bar, text="Sil", command=self._delete_selected_employee).pack(side="right", padx=3)
        ttk.Button(bar, text="Düzenle", command=self._edit_selected_employee).pack(side="right", padx=3)
        tk.Button(
            bar,
            text="+ Yeni Personel Ekle",
            command=lambda: self._open_employee_dialog(None),
            bg="#2563eb",
            fg="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=4)

        cols = ("id", "ad", "unvan", "ekip", "rol")
        self.tree_emps = ttk.Treeview(tab, columns=cols, show="headings")
        for c, h, w in [
            ("id", "#", 50),
            ("ad", "Ad Soyad", 220),
            ("unvan", "Unvan", 240),
            ("ekip", "Ekip", 240),
            ("rol", "Rol / Yetki", 150),
        ]:
            self.tree_emps.heading(c, text=h)
            self.tree_emps.column(c, width=w)
        self.tree_emps.tag_configure("admin", background="#f5f3ff")
        self.tree_emps.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    # --- SEKME 3: EKİP YÖNETİMİ ---
    def _build_teams_tab(self):
        tab = tk.Frame(self.nb, bg="#ffffff")
        self.nb.add(tab, text="  Ekip Yönetimi  ")

        bar = tk.Frame(tab, bg="#ffffff")
        bar.pack(fill="x", padx=12, pady=10)
        tk.Label(
            bar,
            text="Her ekip için aynı gün maksimum izinli kişi limitini ayarlayabilirsiniz (varsayılan: 1).",
            bg="#ffffff",
            fg="#64748b",
        ).pack(side="left")

        ttk.Button(bar, text="Sil", command=self._delete_selected_team).pack(side="right", padx=3)
        ttk.Button(bar, text="Düzenle", command=self._edit_selected_team).pack(side="right", padx=3)
        tk.Button(
            bar,
            text="+ Yeni Ekip Ekle",
            command=lambda: self._open_team_dialog(None),
            bg="#2563eb",
            fg="#ffffff",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=4)

        cols = ("id", "ad", "personel", "admin", "limit", "aktif_izin")
        self.tree_teams = ttk.Treeview(tab, columns=cols, show="headings")
        for c, h, w in [
            ("id", "#", 50),
            ("ad", "Ekip Adı", 280),
            ("personel", "Personel Sayısı", 130),
            ("admin", "Admin Sayısı", 120),
            ("limit", "Günlük Max İzin Limiti", 170),
            ("aktif_izin", "Aktif İzin Kaydı", 130),
        ]:
            self.tree_teams.heading(c, text=h)
            self.tree_teams.column(c, width=w)
        self.tree_teams.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    # --- VERİ YÜKLEME ---
    def _reload_all(self):
        self.teams = self.db.get_teams()
        self.employees = self.db.get_employees()

        team_labels = ["Tüm Ekipler"] + [f"{t['name']} ({t['employee_count']})" for t in self.teams]
        cur_lv = self.cmb_lv_team.current()
        self.cmb_lv_team["values"] = team_labels
        self.cmb_lv_team.current(cur_lv if 0 <= cur_lv < len(team_labels) else 0)

        cur_emp = self.cmb_emp_team.current()
        self.cmb_emp_team["values"] = team_labels
        self.cmb_emp_team.current(cur_emp if 0 <= cur_emp < len(team_labels) else 0)

        self._render_employees()
        self._render_teams()
        self._load_leaves()

    def _selected_leave_team_id(self):
        idx = self.cmb_lv_team.current()
        if idx <= 0:
            return None
        return self.teams[idx - 1]["id"]

    def _load_leaves(self):
        self.lbl_month.config(text=format_month_tr(self.cal_year, self.cal_month))
        tid = self._selected_leave_team_id()
        st = self.cmb_lv_status.get()
        status_filter = None if st in ("", "Tümü") else st

        self.leaves = self.db.get_leaves(team_id=tid, year=self.cal_year, month=self.cal_month, status=status_filter)
        self.conflicts = self.db.compute_conflicts(team_id=tid, year=self.cal_year, month=self.cal_month)

        self._update_kpis()
        self._render_conflicts()
        self._render_leaves()

    def _update_kpis(self):
        self.kpi_teams[1].config(text=str(len(self.teams)))
        self.kpi_emps[1].config(text=str(len(self.employees)))
        admin_cnt = sum(1 for e in self.employees if e["is_admin"])
        self.kpi_emps[2].config(text=f"{admin_cnt} admin yetkili personel")

        pending_cnt = sum(1 for l in self.leaves if l["status"] == "Beklemede")
        self.kpi_pending[1].config(text=str(pending_cnt))
        self.kpi_pending[2].config(text=format_month_tr(self.cal_year, self.cal_month))

        c_cnt = len(self.conflicts)
        self.kpi_conflicts[1].config(text=str(c_cnt))
        self.kpi_conflicts[2].config(text="Müdahale gerekiyor!" if c_cnt > 0 else "Bu ay çakışma yok")

    def _render_conflicts(self):
        for i in self.tree_conflicts.get_children():
            self.tree_conflicts.delete(i)

        if not self.conflicts:
            self.conflict_frame.pack_forget()
            return

        self.lbl_conflict_title.config(
            text=f"ÇAKIŞMA UYARISI — {len(self.conflicts)} günde aynı ekip içinde birden fazla izin seçimi var!"
        )
        self.conflict_frame.pack(fill="x", padx=16, pady=(0, 8), before=self.nb)

        for c in self.conflicts:
            ozet = f"{c['count']} kişi izinli (Limit: {c['max_allowed']})"
            for en in c["entries"]:
                self.tree_conflicts.insert(
                    "",
                    "end",
                    values=(
                        en["leave_id"],
                        format_date_tr(c["date"]),
                        c["team_name"],
                        en["employee_name"],
                        f"{format_date_tr(en['start_date'])} - {format_date_tr(en['end_date'])}",
                        en["status"],
                        ozet,
                    ),
                )

    def _render_leaves(self):
        self.cal_widget.render(
            self.cal_year,
            self.cal_month,
            self.leaves,
            self.conflicts,
            show_team_prefix=(self._selected_leave_team_id() is None),
        )

        conflict_leave_ids = {en["leave_id"] for c in self.conflicts for en in c["entries"]}
        for i in self.tree_leaves.get_children():
            self.tree_leaves.delete(i)

        for l in self.leaves:
            has_c = l["id"] in conflict_leave_ids
            name = l["employee_name"] + (" [Admin]" if l["employee_is_admin"] else "") + (" [! ÇAKIŞMA]" if has_c else "")
            self.tree_leaves.insert(
                "",
                "end",
                values=(
                    l["id"],
                    l["team_name"],
                    name,
                    f"{format_date_tr(l['start_date'])} - {format_date_tr(l['end_date'])}",
                    f"{l['day_count']} gün",
                    l["leave_type"],
                    l["status"],
                    l["note"] or "—",
                ),
                tags=("conflict",) if has_c else (),
            )

    def _render_employees(self):
        for i in self.tree_emps.get_children():
            self.tree_emps.delete(i)

        q = self.var_emp_search.get().strip().lower()
        t_idx = self.cmb_emp_team.current()
        tid = self.teams[t_idx - 1]["id"] if t_idx > 0 else None
        role = self.cmb_emp_role.get()

        for e in self.employees:
            if tid is not None and e["team_id"] != tid:
                continue
            if role == "Sadece Adminler" and not e["is_admin"]:
                continue
            if role == "Standart Personel" and e["is_admin"]:
                continue
            if q and q not in f"{e['full_name']} {e['title']} {e['team_name']}".lower():
                continue
            self.tree_emps.insert(
                "",
                "end",
                values=(
                    e["id"],
                    e["full_name"],
                    e["title"] or "—",
                    e["team_name"],
                    "Admin / Yönetici" if e["is_admin"] else "Standart Personel",
                ),
                tags=("admin",) if e["is_admin"] else (),
            )

    def _render_teams(self):
        for i in self.tree_teams.get_children():
            self.tree_teams.delete(i)
        for t in self.teams:
            self.tree_teams.insert(
                "",
                "end",
                values=(
                    t["id"],
                    t["name"],
                    t["employee_count"],
                    t["admin_count"],
                    t["max_concurrent_leaves"],
                    t["active_leave_count"],
                ),
            )

    def _shift_month(self, delta: int):
        m = self.cal_month + delta
        y = self.cal_year
        if m < 1:
            m, y = 12, y - 1
        elif m > 12:
            m, y = 1, y + 1
        self.cal_year, self.cal_month = y, m
        self._load_leaves()

    def _go_today(self):
        t = dt.date.today()
        self.cal_year, self.cal_month = t.year, t.month
        self._load_leaves()

    # --- İZİN İŞLEMLERİ ---
    def _quick_conflict_status(self, new_status: str):
        sel = self.tree_conflicts.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Çakışma listesinden bir satır seçiniz.")
            return
        leave_id = int(self.tree_conflicts.item(sel[0], "values")[0])
        self.db.update_leave_status(leave_id, new_status)
        self._load_leaves()

    def _set_selected_leave_status(self, new_status: str):
        sel = self.tree_leaves.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Lütfen izin tablosundan bir kayıt seçiniz.")
            return
        leave_id = int(self.tree_leaves.item(sel[0], "values")[0])
        self.db.update_leave_status(leave_id, new_status)
        self._load_leaves()

    def _delete_selected_leave(self):
        sel = self.tree_leaves.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Silmek için bir izin kaydı seçiniz.")
            return
        leave_id = int(self.tree_leaves.item(sel[0], "values")[0])
        if not messagebox.askyesno("Onay", "Bu izin kaydını kalıcı olarak silmek istiyor musunuz?"):
            return
        self.db.delete_leave(leave_id)
        self._load_leaves()

    def _edit_selected_leave(self):
        sel = self.tree_leaves.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Düzenlemek için bir izin kaydı seçiniz.")
            return
        leave_id = int(self.tree_leaves.item(sel[0], "values")[0])
        lv = next((x for x in self.leaves if x["id"] == leave_id), None)
        if not lv:
            return

        dlg = tk.Toplevel(self)
        dlg.title("İzin Kaydını Düzenle")
        dlg.geometry("380x330")
        dlg.transient(self)
        dlg.grab_set()

        frm = tk.Frame(dlg, padx=16, pady=14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text=f"{lv['employee_name']} — {lv['team_name']}", font=("Segoe UI", 10, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        tk.Label(frm, text="Başlangıç (YYYY-AA-GG):").pack(anchor="w")
        v_start = tk.StringVar(value=lv["start_date"])
        ttk.Entry(frm, textvariable=v_start).pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Bitiş (YYYY-AA-GG):").pack(anchor="w")
        v_end = tk.StringVar(value=lv["end_date"])
        ttk.Entry(frm, textvariable=v_end).pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="İzin Türü:").pack(anchor="w")
        cmb_t = ttk.Combobox(
            frm, state="readonly", values=["Yıllık İzin", "Mazeret İzni", "Hastalık İzni", "Ücretsiz İzin"]
        )
        cmb_t.set(lv["leave_type"])
        cmb_t.pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Durum:").pack(anchor="w")
        cmb_s = ttk.Combobox(frm, state="readonly", values=["Beklemede", "Onaylandı", "Reddedildi"])
        cmb_s.set(lv["status"])
        cmb_s.pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Açıklama:").pack(anchor="w")
        v_note = tk.StringVar(value=lv["note"])
        ttk.Entry(frm, textvariable=v_note).pack(fill="x", pady=(2, 12))

        def save():
            try:
                self.db.update_leave(leave_id, v_start.get().strip(), v_end.get().strip(), cmb_t.get(), v_note.get(), cmb_s.get())
                dlg.destroy()
                self._load_leaves()
            except Exception as ex:
                messagebox.showerror("Hata", str(ex), parent=dlg)

        ttk.Button(frm, text="Güncelle", command=save).pack(side="right")

    # --- PERSONEL İŞLEMLERİ ---
    def _edit_selected_employee(self):
        sel = self.tree_emps.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Düzenlemek için bir personel seçiniz.")
            return
        emp_id = int(self.tree_emps.item(sel[0], "values")[0])
        emp = next((e for e in self.employees if e["id"] == emp_id), None)
        if emp:
            self._open_employee_dialog(emp)

    def _delete_selected_employee(self):
        sel = self.tree_emps.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Silmek için bir personel seçiniz.")
            return
        vals = self.tree_emps.item(sel[0], "values")
        emp_id, emp_name = int(vals[0]), vals[1]
        if not messagebox.askyesno("Onay", f"'{emp_name}' adlı personeli ve tüm izinlerini silmek istiyor musunuz?"):
            return
        self.db.delete_employee(emp_id)
        self._reload_all()

    def _open_employee_dialog(self, emp):
        dlg = tk.Toplevel(self)
        dlg.title("Personel Düzenle" if emp else "Yeni Personel Ekle")
        dlg.geometry("380x290")
        dlg.transient(self)
        dlg.grab_set()

        frm = tk.Frame(dlg, padx=16, pady=14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Ad Soyad:").pack(anchor="w")
        v_name = tk.StringVar(value=emp["full_name"] if emp else "")
        ttk.Entry(frm, textvariable=v_name).pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Unvan (Opsiyonel):").pack(anchor="w")
        v_title = tk.StringVar(value=emp["title"] if emp else "")
        ttk.Entry(frm, textvariable=v_title).pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Ekip Seçimi:").pack(anchor="w")
        cmb_t = ttk.Combobox(frm, state="readonly", values=[t["name"] for t in self.teams])
        if emp:
            idx = next((i for i, t in enumerate(self.teams) if t["id"] == emp["team_id"]), 0)
            cmb_t.current(idx)
        elif self.teams:
            cmb_t.current(0)
        cmb_t.pack(fill="x", pady=(2, 10))

        v_admin = tk.BooleanVar(value=bool(emp["is_admin"]) if emp else False)
        ttk.Checkbutton(frm, text="Admin / Yönetici Yetkisi Ver", variable=v_admin).pack(anchor="w", pady=(0, 14))

        def save():
            t_idx = cmb_t.current()
            if t_idx < 0:
                messagebox.showerror("Hata", "Lütfen bir ekip seçiniz.", parent=dlg)
                return
            tid = self.teams[t_idx]["id"]
            try:
                if emp:
                    self.db.update_employee(emp["id"], v_name.get(), v_title.get(), tid, v_admin.get())
                else:
                    self.db.create_employee(v_name.get(), v_title.get(), tid, v_admin.get())
                dlg.destroy()
                self._reload_all()
            except Exception as ex:
                messagebox.showerror("Hata", str(ex), parent=dlg)

        ttk.Button(frm, text="Kaydet", command=save).pack(side="right")

    # --- EKİP İŞLEMLERİ ---
    def _edit_selected_team(self):
        sel = self.tree_teams.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Düzenlemek için bir ekip seçiniz.")
            return
        tid = int(self.tree_teams.item(sel[0], "values")[0])
        team = next((t for t in self.teams if t["id"] == tid), None)
        if team:
            self._open_team_dialog(team)

    def _delete_selected_team(self):
        sel = self.tree_teams.selection()
        if not sel:
            messagebox.showinfo("Bilgi", "Silmek için bir ekip seçiniz.")
            return
        vals = self.tree_teams.item(sel[0], "values")
        tid, tname = int(vals[0]), vals[1]
        if not messagebox.askyesno("Onay", f"'{tname}' ekibini silmek istiyor musunuz?"):
            return
        try:
            self.db.delete_team(tid)
            self._reload_all()
        except Exception as ex:
            messagebox.showerror("Silinemedi", str(ex))

    def _open_team_dialog(self, team):
        dlg = tk.Toplevel(self)
        dlg.title("Ekip Düzenle" if team else "Yeni Ekip Ekle")
        dlg.geometry("360x240")
        dlg.transient(self)
        dlg.grab_set()

        frm = tk.Frame(dlg, padx=16, pady=14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text="Ekip Adı:").pack(anchor="w")
        v_name = tk.StringVar(value=team["name"] if team else "")
        ttk.Entry(frm, textvariable=v_name).pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Aynı Gün Maksimum İzinli Kişi Limiti:").pack(anchor="w")
        v_max = tk.StringVar(value=str(team["max_concurrent_leaves"]) if team else "1")
        ttk.Entry(frm, textvariable=v_max).pack(fill="x", pady=(2, 8))

        tk.Label(frm, text="Ekip Rengi (Hex, örn. #2563eb):").pack(anchor="w")
        v_color = tk.StringVar(value=team["color"] if team else "#2563eb")
        ttk.Entry(frm, textvariable=v_color).pack(fill="x", pady=(2, 12))

        def save():
            try:
                max_c = int(v_max.get())
                if team:
                    self.db.update_team(team["id"], v_name.get(), v_color.get(), max_c)
                else:
                    self.db.create_team(v_name.get(), v_color.get(), max_c)
                dlg.destroy()
                self._reload_all()
            except Exception as ex:
                messagebox.showerror("Hata", str(ex), parent=dlg)

        ttk.Button(frm, text="Kaydet", command=save).pack(side="right")

    def _export_csv(self):
        default_name = f"personel-izinleri-{self.cal_year}-{self.cal_month:02d}.csv"
        path = filedialog.asksaveasfilename(
            title="Excel (CSV) Olarak Kaydet",
            initialfile=default_name,
            defaultextension=".csv",
            filetypes=[("CSV Dosyası", "*.csv")],
        )
        if not path:
            return
        try:
            cnt = self.db.export_leaves_csv(
                path, team_id=self._selected_leave_team_id(), year=self.cal_year, month=self.cal_month
            )
            messagebox.showinfo("Dışa Aktarıldı", f"{cnt} izin kaydı CSV dosyasına kaydedildi:\n{path}")
        except Exception as ex:
            messagebox.showerror("Hata", str(ex))


def main():
    parser = argparse.ArgumentParser(description="Personel İzin Takip — Admin Paneli")
    parser.add_argument("--data-dir", default=None, help="Ortak veri klasörü yolu")
    args = parser.parse_args()
    app = AdminApp(data_dir=args.data_dir)
    app.mainloop()


if __name__ == "__main__":
    main()
