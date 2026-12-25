import csv
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def get_app_dir() -> Path:
    """PyInstaller (.exe) veya normal .py çalıştırma dizinini döndürür."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def load_config(custom_data_dir: Optional[str] = None) -> dict:
    app_dir = get_app_dir()
    cfg_path = app_dir / "config.json"
    cfg = {
        "shared_data_dir": "./ortak_veri",
        "db_filename": "izin_takip.db",
        "auto_backup_enabled": True,
        "max_backups": 30,
    }
    if cfg_path.exists():
        with cfg_path.open("r", encoding="utf-8") as f:
            user_cfg = json.load(f)
            cfg.update(user_cfg)

    if custom_data_dir:
        cfg["shared_data_dir"] = custom_data_dir

    raw_dir = cfg["shared_data_dir"]
    data_dir = Path(raw_dir)
    if not data_dir.is_absolute():
        data_dir = (app_dir / data_dir).resolve()

    data_dir.mkdir(parents=True, exist_ok=True)
    cfg["resolved_data_dir"] = str(data_dir)
    cfg["db_path"] = str(data_dir / cfg["db_filename"])
    return cfg


class LeaveDatabase:
    """
    Ortak ağ paylaşımı (SMB/UNC) uyumlu, kısa bağlantılı SQLite veri katmanı.
    Her işlemde bağlantı açılır, DELETE journal modu + 15sn busy_timeout ile
    güvenli biçimde işlenir ve kapatılır.
    """

    def __init__(self, custom_data_dir: Optional[str] = None):
        self.config = load_config(custom_data_dir)
        self.data_dir = Path(self.config["resolved_data_dir"])
        self.db_path = Path(self.config["db_path"])
        self.init_db()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=DELETE;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute("PRAGMA busy_timeout=15000;")
            conn.execute("PRAGMA foreign_keys=ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _maybe_daily_backup(self):
        if not self.config.get("auto_backup_enabled", True):
            return
        if not self.db_path.exists():
            return
        backup_dir = self.data_dir / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        today_str = dt.date.today().isoformat()
        target = backup_dir / f"izin_takip_{today_str}.db"
        if not target.exists():
            try:
                shutil.copy2(self.db_path, target)
                # Eski yedekleri temizle
                max_b = int(self.config.get("max_backups", 30))
                backups = sorted(backup_dir.glob("izin_takip_*.db"))
                for old in backups[:-max_b] if len(backups) > max_b else []:
                    old.unlink(missing_ok=True)
            except OSError:
                pass

    def init_db(self):
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS teams (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    color TEXT NOT NULL DEFAULT '#2563eb',
                    max_concurrent_leaves INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    team_id INTEGER NOT NULL,
                    is_admin INTEGER NOT NULL DEFAULT 0,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (team_id) REFERENCES teams(id) ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS leave_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_id INTEGER NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    leave_type TEXT NOT NULL DEFAULT 'Yıllık İzin',
                    note TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'Beklemede',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_emp_team ON employees(team_id, full_name);
                CREATE INDEX IF NOT EXISTS idx_leave_dates ON leave_requests(start_date, end_date);
                CREATE INDEX IF NOT EXISTS idx_leave_status ON leave_requests(status);
                """
            )

            count = conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0]
            if count == 0:
                self._seed_initial_data(conn)

        self._maybe_daily_backup()

    def _seed_initial_data(self, conn: sqlite3.Connection):
        teams_seed = [
            ("Yazılım Geliştirme Ekibi", "#2563eb", 1),
            ("Operasyon ve Destek Ekibi", "#059669", 1),
            ("Satış ve Pazarlama Ekibi", "#d97706", 1),
        ]
        team_ids: Dict[str, int] = {}
        for name, color, max_c in teams_seed:
            cur = conn.execute(
                "INSERT INTO teams (name, color, max_concurrent_leaves) VALUES (?, ?, ?)",
                (name, color, max_c),
            )
            team_ids[name] = cur.lastrowid

        yazilim = [
            ("Ahmet Yılmaz", "Yazılım Ekip Lideri", 1),
            ("Zeynep Kaya", "Kıdemli Mimari Lider", 1),
            ("Mehmet Demir", "Kıdemli Backend Geliştirici", 0),
            ("Elif Çelik", "Frontend Geliştirici", 0),
            ("Burak Şahin", "Full-Stack Geliştirici", 0),
            ("Ayşe Yıldız", "QA Test Mühendisi", 0),
            ("Emre Arslan", "DevOps Mühendisi", 0),
            ("Selin Aydın", "UI/UX Tasarımcısı", 0),
            ("Can Öztürk", "Backend Geliştirici", 0),
            ("Merve Doğan", "Mobil Uygulama Geliştirici", 0),
            ("Kerem Kılıç", "Veri Mühendisi", 0),
            ("Büşra Koç", "Frontend Geliştirici", 0),
            ("Oğuzhan Kurt", "Backend Geliştirici", 0),
            ("İrem Özkan", "QA Otomasyon Uzmanı", 0),
            ("Tolga Şimşek", "Sistem Analisti", 0),
            ("Deniz Çetin", "Full-Stack Geliştirici", 0),
            ("Hakan Polat", "Güvenlik Mühendisi", 0),
            ("Ece Korkmaz", "Ürün Uzmanı", 0),
            ("Yusuf Aksoy", "Backend Geliştirici", 0),
            ("Ceren Erdoğan", "Frontend Geliştirici", 0),
        ]

        operasyon = [
            ("Mustafa Karaca", "Operasyon Yöneticisi", 1),
            ("Fatma Yalçın", "Destek Ekip Lideri", 1),
            ("Ali Özdemir", "Sistem Destek Uzmanı", 0),
            ("Hatice Güneş", "Müşteri Destek Uzmanı", 0),
            ("Serkan Yüksel", "Ağ ve Altyapı Uzmanı", 0),
            ("Gamze Bulut", "Operasyon Uzmanı", 0),
            ("Murat Tekin", "Teknik Destek Uzmanı", 0),
            ("Esra Kaplan", "Süreç Analisti", 0),
            ("Onur Taş", "Saha Destek Uzmanı", 0),
            ("Derya Acar", "Müşteri İlişkileri Uzmanı", 0),
            ("Volkan Bilgin", "Veri Merkezi Uzmanı", 0),
            ("Tuğba Güler", "Kalite ve Süreç Uzmanı", 0),
            ("Gökhan Erdem", "Sistem Destek Uzmanı", 0),
            ("Sibel Uçar", "Operasyon Uzmanı", 0),
            ("Uğur Çakır", "Teknik Destek Uzmanı", 0),
            ("Pınar Keskin", "Destek Koordinatörü", 0),
            ("Erkan Ünal", "Altyapı Uzmanı", 0),
            ("Aslıhan Bozkurt", "Müşteri Destek Uzmanı", 0),
            ("Cemil Coşkun", "Vardiya Sorumlusu", 0),
            ("Nihan Soylu", "Operasyon Uzmanı", 0),
        ]

        satis = [
            ("Kemal Turan", "Satış Direktörü", 1),
            ("Melis Sönmez", "Pazarlama Ekip Lideri", 1),
            ("Sinan Işık", "Kurumsal Satış Uzmanı", 0),
            ("Dilan Avcı", "Dijital Pazarlama Uzmanı", 0),
            ("Barış Öz", "Bölge Satış Temsilcisi", 0),
            ("Gizem Yavuz", "Marka İletişim Uzmanı", 0),
            ("Kaan Mutlu", "İş Geliştirme Uzmanı", 0),
            ("Seda Başaran", "İçerik ve Sosyal Medya Uzmanı", 0),
            ("Ömer Faruk Akın", "Kurumsal Satış Uzmanı", 0),
            ("Başak Tunç", "Pazarlama Analisti", 0),
            ("Tarık Balcı", "Müşteri Hesap Yöneticisi", 0),
            ("Leyla Dinç", "Etkinlik ve PR Uzmanı", 0),
            ("Furkan Alkan", "Satış Destek Uzmanı", 0),
            ("Nazlı Sezer", "Performans Pazarlama Uzmanı", 0),
            ("Berke Şen", "İş Geliştirme Uzmanı", 0),
            ("Yaren Aktaş", "CRM Uzmanı", 0),
            ("İsmail Ekinci", "Kurumsal Satış Temsilcisi", 0),
            ("Şeyma Özer", "Grafik ve Kampanya Uzmanı", 0),
            ("Arda Gürbüz", "Satış Uzmanı", 0),
            ("Eylül Karahan", "Pazarlama Uzmanı", 0),
        ]

        emp_ids: Dict[str, int] = {}
        for team_name, staff in [
            ("Yazılım Geliştirme Ekibi", yazilim),
            ("Operasyon ve Destek Ekibi", operasyon),
            ("Satış ve Pazarlama Ekibi", satis),
        ]:
            tid = team_ids[team_name]
            for full_name, title, is_admin in staff:
                cur = conn.execute(
                    "INSERT INTO employees (full_name, title, team_id, is_admin) VALUES (?, ?, ?, ?)",
                    (full_name, title, tid, is_admin),
                )
                emp_ids[full_name] = cur.lastrowid

        today = dt.date.today()
        m1 = dt.date(today.year, today.month, 1)

        sample_leaves = [
            # Yazılım çakışma (3 kişi)
            ("Mehmet Demir", m1 + dt.timedelta(days=4), m1 + dt.timedelta(days=7), "Yıllık İzin", "Aile ziyareti", "Onaylandı"),
            ("Elif Çelik", m1 + dt.timedelta(days=5), m1 + dt.timedelta(days=8), "Yıllık İzin", "Kısa tatil planı", "Beklemede"),
            ("Burak Şahin", m1 + dt.timedelta(days=6), m1 + dt.timedelta(days=6), "Mazeret İzni", "Resmi işlem", "Beklemede"),
            ("Selin Aydın", m1 + dt.timedelta(days=14), m1 + dt.timedelta(days=16), "Yıllık İzin", "Yıllık izin kullanımı", "Onaylandı"),
            # Operasyon çakışma (2 kişi)
            ("Ali Özdemir", m1 + dt.timedelta(days=10), m1 + dt.timedelta(days=13), "Yıllık İzin", "Şehir dışı seyahat", "Onaylandı"),
            ("Hatice Güneş", m1 + dt.timedelta(days=11), m1 + dt.timedelta(days=12), "Yıllık İzin", "Kişisel plan", "Beklemede"),
            ("Serkan Yüksel", m1 + dt.timedelta(days=19), m1 + dt.timedelta(days=21), "Yıllık İzin", "Dinlenme", "Onaylandı"),
            # Satış çakışma (2 kişi)
            ("Sinan Işık", m1 + dt.timedelta(days=17), m1 + dt.timedelta(days=20), "Yıllık İzin", "Yıllık izin", "Beklemede"),
            ("Dilan Avcı", m1 + dt.timedelta(days=18), m1 + dt.timedelta(days=19), "Mazeret İzni", "Taşınma işlemleri", "Beklemede"),
            ("Barış Öz", m1 + dt.timedelta(days=24), m1 + dt.timedelta(days=25), "Yıllık İzin", "Hafta sonu birleştirme", "Onaylandı"),
        ]

        for emp_name, s_dt, e_dt, ltype, note, status in sample_leaves:
            conn.execute(
                """
                INSERT INTO leave_requests (employee_id, start_date, end_date, leave_type, note, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (emp_ids[emp_name], s_dt.isoformat(), e_dt.isoformat(), ltype, note, status),
            )

    # --- TEAMS ---
    def get_teams(self) -> List[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    t.id, t.name, t.color, t.max_concurrent_leaves,
                    (SELECT COUNT(*) FROM employees e WHERE e.team_id = t.id AND e.is_active = 1) AS employee_count,
                    (SELECT COUNT(*) FROM employees e WHERE e.team_id = t.id AND e.is_active = 1 AND e.is_admin = 1) AS admin_count,
                    (SELECT COUNT(*) FROM leave_requests l
                     JOIN employees e ON e.id = l.employee_id
                     WHERE e.team_id = t.id AND l.status != 'Reddedildi') AS active_leave_count
                FROM teams t
                ORDER BY t.name
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def create_team(self, name: str, color: str = "#2563eb", max_concurrent: int = 1) -> int:
        name = name.strip()
        if not name:
            raise ValueError("Ekip adı boş olamaz.")
        max_concurrent = max(1, min(50, int(max_concurrent)))
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO teams (name, color, max_concurrent_leaves) VALUES (?, ?, ?)",
                (name, color.strip() or "#2563eb", max_concurrent),
            )
            return cur.lastrowid

    def update_team(self, team_id: int, name: str, color: str, max_concurrent: int):
        name = name.strip()
        if not name:
            raise ValueError("Ekip adı boş olamaz.")
        max_concurrent = max(1, min(50, int(max_concurrent)))
        with self.connect() as conn:
            conn.execute(
                "UPDATE teams SET name = ?, color = ?, max_concurrent_leaves = ? WHERE id = ?",
                (name, color.strip() or "#2563eb", max_concurrent, team_id),
            )

    def delete_team(self, team_id: int):
        with self.connect() as conn:
            cnt = conn.execute("SELECT COUNT(*) FROM employees WHERE team_id = ?", (team_id,)).fetchone()[0]
            if cnt > 0:
                raise ValueError(f"Bu ekipte {cnt} personel kayıtlı. Önce personelleri başka ekibe taşıyın veya silin.")
            conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))

    # --- EMPLOYEES ---
    def get_employees(self, team_id: Optional[int] = None) -> List[dict]:
        sql = """
            SELECT
                e.id, e.full_name, e.title, e.team_id, e.is_admin, e.is_active,
                t.name AS team_name, t.color AS team_color
            FROM employees e
            JOIN teams t ON t.id = e.team_id
            WHERE e.is_active = 1
        """
        params: list = []
        if team_id is not None:
            sql += " AND e.team_id = ?"
            params.append(team_id)
        sql += " ORDER BY t.name, e.is_admin DESC, e.full_name"
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def create_employee(self, full_name: str, title: str, team_id: int, is_admin: bool) -> int:
        full_name = full_name.strip()
        if not full_name:
            raise ValueError("Personel adı soyadı boş olamaz.")
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO employees (full_name, title, team_id, is_admin) VALUES (?, ?, ?, ?)",
                (full_name, title.strip(), int(team_id), 1 if is_admin else 0),
            )
            return cur.lastrowid

    def update_employee(self, emp_id: int, full_name: str, title: str, team_id: int, is_admin: bool):
        full_name = full_name.strip()
        if not full_name:
            raise ValueError("Personel adı soyadı boş olamaz.")
        with self.connect() as conn:
            conn.execute(
                "UPDATE employees SET full_name = ?, title = ?, team_id = ?, is_admin = ? WHERE id = ?",
                (full_name, title.strip(), int(team_id), 1 if is_admin else 0, int(emp_id)),
            )

    def delete_employee(self, emp_id: int):
        with self.connect() as conn:
            conn.execute("DELETE FROM employees WHERE id = ?", (int(emp_id),))

    # --- LEAVES & CONFLICTS ---
    @staticmethod
    def month_bounds(year: int, month: int) -> Tuple[dt.date, dt.date]:
        start = dt.date(year, month, 1)
        if month == 12:
            end = dt.date(year + 1, 1, 1) - dt.timedelta(days=1)
        else:
            end = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
        return start, end

    def get_leaves(
        self,
        team_id: Optional[int] = None,
        year: Optional[int] = None,
        month: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[dict]:
        sql = """
            SELECT
                l.id, l.employee_id, l.start_date, l.end_date, l.leave_type, l.note, l.status, l.created_at,
                e.full_name AS employee_name, e.title AS employee_title, e.is_admin AS employee_is_admin,
                t.id AS team_id, t.name AS team_name, t.color AS team_color, t.max_concurrent_leaves
            FROM leave_requests l
            JOIN employees e ON e.id = l.employee_id
            JOIN teams t ON t.id = e.team_id
            WHERE 1=1
        """
        params: list = []
        if team_id is not None:
            sql += " AND t.id = ?"
            params.append(int(team_id))
        if year is not None and month is not None:
            r_start, r_end = self.month_bounds(year, month)
            sql += " AND l.start_date <= ? AND l.end_date >= ?"
            params.extend([r_end.isoformat(), r_start.isoformat()])
        if status:
            sql += " AND l.status = ?"
            params.append(status)

        sql += " ORDER BY l.start_date, e.full_name"
        with self.connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
            for r in rows:
                s = dt.date.fromisoformat(r["start_date"])
                e = dt.date.fromisoformat(r["end_date"])
                r["day_count"] = (e - s).days + 1
            return rows

    def compute_conflicts(
        self,
        team_id: Optional[int] = None,
        year: Optional[int] = None,
        month: Optional[int] = None,
    ) -> List[dict]:
        leaves = self.get_leaves(team_id=team_id, year=year, month=month)
        range_start, range_end = (
            self.month_bounds(year, month) if (year is not None and month is not None) else (None, None)
        )

        buckets: Dict[Tuple[int, str], dict] = {}
        for lv in leaves:
            if lv["status"] == "Reddedildi":
                continue
            s = dt.date.fromisoformat(lv["start_date"])
            e = dt.date.fromisoformat(lv["end_date"])
            if range_start and s < range_start:
                s = range_start
            if range_end and e > range_end:
                e = range_end

            cur = s
            while cur <= e:
                iso = cur.isoformat()
                key = (lv["team_id"], iso)
                if key not in buckets:
                    buckets[key] = {
                        "date": iso,
                        "team_id": lv["team_id"],
                        "team_name": lv["team_name"],
                        "team_color": lv["team_color"],
                        "max_allowed": lv["max_concurrent_leaves"],
                        "entries": [],
                    }
                buckets[key]["entries"].append(
                    {
                        "leave_id": lv["id"],
                        "employee_id": lv["employee_id"],
                        "employee_name": lv["employee_name"],
                        "leave_type": lv["leave_type"],
                        "status": lv["status"],
                        "start_date": lv["start_date"],
                        "end_date": lv["end_date"],
                    }
                )
                cur += dt.timedelta(days=1)

        conflicts = []
        for item in buckets.values():
            if len(item["entries"]) > item["max_allowed"]:
                item["count"] = len(item["entries"])
                item["entries"].sort(key=lambda x: x["employee_name"])
                conflicts.append(item)

        conflicts.sort(key=lambda x: (x["date"], x["team_name"]))
        return conflicts

    def create_leave(
        self,
        employee_id: int,
        start_date: str,
        end_date: str,
        leave_type: str = "Yıllık İzin",
        note: str = "",
    ) -> Tuple[int, List[dict]]:
        s = dt.date.fromisoformat(start_date)
        e = dt.date.fromisoformat(end_date)
        if e < s:
            raise ValueError("Bitiş tarihi, başlangıç tarihinden önce olamaz.")
        if (e - s).days + 1 > 60:
            raise ValueError("Tek seferde en fazla 60 günlük izin talebi oluşturulabilir.")

        with self.connect() as conn:
            emp = conn.execute(
                "SELECT id, team_id FROM employees WHERE id = ? AND is_active = 1",
                (int(employee_id),),
            ).fetchone()
            if not emp:
                raise ValueError("Geçerli bir personel seçilmelidir.")

            overlap = conn.execute(
                """
                SELECT COUNT(*) FROM leave_requests
                WHERE employee_id = ? AND status != 'Reddedildi'
                  AND start_date <= ? AND end_date >= ?
                """,
                (int(employee_id), end_date, start_date),
            ).fetchone()[0]
            if overlap > 0:
                raise ValueError("Seçilen tarih aralığında bu personelin zaten aktif bir izin kaydı var.")

            cur = conn.execute(
                """
                INSERT INTO leave_requests (employee_id, start_date, end_date, leave_type, note, status)
                VALUES (?, ?, ?, ?, ?, 'Beklemede')
                """,
                (int(employee_id), start_date, end_date, leave_type.strip() or "Yıllık İzin", note.strip()),
            )
            leave_id = cur.lastrowid
            team_id = emp["team_id"]

        self._maybe_daily_backup()
        all_conflicts = self.compute_conflicts(team_id=team_id)
        relevant = [c for c in all_conflicts if start_date <= c["date"] <= end_date]
        return leave_id, relevant

    def update_leave(
        self,
        leave_id: int,
        start_date: str,
        end_date: str,
        leave_type: str,
        note: str,
        status: str,
    ):
        s = dt.date.fromisoformat(start_date)
        e = dt.date.fromisoformat(end_date)
        if e < s:
            raise ValueError("Bitiş tarihi, başlangıç tarihinden önce olamaz.")
        if status not in ("Beklemede", "Onaylandı", "Reddedildi"):
            raise ValueError("Geçersiz izin durumu.")
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE leave_requests
                SET start_date = ?, end_date = ?, leave_type = ?, note = ?, status = ?
                WHERE id = ?
                """,
                (start_date, end_date, leave_type.strip(), note.strip(), status, int(leave_id)),
            )

    def update_leave_status(self, leave_id: int, status: str):
        if status not in ("Beklemede", "Onaylandı", "Reddedildi"):
            raise ValueError("Geçersiz izin durumu.")
        with self.connect() as conn:
            conn.execute("UPDATE leave_requests SET status = ? WHERE id = ?", (status, int(leave_id)))

    def delete_leave(self, leave_id: int):
        with self.connect() as conn:
            conn.execute("DELETE FROM leave_requests WHERE id = ?", (int(leave_id),))

    def export_leaves_csv(
        self,
        filepath: str,
        team_id: Optional[int] = None,
        year: Optional[int] = None,
        month: Optional[int] = None,
    ) -> int:
        leaves = self.get_leaves(team_id=team_id, year=year, month=month)
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(
                ["Ekip", "Personel", "Unvan", "Admin", "Baslangic", "Bitis", "Gun", "IzinTuru", "Durum", "Aciklama"]
            )
            for l in leaves:
                writer.writerow(
                    [
                        l["team_name"],
                        l["employee_name"],
                        l["employee_title"],
                        "Evet" if l["employee_is_admin"] else "Hayır",
                        l["start_date"],
                        l["end_date"],
                        l["day_count"],
                        l["leave_type"],
                        l["status"],
                        l["note"],
                    ]
                )
        return len(leaves)


TR_MONTHS = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]
TR_DAYS = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def format_date_tr(iso_str: str) -> str:
    try:
        y, m, d = iso_str.split("-")
        return f"{d}.{m}.{y}"
    except Exception:
        return iso_str
