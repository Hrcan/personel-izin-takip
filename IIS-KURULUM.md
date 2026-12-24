# Windows IIS Kurulum ve Yayınlama Rehberi

Bu rehber, **Personel İzin Takip** uygulamasını Windows Server veya Windows 10/11 üzerinde **IIS (Internet Information Services)** aracılığıyla adım adım kurmanız için hazırlanmıştır.

Uygulama **ASP.NET Core 8.0** ve dosya tabanlı **SQLite** kullanır. Ayrı bir SQL Server veya ek veritabanı sunucusu kurmanıza gerek yoktur.

---

## 1. Sunucu Ön Gereksinimleri

### 1.1 IIS Rolünün Etkinleştirilmesi
- **Windows Server:** *Server Manager → Add Roles and Features → Web Server (IIS)* seçeneğini kurun.
- **Windows 10/11:** *Denetim Masası → Windows Özelliklerini Aç veya Kapat → Internet Information Services* kutusunu işaretleyip onaylayın.

### 1.2 .NET 8.0 Hosting Bundle Kurulumu (Zorunlu)
IIS'in ASP.NET Core 8 uygulamalarını çalıştırabilmesi için normal .NET Runtime yeterli değildir; **ASP.NET Core 8.0 Hosting Bundle** kurulmalıdır.

1. Microsoft'un resmi sayfasından **.NET 8.0 Hosting Bundle** (Windows) kurulum dosyasını indirin:
   https://dotnet.microsoft.com/en-us/download/dotnet/8.0
2. İndirdiğiniz `dotnet-hosting-8.x.x-win.exe` dosyasını **Yönetici olarak** çalıştırıp kurun.
3. Kurulum bittikten sonra Yönetici Komut İstemi (CMD / PowerShell) açıp IIS'i yeniden başlatın:
   ```powershell
   net stop was /y
   net start w3svc
   ```
4. **Doğrulama:** IIS Manager'da sunucu adına tıklayıp **Modules** bölümüne girin; listede `AspNetCoreModuleV2` görünmelidir.

---

## 2. Uygulamanın Yayınlama (Publish) Paketi Haline Getirilmesi

Geliştirme bilgisayarınızda (veya .NET 8 SDK yüklü sunucuda) proje klasöründe şu komutu çalıştırın:

```powershell
dotnet publish -c Release -o C:\inetpub\wwwroot\PersonelIzinTakip
```

> Eğer derlemeyi kendi bilgisayarınızda yapıp sunucuya taşıyacaksanız, önce `dotnet publish -c Release -o ./publish` çalıştırın ve oluşan `publish` klasörünün içeriğini sunucuda `C:\inetpub\wwwroot\PersonelIzinTakip` klasörüne kopyalayın.

