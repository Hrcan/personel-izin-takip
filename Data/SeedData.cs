using PersonelIzinTakip.Models;

namespace PersonelIzinTakip.Data;

public static class SeedData
{
    public static void Initialize(AppDbContext db)
    {
        db.Database.EnsureCreated();

        if (db.Teams.Any())
        {
            return;
        }

        var teamYazilim = new Team
        {
            Name = "Yazılım Geliştirme Ekibi",
            Color = "#2563eb",
            MaxConcurrentLeaves = 1
        };

        var teamOperasyon = new Team
        {
            Name = "Operasyon ve Destek Ekibi",
            Color = "#059669",
            MaxConcurrentLeaves = 1
        };

        var teamSatis = new Team
        {
            Name = "Satış ve Pazarlama Ekibi",
            Color = "#d97706",
            MaxConcurrentLeaves = 1
        };

        db.Teams.AddRange(teamYazilim, teamOperasyon, teamSatis);
        db.SaveChanges();

        var employees = new List<Employee>();

        // 1. Yazılım Geliştirme Ekibi (20 kişi — 2 Admin)
        var yazilimStaff = new (string Name, string Title, bool IsAdmin)[]
        {
            ("Ahmet Yılmaz", "Yazılım Ekip Lideri", true),
            ("Zeynep Kaya", "Kıdemli Mimari Lider", true),
            ("Mehmet Demir", "Kıdemli Backend Geliştirici", false),
            ("Elif Çelik", "Frontend Geliştirici", false),
            ("Burak Şahin", "Full-Stack Geliştirici", false),
            ("Ayşe Yıldız", "QA Test Mühendisi", false),
            ("Emre Arslan", "DevOps Mühendisi", false),
            ("Selin Aydın", "UI/UX Tasarımcısı", false),
            ("Can Öztürk", "Backend Geliştirici", false),
            ("Merve Doğan", "Mobil Uygulama Geliştirici", false),
            ("Kerem Kılıç", "Veri Mühendisi", false),
            ("Büşra Koç", "Frontend Geliştirici", false),
            ("Oğuzhan Kurt", "Backend Geliştirici", false),
            ("İrem Özkan", "QA Otomasyon Uzmanı", false),
            ("Tolga Şimşek", "Sistem Analisti", false),
            ("Deniz Çetin", "Full-Stack Geliştirici", false),
            ("Hakan Polat", "Güvenlik Mühendisi", false),
            ("Ece Korkmaz", "Ürün Uzmanı", false),
            ("Yusuf Aksoy", "Backend Geliştirici", false),
            ("Ceren Erdoğan", "Frontend Geliştirici", false),
        };

        foreach (var s in yazilimStaff)
        {
            employees.Add(new Employee
            {
                FullName = s.Name,
                Title = s.Title,
                TeamId = teamYazilim.Id,
                IsAdmin = s.IsAdmin,
                IsActive = true
            });
        }

        // 2. Operasyon ve Destek Ekibi (20 kişi — 2 Admin)
        var operasyonStaff = new (string Name, string Title, bool IsAdmin)[]
        {
            ("Mustafa Karaca", "Operasyon Yöneticisi", true),
            ("Fatma Yalçın", "Destek Ekip Lideri", true),
            ("Ali Özdemir", "Sistem Destek Uzmanı", false),
            ("Hatice Güneş", "Müşteri Destek Uzmanı", false),
            ("Serkan Yüksel", "Ağ ve Altyapı Uzmanı", false),
            ("Gamze Bulut", "Operasyon Uzmanı", false),
            ("Murat Tekin", "Teknik Destek Uzmanı", false),
            ("Esra Kaplan", "Süreç Analisti", false),
            ("Onur Taş", "Saha Destek Uzmanı", false),
            ("Derya Acar", "Müşteri İlişkileri Uzmanı", false),
            ("Volkan Bilgin", "Veri Merkezi Uzmanı", false),
            ("Tuğba Güler", "Kalite ve Süreç Uzmanı", false),
            ("Gökhan Erdem", "Sistem Destek Uzmanı", false),
            ("Sibel Uçar", "Operasyon Uzmanı", false),
            ("Uğur Çakır", "Teknik Destek Uzmanı", false),
            ("Pınar Keskin", "Destek Koordinatörü", false),
            ("Erkan Ünal", "Altyapı Uzmanı", false),
            ("Aslıhan Bozkurt", "Müşteri Destek Uzmanı", false),
            ("Cemil Coşkun", "Vardiya Sorumlusu", false),
            ("Nihan Soylu", "Operasyon Uzmanı", false),
        };

        foreach (var s in operasyonStaff)
        {
            employees.Add(new Employee
            {
                FullName = s.Name,
                Title = s.Title,
                TeamId = teamOperasyon.Id,
                IsAdmin = s.IsAdmin,
                IsActive = true
            });
        }

        // 3. Satış ve Pazarlama Ekibi (20 kişi — 2 Admin)
        var satisStaff = new (string Name, string Title, bool IsAdmin)[]
        {
            ("Kemal Turan", "Satış Direktörü", true),
            ("Melis Sönmez", "Pazarlama Ekip Lideri", true),
            ("Sinan Işık", "Kurumsal Satış Uzmanı", false),
            ("Dilan Avcı", "Dijital Pazarlama Uzmanı", false),
            ("Barış Öz", "Bölge Satış Temsilcisi", false),
            ("Gizem Yavuz", "Marka İletişim Uzmanı", false),
            ("Kaan Mutlu", "İş Geliştirme Uzmanı", false),
            ("Seda Başaran", "İçerik ve Sosyal Medya Uzmanı", false),
            ("Ömer Faruk Akın", "Kurumsal Satış Uzmanı", false),
            ("Başak Tunç", "Pazarlama Analisti", false),
            ("Tarik Balcı", "Müşteri Hesap Yöneticisi", false),
            ("Leyla Dinç", "Etkinlik ve PR Uzmanı", false),
            ("Furkan Alkan", "Satış Destek Uzmanı", false),
            ("Nazlı Sezer", "Performans Pazarlama Uzmanı", false),
            ("Berke Şen", "İş Geliştirme Uzmanı", false),
            ("Yaren Aktaş", "CRM Uzmanı", false),
            ("İsmail Ekinci", "Kurumsal Satış Temsilcisi", false),
            ("Şeyma Özer", "Grafik ve Kampanya Uzmanı", false),
            ("Arda Gürbüz", "Satış Uzmanı", false),
            ("Eylül Karahan", "Pazarlama Uzmanı", false),
        };

        foreach (var s in satisStaff)
        {
            employees.Add(new Employee
            {
                FullName = s.Name,
                Title = s.Title,
                TeamId = teamSatis.Id,
                IsAdmin = s.IsAdmin,
                IsActive = true
            });
        }

        db.Employees.AddRange(employees);
        db.SaveChanges();

        // Örnek izin kayıtları (çakışma uyarılarını hemen test edebilmek için bilinçli çakışmalar içerir)
        var today = DateOnly.FromDateTime(DateTime.Today);
        var monthStart = new DateOnly(today.Year, today.Month, 1);

        Employee Find(string name) => employees.First(e => e.FullName == name);

        var leaves = new List<LeaveRequest>
        {
            // Yazılım Ekibi — Çakışma 1 (aynı hafta 3 kişi çakışıyor)
            new()
            {
                EmployeeId = Find("Mehmet Demir").Id,
                StartDate = monthStart.AddDays(4),
                EndDate = monthStart.AddDays(7),
                LeaveType = "Yıllık İzin",
                Note = "Aile ziyareti",
                Status = "Onaylandı"
            },
            new()
            {
                EmployeeId = Find("Elif Çelik").Id,
                StartDate = monthStart.AddDays(5),
                EndDate = monthStart.AddDays(8),
                LeaveType = "Yıllık İzin",
                Note = "Kısa tatil planı",
                Status = "Beklemede"
            },
            new()
            {
                EmployeeId = Find("Burak Şahin").Id,
                StartDate = monthStart.AddDays(6),
                EndDate = monthStart.AddDays(6),
                LeaveType = "Mazeret İzni",
                Note = "Resmi işlem",
                Status = "Beklemede"
            },
            // Yazılım Ekibi — Tekil izin (çakışma yok)
            new()
            {
                EmployeeId = Find("Selin Aydın").Id,
                StartDate = monthStart.AddDays(14),
                EndDate = monthStart.AddDays(16),
                LeaveType = "Yıllık İzin",
                Note = "Yıllık izin kullanımı",
                Status = "Onaylandı"
            },

            // Operasyon Ekibi — Çakışma 2 (2 kişi aynı tarihlerde)
            new()
            {
                EmployeeId = Find("Ali Özdemir").Id,
                StartDate = monthStart.AddDays(10),
                EndDate = monthStart.AddDays(13),
                LeaveType = "Yıllık İzin",
                Note = "Şehir dışı seyahat",
                Status = "Onaylandı"
            },
            new()
            {
                EmployeeId = Find("Hatice Güneş").Id,
                StartDate = monthStart.AddDays(11),
                EndDate = monthStart.AddDays(12),
                LeaveType = "Yıllık İzin",
                Note = "Kişisel plan",
                Status = "Beklemede"
            },
            // Operasyon Ekibi — Tekil izin
            new()
            {
                EmployeeId = Find("Serkan Yüksel").Id,
                StartDate = monthStart.AddDays(19),
                EndDate = monthStart.AddDays(21),
                LeaveType = "Yıllık İzin",
                Note = "Dinlenme",
                Status = "Onaylandı"
            },

            // Satış ve Pazarlama Ekibi — Çakışma 3 (2 kişi aynı tarihlerde)
            new()
            {
                EmployeeId = Find("Sinan Işık").Id,
                StartDate = monthStart.AddDays(17),
                EndDate = monthStart.AddDays(20),
                LeaveType = "Yıllık İzin",
                Note = "Yıllık izin",
                Status = "Beklemede"
            },
            new()
            {
                EmployeeId = Find("Dilan Avcı").Id,
                StartDate = monthStart.AddDays(18),
                EndDate = monthStart.AddDays(19),
                LeaveType = "Mazeret İzni",
                Note = "Taşınma işlemleri",
                Status = "Beklemede"
            },
            // Satış ve Pazarlama Ekibi — Tekil izin
            new()
            {
                EmployeeId = Find("Barış Öz").Id,
                StartDate = monthStart.AddDays(24),
                EndDate = monthStart.AddDays(25),
                LeaveType = "Yıllık İzin",
                Note = "Hafta sonu birleştirme",
                Status = "Onaylandı"
            }
        };

        db.LeaveRequests.AddRange(leaves);
        db.SaveChanges();
    }
}
