@echo off
cd /d "%~dp0"
echo Laptopun IP adresleri:
ipconfig | findstr /i "IPv4"
echo.
echo Uygulamadaki adres kutusuna http://IP:8000 yazin (IP yerine yukaridaki sayilari).
echo Sunucu baslatiliyor, kapatmak icin bu pencereyi kapatin.
echo.
python -m uvicorn sunucu:app --host 0.0.0.0 --port 8000
pause