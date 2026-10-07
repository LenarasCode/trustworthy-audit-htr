"""
Быстрая проверка и запуск проекта
"""
import sys
from pathlib import Path

def check_poppler():
    """Проверка Poppler"""
    poppler_path = Path(r"C:\Users\mecht\Desktop\Release-25.12.0-0\bin\pdftoppm.exe")
    if poppler_path.exists():
        print("[OK] Poppler установлен")
        return True
    else:
        print("[ERROR] Poppler не найден!")
        print("       Установите Poppler:")
        print("       1. https://github.com/oschwartz10612/poppler-windows/releases")
        print("       2. Распакуйте в: C:\\Users\\mecht\\Desktop\\")
        return False

def check_tesseract():
    """Проверка Tesseract"""
    try:
        import pytesseract
        version = pytesseract.get_tesseract_version()
        print(f"[OK] Tesseract установлен (версия: {version})")
        return True
    except Exception as e:
        print("[ERROR] Tesseract не найден!")
        print("       Установите Tesseract:")
        print("       1. https://github.com/UB-Mannheim/tesseract/wiki")
        print("       2. При установке выберите языки: Russian и English")
        return False

def check_pdf():
    """Проверка наличия PDF"""
    pdf_path = Path("input/input.pdf")
    if pdf_path.exists():
        print(f"[OK] input.pdf найден")
        return True
    else:
        print("[ERROR] input.pdf не найден в папке input/")
        return False

def main():
    """Основная функция"""
    print("="*60)
    print("ПРОВЕРКА ГОТОВНОСТИ К ЗАПУСКУ")
    print("="*60)
    print()
    
    all_ok = True
    all_ok &= check_poppler()
    print()
    all_ok &= check_tesseract()
    print()
    all_ok &= check_pdf()
    print()
    
    print("="*60)
    if all_ok:
        print("[OK] ВСЕ ГОТОВО К ЗАПУСКУ!")
        print("="*60)
        print()
        print("Запускаю обработку...")
        print()
        
        # Импортируем и запускаем
        try:
            from app import PDFProcessor
            from config import INPUT_DIR
            
            pdf_file = INPUT_DIR / "input.pdf"
            processor = PDFProcessor()
            result = processor.process_pdf(pdf_file, output_base_name="input")
            
            if result['success']:
                print()
                print("="*60)
                print("[OK] ОБРАБОТКА ЗАВЕРШЕНА УСПЕШНО!")
                print("="*60)
                print()
                print("Результаты:")
                print(f"  - Страниц обработано: {result['processed_pages']} из {result['total_pages']}")
                print(f"  - Изображения: output\\images\\")
                print(f"  - Текст: output\\text\\input_text.txt")
                print()
            else:
                print()
                print("="*60)
                print("[ERROR] ОШИБКА ПРИ ОБРАБОТКЕ")
                print("="*60)
                print(f"Ошибка: {result.get('error', 'Неизвестная ошибка')}")
                print()
        except Exception as e:
            print()
            print("="*60)
            print("[ERROR] ОШИБКА ПРИ ЗАПУСКЕ")
            print("="*60)
            print(f"Ошибка: {str(e)}")
            print()
    else:
        print("[ERROR] НЕ ВСЕ КОМПОНЕНТЫ УСТАНОВЛЕНЫ")
        print("="*60)
        print()
        print("Следуйте инструкциям выше для установки недостающих компонентов.")
        print("Подробная инструкция в файле: ПОЛНЫЙ_ЗАПУСК.txt")
        print()

if __name__ == "__main__":
    main()





