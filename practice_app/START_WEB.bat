@echo off
chcp 65001 >nul
title Document Processor - Web
cd /d "%~dp0"

if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo [INFO] Virtual environment not found, using system Python
)

echo.
echo ============================================================
echo   PDF - Текст - Excel
echo ============================================================
echo.
echo   Перетащите PDF на сайт, текст распознаётся и экспортируется в Excel
echo.
echo   Сайт откроется в браузере через 2 секунды...
echo ============================================================
echo.

python web_app.py

pause
