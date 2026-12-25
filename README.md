# Personel İzin Takip Sistemi (ASP.NET Core 8 + SQLite / IIS)

Kurum içi (Windows IIS) ortamda çalışmak üzere geliştirilmiş **Personel İzin Takip** web uygulaması ve **Admin Paneli**. Harici CDN bağımlılığı yoktur; kapalı şirket içi ağlarda (intranet) sorunsuz çalışır.

## Özellikler

- **Ayrı Adresler (Şifresiz Pratik Kullanım):**
  - Personel Ekranı: `/` (veya `/personel`)
  - Admin Paneli: `/admin`
- **Personel Ekranı:**
  - Ekip ve personel adı seçimi (son seçimi tarayıcıda hatırlar).
  - Tek gün veya tarih aralığı seçerek izin talebi oluşturma (`Yıllık İzin`, `Mazeret İzni`, `Hastalık İzni`, `Ücretsiz İzin`).
  - **Sadece kendi ekibindeki** arkadaşlarının izinlerini aylık takvim ve liste görünümünde takip etme.
  - Seçilen tarihlerde ekip arkadaşlarıyla çakışma varsa kayıt öncesi anlık bilgilendirme.
  - Kendi bekleyen izin talebini iptal edebilme.
- **Admin Paneli (`/admin`):**
  - **Çakışma Uyarı Merkezi:** Aynı ekipte aynı tarihte birden fazla (ekip limitini aşan) izin seçimi olduğunda en üstte uyarı kartı ve takvimde kırmızı işaretleme gösterir; tek tıkla Onayla / Reddet yapılabilir.
  - **İzin Yönetimi:** Ekip, ay ve durum filtreli aylık takvim + tablo, onaylama/reddetme/düzenleme/silme, **Excel uyumlu CSV dışa aktarma**.
  - **Personel Yönetimi:** Personel ekleme, düzenleme, silme; personel atamasında **Ekip seçimi** ve **Admin yetkisi** işaretleme.
  - **Ekip Yönetimi:** Birden fazla ekip oluşturma, ekip rengi ve **aynı gün maksimum izinli kişi limiti** belirleme.
- **Hazır Test Verisi:**
  - İlk çalıştırmada SQLite veritabanı (`App_Data/izin_takip.db`) otomatik oluşturulur.
  - **3 Ekip × 20 Personel (toplam 60 kişi)** — her ekipte 2 Admin işaretli yönetici + 18 personel.
  - Çakışma uyarılarını hemen test edebilmeniz için örnek çakışmalı izin kayıtları.

## Hızlı Başlangıç (Yerel Geliştirme)

```bash
dotnet run
```

Ardından tarayıcıdan açın:
- Personel Sayfası: `http://localhost:5000/`
- Admin Paneli: `http://localhost:5000/admin`

## Windows IIS Kurulumu (Web Sürümü)

Adım adım IIS kurulumu, Hosting Bundle, Application Pool, `App_Data` izinleri ve sorun giderme için **[IIS-KURULUM.md](./IIS-KURULUM.md)** dosyasına bakın.

---

## Python Masaüstü Sürümü (Ortak Ağ Klasörü — IIS Gerektirmez)

IIS kullanmadan ortak ağ klasöründen çalışan iki ayrı masaüstü uygulaması (`PersonelIzin.exe` ve `AdminPanel.exe`) `python-desktop/` klasöründedir. Detaylı kurulum ve `.exe` oluşturma adımları için **[python-desktop/KURULUM-PYTHON.md](./python-desktop/KURULUM-PYTHON.md)** dosyasına bakın.
