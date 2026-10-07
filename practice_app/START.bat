@echo off
chcp 65001 >nul
cls
echo ============================================================
echo    ОБРАБОТКА PDF - АВТОМАТИЧЕСКИЙ ЗАПУСК
echo ============================================================
echo.

cd /d "%~dp0"

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python не установлен!
    echo Установите Python с https://www.python.org/
    pause
    exit /b 1
)

echo [OK] Python найден
echo.

REM Проверка файла
if not exist "input\input.pdf" (
    echo [ERROR] Файл input.pdf не найден!
    echo Поместите файл input.pdf в папку input\
    pause
    exit /b 1
)

echo [OK] Файл input.pdf найден
echo.

REM Запуск обработки
echo Запускаю обработку...
echo.
python simple_process.py

pause




