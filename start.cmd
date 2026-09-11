@echo off
chcp 65001 >nul
cd /d "%~dp0"
docker info >nul 2>&1
if errorlevel 1 docker desktop start
if exist "..\lamp-shop-front\Dockerfile" set "FRONTEND_CONTEXT=../lamp-shop-front"
echo Запускаем магазин. При первом запуске Docker скачает зависимости.
docker compose up -d --build --wait
if errorlevel 1 (
    echo Не удалось запустить магазин. Проверьте Docker Desktop и подключение к интернету.
    pause
    exit /b 1
)
echo Витрина http://127.0.0.1:5173
echo Панель управления http://127.0.0.1:5173/admin
start "" "http://127.0.0.1:5173"
