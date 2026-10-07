"""
Упрощенная версия обработки PDF - работает максимально просто
"""
import os
import sys
from pathlib import Path

print("="*60)
print("ПРОСТАЯ ОБРАБОТКА PDF")
print("="*60)
print()

# Проверяем что есть
pdf_file = Path("input/input.pdf")
if not pdf_file.exists():
    print("[ERROR] Файл input.pdf не найден в папке input/")
    print("Поместите файл input.pdf в папку input/ и запустите снова")
    input("Нажмите Enter для выхода...")
    sys.exit(1)

print(f"[OK] Найден файл: {pdf_file.name}")
print()

# Пробуем использовать основной скрипт
try:
    print("Запускаю обработку...")
    print()
    
    from app import PDFProcessor
    from config import INPUT_DIR
    
    processor = PDFProcessor()
    result = processor.process_pdf(pdf_file, output_base_name="input")
    
    if result['success']:
        print()
        print("="*60)
        print("[OK] ОБРАБОТКА ЗАВЕРШЕНА УСПЕШНО!")
        print("="*60)
        print()
        print("Результаты:")
        print(f"  - Страниц: {result['total_pages']}")
        print(f"  - Обработано: {result['processed_pages']}")
        print()
        print("Файлы сохранены в:")
        print(f"  - Изображения: output\\images\\")
        print(f"  - Текст: output\\text\\")
        print()
        print("Откройте папку output\\ чтобы увидеть результаты!")
        print("="*60)
    else:
        print()
        print("="*60)
        print("[ERROR] ОШИБКА ПРИ ОБРАБОТКЕ")
        print("="*60)
        print(f"Ошибка: {result.get('error', 'Неизвестная ошибка')}")
        print()
        print("Возможные причины:")
        print("1. Poppler не установлен")
        print("2. Tesseract не установлен")
        print("3. PDF файл поврежден")
        print()
        print("Подробности в файле: output\\processing.log")
        print("="*60)
        
except Exception as e:
    print()
    print("="*60)
    print("[ERROR] КРИТИЧЕСКАЯ ОШИБКА")
    print("="*60)
    print(f"Ошибка: {str(e)}")
    print()
    print("Что делать:")
    print("1. Установите Poppler: https://github.com/oschwartz10612/poppler-windows/releases")
    print("2. Установите Tesseract: https://github.com/UB-Mannheim/tesseract/wiki")
    print("3. Установите зависимости: pip install -r requirements.txt")
    print("="*60)

print()
input("Нажмите Enter для выхода...")