Kopyalama sonrası klasörde şu dosyaların bulunduğundan emin olun:
- `PersonelIzinTakip.dll`
- `web.config`
- `appsettings.json`
- `wwwroot\` klasörü (`index.html`, `admin.html`, `css/`, `js/`)

---

## 3. Klasör Oluşturma ve Yazma İzinleri (Kritik Adım)

SQLite veritabanı (`App_Data\izin_takip.db`) ve IIS logları (`logs\`) için uygulama havuzunun (Application Pool) bu iki klasöre yazma yetkisi olmalıdır.

### Adım 3.1: Klasörleri Oluşturun
```powershell
mkdir C:\inetpub\wwwroot\PersonelIzinTakip\App_Data
mkdir C:\inetpub\wwwroot\PersonelIzinTakip\logs
```

### Adım 3.2: Application Pool ve Site Oluşturma (IIS Manager)
1. **IIS Manager**'ı (`inetmgr`) açın.
2. Sol menüden **Application Pools** → sağ tık → **Add Application Pool...**
   - **Name:** `PersonelIzinTakipPool`
   - **.NET CLR version:** **`No Managed Code`** *(Çok önemli! ASP.NET Core uygulamaları mutlaka "No Managed Code" seçilmelidir.)*
   - **Managed pipeline mode:** `Integrated`
   - **OK** ile kaydedin.
3. Sol menüden **Sites** → sağ tık → **Add Website...**
   - **Site name:** `PersonelIzinTakip`
   - **Application pool:** `Select...` butonundan `PersonelIzinTakipPool` seçin.
   - **Physical path:** `C:\inetpub\wwwroot\PersonelIzinTakip`
   - **Binding:**
     - **Type:** `http` (SSL sertifikanız varsa ayrıca `https` ekleyebilirsiniz)
     - **Port:** `80` (veya 80 doluysa örn. `8080`)
     - **Host name:** İntranet alan adınız varsa örn. `izin.sirket.local` (yoksa boş bırakabilirsiniz)
   - **OK** ile siteyi oluşturun.

### Adım 3.3: `App_Data` ve `logs` Klasörlerine Yetki Verme
Yönetici PowerShell / CMD ekranında aşağıdaki iki komutu çalıştırın:

```powershell
icacls "C:\inetpub\wwwroot\PersonelIzinTakip\App_Data" /grant "IIS AppPool\PersonelIzinTakipPool:(OI)(CI)M"
icacls "C:\inetpub\wwwroot\PersonelIzinTakip\logs" /grant "IIS AppPool\PersonelIzinTakipPool:(OI)(CI)M"
```

*(Aynı işlemi klasöre sağ tık → Özellikler → Güvenlik → Düzenle → Ekle → `IIS AppPool\PersonelIzinTakipPool` yazıp "Değiştirme / Modify" yetkisi vererek de yapabilirsiniz.)*

---

## 4. İlk Çalıştırma ve Erişim Adresleri

Siteyi başlattıktan sonra tarayıcıdan aşağıdaki adresleri kontrol edin:

| Ekran | Adres | Açıklama |
|---|---|---|
| **Personel İzin Sayfası** | `http://<sunucu-ip-veya-alan-adi>/` | Personel ekibini ve adını seçer, izin girer, kendi ekibinin takvimini görür |
| **Personel (Alternatif)** | `http://<sunucu-ip-veya-alan-adi>/personel` | Ana sayfa ile aynı ekran |
| **Admin Paneli** | `http://<sunucu-ip-veya-alan-adi>/admin` | Tüm ekipler, çakışma uyarıları, personel/ekip/izin yönetimi |
| **Sağlık Kontrolü** | `http://<sunucu-ip-veya-alan-adi>/api/health` | `{"status":"ok","teams":3,"employees":60,...}` JSON yanıtı döner |

İlk istekte `App_Data\izin_takip.db` veritabanı otomatik oluşturulur ve test için **3 ekip × 20 kişi (60 personel)** ile örnek çakışmalı izin kayıtları otomatik yüklenir.

---

## 5. Opsiyonel: `/admin` Adresini IP Bazlı Kısıtlama

Admin Paneli şifresiz olarak tasarlanmıştır. Şirket içi ağda sadece belirli bilgisayarların `/admin` adresine erişmesini isterseniz:
1. IIS'te **IP and Domain Restrictions** özelliğini aktif edin.
2. IIS Manager'da site altından **Content View** veya `web.config` üzerinden `/admin` yoluna yalnızca yönetici IP'lerine izin verecek şekilde kural ekleyebilirsiniz.

---

## 6. Yedekleme ve Güncelleme

### Veritabanı Yedekleme
Tüm ekipler, personeller ve izin kayıtları tek bir dosyada tutulur:
```text
C:\inetpub\wwwroot\PersonelIzinTakip\App_Data\izin_takip.db
```
Bu dosyayı günlük olarak yedek klasörünüze veya ağ paylaşımına kopyalamanız yeterlidir.

### Uygulama Güncelleme
1. IIS Manager'da `PersonelIzinTakipPool` havuzunu **Stop** edin.
2. **`App_Data` klasörüne dokunmadan** yeni `publish` dosyalarını kopyalayın.
3. `PersonelIzinTakipPool` havuzunu **Start** edin.

---

## 7. Sık Karşılaşılan Hatalar ve Çözümleri

| Hata | Olası Neden | Çözüm |
|---|---|---|
| **HTTP Error 500.19** | .NET 8 Hosting Bundle kurulu değil veya `web.config` okunamıyor | .NET 8 Hosting Bundle kurun ve `net stop was /y && net start w3svc` çalıştırın. |
| **HTTP Error 500.30** | Uygulama başlarken hata aldı | `logs\stdout_*.log` dosyasını açıp hata detayına bakın. Genellikle `App_Data` yazma izni eksikliğidir. |
| **SQLite Error 14: unable to open database file** | `App_Data` klasöründe yazma yetkisi yok | Bölüm 3.3'teki `icacls` komutlarını çalıştırıp Application Pool'u yeniden başlatın. |
| **HTTP Error 502.5** | Application Pool `.NET CLR` ayarı yanlış | Application Pool'da `.NET CLR version` değerini **`No Managed Code`** yapın. |
| **Test verilerini sıfırlamak istiyorum** | Veritabanını baştan oluşturmak gerekiyor | Application Pool'u durdurun, `App_Data\izin_takip.db` dosyasını silin ve Application Pool'u yeniden başlatın. |
