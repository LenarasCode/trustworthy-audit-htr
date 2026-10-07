"""
Простой скрипт для быстрого запуска обработки input.pdf
"""
import sys
from pathlib import Path

# Добавляем путь к проекту
sys.path.append(str(Path(__file__).parent))

try:
    from app import PDFProcessor
    from config import INPUT_DIR, PDF_SETTINGS
except Exception as e:
    print(f"[ERROR] Ошибка импорта: {str(e)}")
    print("Установите зависимости: pip install -r requirements.txt")
    input("Нажмите Enter для выхода...")
    sys.exit(1)

def main():
    """Обработка файла input.pdf"""
    print("\n" + "="*60)
    print("ОБРАБОТКА input.pdf")
    print("="*60)
    
    # Проверка наличия Poppler
    if not PDF_SETTINGS.get('poppler_path'):
        print("\n[ERROR] ОШИБКА: Poppler не найден!")
        print("="*60)
        print("УСТАНОВИТЕ POPPLER:")
        print("1. Откройте: https://github.com/oschwartz10612/poppler-windows/releases")
        print("2. Скачайте: Release-25.12.0-0.zip")
        print("3. Распакуйте в: C:\\Users\\mecht\\Desktop\\")
        print("4. Должна быть папка: Release-25.12.0-0\\bin\\pdftoppm.exe")
        print("="*60)
        input("\nНажмите Enter для выхода...")
        return
    
    # Путь к файлу
    pdf_file = INPUT_DIR / "input.pdf"
    
    if not pdf_file.exists():
        print(f"\n[ERROR] Файл не найден: {pdf_file}")
        print(f"Поместите файл input.pdf в папку: {INPUT_DIR}")
        input("\nНажмите Enter для выхода...")
        return
    
    print(f"\n[OK] Файл найден: {pdf_file.name}")
    print(f"[OK] Poppler найден: {PDF_SETTINGS.get('poppler_path')}")
    print(f"\nНачинаю обработку...\n")
    
    # Создаем процессор и обрабатываем
    try:
        processor = PDFProcessor()
        result = processor.process_pdf(pdf_file, output_base_name="input")
        
        if result['success']:
            print("\n" + "="*60)
            print("[OK] ОБРАБОТКА ЗАВЕРШЕНА УСПЕШНО!")
            print("="*60)
            print(f"\nРезультаты:")
            print(f"  - Страниц обработано: {result['processed_pages']} из {result['total_pages']}")
            print(f"  - Изображения: output\\images\\")
            if result.get('text_file'):
                print(f"  - Текст: {Path(result['text_file']).name}")
            print("\nОткройте папку output\\ чтобы увидеть результаты!")
            print("="*60 + "\n")
        else:
            print("\n" + "="*60)
            print("[ERROR] ОШИБКА ПРИ ОБРАБОТКЕ")
            print("="*60)
            print(f"\nОшибка: {result['error']}")
            print("\nПроверьте:")
            print("1. Poppler установлен правильно")
            print("2. Tesseract установлен (для OCR)")
            print("3. PDF файл не поврежден")
            print("\nЛоги: output\\processing.log")
            print("="*60 + "\n")
    except Exception as e:
        print("\n" + "="*60)
        print("[ERROR] КРИТИЧЕСКАЯ ОШИБКА")
        print("="*60)
        print(f"\nОшибка: {str(e)}")
        print("\nПроверьте установку всех компонентов")
        print("="*60 + "\n")
    
    input("\nНажмите Enter для выхода...")

if __name__ == "__main__":
    main()
