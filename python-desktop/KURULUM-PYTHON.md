# Python Masaüstü Sürümü — Ortak Ağ Klasörü Kurulum Rehberi

Bu sürüm **IIS veya herhangi bir web sunucusu gerektirmez**. İki ayrı masaüstü uygulaması (`PersonelIzin.exe` ve `AdminPanel.exe`) ortak bir ağ dizinindeki tek SQLite veritabanına bakar.

---

## 1. Hızlı Test (Kendi Bilgisayarınızda — Kurulumsuz)

Python 3.10+ yüklü bir bilgisayarda **hiçbir ek paket (`pip install`) gerekmeden** doğrudan çalışır:

```powershell
cd personel-izin-takip\python-desktop

# Personel uygulamasını aç:
python personel_app.py

# Admin panelini aç (ayrı pencerede):
python admin_app.py
```

İlk açılışta `python-desktop\ortak_veri\izin_takip.db` otomatik oluşur ve **3 ekip × 20 kişi (60 personel)** ile çakışmalı örnek izin kayıtları yüklenir.

---

## 2. Windows İçin Tek Dosya `.exe` Oluşturma

Kullanıcıların bilgisayarında Python kurulu olmasına gerek kalmaması için kendi bilgisayarınızda bir kez `build_exe.bat` dosyasını çift tıklayıp çalıştırın:

```powershell
cd personel-izin-takip\python-desktop
.\build_exe.bat
```

İşlem sonunda `dist\` klasöründe şu 3 dosya oluşur:
- `PersonelIzin.exe`
- `AdminPanel.exe`
- `config.json`

---

## 3. Ortak Ağ Klasörüne (SMB / UNC) Kurulum

Önerilen klasör yapısı:

```text
\\SUNUCU\Ortak\PersonelIzin\
├── ortak_veri\                  <-- Tüm personellerin Okuma+Yazma (Modify) yetkisi
│   ├── izin_takip.db            <-- Otomatik oluşur
│   └── backups\                 <-- Günlük otomatik yedekler (son 30 gün)
│
├── Personel\                    <-- Tüm personellerin Okuma+Çalıştırma yetkisi
│   ├── PersonelIzin.exe
│   └── config.json
│
└── Admin\                       <-- Sadece yöneticilerin erişebildiği klasör (NTFS yetkisi)
    ├── AdminPanel.exe
    └── config.json
```

### `config.json` Ayarı
Hem `Personel\config.json` hem de `Admin\config.json` dosyasında `shared_data_dir` alanını ortak veri klasörünüzün yoluna ayarlayın (JSON içinde ters eğik çizgiler çift `\\` yazılır):

```json
{
  "shared_data_dir": "\\\\SUNUCU\\Ortak\\PersonelIzin\\ortak_veri",
  "db_filename": "izin_takip.db",
  "auto_backup_enabled": true,
  "max_backups": 30
}
```

> Alternatif olarak harf atanmış ağ sürücüsü kullanıyorsanız `"shared_data_dir": "Z:/PersonelIzin/ortak_veri"` yazabilirsiniz.

---

## 4. Ağ Paylaşımı Güvenliği ve Yedekleme

Bu sürüm, ortak ağ klasöründe (SMB) çoklu kullanım için özel olarak yapılandırılmıştır:
- **Kısa bağlantılar:** Veritabanı sürekli açık tutulmaz; her işlemde açılır, işlenir ve hemen kapatılır.
- **SMB uyumlu journal modu:** `PRAGMA journal_mode=DELETE` ve `busy_timeout=15000` (15 saniye bekleme) kullanılır.
- **Otomatik günlük yedekleme:** Her gün ilk kullanımda `ortak_veri\backups\izin_takip_YYYY-AA-GG.db` yedeği otomatik alınır ve son 30 gün saklanır.
- **Manuel yenileme:** İki farklı kullanıcı aynı anda açık tutuyorsa güncel kayıtları görmek için sağ üstteki **↻ Yenile** butonuna basmak yeterlidir.
