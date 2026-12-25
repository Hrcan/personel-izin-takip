@echo off
chcp 65001 >nul
echo =========================================================
echo  Personel Izin Takip - Windows EXE Olusturma Araci
echo =========================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo [HATA] Python bulunamadi. Lutfen Python 3.10+ kurun.
    pause
    exit /b 1
)

echo [1/3] PyInstaller kontrol ediliyor...
python -m pip install --upgrade pyinstaller

echo.
echo [2/3] PersonelIzin.exe derleniyor...
python -m PyInstaller --noconfirm --onefile --windowed --name "PersonelIzin" personel_app.py

echo.
echo [3/3] AdminPanel.exe derleniyor...
python -m PyInstaller --noconfirm --onefile --windowed --name "AdminPanel" admin_app.py

copy /Y config.json dist\config.json >nul

echo.
echo =========================================================
echo  TAMAMLANDI! Ciktilar "dist" klasorunde hazir:
echo    - dist\PersonelIzin.exe
echo    - dist\AdminPanel.exe
echo    - dist\config.json
echo =========================================================
pause
