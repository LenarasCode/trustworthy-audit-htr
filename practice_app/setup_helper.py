"""
Помощник по установке и настройке Poppler и Tesseract
"""
import os
import subprocess
from pathlib import Path
import urllib.request
import zipfile
import shutil

POPPLER_URL = "https://github.com/oschwartz10612/poppler-windows/releases/download/v23.08.0-0/Release-23.08.0-0.zip"
POPPLER_PATH = Path(r"C:\Users\mecht\Desktop\Release-25.12.0-0")
TESSERACT_URL = "https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-5.3.0.20221214.exe"

def check_poppler():
    """Проверка установки Poppler"""
    print("="*60)
    print("ПРОВЕРКА POPPLER")
    print("="*60)
    
    if not POPPLER_PATH.exists():
        print(f"\n[ERROR] Папка не существует: {POPPLER_PATH}")
        return False
    
    # Ищем pdftoppm.exe
    pdftoppm = None
    
    # Проверяем bin папку
    bin_path = POPPLER_PATH / "bin" / "pdftoppm.exe"
    if bin_path.exists():
        pdftoppm = bin_path
        print(f"\n[OK] Poppler найден: {bin_path.parent}")
        return True
    
    # Проверяем корень
    root_pdftoppm = POPPLER_PATH / "pdftoppm.exe"
    if root_pdftoppm.exists():
        pdftoppm = root_pdftoppm
        print(f"\n[OK] Poppler найден: {POPPLER_PATH}")
        return True
    
    # Рекурсивный поиск
    try:
        for exe_file in POPPLER_PATH.rglob("pdftoppm.exe"):
            print(f"\n[OK] Poppler найден: {exe_file.parent}")
            return True
    except Exception as e:
        pass
    
    print(f"\n[ERROR] Poppler не найден в папке: {POPPLER_PATH}")
    print("\nЧто делать:")
    print("1. Скачайте Poppler с: https://github.com/oschwartz10612/poppler-windows/releases")
    print("2. Распакуйте архив в папку: C:\\Users\\mecht\\Desktop\\")
    print("3. Убедитесь что папка называется: Release-25.12.0-0")
    print("4. Внутри должна быть папка 'bin' с файлом pdftoppm.exe")
    
    return False

def check_tesseract():
    """Проверка установки Tesseract"""
    print("\n" + "="*60)
    print("ПРОВЕРКА TESSERACT OCR")
    print("="*60)
    
    try:
        import pytesseract
        version = pytesseract.get_tesseract_version()
        print(f"\n[OK] Tesseract установлен (версия: {version})")
        
        # Проверяем языки
        try:
            langs = pytesseract.get_languages()
            print(f"[OK] Доступно языков: {len(langs)}")
            if 'rus' in langs:
                print("[OK] Русский язык доступен")
            if 'eng' in langs:
                print("[OK] Английский язык доступен")
        except:
            pass
        
        return True
    except Exception as e:
        print(f"\n[ERROR] Tesseract не найден: {str(e)}")
        print("\nЧто делать:")
        print("1. Скачайте Tesseract OCR:")
        print("   https://github.com/UB-Mannheim/tesseract/wiki")
        print("2. Установите Tesseract")
        print("3. При установке выберите языки: Russian и English")
        print("4. Добавьте Tesseract в PATH или укажите путь в коде")
        return False

def main():
    """Основная функция"""
    print("\n" + "="*60)
    print("ПОМОЩНИК ПО УСТАНОВКЕ")
    print("="*60)
    
    poppler_ok = check_poppler()
    tesseract_ok = check_tesseract()
    
    print("\n" + "="*60)
    if poppler_ok and tesseract_ok:
        print("[OK] ВСЕ КОМПОНЕНТЫ УСТАНОВЛЕНЫ!")
        print("Можно запускать: python run.py")
    else:
        print("[WARNING] НЕКОТОРЫЕ КОМПОНЕНТЫ НЕ УСТАНОВЛЕНЫ")
        print("Следуйте инструкциям выше для установки")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()


